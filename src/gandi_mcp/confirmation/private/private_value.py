# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a private input typed by the user."""

import unicodedata
from typing import NoReturn

from gandi_mcp.confirmation.exceptions import InvalidPrivateValueError

MASK = "********"
NEWLINE = "\n"


class PrivateValue:
    """A value typed on a local page that never reaches the model, a log or a message.

    ``repr`` and ``str`` are masked; :meth:`reveal` is only called to send the value
    to Gandi or to check it (ADR 18).
    """

    __slots__ = ("_value",)

    def __init__(self, value: str, max_length: int, *, multiline: bool = False) -> None:
        """Validate a value; Windows and old Mac line ends become ``\\n``.

        Raises:
            InvalidPrivateValueError: if it is blank, longer than ``max_length``, or
                has control characters (other than line ends, in a multiline value).
        """
        text = value.replace("\r\n", NEWLINE).replace("\r", NEWLINE)
        if not text.strip() or len(text) > max_length:
            raise InvalidPrivateValueError(f"a value has 1 to {max_length} characters")
        allowed = {NEWLINE} if multiline else set()
        if any(
            unicodedata.category(character).startswith("C") and character not in allowed
            for character in text
        ):
            raise InvalidPrivateValueError("a value has no control character")
        self._value = text

    def reveal(self) -> str:
        """Return the value."""
        return self._value

    def lines(self) -> tuple[str, ...]:
        """The non-blank lines of the value, without their surrounding spaces."""
        return tuple(line.strip() for line in self._value.split(NEWLINE) if line.strip())

    def __repr__(self) -> str:
        return f"PrivateValue({MASK})"

    __str__ = __repr__

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PrivateValue):
            return NotImplemented
        return self._value == other._value

    def __hash__(self) -> int:
        return hash(self._value)

    def __reduce__(self) -> NoReturn:
        raise TypeError("a private value cannot be serialized")
