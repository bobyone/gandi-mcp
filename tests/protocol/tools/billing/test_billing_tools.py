# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise Billing through the MCP protocol."""

import pytest
from mcp.client import Client

from gandi_mcp.accounts.account_draft import AccountDraft
from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.exceptions import GandiPermissionError
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.protocol.error_presenter import PERMISSION
from gandi_mcp.protocol.server_factory import create_server
from gandi_mcp.protocol.tools.billing.billing_tools import BillingTools
from gandi_mcp.protocol.tools.endpoint_tool_runner import EndpointToolRunner
from tests.doubles.fake_gandi_client import FakeGandiClient
from tests.protocol.tools import test_accounts_tools as accounts_tests
from tests.protocol.tools.test_accounts_tools import TOKEN, Setup, data, error_text

pytestmark = pytest.mark.anyio
setup = accounts_tests.setup
ORGANIZATION = "c808963d-0990-4c9d-b2e7-a51dec9a04f6"


def billing_client(setup: Setup, gandi: FakeGandiClient) -> Client:
    executor = OperationExecutor(setup.accounts, setup.secrets, gandi, setup.confirmation)
    runner = EndpointToolRunner(executor, setup.tools, ())
    return Client(create_server("1.0.0", [BillingTools(runner)]))


async def test_read_only_account_can_read_its_billing_and_gandi_controls_other_access(
    setup: Setup,
) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX, True), TOKEN)
    summary: JsonValue = {"annual_balance": 123, "outstanding_amount": 0}
    gandi = FakeGandiClient(
        [
            GandiResponse(200, summary),
            GandiResponse(200, summary),
            GandiPermissionError("access refused"),
        ]
    )
    async with billing_client(setup, gandi) as session:
        own = data(await session.call_tool("billing_summary", {}))
        arguments = {"organization_id": ORGANIZATION}
        other = data(await session.call_tool("billing_summary", arguments))
        denied = await session.call_tool("billing_summary", arguments)

    assert own["untrusted_data"] == other["untrusted_data"] == summary
    assert error_text(denied).endswith(PERMISSION.singular)
    assert [(call.method, call.path) for call in gandi.calls] == [
        ("GET", ("billing", "info")),
        ("GET", ("billing", "info", ORGANIZATION)),
        ("GET", ("billing", "info", ORGANIZATION)),
    ]


@pytest.mark.parametrize(
    ("product_type", "name"), [("mailboxv2", "standard"), ("issued-cert", "standard")]
)
async def test_read_only_account_can_read_prices_with_filters(
    setup: Setup, product_type: str, name: str
) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX, True), TOKEN)
    prices: JsonValue = {"currency": "EUR", "products": []}
    gandi = FakeGandiClient([GandiResponse(200, prices), GandiResponse(200, prices)])
    async with billing_client(setup, gandi) as session:
        arguments = {"product_type": product_type, "names": [name], "processes": ["create"]}
        default = data(await session.call_tool("billing_prices", arguments))
        filtered = data(
            await session.call_tool(
                "billing_prices",
                {
                    **arguments,
                    "currency": "EUR",
                    "country": "FR",
                    "duration_unit": "y",
                    "max_duration": 2,
                    "extension": ".fr",
                    "page": 2,
                    "per_page": 25,
                },
            )
        )

    assert default["untrusted_data"] == filtered["untrusted_data"] == prices
    first, second = gandi.calls
    assert first.path == second.path == ("billing", "price", product_type)
    assert first.query == {"name": [name], "processes": ["create"], "page": 1, "per_page": 100}
    assert second.query == {
        "name": [name],
        "processes": ["create"],
        "page": 2,
        "per_page": 25,
        "currency": "EUR",
        "country": "FR",
        "duration_unit": "y",
        "max_duration": 2,
        "extension": ".fr",
    }


@pytest.mark.parametrize("overrides", [{"product_type": "unknown"}, {"names": ["bad/name"]}])
async def test_invalid_price_filters_never_reach_gandi(
    setup: Setup, overrides: dict[str, object]
) -> None:
    await accounts_tests.add(setup, "Tests")
    gandi = FakeGandiClient()
    async with billing_client(setup, gandi) as session:
        result = await session.call_tool(
            "billing_prices",
            {
                "product_type": "domain",
                "names": [".com"],
                "processes": ["create"],
                **overrides,
            },
        )

    assert result.is_error
    assert not gandi.calls
