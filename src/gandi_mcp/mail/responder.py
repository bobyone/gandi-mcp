# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of the responder of a mailbox, as Gandi gives it."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Responder:
    """A message sent in reply to the mail a mailbox receives, optionally between dates.

    Attributes:
        active: Whether the responder is on.
        message: The message; personal data, shown in the MCP App only.
        starts_at: When it starts (UTC, ISO 8601 as given by Gandi), if set.
        ends_at: When it ends, if set.
    """

    active: bool
    message: str | None = field(default=None, repr=False)
    starts_at: str | None = None
    ends_at: str | None = None
