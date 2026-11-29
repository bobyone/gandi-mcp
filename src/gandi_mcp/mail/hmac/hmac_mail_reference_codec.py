# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Mail references as truncated HMAC-SHA-256, keyed by a secret of the keyring."""

import asyncio
import base64
import hashlib
import hmac
import logging
import secrets

from gandi_mcp.mail.address import Address
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_codec import MailReferenceCodec
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.secrets.exceptions import SecretNotFoundError
from gandi_mcp.secrets.secret_store import SecretStore
from gandi_mcp.secrets.secret_value import SecretValue

KEY_NAME = "mail-reference-key"
"""Key of the secret in the store; account keys are UUIDs, so it never collides."""
DIGEST_BYTES = 16

logger = logging.getLogger(__name__)


class HmacMailReferenceCodec(MailReferenceCodec):
    """``mbx-`` or ``fwd-`` and the base32 of 16 bytes of HMAC-SHA-256.

    The message is the kind, the account identity and the case-folded address; the
    key is 32 random bytes kept in the secret store, created on first use and read
    once per process. Without the key, a reference cannot be linked to an address.
    """

    def __init__(self, store: SecretStore) -> None:
        self._store = store
        self._key: bytes | None = None
        self._lock = asyncio.Lock()

    async def encode(
        self, identity: str, kind: MailReferenceKind, address: Address
    ) -> MailReference:
        key = await self._read_key()
        message = "\n".join((kind.value, identity, address.value.casefold())).encode("utf-8")
        digest = hmac.digest(key, message, hashlib.sha256)[:DIGEST_BYTES]
        text = base64.b32encode(digest).decode("ascii").rstrip("=").lower()
        return MailReference(f"{kind.value}-{text}")

    async def _read_key(self) -> bytes:
        async with self._lock:
            if self._key is None:
                try:
                    secret = await self._store.get_secret(KEY_NAME)
                except SecretNotFoundError:
                    secret = SecretValue(secrets.token_urlsafe(32))
                    await self._store.put_secret(KEY_NAME, secret)
                    logger.info("mail reference key created")
                self._key = secret.reveal().encode("utf-8")
            return self._key
