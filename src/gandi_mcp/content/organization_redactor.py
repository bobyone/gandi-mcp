# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Minimize Organization API results exposed to the model (ADR 28)."""

from gandi_mcp.content.disclosure import Disclosure
from gandi_mcp.content.result_filter import ResultFilter
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.organizations.organization_type import OrganizationType

PUBLIC_TEXT = frozenset({"id", "name", "type", "country", "lang", "username"})
PUBLIC_FLAGS = frozenset({"corporate", "reseller"})
LEGAL_TYPES = {OrganizationType.COMPANY, OrganizationType.ASSOCIATION, OrganizationType.PUBLIC_BODY}


class OrganizationRedactor(ResultFilter):
    """Return only the documented public fields with their expected scalar types."""

    def filter(self, data: JsonValue, disclosure: Disclosure) -> JsonValue:
        if isinstance(data, list):
            return [self.filter(item, disclosure) for item in data]
        if not isinstance(data, dict):
            return None
        result: dict[str, JsonValue] = {
            key: value
            for key, value in data.items()
            if (key in PUBLIC_TEXT and isinstance(value, str))
            or (key in PUBLIC_FLAGS and isinstance(value, bool))
        }
        organization_type = data.get("type")
        legal_name = data.get("orgname")
        if (
            isinstance(organization_type, str)
            and organization_type in LEGAL_TYPES
            and isinstance(legal_name, str)
        ):
            result["orgname"] = legal_name
        return result
