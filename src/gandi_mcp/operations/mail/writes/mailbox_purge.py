# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Purge of the content of a mailbox (legacy offer)."""

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.capabilities.purge_capable import PurgeCapable
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailTargetWrite
from gandi_mcp.operations.operation_category import OperationCategory


class MailboxPurge(MailTargetWrite):
    """Delete all the messages of a mailbox, which is kept (algorithm E.2).

    Only the legacy offer purges: the current one is refused before the
    confirmation (``OfferOperationUnavailableError``).
    """

    def __init__(
        self, services: MailServices, identity: str, domain: DomainName, reference: MailReference
    ) -> None:
        super().__init__(services, identity, domain, reference, MailReferenceKind.MAILBOX)

    @property
    def name(self) -> str:
        return "mail.mailbox_purge"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.DESTRUCTIVE

    @property
    def description(self) -> Message:
        return messages.PURGE_MAILBOX

    async def read_target(self, access: GandiAccess) -> None:
        self._services.selector.capability(await self.gateway(access), PurgeCapable)

    async def change_target(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> None:
        purger = self._services.selector.capability(await self.gateway(access), PurgeCapable)
        await purger.purge_mailbox(access, self.address)
