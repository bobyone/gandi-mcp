# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of the DNS validation state of a mail domain (current offer)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DnsState:
    """Whether the zone publishes the records the mail needs, and what they are.

    Attributes:
        mx: Whether the MX records are valid, if known.
        spf: Whether the SPF record is valid, if known.
        dkim: Whether the DKIM records are valid, if known.
        txt: Whether the verification TXT record is valid, if known.
        last_validation: When Gandi last checked (UTC, ISO 8601), if ever.
        expected: The records expected, by kind (``MX``, ``SPF``, ``DKIM``, ``TXT``),
            in zone file lines, as Gandi gives them.
    """

    mx: bool | None = None
    spf: bool | None = None
    dkim: bool | None = None
    txt: bool | None = None
    last_validation: str | None = None
    expected: tuple[tuple[str, tuple[str, ...]], ...] = ()
