# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

"""Exercise Web Hosting reads from MCP to the HTTP transport."""

from collections.abc import Callable

import httpx2
import pytest
from mcp.client import Client

from gandi_mcp.accounts.account_draft import AccountDraft
from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.content.long_text_filter import LongTextFilter
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.protocol.error_presenter import PERMISSION, UNEXPECTED_ANSWER
from gandi_mcp.protocol.server_factory import create_server
from gandi_mcp.protocol.tools.endpoint_tool_runner import EndpointToolRunner
from gandi_mcp.protocol.tools.web_hosting.web_hosting_tools import WebHostingTools
from gandi_mcp.protocol.untrusted_result_presenter import UNTRUSTED_NOTICE
from tests.gandi.http.test_http_gandi_client import client_with
from tests.protocol.tools import test_accounts_tools as accounts_tests
from tests.protocol.tools.test_accounts_tools import TOKEN, Setup, data, error_text

pytestmark = pytest.mark.anyio
setup = accounts_tests.setup
INSTANCE_ID = "c808963d-0990-4c9d-b2e7-a51dec9a04f6"
FQDN = "xn--bcher-kva.example"
INSTANCES_PATH = "/v5/simplehosting/instances"
VIRTUAL_HOSTS_PATH = f"{INSTANCES_PATH}/{INSTANCE_ID}/vhosts"
type HostingClient = Callable[[Callable[[httpx2.Request], httpx2.Response]], Client]


@pytest.fixture
async def hosting_client(setup: Setup) -> HostingClient:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX, True), TOKEN)

    def build(handler: Callable[[httpx2.Request], httpx2.Response]) -> Client:
        gandi = client_with(handler)
        executor = OperationExecutor(setup.accounts, setup.secrets, gandi, setup.confirmation)
        runner = EndpointToolRunner(executor, setup.tools, [LongTextFilter(280)])
        return Client(create_server("1.0.0", [WebHostingTools(runner)], closers=[gandi.close]))

    return build


@pytest.mark.parametrize(
    ("tool", "arguments", "path", "body", "expected"),
    [
        (
            "web_hosting_instance_list",
            {"page": 2, "per_page": 1},
            INSTANCES_PATH,
            [{"id": INSTANCE_ID, "name": "Website", "password": "private"}],
            [{"id": INSTANCE_ID, "name": "Website"}],
        ),
        (
            "web_hosting_instance_details",
            {"instance_id": INSTANCE_ID.upper(), "account": "Tests"},
            f"{INSTANCES_PATH}/{INSTANCE_ID}",
            {"id": INSTANCE_ID, "name": "X" * 281, "access_information": {"url": "private"}},
            {"id": INSTANCE_ID, "name": {"withheld": "long_text", "length": 281}},
        ),
        (
            "web_hosting_virtual_host_list",
            {"instance_id": INSTANCE_ID, "page": 2, "per_page": 1},
            VIRTUAL_HOSTS_PATH,
            [{"fqdn": FQDN, "status": "running", "linked_dns_zone": {"txt": "private"}}],
            [{"fqdn": FQDN, "status": "running"}],
        ),
        (
            "web_hosting_virtual_host_details",
            {"instance_id": INSTANCE_ID, "virtual_host": "bücher.example"},
            f"{VIRTUAL_HOSTS_PATH}/{FQDN}",
            {"fqdn": FQDN, "status": "running", "application": {"parameters": {"key": "private"}}},
            {"fqdn": FQDN, "status": "running"},
        ),
    ],
)
async def test_reads_are_scoped_paginated_and_minimized(
    hosting_client: HostingClient,
    *,
    tool: str,
    arguments: dict[str, object],
    path: str,
    body: object,
    expected: object,
) -> None:
    queries: list[dict[str, str]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "GET"
        assert request.url.host == "api.sandbox.gandi.net"
        assert request.headers["Authorization"] == f"Bearer {TOKEN.reveal()}"
        assert request.url.path == path
        queries.append(dict(request.url.params))
        return httpx2.Response(200, json=body, headers={"Total-Count": "3"})

    async with hosting_client(handler) as session:
        tools = await session.list_tools()
        annotations = next(listed.annotations for listed in tools.tools if listed.name == tool)
        assert annotations is not None
        assert annotations.read_only_hint
        result = data(await session.call_tool(tool, arguments))

    assert result["notice"] == UNTRUSTED_NOTICE
    assert result["untrusted_data"] == expected
    if "page" in arguments:
        assert queries == [{"page": "2", "per_page": "1"}]
        assert result["page"] == 2
        assert result["per_page"] == 1
        assert result["total_count"] == 3
    else:
        assert queries == [{}]
        assert "page" not in result


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("web_hosting_instance_details", {"instance_id": "../example"}),
        ("web_hosting_virtual_host_list", {"instance_id": INSTANCE_ID, "page": 0}),
        ("web_hosting_instance_list", {"account": "Other"}),
        (
            "web_hosting_virtual_host_details",
            {"instance_id": INSTANCE_ID, "virtual_host": "../example"},
        ),
    ],
)
async def test_invalid_inputs_never_reach_gandi(
    hosting_client: HostingClient,
    tool: str,
    arguments: dict[str, object],
) -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(500)

    async with hosting_client(handler) as session:
        result = await session.call_tool(tool, arguments)

    assert result.is_error
    assert requests == []


@pytest.mark.parametrize(
    ("status", "body", "message"),
    [
        (403, {"message": "private connection information"}, PERMISSION.singular),
        (200, {"access_information": "private connection information"}, UNEXPECTED_ANSWER.singular),
    ],
)
async def test_failed_reads_keep_upstream_content_private(
    hosting_client: HostingClient,
    status: int,
    body: dict[str, str],
    message: str,
) -> None:
    async with hosting_client(lambda request: httpx2.Response(status, json=body)) as session:
        result = await session.call_tool(
            "web_hosting_instance_details", {"instance_id": INSTANCE_ID}
        )

    assert result.is_error
    assert error_text(result).endswith(message)
    assert "private connection information" not in error_text(result)
