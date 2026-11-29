# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests of the mail writes, with doubles of the gateways, resolver and codec."""

from datetime import UTC, datetime

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.changes.autorenew_change import AutorenewChange
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.changes.new_mailbox import NewMailbox
from gandi_mcp.mail.exceptions import (
    AddressInUseError,
    InvalidMailboxPasswordError,
    InvalidMailInputError,
    InvalidResponderError,
    NoFreeSlotError,
    OfferOperationUnavailableError,
)
from gandi_mcp.mail.mail_domain import MailDomain
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_gateway_selector import MailGatewaySelector
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.mail_reference_resolver import MailReferenceResolver
from gandi_mcp.mail.mail_settings import MailSettings
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.mailbox_slot import MailboxSlot
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailWrite
from gandi_mcp.operations.mail.writes.dns_validation import DnsValidation
from gandi_mcp.operations.mail.writes.mail_forward_change import MailForwardChange
from gandi_mcp.operations.mail.writes.mail_forward_creation import MailForwardCreation
from gandi_mcp.operations.mail.writes.mail_forward_deletion import MailForwardDeletion
from gandi_mcp.operations.mail.writes.mail_settings_change import MailSettingsChange
from gandi_mcp.operations.mail.writes.mailbox_aliases_change import MailboxAliasesChange
from gandi_mcp.operations.mail.writes.mailbox_autorenew_change import MailboxAutorenewChange
from gandi_mcp.operations.mail.writes.mailbox_creation import MailboxCreation
from gandi_mcp.operations.mail.writes.mailbox_deletion import MailboxDeletion
from gandi_mcp.operations.mail.writes.mailbox_password_change import MailboxPasswordChange
from gandi_mcp.operations.mail.writes.mailbox_purge import MailboxPurge
from gandi_mcp.operations.mail.writes.mailbox_responder_change import MailboxResponderChange
from gandi_mcp.operations.mail.writes.slot_refund import SlotRefund
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.secrets.secret_value import SecretValue
from tests.doubles.fake_gandi_client import FakeGandiClient
from tests.doubles.fake_mail_gateways import (
    FakeCurrentGateway,
    FakeLegacyGateway,
    FakeMailGateway,
    FakeMailOfferResolver,
    FakeMailReferenceCodec,
)

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")
DOMAIN = DomainName("example.com")
ADA = Address("ada", DOMAIN)
SALES = Address("sales", DOMAIN)
IDENTITY = "id"


def services(
    offer: MailOffer = MailOffer.CURRENT,
) -> tuple[MailServices, FakeLegacyGateway, FakeCurrentGateway]:
    legacy, current = FakeLegacyGateway(), FakeCurrentGateway()
    for gateway in (legacy, current):
        gateway.mailbox_list.append(
            Mailbox(ADA, offer, "uuid-1", mailbox_type="standard", aliases=("a", "b"))
        )
        gateway.forward_list.append(MailForward(SALES, ("x@other.org",)))
    selector = MailGatewaySelector(FakeMailOfferResolver({DOMAIN.value: offer}), [legacy, current])
    codec = FakeMailReferenceCodec()
    return MailServices(selector, codec, MailReferenceResolver(selector, codec)), legacy, current


async def reference(kind: MailReferenceKind, address: Address) -> MailReference:
    return await FakeMailReferenceCodec().encode(IDENTITY, kind, address)


async def run(write: MailWrite, answer: ConfirmationAnswer | None = None) -> object:
    client = FakeGandiClient()
    await write.prepare(client, Environment.SANDBOX, TOKEN)
    return (await write.execute(client, Environment.SANDBOX, TOKEN, answer)).data


def typed(**values: str) -> dict[str, PrivateValue]:
    return {key: PrivateValue(value, 30_000, multiline=True) for key, value in values.items()}


def last_write(gateway: FakeMailGateway) -> tuple[str, object]:
    return gateway.writes[-1]


