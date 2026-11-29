<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Manage your mailboxes

Look up and change the Gandi mail of your domains: mailboxes, mail forwards,
mailbox slots and prices. Gandi hosts mail in two **mail offers**:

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
  the account, and does not reveal the address. The same mailbox therefore has
  a different reference under each of your accounts (for example a read-only
  and a write account on the same Gandi organization): use a reference only
  with the account that listed it, and list again after switching accounts;
- the addresses are shown only on the confirmation pages and in the
  "Mailboxes" screen of the MCP App, whose results never reach the model;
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

## Change your mail from the conversation

Ask, for example, "create a mailbox in example.com", "turn on the responder of
this mailbox until Monday" or "delete this mail forward". The assistant
designates mailboxes and mail forwards by their mail reference, so list them
first. Read-only accounts refuse every change.

Whatever is personal is typed by you on a **local confirmation page** that the
assistant opens in your browser, never in the conversation: the address of a new
mailbox, its password, the aliases, the destinations of a mail forward and the
message of a responder (ADR 17). The page also names the mailbox or mail forward
concerned, which the assistant does not know (ADR 22). The page checks what you
type (for a password: 8 to 200 characters, an upper-case letter, three digits and
a special character) and asks again if something is wrong. Then tell the
assistant you have answered, and it finishes the operation.

- **mailboxes**:
  - `mail_mailbox_create` creates a mailbox of a type in a free slot of that
    type; without one, buy a slot first (current offer) or delete a mailbox;
  - `mail_mailbox_aliases_set` replaces all its aliases (an empty list removes
    them);
  - `mail_mailbox_responder_set` turns its responder on between optional dates,
    with the message you type, or off;
  - `mail_mailbox_autorenew_set` turns its automatic renewal on, every 1 or 12
    months, or off (no confirmation: the renewals are charged when they happen);
  - `mail_mailbox_password_set` changes its password;
  - `mail_mailbox_delete` deletes it with all its messages; its slot becomes
    free;
  - `mail_mailbox_purge` deletes all its messages and keeps it (legacy offer);
- **mail forwards**: `mail_forward_create`, `mail_forward_update` (replaces the
  destinations) and `mail_forward_delete`;
- **domain**: `mail_dns_validate` asks Gandi to check the mail records of the
  zone (current offer), then `mail_domain` gives the result;
  `mail_settings_set` sets the antispam and DKIM of every mailbox of the domain
  (legacy offer);
- **orders**, on the current offer only, at the price shown on the
  confirmation page (ADR 7, ADR 21). They are listed only when the feature
  flag `mail_orders` of the `[features]` section of the configuration is
  `true`: their quote is not yet checked against what Gandi charges (ADR 23);
  - `mail_mailbox_renew` renews a mailbox for 1 or 12 months, after a dry run;
  - `mail_slot_purchase` buys slots of a type, paid by the month or for 12
    months;
- **slots of the legacy offer**: `mail_slot_refund` gives back a free,
  refundable slot.

Gandi gives no price for the orders of the legacy offer: renew its mailboxes and
buy its slots from the Gandi administration.

## From the "Mailboxes" screen of the MCP App

When your client renders the MCP App, ask "open the Gandi app" and select the
**Mailboxes** tab. Everything it reads and sends stays out of the conversation:

1. Choose the **account** and the **mail domain**. The list holds the domains
   of the current offer; for a domain of the legacy offer, choose **Other
   domain (legacy offer)**, type its name and select **Show**.
2. The mail domain panel shows its offer and, for the current offer, its DNS
   validation (**Validate DNS** asks Gandi to check the records again) or, for
   the legacy offer, its **Antispam** and **DKIM** settings.
3. The **Mailboxes** table shows each address, its type, the space used, its
   expiry date, its automatic renewal and its responder:
   - **Add mailbox** creates one in a free slot of its type, with its password
     and optional aliases;
   - **Edit** changes the aliases, the responder (message and optional dates,
     in your time zone) and the automatic renewal. Only what you changed is
     sent; if a part fails, the message says what was saved;
   - **Password** changes the password; **Purge** (legacy offer) deletes the
     messages; **Delete** deletes the mailbox.
4. The **Mail forwards** panel adds, edits and deletes the mail forwards.
5. The **Mailbox slots** panel lists the slots, and **Refund** gives back a
   free, refundable slot of the legacy offer.

**Delete**, **Purge**, **Refund** and the mail settings are confirmed on the
local page of gandi-mcp, which names the address: answer there, then select
**Continue** in the App. A read-only account shows the same data without the
actions. To renew a mailbox or buy slots, use the Gandi administration.

## Keyring

The first mail reference creates a random key, `mail-reference-key`, in the
`gandi-mcp` entries of your operating system keyring. It contains no address.
If you delete it, a new key is created, and the references change.
