# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Entity of a mailbox slot."""

from dataclasses import dataclass

from gandi_mcp.quotes.money import Money


@dataclass(frozen=True)
class MailboxSlot:
    """A paid right to host one mailbox of a type for a duration.

    On the legacy offer, slots belong to a domain; on the current offer, to the
    organization.

    Attributes:
        slot_id: Its identifier at Gandi.
        mailbox_type: The type of mailbox it can hold.
        state: ``active`` (used) or ``inactive`` (free) on the legacy offer; unknown
            (``None``) on the current offer.
        expires_at: Its expiry date (UTC, ISO 8601), if known.
        refundable: Whether it can be refunded now, if known.
        refund: The amount refunded if it were deleted now, if Gandi gives it.
    """

    slot_id: str
    mailbox_type: str | None = None
    state: str | None = None
    expires_at: str | None = None
    refundable: bool | None = None
    refund: Money | None = None
