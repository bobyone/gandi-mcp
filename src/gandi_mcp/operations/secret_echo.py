# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Keeping what the user typed out of what Gandi answers (ADR 11, ADR 17)."""

from collections.abc import Sequence

from gandi_mcp.gandi.exceptions import GandiError
from gandi_mcp.gandi.gandi_response import JsonValue

HIDDEN = "hidden"
MIN_CONTAINED = 4
"""A shorter private text only hides an equal text: it would hide too much otherwise."""


def _echoes(text: str, private: Sequence[str], secrets: Sequence[str]) -> bool:
    return any(secret in text for secret in secrets) or any(
        value == text or (len(value) >= MIN_CONTAINED and value in text) for value in private
    )


def scrubbed(data: JsonValue, private: Sequence[str], secrets: Sequence[str] = ()) -> JsonValue:
    """A copy of ``data`` with no keys or text values echoing what the user typed.

    A text containing a secret is always hidden, whatever the length of the secret
    (ADR 11); a private text shorter than ``MIN_CONTAINED`` characters only hides
    an equal text (ADR 17).
    """
    if isinstance(data, list):
        return [scrubbed(item, private, secrets) for item in data]
    if isinstance(data, dict):
        return {
            key: scrubbed(item, private, secrets)
            for key, item in data.items()
            if not _echoes(key, private, secrets)
        }
    if isinstance(data, str) and _echoes(data, private, secrets):
        return HIDDEN
    return data


def without_details(error: GandiError) -> GandiError:
    """The same error without Gandi's free-text details, which may echo a typed value."""
    error.details = ()
    return error
