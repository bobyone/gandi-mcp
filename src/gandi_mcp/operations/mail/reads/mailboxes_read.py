# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read of a page of the mailboxes of a domain."""

from collections.abc import Mapping

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_page import MailPage
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.views.mail_view import MailView
from gandi_mcp.operations.mail.mail_read import MailRead
from gandi_mcp.operations.mail.mail_services import MailServices


class MailboxesRead(MailRead):
    """The mailboxes of a page, each with its mail reference."""

    def __init__(
        self,
        services: MailServices,
        view: MailView,
        identity: str,
        domain: DomainName,
        page: PageRequest,
    ) -> None:
        super().__init__(services, view, identity)
        self._domain = domain
        self._page = page

    @property
    def name(self) -> str:
        return "mail.mailboxes"

    def parameters(self) -> Mapping[str, JsonValue]:
        return {"domain": self._domain.value, **self._page.query()}

    async def read(self, access: GandiAccess) -> tuple[JsonValue, int | None]:
        async def listing(gateway: MailGateway) -> MailPage[Mailbox]:
            return await gateway.mailboxes(access, self._domain, self._page)

        page = await self._services.selector.run(access, self._domain, listing)
        return [await self.shown_mailbox(item) for item in page.items], page.total
