# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a price band of a mailbox product."""

from dataclasses import dataclass

from gandi_mcp.quotes.money import Money


@dataclass(frozen=True)
class ProductPrice:
    """The price of a product for a range of durations, as Gandi announces it.

    Attributes:
        duration_unit: Unit of the durations (``month``).
        min_duration: Shortest duration of the band.
        max_duration: Longest duration of the band.
        price_before_taxes: Price per unit of duration, excluding taxes.
        price_after_taxes: Price per unit of duration, including taxes.
    """

    duration_unit: str
    min_duration: int
    max_duration: int
    price_before_taxes: Money
    price_after_taxes: Money
