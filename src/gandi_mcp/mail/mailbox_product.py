# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a mailbox type that can be bought (current offer)."""

from dataclasses import dataclass

from gandi_mcp.mail.product_price import ProductPrice


@dataclass(frozen=True)
class MailboxProduct:
    """A mailbox type with its prices.

    Attributes:
        mailbox_type: The type, as Gandi names it (``standard``).
        label: Its readable name, as given by Gandi.
        prices: Its price bands.
    """

    mailbox_type: str
    label: str | None = None
    prices: tuple[ProductPrice, ...] = ()
