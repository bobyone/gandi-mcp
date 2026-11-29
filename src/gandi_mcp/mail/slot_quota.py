# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of the slot quota of a mailbox type (current offer)."""

from dataclasses import dataclass, field

from gandi_mcp.mail.slot_count import SlotCount


@dataclass(frozen=True)
class SlotQuota:
    """The slots an organization may hold for one mailbox type, monthly and yearly.

    Attributes:
        mailbox_type: The type, as Gandi names it.
        label: Its readable name, as given by Gandi.
        size: Its size, as given by Gandi (``10GB``).
        monthly: Slots paid by the month.
        annually: Slots paid by the year.
    """

    mailbox_type: str
    label: str | None = None
    size: str | None = None
    monthly: SlotCount = field(default_factory=SlotCount)
    annually: SlotCount = field(default_factory=SlotCount)
