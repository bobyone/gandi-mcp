# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a tag of a certificate."""

import unicodedata
from dataclasses import dataclass

from gandi_mcp.certificates.exceptions import InvalidCertificateInputError

MAX_TAG_LENGTH = 100
MAX_TAGS = 100


@dataclass(frozen=True)
class CertificateTag:
    """A tag: 1 to 100 printable characters, spaces collapsed."""

    value: str

    def __post_init__(self) -> None:
        cleaned = unicodedata.normalize("NFC", " ".join(self.value.split()))
        if not cleaned or len(cleaned) > MAX_TAG_LENGTH:
            raise InvalidCertificateInputError("a tag has 1 to 100 characters")
        if any(unicodedata.category(character).startswith("C") for character in cleaned):
            raise InvalidCertificateInputError("a tag has no control character")
        object.__setattr__(self, "value", cleaned)


def certificate_tags(texts: list[str]) -> list[str]:
    """Distinct tags, in the given order.

    Raises:
        InvalidCertificateInputError: if one is invalid or there are more than 100.
    """
    if len(texts) > MAX_TAGS:
        raise InvalidCertificateInputError("at most 100 tags")
    tags: list[str] = []
    for text in texts:
        tag = CertificateTag(text).value
        if tag not in tags:
            tags.append(tag)
    return tags
