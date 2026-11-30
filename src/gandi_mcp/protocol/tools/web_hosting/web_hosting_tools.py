# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

"""Manage Gandi Web Hosting instances and virtual hosts over MCP."""

from typing import Annotated, Any
from uuid import UUID

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from pydantic import Field

from gandi_mcp.domains.domain_name import MAX_NAME_LENGTH, DomainName
from gandi_mcp.operations.web_hosting import web_hosting_endpoints as endpoints
from gandi_mcp.protocol.tool_module import ToolModule
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    AccountParameter,
    ConfirmationIdParameter,
    EndpointToolRunner,
    PageParameter,
    PerPageParameter,
    add_read_tool,
    add_write_tool,
)
from gandi_mcp.web_hosting.https_strategy import HttpsStrategy
from gandi_mcp.web_hosting.web_hosting_view import (
    collection_view,
    created_virtual_host_view,
    deleted_virtual_host_view,
    instance_view,
    purged_virtual_host_cache_view,
    updated_virtual_host_view,
    virtual_host_view,
)

InstanceParameter = Annotated[UUID, Field(description="The Web Hosting instance identifier.")]
VirtualHostParameter = Annotated[
    str, Field(description="The domain name of the virtual host.", max_length=MAX_NAME_LENGTH)
]


class WebHostingTools(ToolModule):
    """Expose reads and virtual host changes for Web Hosting resources."""

    def __init__(self, runner: EndpointToolRunner) -> None:
        self._runner = runner

    def register(self, server: MCPServer) -> None:
        add_read_tool(
            server,
            self.instance_list,
            endpoints.INSTANCE_LIST,
            "List Web Hosting instances",
            "List accessible Web Hosting instances on the selected account.",
        )
        add_read_tool(
            server,
            self.instance_details,
            endpoints.INSTANCE_DETAILS,
            "Read a Web Hosting instance",
            "Read the operational metadata of a Web Hosting instance by its identifier.",
        )
        add_read_tool(
            server,
            self.virtual_host_list,
            endpoints.VIRTUAL_HOST_LIST,
            "List virtual hosts",
            "List the virtual hosts of a Web Hosting instance.",
        )
        add_read_tool(
            server,
            self.virtual_host_details,
            endpoints.VIRTUAL_HOST_DETAILS,
            "Read a virtual host",
            "Read the status and HTTPS metadata of a virtual host on a Web Hosting instance.",
        )
        add_write_tool(
            server,
            self.virtual_host_create,
            endpoints.VIRTUAL_HOST_CREATE,
            "Create a virtual host",
            "Request a virtual host on a Web Hosting instance without requesting DNS alteration. "
            "Check its status with web_hosting_virtual_host_details.",
        )
        add_write_tool(
            server,
            self.virtual_host_delete,
            endpoints.VIRTUAL_HOST_DELETE,
            "Delete a virtual host",
            "Delete a virtual host from a Web Hosting instance.",
        )
        add_write_tool(
            server,
            self.virtual_host_cache_purge,
            endpoints.VIRTUAL_HOST_CACHE_PURGE,
            "Purge a virtual host cache",
            "Purge cached responses for one virtual host on a Web Hosting instance.",
        )
        add_write_tool(
            server,
            self.virtual_host_https_strategy_update,
            endpoints.VIRTUAL_HOST_HTTPS_STRATEGY_UPDATE,
            "Change a virtual host HTTPS strategy",
            "Set HTTP only, allow both HTTP and HTTPS, or redirect HTTP to HTTPS "
            "for one virtual host on a Web Hosting instance.",
        )

    async def instance_list(
        self,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        page: PageParameter = 1,
        per_page: PerPageParameter = 25,
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx,
            endpoints.INSTANCE_LIST,
            account,
            page=(page, per_page),
            adapt=lambda data: collection_view(data, instance_view),
        )

    async def instance_details(
        self,
        ctx: Context[Any, Any],
        instance_id: InstanceParameter,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx,
            endpoints.INSTANCE_DETAILS,
            account,
            lambda: {"instance_id": str(instance_id)},
            adapt=instance_view,
        )

    async def virtual_host_list(
        self,
        ctx: Context[Any, Any],
        instance_id: InstanceParameter,
        *,
        account: AccountParameter = None,
        page: PageParameter = 1,
        per_page: PerPageParameter = 25,
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx,
            endpoints.VIRTUAL_HOST_LIST,
            account,
            lambda: {"instance_id": str(instance_id)},
            page=(page, per_page),
            adapt=lambda data: collection_view(data, virtual_host_view),
        )

    async def virtual_host_details(
        self,
        ctx: Context[Any, Any],
        instance_id: InstanceParameter,
        virtual_host: VirtualHostParameter,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx,
            endpoints.VIRTUAL_HOST_DETAILS,
            account,
            lambda: {
                "instance_id": str(instance_id),
                "virtual_host": DomainName(virtual_host).value,
            },
            adapt=virtual_host_view,
        )

    async def virtual_host_create(
        self,
        ctx: Context[Any, Any],
        instance_id: InstanceParameter,
        virtual_host: VirtualHostParameter,
        *,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        result = await self._runner.write(
            ctx,
            endpoints.VIRTUAL_HOST_CREATE,
            account,
            lambda: {"instance_id": str(instance_id)},
            body=lambda: {"fqdn": DomainName(virtual_host).value},
            adapt=created_virtual_host_view,
        )
        result["status"] = "accepted"
        return result

    async def virtual_host_delete(
        self,
        ctx: Context[Any, Any],
        instance_id: InstanceParameter,
        virtual_host: VirtualHostParameter,
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.write(
            ctx,
            endpoints.VIRTUAL_HOST_DELETE,
            account,
            lambda: {
                "instance_id": str(instance_id),
                "virtual_host": DomainName(virtual_host).value,
            },
            confirmation_id=confirmation_id,
            adapt=deleted_virtual_host_view,
        )

    async def virtual_host_cache_purge(
        self,
        ctx: Context[Any, Any],
        instance_id: InstanceParameter,
        virtual_host: VirtualHostParameter,
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.write(
            ctx,
            endpoints.VIRTUAL_HOST_CACHE_PURGE,
            account,
            lambda: {
                "instance_id": str(instance_id),
                "virtual_host": DomainName(virtual_host).value,
            },
            confirmation_id=confirmation_id,
            adapt=purged_virtual_host_cache_view,
        )

    async def virtual_host_https_strategy_update(
        self,
        ctx: Context[Any, Any],
        instance_id: InstanceParameter,
        virtual_host: VirtualHostParameter,
        https_strategy: HttpsStrategy,
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        def target() -> dict[str, str]:
            return {"instance_id": str(instance_id), "virtual_host": DomainName(virtual_host).value}

        return await self._runner.write(
            ctx,
            endpoints.VIRTUAL_HOST_HTTPS_STRATEGY_UPDATE,
            account,
            target,
            body=lambda: {"https_strategy": https_strategy.value},
            description_params=lambda: {**target(), "https_strategy": https_strategy.value},
            confirmation_id=confirmation_id,
            adapt=updated_virtual_host_view,
        )
