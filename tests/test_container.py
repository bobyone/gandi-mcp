# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Integration test of the wiring: the real container builds a working server."""

from pathlib import Path

import pytest
from mcp.client import Client

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.container import user_agent
from gandi_mcp.gandi.http.http_gandi_client import HttpGandiClient
from gandi_mcp.main import build_container, load_configuration
from gandi_mcp.preferences.json.json_preferences_store import JsonPreferencesStore

pytestmark = pytest.mark.anyio


async def test_container_wires_the_server(tmp_path: Path) -> None:
    path = tmp_path / "gandi-mcp.toml"
    path.write_text(
        f'[preferences]\npath = "{(tmp_path / "prefs.json").as_posix()}"\n', encoding="utf-8"
    )
    container = build_container(load_configuration(path))

    async with Client(container.server()) as client:
        tools = {tool.name for tool in (await client.list_tools()).tools}
        accounts = await client.call_tool("list_accounts", {})

    assert {
        "list_accounts",
        "billing_summary",
        "billing_prices",
        "web_hosting_instance_list",
        "web_hosting_instance_details",
        "web_hosting_virtual_host_list",
        "web_hosting_virtual_host_details",
        "user_identity",
        "organization_details",
        "organization_customers",
        "organization_customer",
        "organization_delete",
        "organization_customer_delete",
        "organization_customer_release",
        "renew_account_token",
    } <= tools
    assert accounts.structured_content == {"accounts": []}
    assert isinstance(container.preferences_store(), JsonPreferencesStore)
    client_ = container.gandi_client()
    assert isinstance(client_, HttpGandiClient)
    assert set(client_._base_urls) == set(Environment)
    assert container.local_pages() is container.local_pages()


# Tools of the model that the MCP App calls too (ADR 12): never restricted to the model.
APP_CALLED_TOOLS = {
    "domain_list",
    "domain_details",
    "domain_check_availability",
    "domain_autorenew_update",
    "domain_transfer_lock",
    "domain_transfer_unlock",
    "domain_nameservers_update",
    "domain_renew",
    "domain_register",
    "list_organizations",
    "set_paying_organization",
    "mail_domains",
    "mail_domain",
    "mail_slots",
    "mail_mailbox_autorenew_set",
    "mail_mailbox_delete",
    "mail_mailbox_purge",
    "mail_forward_delete",
    "mail_slot_refund",
    "mail_dns_validate",
    "mail_settings_set",
    "certificate_list",
    "certificate_dcv_details",
    "billing_summary",
    "renew_account_token",
    "organization_delete",
    "organization_customer_delete",
    "organization_customer_release",
}


async def test_tools_called_by_the_app_stay_visible_to_it(tmp_path: Path) -> None:
    path = tmp_path / "gandi-mcp.toml"
    path.write_text(
        f'[preferences]\npath = "{(tmp_path / "prefs.json").as_posix()}"\n', encoding="utf-8"
    )
    container = build_container(load_configuration(path))

    async with Client(container.server()) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert set(tools) >= APP_CALLED_TOOLS
    for name in APP_CALLED_TOOLS:
        visibility = ((tools[name].meta or {}).get("ui") or {}).get("visibility", ["model", "app"])
        assert "app" in visibility, name


def test_user_agent() -> None:
    assert user_agent("1.2.3") == "gandi-mcp/1.2.3"
