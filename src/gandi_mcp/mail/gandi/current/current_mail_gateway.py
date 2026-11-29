# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Gateway to the current mail offer (Gandi Mailbox API)."""

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.exceptions import InvalidDomainNameError
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_client import QueryValue
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.capabilities.dns_validation_capable import DnsValidationCapable
from gandi_mcp.mail.capabilities.mail_domain_list_capable import MailDomainListCapable
from gandi_mcp.mail.capabilities.mail_order_capable import MailOrderCapable
from gandi_mcp.mail.capabilities.product_catalog_capable import ProductCatalogCapable
from gandi_mcp.mail.capabilities.slot_quota_capable import SlotQuotaCapable
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.changes.new_mailbox import NewMailbox
from gandi_mcp.mail.changes.slot_order import SlotOrder
from gandi_mcp.mail.dns_state import DnsState
from gandi_mcp.mail.gandi.current import current_mail_endpoints as endpoints
from gandi_mcp.mail.gandi.gandi_bodies import change_body
from gandi_mcp.mail.gandi.gandi_values import (
    Wire,
    address,
    boolean,
    integer,
    items,
    mapping,
    money,
    parsed,
    text,
    texts,
)
from gandi_mcp.mail.mail_domain import MailDomain
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_page import MailPage
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.mailbox_product import MailboxProduct
from gandi_mcp.mail.mailbox_slot import MailboxSlot
from gandi_mcp.mail.product_price import ProductPrice
from gandi_mcp.mail.responder import Responder
from gandi_mcp.mail.slot_count import SlotCount
from gandi_mcp.mail.slot_quota import SlotQuota


def _responder(wire: Wire) -> Responder | None:
    """The responder: an object when it is set; in a detail (which lists the aliases),
    its absence means it is off; in a list, it is unknown."""
    value = wire.get("responder")
    if isinstance(value, dict):
        return Responder(
            True,
            text(value.get("message")),
            text(value.get("starts_at")),
            text(value.get("ends_at")),
        )
    return Responder(False) if "aliases" in wire else None


def _mailbox(wire: Wire) -> Mailbox | None:
    found = address(wire.get("address"))
    uuid = text(wire.get("uuid"))
    if found is None or uuid is None:
        return None
    aliases = wire.get("aliases")
    return Mailbox(
        found,
        MailOffer.CURRENT,
        uuid,
        mailbox_type=text(mapping(wire.get("config")).get("name")),
        quota=integer(wire.get("quota")),
        quota_used=integer(wire.get("quota_used")),
        expires_at=text(wire.get("expires_at")),
        autorenew=isinstance(wire.get("autorenew"), dict) if "autorenew" in wire else None,
        alias_count=len(texts(aliases)) if isinstance(aliases, list) else None,
        aliases=texts(aliases) if isinstance(aliases, list) else None,
        responder=_responder(wire),
        antispam=boolean(wire.get("antispam")),
        issues=texts(wire.get("issues")),
    )


def _slot(wire: Wire) -> MailboxSlot | None:
    uuid = text(wire.get("uuid"))
    if uuid is None:
        return None
    refund = mapping(wire.get("refund_info"))
    return MailboxSlot(
        uuid,
        mailbox_type=text(mapping(wire.get("config")).get("name")),
        expires_at=text(wire.get("expires_at")),
        refundable=boolean(wire.get("refundable")),
        refund=money(refund.get("price"), refund.get("currency")),
    )


def _price(wire: Wire) -> ProductPrice | None:
    unit = text(wire.get("duration_unit"))
    low, high = integer(wire.get("min_duration")), integer(wire.get("max_duration"))
    before = money(wire.get("price_before_taxes"), wire.get("currency"))
    after = money(wire.get("price_after_taxes"), wire.get("currency"))
    if unit is None or low is None or high is None or before is None or after is None:
        return None
    return ProductPrice(unit, low, high, before, after)


def _product(wire: Wire) -> MailboxProduct | None:
    name = text(wire.get("config_name"))
    if name is None:
        return None
    prices = parsed(items(wire.get("prices")), _price, "prices")
    return MailboxProduct(name, text(wire.get("label")), prices)


def _count(value: JsonValue) -> SlotCount:
    wire = mapping(value)
    return SlotCount(
        integer(wire.get("total")), integer(wire.get("used")), integer(wire.get("available"))
    )


