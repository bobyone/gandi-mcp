# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of issuing a replacement Personal Access Token."""

from abc import ABC, abstractmethod
from datetime import datetime

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


class TokenIssuer(ABC):
    """Issue a new token with the permissions of an existing one."""

    @abstractmethod
    async def renew(
        self, environment: Environment, token: PersonalAccessToken, expires_at: datetime | None
    ) -> tuple[PersonalAccessToken, datetime]:
        """Return the new token and its expiry, or raise TokenRenewalError or GandiError."""
