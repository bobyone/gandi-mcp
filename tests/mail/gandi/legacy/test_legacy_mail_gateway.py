# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the pages read by the gateway of the legacy mail offer."""

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.gandi.legacy.legacy_mail_gateway import LegacyMailGateway
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.routed_gandi_client import RoutedGandiClient

pytestmark = pytest.mark.anyio

DOMAIN = DomainName("example.net")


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
