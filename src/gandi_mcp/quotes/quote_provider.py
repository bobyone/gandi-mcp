# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of the pricing of billable operations."""

from abc import ABC, abstractmethod

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.quotes.quote_request import QuoteRequest
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


class QuoteProvider[R: QuoteRequest](ABC):
    """Price one kind of request for the user behind a token (strategy)."""

    @abstractmethod
    async def quote(
        self, environment: Environment, token: PersonalAccessToken, request: R
    ) -> Quote:
        """Return the current price of the requested operation.

        Raises:
            QuoteError: if it cannot be priced (see the subclasses).
            GandiError: if Gandi refuses or cannot be reached.
        """
