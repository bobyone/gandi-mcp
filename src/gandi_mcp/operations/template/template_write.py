# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Create or edit a template with privately supplied settings."""

from collections.abc import Mapping, Sequence

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.private.private_input import MAX_PRIVATE_LENGTH
from gandi_mcp.confirmation.private.private_long_text_input import PrivateLongTextInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import N_
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.endpoint.endpoint_operation import EndpointOperation
from gandi_mcp.operations.template import template_endpoints as endpoints
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.secrets.secret_value import SecretValue
from gandi_mcp.templates.exceptions import InvalidTemplateInputError
from gandi_mcp.templates.template_payload import payload_from_text, template_text
from gandi_mcp.templates.template_reference import identifier, reference
from gandi_mcp.templates.template_view import template_details

SETTINGS = "settings"
SETTINGS_LABEL = N_("Configuration template settings (JSON)")
INVALID_SETTINGS = N_("Check the format of {label}.")
CREATE_LABEL = N_("Create a configuration template.")
UPDATE_LABEL = N_("Edit configuration template {template_id}.")


class TemplateWrite(EndpointOperation):
    """Take settings from the App or, on the model path, the private local page."""

    def __init__(
        self,
        template_id: str | None,
        name: str | None,
        *,
        description: str | None = None,
        settings: str | None = None,
        collect_settings: bool = False,
        sharing_id: str | None = None,
    ) -> None:
        creating = template_id is None
        self._path = {"template_id": identifier(template_id)} if template_id is not None else {}
        self._metadata: dict[str, JsonValue] = {}
        if name is not None:
            self._metadata["name"] = template_text(name, required=True)
        if description is not None:
            self._metadata["description"] = template_text(description, required=False)
        if creating and (name is None or (settings is None and not collect_settings)):
            raise InvalidTemplateInputError("Creation needs a name and settings")
        if not self._metadata and settings is None and not collect_settings:
            raise InvalidTemplateInputError("Specify what to change on the configuration template")
        self._collect_settings = collect_settings
        self._payload = payload_from_text(settings) if settings is not None else None
        self._query_values = {"sharing_id": str(OrganizationId(sharing_id))} if sharing_id else {}
        super().__init__(
            endpoints.CREATE if creating else endpoints.UPDATE,
            self._path,
            query=self._query_values,
            body=self._metadata,
        )

    def parameters(self) -> Mapping[str, JsonValue]:
        return {**super().parameters(), "collect_settings": self._collect_settings}

    def describe(self) -> LocalizedText:
        return LocalizedText(UPDATE_LABEL if self._path else CREATE_LABEL, self._path)

    def inputs(self) -> tuple[ConfirmationInput, ...]:
        if not self._collect_settings:
            return ()
        return (
            PrivateLongTextInput(key=SETTINGS, label=SETTINGS_LABEL, max_length=MAX_PRIVATE_LENGTH),
        )

    def validate_inputs(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        if self._collect_settings:
            try:
                payload_from_text(private_values[SETTINGS].reveal())
            except (KeyError, InvalidTemplateInputError):
                return (LocalizedText(INVALID_SETTINGS, {"label": SETTINGS_LABEL}),)
        return ()

    async def execute(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        payload = self._payload
        if self._collect_settings:
            if answer is None or SETTINGS not in answer.private_values:
                raise InvalidTemplateInputError("Configuration template settings are required")
            payload = payload_from_text(answer.private_values[SETTINGS].reveal())
        body = dict(self._metadata)
        if payload is not None:
            body["payload"] = payload
        if self._path:
            details = await EndpointOperation(endpoints.DETAILS, self._path).execute(
                client, environment, token
            )
            if not template_details(details.data)["editable"]:
                raise InvalidTemplateInputError("The configuration template is not editable")
        result = await EndpointOperation(
            self.endpoint, self._path, query=self._query_values, body=body
        ).execute(client, environment, token)
        data: dict[str, JsonValue] = (
            {"id": reference(result.location, "templates")}
            if result.location and not self._path
            else {}
        )
        return GandiResponse(result.status, data)
