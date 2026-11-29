# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""The statuses of a certificate."""

from enum import StrEnum

from gandi_mcp.certificates.exceptions import InvalidCertificateInputError


class CertificateStatus(StrEnum):
    """Where a certificate stands, as Gandi names it."""

    PENDING = "pending"
    VALID = "valid"
    REVOKED = "revoked"
    REPLACED = "replaced"
    REPLACED_REVOKED = "replaced_rev"
    EXPIRED = "expired"

    @classmethod
    def parse(cls, text: str) -> "CertificateStatus":
        """Raises: InvalidCertificateInputError for an unknown status."""
        try:
            return cls(text.strip().lower())
        except ValueError as error:
            raise InvalidCertificateInputError("unknown certificate status") from error
