# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Quotes of the mail orders from the Gandi mailbox products (current offer)."""

from decimal import Decimal

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.mail.capabilities.product_catalog_capable import ProductCatalogCapable
from gandi_mcp.mail.product_price import ProductPrice
from gandi_mcp.mail.quotes.mail_quote_request import MailQuoteRequest
from gandi_mcp.quotes.exceptions import AmbiguousPriceError, NoPriceForDurationError
from gandi_mcp.quotes.money import Money
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.quotes.quote_provider import QuoteProvider
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken

MONTH_UNITS = frozenset({"month", "m"})


def _band(prices: tuple[ProductPrice, ...], months: int) -> ProductPrice:
    """The one price band of the duration, in months."""
    matching = [
        band
        for band in prices
        if band.duration_unit in MONTH_UNITS and band.min_duration <= months <= band.max_duration
    ]
    if not matching:
        raise NoPriceForDurationError(f"no price for {months} months")
    if len({(band.price_after_taxes, band.price_before_taxes) for band in matching}) > 1:
        raise AmbiguousPriceError(f"several prices for {months} months")
    return matching[0]


class GandiMailQuoteProvider(QuoteProvider[MailQuoteRequest]):
    """Price with the products of the Mailbox API (``GET /mailbox/products``).

    A band price is taken as per month: the quote multiplies it by the duration and
    the quantity. Gandi does not document it, so the mail orders stay behind the
    ``features.mail_orders`` flag until a real answer confirms it (ADR 23).
    Only the current offer gives prices; the legacy offer orders nothing (ADR 21).
    """

    def __init__(self, client: GandiClient, catalog: ProductCatalogCapable) -> None:
        self._client = client
        self._catalog = catalog

    async def quote(
        self, environment: Environment, token: PersonalAccessToken, request: MailQuoteRequest
    ) -> Quote:
        """Raises: NoPriceForDurationError, AmbiguousPriceError, GandiError."""
        access = GandiAccess(self._client, environment, token)
        products = await self._catalog.products(access)
        product = next(
            (item for item in products if item.mailbox_type == request.mailbox_type), None
        )
        if product is None:
            raise NoPriceForDurationError(f"no price for the type {request.mailbox_type}")
        band = _band(product.prices, request.duration_months)
        units = Decimal(request.duration_months * request.quantity)
        after, before = band.price_after_taxes, band.price_before_taxes
        return Quote(
            request,
            Money(after.amount * units, after.currency),
            Money(before.amount * units, before.currency),
        )
