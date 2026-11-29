# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a page of a mail list."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MailPage[T]:
    """The items of a page and the total number of items, when Gandi gives it."""

    items: tuple[T, ...]
    total: int | None = None
