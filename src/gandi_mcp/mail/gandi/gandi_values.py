# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Reading untrusted Gandi mail data: a value of the wrong type is unknown (``None``)."""

import logging
from collections.abc import Callable
from decimal import Decimal, InvalidOperation

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.exceptions import InvalidAddressError
from gandi_mcp.quotes.exceptions import InvalidMoneyError
from gandi_mcp.quotes.money import Money

type Wire = dict[str, JsonValue]

logger = logging.getLogger(__name__)


def mapping(value: JsonValue) -> Wire:
    """An object, or an empty one."""
    return value if isinstance(value, dict) else {}


def items(value: JsonValue) -> list[Wire]:
    """The objects of a list, or none."""
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def text(value: JsonValue) -> str | None:
    """A text, or ``None``."""
    return value if isinstance(value, str) else None


def texts(value: JsonValue) -> tuple[str, ...]:
    """The texts of a list; a single text gives a list of one, split on commas."""
    if isinstance(value, str):
        return tuple(part.strip() for part in value.split(",") if part.strip())
    if isinstance(value, list):
        return tuple(item for item in value if isinstance(item, str))
    return ()


def integer(value: JsonValue) -> int | None:
    """An integer (not a boolean), or ``None``."""
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def boolean(value: JsonValue) -> bool | None:
    """A boolean, or ``None``."""
    return value if isinstance(value, bool) else None


def money(amount: JsonValue, currency: JsonValue) -> Money | None:
    """An amount in a currency, or ``None`` when either is missing or invalid."""
    if isinstance(amount, bool) or not isinstance(amount, int | float | str):
        return None
    if not isinstance(currency, str):
        return None
    try:
        return Money(Decimal(str(amount)), currency)
    except (InvalidOperation, InvalidMoneyError):
        return None


def address(value: JsonValue, domain: DomainName | None = None) -> Address | None:
    """An address; a bare local part is completed with ``domain`` when given."""
    raw = text(value)
    if raw is None:
        return None
    try:
        if "@" not in raw and domain is not None:
            return Address(raw, domain)
        return Address.parse(raw)
    except InvalidAddressError:
        return None


def parsed[T](wires: list[Wire], parse: Callable[[Wire], T | None], what: str) -> tuple[T, ...]:
    """Parse each item, skipping (and counting in the log) those Gandi described badly."""
    found = [parse(wire) for wire in wires]
    kept = tuple(item for item in found if item is not None)
    if len(kept) != len(found):
        logger.warning("%d %s skipped: unexpected data from Gandi", len(found) - len(kept), what)
    return kept
