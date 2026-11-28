# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of keeping typed values out of Gandi answers (ADR 11, ADR 18)."""

from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.operations.secret_echo import HIDDEN, scrubbed


def test_texts_echoing_a_typed_value_are_hidden_at_any_depth() -> None:
    data: JsonValue = {
        "items": [{"email": "ada@example.com"}, "sent to ada@example.com", 3],
        "ada@example.com": True,
        "status": "ok",
    }

    assert scrubbed(data, ("ada@example.com",)) == {
        "items": [{"email": HIDDEN}, HIDDEN, 3],
        "status": "ok",
    }


def test_a_short_typed_value_only_hides_an_equal_text() -> None:
    data: JsonValue = {"name": "abc", "other": "xabcx", "abc": 1}

    assert scrubbed(data, ("abc",)) == {"name": HIDDEN, "other": "xabcx"}
