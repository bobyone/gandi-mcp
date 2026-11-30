# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Registry of the confirmations answered on local pages, kept in memory."""

import asyncio
import secrets
import time
import weakref
from collections.abc import Callable, Mapping
from dataclasses import replace

from gandi_mcp.confirmation.confirmation_request import ConfirmationRequest
from gandi_mcp.confirmation.exceptions import (
    ConfirmationExpiredError,
    ConfirmationMismatchError,
    ConfirmationRefusedError,
    PrivateInputMissingError,
    SecretInputMissingError,
)
from gandi_mcp.confirmation.pending_confirmation import PendingConfirmation, PendingState
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.secrets.secret_value import SecretValue

MAX_PENDING = 100

type Scheduler = Callable[[float, Callable[[], None]], None]


def loop_scheduler(delay: float, callback: Callable[[], None]) -> None:
    """Call ``callback`` after ``delay`` seconds on the running event loop, if any."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    loop.call_later(delay, callback)


class PendingConfirmations:
    """Hold pending confirmations until answered, used or expired.

    The user answers on the local page (:meth:`answer`); the operation then gives the
    identifier back (:meth:`consume`), which succeeds once, for the same subject, before
    the deadline: an accepted confirmation not used in time expires too. Nothing
    survives a restart of the server. A confirmation holding a typed secret or
    private inputs is dropped at its deadline even if nobody asks for it again
    (ADR 11, ADR 17).
    """

    def __init__(
        self,
        timeout_seconds: float,
        clock: Callable[[], float] = time.monotonic,
        scheduler: Scheduler = loop_scheduler,
    ) -> None:
        """Keep confirmations for ``timeout_seconds``, measured with ``clock``;
        ``scheduler`` runs the removal of secrets at their deadline."""
        self._timeout = timeout_seconds
        self._clock = clock
        self._scheduler = scheduler
        self._items: dict[str, PendingConfirmation] = {}

    def create(self, request: ConfirmationRequest) -> PendingConfirmation:
        """Register a new pending confirmation with a random identifier."""
        self._purge()
        if len(self._items) >= MAX_PENDING:
            oldest = min(self._items.values(), key=lambda item: item.deadline)
            del self._items[oldest.confirmation_id]
        pending = PendingConfirmation(
            secrets.token_urlsafe(16), request, self._clock() + self._timeout
        )
        self._items[pending.confirmation_id] = pending
        if any(item.initial is not None for item in request.private_inputs):
            self._schedule_expiry(pending)
        return pending

    def get(self, confirmation_id: str) -> PendingConfirmation:
        """Return a confirmation still waiting for the user's answer.

        Raises:
            ConfirmationMismatchError: if unknown or already answered.
            ConfirmationExpiredError: if its deadline has passed.
        """
        pending = self._live(confirmation_id)
        if pending.state is not PendingState.PENDING:
            raise ConfirmationMismatchError("this confirmation was already answered")
        return pending

    def answer(
        self,
        confirmation_id: str,
        accepted: bool,
        secret: SecretValue | None = None,
        *,
        option_chosen: bool = False,
        private_values: Mapping[str, PrivateValue] | None = None,
    ) -> PendingConfirmation:
        """Record the user's answer, given on the local page.

        The secret and the private inputs are kept only with an acceptance of a
        request asking for them, until the confirmation is used or expires; the option
        choice only with an acceptance of a request offering an option. Values typed
        for inputs the request does not ask for are dropped.

        Raises:
            ConfirmationMismatchError, ConfirmationExpiredError: as :meth:`get`.
            SecretInputMissingError: if an acceptance lacks the secret asked for.
            PrivateInputMissingError: if an acceptance lacks a required private input.
        """
        pending = self.get(confirmation_id)
        request = pending.request
        asks_secret = request.secret_input is not None
        typed = private_values or {}
        if accepted and asks_secret and secret is None:
            raise SecretInputMissingError("this confirmation needs a secret")
        if accepted and any(
            item.required and item.key not in typed for item in request.private_inputs
        ):
            raise PrivateInputMissingError("this confirmation needs a private input")
        state = PendingState.ACCEPTED if accepted else PendingState.REFUSED
        kept = secret if accepted and asks_secret else None
        kept_values = (
            {item.key: typed[item.key] for item in request.private_inputs if item.key in typed}
            if accepted
            else {}
        )
        chosen = accepted and request.option is not None and option_chosen
        answered = replace(
            pending,
            request=replace(request, inputs=(), validator=None)
            if any(item.initial is not None for item in request.private_inputs)
            else request,
            state=state,
            secret=kept,
            option_chosen=chosen,
            private_values=kept_values,
        )
        self._items[confirmation_id] = answered
        if kept is not None or kept_values:
            self._schedule_expiry(answered)
        return answered

    def _schedule_expiry(self, pending: PendingConfirmation) -> None:
        confirmation_id = pending.confirmation_id
        entry = weakref.ref(pending)
        self._scheduler(
            max(0.0, pending.deadline - self._clock()),
            lambda: self._expire(confirmation_id, entry),
        )

    def consume(self, confirmation_id: str, subject: str) -> PendingConfirmation | None:
        """Use the answer for an operation: the accepted confirmation, ``None`` if pending.

        The returned confirmation carries the typed secret and private inputs, if
        any; it is forgotten here.

        Raises:
            ConfirmationMismatchError: if unknown, used, or for another subject.
            ConfirmationRefusedError: if the user refused (the identifier is dropped).
            ConfirmationExpiredError: if not answered in time.
        """
        pending = self._live(confirmation_id)
        if pending.request.subject != subject:
            raise ConfirmationMismatchError("this confirmation is for another operation")
        if pending.state is PendingState.PENDING:
            return None
        del self._items[confirmation_id]
        if pending.state is PendingState.REFUSED:
            raise ConfirmationRefusedError("the user refused the operation")
        return pending

    def cancel(self, confirmation_id: str) -> None:
        """Forget a confirmation, for example when its page could not be shown."""
        self._items.pop(confirmation_id, None)

    def _expire(
        self, confirmation_id: str, entry: weakref.ReferenceType[PendingConfirmation]
    ) -> None:
        """Forget a confirmation holding typed values at its deadline, if still there."""
        answered = entry()
        if answered is not None and self._items.get(confirmation_id) is answered:
            del self._items[confirmation_id]

    def _live(self, confirmation_id: str) -> PendingConfirmation:
        pending = self._items.get(confirmation_id)
        if pending is None:
            raise ConfirmationMismatchError("unknown or already used confirmation")
        if self._clock() > pending.deadline:
            del self._items[confirmation_id]
            raise ConfirmationExpiredError("the confirmation is no longer valid")
        return pending

    def _purge(self) -> None:
        now = self._clock()
        expired = [key for key, item in self._items.items() if now > item.deadline]
        for key in expired:
            del self._items[key]
