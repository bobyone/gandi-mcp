# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read of one mail domain: its offer, its DNS state or its mail settings."""

from collections.abc import Mapping

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.mail_domain import MailDomain
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.views.mail_view import MailView
from gandi_mcp.operations.mail.mail_read import MailRead
from gandi_mcp.operations.mail.mail_services import MailServices


class MailDomainRead(MailRead):
    """Detect the offer of the domain, then read its details from that offer."""

    def __init__(
        self, services: MailServices, view: MailView, identity: str, domain: DomainName
    ) -> None:
        super().__init__(services, view, identity)
        self._domain = domain

    @property
    def name(self) -> str:
        return "mail.domain"

    def parameters(self) -> Mapping[str, JsonValue]:
        return {"domain": self._domain.value}

    async def read(self, access: GandiAccess) -> tuple[JsonValue, int | None]:
        async def details(gateway: MailGateway) -> MailDomain:
            return await gateway.domain(access, self._domain)

        found = await self._services.selector.run(access, self._domain, details)
        return self._view.domain(found), None
