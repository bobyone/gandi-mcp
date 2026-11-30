# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Delete an editable configuration template after confirmation."""

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.endpoint.endpoint_operation import EndpointOperation
from gandi_mcp.operations.template import template_endpoints as endpoints
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.templates.exceptions import InvalidTemplateInputError
from gandi_mcp.templates.template_reference import identifier
from gandi_mcp.templates.template_view import template_details


class TemplateDeletion(EndpointOperation):
    """Refuse public templates and keep any upstream success body private."""

    def __init__(self, template_id: str) -> None:
        self._path = {"template_id": identifier(template_id)}
        super().__init__(endpoints.DELETE, self._path)

    async def execute(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        details = await EndpointOperation(endpoints.DETAILS, self._path).execute(
            client, environment, token
        )
        if not template_details(details.data)["editable"]:
            raise InvalidTemplateInputError("The configuration template is not editable")
        result = await super().execute(client, environment, token, answer)
        return GandiResponse(result.status, {})
