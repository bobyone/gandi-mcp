# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Apply a configuration template to an identified domain."""

from dataclasses import replace

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.domain.domain_endpoints import DETAILS
from gandi_mcp.operations.endpoint.endpoint_operation import EndpointOperation
from gandi_mcp.operations.template.template_endpoints import APPLY
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.templates.template_reference import identifier, reference, upstream_identifier
from gandi_mcp.templates.template_view import template_object


class TemplateApplication(EndpointOperation):
    """Apply a template after the account and target have been confirmed."""

    def __init__(self, template_id: str, domain: str) -> None:
        self._template_id = identifier(template_id)
        self._domain = DomainName(domain).value
        super().__init__(
            APPLY,
            {"template_id": self._template_id},
            body={"domain": self._domain},
            description_params={"template_id": self._template_id, "domain": self._domain},
        )

    async def execute(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        details = await EndpointOperation(
            replace(DETAILS, private_errors=True), {"domain": self._domain}
        ).execute(client, environment, token)
        target = upstream_identifier(template_object(details.data).get("id"))
        result = await EndpointOperation(
            APPLY,
            {"template_id": self._template_id},
            body={"object_type": "domain", "object_id": target},
        ).execute(client, environment, token)
        body = result.data if isinstance(result.data, dict) else {}
        location = result.location or body.get("dispatch_href")
        return GandiResponse(result.status, {"dispatch_id": reference(location, "dispatch")})
