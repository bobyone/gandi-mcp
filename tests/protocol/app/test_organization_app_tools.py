# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Protocol tests of the "Organizations" screen tools: full details for the App only."""

from typing import Any

import pytest
from mcp.client import Client

from gandi_mcp.accounts.account_draft import AccountDraft
from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.confirmation.channels.local_link_channel import LocalLinkChannel
from gandi_mcp.confirmation.confirmation_service import ConfirmationService
from gandi_mcp.content.organization_redactor import OrganizationRedactor
from gandi_mcp.content.secret_field_filter import SecretFieldFilter
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.interaction.link_presenter import LinkPresenter
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.protocol.app.app_resource import APP_URI
from gandi_mcp.protocol.app.organization_app_tools import OrganizationAppTools
from gandi_mcp.protocol.server_factory import create_server
from gandi_mcp.protocol.tools.endpoint_tool_runner import EndpointToolRunner
from gandi_mcp.protocol.tools.organizations.organization_resource_tools import (
    OrganizationResourceTools,
)
from tests.doubles.fake_confirmation_page import FakeConfirmationPage
from tests.doubles.fake_gandi_client import FakeGandiClient
from tests.doubles.source_translator import SourceTranslator
from tests.protocol.app.test_accounts_app_tools import McpAppsSupport
from tests.protocol.tools import test_accounts_tools as accounts_tests
from tests.protocol.tools.livedns.test_livedns_read_tools import AppResource
from tests.protocol.tools.organizations.test_organization_resource_tools import (
    CREATE_DETAILS,
    CUSTOMER,
    ORGANIZATION,
)
from tests.protocol.tools.test_accounts_tools import TOKEN, Setup, data, error_text

pytestmark = pytest.mark.anyio
setup = accounts_tests.setup
DETAILS: dict[str, JsonValue] = {
    "id": ORGANIZATION,
    "name": "Test Organization",
    "type": "company",
    "orgname": "Test Legal Name",
    "email": "contact@example.org",
    "phone": "+33.123456789",
    "streetaddr": "1 Test Street",
}
READS = [
    ("app_user_identity", {}, ("organization", "user-info")),
    (
        "app_organization",
        {"organization_id": ORGANIZATION},
        ("organization", "organizations", ORGANIZATION),
    ),
    (
        "app_organization_customers",
        {"organization_id": ORGANIZATION},
        ("organization", "organizations", ORGANIZATION, "customers"),
    ),
    (
        "app_organization_customer",
        {"organization_id": ORGANIZATION, "customer_id": CUSTOMER},
        ("organization", "organizations", ORGANIZATION, "customers", CUSTOMER),
    ),
]
WRITES: list[tuple[str, dict[str, Any]]] = [
    (
        "app_organization_create",
        {
            "organization_type": "company",
            "country": "FR",
            "language": "fr",
            "details": {**CREATE_DETAILS, "name": "Test", "orgname": "Test Legal Name"},
        },
    ),
    ("app_organization_update", {"organization_id": ORGANIZATION, "details": {"city": "Lyon"}}),
    (
        "app_customer_create",
        {
            "organization_id": ORGANIZATION,
            "organization_type": "company",
            "country": "FR",
            "details": CREATE_DETAILS,
        },
    ),
    (
        "app_customer_update",
        {"organization_id": ORGANIZATION, "customer_id": CUSTOMER, "details": {"city": "Lyon"}},
    ),
]


def server(setup: Setup, gandi: FakeGandiClient) -> Any:
    channel = LocalLinkChannel(
        setup.pending, FakeConfirmationPage(), LinkPresenter(setup.browser), SourceTranslator()
    )
    confirmation = ConfirmationService([channel], setup.pending)
    executor = OperationExecutor(setup.accounts, setup.secrets, gandi, confirmation)
    return create_server(
        "1.0.0",
        [
            OrganizationResourceTools(
                EndpointToolRunner(executor, setup.tools, (OrganizationRedactor(),))
            )
        ],
        app_modules=[
            AppResource(),
            OrganizationAppTools(
                EndpointToolRunner(executor, setup.tools, (SecretFieldFilter(),)), setup.tools
            ),
        ],
    )


