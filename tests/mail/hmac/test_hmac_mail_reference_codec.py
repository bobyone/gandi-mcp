# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the mail references computed with HMAC (ADR 20)."""

import secrets

import pytest

from gandi_mcp.mail.address import Address
from gandi_mcp.mail.hmac.hmac_mail_reference_codec import KEY_NAME, HmacMailReferenceCodec
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.secrets.exceptions import SecretStoreUnavailableError
from tests.doubles.in_memory_secret_store import InMemorySecretStore

pytestmark = pytest.mark.anyio

ADA = Address.parse("ada@example.com")


async def test_a_reference_is_stable_and_does_not_reveal_the_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(secrets, "token_urlsafe", lambda size: bytes(range(size)).hex())
    store = InMemorySecretStore()
    codec = HmacMailReferenceCodec(store)

    first = await codec.encode("key-1:sandbox", MailReferenceKind.MAILBOX, ADA)
    upper = await codec.encode(
        "key-1:sandbox", MailReferenceKind.MAILBOX, Address.parse("ADA@Example.com")
    )
    later = await HmacMailReferenceCodec(store).encode(
        "key-1:sandbox", MailReferenceKind.MAILBOX, ADA
    )

    assert first.value == "mbx-73wzawyztzevwqe5c4hyr37rxe"
    assert first == upper == later
    assert list(store.secrets) == [KEY_NAME]


async def test_a_reference_depends_on_the_account_the_kind_and_the_key() -> None:
    codec = HmacMailReferenceCodec(InMemorySecretStore())
    other_key = HmacMailReferenceCodec(InMemorySecretStore())

    base = await codec.encode("key-1:sandbox", MailReferenceKind.MAILBOX, ADA)

    assert base != await codec.encode("key-2:sandbox", MailReferenceKind.MAILBOX, ADA)
    assert base != await codec.encode("key-1:production", MailReferenceKind.MAILBOX, ADA)
    assert (await codec.encode("key-1:sandbox", MailReferenceKind.FORWARD, ADA)).value.startswith(
        "fwd-"
    )
    assert base != await other_key.encode("key-1:sandbox", MailReferenceKind.MAILBOX, ADA)


async def test_without_a_keyring_no_reference_is_made() -> None:
    store = InMemorySecretStore()
    store.unavailable = True

    with pytest.raises(SecretStoreUnavailableError):
        await HmacMailReferenceCodec(store).encode("k", MailReferenceKind.MAILBOX, ADA)
