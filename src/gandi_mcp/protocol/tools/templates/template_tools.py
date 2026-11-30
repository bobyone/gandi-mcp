# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Model tools that manage configuration templates without exposing settings."""

from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from pydantic import Field

from gandi_mcp.operations.template import template_endpoints as endpoints
from gandi_mcp.operations.template.template_application import TemplateApplication
from gandi_mcp.operations.template.template_deletion import TemplateDeletion
from gandi_mcp.operations.template.template_write import TemplateWrite
from gandi_mcp.protocol.tool_module import ToolModule
from gandi_mcp.protocol.tools.domains.domain_parameters import DomainParameter
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    CONFIRMED_RULES,
    DESTRUCTIVE,
    WRITE,
    AccountParameter,
    ConfirmationIdParameter,
    EndpointToolRunner,
    PageParameter,
    PerPageParameter,
    add_read_tool,
)
from gandi_mcp.templates.template_dispatch import dispatch_view
from gandi_mcp.templates.template_reference import identifier
from gandi_mcp.templates.template_view import template_details, template_list

Identifier = Annotated[str, Field(min_length=1, max_length=36)]
TemplateText = Annotated[str, Field(max_length=280)]


class TemplateTools(ToolModule):
    def __init__(self, runner: EndpointToolRunner) -> None:
        self._runner = runner

    def register(self, server: MCPServer) -> None:
        for function, endpoint, title in (
            (self.template_list, endpoints.LIST, "List configuration templates"),
            (self.template_details, endpoints.DETAILS, "Show configuration template metadata"),
            (self.template_dispatch_status, endpoints.DISPATCH, "Check a template dispatch"),
        ):
            add_read_tool(server, function, endpoint, title, title)
        for write_tool, endpoint, description, annotations in (
            (
                self.template_create,
                endpoints.CREATE,
                "Create a template. The user enters settings privately.",
                WRITE,
            ),
            (
                self.template_update,
                endpoints.UPDATE,
                "Edit metadata or let the user privately replace the complete settings.",
                WRITE,
            ),
            (self.template_delete, endpoints.DELETE, "Delete an editable template.", DESTRUCTIVE),
            (
                self.template_apply,
                endpoints.APPLY,
                "Apply a template to the domain. Follow the returned dispatch using "
                "template_dispatch_status. Check pending or running dispatches again.",
                DESTRUCTIVE,
            ),
        ):
            server.add_tool(
                write_tool,
                name=endpoint.name,
                description=description + CONFIRMED_RULES,
                annotations=annotations,
            )

    async def template_list(
        self,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        page: PageParameter = 1,
        per_page: PerPageParameter = 25,
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx, endpoints.LIST, account, page=(page, per_page), adapt=template_list
        )

    async def template_details(
        self,
        ctx: Context[Any, Any],
        template_id: Identifier,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx,
            endpoints.DETAILS,
            account,
            lambda: {"template_id": identifier(template_id)},
            adapt=template_details,
        )

    async def template_dispatch_status(
        self,
        ctx: Context[Any, Any],
        dispatch_id: Identifier,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx,
            endpoints.DISPATCH,
            account,
            lambda: {"dispatch_id": identifier(dispatch_id)},
            adapt=dispatch_view,
        )

    async def template_create(
        self,
        ctx: Context[Any, Any],
        name: TemplateText,
        *,
        description: TemplateText | None = None,
        sharing_id: Identifier | None = None,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.write_operation(
            ctx,
            lambda: TemplateWrite(
                None, name, description=description, collect_settings=True, sharing_id=sharing_id
            ),
            account,
            confirmation_id,
        )

    async def template_update(
        self,
        ctx: Context[Any, Any],
        template_id: Identifier,
        *,
        name: TemplateText | None = None,
        description: TemplateText | None = None,
        replace_settings: bool = False,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.write_operation(
            ctx,
            lambda: TemplateWrite(
                template_id, name, description=description, collect_settings=replace_settings
            ),
            account,
            confirmation_id,
        )

    async def template_delete(
        self,
        ctx: Context[Any, Any],
        template_id: Identifier,
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.write_operation(
            ctx,
            lambda: TemplateDeletion(template_id),
            account,
            confirmation_id,
        )

    async def template_apply(
        self,
        ctx: Context[Any, Any],
        template_id: Identifier,
        domain: DomainParameter,
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        result = await self._runner.write_operation(
            ctx,
            lambda: TemplateApplication(template_id, domain),
            account,
            confirmation_id,
        )
        if result.get("status") == "done":
            result["status"] = "accepted"
            result["next_step"] = "Follow the dispatch with template_dispatch_status."
        return result
