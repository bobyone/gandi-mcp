# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.exceptions import GandiConflictError
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.organization import organization_endpoints as endpoints
from gandi_mcp.operations.organization.organization_removal import OrganizationRemoval
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.fake_gandi_client import FakeGandiClient

pytestmark = pytest.mark.anyio
TOKEN = PersonalAccessToken("example-sandbox-token")


@pytest.mark.parametrize(
    ("endpoint", "customer", "read_path", "write_path", "body"),
    [
        (endpoints.DELETE, None, ("reseller",), ("reseller",), None),
        (
            endpoints.CUSTOMER_DELETE,
            "customer",
            ("reseller", "customers", "customer"),
            ("reseller", "customers", "customer"),
            None,
        ),
        (
            endpoints.CUSTOMER_RELEASE,
            "customer",
            ("reseller", "customers", "customer"),
            ("reseller", "action"),
            {"action": "release_resellee", "params": {"id": "customer"}},
        ),
    ],
)
async def test_prepares_a_private_description_without_changing_the_request(
    endpoint: Endpoint,
    customer: str | None,
    read_path: tuple[str, ...],
    write_path: tuple[str, ...],
    body: JsonValue,
) -> None:
    operation = OrganizationRemoval(endpoint, "reseller", customer)
    subject = operation.subject()
    done = GandiResponse(202, None)
    gandi = FakeGandiClient([GandiResponse(200, {"name": "  Example\n Name  "}), done])

    await operation.prepare(gandi, Environment.SANDBOX, TOKEN)
    assert operation.private_description
    assert operation.describe().params["target"] == f"Example Name ({customer or 'reseller'})"
    assert operation.subject() == subject
    assert await operation.execute(gandi, Environment.SANDBOX, TOKEN) == done

    prefix = ("organization", "organizations")
    lookup, removal = gandi.calls
    assert (lookup.method, lookup.path) == ("GET", (*prefix, *read_path))
    assert (removal.method, removal.path, removal.body) == (
        endpoint.method,
        (*prefix, *write_path),
        body,
    )


@pytest.mark.parametrize("response", [None, {"name": 42}, {"name": "   "}])
async def test_uses_the_identifier_when_the_target_has_no_name(response: JsonValue) -> None:
    operation = OrganizationRemoval(endpoints.DELETE, "reseller")
    gandi = FakeGandiClient([GandiResponse(200, response)])
    await operation.prepare(gandi, Environment.SANDBOX, TOKEN)
    assert operation.describe().params["target"] == "reseller"


async def test_release_conflicts_keep_the_generic_error_without_details() -> None:
    operation = OrganizationRemoval(endpoints.CUSTOMER_RELEASE, "reseller", "customer")
    gandi = FakeGandiClient([GandiConflictError("refused", details=("private detail",))])
    with pytest.raises(GandiConflictError) as error:
        await operation.execute(gandi, Environment.SANDBOX, TOKEN)
    assert error.value.details == ()
