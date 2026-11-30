# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""How a customer email change applies to domain owners."""

from enum import StrEnum


class EmailPropagation(StrEnum):
    NEVER = "never"
    MATCH = "match"
    ALWAYS = "always"
