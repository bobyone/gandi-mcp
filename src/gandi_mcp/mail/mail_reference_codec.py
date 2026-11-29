# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of the computation of mail references."""

from abc import ABC, abstractmethod

from gandi_mcp.mail.address import Address
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind


class MailReferenceCodec(ABC):
    """Turn an address into its mail reference for an account (ADR 20).

    The reference is stable, does not reveal the address, and has no meaning for
    another account.
    """

    @abstractmethod
    async def encode(
        self, identity: str, kind: MailReferenceKind, address: Address
    ) -> MailReference:
        """The reference of the mailbox or mail forward with this address.

        Args:
            identity: The stable identity of the account (its reference fingerprint).
            kind: What the address designates.
            address: The address; case does not matter.

        Raises:
            SecretStoreError: if the key of the references cannot be read or kept.
        """
