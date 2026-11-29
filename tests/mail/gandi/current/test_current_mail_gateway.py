# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the gateway of the current mail offer (Mailbox API) over simulated answers."""

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.changes.autorenew_change import AutorenewChange
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.changes.new_mailbox import NewMailbox
from gandi_mcp.mail.changes.responder_change import ResponderChange
from gandi_mcp.mail.changes.slot_order import SlotOrder
from gandi_mcp.mail.gandi.current.current_mail_gateway import CurrentMailGateway
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.secrets.secret_value import SecretValue
from tests.doubles import mail_samples
from tests.doubles.routed_gandi_client import RoutedGandiClient

pytestmark = pytest.mark.anyio

DOMAIN = DomainName(mail_samples.CURRENT_DOMAIN)
ADA = Address("ada", DOMAIN)
ORGANIZATION = OrganizationId("ac7205ab-a6a5-4a5c-b3d4-0123456789ab")


def setup() -> tuple[CurrentMailGateway, GandiAccess, RoutedGandiClient]:
    client = RoutedGandiClient(accept_writes=True)
    mail_samples.current(client)
    access = GandiAccess(client, Environment.SANDBOX, PersonalAccessToken("pat_sandbox_0123456789"))
    return CurrentMailGateway(), access, client


def writes(client: RoutedGandiClient) -> list[tuple[str, tuple[str, ...], object, bool]]:
    return [item for item in client.sent if item[0] != "GET"]


async def test_a_page_counts_the_items_gandi_returned_before_any_is_dropped() -> None:
    gateway, access, _ = setup()

    mailboxes = await gateway.mailboxes(access, DOMAIN, PageRequest(1, 100))
    forwards = await gateway.forwards(access, DOMAIN, PageRequest(1, 100))

    assert (len(mailboxes.items), mailboxes.returned) == (1, 3)
    assert (len(forwards.items), forwards.returned, forwards.total) == (1, 2, None)


async def test_mailboxes_are_written_by_their_address() -> None:
    gateway, access, client = setup()
    path = ("mailbox", "mailboxes", "ada@example.com")

    await gateway.create_mailbox(access, NewMailbox(ADA, "standard", SecretValue("Secret-123")))
    await gateway.update_mailbox(
        access,
        ADA,
        MailboxChange(
            responder=ResponderChange(False),
            autorenew=AutorenewChange(True, 1),
            password=SecretValue("Other-456"),
        ),
    )
    await gateway.delete_mailbox(access, ADA)

    assert writes(client) == [
        (
            "POST",
            ("mailbox", "mailboxes"),
            {
                "email": "ada@example.com",
                "config_name": "standard",
                "password": "Secret-123",
                "duration_month": 12,
            },
            False,
        ),
        (
            "PATCH",
            path,
            {
                "responder": {"activated": False},
                "autorenew": {"activated": True, "duration": 1},
                "password": "Other-456",
            },
            False,
        ),
        ("DELETE", path, None, False),
    ]


async def test_mail_forwards_are_designated_by_their_address() -> None:
    gateway, access, client = setup()
    source = Address("sales", DOMAIN)

    await gateway.create_forward(access, source, ("a@b.org",))
    await gateway.update_forward(access, source, ("c@d.org",))
    await gateway.delete_forward(access, source)

    assert writes(client) == [
        (
            "POST",
            ("mailbox", "forwards"),
            {"source": "sales@example.com", "destinations": ["a@b.org"]},
            False,
        ),
        ("PUT", ("mailbox", "forwards", "sales@example.com"), {"destinations": ["c@d.org"]}, False),
        ("DELETE", ("mailbox", "forwards", "sales@example.com"), None, False),
    ]


async def test_orders_carry_the_paying_organization() -> None:
    gateway, access, client = setup()

    await gateway.renew_mailbox(access, ADA, 12, ORGANIZATION, dry_run=True)
    await gateway.purchase_slots(access, SlotOrder("premium", 1, 2, autorenew=True), None)

    assert writes(client) == [
        ("POST", ("mailbox", "mailboxes", "ada@example.com", "renew"), {"duration": 12}, True),
        (
            "POST",
            ("mailbox", "products"),
            {"config_name": "premium", "duration_month": 1, "quantity": 2, "autorenew": True},
            False,
        ),
    ]
    assert client.calls[0][2] == {"sharing_id": str(ORGANIZATION)}
    assert client.calls[1][2] is None
    assert gateway.renewal_dry_run is True


async def test_dns_validation_and_free_slots() -> None:
    gateway, access, client = setup()

    await gateway.validate_dns(access, DOMAIN, ("dkim", "spf"))

    assert writes(client) == [
        (
            "POST",
            ("mailbox", "domains", DOMAIN.value, "validate"),
            {"records_to_validate": ["dkim", "spf"]},
            False,
        )
    ]
    assert await gateway.has_free_slot(access, DOMAIN, "standard", 12) is True
    assert await gateway.has_free_slot(access, DOMAIN, "standard", 1) is False
    assert await gateway.has_free_slot(access, DOMAIN, "unknown", 12) is False
