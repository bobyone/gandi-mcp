# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""MCP App tools of the "Organizations" screen: the details and their writes.

The App shows the organization details and gives them as arguments (ADR 28); the
model tools only see the minimized organizations and type the details on the
local page.
"""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from mcp.server.apps import Apps, client_supports_apps
from mcp.server.mcpserver import Context
from mcp_types import ToolAnnotations
from pydantic import Field

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.operations.operation import Operation
from gandi_mcp.operations.organization import organization_endpoints as endpoints
from gandi_mcp.operations.organization.customer_change import CustomerChange
from gandi_mcp.operations.organization.customer_creation import CustomerCreation
from gandi_mcp.operations.organization.organization_change import OrganizationChange
from gandi_mcp.operations.organization.organization_creation import OrganizationCreation
from gandi_mcp.organizations.detail_field import DetailField
from gandi_mcp.organizations.email_propagation import EmailPropagation
from gandi_mcp.organizations.language import Language
from gandi_mcp.organizations.organization_type import OrganizationType
from gandi_mcp.protocol.app.accounts_app_tools import APP_ONLY
from gandi_mcp.protocol.app.app_resource import APP_URI
from gandi_mcp.protocol.app_module import AppModule
from gandi_mcp.protocol.error_presenter import AppOnlyToolError
from gandi_mcp.protocol.tools.accounts_tools import AccountsTools
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    AccountParameter,
    EndpointToolRunner,
    PageParameter,
    PerPageParameter,
)
from gandi_mcp.protocol.tools.organizations.organization_resource_tools import (
    CountryParameter,
    Identifier,
    Sort,
)

READ = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=True)
WRITE = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=True)
DetailsParameter = Annotated[
    dict[DetailField, Annotated[str, Field(max_length=254)]],
    Field(description="The details typed on the screen, by field.", max_length=len(DetailField)),
]


def _path(organization_id: str, customer_id: str | None = None) -> dict[str, str]:
    values = {"organization": str(OrganizationId(organization_id))}
    if customer_id is not None:
        values["customer"] = str(OrganizationId(customer_id))
    return values


class OrganizationAppTools(AppModule):
    """The reads with the organization details and the writes taking them.

    The reads show the names, contact details and tax identifiers that the model
    tools hide; the writes take them as arguments, as typed on the screen, and are
    not confirmed again. A result of a call made by the App never reaches the model
    (ADR 12); the tools are refused unless the client negotiated the MCP Apps
    extension. Deletions and releases go through the confirmed model tools.
    """

    def __init__(self, runner: EndpointToolRunner, accounts: AccountsTools) -> None:
        """``runner`` must not minimize organizations (no ``OrganizationRedactor``)."""
        self._runner = runner
        self._accounts = accounts

    def register(self, apps: Apps) -> None:
        tools: tuple[
            tuple[str, str, Callable[..., Awaitable[dict[str, Any]]], ToolAnnotations], ...
        ] = (
            (
                "app_user_identity",
                "Show the Gandi user behind the token, with names and email.",
                self.app_user_identity,
                READ,
            ),
            (
                "app_organization",
                "Show an organization with its contact details.",
                self.app_organization,
                READ,
            ),
            (
                "app_organization_customers",
                "List the customers of a reseller with their contact details.",
                self.app_organization_customers,
                READ,
            ),
            (
                "app_organization_customer",
                "Show a customer of a reseller with its contact details.",
                self.app_organization_customer,
                READ,
            ),
            (
                "app_organization_create",
                "Create an organization.",
                self.app_organization_create,
                WRITE,
            ),
            (
                "app_organization_update",
                "Update an organization.",
                self.app_organization_update,
                WRITE,
            ),
            ("app_customer_create", "Create a customer.", self.app_customer_create, WRITE),
            ("app_customer_update", "Update a customer.", self.app_customer_update, WRITE),
        )
        for name, description, function, annotations in tools:
            apps.tool(
                resource_uri=APP_URI,
                visibility=APP_ONLY,
                name=name,
                description=description + " Only for the Gandi app.",
                annotations=annotations,
            )(function)

    async def app_user_identity(
        self, ctx: Context[Any, Any], account: AccountParameter = None
    ) -> dict[str, Any]:
        """Show the user identity for the App."""
        return await self._only_apps(
            ctx, lambda: self._runner.read(ctx, endpoints.IDENTITY, account)
        )

    async def app_organization(
        self, ctx: Context[Any, Any], organization_id: Identifier, account: AccountParameter = None
    ) -> dict[str, Any]:
        """Show an organization for the App."""
        return await self._only_apps(
            ctx,
            lambda: self._runner.read(
                ctx, endpoints.DETAILS, account, lambda: _path(organization_id)
            ),
        )

    async def app_organization_customers(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        *,
        account: AccountParameter = None,
        name: Annotated[str | None, Field(min_length=1, max_length=100)] = None,
        sort: Sort | None = None,
        page: PageParameter = 1,
        per_page: PerPageParameter = 25,
    ) -> dict[str, Any]:
        """List the customers of a reseller for the App."""
        return await self._only_apps(
            ctx,
            lambda: self._runner.read(
                ctx,
                endpoints.CUSTOMERS,
                account,
                lambda: _path(organization_id),
                query=lambda: {"name": name, "sort_by": sort},
                page=(page, per_page),
            ),
        )

    async def app_organization_customer(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        customer_id: Identifier,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Show a customer for the App."""
        return await self._only_apps(
            ctx,
            lambda: self._runner.read(
                ctx, endpoints.CUSTOMER, account, lambda: _path(organization_id, customer_id)
            ),
        )

    async def app_organization_create(
        self,
        ctx: Context[Any, Any],
        organization_type: OrganizationType,
        country: CountryParameter,
        language: Language,
        details: DetailsParameter,
        *,
        reseller: bool = False,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Create an organization from the App."""
        return await self._write(
            ctx,
            lambda: OrganizationCreation(
                organization_type, country, language, reseller=reseller, preset=details
            ),
            account,
        )

    async def app_organization_update(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        *,
        details: DetailsParameter | None = None,
        country: CountryParameter | None = None,
        language: Language | None = None,
        reseller: bool | None = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Update an organization from the App; only the changed values are given."""
        return await self._write(
            ctx,
            lambda: OrganizationChange(
                organization_id,
                (),
                country=country,
                language=language,
                reseller=reseller,
                preset=details or {},
            ),
            account,
        )

    async def app_customer_create(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        organization_type: OrganizationType,
        country: CountryParameter,
        details: DetailsParameter,
        *,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Create a customer of a reseller from the App."""
        return await self._write(
            ctx,
            lambda: CustomerCreation(organization_id, organization_type, country, preset=details),
            account,
        )

    async def app_customer_update(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        customer_id: Identifier,
        *,
        details: DetailsParameter | None = None,
        country: CountryParameter | None = None,
        language: Language | None = None,
        email_propagation: EmailPropagation = EmailPropagation.NEVER,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Update a customer of a reseller from the App; only the changed values are given."""
        return await self._write(
            ctx,
            lambda: CustomerChange(
                organization_id,
                customer_id,
                (),
                country=country,
                language=language,
                email_propagation=email_propagation,
                preset=details or {},
            ),
            account,
        )

    async def _write(
        self,
        ctx: Context[Any, Any],
        operation: Callable[[], Operation],
        account: str | None,
    ) -> dict[str, Any]:
        return await self._only_apps(
            ctx, lambda: self._runner.write_operation(ctx, operation, account)
        )

    async def _only_apps(
        self, ctx: Context[Any, Any], call: Callable[[], Awaitable[dict[str, Any]]]
    ) -> dict[str, Any]:
        if not client_supports_apps(ctx):

            async def refused() -> dict[str, Any]:
                raise AppOnlyToolError

            return await self._accounts.guard(refused)
        return await call()
