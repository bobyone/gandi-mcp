# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests of the certificate order, with a double of the Gandi client."""

import hashlib
from decimal import Decimal

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.certificates.certificate_names import certificate_names
from gandi_mcp.certificates.csr import Csr
from gandi_mcp.certificates.dcv_method import DcvMethod
from gandi_mcp.certificates.exceptions import TooManyNamesError
from gandi_mcp.certificates.package_name import PackageName
from gandi_mcp.certificates.quotes.certificate_process import CertificateProcess
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.operations.certificate.billable.certificate_order import CertificateOrder
from gandi_mcp.operations.certificate.certificate_messages import ORDER
from gandi_mcp.quotes.money import Money
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.routed_gandi_client import RoutedGandiClient

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")
ENVIRONMENT = Environment.PRODUCTION
PEM = "-----BEGIN CERTIFICATE REQUEST-----\nMIIBYjCB\nzA==\n-----END CERTIFICATE REQUEST-----\n"
CSR = Csr(PEM)
PACKAGE = PackageName("cert_std_3_0_0")
ORGANIZATION = OrganizationId("7d6a3a3e-1b2c-4d5e-8f90-0123456789ab")


def gandi(package: JsonValue, parameters: JsonValue) -> RoutedGandiClient:
    client = RoutedGandiClient()
    client.answer(("certificate", "packages", PACKAGE.value), package)
    client.answer_to("POST", ("certificate", "dcv_params"), parameters, 200)
    return client


def order(*names: str, method: DcvMethod | None = None) -> CertificateOrder:
    return CertificateOrder(PACKAGE, CSR, certificate_names(list(names)), method)


async def test_the_names_of_the_csr_are_read_checked_and_described() -> None:
    client = gandi(
        {"max_domains": 3, "wildcard": False},
        {"fqdns": ["example.com", "WWW.example.com", 7]},
    )
    operation = order("www.example.com", method=DcvMethod.DNS)

    await operation.prepare(client, ENVIRONMENT, TOKEN)

    text = operation.describe()
    assert text.message == ORDER
    assert dict(text.params) == {
        "package": "cert_std_3_0_0",
        "names": "example.com, www.example.com",
    }
    assert client.sent[1] == (
        "POST",
        ("certificate", "dcv_params"),
        {"csr": PEM, "package": "cert_std_3_0_0", "altnames": ["www.example.com"]},
        False,
    )


@pytest.mark.parametrize(
    ("package", "names"),
    [
        ({"max_domains": 1, "wildcard": True}, ["example.com", "www.example.com"]),
        ({"max_domains": 3, "wildcard": False}, ["*.example.com"]),
        ({"max_domains": 3}, ["*.example.com"]),
    ],
)
async def test_names_the_package_does_not_cover_are_refused(
    package: JsonValue, names: list[str]
) -> None:
    fqdns: list[JsonValue] = list(names)
    with pytest.raises(TooManyNamesError):
        await order().prepare(gandi(package, {"fqdns": fqdns}), ENVIRONMENT, TOKEN)


async def test_a_package_that_says_nothing_lets_gandi_judge() -> None:
    operation = order()

    await operation.prepare(gandi("odd", {"fqdns": ["example.com"]}), ENVIRONMENT, TOKEN)

    assert dict(operation.describe().params)["names"] == "example.com"


async def test_dcv_parameters_without_names_are_refused() -> None:
    answers: list[JsonValue] = [{"dcv_method": "dns"}, ["odd"]]
    for parameters in answers:
        with pytest.raises(GandiUnexpectedResponseError):
            await order().prepare(gandi({"max_domains": 3}, parameters), ENVIRONMENT, TOKEN)


def test_the_order_is_one_year_of_the_package_bound_to_the_csr() -> None:
    operation = order("www.example.com", method=DcvMethod.HTTP)
    request = operation.quote_request(ORGANIZATION)
    quote = Quote(request, Money(Decimal(48), "EUR"), Money(Decimal(40), "EUR"))

    assert (request.package, request.process, request.years) == (
        PACKAGE,
        CertificateProcess.CREATE,
        1,
    )
    assert request.paying_organization == ORGANIZATION
    assert operation.order_path == ("certificate", "issued-certs")
    assert operation.supports_dry_run
    assert operation.follow_up == "certificate_details"
    assert operation.order_body(quote) == {
        "package": "cert_std_3_0_0",
        "csr": PEM,
        "duration": 1,
        "altnames": ["www.example.com"],
        "dcv_method": "http",
    }
    assert operation.parameters() == {
        "package": "cert_std_3_0_0",
        "csr_sha256": hashlib.sha256(PEM.encode("utf-8")).hexdigest(),
        "altnames": ["www.example.com"],
        "dcv_method": "http",
    }
    assert order().order_body(quote) == {"package": "cert_std_3_0_0", "csr": PEM, "duration": 1}
