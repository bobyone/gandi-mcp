# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""The rules of Gandi for a mailbox password."""

from gandi_mcp.i18n.message import N_, Message
from gandi_mcp.secrets.secret_value import SecretValue

MIN_LENGTH = 8
MAX_LENGTH = 200
MIN_DIGITS = 3

LENGTH = N_("The password has 8 to 200 characters.")
UPPER_CASE = N_("The password has at least one upper-case letter.")
DIGITS = N_("The password has at least three digits.")
SPECIAL = N_("The password has at least one special character (neither a letter nor a digit).")


def password_problems(password: SecretValue) -> tuple[Message, ...]:
    """The rules a mailbox password breaks, none when it suits Gandi.

    8 to 200 characters, one upper-case letter, three digits and one special
    character, in both mail offers. The password itself is never part of a message.
    """
    value = password.reveal()
    problems: list[Message] = []
    if not MIN_LENGTH <= len(value) <= MAX_LENGTH:
        problems.append(LENGTH)
    if not any(character.isupper() for character in value):
        problems.append(UPPER_CASE)
    if sum(character.isdigit() for character in value) < MIN_DIGITS:
        problems.append(DIGITS)
    if all(character.isalnum() for character in value):
        problems.append(SPECIAL)
    return tuple(problems)