async def test_a_mailbox_is_created_with_the_values_typed_on_the_confirmation() -> None:
    mail, _, current = services()
    creation = MailboxCreation(mail, IDENTITY, DOMAIN, "standard", duration_months=1)
    answer = ConfirmationAnswer(
        SecretValue("Secret-123"), private_values=typed(local_part=" bob ", aliases="b1\n\nb2")
    )

    data = await run(creation, answer)

    name, created = last_write(current)
    assert name == "create_mailbox"
    assert isinstance(created, NewMailbox)
    assert (created.address, created.aliases, created.duration_months) == (
        Address("bob", DOMAIN),
        ("b1", "b2"),
        1,
    )
    bob = await reference(MailReferenceKind.MAILBOX, Address("bob", DOMAIN))
    assert data == {"mailbox": bob.value, "state": "being_created"}
    assert creation.category is OperationCategory.WRITE
    assert creation.private_description
    assert [item.is_secret for item in creation.inputs()] == [False, True, False]
    assert creation.describe().params == {"domain": "example.com", "mailbox_type": "standard"}


async def test_the_typed_values_are_checked_so_that_the_page_asks_again() -> None:
    mail, _, _ = services()
    creation = MailboxCreation(mail, IDENTITY, DOMAIN, "standard")

    problems = creation.validate_inputs(
        SecretValue("weak"), typed(local_part="a b", aliases="ok\nnot valid")
    )

    assert len(problems) == 6
    assert not creation.validate_inputs(
        SecretValue("Secret-123"), typed(local_part="bob", aliases="team*")
    )


async def test_a_creation_is_refused_without_a_free_slot_or_on_a_used_address() -> None:
    mail, _, current = services()
    current.free_slot = False
    with pytest.raises(NoFreeSlotError):
        await MailboxCreation(mail, IDENTITY, DOMAIN, "standard").prepare(
            FakeGandiClient(), Environment.SANDBOX, TOKEN
        )
    current.free_slot = None
    for used in ("ada", "sales"):
        answer = ConfirmationAnswer(
            SecretValue("Secret-123"), private_values=typed(local_part=used)
        )
        with pytest.raises(AddressInUseError):
            await run(MailboxCreation(mail, IDENTITY, DOMAIN, "standard"), answer)
    assert [name for name, _ in current.writes] == []


async def test_the_app_gives_the_mailbox_and_is_not_asked_to_confirm() -> None:
    mail, _, current = services()
    preset = NewMailbox(Address("bob", DOMAIN), "standard", SecretValue("Secret-123"))

    creation = MailboxCreation(mail, IDENTITY, DOMAIN, "standard", preset=preset)
    await run(creation)

    assert creation.inputs() == ()
    assert last_write(current) == ("create_mailbox", preset)
    for wrong in (
        NewMailbox(Address("bob", DomainName("other.org")), "standard", SecretValue("Secret-123")),
        NewMailbox(Address("bob", DOMAIN), "standard", SecretValue("Secret-123"), ("a b",)),
    ):
        with pytest.raises(InvalidMailInputError):
            MailboxCreation(mail, IDENTITY, DOMAIN, "standard", preset=wrong)
    with pytest.raises(InvalidMailboxPasswordError):
        MailboxCreation(
            mail,
            IDENTITY,
            DOMAIN,
            "standard",
            preset=NewMailbox(Address("bob", DOMAIN), "standard", SecretValue("weak")),
        )
    for mailbox_type, months in (("", 12), ("standard", 6)):
        with pytest.raises(InvalidMailInputError):
            MailboxCreation(mail, IDENTITY, DOMAIN, mailbox_type, duration_months=months)


async def test_the_aliases_are_replaced_and_their_count_is_shown() -> None:
    mail, _, current = services()
    ada = await reference(MailReferenceKind.MAILBOX, ADA)
    change = MailboxAliasesChange(mail, IDENTITY, DOMAIN, ada)

    data = await run(change, ConfirmationAnswer(private_values=typed(aliases="c\nd")))

    assert data == {"reference": ada.value}
    assert change.describe().params == {"domain": "example.com", "address": ADA.value, "count": 2}
    assert last_write(current) == ("update_mailbox", (ADA, MailboxChange(aliases=("c", "d"))))
    await run(change, ConfirmationAnswer())
    assert last_write(current) == ("update_mailbox", (ADA, MailboxChange(aliases=())))
    given = MailboxAliasesChange(mail, IDENTITY, DOMAIN, ada, ("e",))
    await run(given)
    assert given.inputs() == ()
    assert last_write(current) == ("update_mailbox", (ADA, MailboxChange(aliases=("e",))))
    assert change.validate_inputs(None, typed(aliases="x y"))
    with pytest.raises(InvalidMailInputError):
        MailboxAliasesChange(mail, IDENTITY, DOMAIN, ada, ("x y",))


