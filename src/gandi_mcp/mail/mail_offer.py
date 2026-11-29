# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""The two generations of Gandi mail hosting."""

from enum import StrEnum


class MailOffer(StrEnum):
    """The legacy offer (Email API, deprecated) or the current offer (Mailbox API)."""

    LEGACY = "legacy"
    CURRENT = "current"
