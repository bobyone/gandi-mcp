# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Filter hiding every email address in what reaches the model (ADR 20)."""

import string
import unicodedata

from gandi_mcp.content.disclosure import Disclosure
from gandi_mcp.content.result_filter import ResultFilter
from gandi_mcp.gandi.gandi_response import JsonValue

HIDDEN_ADDRESS = "[address hidden]"
LOCAL = frozenset(string.ascii_letters + string.digits + "!#$%&'*+/=?^_`{|}~.-")
DOMAIN = frozenset(string.ascii_letters + string.digits + ".-")
UNICODE_PARTS = ("L", "M", "N")
"""Categories of the non-ASCII characters of an internationalized address: letters,
marks and digits."""


def _is_unicode_part(char: str) -> bool:
    return not char.isascii() and unicodedata.category(char)[0] in UNICODE_PARTS


def hide_addresses(text: str) -> str:
    """``text`` with each ``local@domain.tld`` replaced by ``[address hidden]``.

    The text is scanned once around each ``@`` (no regular expression), so that a
    long text is handled in linear time. The letters, marks and digits of any script
    count as part of an address, so that an internationalized address written in
    Unicode (``jéan@exämple.com``) is hidden whole.
    """
    if "@" not in text:
        return text
    parts: list[str] = []
    done = 0
    position = text.find("@")
    while position != -1:
        start = position
        while start > done and (text[start - 1] in LOCAL or _is_unicode_part(text[start - 1])):
            start -= 1
        end = position + 1
        while end < len(text) and (text[end] in DOMAIN or _is_unicode_part(text[end])):
            end += 1
        domain = text[position + 1 : end].rstrip(".-")
        end = position + 1 + len(domain)
        if start < position and "." in domain.strip("."):
            parts.append(text[done:start])
            parts.append(HIDDEN_ADDRESS)
            done = end
        position = text.find("@", max(end, position + 1))
    parts.append(text[done:])
    return "".join(parts)


class AddressRedactor(ResultFilter):
    """Hide the addresses found in any key or text, at any depth.

    The mail views already leave the addresses out of the model results; this filter
    is the safety net for what a view does not know about, such as a Gandi text
    quoting an address. It has no opt-in: the model never receives an address of a
    mail result.
    """

    def filter(self, data: JsonValue, disclosure: Disclosure) -> JsonValue:
        if isinstance(data, list):
            return [self.filter(item, disclosure) for item in data]
        if isinstance(data, dict):
            return {
                hide_addresses(key): self.filter(item, disclosure) for key, item in data.items()
            }
        if isinstance(data, str):
            return hide_addresses(data)
        return data