async def test_a_reference_of_the_other_kind_is_refused() -> None:
    mail, _, _ = services()
    sales = await reference(MailReferenceKind.FORWARD, SALES)
    with pytest.raises(InvalidMailInputError):
        MailboxDeletion(mail, IDENTITY, DOMAIN, sales)


async def test_the_responder_message_is_typed_only_to_turn_it_on() -> None:
    mail, _, current = services()
    ada = await reference(MailReferenceKind.MAILBOX, ADA)
    start = datetime(2026, 12, 1, tzinfo=UTC)
    on = MailboxResponderChange(mail, IDENTITY, DOMAIN, ada, activated=True, starts_at=start)

    await run(on, ConfirmationAnswer(private_values=typed(message=" Away ")))

    _, written = last_write(current)
    assert isinstance(written, tuple)
    change = written[1]
    assert isinstance(change, MailboxChange)
    assert change.responder is not None
    assert (change.responder.message, change.responder.starts_at) == ("Away", start)
    assert len(on.inputs()) == 1
    assert on.parameters()["starts_at"] == start.isoformat()
    off = MailboxResponderChange(mail, IDENTITY, DOMAIN, ada, activated=False)
    assert off.inputs() == ()
    await run(off)
    app = MailboxResponderChange(mail, IDENTITY, DOMAIN, ada, activated=True, message="Hi")
    assert app.inputs() == ()
    with pytest.raises(InvalidResponderError):
        MailboxResponderChange(
            mail, IDENTITY, DOMAIN, ada, activated=True, starts_at=start, ends_at=start
        )


async def test_autorenew_password_and_deletion_are_written_to_the_mailbox() -> None:
    mail, _, current = services()
    ada = await reference(MailReferenceKind.MAILBOX, ADA)

    autorenew = MailboxAutorenewChange(mail, IDENTITY, DOMAIN, ada, AutorenewChange(True, 1))
    await run(autorenew)
    assert autorenew.inputs() == ()
    assert autorenew.parameters()["months"] == 1
    password = MailboxPasswordChange(mail, IDENTITY, DOMAIN, ada)
    await run(password, ConfirmationAnswer(SecretValue("Secret-123")))
    assert [item.is_secret for item in password.inputs()] == [True]
    assert password.validate_inputs(SecretValue("weak"), {})
    assert not password.validate_inputs(None, {})
    given = MailboxPasswordChange(mail, IDENTITY, DOMAIN, ada, SecretValue("Other-456"))
    await run(given)
    deletion = MailboxDeletion(mail, IDENTITY, DOMAIN, ada)
    await run(deletion)

    assert [name for name, _ in current.writes] == [
        "update_mailbox",
        "update_mailbox",
        "update_mailbox",
        "delete_mailbox",
    ]
    assert deletion.category is OperationCategory.DESTRUCTIVE
    assert deletion.describe().params["address"] == ADA.value
    with pytest.raises(InvalidMailboxPasswordError):
        MailboxPasswordChange(mail, IDENTITY, DOMAIN, ada, SecretValue("weak"))


async def test_a_purge_and_a_refund_are_legacy_only() -> None:
    mail, legacy, _ = services(MailOffer.LEGACY)
    legacy.slot_list.append(MailboxSlot("7", "standard", "inactive", refundable=True))
    ada = await reference(MailReferenceKind.MAILBOX, ADA)

    await run(MailboxPurge(mail, IDENTITY, DOMAIN, ada))
    refund = SlotRefund(mail, IDENTITY, DOMAIN, " 7 ")
    assert await run(refund) == {"slot": "7", "state": "refunded"}

    assert [name for name, _ in legacy.writes] == ["purge_mailbox", "refund_slot"]
    assert not refund.private_description
    assert refund.describe().params == {"domain": "example.com", "slot": "7"}
    current, _, _ = services()
    with pytest.raises(OfferOperationUnavailableError):
        await run(MailboxPurge(current, IDENTITY, DOMAIN, ada))
    with pytest.raises(OfferOperationUnavailableError):
        await run(SlotRefund(current, IDENTITY, DOMAIN, "7"))
    with pytest.raises(InvalidMailInputError):
        SlotRefund(mail, IDENTITY, DOMAIN, "uuid")


