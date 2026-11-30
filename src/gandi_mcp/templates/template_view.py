# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Render only the fields needed by the configuration template tools."""

from gandi_mcp.content.address_redactor import hide_addresses
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.templates.template_reference import upstream_identifier

NAMESPACES = frozenset(
    {"dns:records", "domain:nameservers", "domain:webredirs", "domain:mailboxes"}
)


def template_object(data: JsonValue) -> dict[str, JsonValue]:
    if not isinstance(data, dict):
        raise GandiUnexpectedResponseError("Gandi returned an invalid template object")
    return data


def template_details(data: JsonValue, *, private: bool = False) -> dict[str, JsonValue]:
    template = template_object(data)
    name = template.get("name")
    if not isinstance(name, str) or not name:
        raise GandiUnexpectedResponseError("Gandi returned an invalid template name")
    result: dict[str, JsonValue] = {
        "id": upstream_identifier(template.get("id")),
        "name": name if private else hide_addresses(name),
        "editable": template.get("editable") is True,
    }
    namespaces = template.get("namespaces")
    if isinstance(namespaces, list):
        result["namespaces"] = [
            item for item in namespaces if isinstance(item, str) and item in NAMESPACES
        ]
    if private:
        payload = template.get("payload")
        description = template.get("description")
        if isinstance(payload, dict):
            result["payload"] = payload
        if isinstance(description, str):
            result["description"] = description
    return result


def template_list(data: JsonValue) -> JsonValue:
    if not isinstance(data, list):
        raise GandiUnexpectedResponseError("Gandi returned an invalid template list")
    return [template_details(item) for item in data]
