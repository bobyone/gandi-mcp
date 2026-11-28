# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exceptions of the domain quotes."""

from gandi_mcp.quotes.exceptions import QuoteError


class NotAvailableError(QuoteError):
    """The domain cannot be registered (taken, reserved, forbidden...)."""

    def __init__(self, message: str, status: str = "unavailable") -> None:
        super().__init__(message)
        self.status = status
