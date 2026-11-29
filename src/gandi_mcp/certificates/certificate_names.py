# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value objects of the names a certificate covers."""

from dataclasses import dataclass

from gandi_mcp.certificates.exceptions import InvalidCertificateInputError
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.exceptions import InvalidDomainNameError

WILDCARD = "*."
MAX_NAMES = 100
MAX_COMMON_NAME = 64


@dataclass(frozen=True)
class CertificateName:
    """A name a certificate covers: a domain name, possibly ``*.`` for a wildcard.

    ``value`` is the ASCII form sent to Gandi.
    """

    value: str

    def __post_init__(self) -> None:
        text = self.value.strip().lower()
        wildcard = text.startswith(WILDCARD)
        try:
            name = DomainName(text[len(WILDCARD) :] if wildcard else text)
        except InvalidDomainNameError as error:
            raise InvalidCertificateInputError("not a certificate name") from error
        object.__setattr__(self, "value", (WILDCARD if wildcard else "") + name.value)

    @property
    def wildcard(self) -> bool:
        """Whether it covers every name of one more label."""
        return self.value.startswith(WILDCARD)

    def __str__(self) -> str:
        return self.value


def certificate_names(texts: list[str]) -> tuple[CertificateName, ...]:
    """Distinct names, in the given order.

    Raises:
        InvalidCertificateInputError: if one is invalid or there are more than 100.
    """
    if len(texts) > MAX_NAMES:
        raise InvalidCertificateInputError("a certificate covers at most 100 names")
    names: list[CertificateName] = []
    for text in texts:
        name = CertificateName(text)
        if name not in names:
            names.append(name)
    return tuple(names)
