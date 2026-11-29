# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the gateway of the legacy mail offer (Email API) over simulated answers."""

from datetime import UTC, datetime

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.changes.autorenew_change import AutorenewChange
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.changes.new_mailbox import NewMailbox
from gandi_mcp.mail.changes.responder_change import ResponderChange
from gandi_mcp.mail.exceptions import SlotNotRefundableError
from gandi_mcp.mail.gandi.legacy.legacy_mail_gateway import LegacyMailGateway
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.secrets.secret_value import SecretValue
from tests.doubles import mail_samples
from tests.doubles.routed_gandi_client import RoutedGandiClient

pytestmark = pytest.mark.anyio

DOMAIN = DomainName("example.net")
ADA = Address("ada", DOMAIN)
SALES = Address("sales", DOMAIN)
MAILBOX = ("email", "mailboxes", DOMAIN.value, mail_samples.LEGACY_ID)


def setup() -> tuple[LegacyMailGateway, GandiAccess, RoutedGandiClient]:
    client = RoutedGandiClient(accept_writes=True)
    mail_samples.legacy(client)
    access = GandiAccess(client, Environment.SANDBOX, PersonalAccessToken("pat_sandbox_0123456789"))
    return LegacyMailGateway(), access, client


def writes(client: RoutedGandiClient) -> list[tuple[str, tuple[str, ...], object]]:
    return [(method, path, body) for method, path, body, _ in client.sent if method != "GET"]


async def test_a_page_counts_the_items_gandi_returned_before_any_is_dropped() -> None:
    client = RoutedGandiClient()
    client.answer(
        ("email", "forwards", DOMAIN.value),
        [{"source": "sales", "destinations": []}, {"source": 3}, {"source": "x@other.org"}],
        total=3,
    )
    client.answer(("email", "mailboxes", DOMAIN.value), [{"address": "bad"}], total=1)
    gandi = GandiAccess(client, Environment.SANDBOX, PersonalAccessToken("pat_sandbox_0123456789"))
    gateway = LegacyMailGateway()

    forwards = await gateway.forwards(gandi, DOMAIN, PageRequest(1, 100))
    mailboxes = await gateway.mailboxes(gandi, DOMAIN, PageRequest(1, 100))

    assert (len(forwards.items), forwards.returned) == (1, 3)
    assert (len(mailboxes.items), mailboxes.returned) == (0, 1)


async def test_a_mailbox_is_created_by_its_login() -> None:
    gateway, access, client = setup()
    new = NewMailbox(ADA, "standard", SecretValue("Secret-123"), ("contact",))

    await gateway.create_mailbox(access, new)

    assert writes(client) == [
        (
            "POST",
            ("email", "mailboxes", DOMAIN.value),
            {
                "login": "ada",
                "mailbox_type": "standard",
                "password": "Secret-123",
                "aliases": ["contact"],
            },
        )
    ]


async def test_a_mailbox_is_changed_deleted_and_purged_by_its_uuid() -> None:
    gateway, access, client = setup()
    change = MailboxChange(
        aliases=("info",),
        responder=ResponderChange(
            True, "Back soon", datetime(2026, 12, 1, tzinfo=UTC), datetime(2026, 12, 2, tzinfo=UTC)
        ),
        autorenew=AutorenewChange(False),
    )

    await gateway.update_mailbox(access, ADA, change)
    await gateway.delete_mailbox(access, ADA)
    await gateway.purge_mailbox(access, ADA)

    assert writes(client) == [
        (
            "PATCH",
            MAILBOX,
            {
                "aliases": ["info"],
                "responder": {
                    "enabled": True,
                    "message": "Back soon",
                    "starts_at": "2026-12-01T00:00:00Z",
                    "ends_at": "2026-12-02T00:00:00Z",
                },
                "autorenew": {"activated": False, "duration": 12},
            },
        ),
        ("DELETE", MAILBOX, None),
        ("DELETE", (*MAILBOX, "contents"), None),
    ]


async def test_mail_forwards_are_designated_by_their_local_part() -> None:
    gateway, access, client = setup()
    path = ("email", "forwards", DOMAIN.value)

    await gateway.create_forward(access, SALES, ("a@b.org",))
    await gateway.update_forward(access, SALES, ("c@d.org", "e@f.org"))
    await gateway.delete_forward(access, SALES)

    assert writes(client) == [
        ("POST", path, {"source": "sales", "destinations": ["a@b.org"]}),
        ("PUT", (*path, "sales"), {"destinations": ["c@d.org", "e@f.org"]}),
        ("DELETE", (*path, "sales"), None),
    ]


async def test_only_a_free_refundable_slot_is_refunded() -> None:
    gateway, access, client = setup()
    client.answer(
        ("email", "slots", DOMAIN.value),
        [
            {"id": 1, "status": "inactive", "mailbox_type": "standard", "refundable": True},
            {"id": 2, "status": "active", "mailbox_type": "standard", "refundable": True},
            {"id": 3, "status": "inactive", "mailbox_type": "standard", "refundable": False},
        ],
    )

    await gateway.refund_slot(access, DOMAIN, "1")
    for refused in ("2", "3", "4"):
        with pytest.raises(SlotNotRefundableError):
            await gateway.refund_slot(access, DOMAIN, refused)

    assert writes(client) == [("DELETE", ("email", "slots", DOMAIN.value, "1"), None)]


async def test_free_slots_and_settings() -> None:
    gateway, access, client = setup()

    assert await gateway.has_free_slot(access, DOMAIN, "standard", 12) is True
    assert await gateway.has_free_slot(access, DOMAIN, "premium", 12) is False
    await gateway.change_settings(access, DOMAIN, "active", "inactive")

    assert writes(client) == [
        ("PATCH", ("email", "offers", DOMAIN.value), {"antispam": "active", "dkim": "inactive"})
    ]
