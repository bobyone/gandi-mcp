# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Reading the mail values typed with a confirmation: addresses, aliases, destinations."""

from collections.abc import Mapping, Sequence

from gandi_mcp.confirmation.private.private_input import MAX_PRIVATE_LENGTH
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.exceptions import InvalidAddressError
from gandi_mcp.operations.mail import mail_messages as messages

MAX_ITEMS = 100
"""Most aliases or destinations typed at once."""
ALIASES_LENGTH = MAX_ITEMS * 65
"""Longest list of aliases typed: ``MAX_ITEMS`` local parts and their line ends."""
DESTINATIONS_LENGTH = MAX_PRIVATE_LENGTH
"""Longest list of destinations typed, the longest private input."""
WILDCARD = "*"


def local_part_problems(text: str, domain: DomainName) -> list[LocalizedText]:
    """What is wrong with a local part of the domain, nothing when it is valid."""
    try:
        Address(text.strip(), domain)
    except InvalidAddressError:
        return [LocalizedText(messages.INVALID_LOCAL_PART)]
    return []


def alias_problems(aliases: Sequence[str], domain: DomainName) -> list[LocalizedText]:
    """What is wrong with aliases: local parts, a ``*`` wildcard accepted."""
    if len(aliases) > MAX_ITEMS:
        return [LocalizedText(messages.TOO_MANY_ITEMS, {"max": MAX_ITEMS})]
    for alias in aliases:
        try:
            Address(alias.replace(WILDCARD, "x"), domain)
        except InvalidAddressError:
            return [LocalizedText(messages.INVALID_ALIAS)]
    return []


def destination_problems(destinations: Sequence[str]) -> list[LocalizedText]:
    """What is wrong with forward destinations: one to ``MAX_ITEMS`` addresses."""
    if not destinations:
        return [LocalizedText(messages.NO_DESTINATION)]
    if len(destinations) > MAX_ITEMS:
        return [LocalizedText(messages.TOO_MANY_ITEMS, {"max": MAX_ITEMS})]
    for destination in destinations:
        try:
            Address.parse(destination)
        except InvalidAddressError:
            return [LocalizedText(messages.INVALID_DESTINATION)]
    return []


def lines(values: Mapping[str, PrivateValue], key: str) -> tuple[str, ...]:
    """The non-blank lines typed for ``key``, none when it was left empty."""
    value = values.get(key)
    return value.lines() if value is not None else ()


def typed(values: Mapping[str, PrivateValue], key: str) -> str:
    """The text typed for ``key``, without surrounding spaces; empty when absent."""
    value = values.get(key)
    return value.reveal().strip() if value is not None else ""
