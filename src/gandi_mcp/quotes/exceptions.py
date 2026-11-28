# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exceptions of the quotes."""


class QuoteError(Exception):
    """Base class of the quote errors: nothing was ordered."""


class NoPriceForDurationError(QuoteError):
    """Gandi gives no price for this operation and duration."""


class AmbiguousPriceError(QuoteError):
    """Gandi gives several different prices for this duration (registration phases)."""


class QuoteUnavailableError(QuoteError):
    """Gandi could not compute the quote yet: try again later."""


class UnsupportedQuoteRequestError(QuoteError):
    """No quote provider prices this kind of request."""


class InvalidMoneyError(QuoteError):
    """An amount is negative or not finite, or a currency is not an ISO 4217 code."""