def app_client(setup: Setup, gandi: FakeGandiClient) -> Client:
    return Client(server(setup, gandi), extensions=[McpAppsSupport()])


async def add(setup: Setup, *, read_only: bool = False) -> None:
    await setup.accounts.add(
        AccountDraft(AccountName("Tests"), Environment.SANDBOX, read_only), TOKEN
    )


async def test_the_tools_are_bound_to_the_app_only(setup: Setup) -> None:
    async with app_client(setup, FakeGandiClient()) as session:
        tools = {tool.name: tool for tool in (await session.list_tools()).tools}

    for name, _arguments in WRITES:
        assert (tools[name].meta or {})["ui"] == {"resourceUri": APP_URI, "visibility": ["app"]}
        annotations = tools[name].annotations
        assert annotations is not None
        assert not annotations.read_only_hint
    for name, _arguments, _path in READS:
        annotations = tools[name].annotations
        assert annotations is not None
        assert annotations.read_only_hint


@pytest.mark.parametrize(("tool", "arguments", "path"), READS)
async def test_the_app_reads_the_full_details(
    setup: Setup, tool: str, arguments: dict[str, str], path: tuple[str, ...]
) -> None:
    await add(setup, read_only=True)
    gandi = FakeGandiClient([GandiResponse(200, DETAILS), GandiResponse(200, DETAILS)])

    async with app_client(setup, gandi) as session:
        app = data(await session.call_tool(tool, arguments))

    assert app["untrusted_data"]["email"] == "contact@example.org"
    assert app["untrusted_data"]["streetaddr"] == "1 Test Street"
    assert gandi.calls[0].path == path


async def test_the_model_tool_still_hides_the_details(setup: Setup) -> None:
    await add(setup)
    gandi = FakeGandiClient([GandiResponse(200, DETAILS)])

    async with app_client(setup, gandi) as session:
        model = data(
            await session.call_tool("organization_details", {"organization_id": ORGANIZATION})
        )

    assert "contact@example.org" not in str(model)
    assert model["untrusted_data"]["orgname"] == "Test Legal Name"


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [(tool, arguments) for tool, arguments, _path in READS] + WRITES,
)
async def test_the_tools_are_refused_without_mcp_apps(
    setup: Setup, tool: str, arguments: dict[str, Any]
) -> None:
    await add(setup)
    gandi = FakeGandiClient([GandiResponse(200, DETAILS)])

    async with Client(server(setup, gandi)) as session:
        result = await session.call_tool(tool, arguments)

    assert "only be used from the Gandi app" in error_text(result)
    assert not gandi.calls


@pytest.mark.parametrize(("tool", "arguments"), WRITES)
async def test_a_read_only_account_writes_nothing(
    setup: Setup, tool: str, arguments: dict[str, Any]
) -> None:
    await add(setup, read_only=True)
    gandi = FakeGandiClient()

    async with app_client(setup, gandi) as session:
        result = await session.call_tool(tool, arguments)

    assert "read-only" in error_text(result)
    assert not gandi.calls


async def test_creation_sends_the_given_details_without_confirmation(setup: Setup) -> None:
    await add(setup)
    gandi = FakeGandiClient([GandiResponse(201, {"id": CUSTOMER, "message": "1 Test Street"})])
    tool, arguments = WRITES[0]

    async with app_client(setup, gandi) as session:
        result = data(await session.call_tool(tool, arguments))

    assert result["status"] == "done"
    assert result["untrusted_data"] == {"id": CUSTOMER}
    assert not setup.browser.opened
    assert [(call.method, call.path, call.body) for call in gandi.calls] == [
        (
            "POST",
            ("organization", "organizations"),
            {
                "type": "company",
                "country": "FR",
                "lang": "fr",
                "reseller": False,
                **arguments["details"],
            },
        )
    ]


