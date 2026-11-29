# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Chain of confirmation channels."""

import logging
from collections.abc import Sequence

from gandi_mcp.confirmation.confirmation_channel import ConfirmationChannel
from gandi_mcp.confirmation.confirmation_context import ConfirmationContext
from gandi_mcp.confirmation.confirmation_decision import ConfirmationDecision
from gandi_mcp.confirmation.confirmation_request import ConfirmationRequest
from gandi_mcp.confirmation.exceptions import ConfirmationUnavailableError
from gandi_mcp.confirmation.pending_confirmations import PendingConfirmations

logger = logging.getLogger(__name__)


class ConfirmationService:
    """Ask for a confirmation through the first available channel.

    A call carrying a confirmation identifier resumes a confirmation answered on a
    local page instead: it is accepted once, and only for the same subject. A request
    asking for a secret only goes to channels collecting secrets (ADR 11), and one
    asking for private inputs to channels collecting them (ADR 17).
    """

    def __init__(
        self, channels: Sequence[ConfirmationChannel], pending: PendingConfirmations
    ) -> None:
        """Try ``channels`` in order; ``pending`` holds the local page answers."""
        self._channels = tuple(channels)
        self._pending = pending

    async def confirm(
        self,
        request: ConfirmationRequest,
        context: ConfirmationContext,
        confirmation_id: str | None = None,
    ) -> ConfirmationDecision:
        """Return an accepted or pending decision.

        Raises:
            ConfirmationRefusedError, ConfirmationExpiredError,
            ConfirmationMismatchError, ConfirmationUnavailableError.
        """
        if confirmation_id is not None:
            answered = self._pending.consume(confirmation_id, request.subject)
            if answered is not None:
                return ConfirmationDecision.accept(
                    answered.secret, answered.option_chosen, answered.private_values
                )
            return ConfirmationDecision.pending(confirmation_id)
        needs_secret = request.secret_input is not None
        needs_private = bool(request.private_inputs) or request.private_description
        for channel in self._channels:
            if needs_secret and not channel.collects_secrets:
                continue
            if needs_private and not channel.collects_private_inputs:
                continue
            if channel.available(context):
                decision = await channel.confirm(request, context)
                logger.info(
                    "%s confirmation via %s: %s",
                    request.category.value,
                    type(channel).__name__,
                    "accepted" if decision.accepted else "pending",
                )
                return decision
        raise ConfirmationUnavailableError("no confirmation channel can reach the user")
