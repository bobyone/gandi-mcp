# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""A private input holding a text of several lines, such as a message."""

from dataclasses import dataclass

from gandi_mcp.confirmation.private.private_input import PrivateInput


@dataclass(frozen=True, kw_only=True)
class PrivateLongTextInput(PrivateInput):
    """A text of several lines, typed in a text area."""

    @property
    def multiline(self) -> bool:
        return True
