<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 23. Mail orders behind a feature flag until their price is checked

- Status: accepted
- Date: 2026-11-29
- Issue: #19
- Extends: [ADR 7](0007-billable-operations.md), [ADR 21](0021-mail-orders-current-offer-only.md)

## Context

ADR 21 quotes the mail orders from `GET /mailbox/products`, on two assumptions
that the Gandi reference does not settle:

- a band price is per month, the 12-month band included;
- renewing a mailbox costs the price of a slot of its type, for the same
  duration.

Nothing compares the quote with what Gandi charges: the renewal dry run answers
only `status` and `errors`, the slot purchase has no dry run, and the price
re-check of the `OrderExecutor` compares two quotes of the same provider. A wrong
assumption would let the user confirm one amount and be charged another.

## Decision

- The configuration gains a `[features]` section of feature flags: booleans,
  off by default, read by the entry point and injected like any other key.
- `features.mail_orders` registers `mail_mailbox_renew` and
  `mail_slot_purchase`. Off, the tools are not listed; the rest of the mail
  changes stay available.
- The flag is turned on by default, or removed, once a real
  `GET /mailbox/products` answer and a real order confirm both assumptions,
  the answer being kept, made anonymous, as a test fixture.

## Alternatives considered

- **Merging the orders enabled**: it exposes users to a price that may differ
  from the charge, against ADR 7.
- **Keeping them on a long-lived branch**: against the branching rules, and the
  code would drift from the main branch.
- **A flag per tool**: both tools share the same unchecked quote.

## Consequences

- Without the flag, a mailbox slot is bought and a mailbox renewed from the
  Gandi administration.
- The guarantee on mail orders states what is enforced: the price confirmed is
  the one quoted again just before the order, not a price checked against
  Gandi.
