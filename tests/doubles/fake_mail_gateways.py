# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""In-memory mail gateways of each offer, an offer resolver and a reference codec."""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.exceptions import GandiNotFoundError
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import GandiResponse
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.capabilities.dns_validation_capable import DnsValidationCapable
from gandi_mcp.mail.capabilities.mail_domain_list_capable import MailDomainListCapable
from gandi_mcp.mail.capabilities.mail_order_capable import MailOrderCapable
from gandi_mcp.mail.capabilities.mail_settings_capable import MailSettingsCapable
from gandi_mcp.mail.capabilities.product_catalog_capable import ProductCatalogCapable
from gandi_mcp.mail.capabilities.purge_capable import PurgeCapable
from gandi_mcp.mail.capabilities.slot_quota_capable import SlotQuotaCapable
from gandi_mcp.mail.capabilities.slot_refund_capable import SlotRefundCapable
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.changes.new_mailbox import NewMailbox
from gandi_mcp.mail.changes.slot_order import SlotOrder
from gandi_mcp.mail.exceptions import MailDomainNotFoundError, SlotNotRefundableError
from gandi_mcp.mail.mail_domain import MailDomain
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_offer_resolver import MailOfferResolver
from gandi_mcp.mail.mail_page import MailPage
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_codec import MailReferenceCodec
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.mailbox_product import MailboxProduct
from gandi_mcp.mail.mailbox_slot import MailboxSlot
from gandi_mcp.mail.slot_quota import SlotQuota


@dataclass
class FakeMailGateway(MailGateway):
    """Mailboxes and forwards kept in lists; pages are slices; calls are counted.

    Writes change the lists and are recorded in ``writes`` with their arguments;
    ``free_slot`` is what ``has_free_slot`` answers.
    """

    mailbox_list: list[Mailbox] = field(default_factory=list)
    forward_list: list[MailForward] = field(default_factory=list)
    slot_list: list[MailboxSlot] = field(default_factory=list)
    calls: list[str] = field(default_factory=list)
    failure: Exception | None = None
    writes: list[tuple[str, object]] = field(default_factory=list)
    free_slot: bool | None = True

    @property
    def offer(self) -> MailOffer:
        return MailOffer.LEGACY

    def _called(self, name: str) -> None:
        self.calls.append(name)
        if self.failure is not None:
            raise self.failure

    async def domain(self, access: GandiAccess, domain: DomainName) -> MailDomain:
        self._called("domain")
        return MailDomain(domain, self.offer)

    async def mailboxes(
        self, access: GandiAccess, domain: DomainName, page: PageRequest
    ) -> MailPage[Mailbox]:
        self._called("mailboxes")
        return self._page(self.mailbox_list, lambda item: item.address.domain == domain, page)

    async def mailbox(self, access: GandiAccess, address: Address) -> Mailbox:
        self._called("mailbox")
        for item in self.mailbox_list:
            if item.address == address:
                return item
        raise GandiNotFoundError("unknown")

    async def forwards(
        self, access: GandiAccess, domain: DomainName, page: PageRequest
    ) -> MailPage[MailForward]:
        self._called("forwards")
        return self._page(self.forward_list, lambda item: item.source.domain == domain, page)

    async def slots(self, access: GandiAccess, domain: DomainName) -> tuple[MailboxSlot, ...]:
        self._called("slots")
        return tuple(self.slot_list)

    async def has_free_slot(
        self, access: GandiAccess, domain: DomainName, mailbox_type: str, duration_months: int
    ) -> bool | None:
        self._called("has_free_slot")
        return self.free_slot

    async def create_mailbox(self, access: GandiAccess, mailbox: NewMailbox) -> None:
        self._wrote("create_mailbox", mailbox)
        self.mailbox_list.append(Mailbox(mailbox.address, self.offer, f"id-{len(self.writes)}"))

    async def update_mailbox(
        self, access: GandiAccess, address: Address, change: MailboxChange
    ) -> None:
        await self.mailbox(access, address)
        self._wrote("update_mailbox", (address, change))

    async def delete_mailbox(self, access: GandiAccess, address: Address) -> None:
        found = await self.mailbox(access, address)
        self._wrote("delete_mailbox", address)
        self.mailbox_list.remove(found)

    async def create_forward(
        self, access: GandiAccess, source: Address, destinations: tuple[str, ...]
    ) -> None:
        self._wrote("create_forward", (source, destinations))
        self.forward_list.append(MailForward(source, destinations))

    async def update_forward(
        self, access: GandiAccess, source: Address, destinations: tuple[str, ...]
    ) -> None:
        self._wrote("update_forward", (source, destinations))
        self.forward_list = [
            MailForward(source, destinations) if item.source == source else item
            for item in self.forward_list
        ]

    async def delete_forward(self, access: GandiAccess, source: Address) -> None:
        self._wrote("delete_forward", source)
        self.forward_list = [item for item in self.forward_list if item.source != source]

    @staticmethod
    def _page[T](listed: list[T], kept: Callable[[T], bool], page: PageRequest) -> MailPage[T]:
        """Like a Gandi search: the page is cut first, then the other domains are dropped."""
        start = (page.page - 1) * page.per_page
        window = listed[start : start + page.per_page]
        return MailPage(
            tuple(item for item in window if kept(item)),
            sum(1 for item in listed if kept(item)),
            len(window),
        )

    def _wrote(self, name: str, arguments: object) -> None:
        self._called(name)
        self.writes.append((name, arguments))
        if self.failure is not None:  # pragma: no cover - raised by _called first
            raise self.failure


