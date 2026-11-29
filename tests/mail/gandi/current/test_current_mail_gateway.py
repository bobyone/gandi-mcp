# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the pages read by the gateway of the current mail offer."""

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.gandi.current.current_mail_gateway import CurrentMailGateway
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles import mail_samples
from tests.doubles.routed_gandi_client import RoutedGandiClient

pytestmark = pytest.mark.anyio

DOMAIN = DomainName(mail_samples.CURRENT_DOMAIN)


def access() -> GandiAccess:
    client = RoutedGandiClient()
    mail_samples.current(client)
    return GandiAccess(client, Environment.SANDBOX, PersonalAccessToken("pat_sandbox_0123456789"))


async def test_a_page_counts_the_items_gandi_returned_before_any_is_dropped() -> None:
    gateway, gandi = CurrentMailGateway(), access()

    mailboxes = await gateway.mailboxes(gandi, DOMAIN, PageRequest(1, 100))
    forwards = await gateway.forwards(gandi, DOMAIN, PageRequest(1, 100))

    assert (len(mailboxes.items), mailboxes.returned) == (1, 3)
    assert (len(forwards.items), forwards.returned, forwards.total) == (1, 2, None)
