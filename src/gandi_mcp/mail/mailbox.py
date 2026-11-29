# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Entity of a mailbox of a mail domain."""

from dataclasses import dataclass, field

from gandi_mcp.mail.address import Address
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.responder import Responder


@dataclass(frozen=True)
class Mailbox:
    """A mailbox, designated by its address, as one of the two offers describes it.

    A list gives fewer details than a single mailbox: ``aliases`` and ``responder``
    are then ``None``.

    Attributes:
        address: Its address; personal data.
        offer: The mail offer hosting it.
        gandi_id: Its identifier at Gandi (a UUID).
        mailbox_type: Its formula (``standard``, ``premium``...), as Gandi names it.
        quota: Its size, as given by Gandi (kilobytes on the current offer).
        quota_used: Space used, as given by Gandi.
        expires_at: Its expiry date (UTC, ISO 8601), if known.
        autorenew: Whether it is renewed automatically, if known.
        alias_count: Number of aliases, if known.
        aliases: Local parts of its aliases (detail only); personal data.
        responder: Its responder (detail only).
        antispam: Whether the antispam is on, if known.
        issues: What Gandi reports to fix (a free mailbox to convert, for example).
    """

    address: Address
    offer: MailOffer
    gandi_id: str
    mailbox_type: str | None = None
    quota: int | None = None
    quota_used: int | None = None
    expires_at: str | None = None
    autorenew: bool | None = None
    alias_count: int | None = None
    aliases: tuple[str, ...] | None = field(default=None, repr=False)
    responder: Responder | None = None
    antispam: bool | None = None
    issues: tuple[str, ...] = ()
