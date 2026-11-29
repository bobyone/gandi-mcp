# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of the presentation of mail entities (template method)."""

from abc import ABC, abstractmethod

from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.mail_domain import MailDomain
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.mailbox_product import MailboxProduct
from gandi_mcp.mail.mailbox_slot import MailboxSlot
from gandi_mcp.mail.slot_count import SlotCount
from gandi_mcp.mail.slot_quota import SlotQuota
from gandi_mcp.quotes.money import Money

type Fields = dict[str, JsonValue]


def known(fields: Fields) -> Fields:
    """The fields whose value is known (not ``None``)."""
    return {key: value for key, value in fields.items() if value is not None}


def amount(money: Money | None) -> JsonValue:
    """An amount and its currency, the amount as text to keep its precision."""
    if money is None:
        return None
    return {"amount": str(money.amount), "currency": money.currency}


def count(value: SlotCount) -> JsonValue:
    """A count of slots."""
    return known({"total": value.total, "used": value.used, "available": value.available})


class MailView(ABC):
    """Turn mail entities into the data of a tool result.

    What holds no personal data (domains, slots, products, quotas) is shown the
    same way to the model and to the App; mailboxes and mail forwards are not.
    """

    @abstractmethod
    def mailbox(self, mailbox: Mailbox, reference: MailReference) -> JsonValue:
        """A mailbox and its mail reference."""

    @abstractmethod
    def forward(self, forward: MailForward, reference: MailReference) -> JsonValue:
        """A mail forward and its mail reference."""

    def mailbox_fields(self, mailbox: Mailbox, reference: MailReference) -> Fields:
        """What every view shows of a mailbox: nothing personal."""
        responder = mailbox.responder
        return known(
            {
                "reference": reference.value,
                "domain": mailbox.address.domain.unicode,
                "offer": mailbox.offer.value,
                "mailbox_type": mailbox.mailbox_type,
                "quota": mailbox.quota,
                "quota_used": mailbox.quota_used,
                "expires_at": mailbox.expires_at,
                "autorenew": mailbox.autorenew,
                "alias_count": mailbox.alias_count,
                "responder": (
                    known(
                        {
                            "active": responder.active,
                            "starts_at": responder.starts_at,
                            "ends_at": responder.ends_at,
                        }
                    )
                    if responder is not None
                    else None
                ),
                "antispam": mailbox.antispam,
                "issues": list(mailbox.issues) or None,
            }
        )

    def domain(self, domain: MailDomain) -> JsonValue:
        """A mail domain, with its DNS state or mail settings when read."""
        dns, settings = domain.dns, domain.settings
        return known(
            {
                "domain": domain.name.unicode,
                "offer": domain.offer.value,
                "free_slots": domain.free_slots,
                "dns_validation": (
                    known(
                        {
                            "mx": dns.mx,
                            "spf": dns.spf,
                            "dkim": dns.dkim,
                            "txt": dns.txt,
                            "last_validation": dns.last_validation,
                            "expected_records": {key: list(values) for key, values in dns.expected}
                            or None,
                        }
                    )
                    if dns is not None
                    else None
                ),
                "mail_settings": (
                    known(
                        {
                            "antispam": settings.antispam,
                            "dkim": settings.dkim,
                            "offer_version": settings.version,
                        }
                    )
                    if settings is not None
                    else None
                ),
            }
        )

    def slot(self, slot: MailboxSlot) -> JsonValue:
        """A mailbox slot."""
        return known(
            {
                "slot_id": slot.slot_id,
                "mailbox_type": slot.mailbox_type,
                "state": slot.state,
                "expires_at": slot.expires_at,
                "refundable": slot.refundable,
                "refund": amount(slot.refund),
            }
        )

    def product(self, product: MailboxProduct) -> JsonValue:
        """A mailbox type with its prices per unit of duration."""
        return known(
            {
                "mailbox_type": product.mailbox_type,
                "label": product.label,
                "prices": [
                    {
                        "duration_unit": price.duration_unit,
                        "min_duration": price.min_duration,
                        "max_duration": price.max_duration,
                        "price_before_taxes": amount(price.price_before_taxes),
                        "price_after_taxes": amount(price.price_after_taxes),
                    }
                    for price in product.prices
                ],
            }
        )

    def quota(self, quota: SlotQuota) -> JsonValue:
        """The slot quota of a mailbox type."""
        return known(
            {
                "mailbox_type": quota.mailbox_type,
                "label": quota.label,
                "size": quota.size,
                "monthly": count(quota.monthly),
                "annually": count(quota.annually),
            }
        )
