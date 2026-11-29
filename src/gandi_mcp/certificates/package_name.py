# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of the name of a certificate package."""

import re
from dataclasses import dataclass

from gandi_mcp.certificates.exceptions import InvalidCertificateInputError

NAME = re.compile(r"^[a-z0-9_]{1,64}$")


@dataclass(frozen=True)
class PackageName:
    """A package name as Gandi lists it, such as ``cert_std_1_0_0``."""

    value: str

    def __post_init__(self) -> None:
        cleaned = self.value.strip().lower()
        if not NAME.match(cleaned):
            raise InvalidCertificateInputError("not a certificate package name")
        object.__setattr__(self, "value", cleaned)

    def __str__(self) -> str:
        return self.value
