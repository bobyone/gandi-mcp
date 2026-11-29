# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""What a mail reference designates."""

from enum import StrEnum


class MailReferenceKind(StrEnum):
    """A mailbox (``mbx``) or a mail forward (``fwd``); the prefix of the reference."""

    MAILBOX = "mbx"
    FORWARD = "fwd"
