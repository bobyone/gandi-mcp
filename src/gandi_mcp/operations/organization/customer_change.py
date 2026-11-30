# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Update selected customer details through a private prefilled confirmation."""

from collections.abc import Mapping, Sequence
from typing import override

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import N_
from gandi_mcp.operations.organization import organization_endpoints as endpoints
from gandi_mcp.operations.organization.organization_write import OrganizationWrite
from gandi_mcp.organizations.detail_field import DetailField
from gandi_mcp.organizations.email_propagation import EmailPropagation
from gandi_mcp.organizations.exceptions import InvalidOrganizationInputError
from gandi_mcp.organizations.language import Language
from gandi_mcp.organizations.organization_type import OrganizationType
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.secrets.secret_value import SecretValue

PERSONAL_NAMES = frozenset({DetailField.FIRSTNAME, DetailField.LASTNAME})


class CustomerChange(OrganizationWrite):
    def __init__(
        self,
        organization: str,
        customer: str,
        fields: Sequence[DetailField],
        *,
        country: str | None,
        language: Language | None,
        email_propagation: EmailPropagation,
        preset: Mapping[DetailField, str] | None = None,
    ) -> None:
        """``preset`` gives the details from the App; they replace ``fields``."""
        if preset is not None:
            fields = tuple(preset)
        settings: dict[str, str | bool] = {
            key: value
            for key, value in (
                ("country", country),
                ("lang", language),
            )
            if value is not None
        }
        if (
            DetailField.NAME in fields
            or DetailField.LEGAL_NAME in fields
            or (not fields and not settings)
        ):
            raise InvalidOrganizationInputError("select writable customer details")
        if email_propagation is not EmailPropagation.NEVER and DetailField.EMAIL not in fields:
            raise InvalidOrganizationInputError("email propagation requires an email change")
        self._email_propagation = email_propagation
        self._updates_name = not PERSONAL_NAMES.isdisjoint(fields)
        if email_propagation is not EmailPropagation.NEVER:
            settings["sync_contact_email"] = email_propagation
        super().__init__(
            endpoints.CUSTOMER_UPDATE,
            {"organization": organization, "customer": customer},
            settings,
            fields,
            preset=preset,
        )

    @override
    async def prepare(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        if self.inputs():
            await self.read_current(endpoints.CUSTOMER, client, environment, token)

    @override
    async def check_given(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        if self._updates_name:
            await self.read_current(endpoints.CUSTOMER, client, environment, token)

    @override
    def check_current(self, details: Mapping[str, JsonValue]) -> None:
        if self._updates_name and details.get("type") == OrganizationType.INDIVIDUAL:
            raise InvalidOrganizationInputError("individual customer names are read-only")

    @override
    def validate_inputs(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        problems = super().validate_inputs(secret, private_values)
        if (
            self._email_propagation is not EmailPropagation.NEVER
            and DetailField.EMAIL not in private_values
        ):
            return (
                *problems,
                LocalizedText(N_("Enter an email address before applying it to domain owners.")),
            )
        return problems
