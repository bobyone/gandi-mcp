# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Entity of a mail forward of a mail domain."""

from dataclasses import dataclass, field

from gandi_mcp.mail.address import Address


@dataclass(frozen=True)
class MailForward:
    """An address of the domain sending its mail to destinations, without a mailbox.

    Attributes:
        source: The address of the domain; personal data.
        destinations: The addresses receiving the mail, possibly of other domains;
            personal data of third parties.
    """

    source: Address
    destinations: tuple[str, ...] = field(default=(), repr=False)
