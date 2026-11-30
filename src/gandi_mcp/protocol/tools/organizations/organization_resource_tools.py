# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Organization API tools whose results contain contact details."""

from typing import Annotated, Any, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from pydantic import Field

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.organization import organization_endpoints as endpoints
from gandi_mcp.operations.organization.customer_change import CustomerChange
from gandi_mcp.operations.organization.customer_creation import CustomerCreation
from gandi_mcp.operations.organization.organization_change import OrganizationChange
from gandi_mcp.operations.organization.organization_creation import OrganizationCreation
from gandi_mcp.operations.organization.organization_removal import OrganizationRemoval
from gandi_mcp.organizations.detail_field import DetailField
from gandi_mcp.organizations.email_propagation import EmailPropagation
from gandi_mcp.organizations.language import Language
from gandi_mcp.organizations.organization_type import OrganizationType
from gandi_mcp.protocol.tool_module import ToolModule
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    CONFIRMED_RULES,
    AccountParameter,
    ConfirmationIdParameter,
    EndpointToolRunner,
    PageParameter,
    PerPageParameter,
    add_read_tool,
    add_write_tool,
)

Identifier = Annotated[str, Field(min_length=36, max_length=36)]
Sort = Literal["name", "type", "id"]
CountryParameter = Annotated[
    str, Field(min_length=2, max_length=2, description="ISO 3166-1 alpha-2 country code, e.g. FR.")
]
FieldsParameter = Annotated[
    list[DetailField] | None,
    Field(
        max_length=len(DetailField),
        description="Names of the private fields to edit. The user enters the values.",
    ),
]


def _path(organization_id: str, customer_id: str | None = None) -> dict[str, str]:
    values = {"organization": str(OrganizationId(organization_id))}
    if customer_id is not None:
        values["customer"] = str(OrganizationId(customer_id))
    return values


def _identity(data: JsonValue) -> JsonValue:
    if isinstance(data, dict):
        return {key: value for key, value in data.items() if key in {"id", "username", "lang"}}
    return None


class OrganizationResourceTools(ToolModule):
    """Read and manage organizations and customers through the Organization API."""

    def __init__(self, runner: EndpointToolRunner) -> None:
        self._runner = runner

    def register(self, server: MCPServer) -> None:
        for function, endpoint, title in (
            (self.user_identity, endpoints.IDENTITY, "Read the Gandi user identity"),
            (self.organization_details, endpoints.DETAILS, "Read an organization"),
            (self.organization_customers, endpoints.CUSTOMERS, "List customers of a reseller"),
            (self.organization_customer, endpoints.CUSTOMER, "Read a customer of a reseller"),
        ):
            add_read_tool(
                server, function, endpoint, title, title + ". Contact details are private."
            )
        for function, endpoint, title in (
            (self.organization_delete, endpoints.DELETE, "Delete an organization"),
            (self.organization_customer_delete, endpoints.CUSTOMER_DELETE, "Delete a customer"),
            (self.organization_customer_release, endpoints.CUSTOMER_RELEASE, "Release a customer"),
        ):
            add_write_tool(server, function, endpoint, title, title + ".")
        for edit, write_endpoint, write_title in (
            (self.organization_create, endpoints.CREATE, "Create an organization"),
            (self.organization_update, endpoints.UPDATE, "Update an organization"),
            (self.organization_customer_create, endpoints.CUSTOMER_CREATE, "Create a customer"),
            (self.organization_customer_update, endpoints.CUSTOMER_UPDATE, "Update a customer"),
        ):
            add_write_tool(
                server,
                edit,
                write_endpoint,
                write_title,
                write_title
                + ". Contact details are entered on the private page."
                + CONFIRMED_RULES,
            )

    async def organization_create(
        self,
        ctx: Context[Any, Any],
        organization_type: OrganizationType,
        country: CountryParameter,
        language: Language,
        *,
        reseller: bool = False,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.write_operation(
            ctx,
            lambda: OrganizationCreation(organization_type, country, language, reseller=reseller),
            account,
            confirmation_id,
        )

    async def organization_update(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        *,
        fields: FieldsParameter = None,
        country: CountryParameter | None = None,
        language: Language | None = None,
        reseller: bool | None = None,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.write_operation(
            ctx,
            lambda: OrganizationChange(
                organization_id,
                fields or (),
                country=country,
                language=language,
                reseller=reseller,
            ),
            account,
            confirmation_id,
        )

    async def organization_customer_create(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        organization_type: OrganizationType,
        country: CountryParameter,
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.write_operation(
            ctx,
            lambda: CustomerCreation(organization_id, organization_type, country),
            account,
            confirmation_id,
        )

    async def organization_customer_update(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        customer_id: Identifier,
        *,
        fields: FieldsParameter = None,
        country: CountryParameter | None = None,
        language: Language | None = None,
        email_propagation: EmailPropagation = EmailPropagation.NEVER,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.write_operation(
            ctx,
            lambda: CustomerChange(
                organization_id,
                customer_id,
                fields or (),
                country=country,
                language=language,
                email_propagation=email_propagation,
            ),
            account,
            confirmation_id,
        )

    async def user_identity(
        self, ctx: Context[Any, Any], account: AccountParameter = None
    ) -> dict[str, Any]:
        return await self._runner.read(ctx, endpoints.IDENTITY, account, adapt=_identity)

    async def organization_details(
        self, ctx: Context[Any, Any], organization_id: Identifier, account: AccountParameter = None
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx, endpoints.DETAILS, account, lambda: _path(organization_id)
        )

    async def organization_customers(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        *,
        account: AccountParameter = None,
        name: Annotated[str | None, Field(min_length=1, max_length=100)] = None,
        sort: Sort | None = None,
        page: PageParameter = 1,
        per_page: PerPageParameter = 100,
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx,
            endpoints.CUSTOMERS,
            account,
            lambda: _path(organization_id),
            query=lambda: {"name": name, "sort_by": sort},
            page=(page, per_page),
        )

    async def organization_customer(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        customer_id: Identifier,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        return await self._runner.read(
            ctx, endpoints.CUSTOMER, account, lambda: _path(organization_id, customer_id)
        )

    async def organization_delete(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._remove(
            ctx,
            endpoints.DELETE,
            organization_id,
            None,
            account=account,
            confirmation_id=confirmation_id,
        )

    async def organization_customer_delete(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        customer_id: Identifier,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._remove(
            ctx,
            endpoints.CUSTOMER_DELETE,
            organization_id,
            customer_id,
            account=account,
            confirmation_id=confirmation_id,
        )

    async def organization_customer_release(
        self,
        ctx: Context[Any, Any],
        organization_id: Identifier,
        customer_id: Identifier,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        return await self._remove(
            ctx,
            endpoints.CUSTOMER_RELEASE,
            organization_id,
            customer_id,
            account=account,
            confirmation_id=confirmation_id,
        )

    async def _remove(
        self,
        ctx: Context[Any, Any],
        endpoint: Endpoint,
        organization_id: str,
        customer_id: str | None,
        *,
        account: str | None,
        confirmation_id: str | None,
    ) -> dict[str, Any]:
        async def operation() -> OrganizationRemoval:
            values = _path(organization_id, customer_id)
            return OrganizationRemoval(endpoint, values["organization"], values.get("customer"))

        return await self._runner.write_operation(ctx, operation, account, confirmation_id)
