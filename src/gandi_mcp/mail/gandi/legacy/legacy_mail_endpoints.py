# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Paths of the Gandi Email API (legacy mail offer) used by gandi-mcp."""

LEGACY_VERSIONS = frozenset({1, 2, 3})
"""Offer versions of the legacy offer; version 4 is the current offer."""


def offer(domain: str) -> tuple[str, ...]:
    """``email/offers/{domain}``: the offer of a domain and its mail settings."""
    return ("email", "offers", domain)


def mailboxes(domain: str) -> tuple[str, ...]:
    """``email/mailboxes/{domain}``."""
    return ("email", "mailboxes", domain)


def mailbox(domain: str, mailbox_id: str) -> tuple[str, ...]:
    """``email/mailboxes/{domain}/{mailbox_id}``."""
    return ("email", "mailboxes", domain, mailbox_id)


def forwards(domain: str) -> tuple[str, ...]:
    """``email/forwards/{domain}``."""
    return ("email", "forwards", domain)


def slots(domain: str) -> tuple[str, ...]:
    """``email/slots/{domain}``."""
    return ("email", "slots", domain)


def mailbox_contents(domain: str, mailbox_id: str) -> tuple[str, ...]:
    """``email/mailboxes/{domain}/{mailbox_id}/contents``: purge of a mailbox."""
    return (*mailbox(domain, mailbox_id), "contents")


def forward(domain: str, source: str) -> tuple[str, ...]:
    """``email/forwards/{domain}/{source}``, ``source`` being the local part."""
    return (*forwards(domain), source)


def slot(domain: str, slot_id: str) -> tuple[str, ...]:
    """``email/slots/{domain}/{slot_id}``."""
    return (*slots(domain), slot_id)
