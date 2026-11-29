# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of an email address of a mail domain."""

import string
from dataclasses import dataclass

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.exceptions import InvalidDomainNameError
from gandi_mcp.mail.exceptions import InvalidAddressError

LOCAL_CHARACTERS = frozenset(string.ascii_letters + string.digits + "!#$%&'*+/=?^_`{|}~.-")
MAX_LOCAL_PART = 64
MAX_ADDRESS = 254


@dataclass(frozen=True)
class Address:
    """A local part and a domain (``name@domain``); personal data.

    The local part is checked character by character (no regular expression), so that
    a long malformed text is refused in linear time.
    """

    local_part: str
    domain: DomainName

    def __post_init__(self) -> None:
        local = self.local_part
        if not 1 <= len(local) <= MAX_LOCAL_PART or not set(local) <= LOCAL_CHARACTERS:
            raise InvalidAddressError("a local part has 1 to 64 allowed characters")
        if local.startswith(".") or local.endswith(".") or ".." in local:
            raise InvalidAddressError("a local part has no leading, trailing or double dot")
        if len(self.value) > MAX_ADDRESS:
            raise InvalidAddressError(f"an address has at most {MAX_ADDRESS} characters")

    @classmethod
    def parse(cls, text: str) -> "Address":
        """Read ``name@domain``.

        Raises:
            InvalidAddressError: if it is not a valid address.
        """
        if len(text) > MAX_ADDRESS * 2:
            raise InvalidAddressError(f"an address has at most {MAX_ADDRESS} characters")
        local, separator, domain = text.strip().rpartition("@")
        if not separator:
            raise InvalidAddressError("an address has an @")
        try:
            return cls(local, DomainName(domain))
        except InvalidDomainNameError as error:
            raise InvalidAddressError("the domain of the address is not valid") from error

    @property
    def value(self) -> str:
        """The address as Gandi expects it, with the ASCII form of the domain."""
        return f"{self.local_part}@{self.domain.value}"

    def __str__(self) -> str:
        return self.value
