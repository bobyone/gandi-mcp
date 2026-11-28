# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""A private input holding a list, one item per line, such as email addresses."""

from dataclasses import dataclass

from gandi_mcp.confirmation.private.private_input import PrivateInput


@dataclass(frozen=True, kw_only=True)
class PrivateListInput(PrivateInput):
    """A list typed one item per line; read it with ``PrivateValue.lines()``."""

    @property
    def multiline(self) -> bool:
        return True
