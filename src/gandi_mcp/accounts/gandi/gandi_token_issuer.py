# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Renew a token through Gandi's Organization API."""

from datetime import UTC, datetime

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.exceptions import TokenRenewalError
from gandi_mcp.accounts.token_issuer import TokenIssuer
from gandi_mcp.gandi.exceptions import GandiError
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.operations.secret_echo import without_details
from gandi_mcp.secrets.exceptions import InvalidTokenFormatError
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken

MAX_EXPIRY_LENGTH = 40


class GandiTokenIssuer(TokenIssuer):
    """Read the renewed token from the Gandi response and validate its format."""

    def __init__(self, client: GandiClient) -> None:
        self._client = client

    async def renew(
        self, environment: Environment, token: PersonalAccessToken, expires_at: datetime | None
    ) -> tuple[PersonalAccessToken, datetime]:
        try:
            result = await self._client.request(
                environment,
                token,
                "POST",
                ("organization", "access-tokens"),
                body={"expires_at": expires_at.isoformat()} if expires_at is not None else {},
            )
        except GandiError as error:
            raise without_details(error) from None
        data = result.data
        if not isinstance(data, dict):
            raise TokenRenewalError("Gandi did not provide a renewed token")
        renewed, expiry = data.get("access_token"), data.get("expires_at")
        if (
            not isinstance(renewed, str)
            or not isinstance(expiry, str)
            or len(expiry) > MAX_EXPIRY_LENGTH
        ):
            raise TokenRenewalError("Gandi did not provide a renewed token and expiry")
        try:
            expiry_date = datetime.fromisoformat(expiry)
            new_token = PersonalAccessToken(renewed)
        except (ValueError, InvalidTokenFormatError):
            raise TokenRenewalError("Gandi returned an invalid renewed token or expiry") from None
        if expiry_date.tzinfo is None or expiry_date <= datetime.now(UTC):
            raise TokenRenewalError("Gandi returned an invalid renewed expiry")
        return new_token, expiry_date.astimezone(UTC)
