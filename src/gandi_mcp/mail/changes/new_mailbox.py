# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a mailbox to create."""

from dataclasses import dataclass, field

from gandi_mcp.mail.address import Address
from gandi_mcp.secrets.secret_value import SecretValue


@dataclass(frozen=True)
class NewMailbox:
    """A mailbox to create in a free slot of its type.

    Attributes:
        address: Its address; personal data.
        mailbox_type: Its type, as Gandi names it (``standard``, ``premium``...).
        password: Its password, a secret following the rules of Gandi.
        aliases: The local parts of its aliases; personal data.
        duration_months: The paid period of the slot to use (current offer): 1 or
            12 months.
    """

    address: Address = field(repr=False)
    mailbox_type: str
    password: SecretValue = field(repr=False)
    aliases: tuple[str, ...] = field(default=(), repr=False)
    duration_months: int = 12
