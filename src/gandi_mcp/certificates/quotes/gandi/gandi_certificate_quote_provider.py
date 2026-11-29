# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Quotes of the certificate orders from the Gandi Billing catalogue (ADR 24)."""

from decimal import Decimal, InvalidOperation

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.certificates.quotes.certificate_quote_request import CertificateQuoteRequest
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_client import GandiClient, QueryValue
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.quotes.exceptions import (
    AmbiguousPriceError,
    NoPriceForDurationError,
    QuoteUnavailableError,
)
from gandi_mcp.quotes.money import Money
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.quotes.quote_provider import QuoteProvider
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken

PRICE_PATH = ("billing", "price", "issued-cert")
UNITS = {"y": 1, "year": 1, "m": 12, "month": 12}
"""Units of a band, as the number of that unit in one year."""


def _amount(value: JsonValue) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        raise GandiUnexpectedResponseError("Gandi returned a price that is not a number")
    try:
        return Decimal(str(value))
    except InvalidOperation as error:
        raise GandiUnexpectedResponseError("Gandi returned an invalid price") from error


def _int(value: JsonValue) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _product(data: JsonValue, request: CertificateQuoteRequest) -> dict[str, JsonValue]:
    products = data.get("products") if isinstance(data, dict) else None
    if not isinstance(products, list):
        raise QuoteUnavailableError("Gandi returned no certificate price")
    for product in products:
        if (
            isinstance(product, dict)
            and product.get("name") == request.package.value
            and product.get("process") == request.process.value
        ):
            return product
    raise QuoteUnavailableError(f"no price for {request.package.value} ({request.process.value})")


def _band(product: dict[str, JsonValue], years: int) -> dict[str, JsonValue]:
    """The one band covering the duration, whatever its unit (years or months)."""
    prices = product.get("prices")
    matching: list[dict[str, JsonValue]] = []
    for band in prices if isinstance(prices, list) else []:
        if not isinstance(band, dict):
            continue
        per_year = UNITS.get(str(band.get("duration_unit")))
        low, high = _int(band.get("min_duration")), _int(band.get("max_duration"))
        if per_year is None or low is None or high is None:
            continue
        if low <= years * per_year <= high:
            matching.append(band)
    if not matching:
        raise NoPriceForDurationError(f"no certificate price for {years} year")
    amounts = {
        (str(b.get("price_after_taxes")), str(b.get("price_before_taxes"))) for b in matching
    }
    if len(amounts) > 1:
        raise AmbiguousPriceError("several certificate prices for the duration")
    return matching[0]


class GandiCertificateQuoteProvider(QuoteProvider[CertificateQuoteRequest]):
    """Price a certificate order with ``GET /billing/price/issued-cert``.

    The product is the package name and the process ``create`` or ``renew``; the
    band covering one year is taken as the price of that year. Gandi does not
    document these names nor the unit, so the orders stay behind the
    ``features.certificate_orders`` flag until a real answer confirms them (ADR 24).
    """

    def __init__(self, client: GandiClient) -> None:
        self._client = client

    async def quote(
        self,
        environment: Environment,
        token: PersonalAccessToken,
        request: CertificateQuoteRequest,
    ) -> Quote:
        """Raises: QuoteUnavailableError, NoPriceForDurationError, AmbiguousPriceError,
        GandiError."""
        query: dict[str, QueryValue] = {
            "name": [request.package.value],
            "processes": [request.process.value],
        }
        if request.paying_organization is not None:
            query["sharing_id"] = str(request.paying_organization)
        response = await self._client.request(environment, token, "GET", PRICE_PATH, query=query)
        data = response.data
        currency = data.get("currency") if isinstance(data, dict) else None
        if not isinstance(currency, str):
            raise QuoteUnavailableError("Gandi returned no currency")
        band = _band(_product(data, request), request.years)
        return Quote(
            request,
            Money(_amount(band.get("price_after_taxes")), currency),
            Money(_amount(band.get("price_before_taxes")), currency),
            discount=band.get("discount") is True,
        )
