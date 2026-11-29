# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of the mail settings of a domain (legacy offer)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MailSettings:
    """The antispam and DKIM settings of a domain, and the version of its offer.

    Attributes:
        antispam: ``active``, ``inactive`` or ``mixed`` (some mailboxes only).
        dkim: ``active`` or ``inactive``.
        version: The version of the mail offer at Gandi (1 to 3 for the legacy
            offer).
    """

    antispam: str | None = None
    dkim: str | None = None
    version: int | None = None
