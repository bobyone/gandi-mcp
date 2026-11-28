# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Quote provider choosing, by kind of request, the provider that prices it."""

from collections.abc import Mapping
from typing import Any

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.quotes.exceptions import UnsupportedQuoteRequestError
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.quotes.quote_provider import QuoteProvider
from gandi_mcp.quotes.quote_request import QuoteRequest
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


class CompositeQuoteProvider(QuoteProvider[QuoteRequest]):
    """Price any request with the provider registered for its kind (composite)."""

    def __init__(self, providers: Mapping[type[QuoteRequest], QuoteProvider[Any]]) -> None:
        """Price an instance of each key with its provider, checked in order."""
        self._providers = dict(providers)

    async def quote(
        self, environment: Environment, token: PersonalAccessToken, request: QuoteRequest
    ) -> Quote:
        """Raises: UnsupportedQuoteRequestError when no provider knows the request."""
        for kind, provider in self._providers.items():
            if isinstance(request, kind):
                return await provider.quote(environment, token, request)
        raise UnsupportedQuoteRequestError(f"no quote provider for {type(request).__name__}")
