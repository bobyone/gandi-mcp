# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the certificate quotes read from the Gandi Billing catalogue."""

from decimal import Decimal

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.certificates.package_name import PackageName
from gandi_mcp.certificates.quotes.certificate_process import CertificateProcess
from gandi_mcp.certificates.quotes.certificate_quote_request import CertificateQuoteRequest
from gandi_mcp.certificates.quotes.gandi.gandi_certificate_quote_provider import (
    GandiCertificateQuoteProvider,
)
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.quotes.exceptions import (
    AmbiguousPriceError,
    NoPriceForDurationError,
    QuoteUnavailableError,
)
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.fake_gandi_client import FakeGandiClient

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")
ORGANIZATION = OrganizationId("7d6a3a3e-1b2c-4d5e-8f90-0123456789ab")
REQUEST = CertificateQuoteRequest(PackageName("cert_std_1_0_0"), CertificateProcess.CREATE)


def band(unit: str, low: int, high: int, after: JsonValue, before: JsonValue) -> JsonValue:
    return {
        "duration_unit": unit,
        "min_duration": low,
        "max_duration": high,
        "price_after_taxes": after,
        "price_before_taxes": before,
    }


def catalogue(*bands: JsonValue, process: str = "create") -> JsonValue:
    return {
        "currency": "eur",
        "products": [
            {"name": "cert_std_3_0_0", "process": "create", "prices": [band("y", 1, 1, 1, 1)]},
            {"name": "cert_std_1_0_0", "process": process, "prices": list(bands)},
        ],
    }


async def quote(
    data: JsonValue, request: CertificateQuoteRequest = REQUEST
) -> tuple[Quote, FakeGandiClient]:
    client = FakeGandiClient([GandiResponse(200, data)])
    result = await GandiCertificateQuoteProvider(client).quote(
        Environment.PRODUCTION, TOKEN, request
    )
    return result, client


async def test_the_band_of_one_year_of_the_package_and_process_is_the_price() -> None:
    result, client = await quote(
        catalogue(band("y", 2, 5, 90, 75), band("y", 1, 1, "21.60", "18.00"))
    )

    assert result.price.amount == Decimal("21.60")
    assert result.price.currency == "EUR"
    assert result.price_before_taxes.amount == Decimal("18.00")
    assert client.calls[0].path == ("billing", "price", "issued-cert")
    assert client.calls[0].query == {"name": ["cert_std_1_0_0"], "processes": ["create"]}


async def test_a_band_in_months_is_a_monthly_price_times_twelve_for_the_organization() -> None:
    request = CertificateQuoteRequest(
        PackageName("cert_std_1_0_0"), CertificateProcess.RENEW, ORGANIZATION
    )

    result, client = await quote(catalogue(band("m", 1, 12, 5, 4), process="renew"), request)

    assert result.price.amount == Decimal(60)
    assert result.price_before_taxes.amount == Decimal(48)
    assert client.calls[0].query == {
        "name": ["cert_std_1_0_0"],
        "processes": ["renew"],
        "sharing_id": str(ORGANIZATION),
    }


async def test_consistent_yearly_and_monthly_bands_give_one_price() -> None:
    result, _ = await quote(catalogue(band("y", 1, 1, 60, 48), band("m", 1, 12, 5, 4)))

    assert result.price.amount == Decimal(60)


@pytest.mark.parametrize(
    ("data", "error"),
    [
        ({"products": []}, QuoteUnavailableError),
        ({"currency": "EUR"}, QuoteUnavailableError),
        ({"currency": "EUR", "products": [{"name": "other"}]}, QuoteUnavailableError),
        (catalogue(band("y", 2, 3, 1, 1), band("week", 1, 99, 1, 1)), NoPriceForDurationError),
        (catalogue(band("y", 1, 1, 24, 20), band("m", 1, 12, 3, 2)), AmbiguousPriceError),
        (catalogue(band("y", 1, 1, "free", 1)), GandiUnexpectedResponseError),
        (catalogue(band("y", 1, 1, True, 1)), GandiUnexpectedResponseError),
        (catalogue("odd", band("y", True, 1, 1, 1)), NoPriceForDurationError),
    ],
)
async def test_a_missing_unclear_or_invalid_price_is_refused(
    data: JsonValue, error: type[Exception]
) -> None:
    with pytest.raises(error):
        await quote(data)
