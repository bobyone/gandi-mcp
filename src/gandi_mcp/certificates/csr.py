# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a certificate signing request read from a file."""

import re
from dataclasses import dataclass, field

from gandi_mcp.certificates.exceptions import InvalidCsrError

MAX_BYTES = 65_536
"""Largest CSR file read: a CSR is a few kilobytes."""
PEM = re.compile(
    r"-----BEGIN (?:NEW )?CERTIFICATE REQUEST-----\r?\n"
    r"[A-Za-z0-9+/=\r\n]+"
    r"-----END (?:NEW )?CERTIFICATE REQUEST-----"
)


@dataclass(frozen=True)
class Csr:
    """One PEM certificate signing request, as read from the work directory.

    It holds no secret (the private key stays with the user), but its subject may
    name a person: it is never shown in a result nor a log (``repr`` hides it).
    Gandi checks the content itself (dry run, DCV parameters).
    """

    pem: str = field(repr=False)

    def __post_init__(self) -> None:
        text = self.pem.strip()
        if len(text.encode("utf-8")) > MAX_BYTES or not PEM.fullmatch(text):
            raise InvalidCsrError("not one PEM certificate signing request")
        object.__setattr__(self, "pem", text + "\n")
