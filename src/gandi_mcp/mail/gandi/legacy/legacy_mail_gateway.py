# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Gateway to the legacy mail offer (Gandi Email API, deprecated)."""

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.exceptions import GandiNotFoundError
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_client import QueryValue
from gandi_mcp.gandi.gandi_response import GandiResponse
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.gandi.gandi_values import (
    Wire,
    address,
    boolean,
    integer,
    items,
    mapping,
    parsed,
    text,
    texts,
)
from gandi_mcp.mail.gandi.legacy import legacy_mail_endpoints as endpoints
from gandi_mcp.mail.mail_domain import MailDomain
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_page import MailPage
from gandi_mcp.mail.mail_settings import MailSettings
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.mailbox_slot import MailboxSlot
from gandi_mcp.mail.responder import Responder

TO_CONVERT = "to_convert"
"""Issue of a free mailbox that must be renewed to become a paid one."""


def _mailbox(wire: Wire, domain: DomainName) -> Mailbox | None:
    found = address(wire.get("address"), domain)
    mailbox_id = text(wire.get("id"))
    if found is None or mailbox_id is None or found.domain != domain:
        return None
    responder = wire.get("responder")
    aliases = wire.get("aliases")
    return Mailbox(
        found,
        MailOffer.LEGACY,
        mailbox_id,
        mailbox_type=text(wire.get("mailbox_type")),
        quota_used=integer(wire.get("quota_used")),
        expires_at=text(wire.get("expires_at")),
        autorenew=boolean(mapping(wire.get("autorenew")).get("enabled")),
        alias_count=(
            integer(wire.get("alias_count"))
            if "alias_count" in wire
            else len(texts(aliases))
            if isinstance(aliases, list)
            else None
        ),
        aliases=texts(aliases) if isinstance(aliases, list) else None,
        responder=(
            Responder(
                boolean(responder.get("enabled")) is True,
                text(responder.get("message")),
                text(responder.get("starts_at")),
                text(responder.get("ends_at")),
            )
            if isinstance(responder, dict)
            else None
        ),
        antispam=boolean(wire.get("antispam")),
        issues=(TO_CONVERT,) if wire.get(TO_CONVERT) is True else (),
    )


def _slot(wire: Wire) -> MailboxSlot | None:
    slot_id = integer(wire.get("id"))
    if slot_id is None:
        return None
    return MailboxSlot(
        str(slot_id),
        mailbox_type=text(wire.get("mailbox_type")),
        state=text(wire.get("status")),
        refundable=boolean(wire.get("refundable")),
    )


class LegacyMailGateway(MailGateway):
    """The Email API: everything is under the domain; a mailbox has a UUID.

    A mailbox given by its address is found by its login (exact local part), then
    read by its UUID. The API lists no domain: a legacy mail domain must be named.
    """

    @property
    def offer(self) -> MailOffer:
        return MailOffer.LEGACY

    async def domain(self, access: GandiAccess, domain: DomainName) -> MailDomain:
        data = mapping((await self._get(access, endpoints.offer(domain.value))).data)
        settings = MailSettings(
            text(data.get("antispam")), text(data.get("dkim")), integer(data.get("version"))
        )
        return MailDomain(domain, MailOffer.LEGACY, settings=settings)

    async def mailboxes(
        self, access: GandiAccess, domain: DomainName, page: PageRequest
    ) -> MailPage[Mailbox]:
        response = await self._get(access, endpoints.mailboxes(domain.value), dict(page.query()))
        wires = items(response.data)
        found = parsed(wires, lambda wire: _mailbox(wire, domain), "mailboxes")
        return MailPage(found, response.total_count, len(wires))

    async def mailbox(self, access: GandiAccess, address: Address) -> Mailbox:
        domain = address.domain
        listed = await self._get(
            access, endpoints.mailboxes(domain.value), {"login": address.local_part}
        )
        wanted = address.value.casefold()
        for wire in items(listed.data):
            summary = _mailbox(wire, domain)
            if summary is not None and summary.address.value.casefold() == wanted:
                detail = await self._get(access, endpoints.mailbox(domain.value, summary.gandi_id))
                full = _mailbox(mapping(detail.data), domain)
                if full is not None:
                    return full
        raise GandiNotFoundError("the mailbox does not exist")

    async def forwards(
        self, access: GandiAccess, domain: DomainName, page: PageRequest
    ) -> MailPage[MailForward]:
        response = await self._get(
            access, endpoints.forwards(domain.value), {"sort_by": "source", **page.query()}
        )

        def forward(wire: Wire) -> MailForward | None:
            source = address(wire.get("source"), domain)
            if source is None or source.domain != domain:
                return None
            return MailForward(source, texts(wire.get("destinations")))

        wires = items(response.data)
        return MailPage(parsed(wires, forward, "mail forwards"), response.total_count, len(wires))

    async def slots(self, access: GandiAccess, domain: DomainName) -> tuple[MailboxSlot, ...]:
        data = (await self._get(access, endpoints.slots(domain.value))).data
        return parsed(items(data), _slot, "slots")

    async def _get(
        self,
        access: GandiAccess,
        path: tuple[str, ...],
        query: dict[str, QueryValue] | None = None,
    ) -> GandiResponse:
        return await access.client.request(
            access.environment, access.token, "GET", path, query=query
        )
