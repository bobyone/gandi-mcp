# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the mail values: addresses and mail references."""

import time

import pytest

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.exceptions import InvalidAddressError, InvalidMailInputError
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind


def test_an_address_is_read_with_the_ascii_form_of_its_domain() -> None:
    address = Address.parse("  Ada.Lovelace+news@Bücher.de ")

    assert address.local_part == "Ada.Lovelace+news"
    assert address.domain == DomainName("xn--bcher-kva.de")
    assert address.value == "Ada.Lovelace+news@xn--bcher-kva.de"
    assert str(address) == address.value


@pytest.mark.parametrize(
    "text",
    [
        "no-at-sign",
        "@example.com",
        "ada@",
        "ada@not a domain",
        ".ada@example.com",
        "ada.@example.com",
        "a..da@example.com",
        "ada lovelace@example.com",
        "a" * 65 + "@example.com",
        "l" * 64 + "@" + "a" * 60 + "." + "b" * 60 + "." + "c" * 60 + "." + "d" * 15 + ".com",
        "x" * 600,
    ],
)
def test_invalid_addresses_are_refused(text: str) -> None:
    with pytest.raises(InvalidAddressError):
        Address.parse(text)


def test_a_long_malformed_address_is_refused_quickly() -> None:
    started = time.perf_counter()
    for text in ("a" * 500 + "!", "a." * 250 + "@x", "@" * 500):
        with pytest.raises(InvalidAddressError):
            Address.parse(text)
    assert time.perf_counter() - started < 0.5


def test_a_mail_reference_knows_its_kind() -> None:
    mailbox = MailReference("mbx-" + "a" * 26)
    forward = MailReference("fwd-" + "2" * 26)

    assert mailbox.kind is MailReferenceKind.MAILBOX
    assert forward.kind is MailReferenceKind.FORWARD
    assert str(mailbox) == "mbx-" + "a" * 26


@pytest.mark.parametrize(
    "text", ["", "mbx-", "mbx-" + "a" * 25, "mbx-" + "a" * 27, "abc-" + "a" * 26, "mbx-" + "1" * 26]
)
def test_invalid_mail_references_are_refused(text: str) -> None:
    with pytest.raises(InvalidMailInputError):
        MailReference(text)
