# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the quotes of the mail orders from the Gandi mailbox products."""

from decimal import Decimal

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.capabilities.product_catalog_capable import ProductCatalogCapable
from gandi_mcp.mail.mailbox_product import MailboxProduct
from gandi_mcp.mail.product_price import ProductPrice
from gandi_mcp.mail.quotes.gandi.gandi_mail_quote_provider import GandiMailQuoteProvider
from gandi_mcp.mail.quotes.mail_quote_request import MailQuoteRequest
from gandi_mcp.quotes.exceptions import AmbiguousPriceError, NoPriceForDurationError
from gandi_mcp.quotes.money import Money
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.fake_gandi_client import FakeGandiClient

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")


def band(unit: str, low: int, high: int, before: str, after: str) -> ProductPrice:
    return ProductPrice(
        unit, low, high, Money(Decimal(before), "EUR"), Money(Decimal(after), "EUR")
    )


class Catalog(ProductCatalogCapable):
    def __init__(self, *products: MailboxProduct) -> None:
        self.products_list = products

    async def products(self, access: GandiAccess) -> tuple[MailboxProduct, ...]:
        return self.products_list


PRODUCTS = Catalog(
    MailboxProduct(
        "standard",
        prices=(band("month", 1, 1, "6", "7.2"), band("month", 12, 12, "5", "6")),
    ),
    MailboxProduct("premium", prices=(band("m", 1, 12, "10", "12"), band("m", 6, 12, "9", "9"))),
)


async def quote(request: MailQuoteRequest) -> tuple[Decimal, Decimal]:
    provider = GandiMailQuoteProvider(FakeGandiClient(), PRODUCTS)
    found = await provider.quote(Environment.SANDBOX, TOKEN, request)
    assert found.request == request
    return found.price.amount, found.price_before_taxes.amount


async def test_a_band_price_is_per_month_and_per_slot() -> None:
    assert await quote(MailQuoteRequest("standard", 12, 2)) == (Decimal(144), Decimal(120))
    assert await quote(MailQuoteRequest("standard", 1)) == (Decimal("7.2"), Decimal(6))
    assert await quote(MailQuoteRequest("premium", 1)) == (Decimal(12), Decimal(10))


async def test_a_missing_or_ambiguous_price_is_refused() -> None:
    for request in (MailQuoteRequest("standard", 6), MailQuoteRequest("unknown", 12)):
        with pytest.raises(NoPriceForDurationError):
            await quote(request)
    with pytest.raises(AmbiguousPriceError):
        await quote(MailQuoteRequest("premium", 12))