async def test_mail_forwards_are_created_changed_and_deleted() -> None:
    mail, _, current = services()
    sales = await reference(MailReferenceKind.FORWARD, SALES)

    creation = MailForwardCreation(mail, IDENTITY, DOMAIN)
    data = await run(
        creation, ConfirmationAnswer(private_values=typed(source="info", destinations="a@b.org"))
    )
    info = await reference(MailReferenceKind.FORWARD, Address("info", DOMAIN))
    assert data == {"mail_forward": info.value}
    change = MailForwardChange(mail, IDENTITY, DOMAIN, sales)
    await run(change, ConfirmationAnswer(private_values=typed(destinations="c@d.org\ne@f.org")))
    await run(MailForwardChange(mail, IDENTITY, DOMAIN, sales, ("g@h.org",)))
    await run(MailForwardDeletion(mail, IDENTITY, DOMAIN, sales))

    assert current.writes == [
        ("create_forward", (Address("info", DOMAIN), ("a@b.org",))),
        ("update_forward", (SALES, ("c@d.org", "e@f.org"))),
        ("update_forward", (SALES, ("g@h.org",))),
        ("delete_forward", SALES),
    ]
    assert creation.validate_inputs(None, typed(source="info", destinations="not an address"))
    assert creation.validate_inputs(None, typed(source="info"))
    assert change.validate_inputs(None, typed(destinations="x\n" * 101))
    with pytest.raises(AddressInUseError):
        await run(
            MailForwardCreation(mail, IDENTITY, DOMAIN),
            ConfirmationAnswer(private_values=typed(source="ada", destinations="a@b.org")),
        )
    given = MailForwardCreation(
        mail, IDENTITY, DOMAIN, MailForward(Address("new", DOMAIN), ("a@b.org",))
    )
    assert given.inputs() == ()
    for wrong in (
        MailForward(Address("new", DomainName("other.org")), ("a@b.org",)),
        MailForward(Address("new", DOMAIN), ()),
    ):
        with pytest.raises(InvalidMailInputError):
            MailForwardCreation(mail, IDENTITY, DOMAIN, wrong)
    with pytest.raises(InvalidMailInputError):
        MailForwardChange(mail, IDENTITY, DOMAIN, sales, ())


async def test_dns_validation_is_current_only() -> None:
    mail, _, current = services()

    data = await run(DnsValidation(mail, IDENTITY, DOMAIN, ("SPF", "spf")))

    assert data == {"records": ["spf"], "state": "being_checked"}
    assert last_write(current) == ("validate_dns", ("spf",))
    with pytest.raises(InvalidMailInputError):
        DnsValidation(mail, IDENTITY, DOMAIN, ("mx",))
    legacy, _, _ = services(MailOffer.LEGACY)
    with pytest.raises(OfferOperationUnavailableError):
        await run(DnsValidation(legacy, IDENTITY, DOMAIN))


async def test_a_mail_setting_not_given_keeps_its_current_value() -> None:
    mail, legacy, _ = services(MailOffer.LEGACY)

    async def domain(access: GandiAccess, name: DomainName) -> MailDomain:
        return MailDomain(name, MailOffer.LEGACY, settings=MailSettings("mixed", "active"))

    legacy.domain = domain  # type: ignore[method-assign, assignment]
    change = MailSettingsChange(mail, IDENTITY, DOMAIN, antispam="Inactive")

    assert await run(change) == {"antispam": "inactive", "dkim": "active"}
    assert change.parameters()["dkim"] is None
    assert change.describe().params["dkim"] == "active"
    with pytest.raises(InvalidMailInputError):
        await run(MailSettingsChange(mail, IDENTITY, DOMAIN, dkim="inactive"))
    for wrong in ({}, {"antispam": "on"}):
        with pytest.raises(InvalidMailInputError):
            MailSettingsChange(mail, IDENTITY, DOMAIN, **wrong)
    current, _, _ = services()
    with pytest.raises(OfferOperationUnavailableError):
        await run(MailSettingsChange(current, IDENTITY, DOMAIN, antispam="active"))
