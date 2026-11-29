# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests of the mail orders, with doubles of the gateways, resolver and codec."""

from decimal import Decimal

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.changes.slot_order import SlotOrder
from gandi_mcp.mail.exceptions import InvalidMailInputError, LegacyOrderUnavailableError
from gandi_mcp.mail.mail_gateway_selector import MailGatewaySelector
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.mail_reference_resolver import MailReferenceResolver
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.quotes.mail_quote_request import MailQuoteRequest
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.orders.mail_order import MailOrder
from gandi_mcp.operations.mail.orders.mailbox_renewal import MailboxRenewal
from gandi_mcp.operations.mail.orders.slot_purchase import SlotPurchase
from gandi_mcp.quotes.money import Money
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.fake_gandi_client import FakeGandiClient
from tests.doubles.fake_mail_gateways import (
    FakeCurrentGateway,
    FakeLegacyGateway,
    FakeMailOfferResolver,
    FakeMailReferenceCodec,
)

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")
DOMAIN = DomainName("example.com")
ADA = Address("ada", DOMAIN)
ORGANIZATION = OrganizationId("5a53edc7-b514-416a-98c2-2d477a288eb9")
IDENTITY = "id"


def services(
    offer: MailOffer = MailOffer.CURRENT, mailbox_type: str | None = "premium"
) -> tuple[MailServices, FakeCurrentGateway]:
    legacy, current = FakeLegacyGateway(), FakeCurrentGateway()
    for gateway in (legacy, current):
        gateway.mailbox_list.append(Mailbox(ADA, offer, "uuid-1", mailbox_type=mailbox_type))
    selector = MailGatewaySelector(FakeMailOfferResolver({DOMAIN.value: offer}), [legacy, current])
    codec = FakeMailReferenceCodec()
    return MailServices(selector, codec, MailReferenceResolver(selector, codec)), current


async def prepared(order: MailOrder) -> MailOrder:
    await order.prepare(FakeGandiClient(), Environment.SANDBOX, TOKEN)
    return order


def quote(order: MailOrder) -> Quote:
    request = order.quote_request(ORGANIZATION)
    return Quote(request, Money(Decimal(10), "EUR"), Money(Decimal(8), "EUR"))


async def test_a_mailbox_is_renewed_at_the_price_of_its_type_after_a_dry_run() -> None:
    mail, current = services()
    reference = await FakeMailReferenceCodec().encode(IDENTITY, MailReferenceKind.MAILBOX, ADA)
    renewal = await prepared(MailboxRenewal(mail, IDENTITY, DOMAIN, reference, 12))
    accepted = quote(renewal)
    client = FakeGandiClient()

    checked = await renewal.order(client, Environment.SANDBOX, TOKEN, accepted, dry_run=True)
    ordered = await renewal.order(client, Environment.SANDBOX, TOKEN, accepted)

    assert renewal.quote_request(None) == MailQuoteRequest("premium", 12, 1, None)
    assert renewal.supports_dry_run
    assert renewal.private_description
    assert checked.data == {"status": "success"}
    assert ordered.status == 202
    assert current.writes == [("renew_mailbox", (ADA, 12, ORGANIZATION))]
    assert renewal.describe().message == messages.RENEW_MAILBOX_YEAR
    assert renewal.describe().params == {"address": ADA.value}
    assert renewal.parameters() == {
        "domain": "example.com",
        "reference": reference.value,
        "months": 12,
    }


async def test_a_renewal_is_refused_for_another_reference_or_duration_or_type() -> None:
    mail, _ = services(mailbox_type=None)
    reference = await FakeMailReferenceCodec().encode(IDENTITY, MailReferenceKind.MAILBOX, ADA)
    forward = await FakeMailReferenceCodec().encode(IDENTITY, MailReferenceKind.FORWARD, ADA)
    with pytest.raises(InvalidMailInputError):
        MailboxRenewal(mail, IDENTITY, DOMAIN, forward, 12)
    with pytest.raises(InvalidMailInputError):
        MailboxRenewal(mail, IDENTITY, DOMAIN, reference, 3)
    with pytest.raises(InvalidMailInputError):
        await prepared(MailboxRenewal(mail, IDENTITY, DOMAIN, reference, 1))
    one_month = MailboxRenewal(services()[0], IDENTITY, DOMAIN, reference, 1)
    assert (await prepared(one_month)).describe().message == messages.RENEW_MAILBOX_MONTH


async def test_slots_are_bought_for_the_organization() -> None:
    mail, current = services()
    purchase = await prepared(
        SlotPurchase(mail, IDENTITY, DOMAIN, SlotOrder("standard", 1, 3, autorenew=True))
    )

    await purchase.order(FakeGandiClient(), Environment.SANDBOX, TOKEN, quote(purchase))

    assert purchase.quote_request(ORGANIZATION) == MailQuoteRequest("standard", 1, 3, ORGANIZATION)
    assert not purchase.supports_dry_run
    assert not purchase.private_description
    assert current.writes == [("purchase_slots", (SlotOrder("standard", 1, 3, True), ORGANIZATION))]
    description = purchase.describe()
    assert description.message == messages.PURCHASE_SLOTS_MONTH
    assert description.params == {"count": 3, "mailbox_type": "standard"}
    assert purchase.parameters()["quantity"] == 3
    yearly = SlotPurchase(mail, IDENTITY, DOMAIN, SlotOrder("standard", 12))
    assert yearly.describe().message == messages.PURCHASE_SLOTS_YEAR


async def test_the_legacy_offer_orders_nothing() -> None:
    mail, _ = services(MailOffer.LEGACY)
    reference = await FakeMailReferenceCodec().encode(IDENTITY, MailReferenceKind.MAILBOX, ADA)
    for order in (
        MailboxRenewal(mail, IDENTITY, DOMAIN, reference, 12),
        SlotPurchase(mail, IDENTITY, DOMAIN, SlotOrder("standard", 12)),
    ):
        with pytest.raises(LegacyOrderUnavailableError):
            await prepared(order)
