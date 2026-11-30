<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Privacy policy (draft)

> Draft to be validated by a legal professional; not legal advice. Version
> 1.2, 2026-11-30. **The [French version](privacy-policy.fr.md) is
> authoritative**; this English text and the other languages are
> translations. It will be made accessible from the MCP App UI.
>
> There are no terms of use: use of the software is governed by its license,
> `GPL-2.0-or-later`.

## Who processes your data

`gandi-mcp` is free software that runs on your own computer. Its authors do
not collect, receive or store any of your data. When you use it, you (or your
organization) remain responsible for the data you process with it.

## What the software processes

- **Your Gandi Personal Access Tokens**: stored in your operating system
  keyring, sent only to the Gandi API, never shown to the AI model. You enter
  them in the app or on a temporary page of your own computer, never in the
  conversation.
- **Renewed tokens**: after you confirm renewal, the software checks both
  tokens with Gandi to verify that they belong to the same user, then updates
  the keyring. The model receives the expiry.
- **Billing and organization results**: the model can see balances and prices,
  the sharing identifier, user name and language, and the identifiers, names,
  types, country and organization flags of organizations or customers. The
  software does not store those results. For a write, the private local page
  shows the selected current contact details and sends your changes to Gandi
  after confirmation. The software only keeps these details in memory during
  the operation and withholds them from the model.
- **Configuration templates**. Your settings may include mailbox logins or
  personal data in DNS values and web redirections. The App or private
  local page handles the settings in memory and sends them to Gandi. The
  model sees limited metadata and dispatch states.
- **Your account settings** (the name you give each account, its environment,
  whether it is read-only, the default account): stored in a preferences file
  on your computer, without any secret, and sent to the AI model when it lists
  your accounts.
- **The Gandi identity behind a token** (user name and full name): read from
  Gandi when you save a token, displayed to you, never stored.
- **The contact details you give** to register, transfer or change a domain
  (name, address, email, phone): you give them in the conversation, so to the
  AI model, or in the "Domains" screen of the app, from where they do not go
  to the model; the software sends them to Gandi. In Gandi's answers, contact
  details are only shown to the model if you ask for them; the app shows them
  in full to you alone.
- **Transfer authorization codes**: you type them on a temporary page of your
  own computer, never in the conversation; they stay in memory until the
  operation and are only sent to Gandi.
- **Your orders** (domain registration, renewal, restore, transfer): their
  price is shown to you and you confirm them outside the model; they are paid
  by the Gandi organization you choose.
- **Your Gandi data** (domains and their contacts, DNS records, mailboxes,
  certificates, hosting, invoices): fetched from Gandi when a tool needs it,
  kept in memory only, never written to disk by the software unless you ask
  for an export. DNS records may hold personal data (an email address in a
  TXT record); long values are withheld from the model.
- **The files you export** (zone files, configuration samples of TSIG keys):
  written, at your request, to the work directory of the software on your
  computer, and kept until you delete them. The model only learns their name,
  size and number of records. A configuration sample holds the secret of its
  key: its file is readable by you only, and that secret is never shown to the
  model.
- **Your mail** (addresses of your mailboxes and aliases, mail forwards and
  their destinations, responder messages): read from Gandi when a tool needs
  it, never stored, and **never sent to the AI model**. The model sees an
  opaque mail reference instead of each address; the addresses are shown to
  you alone, on the confirmation pages and in the app. When you change your
  mail, what is personal (the address of a new mailbox, its password, aliases,
  destinations, a responder message) is typed by you on a local page or in the
  app, sent to Gandi only, and never stored; a mailbox password is never shown
  again. A random key, which holds no address, is kept in your keyring to
  compute these references.
- **The zone files you import**: read from the work directory and sent to
  Gandi only, to replace the records of the zone; the model only learns their
  name, size and number of records.
- **Your certificates**: the names they cover, their status and dates are
  shown to the AI model; the contact details attached to them (name, email,
  phone, organization) are **never sent to the model**. The certificate
  signing requests you use are read from the work directory and sent to Gandi
  only; your private keys are never read. The certificates you download are
  written to the work directory and kept until you delete them; the model only
  learns their file names.

- **Your Web Hosting resources**: the assistant receives instance identifiers,
  names and status, virtual host domain names and HTTPS metadata. The software
  filters out connection information and application settings. To create or
  delete a virtual host or purge its cache, it sends the instance identifier
  and domain name to Gandi. To change the HTTPS strategy, it also sends
  the strategy you confirm. It processes this data in memory for the
  request or the confirmation.

## Who receives it

- **Gandi**, to perform the operations you request.
- **The provider of your AI assistant** (for example Anthropic or OpenAI):
  tool results are sent to the model you use, without your mail addresses. Their handling is governed by
  that provider's privacy policy and by your client settings.

## Your rights

The software keeps no copy of your Gandi data, except the files you export to
its work directory, which you can delete at any time. To remove a token and
the settings of its account, remove the account in the software: it deletes both. Exercise your rights on data
held by Gandi or by your AI provider with them directly.

## Contact

Questions about this policy: open an issue on
<https://github.com/bobyone/gandi-mcp/issues>.
