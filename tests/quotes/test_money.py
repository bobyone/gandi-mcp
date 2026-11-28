# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the money value."""

from decimal import Decimal

import pytest

from gandi_mcp.quotes.exceptions import InvalidMoneyError
from gandi_mcp.quotes.money import Money


def test_money_normalizes_its_currency() -> None:
    assert Money(Decimal("24.96"), " eur ") == Money(Decimal("24.96"), "EUR")


@pytest.mark.parametrize(
    ("amount", "currency"),
    [("-1", "EUR"), ("NaN", "EUR"), ("Infinity", "EUR"), ("1", "EURO"), ("1", "E1R")],
)
def test_invalid_money(amount: str, currency: str) -> None:
    with pytest.raises(InvalidMoneyError):
        Money(Decimal(amount), currency)
