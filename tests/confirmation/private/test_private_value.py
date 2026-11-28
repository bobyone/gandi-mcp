# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the value of a private input (ADR 17)."""

import pickle

import pytest

from gandi_mcp.confirmation.exceptions import InvalidPrivateValueError
from gandi_mcp.confirmation.private.private_value import PrivateValue


def test_the_value_is_masked_everywhere_but_reveal() -> None:
    value = PrivateValue("ada@example.com", 254)

    assert value.reveal() == "ada@example.com"
    assert "ada" not in repr(value)
    assert "ada" not in str(value)
    assert "ada" not in f"{value}"
    with pytest.raises(TypeError, match="serialized"):
        pickle.dumps(value)


def test_line_ends_are_normalized_and_lines_listed() -> None:
    value = PrivateValue(
        " a@example.com \r\n\r\nb@example.com\rc@example.com ", 100, multiline=True
    )

    assert value.reveal() == " a@example.com \n\nb@example.com\nc@example.com "
    assert value.lines() == ("a@example.com", "b@example.com", "c@example.com")


@pytest.mark.parametrize(
    ("text", "multiline"),
    [
        ("", False),
        ("   ", False),
        ("\n\n", True),
        ("a" * 11, False),
        ("a\nb", False),
        ("a\tb", True),
        ("a\u0000b", True),
        ("a" + chr(0x202E) + "b", False),
    ],
)
def test_blank_long_or_control_values_are_refused(text: str, multiline: bool) -> None:
    with pytest.raises(InvalidPrivateValueError):
        PrivateValue(text, 10, multiline=multiline)


def test_equality_and_hash_follow_the_value() -> None:
    assert PrivateValue("a", 5) == PrivateValue("a", 9)
    assert PrivateValue("a", 5) != PrivateValue("b", 5)
    assert PrivateValue("a", 5) != "a"
    assert len({PrivateValue("a", 5), PrivateValue("a", 6)}) == 1
