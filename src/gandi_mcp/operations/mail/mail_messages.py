# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Descriptions and field labels of the confirmed mail operations.

The descriptions name the target address: they are only shown on the local page,
outside the model (ADR 22).
"""

from gandi_mcp.i18n.message import N_, ngettext

# Field labels of the values typed on the confirmation page (ADR 11, ADR 17).
LOCAL_PART = N_("Address of the mailbox, the part before the @")
MAILBOX_PASSWORD = N_("Mailbox password")
ALIASES = N_("Aliases, one per line, the part before the @")
RESPONDER_MESSAGE = N_("Message of the responder")
FORWARD_SOURCE = N_("Address to forward, the part before the @")
FORWARD_DESTINATIONS = N_("Destination addresses, one per line")

# Problems with the typed values, shown so that the user types them again.
INVALID_LOCAL_PART = N_("This is not a valid address part: use letters, digits, dots or dashes.")
INVALID_ALIAS = N_("An alias is not a valid address part: check each line.")
INVALID_DESTINATION = N_("A destination is not a valid email address: check each line.")
NO_DESTINATION = N_("Give at least one destination address.")
TOO_MANY_ITEMS = N_("There are too many lines: {max} at most.")

# Descriptions of the confirmations.
CREATE_MAILBOX = N_(
    "create a {mailbox_type} mailbox in the domain {domain}, with the address and the "
    "password typed below"
)
CHANGE_ALIASES = ngettext(
    "replace the {count} alias of the mailbox {address} with the list typed below",
    "replace the {count} aliases of the mailbox {address} with the list typed below",
)
CHANGE_RESPONDER = N_(
    "turn on the responder of the mailbox {address}, with the message typed below"
)
CHANGE_PASSWORD = N_("change the password of the mailbox {address}")
DELETE_MAILBOX = N_(
    "delete the mailbox {address} and all its messages, for good; its slot becomes free"
)
PURGE_MAILBOX = N_("delete all the messages of the mailbox {address}, for good; it is kept")
RENEW_MAILBOX_MONTH = N_("renew the mailbox {address} for one month, for {price}")
RENEW_MAILBOX_YEAR = N_("renew the mailbox {address} for 12 months, for {price}")
PURCHASE_SLOTS_MONTH = ngettext(
    "buy {count} {mailbox_type} mailbox slot paid by the month, for {price}",
    "buy {count} {mailbox_type} mailbox slots paid by the month, for {price}",
)
PURCHASE_SLOTS_YEAR = ngettext(
    "buy {count} {mailbox_type} mailbox slot paid for 12 months, for {price}",
    "buy {count} {mailbox_type} mailbox slots paid for 12 months, for {price}",
)
CREATE_FORWARD = N_("create a mail forward in the domain {domain}, as typed below")
CHANGE_FORWARD = N_(
    "replace the destinations of the mail forward {address} with the list typed below"
)
DELETE_FORWARD = N_("delete the mail forward {address}")
REFUND_SLOT = N_("give back the free slot {slot} of the domain {domain} for a refund")
CHANGE_SETTINGS = N_(
    "set the antispam to {antispam} and DKIM to {dkim} for every mailbox of the domain {domain}"
)
