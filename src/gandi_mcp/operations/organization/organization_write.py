# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Confirmed Organization API command with private details."""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import override

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.exceptions import InvalidOrganizationIdError
from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.exceptions import InvalidPrivateValueError, PrivateInputMissingError
from gandi_mcp.confirmation.private.private_text_input import PrivateTextInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import N_
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.endpoint.endpoint_operation import EndpointOperation
from gandi_mcp.operations.organization import organization_endpoints as endpoints
from gandi_mcp.organizations.detail_field import COUNTRY_CODE, FORMATS, LABELS, LIMITS, DetailField
from gandi_mcp.organizations.exceptions import InvalidOrganizationInputError
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.secrets.secret_value import SecretValue

INVALID_DETAIL = N_("Check the format of {label}.")
UPDATE_DETAILS = N_("update the details of organization {organization}")
UPDATE_CUSTOMER_DETAILS = N_("update the details of customer {customer} of reseller {organization}")


class OrganizationWrite(EndpointOperation):
    """Collect declared details privately and expose only a creation identifier.

    From a model tool, the details are typed on the local confirmation page (ADR 17,
    ADR 26). From the App, they are given (``preset``), checked here, and no
    confirmation is asked (ADR 20, ADR 28).
    """

    def __init__(
        self,
        endpoint: Endpoint,
        path: Mapping[str, str],
        settings: Mapping[str, str | bool],
        fields: Sequence[DetailField],
        *,
        required: Sequence[DetailField] = (),
        preset: Mapping[DetailField, str] | None = None,
    ) -> None:
        """Raises: InvalidOrganizationInputError, InvalidOrganizationIdError."""
        country = settings.get("country")
        if country is not None and (
            not isinstance(country, str) or not COUNTRY_CODE.fullmatch(country)
        ):
            raise InvalidOrganizationInputError("country must be a two-letter ISO 3166 code")
        self._path = {key: str(OrganizationId(value)) for key, value in path.items()}
        self._settings = dict(settings)
        self._fields = tuple(dict.fromkeys(fields))
        self._required = frozenset(required)
        self._current: dict[str, JsonValue] = {}
        self._preset = self._checked(preset) if preset is not None else None
        super().__init__(
            endpoint,
            self._path,
            description_params={
                **self._path,
                "settings": ", ".join(
                    f"{key}={str(value).lower() if isinstance(value, bool) else value}"
                    for key, value in self._settings.items()
                ),
            },
        )

    def _checked(self, preset: Mapping[DetailField, str]) -> dict[DetailField, str]:
        if not set(preset) <= set(self._fields):
            raise InvalidOrganizationInputError("the details include a field that cannot be set")
        invalid = sorted(
            field.value for field, value in preset.items() if not self._acceptable(field, value)
        )
        if invalid:
            raise InvalidOrganizationInputError(f"invalid details: {', '.join(invalid)}")
        missing = sorted(field.value for field in self._required if field not in preset)
        if missing:
            raise InvalidOrganizationInputError(f"missing details: {', '.join(missing)}")
        if not preset and not self._settings:
            raise InvalidOrganizationInputError("enter at least one detail to change")
        return {field: value.strip() for field, value in preset.items()}

    @property
    @override
    def needs_confirmation(self) -> bool:
        return self._preset is None

    @property
    @override
    def private_description(self) -> bool:
        return True

    @override
    def describe(self) -> LocalizedText:
        if self._settings:
            return super().describe()
        message = UPDATE_DETAILS if self.endpoint is endpoints.UPDATE else UPDATE_CUSTOMER_DETAILS
        return LocalizedText(message, self._path)

    @override
    def parameters(self) -> Mapping[str, JsonValue]:
        fields: list[JsonValue] = [field.value for field in sorted(self._fields)]
        return {**super().parameters(), "settings": dict(self._settings), "fields": fields}

    @override
    def inputs(self) -> tuple[ConfirmationInput, ...]:
        if self._preset is not None:
            return ()
        return tuple(
            PrivateTextInput(
                LABELS[field],
                LIMITS.get(field, 150),
                key=field,
                required=field in self._required,
                initial=self._initial(field),
            )
            for field in self._fields
        )

    def _initial(self, field: DetailField) -> PrivateValue | None:
        value = self._current.get(field)
        if isinstance(value, str):
            try:
                return PrivateValue(value, LIMITS.get(field, 150))
            except InvalidPrivateValueError:
                return None
        return None

    @override
    def validate_inputs(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        problems = []
        for field in self._fields:
            value = private_values.get(field)
            if value is not None and not self._valid(field, value.reveal()):
                problems.append(LocalizedText(INVALID_DETAIL, {"label": LABELS[field]}))
        if not any(field in private_values for field in self._fields) and not self._settings:
            problems.append(LocalizedText(N_("Enter at least one detail to change.")))
        return problems

    def _acceptable(self, field: DetailField, raw: str) -> bool:
        """Check a given detail as the local confirmation page does, then its format."""
        try:
            PrivateValue(raw, LIMITS.get(field, 150))
        except InvalidPrivateValueError:
            return False
        return self._valid(field, raw)

    def _valid(self, field: DetailField, raw: str) -> bool:
        text = raw.strip()
        if not text or len(raw) > LIMITS.get(field, 150):
            return False
        pattern = FORMATS.get(field)
        if pattern is not None and not pattern.fullmatch(text):
            return False
        country = self._settings.get("country")
        return field is not DetailField.STATE or country is None or text.startswith(f"{country}-")

    async def read_current(
        self,
        endpoint: Endpoint,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
    ) -> None:
        response = await EndpointOperation(endpoint, self._path).execute(client, environment, token)
        if not isinstance(response.data, dict):
            raise GandiUnexpectedResponseError("Gandi returned invalid organization details")
        self._current = {key: value for key, value in response.data.items() if key in self._fields}
        self.check_current(response.data)

    def check_current(self, details: Mapping[str, JsonValue]) -> None:
        """Validate any restrictions that depend on the target's current details."""

    async def check_given(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        """Check the given details against the target before sending them; none by default."""

    @override
    async def execute(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        body: dict[str, JsonValue] = dict(self._settings)
        if self._preset is not None:
            await self.check_given(client, environment, token)
            body.update({field.value: value for field, value in self._preset.items()})
        elif answer is None:
            raise PrivateInputMissingError("organization writes require a confirmation")
        else:
            for field in self._fields:
                value = answer.private_values.get(field)
                if value is not None:
                    body[field] = value.reveal().strip()
        response = await EndpointOperation(self.endpoint, self._path, body=body).execute(
            client, environment, token
        )
        identifier = response.data.get("id") if isinstance(response.data, dict) else None
        if self.endpoint.method != "POST" or not isinstance(identifier, str):
            return replace(response, data=None)
        try:
            return replace(response, data={"id": str(OrganizationId(identifier))})
        except InvalidOrganizationIdError:
            return replace(response, data=None)
