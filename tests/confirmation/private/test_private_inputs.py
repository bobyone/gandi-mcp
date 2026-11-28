# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the private inputs asked with a confirmation (ADR 18)."""

import pytest

from gandi_mcp.confirmation.private.private_input import MAX_PRIVATE_LENGTH
from gandi_mcp.confirmation.private.private_list_input import PrivateListInput
from gandi_mcp.confirmation.private.private_long_text_input import PrivateLongTextInput
from gandi_mcp.confirmation.private.private_text_input import PrivateTextInput
from gandi_mcp.i18n.message import Message

LABEL = Message("Address")


def test_each_kind_says_whether_it_holds_several_lines() -> None:
    text = PrivateTextInput(label=LABEL, max_length=254, key="address")
    items = PrivateListInput(label=LABEL, max_length=4096, key="aliases", required=False)
    long_text = PrivateLongTextInput(label=LABEL, max_length=2000, key="message")

    assert (text.multiline, items.multiline, long_text.multiline) == (False, True, True)
    assert not any(item.is_secret for item in (text, items, long_text))
    assert text.required
    assert not items.required


@pytest.mark.parametrize("key", ["", "Address", "1st", "a-b", "a" * 33, "é"])
def test_a_key_is_a_short_lower_case_identifier(key: str) -> None:
    with pytest.raises(ValueError, match="key"):
        PrivateTextInput(label=LABEL, max_length=10, key=key)


@pytest.mark.parametrize("length", [0, MAX_PRIVATE_LENGTH + 1])
def test_the_length_is_bounded(length: int) -> None:
    with pytest.raises(ValueError, match="max_length"):
        PrivateTextInput(label=LABEL, max_length=length, key="address")
