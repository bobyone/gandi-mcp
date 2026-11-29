# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Deletion of a mailbox and of all its content."""

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailTargetWrite
from gandi_mcp.operations.operation_category import OperationCategory


class MailboxDeletion(MailTargetWrite):
    """Delete a mailbox for good (algorithm E.1); its slot becomes free."""

    def __init__(
        self, services: MailServices, identity: str, domain: DomainName, reference: MailReference
    ) -> None:
        super().__init__(services, identity, domain, reference, MailReferenceKind.MAILBOX)

    @property
    def name(self) -> str:
        return "mail.mailbox_delete"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.DESTRUCTIVE

    @property
    def description(self) -> Message:
        return messages.DELETE_MAILBOX

    async def change_target(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> None:
        async def delete(gateway: MailGateway) -> None:
            await gateway.delete_mailbox(access, self.address)

        await self._services.selector.run(access, self._domain, delete)
