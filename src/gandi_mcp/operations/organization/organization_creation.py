# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Create an organization using privately entered contact details."""

from collections.abc import Mapping

from gandi_mcp.operations.organization import organization_endpoints as endpoints
from gandi_mcp.operations.organization.organization_write import OrganizationWrite
from gandi_mcp.organizations.detail_field import OPTIONAL_CONTACT, REQUIRED_CONTACT, DetailField
from gandi_mcp.organizations.exceptions import InvalidOrganizationInputError
from gandi_mcp.organizations.language import Language
from gandi_mcp.organizations.organization_type import OrganizationType

REQUIRED = (DetailField.NAME, DetailField.LEGAL_NAME, *REQUIRED_CONTACT)


class OrganizationCreation(OrganizationWrite):
    def __init__(
        self,
        organization_type: OrganizationType,
        country: str,
        language: Language,
        *,
        reseller: bool,
        preset: Mapping[DetailField, str] | None = None,
    ) -> None:
        if organization_type is OrganizationType.INDIVIDUAL:
            raise InvalidOrganizationInputError("Gandi cannot create an individual organization")
        super().__init__(
            endpoints.CREATE,
            {},
            {"type": organization_type, "country": country, "lang": language, "reseller": reseller},
            (*REQUIRED, *OPTIONAL_CONTACT, DetailField.SIREN, DetailField.VAT_NUMBER),
            required=REQUIRED,
            preset=preset,
        )
