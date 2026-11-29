# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of a read of the Gandi mail, presented by a view."""

from abc import abstractmethod

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.views.mail_view import MailView
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.operation import Operation
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


class MailRead(Operation):
    """A read operation that calls the mail gateways, not a single endpoint.

    Its result is what ``view`` shows of the entities read: the model view never
    holds an address (ADR 20).
    """

    def __init__(self, services: MailServices, view: MailView, identity: str) -> None:
        """``identity`` is the stable identity of the account, for the mail references."""
        self._services = services
        self._view = view
        self._identity = identity

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.READ

    def describe(self) -> LocalizedText:
        return LocalizedText(Message(self.name))

    async def execute(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        data, total = await self.read(GandiAccess(client, environment, token))
        return GandiResponse(200, data, total_count=total)

    @abstractmethod
    async def read(self, access: GandiAccess) -> tuple[JsonValue, int | None]:
        """The data to show and, for a list, the total number of items if known.

        Raises:
            MailError, GandiError, SecretStoreError.
        """

    async def shown_mailbox(self, mailbox: Mailbox) -> JsonValue:
        """A mailbox as the view shows it, with its mail reference."""
        reference = await self._services.codec.encode(
            self._identity, MailReferenceKind.MAILBOX, mailbox.address
        )
        return self._view.mailbox(mailbox, reference)

    async def shown_forward(self, forward: MailForward) -> JsonValue:
        """A mail forward as the view shows it, with its mail reference."""
        reference = await self._services.codec.encode(
            self._identity, MailReferenceKind.FORWARD, forward.source
        )
        return self._view.forward(forward, reference)
