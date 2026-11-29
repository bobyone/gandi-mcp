# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of a mailbox to create and of a mailbox change."""

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.changes.new_mailbox import NewMailbox
from gandi_mcp.secrets.secret_value import SecretValue


def test_addresses_aliases_and_passwords_are_kept_out_of_the_representation() -> None:
    new = NewMailbox(
        Address("ada", DomainName("example.com")), "standard", SecretValue("Secret-123"), ("bob",)
    )
    change = MailboxChange(aliases=("bob",), password=SecretValue("Secret-123"))

    for text in (repr(new), repr(change)):
        assert "ada" not in text
        assert "bob" not in text
        assert "Secret-123" not in text
    assert new.duration_months == 12
