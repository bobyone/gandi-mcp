# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""In-memory mail gateways of each offer, an offer resolver and a reference codec."""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.exceptions import GandiNotFoundError
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.capabilities.mail_domain_list_capable import MailDomainListCapable
from gandi_mcp.mail.capabilities.product_catalog_capable import ProductCatalogCapable
from gandi_mcp.mail.capabilities.slot_quota_capable import SlotQuotaCapable
from gandi_mcp.mail.exceptions import MailDomainNotFoundError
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
class FakeLegacyGateway(MailGateway):
    """Mailboxes and forwards kept in lists; pages are slices; calls are counted."""

    mailbox_list: list[Mailbox] = field(default_factory=list)
    forward_list: list[MailForward] = field(default_factory=list)
    slot_list: list[MailboxSlot] = field(default_factory=list)
    calls: list[str] = field(default_factory=list)
    failure: Exception | None = None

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


@dataclass
class FakeCurrentGateway(
    FakeLegacyGateway, MailDomainListCapable, ProductCatalogCapable, SlotQuotaCapable
):
    """The legacy fake, with the capabilities of the current offer."""

    domain_list: list[MailDomain] = field(default_factory=list)
    product_list: list[MailboxProduct] = field(default_factory=list)
    quota_list: list[SlotQuota] = field(default_factory=list)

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
