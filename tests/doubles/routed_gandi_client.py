# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Gandi client answering by method and path, with the query it received recorded."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.gandi.exceptions import GandiNotFoundError
from gandi_mcp.gandi.gandi_client import GandiClient, QueryValue
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.gandi.media_type import MediaType
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken

type Route = tuple[str, tuple[str, ...]]


@dataclass
class RoutedGandiClient(GandiClient):
    """``routes[(method, path)]`` is a response or an exception; unknown paths are 404.

    A route may hold a list: its items are returned in turn, the last one repeated.
    """

    routes: dict[Route, GandiResponse | Exception | list[GandiResponse | Exception]] = field(
        default_factory=dict
    )
    calls: list[tuple[str, tuple[str, ...], Mapping[str, QueryValue] | None]] = field(
        default_factory=list
    )

    def answer(self, path: tuple[str, ...], data: JsonValue, *, total: int | None = None) -> None:
        """Answer ``GET path`` with ``data``."""
        self.routes[("GET", path)] = GandiResponse(200, data, total_count=total)

    async def request(
        self,
        environment: Environment,
        token: PersonalAccessToken,
        method: str,
        path: Sequence[str],
        *,
        query: Mapping[str, QueryValue] | None = None,
        body: JsonValue = None,
        accept_see_other: bool = False,
        dry_run: bool = False,
        accept: MediaType = MediaType.JSON,
        text_body: str | None = None,
    ) -> GandiResponse:
        key = (method, tuple(path))
        self.calls.append((method, tuple(path), query))
        outcome = self.routes.get(key)
        if isinstance(outcome, list):
            outcome = outcome.pop(0) if len(outcome) > 1 else outcome[0]
        if outcome is None:
            raise GandiNotFoundError("the Gandi resource does not exist")
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    async def close(self) -> None:
        return None
