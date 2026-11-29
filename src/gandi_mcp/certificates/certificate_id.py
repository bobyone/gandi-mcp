# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of the identifier of a certificate."""

import uuid
from dataclasses import dataclass

from gandi_mcp.certificates.exceptions import InvalidCertificateInputError


@dataclass(frozen=True)
class CertificateId:
    """The identifier Gandi gives a certificate (a UUID), in its canonical form."""

    value: str

    def __post_init__(self) -> None:
        try:
            canonical = str(uuid.UUID(self.value.strip()))
        except ValueError as error:
            raise InvalidCertificateInputError("not a certificate identifier") from error
        object.__setattr__(self, "value", canonical)

    def __str__(self) -> str:
        return self.value