def _quota(wire: Wire) -> SlotQuota | None:
    name = text(wire.get("config_name"))
    if name is None:
        return None
    return SlotQuota(
        name,
        text(wire.get("label")),
        text(wire.get("quota")),
        _count(wire.get("monthly")),
        _count(wire.get("annually")),
    )


def _sharing(organization: OrganizationId | None) -> dict[str, QueryValue] | None:
    """The ``sharing_id`` of the paying organization, if one is given."""
    return {"sharing_id": str(organization)} if organization is not None else None


def _domain(wire: Wire) -> MailDomain | None:
    try:
        name = DomainName(text(wire.get("fqdn")) or "")
    except InvalidDomainNameError:
        return None
    return MailDomain(
        name, MailOffer.CURRENT, free_slots=integer(wire.get("available_free_slots_count"))
    )


class CurrentMailGateway(
    MailGateway,
    MailDomainListCapable,
    ProductCatalogCapable,
    SlotQuotaCapable,
    DnsValidationCapable,
    MailOrderCapable,
):
    """The Mailbox API: mailboxes by address, forwards and slots of the organization.

    A mailbox or a mail forward is designated by its address in the path. Mail
    forwards are listed for the whole organization: the domain's are found by a
    search on the domain, then kept by the domain of their source. Free slots are
    told by the slot quota of their type and paid period.
    """

    @property
    def offer(self) -> MailOffer:
        return MailOffer.CURRENT

    async def mail_domains(self, access: GandiAccess) -> tuple[MailDomain, ...]:
        found: list[MailDomain] = []
        for wire in await self._all(access, endpoints.DOMAINS):
            for fqdn in items(wire.get("fqdns")):
                domain = _domain(fqdn)
                if domain is not None:
                    found.append(domain)
        return tuple(found)

    async def domain(self, access: GandiAccess, domain: DomainName) -> MailDomain:
        data = mapping((await self._get(access, endpoints.domain(domain.value))).data)
        expected = tuple(
            (key, texts(entry.get("values")))
            for entry in items(data.get("configuration"))
            if (key := text(entry.get("key"))) is not None
        )
        dns = DnsState(
            boolean(data.get("mx")),
            boolean(data.get("spf")),
            boolean(data.get("dkim")),
            boolean(data.get("txt")),
            text(data.get("date_last_validation")),
            expected,
        )
        return MailDomain(domain, MailOffer.CURRENT, dns=dns)

    async def mailboxes(
        self, access: GandiAccess, domain: DomainName, page: PageRequest
    ) -> MailPage[Mailbox]:
        response = await self._get(
            access,
            endpoints.MAILBOXES,
            {"domain_part": domain.value, "sort_by": "local_part", **page.query()},
        )
        wires = items(response.data)
        found = parsed(wires, _mailbox, "mailboxes")
        return MailPage(
            tuple(item for item in found if item.address.domain == domain),
            response.total_count,
            len(wires),
        )

    async def mailbox(self, access: GandiAccess, address: Address) -> Mailbox:
        response = await self._get(access, endpoints.mailbox(address.value))
        found = _mailbox(mapping(response.data))
        if found is None or found.address.value.casefold() != address.value.casefold():
            raise GandiUnexpectedResponseError("Gandi returned another mailbox")
        return found

    async def forwards(
        self, access: GandiAccess, domain: DomainName, page: PageRequest
    ) -> MailPage[MailForward]:
        response = await self._get(
            access,
            endpoints.FORWARDS,
            {"search": domain.value, "sort_by": "source", **page.query()},
        )

        def forward(wire: Wire) -> MailForward | None:
            source = address(wire.get("source"), domain)
            if source is None:
                return None
            return MailForward(source, texts(wire.get("destinations")))

        wires = items(response.data)
        found = parsed(wires, forward, "mail forwards")
        kept = tuple(item for item in found if item.source.domain == domain)
        return MailPage(kept, response.total_count if len(kept) == len(found) else None, len(wires))

    async def slots(self, access: GandiAccess, domain: DomainName) -> tuple[MailboxSlot, ...]:
        return parsed(await self._all(access, endpoints.SLOTS), _slot, "slots")

    async def products(self, access: GandiAccess) -> tuple[MailboxProduct, ...]:
        data = (await self._get(access, endpoints.PRODUCTS)).data
        return parsed(items(data), _product, "mailbox products")

    async def slot_quotas(self, access: GandiAccess) -> tuple[SlotQuota, ...]:
        data = (await self._get(access, endpoints.QUOTAS)).data
        return parsed(items(data), _quota, "slot quotas")

    async def has_free_slot(
        self, access: GandiAccess, domain: DomainName, mailbox_type: str, duration_months: int
    ) -> bool | None:
        for quota in await self.slot_quotas(access):
            if quota.mailbox_type != mailbox_type:
                continue
            count = quota.monthly if duration_months == 1 else quota.annually
            if count.total is None or count.used is None:
                return None
            return count.total > count.used
        return False

    async def create_mailbox(self, access: GandiAccess, mailbox: NewMailbox) -> None:
        body: dict[str, JsonValue] = {
            "email": mailbox.address.value,
            "config_name": mailbox.mailbox_type,
            "password": mailbox.password.reveal(),
            "duration_month": mailbox.duration_months,
        }
        if mailbox.aliases:
            body["aliases"] = list(mailbox.aliases)
        await self._send(access, "POST", endpoints.MAILBOXES, body)

    async def update_mailbox(
        self, access: GandiAccess, address: Address, change: MailboxChange
    ) -> None:
        body = change_body(change, "activated")
        await self._send(access, "PATCH", endpoints.mailbox(address.value), body)

    async def delete_mailbox(self, access: GandiAccess, address: Address) -> None:
        await self._send(access, "DELETE", endpoints.mailbox(address.value))

    async def create_forward(
        self, access: GandiAccess, source: Address, destinations: tuple[str, ...]
    ) -> None:
        body: JsonValue = {"source": source.value, "destinations": list(destinations)}
        await self._send(access, "POST", endpoints.FORWARDS, body)

    async def update_forward(
        self, access: GandiAccess, source: Address, destinations: tuple[str, ...]
    ) -> None:
        body: JsonValue = {"destinations": list(destinations)}
        await self._send(access, "PUT", endpoints.forward(source.value), body)

    async def delete_forward(self, access: GandiAccess, source: Address) -> None:
        await self._send(access, "DELETE", endpoints.forward(source.value))

    async def validate_dns(
        self, access: GandiAccess, domain: DomainName, records: tuple[str, ...]
    ) -> None:
        body: JsonValue = {"records_to_validate": list(records)}
        await self._send(access, "POST", endpoints.validation(domain.value), body)

    @property
    def renewal_dry_run(self) -> bool:
        return True

    async def renew_mailbox(
        self,
        access: GandiAccess,
        address: Address,
        duration_months: int,
        organization: OrganizationId | None,
        *,
        dry_run: bool = False,
    ) -> GandiResponse:
        return await access.client.request(
            access.environment,
            access.token,
            "POST",
            endpoints.renewal(address.value),
            query=_sharing(organization),
            body={"duration": duration_months},
            dry_run=dry_run,
        )

    async def purchase_slots(
        self, access: GandiAccess, order: SlotOrder, organization: OrganizationId | None
    ) -> GandiResponse:
        body: JsonValue = {
            "config_name": order.mailbox_type,
            "duration_month": order.duration_months,
            "quantity": order.quantity,
            "autorenew": order.autorenew,
        }
        return await access.client.request(
            access.environment,
            access.token,
            "POST",
            endpoints.PRODUCTS,
            query=_sharing(organization),
            body=body,
        )

    async def _send(
        self, access: GandiAccess, method: str, path: tuple[str, ...], body: JsonValue = None
    ) -> GandiResponse:
        return await access.client.request(
            access.environment, access.token, method, path, body=body
        )

    async def _get(
        self,
        access: GandiAccess,
        path: tuple[str, ...],
        query: dict[str, QueryValue] | None = None,
    ) -> GandiResponse:
        return await access.client.request(
            access.environment, access.token, "GET", path, query=query
        )

    async def _all(self, access: GandiAccess, path: tuple[str, ...]) -> list[Wire]:
        """Every item of a list, page after page, up to ``MAX_PAGES`` pages."""
        found: list[Wire] = []
        for number in range(1, endpoints.MAX_PAGES + 1):
            page = PageRequest(number, endpoints.MAX_PER_PAGE)
            response = await self._get(access, path, dict(page.query()))
            batch = items(response.data)
            found.extend(batch)
            if len(batch) < endpoints.MAX_PER_PAGE:
                break
        return found
