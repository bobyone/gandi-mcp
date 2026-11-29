# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Paths of the Gandi Mailbox API (current mail offer) used by gandi-mcp."""

DOMAINS = ("mailbox", "domains")
MAILBOXES = ("mailbox", "mailboxes")
FORWARDS = ("mailbox", "forwards")
SLOTS = ("mailbox", "slots")
PRODUCTS = ("mailbox", "products")
QUOTAS = ("mailbox", "quotas")
MAX_PER_PAGE = 100
MAX_PAGES = 20
"""Lists read in full (domains, slots) stop after this many pages."""


def domain(name: str) -> tuple[str, ...]:
    """``mailbox/domains/{domain}``."""
    return (*DOMAINS, name)


def mailbox(address: str) -> tuple[str, ...]:
    """``mailbox/mailboxes/{email}``; the client encodes the ``@`` of the segment."""
    return (*MAILBOXES, address)


def renewal(address: str) -> tuple[str, ...]:
    """``mailbox/mailboxes/{email}/renew``."""
    return (*mailbox(address), "renew")


def forward(source: str) -> tuple[str, ...]:
    """``mailbox/forwards/{source}``, ``source`` being the full address."""
    return (*FORWARDS, source)


def validation(name: str) -> tuple[str, ...]:
    """``mailbox/domains/{domain}/validate``."""
    return (*domain(name), "validate")
