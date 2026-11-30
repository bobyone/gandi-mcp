# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise the Template API through the MCP protocol."""

import pytest
from mcp.client import Client

from gandi_mcp.accounts.account_draft import AccountDraft
from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.confirmation.channels.local_link_channel import LocalLinkChannel
from gandi_mcp.confirmation.confirmation_service import ConfirmationService
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.gandi.exceptions import GandiValidationError
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.interaction.link_presenter import LinkPresenter
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.protocol.app.template_app_tools import TemplateAppTools
from gandi_mcp.protocol.server_factory import create_server
from gandi_mcp.protocol.tools.endpoint_tool_runner import EndpointToolRunner
from gandi_mcp.protocol.tools.templates.template_tools import TemplateTools
from tests.doubles.fake_confirmation_page import FakeConfirmationPage
from tests.doubles.fake_gandi_client import FakeGandiClient
from tests.doubles.source_translator import SourceTranslator
from tests.protocol.app.test_accounts_app_tools import McpAppsSupport
from tests.protocol.tools import test_accounts_tools as accounts_tests
from tests.protocol.tools.livedns.test_livedns_read_tools import AppResource
from tests.protocol.tools.test_accounts_tools import TOKEN, Setup, data, error_text

pytestmark = pytest.mark.anyio
setup = accounts_tests.setup
TEMPLATE = "881f8c9a-fe7d-11ea-b2fe-00163e7504b8"
DOMAIN = "ba1167be-2f76-11e9-9dfb-00163ec4cb00"
DISPATCH = "0f7326c2-0264-11eb-b47b-00163e7504b8"
SETTINGS = '{"domain:mailboxes":{"values":[{"login":"private-login"}]}}'
DETAILS: dict[str, JsonValue] = {
    "id": TEMPLATE,
    "name": "Starter",
    "editable": True,
    "description": "Private description",
    "namespaces": ["domain:mailboxes"],
    "payload": {"domain:mailboxes": {"values": [{"login": "private-login"}]}},
}


def client(setup: Setup, gandi: FakeGandiClient, *, apps: bool = False) -> Client:
    channel = LocalLinkChannel(
        setup.pending, FakeConfirmationPage(), LinkPresenter(setup.browser), SourceTranslator()
    )
    confirmation = ConfirmationService([channel], setup.pending)
    runner = EndpointToolRunner(
        OperationExecutor(setup.accounts, setup.secrets, gandi, confirmation), setup.tools, ()
    )
    server = create_server(
        "1.0.0",
        [TemplateTools(runner)],
        app_modules=[AppResource(), TemplateAppTools(runner, setup.tools)],
    )
    return Client(server, extensions=[McpAppsSupport()] if apps else [])


async def add_account(setup: Setup, *, read_only: bool = False) -> None:
    await setup.accounts.add(
        AccountDraft(AccountName("Tests"), Environment.SANDBOX, read_only), TOKEN
    )


async def test_metadata_stays_minimized_and_app_reads_private_settings(setup: Setup) -> None:
    await add_account(setup, read_only=True)
    gandi = FakeGandiClient(
        [
            GandiResponse(200, [DETAILS], total_count=3),
            GandiResponse(200, DETAILS),
            GandiResponse(200, DETAILS),
        ]
    )
    args = {"template_id": TEMPLATE}
    async with client(setup, gandi) as session:
        listing = data(await session.call_tool("template_list", {"page": 2, "per_page": 1}))
        assert listing["total_count"] == 3
        assert "private-login" not in str(listing)
        details = data(await session.call_tool("template_details", args))
        assert details["untrusted_data"] == {
            "id": TEMPLATE,
            "name": "Starter",
            "editable": True,
            "namespaces": ["domain:mailboxes"],
        }
        assert (await session.call_tool("app_template_details", args)).is_error
    async with client(setup, gandi, apps=True) as session:
        result = data(await session.call_tool("app_template_details", args))
        assert result["untrusted_data"]["payload"] == DETAILS["payload"]
    assert gandi.calls[0].query == {"page": 2, "per_page": 1}
    assert len(gandi.calls) == 3


