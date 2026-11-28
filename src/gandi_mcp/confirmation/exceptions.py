# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exceptions of the confirmation notion."""


class ConfirmationError(Exception):
    """Base class of the confirmation errors; the operation had no effect."""


class ConfirmationRefusedError(ConfirmationError):
    """The user refused or cancelled the confirmation."""


class ConfirmationExpiredError(ConfirmationError):
    """The confirmation was not given in time."""


class ConfirmationUnavailableError(ConfirmationError):
    """No channel could reach the user (no elicitation, no interface, no browser)."""


class ConfirmationMismatchError(ConfirmationError):
    """The confirmation identifier is unknown, used, or for another operation."""


class SecretInputMissingError(ConfirmationError):
    """A confirmation asking for a secret was accepted without a valid secret."""


class PrivateInputMissingError(ConfirmationError):
    """A confirmation asking for a private input was accepted without it (ADR 18)."""


class InvalidPrivateInputError(ConfirmationError):
    """A value typed with a confirmation does not suit the operation (ADR 18)."""


class InvalidPrivateValueError(ConfirmationError):
    """A typed value is blank, too long or has control characters."""
