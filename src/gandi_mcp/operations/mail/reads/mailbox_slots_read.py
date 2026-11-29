# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read of the mailbox slots a domain can use."""

from collections.abc import Mapping

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mailbox_slot import MailboxSlot
from gandi_mcp.mail.views.mail_view import MailView
from gandi_mcp.operations.mail.mail_read import MailRead
from gandi_mcp.operations.mail.mail_services import MailServices


class MailboxSlotsRead(MailRead):
    """The domain's slots (legacy offer) or the organization's (current offer)."""

    def __init__(
        self, services: MailServices, view: MailView, identity: str, domain: DomainName
    ) -> None:
        super().__init__(services, view, identity)
        self._domain = domain

    @property
    def name(self) -> str:
        return "mail.slots"

    def parameters(self) -> Mapping[str, JsonValue]:
        return {"domain": self._domain.value}

    async def read(self, access: GandiAccess) -> tuple[JsonValue, int | None]:
        async def listing(gateway: MailGateway) -> tuple[MailboxSlot, ...]:
            return await gateway.slots(access, self._domain)

        slots = await self._services.selector.run(access, self._domain, listing)
        return [self._view.slot(slot) for slot in slots], len(slots)
