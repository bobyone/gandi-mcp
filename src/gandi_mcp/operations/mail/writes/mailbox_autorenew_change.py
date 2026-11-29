# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Change of the automatic renewal of a mailbox."""

from collections.abc import Mapping

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.changes.autorenew_change import AutorenewChange
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailTargetWrite
from gandi_mcp.operations.operation_category import OperationCategory


class MailboxAutorenewChange(MailTargetWrite):
    """Turn the automatic renewal of a mailbox on, for 1 or 12 months, or off (D.3).

    A plain write, not confirmed: like a domain renewed automatically, the
    renewals it triggers are charged later by Gandi.
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        reference: MailReference,
        autorenew: AutorenewChange,
    ) -> None:
        super().__init__(services, identity, domain, reference, MailReferenceKind.MAILBOX)
        self._autorenew = autorenew

    @property
    def name(self) -> str:
        return "mail.mailbox_autorenew_set"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.WRITE

    def parameters(self) -> Mapping[str, JsonValue]:
        return {
            **super().parameters(),
            "activated": self._autorenew.activated,
            "months": self._autorenew.duration,
        }

    async def change_target(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> None:
        change = MailboxChange(autorenew=self._autorenew)

        async def update(gateway: MailGateway) -> None:
            await gateway.update_mailbox(access, self.address, change)

        await self._services.selector.run(access, self._domain, update)
