# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of the secret store, the only place where secrets are kept."""

from abc import ABC, abstractmethod

from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.secrets.secret_value import SecretValue


class SecretStore(ABC):
    """Keep Personal Access Tokens, and internal secrets of gandi-mcp, under opaque
    keys chosen by the caller.

    An internal secret is one gandi-mcp creates for itself, such as the key of the
    mail references (ADR 20); its keys never collide with the keys of the accounts.

    Every operation may raise ``SecretStoreUnavailableError`` when the store cannot
    be reached.
    """

    @abstractmethod
    async def get(self, key: str) -> PersonalAccessToken:
        """Return the token stored under a key.

        Raises:
            SecretNotFoundError: if no token is stored under the key.
            InvalidTokenFormatError: if the stored value is not a valid token.
        """

    @abstractmethod
    async def put(self, key: str, token: PersonalAccessToken) -> None:
        """Store a token under a key, replacing any previous one."""

    @abstractmethod
    async def get_secret(self, key: str) -> SecretValue:
        """Return the internal secret stored under a key.

        Raises:
            SecretNotFoundError: if nothing is stored under the key.
            InvalidSecretValueError: if the stored value is not a valid secret.
        """

    @abstractmethod
    async def put_secret(self, key: str, secret: SecretValue) -> None:
        """Store an internal secret under a key, replacing any previous one."""

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Remove the token or the internal secret stored under a key.

        Raises:
            SecretNotFoundError: if no token is stored under the key.
        """
