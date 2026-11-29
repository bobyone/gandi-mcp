# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a change of the responder of a mailbox."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from gandi_mcp.mail.exceptions import InvalidResponderError

MAX_MESSAGE = 16_384
MAX_DATE = 64


def moment(value: str | None) -> datetime | None:
    """An ISO 8601 date, in UTC when no offset is given; ``None`` stays ``None``.

    Raises:
        InvalidResponderError: if it is not an ISO 8601 date.
    """
    if value is None or not value.strip():
        return None
    if len(value) > MAX_DATE:
        raise InvalidResponderError("a responder date is not an ISO 8601 date")
    try:
        found = datetime.fromisoformat(value.strip())
    except ValueError as error:
        raise InvalidResponderError("a responder date is not an ISO 8601 date") from error
    return found if found.tzinfo is not None else found.replace(tzinfo=UTC)


@dataclass(frozen=True)
class ResponderChange:
    """Turn the responder on, with its message and optional dates, or off.

    Attributes:
        activated: Whether the responder is on.
        message: The message sent in reply; personal data, typed outside the model.
            Required to turn the responder on.
        starts_at: When it starts, if set.
        ends_at: When it ends, after it starts, if set.
    """

    activated: bool
    message: str | None = field(default=None, repr=False)
    starts_at: datetime | None = None
    ends_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.activated and not (self.message or "").strip():
            raise InvalidResponderError("a responder that is on has a message")
        if self.message is not None and len(self.message) > MAX_MESSAGE:
            raise InvalidResponderError(f"a responder message has at most {MAX_MESSAGE} characters")
        if (
            self.starts_at is not None
            and self.ends_at is not None
            and self.ends_at <= self.starts_at
        ):
            raise InvalidResponderError("a responder ends after it starts")
