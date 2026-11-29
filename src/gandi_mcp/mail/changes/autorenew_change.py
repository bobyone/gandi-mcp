# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a change of the automatic renewal of a mailbox."""

from dataclasses import dataclass

from gandi_mcp.mail.exceptions import InvalidMailInputError

DURATIONS = frozenset({1, 12})
"""Durations of an automatic renewal both mail offers accept, in months."""


@dataclass(frozen=True)
class AutorenewChange:
    """Turn the automatic renewal on, for a duration, or off.

    Attributes:
        activated: Whether the mailbox is renewed automatically.
        duration_months: Duration of each renewal, 1 or 12 months; required to turn
            it on. Gandi asks for one to turn it off too: 12 by default.
    """

    activated: bool
    duration_months: int | None = None

    def __post_init__(self) -> None:
        if self.activated and self.duration_months is None:
            raise InvalidMailInputError("an automatic renewal needs a duration")
        if self.duration_months is not None and self.duration_months not in DURATIONS:
            raise InvalidMailInputError("an automatic renewal lasts 1 or 12 months")

    @property
    def duration(self) -> int:
        """The duration to send to Gandi, in months."""
        return self.duration_months if self.duration_months is not None else max(DURATIONS)
