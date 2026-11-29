<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Manage your mailboxes

Look up the Gandi mail of your domains: mailboxes, mail forwards, mailbox
slots and prices. Gandi hosts mail in two **mail offers**:

- the **current offer**, reached through the Gandi Mailbox API. It covers new
  subscriptions and domains registered elsewhere;
- the **legacy offer**, reached through the deprecated Email API. It covers
  older mailboxes that Gandi has not migrated yet.

gandi-mcp detects the offer of each domain and uses the same tools for both
(ADR 19).

## What the assistant never sees

The addresses of your mailboxes, their aliases, the sources and destinations of
your mail forwards and the messages of your responders are personal data. They
are never sent to the AI model (ADR 20):

- the model sees a **mail reference** instead of each address (`mbx-...` for a
  mailbox, `fwd-...` for a mail forward). A reference is stable and specific to
  the account, and does not reveal the address;
- the addresses are shown only in the MCP App ("Mailboxes" screen, coming with
  issue #19), whose results never reach the model;
- addresses quoted by Gandi in an error message are hidden too.

So, in the conversation, ask "list the mailboxes of example.com" rather than
"show the mailbox of ada@example.com": the assistant cannot tell which reference
is Ada's.

## From the conversation

Ask your assistant, for example "which mail offer does example.com use", "how
many mailboxes does example.com have" or "how much does a mailbox cost". It uses
the `mail_*` tools (see the `gandi-mcp-manage-mail` skill):

- **domains**:
  - `mail_domains` lists the mail domains of the current offer, with their free
    mailbox slots. The legacy offer cannot list its domains, so name such a
    domain to the assistant;
  - `mail_domain` gives the offer of a domain, with either its DNS validation
    (current offer: whether the MX, SPF, DKIM and verification records are
    published, and which ones are expected) or its antispam and DKIM settings
    (legacy offer);
- **mailboxes**:
  - `mail_mailboxes` lists them page by page: type, size, space used, expiry,
    automatic renewal;
  - `mail_mailbox` shows one by its mail reference, with its number of aliases
    and whether its responder is on, with its dates;
- **mail forwards**: `mail_forwards` lists them with their number of
  destinations;
- **slots and prices**:
  - `mail_slots` lists the mailbox slots the domain can use: the domain's own
    on the legacy offer, the organization's on the current offer;
  - `mail_products` gives the prices of the mailbox types, per month, taxes
    excluded and included (current offer);
  - `mail_slot_quota` shows how many slots of each type your organization holds
    and may still hold (current offer).

Each tool takes an optional `account`; without it, the default account is used.

## Keyring

The first mail reference creates a random key, `mail-reference-key`, in the
`gandi-mcp` entries of your operating system keyring. It contains no address.
If you delete it, a new key is created, and the references change.
