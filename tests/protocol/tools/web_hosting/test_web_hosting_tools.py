# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

"""Exercise Web Hosting tools from MCP to the HTTP transport."""

import json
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


WRITE_ARGUMENTS: dict[str, object] = {
    "account": "Write",
    "instance_id": INSTANCE_ID,
    "virtual_host": "bücher.example",
}
CREATE_TOOL = "web_hosting_virtual_host_create"
DELETE_TOOL = "web_hosting_virtual_host_delete"
PURGE_TOOL = "web_hosting_virtual_host_cache_purge"


async def test_creation_sends_only_domain_name_and_reports_acceptance(
    hosting_client: HostingClient, setup: Setup
) -> None:
    await accounts_tests.add(setup, "Write")

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == VIRTUAL_HOSTS_PATH
        assert request.headers["Authorization"] == f"Bearer {TOKEN.reveal()}"
        assert json.loads(request.content) == {"fqdn": FQDN}
        return httpx2.Response(
            202,
            json={"fqdn": FQDN, "status": "pending", "application": {"password": "private"}},
            headers={"Content-Location": f"{VIRTUAL_HOSTS_PATH}/{FQDN}"},
        )

    async with hosting_client(handler) as session:
        result = data(await session.call_tool(CREATE_TOOL, WRITE_ARGUMENTS))

    assert result["status"] == "accepted"
    assert "web_hosting_virtual_host_details" in result["next_step"]
    assert result["notice"] == UNTRUSTED_NOTICE
    assert result["untrusted_data"] == {"fqdn": FQDN, "status": "pending"}


@pytest.mark.parametrize("tool", [CREATE_TOOL, DELETE_TOOL, PURGE_TOOL])
async def test_writes_require_writable_account_and_valid_target(
    hosting_client: HostingClient, setup: Setup, tool: str
) -> None:
    await accounts_tests.add(setup, "Write")
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(500)

    async with hosting_client(handler) as session:
        listed = {item.name: item for item in (await session.list_tools()).tools}
        annotations = listed[tool].annotations
        assert annotations is not None
        assert annotations.read_only_hint is False
        assert annotations.destructive_hint is (tool != CREATE_TOOL)
        refused = await session.call_tool(tool, {**WRITE_ARGUMENTS, "account": "Tests"})
        assert "read-only" in error_text(refused)
        for invalid in ({"instance_id": "invalid"}, {"virtual_host": "../example"}):
            assert (await session.call_tool(tool, {**WRITE_ARGUMENTS, **invalid})).is_error
    assert requests == []


@pytest.mark.parametrize(("tool", "suffix"), [(DELETE_TOOL, ""), (PURGE_TOOL, "/cache")])
async def test_destructive_writes_require_one_confirmation_for_the_operation_and_target(
    hosting_client: HostingClient, setup: Setup, tool: str, suffix: str
) -> None:
    alternate_token = accounts_tests.RENEWED
    setup.verifier.accept(Environment.SANDBOX, alternate_token)
    await setup.accounts.add(
        AccountDraft(AccountName("Write"), Environment.SANDBOX), alternate_token
    )
    await accounts_tests.add(setup, "Other")
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        assert request.method == "DELETE"
        assert request.url.path == f"{VIRTUAL_HOSTS_PATH}/{FQDN}{suffix}"
        assert request.headers["Authorization"] == f"Bearer {alternate_token.reveal()}"
        assert request.content == b""
        return httpx2.Response(204)

    async with hosting_client(handler) as session:
        declined = data(await session.call_tool(tool, WRITE_ARGUMENTS))
        setup.pending.answer(declined["confirmation_id"], False)
        refused = await session.call_tool(
            tool, {**WRITE_ARGUMENTS, "confirmation_id": declined["confirmation_id"]}
        )
        assert refused.is_error
        pending = data(await session.call_tool(tool, WRITE_ARGUMENTS))
        assert pending["status"] == "confirmation_pending"
        resume = {**WRITE_ARGUMENTS, "confirmation_id": pending["confirmation_id"]}
        assert data(await session.call_tool(tool, resume))["status"] == "confirmation_pending"
        setup.pending.answer(pending["confirmation_id"], True)
        for different in (
            {"account": "Other"},
            {"instance_id": "17401f1a-ebd4-43ae-9115-14a33da19f32"},
            {"virtual_host": "other.example"},
        ):
            assert (await session.call_tool(tool, {**resume, **different})).is_error
        other_tool = DELETE_TOOL if tool == PURGE_TOOL else PURGE_TOOL
        assert (await session.call_tool(other_tool, resume)).is_error
        assert requests == []
        result = data(await session.call_tool(tool, resume))
        assert result["status"] == "done"
        assert result["untrusted_data"] == {}
        assert (await session.call_tool(tool, resume)).is_error
    assert len(requests) == 1


@pytest.mark.parametrize(
    ("tool", "status", "body", "message"),
    [
        (CREATE_TOOL, 403, {"message": "private"}, PERMISSION.singular),
        (CREATE_TOOL, 200, {"fqdn": FQDN, "application": "private"}, UNEXPECTED_ANSWER.singular),
        (CREATE_TOOL, 202, {"application": "private"}, UNEXPECTED_ANSWER.singular),
        (DELETE_TOOL, 403, {"message": "private"}, PERMISSION.singular),
        (DELETE_TOOL, 200, {"message": "private"}, UNEXPECTED_ANSWER.singular),
        (PURGE_TOOL, 403, {"message": "private"}, PERMISSION.singular),
        (PURGE_TOOL, 200, {"message": "private"}, UNEXPECTED_ANSWER.singular),
    ],
)
async def test_failed_writes_keep_upstream_content_private(
    hosting_client: HostingClient,
    setup: Setup,
    *,
    tool: str,
    status: int,
    body: dict[str, str],
    message: str,
) -> None:
    await accounts_tests.add(setup, "Write")
    async with hosting_client(lambda request: httpx2.Response(status, json=body)) as session:
        arguments = WRITE_ARGUMENTS
        if tool != CREATE_TOOL:
            pending = data(await session.call_tool(tool, arguments))
            setup.pending.answer(pending["confirmation_id"], True)
            arguments = {**arguments, "confirmation_id": pending["confirmation_id"]}
        result = await session.call_tool(tool, arguments)
    assert error_text(result).endswith(message)
    assert "private" not in error_text(result)
