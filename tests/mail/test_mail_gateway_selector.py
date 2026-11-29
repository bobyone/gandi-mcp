# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the choice of the mail gateway and of the reference resolution, with doubles."""

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.exceptions import GandiNotFoundError, GandiValidationError
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.capabilities.product_catalog_capable import ProductCatalogCapable
from gandi_mcp.mail.exceptions import MailReferenceNotFoundError, OfferOperationUnavailableError
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_gateway_selector import MailGatewaySelector
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_page import MailPage
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.mail_reference_resolver import MailReferenceResolver
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.fake_gandi_client import FakeGandiClient
from tests.doubles.fake_mail_gateways import (
    FakeCurrentGateway,
    FakeLegacyGateway,
    FakeMailOfferResolver,
    FakeMailReferenceCodec,
)

pytestmark = pytest.mark.anyio

ACCESS = GandiAccess(
    FakeGandiClient(), Environment.SANDBOX, PersonalAccessToken("pat_sandbox_0123456789")
)
DOMAIN = DomainName("example.com")


def mailbox(local: str) -> Mailbox:
    return Mailbox(Address(local, DOMAIN), MailOffer.LEGACY, f"id-{local}")


def setup(
    offers: dict[str, MailOffer] | None = None,
) -> tuple[MailGatewaySelector, FakeLegacyGateway, FakeCurrentGateway, FakeMailOfferResolver]:
    legacy, current = FakeLegacyGateway(), FakeCurrentGateway()
    resolver = FakeMailOfferResolver(
        offers if offers is not None else {DOMAIN.value: MailOffer.LEGACY}
    )
    return MailGatewaySelector(resolver, [legacy, current]), legacy, current, resolver


async def test_the_gateway_of_the_offer_of_the_domain_is_given() -> None:
    selector, legacy, current, _ = setup()

    assert await selector.gateway(ACCESS, DOMAIN) is legacy
    assert selector.for_offer(MailOffer.CURRENT) is current
    assert selector.capability(current, ProductCatalogCapable) is current
    with pytest.raises(OfferOperationUnavailableError):
        selector.capability(legacy, ProductCatalogCapable)


async def test_a_refusal_triggers_one_new_detection() -> None:
    selector, legacy, current, resolver = setup()
    legacy.failure = GandiValidationError("v4 domain")
    resolver.after_forget[DOMAIN.value] = MailOffer.CURRENT

    async def read(gateway: MailGateway) -> MailPage[Mailbox]:
        return await gateway.mailboxes(ACCESS, DOMAIN, PageRequest())

    await selector.run(ACCESS, DOMAIN, read)

    assert resolver.forgotten == [DOMAIN.value]
    assert legacy.calls == ["mailboxes"]
    assert current.calls == ["mailboxes"]


async def test_a_refusal_on_the_same_offer_is_raised() -> None:
    selector, legacy, _, resolver = setup()
    legacy.failure = GandiNotFoundError("unknown")

    async def read(gateway: MailGateway) -> MailPage[Mailbox]:
        return await gateway.mailboxes(ACCESS, DOMAIN, PageRequest())

    with pytest.raises(GandiNotFoundError):
        await selector.run(ACCESS, DOMAIN, read)
    assert resolver.forgotten == [DOMAIN.value]


async def test_references_are_resolved_across_pages_and_kept() -> None:
    selector, legacy, _, _ = setup()
    legacy.mailbox_list = [mailbox(f"user{index:03}") for index in range(150)]
    legacy.forward_list = [MailForward(Address("sales", DOMAIN), ("a@b.org",))]
    codec = FakeMailReferenceCodec()
    resolver = MailReferenceResolver(selector, codec)
    last = legacy.mailbox_list[-1].address
    wanted = await codec.encode("id", MailReferenceKind.MAILBOX, last)
    forward = await codec.encode("id", MailReferenceKind.FORWARD, Address("sales", DOMAIN))

    assert await resolver.resolve(ACCESS, "id", DOMAIN, wanted) == last
    assert await resolver.resolve(ACCESS, "id", DOMAIN, wanted) == last
    assert await resolver.resolve(ACCESS, "id", DOMAIN, forward) == Address("sales", DOMAIN)
    assert legacy.calls == ["mailboxes", "mailboxes", "forwards"]


async def test_a_full_page_with_items_of_another_domain_is_followed() -> None:
    selector, legacy, _, _ = setup()
    other = DomainName("sub.example.com")
    legacy.forward_list = [
        MailForward(Address(f"f{index:03}", other if index < 3 else DOMAIN), ("a@b.org",))
        for index in range(101)
    ]
    codec = FakeMailReferenceCodec()
    resolver = MailReferenceResolver(selector, codec)
    last = legacy.forward_list[-1].source
    wanted = await codec.encode("id", MailReferenceKind.FORWARD, last)

    assert await resolver.resolve(ACCESS, "id", DOMAIN, wanted) == last
    assert legacy.calls == ["forwards", "forwards"]


async def test_an_unknown_reference_lists_again_then_is_refused() -> None:
    selector, legacy, _, _ = setup()
    legacy.mailbox_list = [mailbox("ada")]
    codec = FakeMailReferenceCodec()
    resolver = MailReferenceResolver(selector, codec)
    other = await codec.encode("other account", MailReferenceKind.MAILBOX, Address("ada", DOMAIN))

    with pytest.raises(MailReferenceNotFoundError):
        await resolver.resolve(ACCESS, "id", DOMAIN, other)
    legacy.mailbox_list.append(mailbox("bob"))
    bob = await codec.encode("id", MailReferenceKind.MAILBOX, Address("bob", DOMAIN))

    assert await resolver.resolve(ACCESS, "id", DOMAIN, bob) == Address("bob", DOMAIN)


async def test_an_address_in_use_is_seen_after_a_write() -> None:
    selector, legacy, _, _ = setup()
    legacy.mailbox_list = [mailbox("ada")]
    legacy.forward_list = [MailForward(Address("sales", DOMAIN), ("a@b.org",))]
    resolver = MailReferenceResolver(selector, FakeMailReferenceCodec())

    assert await resolver.in_use(ACCESS, "id", Address("ada", DOMAIN))
    assert await resolver.in_use(ACCESS, "id", Address("sales", DOMAIN))
    assert not await resolver.in_use(ACCESS, "id", Address("bob", DOMAIN))
    legacy.mailbox_list.append(mailbox("bob"))
    assert await resolver.in_use(ACCESS, "id", Address("bob", DOMAIN))
