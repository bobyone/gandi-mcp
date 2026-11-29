# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a mail order to price."""

from dataclasses import dataclass

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.quotes.quote_request import QuoteRequest


@dataclass(frozen=True)
class MailQuoteRequest(QuoteRequest):
    """Slots or renewals of one mailbox type, for a paid period (current offer).

    A renewal is priced like a slot of the type of the mailbox, for the same
    duration (assumption checked by the manual tests).

    Attributes:
        mailbox_type: The type, as Gandi names it.
        duration_months: The paid period, in months.
        quantity: How many slots or mailboxes.
        paying_organization: The organization that would pay, ``None`` for the
            default one.
    """

    mailbox_type: str
    duration_months: int
    quantity: int = 1
    paying_organization: OrganizationId | None = None
