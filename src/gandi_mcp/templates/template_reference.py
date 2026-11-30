# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Identifiers and references of configuration templates and dispatches."""

from urllib.parse import urlsplit
from uuid import UUID

from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.templates.exceptions import InvalidTemplateInputError


def identifier(value: str) -> str:
    """Return a canonical UUID for a template, dispatch or target domain."""
    try:
        return str(UUID(value))
    except ValueError:
        raise InvalidTemplateInputError("A template reference must be a UUID") from None


def upstream_identifier(value: object) -> str:
    """Validate a reference returned by Gandi."""
    try:
        if isinstance(value, str):
            return identifier(value)
    except InvalidTemplateInputError:
        pass
    raise GandiUnexpectedResponseError("Gandi returned an invalid template reference")


def reference(location: object, collection: str) -> str:
    """Extract an identifier from a documented Gandi path without following it."""
    if isinstance(location, str):
        try:
            parts = urlsplit(location)
            path = parts.path.split("/")
            prefix = ["", "v5", "template", collection]
            if (
                len(path) == len(prefix) + 1
                and path[:-1] == prefix
                and not parts.query
                and not parts.fragment
            ):
                return upstream_identifier(path[-1])
        except ValueError:
            pass
    raise GandiUnexpectedResponseError("Gandi did not return a usable template reference")
