# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Create a customer under a reseller using privately entered contact details."""

from collections.abc import Mapping

from gandi_mcp.operations.organization import organization_endpoints as endpoints
from gandi_mcp.operations.organization.organization_write import OrganizationWrite
from gandi_mcp.organizations.detail_field import OPTIONAL_CONTACT, REQUIRED_CONTACT, DetailField
from gandi_mcp.organizations.organization_type import OrganizationType


class CustomerCreation(OrganizationWrite):
    def __init__(
        self,
        organization: str,
        organization_type: OrganizationType,
        country: str,
        preset: Mapping[DetailField, str] | None = None,
    ) -> None:
        super().__init__(
            endpoints.CUSTOMER_CREATE,
            {"organization": organization},
            {"type": organization_type, "country": country},
            (*REQUIRED_CONTACT, DetailField.LEGAL_NAME, *OPTIONAL_CONTACT),
            required=REQUIRED_CONTACT,
            preset=preset,
        )
