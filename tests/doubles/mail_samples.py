# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Gandi mail answers, shaped like the documented and observed ones, full of addresses.

Every address and message here is fictitious; the tests check that none of them
reaches the model.
"""

from gandi_mcp.gandi.gandi_response import JsonValue
from tests.doubles.routed_gandi_client import RoutedGandiClient

PERSONAL = (
    "ada@example.com",
    "ada.alias",
    "bob@other.example.org",
    "sales@example.com",
    "Back on Monday",
    "grace@example.net",
)
CURRENT_DOMAIN = "example.com"
LEGACY_DOMAIN = "example.net"
MAILBOX_UUID = "01a73156-e970-11f1-9045-00163e9a159d"
LEGACY_ID = "066743e5-96e4-4a1d-9195-8b8a700a8a79"

CURRENT_MAILBOX: dict[str, JsonValue] = {
    "uuid": MAILBOX_UUID,
    "local_part": "ada",
    "domain_part": CURRENT_DOMAIN,
    "address": "ada@example.com",
    "antispam": True,
    "expires_at": "2027-11-26T08:04:29Z",
    "config": {"name": "standard", "quota_kb": 10485760, "label": "Standard mailbox"},
    "quota": 10485760,
    "quota_used": 2048,
    "issues": [],
    "owner": {"name": "bobyone", "id": "8e6a8bf6-c90e-11e7-8efa-00163e6dc886"},
}
CURRENT_DETAIL: dict[str, JsonValue] = {
    **CURRENT_MAILBOX,
    "aliases": ["ada.alias"],
    "autorenew": {"duration": 12, "duration_type": "m"},
    "responder": {
        "message": "Back on Monday, write to grace@example.net",
        "starts_at": "2026-12-01T00:00:00Z",
        "ends_at": "2026-12-08T00:00:00Z",
    },
}
LEGACY_MAILBOX: dict[str, JsonValue] = {
    "address": "ada@example.net",
    "alias_count": 1,
    "antispam": True,
    "autorenew": {"duration": 1, "duration_type": "m", "enabled": True},
    "domain": LEGACY_DOMAIN,
    "expires_at": "2027-05-04T10:04:18Z",
    "href": "https://api.gandi.net/v5/email/mailboxes/example.net/" + LEGACY_ID,
    "id": LEGACY_ID,
    "login": "ada",
    "mailbox_type": "standard_2023",
    "quota_used": 1200,
    "to_convert": True,
}
LEGACY_DETAIL: dict[str, JsonValue] = {
    **LEGACY_MAILBOX,
    "aliases": ["ada.alias", "bob*"],
    "fallback_email": "grace@example.net",
    "responder": {"enabled": True, "message": "Back on Monday", "ends_at": "2026-12-08T00:00:00Z"},
}


def current(client: RoutedGandiClient) -> None:
    """Answers of a domain of the current offer."""
    client.answer(("email", "offers", CURRENT_DOMAIN), {"status": "active", "version": 4})
    client.answer(
        ("mailbox", "domains"),
        [
            {
                "owner": {"name": "bobyone", "id": "8e6a8bf6-c90e-11e7-8efa-00163e6dc886"},
                "fqdns": [
                    {"fqdn": CURRENT_DOMAIN, "available_free_slots_count": 1},
                    {"fqdn": "not a domain!"},
                ],
            }
        ],
    )
    client.answer(
        ("mailbox", "domains", CURRENT_DOMAIN),
        {
            "dkim": True,
            "mx": True,
            "spf": False,
            "txt": True,
            "date_last_validation": "2026-11-26T09:12:26Z",
            "configuration": [
                {"key": "MX", "values": ["@ 10800 IN MX 10 spool.mail.gandi.net."]},
                {"values": ["ignored"]},
            ],
        },
    )
    client.answer(
        ("mailbox", "mailboxes"),
        [
            CURRENT_MAILBOX,
            {"address": "not an address"},
            {**CURRENT_MAILBOX, "address": "x@elsewhere.org"},
        ],
        total=3,
    )
    client.answer(("mailbox", "mailboxes", "ada@example.com"), CURRENT_DETAIL)
    client.answer(
        ("mailbox", "forwards"),
        [
            {
                "source": "sales@example.com",
                "destinations": "bob@other.example.org, ada@example.com",
            },
            {"source": "sales@example.org.other", "destinations": ["bob@other.example.org"]},
        ],
    )
    client.answer(
        ("mailbox", "slots"),
        [
            {
                "uuid": "01a844ec-e970-11f1-9045-00163e9a159d",
                "config": {"name": "standard", "label": "Standard mailbox"},
                "expires_at": "2027-11-26T08:04:29Z",
                "refundable": True,
                "refund_info": {"currency": "EUR", "price": 61.8},
            },
            {"config": {}},
        ],
    )
    client.answer(
        ("mailbox", "products"),
        [
            {
                "config_name": "standard",
                "label": "Standard mailbox",
                "prices": [
                    {
                        "currency": "EUR",
                        "duration_unit": "month",
                        "min_duration": 12,
                        "max_duration": 12,
                        "price_before_taxes": 5.99,
                        "price_after_taxes": 7.188,
                    },
                    {"currency": "EUR"},
                ],
            },
            {"label": "no name"},
        ],
    )
    client.answer(
        ("mailbox", "quotas"),
        [
            {
                "config_name": "standard",
                "label": "Standard mailbox",
                "quota": "10GB",
                "monthly": {"available": 0, "used": 0, "total": 0},
                "annually": {"available": 1, "used": 1, "total": 2},
            },
            {"label": "no name"},
        ],
    )


def legacy(client: RoutedGandiClient) -> None:
    """Answers of a domain of the legacy offer."""
    client.answer(
        ("email", "offers", LEGACY_DOMAIN),
        {"status": "active", "version": 2, "antispam": "mixed", "dkim": "active"},
    )
    client.answer(("email", "mailboxes", LEGACY_DOMAIN), [LEGACY_MAILBOX], total=1)
    client.answer(("email", "mailboxes", LEGACY_DOMAIN, LEGACY_ID), LEGACY_DETAIL)
    client.answer(
        ("email", "forwards", LEGACY_DOMAIN),
        [{"source": "sales", "destinations": ["bob@other.example.org"], "href": "x"}],
        total=1,
    )
    client.answer(
        ("email", "slots", LEGACY_DOMAIN),
        [
            {"id": 123, "status": "inactive", "mailbox_type": "standard", "refundable": False},
            {"status": "active"},
        ],
    )
