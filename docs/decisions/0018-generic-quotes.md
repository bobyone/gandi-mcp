<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 18. Quotes for any kind of product

- Status: accepted
- Date: 2026-11-29
- Issue: #19

## Context

Orders follow ADR 7: quote, dry run when possible, confirmation bound to the
price, price check, order. The quote was specific to domains: `QuoteRequest`
held a domain name, a process and a duration, `QuoteProvider` priced it, and
both lived in `domains/quotes/`, with `Money`. Mail products (mailbox slots,
mailbox renewals, issue #19) are ordered the same way but are priced elsewhere.

## Decision

- A root notion `quotes/` holds what does not depend on the product: `Money`,
  `Quote`, the abstract `QuoteRequest` (its `paying_organization`), the generic
  `QuoteProvider[R: QuoteRequest]` strategy and the quote exceptions
  (`QuoteError`, `NoPriceForDurationError`, `AmbiguousPriceError`,
  `QuoteUnavailableError`, `UnsupportedQuoteRequestError`, `InvalidMoneyError`).
- Each kind of product specializes `QuoteRequest`: `DomainQuoteRequest` (domain,
  process, duration) in `domains/quotes/`, priced by `GandiDomainQuoteProvider`
  (formerly `GandiQuoteProvider`); `NotAvailableError` stays with the domains.
- `CompositeQuoteProvider` (`quotes/composite/`) prices any request with the
  provider registered for its kind, in the container; the `OrderExecutor`
  receives it and stays unchanged otherwise.

## Alternatives considered

- **A second order executor for mail**: it would duplicate the order rules of
  ADR 7, which must stay identical for every product.
- **One provider knowing every product**: it would grow with every Gandi API and
  mix their pricing rules.

## Consequences

- No change of behaviour for the domains.
- A new kind of product adds a request type, its provider and one line of the
  container.
