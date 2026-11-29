# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests of the certificate changes, with a double of the Gandi client."""

from collections.abc import Callable

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.certificates.exceptions import (
    CertificateError,
    CertificateNotReplaceableError,
    CertificateNotRevocableError,
    DcvResendUnavailableError,
)
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.operations.certificate import certificate_endpoints as endpoints
from gandi_mcp.operations.certificate.certificate_change import (
    CertificateChange,
    Details,
    common_name,
    email_validated,
    replaceable,
    revocable,
)
from gandi_mcp.operations.certificate.certificate_messages import REVOKE
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.routed_gandi_client import RoutedGandiClient

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")
ENVIRONMENT = Environment.PRODUCTION
ID = CertificateId("8f1f4c5a-3e1b-4f6b-9e1d-1b2c3d4e5f60")
PATH = ("certificate", "issued-certs", ID.value)
VALID: dict[str, JsonValue] = {
    "cn": "Example.COM",
    "status": "valid",
    "reissuable": True,
    "dcv_method": "email",
}

REQUIREMENTS: list[tuple[Callable[[Details], None], dict[str, JsonValue], type[Exception]]] = [
    (replaceable, {"reissuable": False}, CertificateNotReplaceableError),
    (revocable, {"status": "expired"}, CertificateNotRevocableError),
    (email_validated, {"dcv_method": "dns"}, DcvResendUnavailableError),
]


def client(details: JsonValue) -> RoutedGandiClient:
    gandi = RoutedGandiClient(accept_writes=True)
    gandi.answer(PATH, details)
    return gandi


@pytest.mark.parametrize(("requirement", "change", "error"), REQUIREMENTS)
def test_each_requirement_accepts_a_matching_certificate_only(
    requirement: Callable[[Details], None], change: dict[str, JsonValue], error: type[Exception]
) -> None:
    requirement(VALID)
    with pytest.raises(error):
        requirement({**VALID, **change})


def test_the_common_name_is_used_only_when_it_is_a_certificate_name() -> None:
    assert common_name(VALID) == "example.com"
    assert common_name({"cn": "*.Example.com"}) == "*.example.com"
    for bad in ({"cn": "not a name; rm"}, {"cn": 3}, {}):
        assert common_name(bad) is None


@pytest.mark.parametrize(("requirement", "change", "error"), REQUIREMENTS)
async def test_a_requirement_refuses_in_prepare_and_in_execute(
    requirement: Callable[[Details], None], change: dict[str, JsonValue], error: type[Exception]
) -> None:
    gandi = client({**VALID, **change})
    operation = CertificateChange(endpoints.REVOKE, ID, requirement=requirement)

    with pytest.raises(error):
        await operation.prepare(gandi, ENVIRONMENT, TOKEN)
    with pytest.raises(error):
        await operation.execute(gandi, ENVIRONMENT, TOKEN)

    assert [method for method, *_ in gandi.sent] == ["GET", "GET"]


async def test_a_prepared_change_names_the_certificate_then_runs_its_endpoint() -> None:
    gandi = client(VALID)
    operation = CertificateChange(endpoints.REVOKE, ID, requirement=revocable, sharing_id="org-1")

    await operation.prepare(gandi, ENVIRONMENT, TOKEN)
    response = await operation.execute(gandi, ENVIRONMENT, TOKEN)

    text = operation.describe()
    assert (text.message, dict(text.params)) == (REVOKE, {"name": "example.com"})
    assert operation.name == "certificate_revoke"
    assert operation.category is OperationCategory.DESTRUCTIVE
    assert operation.parameters()["query"] == {"sharing_id": "org-1"}
    assert response.status == 202
    assert gandi.calls[-1] == ("DELETE", PATH, {"sharing_id": "org-1"})


async def test_an_unprepared_change_is_described_by_its_identifier() -> None:
    operation = CertificateChange(endpoints.TAGS_REPLACE, ID, {"tags": []})

    assert dict(operation.describe().params) == {"name": ID.value}
    assert operation.parameters()["query"] == {}


async def test_a_change_without_requirement_reads_nothing_first() -> None:
    gandi = client(VALID)

    await CertificateChange(endpoints.TAGS_REPLACE, ID, {"tags": ["x"]}).execute(
        gandi, ENVIRONMENT, TOKEN
    )

    assert gandi.sent == [("PUT", (*PATH, "tags"), {"tags": ["x"]}, False)]


async def test_the_dry_run_goes_to_the_update_endpoint() -> None:
    gandi = client(VALID)
    operation = CertificateChange(endpoints.UPDATE, ID, {"dcv_method": "dns"}, replaceable)

    checked = await operation.check(gandi, ENVIRONMENT, TOKEN)

    assert checked is not None
    assert gandi.sent == [("PATCH", PATH, {"dcv_method": "dns"}, True)]


async def test_details_that_are_not_an_object_are_refused() -> None:
    operation = CertificateChange(endpoints.REVOKE, ID, requirement=revocable)

    with pytest.raises(GandiUnexpectedResponseError):
        await operation.prepare(client(["odd"]), ENVIRONMENT, TOKEN)


def test_every_certificate_error_derives_from_the_notion() -> None:
    for _, _, error in REQUIREMENTS:
        assert issubclass(error, CertificateError)
