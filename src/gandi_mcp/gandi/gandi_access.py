# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of what a call to Gandi needs: the client, the environment and the token."""

from dataclasses import dataclass, field

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


@dataclass(frozen=True)
class GandiAccess:
    """The three arguments an operation receives, grouped for the adapters it calls.

    Attributes:
        client: The Gandi client.
        environment: Environment of the account.
        token: Personal Access Token of the account (masked in ``repr``).
    """

    client: GandiClient
    environment: Environment
    token: PersonalAccessToken = field(repr=False)