async def test_customer_creation_sends_the_given_details(setup: Setup) -> None:
    await add(setup)
    gandi = FakeGandiClient([GandiResponse(201, {"id": CUSTOMER})])
    tool, arguments = WRITES[2]

    async with app_client(setup, gandi) as session:
        result = data(await session.call_tool(tool, arguments))

    assert result["untrusted_data"] == {"id": CUSTOMER}
    assert gandi.calls[0].path == ("organization", "organizations", ORGANIZATION, "customers")
    assert gandi.calls[0].body == {"type": "company", "country": "FR", **CREATE_DETAILS}


async def test_updates_send_only_the_changed_values(setup: Setup) -> None:
    await add(setup)
    gandi = FakeGandiClient([GandiResponse(204, None), GandiResponse(204, None)])

    async with app_client(setup, gandi) as session:
        organization = data(
            await session.call_tool(
                "app_organization_update",
                {"organization_id": ORGANIZATION, "details": {"city": " Lyon "}, "language": "en"},
            )
        )
        customer = data(
            await session.call_tool(
                "app_customer_update",
                {
                    "organization_id": ORGANIZATION,
                    "customer_id": CUSTOMER,
                    "details": {
                        "email": "new@example.org",
                        "siren": "123456789",
                        "vat_number": "FR12345678901",
                    },
                    "email_propagation": "match",
                },
            )
        )

    assert organization["status"] == customer["status"] == "done"
    assert [(call.method, call.path, call.body) for call in gandi.calls] == [
        ("PATCH", ("organization", "organizations", ORGANIZATION), {"lang": "en", "city": "Lyon"}),
        (
            "PATCH",
            ("organization", "organizations", ORGANIZATION, "customers", CUSTOMER),
            {
                "sync_contact_email": "match",
                "email": "new@example.org",
                "siren": "123456789",
                "vat_number": "FR12345678901",
            },
        ),
    ]


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        (WRITES[0][0], {**WRITES[0][1], "details": {**CREATE_DETAILS, "email": "bad-address"}}),
        (WRITES[0][0], {**WRITES[0][1], "details": CREATE_DETAILS}),
        (WRITES[0][0], {**WRITES[0][1], "details": {**CREATE_DETAILS, "siren": "12"}}),
        (WRITES[0][0], {**WRITES[0][1], "details": {**CREATE_DETAILS, "reference": "a\u0000b"}}),
        (WRITES[1][0], {"organization_id": ORGANIZATION, "details": {"streetaddr": "1 St\nX"}}),
        (WRITES[1][0], {"organization_id": ORGANIZATION, "details": {}}),
        (WRITES[1][0], {"organization_id": ORGANIZATION, "details": {"orgname": "New"}}),
        (WRITES[2][0], {**WRITES[2][1], "details": {**CREATE_DETAILS, "name": "Not accepted"}}),
        (WRITES[3][0], {**WRITES[3][1], "details": {"state": "DE-BE"}, "country": "FR"}),
        (
            WRITES[3][0],
            {**WRITES[3][1], "details": {"city": "Lyon"}, "email_propagation": "always"},
        ),
    ],
)
async def test_invalid_details_send_nothing(
    setup: Setup, tool: str, arguments: dict[str, Any]
) -> None:
    await add(setup)
    gandi = FakeGandiClient()

    async with app_client(setup, gandi) as session:
        result = await session.call_tool(tool, arguments)

    assert result.is_error
    assert "bad-address" not in error_text(result)
    assert not gandi.calls


async def test_individual_customer_names_stay_read_only(setup: Setup) -> None:
    await add(setup)
    gandi = FakeGandiClient([GandiResponse(200, {"id": CUSTOMER, "type": "individual"})])

    async with app_client(setup, gandi) as session:
        result = await session.call_tool(
            "app_customer_update",
            {
                "organization_id": ORGANIZATION,
                "customer_id": CUSTOMER,
                "details": {"lastname": "X"},
            },
        )

    assert result.is_error
    assert [call.method for call in gandi.calls] == ["GET"]
