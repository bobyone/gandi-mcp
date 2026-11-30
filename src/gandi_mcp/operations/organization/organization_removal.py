# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""A confirmed organization deletion, customer deletion or customer release."""

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.exceptions import GandiConflictError
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.endpoint.endpoint_operation import EndpointOperation
from gandi_mcp.operations.organization import organization_endpoints as endpoints
from gandi_mcp.operations.organization.exceptions import OrganizationDeletionConflictError
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


class OrganizationRemoval(EndpointOperation):
    """Read the target name for display only on the private confirmation page."""

    def __init__(self, endpoint: Endpoint, organization: str, customer: str | None = None) -> None:
        values = {"organization": organization}
        body: JsonValue = None
        if customer is not None and endpoint == endpoints.CUSTOMER_RELEASE:
            body = {"action": "release_resellee", "params": {"id": customer}}
        elif customer is not None:
            values["customer"] = customer
        super().__init__(endpoint, values, body=body)
        self._organization = organization
        self._customer = customer
        self._target = customer or organization

    @property
    def private_description(self) -> bool:
        return True

    def describe(self) -> LocalizedText:
        return LocalizedText(
            super().describe().message, {"target": self._target, "organization": self._organization}
        )

    async def prepare(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        values = {"organization": self._organization}
        endpoint = endpoints.DETAILS
        if self._customer is not None:
            values["customer"] = self._customer
            endpoint = endpoints.CUSTOMER
        result = await EndpointOperation(endpoint, values).execute(client, environment, token)
        name = result.data.get("name") if isinstance(result.data, dict) else None
        if isinstance(name, str) and name.strip():
            self._target = f"{' '.join(name.split())[:100]} ({self._target})"

    async def execute(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        try:
            return await super().execute(client, environment, token, answer)
        except GandiConflictError:
            if self.endpoint in (endpoints.DELETE, endpoints.CUSTOMER_DELETE):
                raise OrganizationDeletionConflictError("Gandi refused the deletion") from None
            raise
