# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a mail reference: an opaque name of a mailbox or a mail forward."""

import re
from dataclasses import dataclass

from gandi_mcp.mail.exceptions import InvalidMailInputError
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind

DIGEST_LENGTH = 26
PATTERN = re.compile(rf"(mbx|fwd)-[a-z2-7]{{{DIGEST_LENGTH}}}")


@dataclass(frozen=True)
class MailReference:
    """``mbx-…`` or ``fwd-…``, given to the model instead of an address (ADR 20).

    It is specific to an account and does not reveal the address.
    """

    value: str

    def __post_init__(self) -> None:
        if len(self.value) > len("mbx-") + DIGEST_LENGTH or PATTERN.fullmatch(self.value) is None:
            raise InvalidMailInputError("a mail reference is mbx- or fwd- and 26 characters")

    @property
    def kind(self) -> MailReferenceKind:
        """Whether it designates a mailbox or a mail forward."""
        return MailReferenceKind(self.value[:3])

    def __str__(self) -> str:
        return self.value
