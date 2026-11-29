# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the rules of a mailbox password."""

import pytest

from gandi_mcp.mail.mailbox_password_policy import (
    DIGITS,
    LENGTH,
    SPECIAL,
    UPPER_CASE,
    password_problems,
)
from gandi_mcp.secrets.secret_value import SecretValue


@pytest.mark.parametrize(
    ("password", "problems"),
    [
        ("Secret-123", ()),
        ("Éte-123!", ()),
        ("S-12", (LENGTH, DIGITS)),
        ("secret-123", (UPPER_CASE,)),
        ("Secret-12", (DIGITS,)),
        ("Secret1234", (SPECIAL,)),
        ("A1" * 101 + "-1", (LENGTH,)),
    ],
)
def test_the_broken_rules_are_listed(password: str, problems: tuple[object, ...]) -> None:
    assert password_problems(SecretValue(password)) == problems
