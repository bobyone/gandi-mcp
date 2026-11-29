<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 21. Mail orders on the current offer only, placed by its gateway

- Status: accepted
- Date: 2026-11-29
- Issue: #19

## Context

ADR 7 lets the software order only at a price quoted and confirmed by the user.
The two Gandi mail offers order differently:

- the **current offer** (Mailbox API) lists its products with their prices
  (`GET /mailbox/products`). A mailbox renewal (`POST
  /mailbox/mailboxes/{email}/renew`) can be checked with a dry run. Slots are
  bought with `POST /mailbox/products` (type, 1 or 12 months, quantity);
- the **legacy offer** (Email API) gives no price for its orders: slot
  purchase, mailbox renewal, renewal of all the mailboxes of a domain,
  conversion of a free mailbox. The Billing catalogue only knows the products
  of the current offer.

A mail order has no fixed path: a renewal targets the address behind a mail
reference, read just before the quote. A mailbox is created in a free slot, and
the creation itself has no dry run nor price.

## Decision

- The billable operations of the legacy offer are refused before any quote
  (`LegacyOrderUnavailableError`). The message sends the user to the Gandi
  administration. The renewal of all the mailboxes of a domain has no tool.
- Mail orders are quoted by `GandiMailQuoteProvider` (a band price per month,
  multiplied by the duration and the quantity), registered for
  `MailQuoteRequest` in the composite quote provider (ADR 18). A renewal is
  priced like a slot of the type of the mailbox, for the same duration. Both
  assumptions are unchecked: the orders stay behind a feature flag (ADR 23)
  until real Gandi answers confirm them.
- A mail order is a `MailOrder` (`BillableOperation`) placed by the gateway of
  the offer through the `MailOrderCapable` capability, implemented by the
  current offer only. Its `prepare` finds the gateway and reads what the quote
  needs (the address and the type of a mailbox). The `OrderExecutor` now calls
  `prepare` on every call, the resumed one included, before the quote; the
  domain orders do nothing in it.
- Creating a mailbox is not an order: it needs a free slot of its type and is
  refused otherwise (`NoFreeSlotError`), pointing to `mail_slot_purchase`. The
  two steps stay explicit, each with its own confirmation.
- The slot quota is left to Gandi, which refuses an order beyond it: its
  counts are not documented well enough to refuse in advance.

## Alternatives considered

- **Ordering on the legacy offer without a quote**: it breaks ADR 7, since the
  user would confirm without a price.
- **Reading the legacy prices from the Billing catalogue**: it does not list the
  products of the Email API.
- **Buying a slot inside the mailbox creation**: one confirmation fewer, but the
  slot order returns no slot identifier and the creation has no dry run. A
  failed creation would leave a paid slot unexplained.
- **A path and a body per mail order, as for the domain orders**: the path of a
  renewal holds an address that the operation knows only once prepared, and the
  two offers would each need their own order class.

## Consequences

- An account on the legacy offer renews and buys from the Gandi administration.
- When Gandi retires the Email API, nothing changes for the mail orders.
- The price re-check of the `OrderExecutor` (`PriceChangedError`) only
  guarantees that the price confirmed is the one quoted again just before the
  order. It cannot detect a renewal or a band priced otherwise by Gandi: the
  dry run of a renewal answers no amount, and a slot purchase has no dry run.
  Hence the feature flag of ADR 23.