async def test_application_requires_confirmation_and_returns_dispatch_id(setup: Setup) -> None:
    await add_account(setup)
    gandi = FakeGandiClient(
        [
            GandiResponse(200, {"id": DOMAIN}),
            GandiResponse(
                202,
                {
                    "dispatch_href": f"/v5/template/dispatch/{DISPATCH}",
                    "payload": DETAILS["payload"],
                },
            ),
            GandiResponse(
                200,
                {
                    "id": DISPATCH,
                    "state": 0,
                    "task_status": {
                        "domain:mailboxes": {"status": 20},
                        "dns:records": {"status": 30},
                    },
                    "payload": DETAILS["payload"],
                },
            ),
        ]
    )
    args = {"template_id": TEMPLATE, "domain": "example.net"}
    async with client(setup, gandi) as session:
        pending = data(await session.call_tool("template_apply", args))
        assert pending["status"] == "confirmation_pending"
        assert gandi.calls == []
        setup.pending.answer(pending["confirmation_id"], True)
        wrong = await session.call_tool(
            "template_apply",
            {**args, "domain": "other.example", "confirmation_id": pending["confirmation_id"]},
        )
        assert wrong.is_error
        assert gandi.calls == []
        result = data(
            await session.call_tool(
                "template_apply", {**args, "confirmation_id": pending["confirmation_id"]}
            )
        )
        assert result["status"] == "accepted"
        assert result["untrusted_data"] == {"dispatch_id": DISPATCH}
        result = data(
            await session.call_tool("template_dispatch_status", {"dispatch_id": DISPATCH})
        )
        assert result["untrusted_data"] == {
            "id": DISPATCH,
            "state": "failed",
            "tasks": {"domain:mailboxes": "done", "dns:records": "failed"},
        }
    assert gandi.calls[0].path == ("domain", "domains", "example.net")
    assert gandi.calls[1].path == ("template", "templates", TEMPLATE)
    assert gandi.calls[1].body == {"object_id": DOMAIN, "object_type": "domain"}
    assert gandi.calls[2].path == ("template", "dispatch", DISPATCH)


async def test_create_collects_settings_privately_and_ignores_echo(setup: Setup) -> None:
    await add_account(setup)
    gandi = FakeGandiClient(
        [
            GandiResponse(
                201, {"message": "private-login"}, location=f"/v5/template/templates/{TEMPLATE}"
            ),
        ]
    )
    args = {"name": "Starter"}
    async with client(setup, gandi) as session:
        initial = data(await session.call_tool("template_create", args))
        assert initial["status"] == "confirmation_pending"
        assert gandi.calls == []
        setup.pending.answer(
            initial["confirmation_id"],
            True,
            private_values={"settings": PrivateValue(SETTINGS, 100)},
        )
        result = data(
            await session.call_tool(
                "template_create", {**args, "confirmation_id": initial["confirmation_id"]}
            )
        )
        assert result["untrusted_data"] == {"id": TEMPLATE}
    assert gandi.calls[0].body == {"name": "Starter", "payload": DETAILS["payload"]}


async def test_edit_and_delete_enforce_editability_and_hide_errors(setup: Setup) -> None:
    await add_account(setup)
    gandi = FakeGandiClient(
        [
            GandiResponse(200, DETAILS),
            GandiResponse(204, None),
            GandiResponse(200, DETAILS),
            GandiValidationError("Rejected", details=("private-login",)),
            GandiResponse(200, {**DETAILS, "editable": False}),
            GandiResponse(200, DETAILS),
            GandiResponse(204, None),
        ]
    )
    args = {"template_id": TEMPLATE}
    async with client(setup, gandi, apps=True) as session:
        assert not (
            await session.call_tool("template_update", {**args, "name": "Renamed"})
        ).is_error
        failed = await session.call_tool("app_template_update", {**args, "settings": SETTINGS})
        assert failed.is_error
        assert "private-login" not in error_text(failed)
        for expected_success in (False, True):
            first = data(await session.call_tool("template_delete", args))
            assert first["status"] == "confirmation_pending"
            setup.pending.answer(first["confirmation_id"], True)
            result = await session.call_tool(
                "template_delete", {**args, "confirmation_id": first["confirmation_id"]}
            )
            assert result.is_error is not expected_success
    assert gandi.calls[1].body == {"name": "Renamed"}
    assert gandi.calls[3].body == {"payload": DETAILS["payload"]}
    assert [call.method for call in gandi.calls] == [
        "GET",
        "PATCH",
        "GET",
        "PATCH",
        "GET",
        "GET",
        "DELETE",
    ]


async def test_read_only_accounts_refuse_all_template_writes(setup: Setup) -> None:
    await add_account(setup, read_only=True)
    gandi = FakeGandiClient()
    async with client(setup, gandi, apps=True) as session:
        for name, args in [
            ("template_create", {"name": "Starter"}),
            ("template_update", {"template_id": TEMPLATE, "name": "New"}),
            ("template_delete", {"template_id": TEMPLATE}),
            ("template_apply", {"template_id": TEMPLATE, "domain": "example.net"}),
            ("app_template_create", {"name": "Starter", "settings": "{}"}),
            ("app_template_update", {"template_id": TEMPLATE, "settings": "{}"}),
        ]:
            assert "read-only" in error_text(await session.call_tool(name, args))
    assert gandi.calls == []
