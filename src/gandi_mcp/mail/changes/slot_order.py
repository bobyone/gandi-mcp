# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of an order of mailbox slots (current offer)."""

from dataclasses import dataclass

from gandi_mcp.mail.changes.autorenew_change import DURATIONS
from gandi_mcp.mail.exceptions import InvalidMailInputError

MAX_QUANTITY = 100
MAX_TYPE = 64


@dataclass(frozen=True)
class SlotOrder:
    """Slots of one mailbox type to buy, for a paid period.

    Attributes:
        mailbox_type: The type, as Gandi names it (``standard``, ``premium``).
        duration_months: The paid period: 1 or 12 months.
        quantity: How many slots, 1 to 100.
        autorenew: Whether the slots are renewed automatically.
    """

    mailbox_type: str
    duration_months: int
    quantity: int = 1
    autorenew: bool = False

    def __post_init__(self) -> None:
        if not self.mailbox_type.strip() or len(self.mailbox_type) > MAX_TYPE:
            raise InvalidMailInputError(f"a mailbox type has 1 to {MAX_TYPE} characters")
        if self.duration_months not in DURATIONS:
            raise InvalidMailInputError("a slot is paid for 1 or 12 months")
        if not 1 <= self.quantity <= MAX_QUANTITY:
            raise InvalidMailInputError(f"an order has 1 to {MAX_QUANTITY} slots")
