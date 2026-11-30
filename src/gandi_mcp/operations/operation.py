# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of an operation: one call to Gandi on behalf of an account (Command)."""

import json
from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.confirmation_option import ConfirmationOption
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.secrets.secret_value import SecretValue


class Operation(ABC):
    """A Gandi call with its category and its description, run by the executor.

    Subclasses validate their parameters in their constructor.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable identifier of the operation, for example ``domain.renew``."""

    @property
    @abstractmethod
    def category(self) -> OperationCategory:
        """Read, write, destructive or billable."""

    @abstractmethod
    def parameters(self) -> Mapping[str, JsonValue]:
        """The parameters that define what the operation does."""

    @abstractmethod
    def describe(self) -> LocalizedText:
        """Readable description, shown when the user is asked to confirm."""

    def inputs(self) -> tuple[ConfirmationInput, ...]:
        """The values the user types with the confirmation, none by default.

        One secret at most (ADR 11) and private inputs with distinct keys (ADR 17).
        An operation asking for any is always confirmed, whatever its category.
        """
        return ()

    def validate_inputs(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        """Check the typed values: the problems to show, none when they suit (default).

        The local page asks again while there are problems; the executor checks once
        more before running the operation (ADR 17).
        """
        return ()

    @property
    def needs_confirmation(self) -> bool:
        """Whether the operation requires confirmation even without typed inputs."""
        return self.category.needs_confirmation

    @property
    def private_description(self) -> bool:
        """Whether :meth:`describe` shows private data, such as an address (ADR 22).

        Its confirmation is then only asked outside the model (the local page).
        False by default.
        """
        return False

    def confirmation_option(self) -> ConfirmationOption | None:
        """A yes or no choice offered with the confirmation, or ``None`` (default).

        Only meaningful for a confirmed operation (ADR 14).
        """
        return None

    async def prepare(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        """Read what the confirmation must describe, before :meth:`describe`.

        Called by the executor before asking a confirmation, never on resume (the
        order executor calls it on every call, before the quote); it must
        not change anything. Does nothing by default (ADR 14).

        Raises:
            GandiError: if Gandi refuses or cannot be reached (no confirmation is asked).
        """
        return None

    async def check(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> GandiResponse | None:
        """Check the operation without performing it (Gandi dry run), when possible.

        Returns ``None`` (default) when Gandi offers no dry run for it.
        """
        return None

    @abstractmethod
    async def execute(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        """Call Gandi, with what the user gave with the confirmation, if any.

        ``answer`` carries the typed secret, the private inputs and the option
        choice (ADR 11, ADR 14, ADR 17).

        Raises:
            GandiError: if Gandi refuses or cannot be reached.
        """

    def subject(self) -> str:
        """Fingerprint of the operation and its parameters, for confirmations."""
        return self.name + ":" + json.dumps(self.parameters(), sort_keys=True, default=str)
