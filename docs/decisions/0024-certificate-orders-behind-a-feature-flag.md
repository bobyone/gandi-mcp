<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 24. Certificate orders priced by the Billing catalogue, behind a feature flag

- Status: accepted
- Date: 2026-11-29
- Issue: #19
- Extends: [ADR 7](0007-billable-operations.md), [ADR 18](0018-generic-quotes.md), [ADR 23](0023-mail-orders-behind-a-feature-flag.md)

## Context

ADR 7 lets the software order only at a price quoted and confirmed by the user.
The Gandi Certificate API gives no price: its packages list the provider, the
number of names, the wildcard and the warranty only. The Billing API prices
products with `GET /billing/price/{type}`, whose types include `issued-cert`.
It requires a product `name` and `processes`, but documents neither the product
names nor the process values nor the duration unit for certificates.

Gandi also documents that every certificate is valid one year, whatever the
`duration` sent. The orders and renewals accept a dry run that answers only
`status` and `errors`, with no amount.

## Decision

- `CertificateQuoteRequest(package, process, paying_organization, years=1)`
  is priced by `GandiCertificateQuoteProvider`, registered in the composite quote
  provider.
  - It reads `billing/price/issued-cert` with the package name as product name
    and `create` or `renew` as process.
  - It takes the band covering one year, given in years or months. Its price is
    per unit of duration, as everywhere at Gandi: it is multiplied by the units of
    that year (1 year, or 12 months).
  - Several prices for the duration, or none, refuse the quote.
- `CertificateOrder` and `CertificateRenewal` are `BillableOperation`s placed by
  the `OrderExecutor`, with a dry run.
  - The order reads the package and the names of the CSR (DCV parameters) to
    check the number of names and the wildcard, and lists the names in its
    confirmation.
  - The renewal reads the certificate: it must be renewable, and its package
    names the product.
- The orders are for one year: multi-year is out of scope.
- `features.certificate_orders` (boolean, off by default) registers
  `certificate_order` and `certificate_renew`. Off, they are not listed.
- The flag is turned on by default, or removed, once real answers confirm both
  points: a Billing answer for a package, and a real order whose charge matches
  the confirmed price. That Billing answer is then kept, made anonymous, as a
  test fixture.
- The certificate update (reissue) is not priced: the reference does not say
  that Gandi charges it. It is a confirmed change with a dry run. The manual
  tests check whether Gandi charges it.

## Alternatives considered

- **Refusing every certificate order**: safe, but leaves the path untested until
  the Billing answer is known.
- **Ordering without a quote**: against ADR 7.
- **One flag for all the orders** (mail and certificates): the two prices are
  checked separately, by different real orders.

## Consequences

- Without the flag, certificates are ordered and renewed from the Gandi
  administration; the reads, changes and revocation stay available.
- What is enforced, as for the mail orders, is that the confirmed price is the
  one quoted again just before the order. Nothing checks it against what Gandi
  charges.
