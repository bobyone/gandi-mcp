<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[semantic versioning](https://semver.org/).

## [Unreleased]

### Added

- Document how to connect to the Gandi MCP App in local hosts. (#42)
- Browse Web Hosting instances and virtual hosts in the MCP App. (#40)
- Change the HTTPS strategy of a Web Hosting virtual host through MCP with user confirmation. (#38)
- Purge a Web Hosting virtual host cache through MCP with user confirmation. (#36)
- Create Web Hosting virtual hosts and confirm their deletion through MCP. (#34)
- List and inspect Gandi Web Hosting instances and virtual hosts through
  read-only MCP tools with filtered operational metadata. (#32)

- Manage Gandi configuration templates, confirm their application to domains,
  and follow dispatches in MCP and the Templates screen. (#27)
- Read billing summaries, price catalogues, user identity, organizations and reseller
  customers. Filter organization and customer contact details from model results.
  Confirm deletions and customer releases outside the model. Renew a Personal Access
  Token and store the replacement in the OS keyring after checking the Gandi user.
  Explain what to check when Gandi refuses an organization or customer deletion. (#27)
- MCP App: a "Billing" panel in the "Accounts" screen, with the billing summary and
  the token renewal, and an "Organizations" screen to read, create, edit and delete
  organizations and the customers of a reseller. Its app-only tools read and write
  the organization details, which the model never sees. Pending removals stay
  with their original account, and an unknown language stays unset until selected. (#27)
- Create and update organizations and reseller customers through private confirmations.
  Updates prefill the selected contact details on the local page. (#27)

- Project initialization: framing and technology stack ADRs, MCP server
  skeleton over `stdio`, configuration example, translation catalogs for 42
  languages, CI on Windows, macOS and Linux, assistant guard for Claude Code
  and Codex, plugin and skills skeleton, REUSE compliance, records of
  processing. (#1)
- Configuration keys for the preferences file, the Gandi base URLs and
  timeout, the confirmation and token entry validity, and the free input
  limit; unknown keys are rejected. (#4)
- Gandi accounts: tools to list, add, rename, make default, make read-only,
  re-authenticate, move between production and sandbox, and remove accounts.
  Personal Access Tokens are typed on a local page (never in the
  conversation), checked with Gandi and kept in the OS keyring; preferences
  are kept in a local JSON file. Destructive and billable operations are
  confirmed by the user through elicitation or a local page. (#4)
- MCP App: an "Accounts" screen (React-Bootstrap, themed by the host, in 43
  languages) to add, rename, re-authenticate, move, lock and remove accounts;
  tokens typed there go to app-only tools, never to the model. (#4)
- Domains (read): tools to check availability and prices, list the
  extensions, list and describe domains, and read their contacts,
  nameservers, LiveDNS and DNSSEC status, DNSSEC keys, glue records, web
  redirections, tags, renewal and restore information, trademark claims and
  the follow-up of registrations, owner changes and transfers in. Contact
  details, email addresses, owner names and authorization codes are only sent
  to the model on request; Gandi texts longer than `content.max_free_input`
  are withheld from it. (#5)
- Organizations: list the organizations of an account and choose the one
  paying its orders by default. (#5)
- Domain orders: register, renew, restore and transfer in a domain. Each order
  is priced with Gandi, checked with a dry run when possible, confirmed by the
  user at its price (in their language) and priced again just before buying.
  Changing the token used for the quote requires a new confirmation.
  The transfer authorization code is typed on the confirmation page, never in
  the conversation. (#5)
- Domain settings: automatic renewal, transfer lock, authorization code,
  contacts and owner (details or change, checked with a dry run where possible),
  nameservers,
  LiveDNS, DNSSEC and its keys, glue records, web redirections, tags, transfer
  out answer and transfer in follow-up, and domain deletion. Destructive
  operations are confirmed by the user. (#5)
- A confirmation can ask the user for a secret (such as an authorization
  code) on its local page, outside the model. (#5)
- MCP App: a "Domains" screen to list the domains of an account (name filter,
  pages), show their details with the full contacts, turn the automatic
  renewal and the transfer lock on or off, change the nameservers, and renew
  or register a domain at an indicative price, confirmed by the server; the
  "Accounts" screen chooses the paying organization. Contacts shown or typed
  in the App never reach the model. (#5)
- Security documentation: the entry points (tools, local pages) and the
  guarantees of the code, each with the tests trying to violate it. (#14)
- LiveDNS (read): tools to list the record types and the LiveDNS domains, and
  to read the records of a zone (by type, name, or name and type), the
  nameservers of a zone or of any name, the snapshots,
  the signing keys, the secondary servers and the TSIG keys of the account
  and of a zone. The secret of a TSIG key never reaches the model, even inside
  a configuration sample. (#6)
- Work directory (`[files]` section, `work_directory` key, ADR 15): zones and
  snapshots are exported there as zone files, and TSIG configuration samples
  written there in owner-only files; the model only gets the file name, size
  and number of records. (#6)
- LiveDNS (writes): add a domain to LiveDNS, turn the automatic snapshots on or
  off, create a record (an identical one changes nothing), add values to a
  record, publish a domain verification value, take, rename and delete
  snapshots, create, restore and delete signing keys, allow and remove
  secondary servers, create TSIG keys and associate them with a zone or
  dissociate them. Values are checked before reaching Gandi (printable ASCII,
  shape of A, AAAA, CNAME, NS, MX and SRV values, TTL bounds); deletions are
  confirmed by the user. (#6)
- LiveDNS (zone changes): replace or delete a record, remove values, replace or
  delete the records of a name, replace, import (zone file of the work
  directory, `files.max_zone_file_size`) or empty a whole zone, and restore a
  snapshot. The confirmation states the counted effect and offers to take a
  snapshot first, a choice the user makes outside the conversation (ADR 14). (#6)
- A confirmation can offer a yes or no option, shown in the client form or as
  a checkbox of the local page (ADR 14). (#6)
- App-only tool `app_livedns_records`: the records of a zone with their full
  values, long DKIM keys included, for the MCP App only (ADR 16). (#6)
- MCP App: a "DNS zone" screen to browse the records of a LiveDNS domain
  (type filter, pages, full values), add, edit and delete a record, and create
  or restore a snapshot, confirmed by the server. (#6)
- Mail reads over both Gandi mail offers (legacy Email API, current Mailbox
  API), with one set of tools (ADR 19): `mail_domains`, `mail_domain` (offer,
  DNS validation or mail settings), `mail_mailboxes`, `mail_mailbox`,
  `mail_forwards`, `mail_slots`, `mail_products`, `mail_slot_quota`, and the
  app-only `app_mail_mailboxes`, `app_mail_mailbox`, `app_mail_forwards`. No
  mail address nor responder message reaches the model: mail references
  (`mbx-...`, `fwd-...`) stand for them (ADR 20). (#19)
- Mail changes over both mail offers: `mail_mailbox_create`,
  `mail_mailbox_aliases_set`, `mail_mailbox_responder_set`,
  `mail_mailbox_autorenew_set`, `mail_mailbox_password_set`,
  `mail_mailbox_delete`, `mail_mailbox_purge` (legacy offer),
  `mail_forward_create`, `mail_forward_update`, `mail_forward_delete`,
  `mail_slot_refund` (legacy offer), `mail_dns_validate` (current offer),
  `mail_settings_set` (legacy offer), and the orders `mail_mailbox_renew` and
  `mail_slot_purchase` (current offer only, ADR 21), disabled behind the new
  `features.mail_orders` configuration flag until their price is checked
  (ADR 23). Addresses, passwords,
  aliases, destinations and responder messages are typed on the local
  confirmation page, which alone names the mailbox concerned (ADR 22); the
  app-only `app_mail_mailbox_create`, `app_mail_mailbox_aliases_set`,
  `app_mail_mailbox_responder_set`, `app_mail_mailbox_password_set`,
  `app_mail_forward_create` and `app_mail_forward_update` take them from the
  App. Privacy policy 0.8. (#19)
- MCP App: a "Mailboxes" screen showing the addresses of a mail domain of
  either offer (a legacy domain is typed by name): add, edit (aliases,
  responder, automatic renewal), change the password of, purge and delete a
  mailbox; add, edit and delete a mail forward; refund a legacy slot; validate
  the DNS or set the mail settings. Its results never reach the model; renewing
  and buying stay at Gandi while the mail orders are behind their flag. (#19)
- SSL certificates (reads): `certificate_list`, `certificate_details`,
  `certificate_packages`, `certificate_package`, `certificate_tags`, the DCV
  parameters of a planned or existing certificate (`certificate_dcv_parameters`,
  `certificate_dcv_details`, CSR read from the work directory), and the
  downloads of a certificate and its intermediate certificate to files
  (`certificate_download`, `certificate_intermediate_download`). Certificate
  contacts and PEM texts never reach the model (ADR 25). Privacy policy 0.9.
  (#19)
- SSL certificate changes: `certificate_tags_add`, `certificate_tags_remove`,
  `certificate_tags_replace`, `certificate_dcv_method_set`,
  `certificate_dcv_resend` (email method only), `certificate_update` (confirmed,
  dry run) and `certificate_revoke` (confirmed, valid certificates only), and the
  orders `certificate_order` and `certificate_renew` (one year, priced by the
  Billing catalogue), disabled behind the new `features.certificate_orders`
  configuration flag until their price is checked (ADR 24). (#19)
- MCP App: a read-only "Certificates" screen listing the SSL certificates of an
  account by status, with their step, expiry, details and, while pending, what
  to publish for their domain control validation. (#19)

### Changed

- The declarative endpoint catalogue is shared by the Gandi APIs (`Endpoint`,
  `EndpointToolRunner` with injected result filters, ADR 13); no change of
  tools nor results. (#14)
- Confirmations can ask for private inputs (an address, a list of addresses,
  a message), typed on the local page and never returned to the model
  (ADR 17); quotes cover any kind of product, not only domains (ADR 18). No
  change of tools nor results. (#19)
- Addresses quoted by Gandi in error details are hidden for every tool
  (ADR 20). (#19)

### Fixed

- Align the status badges and action menu with their account row in the MCP App. (#42)
- Token and confirmation pages: form submissions from browsers were refused
  (`Origin: null` caused by `Referrer-Policy: no-referrer`). (#10)

### Security

- Update the UI lockfile to use `cross-spawn` 7.1.2. (#42)
