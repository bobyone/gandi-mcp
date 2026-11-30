# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read the billing summary and the price catalogue."""

from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from pydantic import Field

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.billing.catalogue_name import catalogue_names
from gandi_mcp.billing.product_type import ProductType
from gandi_mcp.operations.billing import billing_endpoints as endpoints
from gandi_mcp.protocol.tool_module import ToolModule
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    AccountParameter,
    EndpointToolRunner,
    PageParameter,
    PerPageParameter,
    add_read_tool,
)

Names = Annotated[list[Annotated[str, Field(max_length=64)]], Field(min_length=1, max_length=50)]


class BillingTools(ToolModule):
    """Expose the read operations of the Billing API."""

    def __init__(self, runner: EndpointToolRunner) -> None:
        self._runner = runner

    def register(self, server: MCPServer) -> None:
        add_read_tool(
            server,
            self.billing_summary,
            endpoints.SUMMARY,
            "Read the billing summary",
            "Read the annual balance, outstanding amount and any prepaid account.",
        )
        add_read_tool(
            server,
            self.billing_prices,
            endpoints.PRICES,
            "Read the price catalogue",
            "Read published prices per unit of duration, by product and process.",
        )

    async def billing_summary(
        self,
        ctx: Context[Any, Any],
        account: AccountParameter = None,
        organization_id: Annotated[str | None, Field(max_length=36)] = None,
    ) -> dict[str, Any]:
        """Read the account's own summary or the summary of a named organization."""
        if organization_id is None:
            return await self._runner.read(ctx, endpoints.SUMMARY, account)
        return await self._runner.read(
            ctx,
            endpoints.ORGANIZATION_SUMMARY,
            account,
            lambda: {"organization": str(OrganizationId(organization_id))},
        )

    async def billing_prices(
        self,
        ctx: Context[Any, Any],
        product_type: ProductType,
        names: Names,
        processes: Names,
        *,
        account: AccountParameter = None,
        currency: Annotated[str | None, Field(pattern=r"^[A-Z]{3}$")] = None,
        duration_unit: Annotated[str | None, Field(pattern=r"^[A-Za-z]{1,8}$")] = None,
        max_duration: Annotated[int | None, Field(ge=1, le=10000)] = None,
        country: Annotated[str | None, Field(pattern=r"^[A-Z]{2}$")] = None,
        extension: Annotated[
            str | None, Field(pattern=r"^\.?[A-Za-z0-9][A-Za-z0-9.-]{0,62}$")
        ] = None,
        page: PageParameter = 1,
        per_page: PerPageParameter = 100,
    ) -> dict[str, Any]:
        """Read price bands for the requested products and processes."""
        return await self._runner.read(
            ctx,
            endpoints.PRICES,
            account,
            lambda: {"type": product_type.value},
            query=lambda: {
                "name": catalogue_names(names),
                "processes": catalogue_names(processes),
                "currency": currency,
                "duration_unit": duration_unit,
                "max_duration": max_duration,
                "country": country,
                "extension": extension,
            },
            page=(page, per_page),
        )
