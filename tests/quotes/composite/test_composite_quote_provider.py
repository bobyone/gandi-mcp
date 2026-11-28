# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the quote provider choosing by kind of request (ADR 18)."""

from dataclasses import dataclass, field
from decimal import Decimal

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.quotes.domain_process import DomainProcess
from gandi_mcp.domains.quotes.domain_quote_request import DomainQuoteRequest
from gandi_mcp.domains.registration_duration import RegistrationDuration
from gandi_mcp.quotes.composite.composite_quote_provider import CompositeQuoteProvider
from gandi_mcp.quotes.exceptions import UnsupportedQuoteRequestError
from gandi_mcp.quotes.money import Money
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.quotes.quote_provider import QuoteProvider
from gandi_mcp.quotes.quote_request import QuoteRequest
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")


@dataclass(frozen=True)
class OtherRequest(QuoteRequest):
    paying_organization: OrganizationId | None = None


@dataclass
class Priced(QuoteProvider[QuoteRequest]):
    amount: str
    seen: list[QuoteRequest] = field(default_factory=list)

    async def quote(
        self, environment: Environment, token: PersonalAccessToken, request: QuoteRequest
    ) -> Quote:
        self.seen.append(request)
        price = Money(Decimal(self.amount), "EUR")
        return Quote(request, price, price)


async def test_each_kind_of_request_goes_to_its_provider() -> None:
    domains, others = Priced("12"), Priced("3")
    composite = CompositeQuoteProvider({DomainQuoteRequest: domains, OtherRequest: others})
    domain = DomainQuoteRequest(
        DomainName("example.com"), DomainProcess.RENEW, RegistrationDuration(1)
    )

    priced_domain = await composite.quote(Environment.SANDBOX, TOKEN, domain)
    priced_other = await composite.quote(Environment.SANDBOX, TOKEN, OtherRequest())

    assert priced_domain.price.amount == Decimal("12")
    assert priced_other.price.amount == Decimal("3")
    assert domains.seen == [domain]
    assert others.seen == [OtherRequest()]


async def test_a_request_nobody_prices_is_refused() -> None:
    with pytest.raises(UnsupportedQuoteRequestError):
        await CompositeQuoteProvider({}).quote(Environment.SANDBOX, TOKEN, OtherRequest())
