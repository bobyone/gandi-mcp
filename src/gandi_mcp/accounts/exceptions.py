# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exceptions of the accounts notion."""


class AccountError(Exception):
    """Base class of the account errors."""


class InvalidAccountNameError(AccountError):
    """Raised when an account name is empty, too long or has forbidden characters."""


class DuplicateAccountError(AccountError):
    """Raised when an account name is already used, ignoring case."""


class AccountNotFoundError(AccountError):
    """Raised when no account has the given name."""


class AccountChangedError(AccountError):
    """Raised when an account no longer matches what the user confirmed or saw.

    It was replaced under the same name, or moved to another environment.
    """


class AccountRemovalPendingError(AccountError):
    """Raised when an account whose removal was interrupted is used: remove it again."""


class WritesNotConfirmedError(AccountError):
    """Raised when allowing writes on an account that became read-only, unconfirmed."""


class NoAccountError(AccountError):
    """Raised when an account is needed but none is configured."""


class ReadOnlyAccountError(AccountError):
    """Raised when a write operation targets a read-only account."""


class TokenRejectedError(AccountError):
    """Raised when Gandi refuses a Personal Access Token in the chosen environment."""


class TokenRenewalError(AccountError):
    """Raised when Gandi fails to supply a usable renewed token and expiry."""


class InvalidTokenExpiryError(TokenRenewalError):
    """Raised when the requested expiry is invalid or already past."""


class TokenIdentityMismatchError(TokenRenewalError):
    """Raised when the renewed token belongs to a different user."""


class InvalidOrganizationIdError(AccountError):
    """Raised when an organization identifier is not a UUID."""


class UnknownOrganizationError(AccountError):
    """Raised when an organization is not one the account can use."""
