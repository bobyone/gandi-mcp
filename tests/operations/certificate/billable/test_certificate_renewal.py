# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests of the certificate renewal, with a double of the Gandi client."""

from decimal import Decimal

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.certificates.csr import Csr
from gandi_mcp.certificates.dcv_method import DcvMethod
from gandi_mcp.certificates.exceptions import CertificateNotRenewableError
from gandi_mcp.certificates.package_name import PackageName
from gandi_mcp.certificates.quotes.certificate_process import CertificateProcess
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.operations.certificate.billable.certificate_renewal import CertificateRenewal
from gandi_mcp.operations.certificate.certificate_messages import RENEW
from gandi_mcp.quotes.money import Money
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.routed_gandi_client import RoutedGandiClient

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")
ENVIRONMENT = Environment.PRODUCTION
ID = CertificateId("8f1f4c5a-3e1b-4f6b-9e1d-1b2c3d4e5f60")
PATH = ("certificate", "issued-certs", ID.value)
PEM = "-----BEGIN CERTIFICATE REQUEST-----\nMIIBYjCB\nzA==\n-----END CERTIFICATE REQUEST-----\n"
DETAILS: dict[str, JsonValue] = {
    "cn": "example.com",
    "renewable": True,
    "package": {"name": "cert_std_1_0_0"},
}


def gandi(details: JsonValue) -> RoutedGandiClient:
    client = RoutedGandiClient()
    client.answer(PATH, details)
    return client


async def test_a_renewable_certificate_is_priced_as_its_package_and_named() -> None:
    operation = CertificateRenewal(ID, Csr(PEM), DcvMethod.DNS)

    await operation.prepare(gandi(DETAILS), ENVIRONMENT, TOKEN)

    request = operation.quote_request(None)
    quote = Quote(request, Money(Decimal(42), "EUR"), Money(Decimal(35), "EUR"))
    assert (request.package, request.process) == (
        PackageName("cert_std_1_0_0"),
        CertificateProcess.RENEW,
    )
    text = operation.describe()
    assert (text.message, dict(text.params)) == (RENEW, {"name": "example.com"})
    assert operation.order_path == PATH
    assert operation.order_body(quote) == {"duration": 1, "csr": PEM, "dcv_method": "dns"}
    assert operation.parameters()["certificate"] == ID.value
    assert operation.parameters()["csr_sha256"]


async def test_a_renewal_without_csr_sends_the_duration_only() -> None:
    operation = CertificateRenewal(ID)

    await operation.prepare(gandi({**DETAILS, "cn": "odd name"}), ENVIRONMENT, TOKEN)

    quote = Quote(operation.quote_request(None), Money(Decimal(1), "EUR"), Money(Decimal(1), "EUR"))
    assert operation.order_body(quote) == {"duration": 1}
    assert operation.parameters() == {
        "certificate": ID.value,
        "csr_sha256": None,
        "dcv_method": None,
    }
    assert dict(operation.describe().params) == {"name": ID.value}
    assert operation.supports_dry_run
    assert operation.follow_up == "certificate_details"


@pytest.mark.parametrize("renewable", [False, None, "yes"])
async def test_a_certificate_gandi_does_not_offer_to_renew_is_refused(
    renewable: JsonValue,
) -> None:
    details: dict[str, JsonValue] = {**DETAILS, "renewable": renewable}

    with pytest.raises(CertificateNotRenewableError):
        await CertificateRenewal(ID).prepare(gandi(details), ENVIRONMENT, TOKEN)


@pytest.mark.parametrize("package", [None, "cert_std_1_0_0", {"name": 3}, {}])
async def test_a_certificate_without_package_name_cannot_be_priced(package: JsonValue) -> None:
    details: dict[str, JsonValue] = {**DETAILS, "package": package}

    with pytest.raises(GandiUnexpectedResponseError):
        await CertificateRenewal(ID).prepare(gandi(details), ENVIRONMENT, TOKEN)
