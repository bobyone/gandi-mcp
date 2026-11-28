# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Keeping what the user typed out of what Gandi answers (ADR 11, ADR 18)."""

from collections.abc import Sequence

from gandi_mcp.gandi.exceptions import GandiError
from gandi_mcp.gandi.gandi_response import JsonValue

HIDDEN = "hidden"
MIN_CONTAINED = 4
"""A shorter typed text only hides an equal text: it would hide too much otherwise."""


def _echoes(text: str, typed: Sequence[str]) -> bool:
    return any(value == text or (len(value) >= MIN_CONTAINED and value in text) for value in typed)


def scrubbed(data: JsonValue, typed: Sequence[str]) -> JsonValue:
    """A copy of ``data`` with no keys or text values echoing a typed text."""
    if isinstance(data, list):
        return [scrubbed(item, typed) for item in data]
    if isinstance(data, dict):
        return {key: scrubbed(item, typed) for key, item in data.items() if not _echoes(key, typed)}
    if isinstance(data, str) and _echoes(data, typed):
        return HIDDEN
    return data


def without_details(error: GandiError) -> GandiError:
    """The same error without Gandi's free-text details, which may echo a typed value."""
    error.details = ()
    return error