@dataclass
class FakeLegacyGateway(FakeMailGateway, PurgeCapable, SlotRefundCapable, MailSettingsCapable):
    """The common fake, with the capabilities of the legacy offer."""

    async def purge_mailbox(self, access: GandiAccess, address: Address) -> None:
        await self.mailbox(access, address)
        self._wrote("purge_mailbox", address)

    async def refund_slot(self, access: GandiAccess, domain: DomainName, slot_id: str) -> None:
        if not any(slot.slot_id == slot_id for slot in self.slot_list):
            raise SlotNotRefundableError("unknown")
        self._wrote("refund_slot", slot_id)

    async def change_settings(
        self, access: GandiAccess, domain: DomainName, antispam: str, dkim: str
    ) -> None:
        self._wrote("change_settings", (antispam, dkim))


@dataclass
class FakeCurrentGateway(
    FakeMailGateway,
    MailDomainListCapable,
    ProductCatalogCapable,
    SlotQuotaCapable,
    DnsValidationCapable,
    MailOrderCapable,
):
    """The common fake, with the capabilities of the current offer.

    Orders answer ``order_status`` (a dry run answers ``dry_run_answer``).
    """

    domain_list: list[MailDomain] = field(default_factory=list)
    product_list: list[MailboxProduct] = field(default_factory=list)
    quota_list: list[SlotQuota] = field(default_factory=list)
    order_status: int = 202
    dry_run_answer: GandiResponse = field(
        default_factory=lambda: GandiResponse(200, {"status": "success"})
    )

    @property
    def offer(self) -> MailOffer:
        return MailOffer.CURRENT

    async def mail_domains(self, access: GandiAccess) -> tuple[MailDomain, ...]:
        self._called("mail_domains")
        return tuple(self.domain_list)

    async def products(self, access: GandiAccess) -> tuple[MailboxProduct, ...]:
        self._called("products")
        return tuple(self.product_list)

    async def slot_quotas(self, access: GandiAccess) -> tuple[SlotQuota, ...]:
        self._called("slot_quotas")
        return tuple(self.quota_list)

    async def validate_dns(
        self, access: GandiAccess, domain: DomainName, records: tuple[str, ...]
    ) -> None:
        self._wrote("validate_dns", records)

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
        if dry_run:
            self._called("renew_mailbox_check")
            return self.dry_run_answer
        self._wrote("renew_mailbox", (address, duration_months, organization))
        return GandiResponse(self.order_status, {"message": "ok"})

    async def purchase_slots(
        self, access: GandiAccess, order: SlotOrder, organization: OrganizationId | None
    ) -> GandiResponse:
        self._wrote("purchase_slots", (order, organization))
        return GandiResponse(self.order_status, {"message": "ok"})


@dataclass
class FakeMailOfferResolver(MailOfferResolver):
    """Offers by domain name; ``after_forget`` replaces an offer once forgotten."""

    offers: dict[str, MailOffer] = field(default_factory=dict)
    after_forget: dict[str, MailOffer] = field(default_factory=dict)
    forgotten: list[str] = field(default_factory=list)

    async def offer(self, access: GandiAccess, domain: DomainName) -> MailOffer:
        try:
            return self.offers[domain.value]
        except KeyError as error:
            raise MailDomainNotFoundError("no mail") from error

    def forget(self, access: GandiAccess, domain: DomainName) -> None:
        self.forgotten.append(domain.value)
        if domain.value in self.after_forget:
            self.offers[domain.value] = self.after_forget.pop(domain.value)


class FakeMailReferenceCodec(MailReferenceCodec):
    """A deterministic reference from a hash, without any key."""

    async def encode(
        self, identity: str, kind: MailReferenceKind, address: Address
    ) -> MailReference:
        digest = hashlib.sha256(f"{identity}|{address.value.casefold()}".encode()).digest()
        letters = "".join("abcdefghijklmnopqrstuvwxyz234567"[byte % 32] for byte in digest[:26])
        return MailReference(f"{kind.value}-{letters}")
