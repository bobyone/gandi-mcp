# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""A private input of one line, such as an email address."""

from dataclasses import dataclass

from gandi_mcp.confirmation.private.private_input import PrivateInput


@dataclass(frozen=True, kw_only=True)
class PrivateTextInput(PrivateInput):
    """One line of text, typed in a text field."""

    @property
    def multiline(self) -> bool:
        return False
