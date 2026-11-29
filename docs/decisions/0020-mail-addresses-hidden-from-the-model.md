<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 20. Mail addresses never reach the model: mail references

- Status: accepted
- Date: 2026-11-29
- Issue: #19

## Context

Mail data are personal data of the users of the mailboxes and of their
correspondents:

- the addresses of the mailboxes and of their aliases;
- the sources and destinations of the mail forwards, destinations being
  possibly third parties;
- the message of a responder.

The maintainer decided that none of them is sent to the LLM provider: only the
MCP App shows them, as its results never reach the model (ADR 12). They remain
declared in the records of processing. Yet the model must still be able to act on
a mailbox in pure MCP, and the MCP App must show the addresses.

## Decision

- **Mail reference.** The model designates a mailbox or a mail forward by a mail
  reference: `mbx-` or `fwd-` followed by 26 base32 characters, which are 16
  bytes of HMAC-SHA-256.
  - The HMAC is computed over the kind, the stable identity of the account (its
    reference fingerprint) and the case-folded address.
  - Its key is 32 random bytes, kept in the OS keyring under
    `mail-reference-key`, created on first use and read once per process.
  - A reference is stable from one session to the next. It cannot be linked to
    an address without the key, and it has no meaning for another account.
  
  `HmacMailReferenceCodec` implements `MailReferenceCodec`.
  `MailReferenceResolver` finds the address of a reference by listing the
  domain, encoding each address and keeping the result for the process; an
  unknown reference lists the domain again once.
- **Views.** `MailModelView` renders the entities with an allow-list of fields:
  - the reference, the domain, the offer, the type, the size and space used, the
    expiry, the automatic renewal and the antispam;
  - counts for the aliases and the forward destinations;
  - whether the responder is on, with its dates, never its message.
  
  `MailAppView` adds the addresses, the aliases, the destinations and the
  message, for the app-only tools only.
- **Safety net.** Two filters hide any address the views did not know about:
  - `AddressRedactor`, a `ResultFilter` placed first in the chain of the mail
    model tools, replaces any address found in a key or a text with
    `[address hidden]`;
  - the `ErrorPresenter` does the same in the Gandi error details of every tool.
  
  Both scan linearly around each `@`, without regular expression.
- **No address parameter.** The mail model tools take no address parameter. The
  App-only tools (`app_mail_*`) return the full data, and are refused unless the
  client negotiated the MCP Apps extension.
- **Entering addresses.** Writes that need an address or a message (pull
  request 3 of #19) get it outside the model: from the App, or typed on the
  confirmation page (private inputs, ADR 17).

## Alternatives considered

- **Session-only random references**: no key to keep, but the references of a
  resumed conversation would no longer work.
- **Gandi identifiers (UUIDs)**: only the legacy offer has them; the current
  offer designates mailboxes by address.
- **A result filter only, as for the domain contacts (ADR 10)**: simpler, but the
  Mailbox API carries addresses in many places, and one missed key would leak.
- **Masked addresses (`a***@example.com`)**: still personal data, and
  ambiguous between similar addresses.

## Consequences

- Without the App, the user cannot point the model to "the mailbox of Ada": the
  model sees references, and the confirmation page shows the address to the
  user. The "Mailboxes" screen of the App is the normal path.
- Resolving a reference lists the mailboxes or forwards of the domain, at most
  50 pages of 100. It is kept in memory for the process.
- Uninstalling removes the `mail-reference-key` entry with the other keyring
  entries.
- The addresses in Gandi error details are hidden for every tool, not only mail
  tools.
