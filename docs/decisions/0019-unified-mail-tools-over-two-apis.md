<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 19. One set of mail tools over the two Gandi mail APIs

- Status: accepted
- Date: 2026-11-29
- Issue: #19
- Supersedes, for the mail only: [ADR 8](0008-endpoint-catalogue.md) (one tool per endpoint)

## Context

Gandi hosts mail in two generations, called **mail offers** in this project.
The **legacy offer** is reached through the Email API (`/v5/email`, deprecated),
the **current offer** through the Mailbox API (`/v5/mailbox`). The mailboxes of
a domain belong to one offer only. The Email API answers "you can't manage the
mailboxes v4 of this domain with this API" for a domain of the current offer.

The two APIs differ:

- the Email API puts every resource under the domain and designates a mailbox by
  a UUID;
- the Mailbox API designates a mailbox by its address and lists mail forwards and
  slots for the whole organization;
- each API offers operations the other lacks: purge, refund and mail settings for
  the legacy offer; domain list, products and quotas for the current offer;
- the Email API cannot list the mail domains of an account. The Domain API does
  not tell which domains have mail either: its `services` field does not list
  the mail of a domain of the current offer.

ADR 8 gives one tool per Gandi endpoint. Applied here, it would mean about 38
mail tools, with the model having to know the offer of each domain. Each tool
would also have to hide the addresses in raw Gandi data, where they appear in
paths, keys and texts (ADR 20).

## Decision

- One business core for both offers (`mail/`).
  - Core entities: `Mailbox`, `MailForward`, `MailboxSlot`, `MailDomain`,
    `SlotQuota` and `MailboxProduct`.
  - `MailGateway` is the adapter of one offer, for what both offers provide.
    `LegacyMailGateway` and `CurrentMailGateway` implement it.
  - What only one offer provides is a separate capability interface, such as
    `MailDomainListCapable`, `ProductCatalogCapable` or `SlotQuotaCapable`,
    implemented by that offer's gateway only.
- `GandiMailOfferResolver` detects the offer of a domain (algorithm A):
  - `email/offers/{domain}` active with a version 1 to 3 is the legacy offer; a
    later version is the current one;
  - otherwise, a domain known to `mailbox/domains/{domain}` is of the current
    offer (also for domains registered elsewhere);
  - otherwise the domain has no Gandi mail (`MailDomainNotFoundError`).
  
  The offer is kept for the life of the process.
- `MailGatewaySelector` gives the gateway of the offer of a domain, or one of
  its capabilities. It raises `OfferOperationUnavailableError` when the offer
  lacks that capability. A call refused as unknown or not manageable detects the
  offer again, once, and is made again only if the offer changed.
- The mail tools are unified, `mail_*`, whatever the offer: the model never
  chooses an API. Offer-specific tools say so in their description and refuse
  the other offer with an explanation.
- `mail_domains` lists the domains of the current offer only. A domain of the
  legacy offer is read by its name (`mail_domain`), which the documentation and
  the skill say.
- The reads are `MailRead` operations run by the `OperationExecutor`, with the
  usual account rules; their results are rendered by a view (ADR 20).

## Alternatives considered

- **One tool per endpoint and API (ADR 8)**: exact and simple, but twice as many
  tools, the offer left to the model, and the addresses hidden in raw JSON only.
- **A single interface raising "not implemented"**: shorter, but the missing
  operations would only show at run time, not in the types.
- **Listing the legacy mail domains through the Domain API, then the Email API for
  each domain**: one call per domain of the account, too many for a large
  account.

## Consequences

- The model sees one mail vocabulary; the offer is a field of the results.
- When Gandi retires the Email API, `LegacyMailGateway` and its capabilities go
  away; the tools stay.
- A domain migrated between offers during the session is handled by the second
  detection.
