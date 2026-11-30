# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Apply the free-text policy to template metadata while keeping references usable."""

from gandi_mcp.content.disclosure import Disclosure
from gandi_mcp.content.result_filter import ResultFilter
from gandi_mcp.gandi.gandi_response import JsonValue


class TemplateMetadataFilter(ResultFilter):
    """Filter the only free text in an allowlisted template tool result."""

    def __init__(self, text_filter: ResultFilter) -> None:
        self._text_filter = text_filter

    def filter(self, data: JsonValue, disclosure: Disclosure) -> JsonValue:
        if isinstance(data, list):
            return [self.filter(item, disclosure) for item in data]
        if isinstance(data, dict) and "name" in data:
            return {**data, "name": self._text_filter.filter(data["name"], disclosure)}
        return data
