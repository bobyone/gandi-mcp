# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a count of slots."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SlotCount:
    """How many slots an organization holds, uses and may still use."""

    total: int | None = None
    used: int | None = None
    available: int | None = None
