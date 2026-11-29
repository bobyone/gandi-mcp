# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of an order of slots."""

import pytest

from gandi_mcp.mail.changes.slot_order import SlotOrder
from gandi_mcp.mail.exceptions import InvalidMailInputError


def test_an_order_has_a_type_a_period_and_a_quantity() -> None:
    assert SlotOrder("standard", 12, 3).quantity == 3
    for wrong in (("", 12, 1), ("x" * 65, 12, 1), ("standard", 6, 1), ("standard", 1, 0)):
        with pytest.raises(InvalidMailInputError):
            SlotOrder(*wrong)
