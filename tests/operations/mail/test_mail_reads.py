# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests of the mail reads, with doubles of the gateways, resolver and codec."""

from decimal import Decimal
from typing import Any

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.exceptions import InvalidMailInputError, OfferOperationUnavailableError
from gandi_mcp.mail.mail_domain import MailDomain
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_gateway_selector import MailGatewaySelector
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.mail_reference_resolver import MailReferenceResolver
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.mailbox_product import MailboxProduct
from gandi_mcp.mail.mailbox_slot import MailboxSlot
from gandi_mcp.mail.responder import Responder
from gandi_mcp.mail.slot_quota import SlotQuota
from gandi_mcp.mail.views.mail_app_view import MailAppView
from gandi_mcp.mail.views.mail_model_view import MailModelView
from gandi_mcp.operations.mail.mail_read import MailRead
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.reads.mail_domain_read import MailDomainRead
from gandi_mcp.operations.mail.reads.mail_domains_read import MailDomainsRead
from gandi_mcp.operations.mail.reads.mail_forwards_read import MailForwardsRead
from gandi_mcp.operations.mail.reads.mailbox_products_read import MailboxProductsRead
from gandi_mcp.operations.mail.reads.mailbox_read import MailboxRead
from gandi_mcp.operations.mail.reads.mailbox_slots_read import MailboxSlotsRead
from gandi_mcp.operations.mail.reads.mailboxes_read import MailboxesRead
from gandi_mcp.operations.mail.reads.slot_quotas_read import SlotQuotasRead
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.quotes.money import Money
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
MAILBOX = Mailbox(
    ADA,
    MailOffer.CURRENT,
    "uuid-1",
    mailbox_type="standard",
    aliases=("ada.alias",),
    alias_count=1,
    responder=Responder(True, "Back on Monday", "2026-12-01T00:00:00Z"),
)


def services(
    offer: MailOffer = MailOffer.CURRENT,
) -> tuple[MailServices, FakeLegacyGateway, FakeCurrentGateway]:
    legacy, current = FakeLegacyGateway(), FakeCurrentGateway()
    selector = MailGatewaySelector(FakeMailOfferResolver({DOMAIN.value: offer}), [legacy, current])
    codec = FakeMailReferenceCodec()
    return MailServices(selector, codec, MailReferenceResolver(selector, codec)), legacy, current


async def run(read: MailRead) -> tuple[Any, int | None]:
    response = await read.execute(FakeGandiClient(), Environment.SANDBOX, TOKEN)
    return response.data, response.total_count


async def test_a_mailbox_is_shown_to_the_model_without_personal_data() -> None:
    mail, _, current = services()
    current.mailbox_list = [MAILBOX]
    reference = await mail.codec.encode("id", MailReferenceKind.MAILBOX, ADA)

    model = await run(MailboxRead(mail, MailModelView(), "id", DOMAIN, reference))
    app = await run(MailboxRead(mail, MailAppView(), "id", DOMAIN, reference))

    assert model == (
        {
            "reference": reference.value,
            "domain": "example.com",
            "offer": "current",
            "mailbox_type": "standard",
            "alias_count": 1,
            "responder": {"active": True, "starts_at": "2026-12-01T00:00:00Z"},
        },
        None,
    )
    shown, _ = app
    assert isinstance(shown, dict)
    assert shown["address"] == "ada@example.com"
    assert shown["aliases"] == ["ada.alias"]
    assert shown["responder"]["message"] == "Back on Monday"


async def test_lists_give_their_total_and_reads_are_read_operations() -> None:
    mail, legacy, _ = services(MailOffer.LEGACY)
    legacy.mailbox_list = [
        Mailbox(Address(f"u{index}", DOMAIN), MailOffer.LEGACY, str(index)) for index in range(3)
    ]
    legacy.forward_list = [MailForward(Address("sales", DOMAIN), ("a@b.org", "c@d.org"))]
    legacy.slot_list = [MailboxSlot("1", "standard", "inactive")]
    mailboxes = MailboxesRead(mail, MailModelView(), "id", DOMAIN, PageRequest(1, 2))

    listed, total = await run(mailboxes)
    forwards, _ = await run(MailForwardsRead(mail, MailModelView(), "id", DOMAIN, PageRequest()))
    slots = await run(MailboxSlotsRead(mail, MailModelView(), "id", DOMAIN))
    domain = await run(MailDomainRead(mail, MailModelView(), "id", DOMAIN))

    assert isinstance(listed, list)
    assert len(listed) == 2
    assert total == 3
    assert forwards == [
        {"reference": forwards[0]["reference"], "domain": "example.com", "destination_count": 2}
    ]
    assert slots == ([{"slot_id": "1", "mailbox_type": "standard", "state": "inactive"}], 1)
    assert domain == ({"domain": "example.com", "offer": "legacy"}, None)
    assert mailboxes.category is OperationCategory.READ
    assert mailboxes.parameters() == {"domain": "example.com", "page": 1, "per_page": 2}
    assert mailboxes.describe().message.singular == "mail.mailboxes"


async def test_the_current_offer_lists_domains_prices_and_quotas() -> None:
    mail, _, current = services()
    current.domain_list = [MailDomain(DOMAIN, MailOffer.CURRENT, free_slots=1)]
    current.product_list = [MailboxProduct("standard", "Standard")]
    current.quota_list = [SlotQuota("standard")]

    assert await run(MailDomainsRead(mail, MailModelView(), "id")) == (
        [{"domain": "example.com", "offer": "current", "free_slots": 1}],
        1,
    )
    assert await run(MailboxProductsRead(mail, MailModelView(), "id")) == (
        [{"mailbox_type": "standard", "label": "Standard", "prices": []}],
        1,
    )
    assert await run(SlotQuotasRead(mail, MailModelView(), "id")) == (
        [{"mailbox_type": "standard", "monthly": {}, "annually": {}}],
        1,
    )


async def test_a_capability_missing_from_an_offer_is_refused() -> None:
    mail, legacy, _ = services()

    class BareCurrent(FakeLegacyGateway):
        @property
        def offer(self) -> MailOffer:
            return MailOffer.CURRENT

    selector = MailGatewaySelector(FakeMailOfferResolver(), [legacy, BareCurrent()])

    with pytest.raises(OfferOperationUnavailableError):
        await run(
            MailboxProductsRead(
                MailServices(selector, mail.codec, mail.references), MailModelView(), "id"
            )
        )


def test_a_forward_reference_is_not_a_mailbox_reference() -> None:
    mail, _, _ = services()

    with pytest.raises(InvalidMailInputError):
        MailboxRead(mail, MailModelView(), "id", DOMAIN, MailReference("fwd-" + "a" * 26))


def test_amounts_keep_their_precision() -> None:
    slot = MailboxSlot("1", refund=Money(Decimal("61.80"), "EUR"))

    assert MailModelView().slot(slot) == {
        "slot_id": "1",
        "refund": {"amount": "61.80", "currency": "EUR"},
    }
