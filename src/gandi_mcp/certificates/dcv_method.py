# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""The ways to prove control of the names of a certificate."""

from enum import StrEnum

from gandi_mcp.certificates.exceptions import InvalidCertificateInputError


class DcvMethod(StrEnum):
    """A domain control validation method, as Gandi names it."""

    EMAIL = "email"
    DNS = "dns"
    FILE = "file"
    HTTP = "http"
    HTTPS = "https"

    @classmethod
    def parse(cls, text: str) -> "DcvMethod":
        """Raises: InvalidCertificateInputError for an unknown method."""
        try:
            return cls(text.strip().lower())
        except ValueError as error:
            raise InvalidCertificateInputError("unknown DCV method") from error
