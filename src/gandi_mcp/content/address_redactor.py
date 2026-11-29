# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Filter hiding every email address in what reaches the model (ADR 20)."""

import string

from gandi_mcp.content.disclosure import Disclosure
from gandi_mcp.content.result_filter import ResultFilter
from gandi_mcp.gandi.gandi_response import JsonValue

HIDDEN_ADDRESS = "[address hidden]"
LOCAL = frozenset(string.ascii_letters + string.digits + "!#$%&'*+/=?^_`{|}~.-")
DOMAIN = frozenset(string.ascii_letters + string.digits + ".-")


def hide_addresses(text: str) -> str:
    """``text`` with each ``local@domain.tld`` replaced by ``[address hidden]``.

    The text is scanned once around each ``@`` (no regular expression), so that a
    long text is handled in linear time. An internationalized domain written in
    Unicode is cut at its first non-ASCII character: its ASCII part is hidden.
    """
    if "@" not in text:
        return text
    parts: list[str] = []
    done = 0
    position = text.find("@")
    while position != -1:
        start = position
        while start > done and text[start - 1] in LOCAL:
            start -= 1
        end = position + 1
        while end < len(text) and text[end] in DOMAIN:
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
