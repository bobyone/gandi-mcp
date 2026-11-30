# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""App-only tools that read and edit private configuration template settings."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from mcp.server.apps import Apps, client_supports_apps
from mcp.server.mcpserver import Context
from pydantic import Field

from gandi_mcp.confirmation.private.private_input import MAX_PRIVATE_LENGTH
from gandi_mcp.operations.template import template_endpoints as endpoints
from gandi_mcp.operations.template.template_write import TemplateWrite
from gandi_mcp.protocol.app.accounts_app_tools import APP_ONLY
from gandi_mcp.protocol.app.app_resource import APP_URI
from gandi_mcp.protocol.app_module import AppModule
from gandi_mcp.protocol.error_presenter import AppOnlyToolError
from gandi_mcp.protocol.tools.accounts_tools import AccountsTools
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    READ_ONLY,
    WRITE,
    AccountParameter,
    EndpointToolRunner,
)
from gandi_mcp.protocol.tools.templates.template_tools import Identifier, TemplateText
from gandi_mcp.templates.template_reference import identifier
from gandi_mcp.templates.template_view import template_details

Settings = Annotated[str, Field(min_length=1, max_length=MAX_PRIVATE_LENGTH)]


class TemplateAppTools(AppModule):
    def __init__(self, runner: EndpointToolRunner, accounts: AccountsTools) -> None:
        self._runner = runner
        self._accounts = accounts

    def register(self, apps: Apps) -> None:
        for function, annotations, description in (
            (self.app_template_details, READ_ONLY, "Show private configuration template details."),
            (self.app_template_create, WRITE, "Create a template with privately entered settings."),
            (self.app_template_update, WRITE, "Edit a template with privately entered settings."),
        ):
            apps.tool(
                resource_uri=APP_URI,
                visibility=APP_ONLY,
                name=function.__name__,
                annotations=annotations,
                description=description,
            )(function)

    async def app_template_details(
        self,
        ctx: Context[Any, Any],
        template_id: Identifier,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        return await self._only_apps(
            ctx,
            lambda: self._runner.read(
                ctx,
                endpoints.DETAILS,
                account,
                lambda: {"template_id": identifier(template_id)},
                adapt=lambda data: template_details(data, private=True),
            ),
        )

    async def app_template_create(
        self,
        ctx: Context[Any, Any],
        name: TemplateText,
        settings: Settings,
        *,
        description: TemplateText | None = None,
        sharing_id: Identifier | None = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        return await self._only_apps(
            ctx,
            lambda: self._runner.write_operation(
                ctx,
                lambda: TemplateWrite(
                    None, name, description=description, settings=settings, sharing_id=sharing_id
                ),
                account,
            ),
        )

    async def app_template_update(
        self,
        ctx: Context[Any, Any],
        template_id: Identifier,
        *,
        name: TemplateText | None = None,
        description: TemplateText | None = None,
        settings: Settings = "",
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        return await self._only_apps(
            ctx,
            lambda: self._runner.write_operation(
                ctx,
                lambda: TemplateWrite(
                    template_id, name, description=description, settings=settings or None
                ),
                account,
            ),
        )

    async def _only_apps(
        self, ctx: Context[Any, Any], call: Callable[[], Awaitable[dict[str, Any]]]
    ) -> dict[str, Any]:
        if not client_supports_apps(ctx):

            async def refused() -> dict[str, Any]:
                raise AppOnlyToolError

            return await self._accounts.guard(refused)
        return await call()
