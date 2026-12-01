<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Records of processing

> Template describing the processing performed by the software, for the
> person or organization that installs it (the controller), as required by
> Article 30 GDPR. Complete the bracketed fields. A purely personal use by an
> individual may fall under the household exemption (Article 2(2)(c) GDPR).
> Draft to be validated by a legal professional; not legal advice.

The software runs on the user's computer. Its authors receive no data.

## P1. Management of Gandi resources from an AI assistant

| Field | Description |
| --- | --- |
| Controller | [Name and contact of the person or organization using the software] |
| Purpose | Let the user read and manage their Gandi resources (domains, DNS, email, certificates, hosting, billing, organizations) through an MCP client. |
| Legal basis | [Performance of a contract with Gandi / legitimate interest of the controller in managing its own resources] |
| Data subjects | The user; domain contacts (owner, administrative, technical, billing), whose details the user gives in the conversation to register or transfer a domain, so they also reach the LLM provider, or in the MCP App, from where they do not; mailbox and forwarding users; organization members. |
| Data categories | Identification and contact data of domain contacts (name, postal address, email, phone, organization); email addresses of mailboxes and forwards; billing data (invoices, amounts, payment status); technical data (domain names, DNS records, IP addresses of servers). DNS record values may hold personal data (an email address in a TXT, RP or SOA record). The secrets of TSIG keys are never sent to the LLM provider. |
| Recipients | Gandi SAS (France), service provider of the controller; the provider of the LLM used by the MCP client (for example Anthropic or OpenAI), which receives tool results (never mail addresses, see P4). |
| Transfers outside the EU | Depending on the LLM provider: [for example United States, under the provider's data processing terms and transfer mechanism]. Gandi processes data in the EU. |
| Retention | The software stores no Gandi data: it fetches it on demand and keeps it in memory for the duration of a tool call, except the files the user asks it to export (P3). Retention by the LLM provider follows its own policy and the client's settings: [to complete]. |
| Security measures | HTTPS to the Gandi API; logs contain no personal data nor secret; tool results are marked as untrusted data; domain contacts and trademark claim contacts and holders are reduced to their type and country, and email addresses, owner names and authorization codes hidden, unless the user asks for them; Gandi texts and error details longer than `content.max_free_input` are withheld from the model (ADR 10); destructive and billable operations require the user's confirmation, given outside the model and checked by the server (elicitation or local page); secrets the user types for an operation (secret input, such as an authorization code) are entered on a local page only, kept in memory until the operation runs, sent only to Gandi, never logged nor shown to the model (ADR 11); the MCP App shows full contact details and sends the owner typed there to the server only, through the same tools as the model, whose results it receives without passing them to the model (ADR 12), and reads record values in full, long ones included, through an app-only tool (ADR 16); read-only accounts refuse every write operation; the secrets of TSIG keys are hidden from every result shown to the model, configuration samples included; exported zone files and samples are written to the work directory and only their name, size and record count reach the model (ADR 15). |

## P2. Management of the accounts and their Personal Access Tokens

| Field | Description |
| --- | --- |
| Controller | [Same as P1] |
| Purpose | Configure the Gandi accounts used by the software and authenticate to the Gandi API on their behalf. |
| Legal basis | [Same as P1] |
| Data subjects | The user. |
| Data categories | Account settings: name chosen by the user, environment (production or sandbox), read-only flag, default account, paying organization (identifier). Organizations the token can use (identifier, name, type), listed on request. Gandi Personal Access Token (secret). Gandi identity behind the token (user name and full name), read when the token is saved, displayed to the user and never stored. |
| Recipients | Gandi SAS, to which the token is sent to authenticate each request and which returns the identity. The provider of the LLM receives the account settings in tool results, never the token nor the identity. |
| Transfers outside the EU | Account settings: depending on the LLM provider, as in P1. Token and identity: none. |
| Retention | Account settings and token: until the user removes the account in the software (the token may expire earlier at Gandi). Token entry sessions and pending confirmations: in memory only, at most `token_entry.timeout_seconds` (default 10 minutes) and `confirmation.timeout_seconds` (default 5 minutes). |
| Security measures | The token is kept in the operating system keyring only, never in a file nor in logs, and never passes through the model: it is entered in the MCP App UI through an app-only tool, or on a local page served on `127.0.0.1` only, protected by a single-use code and shown through URL elicitation or the browser, never through the model. Account settings are kept in a local preferences file without any secret, written atomically. |

During confirmed token renewal, Gandi issues a token with the same rights. The
software checks the sharing identifier with both tokens and writes the replacement
directly to the same keyring entry. The tool returns only its expiry and a reminder
to delete the previous token in Gandi.

For a pending order confirmation, the server holds a keyed fingerprint of the
token used for the quote in memory with the confirmation. The key is randomly
generated and held in server memory. Neither is sent to a recipient or logged.

## P3. Local files of the work directory

| Field | Description |
| --- | --- |
| Controller | [Same as P1] |
| Purpose | Export a zone or a snapshot as a zone file, write the configuration sample of a TSIG key for a secondary server, and read a zone file to import, at the user's request (ADR 15). |
| Legal basis | [Same as P1] |
| Data subjects | The user; people named in DNS records (an email address in a TXT, RP or SOA record). |
| Data categories | DNS zones (names, types, values, TTL); secrets of TSIG keys, in configuration samples. |
| Recipients | Gandi SAS receives the content of a zone file the user imports. Otherwise the files stay on the user's computer. The LLM provider receives the file name, its size and its number of records, never its content nor its full path. |
| Transfers outside the EU | None. |
| Retention | Until the user deletes the files: the software never deletes them. The uninstall skill offers to remove the work directory, after confirmation. |
| Security measures | One work directory (`files.work_directory`), created with owner-only access on POSIX; relative paths only, resolved and confined to the directory (symbolic links included); no file replaced unless explicitly asked; files holding a TSIG secret readable by their owner only (0600 on POSIX, permissions of the user profile on Windows); contents never logged. |

## P4. Management of the Gandi mail

| Field | Description |
| --- | --- |
| Controller | [Same as P1] |
| Purpose | Let the user read and manage the mail of their Gandi domains (mailboxes, aliases, mail forwards, responders, mailbox slots), on the legacy and the current mail offers (ADR 19). |
| Legal basis | [Same as P1] |
| Data subjects | The users of the mailboxes; the correspondents named as forward destinations, possibly third parties; people named in responder messages. |
| Data categories | Addresses of the mailboxes and of their aliases; sources and destinations of the mail forwards; responder messages and dates; technical data (mailbox type, size, space used, expiry, automatic renewal, slots, prices). Mailbox passwords, when the user creates a mailbox or changes its password, only transit to Gandi: typed on the local page (secret input) or in the MCP App, never stored, logged nor shown to the model. |
| Recipients | Gandi SAS, which hosts the mail. The provider of the LLM receives the domain names, the mail references and the non-personal attributes only, never an address nor a responder message (ADR 20). The MCP App shows the addresses to the user; its results never reach the model (ADR 12). |
| Transfers outside the EU | Mail data: none (Gandi processes data in the EU). Non-personal attributes: depending on the LLM provider, as in P1. |
| Retention | The software stores no mail data: it fetches it on demand. It keeps in memory, for the life of the process, the offer of each domain read and the addresses matching the mail references used. The key of the mail references (`mail-reference-key`, random, without any address) is kept in the OS keyring until the user deletes it (uninstall skill). |
| Security measures | The model view lists the fields it shows (ADR 20); `AddressRedactor` hides any address left in a result shown to the model, and the error messages hide the addresses quoted by Gandi; mail references are HMAC-SHA-256 with a key kept in the OS keyring, specific to an account; the mail model tools take no address; the app-only tools are refused to clients that do not render the App; logs hold no address. The addresses, aliases, destinations and responder messages of a change are typed on the local page (private inputs, ADR 17) or in the MCP App, kept in memory until the change runs and hidden from its result; a confirmation naming an address is shown on the local page only (ADR 22); destructive and billable mail operations are confirmed, orders at their quoted price (ADR 7, ADR 21). |

## P5. Management of the SSL certificates

| Field | Description |
| --- | --- |
| Controller | [Same as P1] |
| Purpose | Let the user read their Gandi SSL certificates and their packages, prepare the domain control validation, download, tag, update, revoke, order and renew the certificates (sub-batch 2b, ADR 24, ADR 25). |
| Legal basis | [Same as P1] |
| Data subjects | The people named as contacts of a certificate (often the user or their organization); the people named in the subject of a CSR. |
| Data categories | Names covered by a certificate (domain names), status, dates, package, DCV method and parameters; certificate contacts (name, email, phone, organization, jurisdiction), which only transit; CSR files and certificates (public PEM texts). No private key. |
| Recipients | Gandi SAS, which issues the certificates. The provider of the LLM receives the names, statuses, dates and DCV parameters, never a certificate contact nor a CSR or certificate text (`CertificateRedactor`). |
| Transfers outside the EU | Certificate data: none by the software (Gandi works with certificate authorities, see its own policy). Non-personal attributes: depending on the LLM provider, as in P1. |
| Retention | The software stores no certificate data: it fetches it on demand. The certificates downloaded at the user's request are kept in the work directory until the user deletes them (P3). |
| Security measures | `CertificateRedactor` hides the contacts and withholds the PEM texts of every result shown to the model, at any depth; the CSR is read from the work directory only (bounded, checked format); downloads are checked against the work directory before writing and replace no file unless asked; logs hold no contact nor PEM text. |

## P6. Organizations and billing

| Field | Description |
| --- | --- |
| Controller | [Same as P1] |
| Purpose | Read financial balances and prices, identify the Gandi user, and manage organizations and reseller customers. |
| Legal basis | [Same as P1] |
| Data subjects | The user and organization and customer contacts. |
| Data categories | User identity, organization and customer details, billing balances and price catalogue. |
| Recipients | Gandi SAS. The LLM provider receives billing results and the minimized identity, organization and customer fields, never the details read or typed in the MCP App. |
| Transfers outside the EU | Minimized tool results: depending on the LLM provider, as in P1. |
| Retention | Fetched on demand and kept in memory for the tool call or pending confirmation. LLM retention follows P1. |
| Security measures | An allowlist limits model results. Gandi error details are removed. The MCP App shows the full details and sends the ones the user types there to Gandi; its tools are refused to a client that does not render the App, and their results never reach the model. Organization and customer writes from the model require private local confirmation. The local page shows only the selected current contact details and collects the new ones. The initial values expire or are discarded when the page is answered. Creation results contain only the created identifier. |

## P7. Configuration templates

| Field | Description |
| --- | --- |
| Controller | [Same as P1] |
| Purpose | Read, manage and apply reusable domain settings and track the results. |
| Legal basis | [Same as P1] |
| Data and people | Template metadata, domain settings (which can include mailbox logins and personal data in DNS record values or redirection URLs), dispatch identifier and task states. Data may relate to domain users or people named in the settings. |
| Recipients | Gandi SAS receives the settings. The LLM provider receives allowlisted template metadata and dispatch states. |
| Transfers outside the EU | Minimized tool results depend on the LLM provider, as in P1. |
| Retention | The server keeps data in memory during the request or pending confirmation. The App retains its displayed data in memory while open. Gandi's retention follows its own policy. |
| Security | Private forms and App-only settings, bounded input, filtered responses, suppressed upstream error details and confirmation of deletions and applications. |

## P8. Managing Web Hosting resources

| Field | Description |
| --- | --- |
| Controller | [Same as P1] |
| Purpose | Let the user inspect their Web Hosting instances, inspect, create or delete their virtual hosts, change their HTTPS strategy, and purge virtual host caches. |
| Legal basis | [Same as P1] |
| Data subjects | Users and site owners who may be named in an instance name or a domain name. |
| Data categories | Instance identifiers, names, status, plan size, dates and service flags, plus virtual host domain names, status, HTTPS metadata and the requested HTTPS strategy. Connection information and application settings returned by Gandi only transit through the server. |
| Recipients | Gandi SAS handles each operation. The MCP App displays selected operational metadata to the user. The LLM provider receives allowlisted operational metadata from model tool calls. |
| Transfers outside the EU | Tool results depend on the LLM provider, as in P1. |
| Retention | The software handles the data on demand and holds it in memory for the request, pending confirmation, or while the corresponding MCP App panel is active. LLM retention follows P1. |
| Security measures | Access is scoped to the account's token. The server validates identifiers, filters the results, suppresses upstream error details and requires a writable account for changes. Deletion and cache purge additionally require user confirmation bound to the operation, account and virtual host. |
