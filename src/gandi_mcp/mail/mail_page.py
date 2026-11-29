# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a page of a mail list."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MailPage[T]:
    """The items of a page and the total number of items, when Gandi gives it.

    ``fetched`` is the number of items Gandi returned on this page, before those of
    another domain or described badly were dropped: it tells whether another page
    may follow. ``None`` means as many as ``items``.
    """

    items: tuple[T, ...]
    total: int | None = None
    fetched: int | None = None

    @property
    def returned(self) -> int:
        """The number of items Gandi returned on this page, kept or not."""
        return len(self.items) if self.fetched is None else self.fetched
