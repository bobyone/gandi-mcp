# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the filter hiding the email addresses (ADR 20)."""

import time

import pytest

from gandi_mcp.content.address_redactor import HIDDEN_ADDRESS, AddressRedactor, hide_addresses
from gandi_mcp.content.disclosure import Disclosure
from gandi_mcp.gandi.gandi_response import JsonValue


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("write to ada@example.com.", f"write to {HIDDEN_ADDRESS}."),
        ("a@b.co, c.d+e@f-g.example.org", f"{HIDDEN_ADDRESS}, {HIDDEN_ADDRESS}"),
        ("@ 10800 IN MX 10 spool.mail.gandi.net.", "@ 10800 IN MX 10 spool.mail.gandi.net."),
        ("ada@localhost and @@ and x@.", "ada@localhost and @@ and x@."),
        ("no address", "no address"),
        ("(ada@example.com)", f"({HIDDEN_ADDRESS})"),
        ("to ada@exämple.com now", f"to {HIDDEN_ADDRESS} now"),
        ("jéan@example.com", HIDDEN_ADDRESS),
        ("ада@пример.рф, ada@münchen.de", f"{HIDDEN_ADDRESS}, {HIDDEN_ADDRESS}"),
        ("नमस्ते@उदाहरण.भारत", HIDDEN_ADDRESS),
        ("«ada@example.com»", f"«{HIDDEN_ADDRESS}»"),
    ],
)
def test_addresses_are_hidden_in_texts(text: str, expected: str) -> None:
    assert hide_addresses(text) == expected


def test_keys_and_texts_are_filtered_at_any_depth() -> None:
    data: JsonValue = {
        "items": [{"source": "sales@example.com", "count": 2}, "x"],
        "ada@example.com": True,
    }

    assert AddressRedactor().filter(data, Disclosure()) == {
        "items": [{"source": HIDDEN_ADDRESS, "count": 2}, "x"],
        HIDDEN_ADDRESS: True,
    }


def test_long_texts_are_scanned_in_linear_time() -> None:
    started = time.perf_counter()
    for text in ("a" * 100_000 + "@", "@a" * 50_000, ("a" * 50 + "@" + "b." * 50) * 500):
        hide_addresses(text)
    assert time.perf_counter() - started < 1.0
