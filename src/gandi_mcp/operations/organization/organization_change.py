# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Update selected organization details through a private prefilled confirmation."""

from collections.abc import Mapping, Sequence
from typing import override

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.operations.organization import organization_endpoints as endpoints
from gandi_mcp.operations.organization.organization_write import OrganizationWrite
from gandi_mcp.organizations.detail_field import DetailField
from gandi_mcp.organizations.exceptions import InvalidOrganizationInputError
from gandi_mcp.organizations.language import Language
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


class OrganizationChange(OrganizationWrite):
    def __init__(
        self,
        organization: str,
        fields: Sequence[DetailField],
        *,
        country: str | None,
        language: Language | None,
        reseller: bool | None,
        preset: Mapping[DetailField, str] | None = None,
    ) -> None:
        """``preset`` gives the details from the App; they replace ``fields``."""
        if preset is not None:
            fields = tuple(preset)
        if reseller is False:
            raise InvalidOrganizationInputError("Gandi cannot remove reseller status")
        settings = {
            key: value
            for key, value in (
                ("country", country),
                ("lang", language),
                ("reseller", reseller),
            )
            if value is not None
        }
        if DetailField.LEGAL_NAME in fields or (not fields and not settings):
            raise InvalidOrganizationInputError("select writable organization details")
        super().__init__(
            endpoints.UPDATE, {"organization": organization}, settings, fields, preset=preset
        )

    @override
    async def prepare(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        if self.inputs():
            await self.read_current(endpoints.DETAILS, client, environment, token)
