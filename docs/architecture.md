<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Architecture

## Overview

```mermaid
flowchart LR
  client[MCP client] -- stdio --> protocol[protocol: MCP server]
  protocol --> core[business core: abstractions only]
  core --> gandi[Gandi API implementations]
  main[main: entry point] -- reads configuration once --> container[ApplicationContainer]
  container -- wires --> protocol
```

- **Entry point** (`gandi_mcp.main`): parses arguments, reads and validates the
  configuration once, configures logging (stderr), builds the container and
  runs the server over `stdio`.
- **Container** (`gandi_mcp.container.ApplicationContainer`): the only place
  where concrete implementations are chosen and assembled
  (`dependency-injector`). Singletons use the container scope.
- **Protocol** (`gandi_mcp.protocol`): adapts the business core to MCP (tools,
  resources, MCP App).
- **Business core**: `accounts` (account rules), `operations` (Gandi calls and
  their common rules), `confirmation` (chain of confirmation channels),
  `token_entry` (token entry sessions), `interaction` (elicitation, browser),
  `i18n` (translation), `quotes` (prices of billable operations, whatever the
  product), `domains`, `livedns`, `mail` and `certificates` (values and rules
  of each Gandi API; `mail` covers two APIs, ADR 19),
  `content` (filters of the results shown to the model), `files`
  (work directory).
- **Technical implementations**: `secrets/keyring`, `preferences/json`,
  `gandi/http`, `local_pages/starlette`, `interaction/system`, `i18n/babel`,
  `files/local`, `mail/gandi` (the two mail APIs), `mail/hmac` (mail
  references).

Source tree and tests mirror each other (`src/gandi_mcp/<notion>/`,
`tests/<notion>/`).

## Abstractions

### Translator: `gandi_mcp.i18n.translator.Translator`

Renders user-facing messages (`gandi_mcp.i18n.message.Message`, declared with
the `N_` and `ngettext` markers so that Babel extracts them) in a locale.

| Operation | Contract |
| --- | --- |
| `default_locale` | Locale used when none is given (system language, else English). |
| `negotiate(preferred)` | Best supported locale for tags in preference order (`fr-CA`, `sr_Latn`); English when nothing matches. |
| `translate(message, locale=None, **params)` | Renders the message with its named parameters; numbers are formatted for the locale; a plural message needs an integer `count`. Raises `TranslationError` for a missing parameter or an invalid `count`. |
| `format_money(amount, currency, locale=None)` | Renders a `Decimal` amount in an ISO 4217 currency for the locale (Babel `format_currency`); `TranslationError` for an unknown currency. |

### Secret store: `gandi_mcp.secrets.secret_store.SecretStore`

Keeps Personal Access Tokens (`gandi_mcp.secrets.personal_access_token.PersonalAccessToken`,
a value object that validates the format, masks `repr`/`str`, refuses
serialization and exposes the value through `reveal()` only) under opaque keys.

| Operation | Contract |
| --- | --- |
| `get(key)` | Returns the token; raises `SecretNotFoundError` when absent. |
| `put(key, token)` | Stores the token, replacing any previous one. |
| `delete(key)` | Removes the token; raises `SecretNotFoundError` when absent. |

Every operation raises `SecretStoreUnavailableError` when the store cannot be
reached. Exceptions derive from `SecretStoreError` and never contain a secret.

### Account service: `gandi_mcp.accounts.account_service.AccountService`

The facade of the account rules, used by every tool that manages or resolves
an account. It depends on a `PreferencesStore`, a `SecretStore` and a
`TokenVerifier` only, and serializes changes.

| Operation | Contract |
| --- | --- |
| `list()` | Accounts sorted by name, as `AccountSummary` (name, environment, read-only flag, default flag, paying organization; no secret). |
| `resolve(name=None, *, allow_pending=False)` | The named account, else the default one. `NoAccountError`, `AccountNotFoundError`, `AccountRemovalPendingError` (only the removal flow sets `allow_pending`, to finish an interrupted removal). |
| `add(draft, token)` | Checks the name is free (`DuplicateAccountError`), verifies the token in the chosen environment (`TokenRejectedError`), stores the token, then the account; the first account becomes the default. If saving the preferences fails, the token is removed again. Returns a `VerifiedAccount` (summary and `AccountIdentity`). |
| `update(name, *, new_name, read_only, make_default, paying_organization, expected, writes_confirmed)` | Checks everything under the preferences transaction (expected account, free name, and `writes_confirmed` when allowing writes on an account read-only at that moment: `WritesNotConfirmedError` otherwise), then applies the rename, the read-only flag, the paying organization (`Unchanged.KEEP` by default, `None` clears it) and the default flag in one save; a refusal changes nothing. Keeps the token; a case-only rename is saved. |
| `rename`, `set_default`, `set_read_only` | Shortcuts of `update`. |
| `replace_token(name, token)` | Verifies the token in the account environment, then replaces the old one (kept when rejected). |
| `change_environment(name, environment, token)` | Verifies the token in the new environment; restores the previous token if saving fails. The paying organization, which belongs to the old environment, is dropped. |
| `remove(name)` | Marks the account as removal pending (durably), removes the token, then removes the account. A failure before the mark changes nothing; a secret store failure withdraws the mark, so the account stays usable; any later interruption (failure, cancellation, crash) leaves a pending removal: the account can only be removed again, which completes it (`AccountRemovalPendingError` for any other use). A removed default account is replaced by the first remaining one in alphabetical order. Returns an `AccountRemoval` (`removed`, `new_default`). |

`set_read_only`, `replace_token`, `change_environment` and `remove` accept an
`expected` `AccountReference` (opaque key and environment of the account the
user saw): when the account no longer matches it, they raise
`AccountChangedError` before any change or Gandi request.

Exceptions derive from `AccountError`: `InvalidAccountNameError`,
`DuplicateAccountError`, `AccountNotFoundError`, `AccountChangedError`,
`NoAccountError`,
`ReadOnlyAccountError`, `TokenRejectedError`, `InvalidOrganizationIdError`,
`UnknownOrganizationError`. Secret store, preferences and Gandi errors pass
through.

### Organizations: `gandi_mcp.accounts.organization_service.OrganizationService`

`OrganizationService(accounts, secrets, directory)` lists the organizations an
account can use (`organizations(name)`) and chooses its paying organization
(`set_paying_organization(name, organization)`, `None` clears it;
`UnknownOrganizationError` if the account cannot use it). The paying
organization is a local preference: orders use it unless they name another
one. `OrganizationDirectory` is the strategy listing the organizations behind a
token (`organizations(environment, token)`); `OrganizationId` is a UUID in its
canonical form; `Organization` holds its identifier, name and type.

`OrganizationResourceTools` runs `OrganizationCreation`, `CustomerCreation`,
`OrganizationChange` and `CustomerChange` through the organization endpoint
runner in `container.py`. These commands use `OrganizationWrite` for the
private field contract, validation and minimized results. The creation
commands require the Gandi contact fields and use the declared POST routes.
The change commands read the selected details with the corresponding GET
route and prefill the local page (ADR 26). A PATCH carries only edited details
and explicitly selected settings. The optional customer email propagation
defaults to `never`; `match` and `always` require an edited email address.
An invalid selection raises `InvalidOrganizationInputError`. No configuration
key is required.

From the App, `OrganizationAppTools` builds the same commands with the details
given as arguments (`preset`, a mapping of `DetailField` to text): they ask no
input nor confirmation, and `OrganizationWrite` checks the given details before
any call (only fields the write accepts, formats, required fields, at least one
change; `InvalidOrganizationInputError` otherwise). For a change, the given
fields replace the selected ones. `check_given` runs before the request:
`CustomerChange` reads the customer first when the names change, to keep the
names of an individual unchanged.

### Operation: `gandi_mcp.operations.operation.Operation`

A command: one Gandi call on behalf of an account (ADR 4).

| Member | Contract |
| --- | --- |
| `name` | Stable identifier, for example `domain.renew`. |
| `category` | `OperationCategory`: `read`, `write`, `destructive` or `billable`; the last two are writes and need a confirmation. |
| `parameters()` | Parameters defining what the operation does; with `name`, they form its `subject()`. The executor binds a confirmation to this subject, the account identity and its environment. |
| `describe()` | `LocalizedText` shown when asking for a confirmation. |
| `inputs()` | The `ConfirmationInput`s the user types with the confirmation, none by default: one `SecretInput` at most (ADR 11) and `PrivateInput`s with distinct keys (ADR 17); an operation asking for any is always confirmed. |
| `validate_inputs(secret, private_values)` | The problems of the typed values (`LocalizedText`), none by default; the local page asks again while there are some, and the executor checks once more (ADR 17). |
| `confirmation_option()` | `ConfirmationOption` offered with the confirmation, or `None` (default) (ADR 14). |
| `private_description` | Whether `describe()` holds private data, such as an address: the confirmation is then only asked on the local page (ADR 22). `False` by default. |
| `prepare(client, environment, token)` | Reads what `describe()` needs (the effect of a change), before a confirmation is asked; never on resume (the `OrderExecutor` calls it on every call, before the quote), never a change. Does nothing by default; a Gandi error stops before any confirmation (ADR 14). |
| `check(client, environment, token)` | Gandi dry run of the operation, or `None` (default) when Gandi offers none. |
| `execute(client, environment, token, answer=None)` | Calls Gandi; `answer` (`ConfirmationAnswer`: `secret`, `option_chosen`, `private_values`) carries what the user gave with an accepted confirmation; raises `GandiError`. |

`OperationExecutor.run(operation, account_name, context, confirmation_id=None)`
resolves the account, refuses a write on a read-only account
(`ReadOnlyAccountError`), asks for a confirmation when needed (destructive or
billable category, or a secret to type), reads the token and calls Gandi with
the user's answer. Before asking a confirmation on a first call, it runs the
operation's `prepare`, then its dry run, if any; the request offers the
operation's option: a refusal raises `DryRunRejectedError`, and an
answer other than `200` with `status: success` raises
`GandiUnexpectedResponseError` (`operations.dry_run.dry_run_details`). When the
user typed a secret, Gandi error details are dropped and every text of the
result containing the secret is hidden (`operations.secret_echo`). Just
before a write, the account is resolved again (`operations.write_access`):
`ReadOnlyAccountError` if it became read-only, `AccountChangedError` if its
identity or environment changed. The check runs again after reading the token,
so that it is the last step before the request. After the price re-check, the
`OrderExecutor` also refuses an order whose token was replaced since the quote
(`AccountChangedError`): a new quote and confirmation are needed. It returns an `UntrustedResult` (data and `total_count`), or
a pending `ConfirmationDecision` to resume with its identifier.

`TextFileExporter(executor, work_directory)` (`operations/text_file_exporter.py`)
writes the text read by an operation to the work directory:
`export(operation, account, context, relative_path, *, overwrite=False, extract=whole_text, private=False)`
checks the target first (`WorkDirectory.check_target`, before any Gandi
request), runs the read through the executor, picks the text with `extract`
(`GandiUnexpectedResponseError` when there is none) and writes it in a worker
thread. It returns the `WrittenFile` and the text; a write operation is
refused (`TypeError`). The model only gets the file description (ADR 15).

### Billable operation: `gandi_mcp.operations.billable_operation.BillableOperation`

An `Operation` of category `billable` that only runs through the
`OrderExecutor` (ADR 7); its `execute` raises `TypeError`.

| Member | Contract |
| --- | --- |
| `quote_request(paying_organization)` | The `QuoteRequest` to price. |
| `order_path`, `order_body(quote)` | Path and JSON body of the `POST` order. |
| `supports_dry_run` | Whether Gandi accepts `Dry-Run: 1` (default `False`). |
| `follow_up` | Tool following the resulting asynchronous operation, if any. |
| `with_secret(body, secret)` | Adds the secret typed with the confirmation (default: nothing). |
| `order(client, environment, token, quote, *, dry_run=False, answer=None)` | Sends the order with `sharing_id` when the quote has a paying organization; `answer` is the `ConfirmationAnswer` of the accepted confirmation. |
| `describe()` | Its message takes a `price` parameter, filled by the executor. |

The `OrderExecutor` calls `prepare` on every call, the resumed one included,
before the quote: a mail order reads there what its quote needs (ADR 21).

`OrderExecutor(accounts, secrets, client, confirmation, *, quotes, translator)`
`.run(operation, account_name, context, confirmation_id=None,
paying_organization=None)` applies algorithm G (ADR 7) and returns an
`UntrustedResult` or a pending `ConfirmationDecision`. It binds the confirmation
to the token used for the quote with HMAC-SHA-256 and a random key kept in memory
for the executor's lifetime. The confirmation subject contains only the
fingerprint of the token. If a resumed call uses a different token, it raises
`ConfirmationMismatchError` even if the price is the same. The user must start
the order again for a new quote and confirmation. Errors: `OrderError` >
`DryRunRejectedError` (also a `GandiValidationError`, with the untrusted
details of the dry run), `PriceChangedError`; quote (the `quotes` strategy is
the `CompositeQuoteProvider`, ADR 18), confirmation, account,
secret store and Gandi errors pass through.

### Confirmation channel: `gandi_mcp.confirmation.confirmation_channel.ConfirmationChannel`

| Operation | Contract |
| --- | --- |
| `collects_secrets` | Whether the user can type a secret on this channel, outside the model; `False` by default. |
| `collects_private_inputs` | Whether the user can type private inputs on this channel, outside the model; `False` by default, `True` for the local page only (ADR 17). |
| `available(context)` | Whether the channel can reach the user during this call (`ConfirmationContext`: user interaction, locale). |
| `confirm(request, context)` | Returns an accepted or pending `ConfirmationDecision`; raises `ConfirmationRefusedError` or `ConfirmationUnavailableError`. |

`ConfirmationService` tries its channels in order, skipping those that do not
collect secrets when the request asks for one (ADR 11), and those that do not
collect private inputs when it asks for some (ADR 17) or when its description
is private (`private_description`, an address in it, ADR 22). Given a confirmation
identifier, it resumes the pending confirmation instead
(`PendingConfirmations`: accepted once, for the same subject, before its
deadline, which also applies once it is accepted); the accepted decision
carries the typed `SecretValue`, if any, the typed `PrivateValue`s by key and
`option_chosen`.
A `ConfirmationRequest` holds its `inputs` (eight at most) and an optional
`validator`; `problems(secret, private_values)` gives what the validator finds
wrong.
A request may offer an `option` (`ConfirmationOption`: translatable `label`,
`default`), a yes or no choice made with the confirmation, outside the model
(ADR 14): `ElicitationChannel` asks it with the confirmation in one form
(`UserInteraction.confirm_with_option`), and the local page shows a checkbox,
checked by default when `default` is set. The choice is only kept with an
acceptance of a request offering an option.
Exceptions derive from `ConfirmationError`: `ConfirmationRefusedError`,
`ConfirmationExpiredError`, `ConfirmationUnavailableError`,
`ConfirmationMismatchError`, `SecretInputMissingError` (an acceptance without
the secret asked for), `PrivateInputMissingError` (without a required private
input), `InvalidPrivateInputError` (values the operation refuses) and
`InvalidPrivateValueError` (a blank value, too long or with control
characters).

`ConfirmationPage` is the port of the local page where a pending confirmation is
answered: `open_confirmation(pending, locale)` returns its URL, which is never
given to the model.

### User interaction: `gandi_mcp.interaction.user_interaction.UserInteraction`

Questions asked to the user through the MCP client, outside the model context.

| Member | Contract |
| --- | --- |
| `supports_confirmation`, `supports_links` | Whether form or URL elicitation is available. |
| `confirm(message)` | `True` only when the user accepted. |
| `confirm_with_option(message, option_label, option_default)` | `None` when refused, cancelled or unanswered; otherwise whether the option was checked. Over MCP, one form with the `confirm` and `option` booleans. |
| `open_link(message, url)` | Offers a link the client shows to the user; `True` when the user agreed. |

`Browser.open(url)` opens a page in the user's browser and returns `False`
when it cannot. `LinkPresenter.present(url, message, interaction)` uses URL
elicitation when available, otherwise the browser.

### Token entry: `gandi_mcp.token_entry`

A token entry session lets the user submit one token on a local page, for a
`TokenEntryTarget` (add an account, replace its token, or change its
environment).

| Component | Contract |
| --- | --- |
| `TokenEntrySessions(timeout_seconds, clock)` | In-memory registry: `open(target)`, `peek(id)`, `use(id)` (once), `close(id)`; at most 20 sessions; `SessionUsedError`, `SessionExpiredError`. |
| `TokenEntryPage` | Port of the page: `open_token_entry(session, locale)` returns its URL, never given to the model. |
| `TokenEntryService.start(target, interaction, locale)` | Opens a session and shows its page (`LinkPresenter`); `TokenEntryUnavailableError` (session closed) when it cannot. |
| `TokenSubmission.submit(target, token)` | Applies the token through `AccountService` (`add`, `replace_token` or `change_environment`). For an existing account, the target carries the `AccountReference` shown on the page: a replaced or moved account is refused before any Gandi request. |

### Local page server: `gandi_mcp.local_pages.local_page_server.LocalPageServer`

Implements `ConfirmationPage` and `TokenEntryPage`; `close()` stops serving.

### Token verifier: `gandi_mcp.accounts.token_verifier.TokenVerifier`

| Operation | Contract |
| --- | --- |
| `verify(environment, token)` | Returns the `AccountIdentity` (user name, optional full name; displayed, never stored) Gandi recognizes behind the token. `TokenRejectedError` when Gandi refuses it; other `GandiError` pass through. |

### Preferences store: `gandi_mcp.preferences.preferences_store.PreferencesStore`

Loads and saves `gandi_mcp.preferences.preferences.Preferences` as a whole: the
accounts (`gandi_mcp.accounts.account.Account`: an `AccountName`, unique
ignoring case, an `Environment`, a read-only flag and the opaque key of its
token in the secret store) and the default account. `Preferences` checks its
invariants (unique names, a default account among the accounts as soon as one
exists) and raises `CorruptPreferencesError` otherwise.

| Operation | Contract |
| --- | --- |
| `load()` | Returns the saved preferences, or empty ones. Raises `CorruptPreferencesError` (not understood) or `PreferencesUnavailableError` (unreadable). |
| `save(preferences)` | Replaces the saved preferences atomically. Raises `PreferencesUnavailableError`. |
| `transaction()` | Async context manager holding the preferences exclusively, against every process sharing them; `AccountService` loads, changes and saves inside it. Raises `PreferencesUnavailableError` when the lock is not obtained in time. |

### Gandi client: `gandi_mcp.gandi.gandi_client.GandiClient`

Sends authenticated requests to the Gandi API v5 of an environment.

| Operation | Contract |
| --- | --- |
| `request(environment, token, method, path, *, query=None, body=None, accept_see_other=False, dry_run=False, accept=MediaType.JSON, text_body=None)` | `accept` (`gandi.media_type.MediaType`: `JSON` or `TEXT`) is the media type asked for: with `TEXT`, the data of a successful answer is its body text (zone files). `text_body` sends a `text/plain` body (zone file import) instead of `body`. `dry_run` sends `Dry-Run: 1` (Gandi only checks the request). `path` is a sequence of segments, each encoded so that user input never changes the path structure. Returns a `GandiResponse` (`status`, decoded `data`, `total_count` of paginated lists, `location` of created resources); its data is untrusted. Raises a `GandiError` subclass. |
| `close()` | Releases network resources. |

Errors: `GandiAuthenticationError` (401), `GandiPermissionError` (403),
`GandiNotFoundError` (404), `GandiValidationError` (400, 422),
`GandiConflictError` (409), `GandiRateLimitError` (429, with `retry_after`),
`GandiUnavailableError` (network error, timeout, 5xx),
`GandiUnexpectedResponseError` (any other status or an unreadable body). Each
carries `details`: Gandi's explanations, at most 10 entries, untrusted. They
are never truncated: `ErrorPresenter` withholds an entry longer than
`content.max_free_input` (ADR 10), which an excerpt would get around.

### Work directory: `gandi_mcp.files.work_directory.WorkDirectory`

The only place where gandi-mcp reads and writes the user's files (ADR 15).
Paths are relative to it; a path leading out of it is always refused.
Implementations are blocking: async callers run them in a worker thread.

| Operation | Contract |
| --- | --- |
| `check_target(relative_path, *, overwrite=False)` | Checks that a file may be written there, before fetching its content; returns the normalized relative path (`/` separators). `OutsideWorkDirectoryError`, `FileExistsInWorkDirectoryError`. |
| `write(relative_path, content, *, overwrite=False, private=False)` | Writes UTF-8 text as is, creating the parent directories; `private` restricts the file to its owner. Returns a `WrittenFile` (`relative_path`, `absolute_path`, `size`). |
| `read(relative_path, max_bytes)` | Reads UTF-8 text of at most `max_bytes` bytes (zone import, sub-batch 1c-2). `WorkFileNotFoundError`, `FileTooLargeError`, `UnreadableWorkFileError`. |

Exceptions derive from `WorkDirectoryError`, which also means that a file
cannot be read or written.

### LiveDNS values: `gandi_mcp.livedns`

| Value | Rule |
| --- | --- |
| `RecordName` | Relative to the zone, without trailing dot: `@`, `*` as first label only, host and service labels (`_dmarc`), internationalized labels in IDNA form, lower case, at most 253 characters (`InvalidRecordError`). |
| `RecordType` | One of the 25 types of the LiveDNS API, read whatever its case (`RecordType.parse`, `InvalidRecordError`). |
| `Ttl` | 300 to 2592000 seconds (`InvalidRecordError`). |
| `RecordValue` | Printable ASCII, 1 to 16384 characters, trimmed (`InvalidRecordError`). |
| `Record` | `Record.of(name, type, values, ttl=None)`: 1 to 100 distinct values, shape checked for A, AAAA, CNAME, NS, MX and SRV (`livedns.values.value_shape.check_shape`, a strategy per type; Gandi judges the other types); `values_json()` and `to_json()` give the Gandi body. |
| `SnapshotName` | 1 to 255 characters, no control character (`InvalidLiveDnsInputError`). |
| `SigningKeyFlag` | 256 (ZSK) or 257 (KSK) (`InvalidLiveDnsInputError`). |
| `SnapshotId`, `SigningKeyId`, `TsigKeyId` | Gandi identifiers: 1 to 64 letters, digits, `-` or `_` (`InvalidLiveDnsInputError`). |
| `TsigSoftware` | `bind`, `knot`, `nsd` or `powerdns` (`InvalidLiveDnsInputError`). |

Exceptions derive from `LiveDnsError`. `livedns.zone_files.zone_file_summary.record_count(text)`
counts the records of a zone file: distinct name and type pairs, like the
records of the API (blank lines, comments and directives skipped; a record
between parentheses read once). The SOA record is left out, as in the record
lists of the API, so that the count of an export matches the zone.
`livedns.zone_files.zone_file_service.ZoneFileService(exporter)` exports the
zone of a domain, or one of its snapshots, as a zone file:
`export(account, context, domain, relative_path, *, overwrite=False, snapshot=None)`
returns a `ZoneFileExport` (`file`, `record_count`). `ZoneFileService(exporter,
work_directory, max_zone_file_size)` also reads the zone file of an import:
`read(relative_path)` returns a `ZoneFile` (`relative_path`, `text`,
`record_count`), bounded by `files.max_zone_file_size`.

### Certificate values: `gandi_mcp.certificates`

| Value | Rule |
| --- | --- |
| `CertificateId` | A UUID, in its canonical lower-case form (`InvalidCertificateInputError`). |
| `PackageName` | 1 to 64 lower-case letters, digits or `_`, such as `cert_std_1_0_0` (`InvalidCertificateInputError`). |
| `DcvMethod` | `email`, `dns`, `file`, `http` or `https` (`DcvMethod.parse`). |
| `CertificateStatus` | `pending`, `valid`, `revoked`, `replaced`, `replaced_rev` or `expired` (`CertificateStatus.parse`). |
| `CertificateName` | A domain name (`DomainName`, ASCII form), possibly prefixed with `*.` (`wildcard`). `certificate_names(texts)` keeps the distinct ones, at most 100. |
| `Csr` | One PEM `CERTIFICATE REQUEST` (or `NEW CERTIFICATE REQUEST`) block, at most 64 KiB, base64 lines only (`InvalidCsrError`); `repr` hides it. Gandi checks its content. |

Exceptions derive from `CertificateError`; `InvalidCsrError` derives from
`InvalidCertificateInputError`. No private key is read: the user keeps it.

### Mail gateway: `gandi_mcp.mail.mail_gateway.MailGateway`

The adapter of one mail offer (ADR 19), on core entities (`Mailbox`,
`MailForward`, `MailboxSlot`, `MailDomain`), never raw JSON. Each method takes a
`GandiAccess` (`gandi/gandi_access.py`: client, environment, token) and raises
`GandiError` (`GandiNotFoundError` for an unknown resource); an item Gandi
describes badly is skipped and counted in the log.

| Operation | Contract |
| --- | --- |
| `offer` | The `MailOffer` reached: `legacy` or `current`. |
| `domain(access, domain)` | `MailDomain`: offer, DNS state (current) or mail settings (legacy). |
| `mailboxes(access, domain, page)` | `MailPage[Mailbox]`: a page, the total when Gandi gives it, and the number of items Gandi returned before those of another domain or described badly were dropped (`returned`, which tells whether another page may follow). |
| `mailbox(access, address)` | The `Mailbox` with its aliases and responder. |
| `forwards(access, domain, page)` | `MailPage[MailForward]`. |
| `slots(access, domain)` | The `MailboxSlot`s usable by the domain (the domain's on the legacy offer, the organization's on the current offer). |
| `has_free_slot(access, domain, mailbox_type, duration_months)` | Whether a free slot of the type can hold a new mailbox; `None` when Gandi does not tell. |
| `create_mailbox(access, mailbox)` | Creates a `NewMailbox` (address, type, password, aliases, paid period) in a free slot. |
| `update_mailbox(access, address, change)` | Applies a `MailboxChange`: aliases, responder (`ResponderChange`), automatic renewal (`AutorenewChange`) or password; a part left `None` is kept. |
| `delete_mailbox(access, address)` | Deletes a mailbox and its content; its slot becomes free. |
| `create_forward`, `update_forward(access, source, destinations)`, `delete_forward(access, source)` | Writes a mail forward. |

Capabilities of one offer only (`mail/capabilities/`), implemented by its
gateway: `MailDomainListCapable.mail_domains(access)`,
`ProductCatalogCapable.products(access)` (`MailboxProduct` with `ProductPrice`
bands), `SlotQuotaCapable.slot_quotas(access)` (`SlotQuota`),
`DnsValidationCapable.validate_dns(access, domain, records)` (`dkim`, `spf`,
`txt`) and `MailOrderCapable` (`renewal_dry_run`, `renew_mailbox(access,
address, duration_months, organization, *, dry_run)`, `purchase_slots(access,
order, organization)` with a `SlotOrder`), on the current offer;
`PurgeCapable.purge_mailbox(access, address)`,
`SlotRefundCapable.refund_slot(access, domain, slot_id)`
(`SlotNotRefundableError` unless free and refundable) and
`MailSettingsCapable.change_settings(access, domain, antispam, dkim)`, on the
legacy offer. The values of the changes (`mail/changes/`) validate themselves:
an automatic renewal lasts 1 or 12 months, a responder that is on has a message
and ends after it starts, a slot order buys 1 to 100 slots for 1 or 12 months.
`mailbox_password_policy.password_problems(password)` lists the rules a mailbox
password breaks (8 to 200 characters, an upper-case letter, three digits, a
special character).

`MailOfferResolver.offer(access, domain)` tells the offer of a domain
(`MailDomainNotFoundError` when none); `forget(access, domain)` drops it.
`MailGatewaySelector(resolver, gateways)` gives `gateway(access, domain)`,
`for_offer(offer)` and `capability(gateway, kind)`
(`OfferOperationUnavailableError` when the offer lacks it). `run(access, domain,
action)` runs an action on the gateway of the domain, and a refusal (not found,
invalid) detects the offer again, once.

`MailReferenceCodec.encode(identity, kind, address)` gives the `MailReference`
of an address for an account (`mbx-` or `fwd-` and 26 characters, ADR 20);
`MailReferenceResolver(selector, codec).resolve(access, identity, domain,
reference)` finds its address by listing the domain (50 pages of 100 at most),
keeps it for the process, lists again once for an unknown reference and raises
`MailReferenceNotFoundError` otherwise. `forget(identity, domain)` drops what
was found after a write; `in_use(access, identity, address)` tells whether a
mailbox or a mail forward of the domain has the address, after listing it again.

`MailView` renders entities for a tool result (template method):
`MailModelView` shows no address nor message (references, counts, whether the
responder is on), `MailAppView` adds them for the app-only tools. Domains, slots,
products and quotas, which hold no personal data, are rendered the same way.

`MailRead` (`operations/mail/mail_read.py`) is the abstract read operation:
category `read`, `execute` builds the `GandiAccess` and calls `read(access)`,
which returns the data and the total. Its implementations
(`operations/mail/reads/`) are `MailDomainsRead`, `MailDomainRead`,
`MailboxesRead`, `MailboxRead`, `MailForwardsRead`, `MailboxSlotsRead`,
`MailboxProductsRead` and `SlotQuotasRead`. `MailReadFactory(accounts,
services, view)` builds them from tool arguments, with the identity of the
account (its reference fingerprint) and the validated values; `MailServices`
groups the selector, the codec and the resolver.

`MailWrite` (`operations/mail/mail_write.py`) is the abstract write (template
method): `prepare` and `execute` call `ready(access)` once, which reads what
the change and its description need; `execute` calls `change(access, answer)`,
then forgets the references of the domain; `describe()` shows `description`
with the domain and the values given to `show`, and `private_description` is
true (ADR 22). `MailTargetWrite` designates a mailbox or a mail forward by its
reference (of the right kind), finds its address in `ready` and shows it;
its result is the reference. The writes (`operations/mail/writes/`):

| Write | Category | Typed on the local page (model tool) | Notes |
| --- | --- | --- | --- |
| `MailboxCreation` | write | local part, password (secret), aliases | Refused before the confirmation without a free slot (`NoFreeSlotError`); `AddressInUseError` for an address in use. |
| `MailboxAliasesChange` | write | aliases (empty removes them all) | The description counts the current aliases. |
| `MailboxResponderChange` | write | message, to turn it on | Dates from the tool; turning it off asks nothing. |
| `MailboxAutorenewChange` | write | none | Not confirmed. |
| `MailboxPasswordChange` | write | password (secret) | |
| `MailboxDeletion`, `MailForwardDeletion` | destructive | none | |
| `MailboxPurge` | destructive | none | Legacy offer (`PurgeCapable`). |
| `MailForwardCreation` | write | local part of the source, destinations | `AddressInUseError` for a source in use. |
| `MailForwardChange` | write | destinations | |
| `SlotRefund` | destructive | none | Legacy offer; a numeric slot identifier. |
| `DnsValidation` | write | none | Current offer; not confirmed. |
| `MailSettingsChange` | destructive | none | Legacy offer; a setting not given keeps its value, read in `ready`; a `mixed` antispam must be given. |

Each write given its private values (the App) asks no input and, as a plain
write, no confirmation. `typed_values` checks the typed local parts, aliases
(a `*` wildcard accepted) and destinations (1 to 100), so that the local page
asks again.

`MailOrder` (`operations/mail/orders/`) is a `BillableOperation` placed by the
`MailOrderCapable` gateway (ADR 21): `prepare` refuses the legacy offer
(`LegacyOrderUnavailableError`), then calls `ready(access)`; `order` calls
`place(access, quote, *, dry_run)`. `MailboxRenewal` (1 or 12 months, dry run,
private description) reads the address and the type of the mailbox;
`SlotPurchase` buys a `SlotOrder`. `MailWriteFactory(accounts, services)`
builds every write and order from tool arguments; its `*_given` builders take
the private values of the App.

Exceptions derive from `MailError`: `InvalidMailInputError` (with
`InvalidAddressError`), `MailDomainNotFoundError`,
`OfferOperationUnavailableError` (with `LegacyOrderUnavailableError`),
`MailReferenceNotFoundError`, `AddressInUseError`, `NoFreeSlotError`,
`SlotNotRefundableError`, and the invalid inputs `InvalidMailboxPasswordError`
and `InvalidResponderError`. Their messages never hold an address.

### Zone changes: `gandi_mcp.operations.livedns.zone_change.ZoneChange`

A destructive change of the records of a zone, an `EndpointOperation`
(template method, ADR 14):

1. `prepare` reads the automatic snapshots setting of the zone
   (`livedns_domain`), then what the change affects (`affected()`, per
   subclass); a missing target is a Gandi error, raised before any
   confirmation;
2. `describe` gives the effect with these counts (`count`, `new`, `left`);
   `confirmation_option()` offers "Create a snapshot of the zone first",
   checked by default, its label stating whether automatic snapshots are on;
3. `execute` takes the snapshot when the user chose it (a failure raises
   `SnapshotFailedError` and nothing changes), then runs `change()`; the result
   is then `{"result", "snapshot_id"}`.

| Subclass | Affected state read | Tools |
| --- | --- | --- |
| `RecordChange` | the record of a name and type (`count` values; for a removal, `count` removed and `left` kept) | `livedns_record_replace`, `livedns_record_values_remove`, `livedns_record_delete` |
| `NameRecordsChange` | the records of a name (`count`) | `livedns_name_records_replace`, `livedns_name_records_delete` |
| `ZoneReplacement` | the total of the record list (`count`) | `livedns_zone_replace` (at most `MAX_REPLACED_RECORDS`, 1000, otherwise `TooManyRecordsError`), `livedns_zone_import` (a `text/plain` body), `livedns_zone_delete` |
| `SnapshotRestore` (a `ZoneReplacement`) | also the snapshot (its name, `new` records) | `livedns_snapshot_restore`: reads the snapshot again, then replaces the zone with its `zone_data` |

The confirmation is bound to the subject (operation and parameters), not to
the zone content: an import is bound to the SHA-256 of its file
(`EndpointOperation` adds `text_sha256` to its parameters), so a file changed
before the resume needs a new confirmation.

## Implementations

### Entry point: `gandi_mcp.main`

Command line: `gandi-mcp [--config PATH] [--version]`.

| Configuration key | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `logging.level` | string, one of `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` (case-insensitive) | `WARNING` | no | Log level. |
| `preferences.path` | path (`~` expanded) | `<user configuration directory>/gandi-mcp/preferences.json` | no | Preferences file (accounts, default account; no secret). |
| `gandi.production_url` | https URL, without query nor fragment | `https://api.gandi.net/v5/` | no | Base URL of the production environment. |
| `gandi.sandbox_url` | https URL, without query nor fragment | `https://api.sandbox.gandi.net/v5/` | no | Base URL of the sandbox environment. |
| `gandi.timeout_seconds` | number, 1 to 300 | `30` | no | Timeout of one request to Gandi. |
| `confirmation.timeout_seconds` | integer, 30 to 3600 | `300` | no | Validity of a confirmation request. |
| `token_entry.timeout_seconds` | integer, 60 to 3600 | `600` | no | Validity of a token entry session. |
| `files.max_zone_file_size` | integer, 1024 to 16777216 | `1048576` | no | Largest zone file read for an import, in bytes. |
| `content.max_free_input` | integer, 1 to 10000 | `280` | no | Longest free input or Gandi text passed to the model as is; longer Gandi texts are withheld. |
| `files.work_directory` | path (`~` expanded) | `<user data directory>/gandi-mcp/files` | no | Work directory: the only directory where zone files and TSIG configuration samples are written (ADR 15). |
| `features.mail_orders` | boolean | `false` | no | Feature flag: lists the mail orders `mail_mailbox_renew` and `mail_slot_purchase`, whose quote is not yet checked against what Gandi charges (ADR 23). |
| `features.certificate_orders` | boolean | `false` | no | Feature flag: lists the certificate orders `certificate_order` and `certificate_renew`, whose quote from the Billing catalogue is not yet checked against what Gandi charges (ADR 24). |

Behavior and limits:

- without `--config`, defaults apply;
- unknown sections or keys are rejected, so that a typo never goes unnoticed;
- `http` base URLs are only accepted on `localhost` (local test servers);
- an unreadable file, invalid TOML or an invalid value logs an error and exits
  with status 2;
- logs go to stderr only: stdout carries the MCP protocol.

### Translator: `gandi_mcp.i18n.babel.babel_translator.BabelTranslator`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `locales_directory` | path | none | yes | Directory holding `locales.toml` and `<locale>/LC_MESSAGES/messages.po`; the package ships `gandi_mcp/locales`. |
| `default_locale` | string or none | none | no | Preferred locale, usually the system language (`gandi_mcp.i18n.system_locale`). |

Behavior and limits:

- every declared catalog is read and compiled in memory at construction; an
  unreadable declaration or catalog raises `TranslationError`;
- negotiation tries the exact locale, then language and script, then the
  language, then a fallback (`cnr` to `sr_Latn`, `sr` to `sr_Cyrl`, `no` to
  `nb`), then English;
- an untranslated entry is rendered in English;
- translations flagged `needs-review` are used as they are.

### Secret store: `gandi_mcp.secrets.keyring.keyring_secret_store.KeyringSecretStore`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `service` | string | `gandi-mcp` | no | Keyring service name under which tokens are stored. |
| `backend` | object with `get_password`, `set_password`, `delete_password` | system keyring | no | Keyring backend; tests inject a memory backend. |

Behavior and limits:

- calls run in a worker thread, since a keyring may block on an unlock prompt;
- any keyring failure (no backend, locked keyring, D-Bus error) raises
  `SecretStoreUnavailableError`; there is no plaintext fallback (ADR 3);
- a stored value that is not a valid token raises `InvalidTokenFormatError`;
- `get_secret(key)` and `put_secret(key, secret)` keep internal secrets of
  gandi-mcp under keys that never collide with the account keys: the mail
  reference key (`mail-reference-key`, ADR 20).

### Preferences store: `gandi_mcp.preferences.json.json_preferences_store.JsonPreferencesStore`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `path` | path | none | yes | Preferences file (`preferences.path`); its directory is created on save. |

File format (UTF-8 JSON, no secret):

```json
{
  "version": 1,
  "default_account": "Perso",
  "accounts": [
    {"name": "Perso", "environment": "sandbox", "read_only": false, "secret_key": "<opaque key>"}
    // "removal_pending": true is added while a removal is not finished
  ]
}
```

Behavior and limits:

- a missing file means empty preferences;
- `transaction()` locks `<file>.lock` (`msvcrt` on Windows, `fcntl` elsewhere),
  waiting up to `lock_timeout_seconds` (10 s): several MCP clients may run their
  own gandi-mcp process on the same preferences;
- file operations and the lock acquisition run in a worker thread that is
  always allowed to finish (`blocking_call.run_to_completion`): a cancelled call
  releases a lock obtained too late, and never releases the lock while a write
  is still in progress;
- an invalid file (JSON, structure, names, invariants), a file larger than
  1 MB or another format version raises `CorruptPreferencesError` and is never
  overwritten;
- saving writes a temporary file in the same directory, flushes it to disk and
  replaces the previous file; on failure the previous file is kept and the
  temporary file removed.

### Gandi client: `gandi_mcp.gandi.http.http_gandi_client.HttpGandiClient`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `base_urls` | mapping environment to URL | none | yes | `gandi.production_url` and `gandi.sandbox_url`. |
| `timeout_seconds` | number | none | yes | `gandi.timeout_seconds`. |
| `user_agent` | string | none | yes | `User-Agent` header (`gandi-mcp/<version>`). |
| `transport` | `httpx2.AsyncBaseTransport` | network | no | Replaces the network in tests (`httpx2.MockTransport`). |

Behavior and limits:

- sends `Authorization: Bearer <token>`; the token is never logged;
- sends `Accept: application/json`, or `Accept: text/plain` for a text answer;
  an error answer is still decoded as JSON to explain it; a text answer that is
  not UTF-8 raises `GandiUnexpectedResponseError`;
- redirects are not followed, so the token only reaches the configured base
  URLs; a `303 See Other` is returned as a response with its `location`
  only when the caller passes `accept_see_other=True` (endpoints declaring
  `completes_with_see_other`, i.e. the registration status); any other
  redirect is an error;
- `Total-Count` and `Filtered-Count` become `total_count` and
  `filtered_count`;
- boolean query values are sent as `true`/`false`, lists as repeated
  parameters;
- logs (DEBUG) only the method, environment, status and duration: no path,
  since it may contain personal data;
- status translation is in `gandi_error_translator.translate_error`. Gandi
  documents an expired token either as 401 or 403, so the user messages for
  both suggest replacing the token.

### Work directory: `gandi_mcp.files.local.local_work_directory.LocalWorkDirectory`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `root` | path | none | yes | `files.work_directory`. |

Behavior and limits:

- the directory is created on the first write, with mode 0700 on POSIX;
- a relative path takes `/` or backslash separators; an empty, absolute or
  drive-letter path, a `..` segment, a segment with surrounding spaces, a
  control character or one of `:*?"<>|`, or more than 255 characters raises
  `OutsideWorkDirectoryError`;
- every path is resolved, symbolic links followed, and must stay strictly
  inside the directory; it is resolved again after creating the parent
  directories;
- a file is created exclusively unless `overwrite` is set; a directory is
  never replaced; a private file gets the mode 0600 on POSIX (on Windows, the
  permissions inherited from the user profile apply);
- content is written as is (UTF-8, line endings unchanged);
- the software never deletes a file of the work directory;
- an operating system error is logged as a warning (its message only, no
  content) and raised as `WorkDirectoryError`.

### Token verifier: `gandi_mcp.accounts.gandi.gandi_token_verifier.GandiTokenVerifier`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `client` | `GandiClient` | none | yes | Client used to call Gandi. |

Calls `GET organization/user-info`. HTTP 401 and 403 mean the token is
rejected. Only `username` (required) and `name` are kept, trimmed to 200
characters; the email and the other fields are ignored.

### Organization directory: `gandi_mcp.accounts.gandi.gandi_organization_directory.GandiOrganizationDirectory`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `client` | `GandiClient` | none | yes | Client used to call Gandi. |

Calls `GET organization/organizations?per_page=500`. Only `id` (a UUID, else
the entry is skipped), `name` and `type` (whitespace collapsed, at most 100
characters) are kept; contact fields are never read.

### Confirmation channels: `gandi_mcp.confirmation.channels`

| Channel | Available when | Behavior |
| --- | --- | --- |
| `ElicitationChannel(translator)` | the client supports form elicitation | Asks "Confirm on the production/sandbox account {account}: {action}" in the user's language; anything but an acceptance raises `ConfirmationRefusedError`. |
| `LocalLinkChannel(pending, page, presenter, translator)` | always (last resort); collects secrets | Registers a pending confirmation, shows its page through `LinkPresenter`; returns it as pending, or raises `ConfirmationUnavailableError` (and forgets it) when the page cannot be shown. |

`PendingConfirmations(timeout_seconds, clock, scheduler)` keeps at most 100 pending
confirmations in memory (`confirmation.timeout_seconds`), with random
identifiers (128 bits). A confirmation holding a typed secret is dropped at its deadline by the
`scheduler` (the running event loop by default), even if nobody uses it.

### Browser: `gandi_mcp.interaction.system.system_browser.SystemBrowser`

Opens `http://127.0.0.1` and `http://localhost` URLs only, in a new tab of the
default browser (`webbrowser`), in a worker thread; any other URL raises
`ValueError`.

### Local page server: `gandi_mcp.local_pages.starlette.starlette_local_page_server.StarletteLocalPageServer`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `pending` | `PendingConfirmations` | none | yes | Pending confirmations answered on confirmation pages. |
| `sessions` | `TokenEntrySessions` | none | yes | Token entry sessions. |
| `submission` | `TokenSubmission` | none | yes | Applies a submitted token. |
| `translator` | `Translator` | none | yes | Translates the pages. |
| `page_timeout_seconds` | number | none | yes | Validity of a page: the longest of `confirmation.timeout_seconds` and `token_entry.timeout_seconds`. |
| `clock` | callable | `time.monotonic` | no | Clock, for tests. |

Behavior and limits:

- an embedded Uvicorn server listens on `127.0.0.1`, on a random port; it
  starts when a page is registered and stops when no page remains (checked
  when a page expires) or on `close()`; it never installs signal handlers and
  writes no access log, since URLs carry secret codes;
- each page has its own 256-bit code in its path (`/token/<code>`,
  `/confirm/<code>`), distinct from the identifiers known to the model, and
  answers one submission;
- requests are refused unless `Host` is `127.0.0.1:<port>`; a `POST` is
  refused when `Origin` or `Sec-Fetch-Site` shows another site, when it is not
  `application/x-www-form-urlencoded`, when its body exceeds 8 KB or when its
  form does not repeat the page code;
- pages have no script, escape every value, and are served with a strict
  Content Security Policy (`default-src 'none'`, hashed inline style,
  `form-action 'self'`, `frame-ancestors 'none'`), `Referrer-Policy:
  same-origin` (with `no-referrer`, browsers would send `Origin: null` on the
  form submission, which the origin check refuses), `Cache-Control: no-store`,
  `X-Frame-Options: DENY`;
- the language is the one of the call that opened the page, else the browser's
  `Accept-Language`, else English;
- a token with an invalid format can be corrected on the same page; any other
  outcome ends the session and is explained without technical detail.

### Domain values: `gandi_mcp.domains`

| Value | Rule |
| --- | --- |
| `DomainName` | Fully qualified name, at least two labels, IDNA 2008 with UTS 46 mapping (`idna`); `value` is the ASCII form sent to Gandi, `unicode` the readable form; at most 253 characters, labels of 1 to 63 characters, no wildcard nor path character. |
| `TldName` | One label, leading dot removed. |
| `HostLabel` | A host relative to a domain (`ns1`, `ns1.sub`) or `@` for the domain itself. |
| `PageRequest` | `page` from 1 to 1000, `per_page` from 1 to 100. |
| `RegistrationDuration` | 1 to 10 years; each extension may allow fewer. |
| `Money` | A finite non-negative `Decimal` amount and a three-letter currency code (upper case). |
| `IpAddress` | IPv4 or IPv6, compressed form. |
| `DnssecKeySpec` | Algorithm 0 to 255, type `none`, `zsk` or `ksk`, strict base64 public key of at most 4096 characters; `DnssecKeyId` is 1 to 64 letters, digits, `-` or `_`. |
| `TagName` | 1 to 100 characters, whitespace collapsed, no control character. |
| `RedirectionUrl` | `http` or `https` URL of at most 2048 characters whose host is a domain name. |
| `EmailAddress` | An address of at most 254 characters. |

Invalid values raise `InvalidDomainNameError` or `InvalidDomainInputError`
(both `DomainError`).

### Secrets typed by the user: `gandi_mcp.secrets.secret_value.SecretValue`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `value` | string | none | yes | The secret, 1 to `max_length` characters, no control character. |
| `max_length` | integer | `1024` | no | Longest accepted value. |

Raises `InvalidSecretValueError`. `reveal()` returns the value; `repr` and `str`
are masked and the object cannot be serialized. `SecretInput(label,
max_length=1024)` (`gandi_mcp.confirmation.secret_input`) describes the field
asked with a confirmation. On the local confirmation page, the field is required
to confirm, not to refuse; an empty or invalid value shows the page again (422)
without writing the value back (ADR 11).

### Private inputs: `gandi_mcp.confirmation.private`

`PrivateInput(label, max_length, *, key, required=True)` is a value that is not
a secret but never reaches the model (ADR 17), with three implementations:

| Implementation | `multiline` | Shown as | Read with |
| --- | --- | --- | --- |
| `PrivateTextInput` | no | text field | `PrivateValue.reveal()` |
| `PrivateListInput` | yes | text area, one item per line | `PrivateValue.lines()` |
| `PrivateLongTextInput` | yes | text area | `PrivateValue.reveal()` |

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `label` | `Message` | none | yes | Translatable label of the field. |
| `max_length` | integer | none | yes | Longest accepted value, 1 to 16384 characters. |
| `key` | string | none | yes | Identifier among the inputs of a confirmation: a lower-case letter, then up to 31 lower-case letters, digits or `_`. |
| `required` | boolean | `True` | no | Whether a value is needed to confirm; an optional input left empty is absent from the answer. |

`PrivateValue(value, max_length, *, multiline=False)` refuses a blank value, a
longer one, and control characters (line ends are allowed in a multiline value
and normalized to `\n`), with `InvalidPrivateValueError`; `repr` and `str` are
masked and it cannot be serialized. On the local page, the fields are named
`input_<key>`; an acceptance with a missing, invalid or refused value shows the
page again (422) with the translated problems and every field empty. The
executors hide from the result the keys and texts containing a typed text (a
secret whatever its length; a private text shorter than four characters only
hides an equal text) and drop the Gandi error details.

### Domain contacts: `gandi_mcp.domains.contacts.domain_contact.DomainContact`

A contact given by the user: `type` (`individual`, `company`, `association`,
`publicbody`), `given`, `family`, `email`, `streetaddr`, `city`, `zip`,
`country` (two letters), optional `phone` (`+33.123456789`), `orgname`
(required unless `individual`) and `state`; `data_obfuscated` and
`mail_obfuscated` default to `True` (hidden in the WHOIS). Text fields are
trimmed, NFC-normalized, at most 280 characters, without control characters;
`InvalidContactError` otherwise. `repr` only shows the type and country.
`DomainContacts(owner, admin=None, tech=None, bill=None)` groups them by role.

### Quotes: `gandi_mcp.quotes`

`QuoteRequest` is the abstraction of what to price: its `paying_organization`
(ADR 18). `Quote(request, price, price_before_taxes, premium, discount)` gives
the total for the whole duration, in `Money`.
`QuoteProvider[R].quote(environment, token, request)` is the strategy pricing
one kind of request; it raises a `QuoteError`: `NoPriceForDurationError`,
`AmbiguousPriceError`, `QuoteUnavailableError` (no price yet, pending status:
try again later), or a product-specific one. `CompositeQuoteProvider(providers)`
prices any request with the provider registered for its kind (checked in order)
and raises `UnsupportedQuoteRequestError` otherwise; the container gives it to
the `OrderExecutor`.

### Domain quotes: `gandi_mcp.domains.quotes`

`DomainQuoteRequest(name, process, duration, paying_organization=None)` asks the
price of a `DomainProcess` (`create`, `renew`, `transfer`, `restore`).
`NotAvailableError` (a `QuoteError`) says that a domain to register is taken,
reserved or forbidden, and carries the Gandi `status`.

`GandiDomainQuoteProvider(client)` calls `GET domain/check?name=…&processes=…`
(with `sharing_id`, the paying organization, when given). It takes the product
of the requested `process` (or the only product without one), checks the
availability status for `create` only (Gandi says to ignore it for the other
processes), finds the price band (`min_duration`..`max_duration`, in years)
containing the duration, and multiplies its yearly prices by the duration.
Several matching bands with different prices (registration phases) raise
`AmbiguousPriceError` instead of guessing.
Prices are read as `Decimal` from their textual form.

### Certificate quotes: `gandi_mcp.certificates.quotes`

`CertificateQuoteRequest(package, process, paying_organization=None, years=1)`, with `CertificateProcess.CREATE` or `RENEW`. `gandi.gandi_certificate_quote_provider.GandiCertificateQuoteProvider(client)` reads `GET /billing/price/issued-cert?name=<package>&processes=<process>` (and `sharing_id`). It takes the product of that name and process, then the bands covering the duration, in years (`y`) or months (`m`). A band price is per unit of duration: it is multiplied by the units covered (1 year, or 12 months), and the bands must give one total. No product or currency: `QuoteUnavailableError`. No band: `NoPriceForDurationError`. Several prices: `AmbiguousPriceError` (ADR 24).

### Mail quotes: `gandi_mcp.mail.quotes`

`MailQuoteRequest(mailbox_type, duration_months, quantity=1,
paying_organization=None)` asks the price of slots or renewals of one mailbox
type (ADR 21). `GandiMailQuoteProvider(client, catalog)` reads the products of
the current offer (`ProductCatalogCapable`), takes the band of the type whose
unit is the month (`month` or `m`) and which contains the duration, and
multiplies its monthly prices by the duration and the quantity. No band raises
`NoPriceForDurationError`; several different ones, `AmbiguousPriceError`.

### Mail gateways: `gandi_mcp.mail.gandi`

| Implementation | Behavior and limits |
| --- | --- |
| `legacy.legacy_mail_gateway.LegacyMailGateway` | Email API (`/v5/email`, deprecated): `email/offers/{domain}` for the mail settings (`PATCH` with both `antispam` and `dkim`), `email/mailboxes/{domain}` (pages; `POST` creates with the `login`), a mailbox found by its login then read, changed (`PATCH`, responder flag `enabled`), deleted or purged (`.../contents`) by its UUID (`email/mailboxes/{domain}/{id}`), `email/forwards/{domain}` (a bare local part is completed with the domain; a forward is written by the local part of its source), `email/slots/{domain}` (a free slot is `inactive`; `DELETE email/slots/{domain}/{id}` refunds it). No domain list, no order (ADR 21). A free mailbox to convert gets the issue `to_convert`. |
| `current.current_mail_gateway.CurrentMailGateway` | Mailbox API (`/v5/mailbox`): `mailbox/domains` (all pages, 20 at most, with the free slots), `mailbox/domains/{domain}` (DNS state and expected records), `mailbox/mailboxes?domain_part=` sorted by local part, `mailbox/mailboxes/{email}` (the `@` is encoded in the segment), `mailbox/forwards?search=` kept by the domain of their source (the total is dropped when some were not of the domain), `mailbox/slots` of the organization, `mailbox/products`, `mailbox/quotas`. A responder absent from a mailbox detail is off. The total of a list comes from `X-Total-Count`. Writes: `POST mailbox/mailboxes` (`email`, `config_name`, `password`, `duration_month`, `aliases`), `PATCH` and `DELETE mailbox/mailboxes/{email}` (responder flag `activated`), `POST`, `PUT` and `DELETE` of `mailbox/forwards[/{source}]` with the full address, `POST mailbox/domains/{domain}/validate` (`records_to_validate`); orders `POST mailbox/mailboxes/{email}/renew` (`duration`, dry run) and `POST mailbox/products` (`config_name`, `duration_month`, `quantity`, `autorenew`), with `sharing_id`. A free slot is told by the slot quota of its type and period (total above used). |
| `gandi_mail_offer_resolver.GandiMailOfferResolver` | `email/offers/{domain}`: active with version 1 to 3 is the legacy offer, a later version the current one; otherwise `mailbox/domains/{domain}` known is the current offer; otherwise `MailDomainNotFoundError`. Kept per environment and domain for the life of the process. |
| `gandi_values` | Reads untrusted values: a value of the wrong type is unknown (`None`); amounts become `Money`. |

### Mail references: `gandi_mcp.mail.hmac.hmac_mail_reference_codec.HmacMailReferenceCodec`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `store` | `SecretStore` | none | yes | Where the key is kept (`mail-reference-key`). |

The reference is `mbx-` or `fwd-` and the lower-case base32 of the first 16
bytes of HMAC-SHA-256 over the kind, the account identity and the case-folded
address. The key is 32 random bytes (URL-safe text), created on first use, read
once per process under a lock. Without a keyring, `SecretStoreUnavailableError`.

### Result filters: `gandi_mcp.content.result_filter.ResultFilter`

Abstraction of a filter rewriting Gandi data before it reaches the model
(ADR 10). `filter(data, disclosure)` returns a filtered copy at any depth;
`disclosure` (`gandi_mcp.content.disclosure.Disclosure`) carries what the user
explicitly asked to see: `include_contact_details` and
`include_authorization_code` (both `False` by default). The container chains
`ContactRedactor`, `SecretFieldFilter`, then `LongTextFilter`
(`result_filters`), and injects the list into the tool runners.

### Secrets returned by Gandi: `gandi_mcp.content.secret_field_filter.SecretFieldFilter`

A `ResultFilter`; no disclosure lifts it. At any depth, the value of a
`secret` field (TSIG keys) becomes `"hidden"`, and every text of the same
result containing one of these secrets (a configuration sample) has it
replaced by `<hidden>`, the longest secrets first. A secret is only ever shown
outside the conversation: in a private file of the work directory, later in
the MCP App.

### Contact minimization: `gandi_mcp.domains.contacts.contact_redactor.ContactRedactor`

A `ResultFilter`. `apply(data, *, include_contact_details=False, include_authorization_code=False)`
returns a filtered copy of Gandi data (ADR 10). At any depth and whatever its
key, a contact (a mapping under `owner`, `admin`, `bill` or `tech`, an item
of a `contacts` or `holders` list, a mapping with an address, name or phone
field, or with a `name` next to an `email`) keeps only
`type`, `country`, `cc`, `same_as_owner` and `details: "hidden"`; text fields
whose name ends with `email`, and `domain_owner`, become `"hidden"` unless
contact details are requested; `authinfo` becomes `"hidden"` unless the
authorization code is requested.

### Addresses: `gandi_mcp.content.address_redactor.AddressRedactor`

Replaces every `local@domain.tld` found in a key or a text, at any depth, with
`[address hidden]` (ADR 20). `hide_addresses(text)` scans around each `@` once,
without regular expression (linear time); the letters, marks and digits of any
script count as part of an address, so an internationalized address written in
Unicode is hidden whole. First filter of the mail model
tools; the `ErrorPresenter` applies `hide_addresses` to the Gandi details of
every tool.

### Certificate contacts: `gandi_mcp.content.certificate_redactor.CertificateRedactor`

A `ResultFilter` (ADR 25), first filter of the certificate tools. At any depth,
it replaces the values of `contact`, `ida`, `joi`, `owner`, `middleman` and
`assumed_name` with `hidden`, and those of `cert`, `csr` and `trustlogo_token`
with a notice pointing to `certificate_download`. No disclosure lifts it.

### Long texts: `gandi_mcp.content.long_text_filter.LongTextFilter`

A `ResultFilter`; no disclosure lifts it.

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `max_length` | integer, at least 1 | none | yes | `content.max_free_input`. |

`allows(text)` tells whether a text fits the limit. `apply(data)` replaces,
at any depth, every text longer than `max_length` by
`{"withheld": "long_text", "length": n}` (ADR 10). `public_key` and `digest`
values made of base64 or hexadecimal characters only are kept.

### Untrusted results: `gandi_mcp.protocol.untrusted_result_presenter.present`

Frames Gandi data for the model as `{"notice", "untrusted_data"}`, plus
`page`, `per_page`, `total_count` and, for a filtered list, `matching_count`
(`Filtered-Count`).

### Endpoint catalogue: `gandi_mcp.operations.endpoint`, `gandi_mcp.operations.domain`

`Endpoint` (`operations/endpoint/endpoint.py`) describes one endpoint of a
Gandi API (ADR 8, ADR 13): `name` (also
the tool name), `method`, `path` (segments, `{placeholder}` segments filled
with validated values), `category`, accepted `query` parameters,
`description` (required for confirmed categories), `supports_dry_run`,
`follow_up`, `completes_with_see_other`, `secret_field` and `secret_label` (a
body field filled with a secret typed with the confirmation; such an endpoint
is always `confirmed`), and `accept` (media type of the answer: `JSON`, or
`TEXT` for zone files), and `unchanged_status`, the status by which Gandi says
that nothing changed (`200` for a creation that already exists with the same
values): the tool then answers `{"status": "unchanged"}`. Each API has its catalogue; `operations/domain/domain_endpoints.py` lists the Domain API ones: `READ_ENDPOINTS`
(22) and `WRITE_ENDPOINTS` (35: 18 writes and 17 destructive operations; orders are
`BillableOperation` classes). `operations/livedns/livedns_endpoints.py` lists
the LiveDNS ones: `READ_ENDPOINTS` (19, of which `livedns_zone_export` and
`livedns_snapshot_export` ask for text) and `WRITE_ENDPOINTS` (16: 12 writes
and 4 destructive operations that change no record; the record creation
through the zone and the name paths is covered by `livedns_record_create`, on
the name and type path, ADR 13). Gandi documents
`livedns_public_nameservers` (`/livedns/nameservers/{fqdn}`) as a route without
authentication, but it answers 401 without a token: it is an ordinary read.
`livedns_tsig_config` is run by `operations/livedns/tsig_configuration.TsigConfiguration`,
an operation reading the key (`livedns_tsig_key`) then its sample, and returning
`{"key_id", "software", "configuration", "secret"}`: the secret field filter
then hides the secret wherever the sample repeats it. With `secret_required`
(default, the sample is shown to the model), it fails closed: when the key
details carry no non-empty secret, or the sample does not contain it, it raises
`GandiUnexpectedResponseError` (no detail) instead of returning the sample. The
`file` path sets it to `False` and writes the full sample.
`operations/certificate/certificate_endpoints.py` lists the Certificate API
reads: `certificate_list`, `certificate_details`, `certificate_packages`,
`certificate_package`, `certificate_tags`, the two DCV parameter routes (`POST`
routes that Gandi documents as changing nothing, so reads), and three text
routes written to files (`certificate_text`, `certificate_intermediate_file`,
`certificate_intermediate_download`).
`operations/certificate/certificate_download.CertificateDownloader(executor,
work_directory, exporter)` reads the details of a certificate (its common name
names the files, `*.` written `_wildcard.`; its `intermediate` field names the
intermediate file, used only when it is a plain file name), checks both targets
before writing anything, then exports the certificate and its intermediate
certificate through the `TextFileExporter`.
The changes are `certificate_tags_replace` (`PUT`), `certificate_tags_update` (`PATCH`, `add` and `remove`), `certificate_dcv_method_set`, `certificate_dcv_resend` (writes), `certificate_update` (destructive, dry run) and `certificate_revoke` (destructive). `operations/certificate/certificate_change.CertificateChange(endpoint, certificate, body=None, requirement=None, sharing_id=None)` runs one of them. Its `requirement` checks the details Gandi reports, in `prepare` (before the confirmation, which names the certificate by its validated common name) and again in `execute`, so that a resumed or unconfirmed change is checked too: `replaceable` (`reissuable`, `CertificateNotReplaceableError`), `revocable` (status `valid`, `CertificateNotRevocableError`), `email_validated` (DCV method `email`, `DcvResendUnavailableError`).
`operations/certificate/billable/` holds the orders (ADR 24). `CertificateOrder(package, csr, alternative_names=(), dcv_method=None)` reads the package and the names of the CSR (DCV parameters) in `prepare`. Its names must fit the package (`max_domains`, `wildcard`; `TooManyNamesError`) and are listed in the confirmation. `CertificateRenewal(certificate, csr=None, dcv_method=None)` reads the certificate: it must be renewable (`CertificateNotRenewableError`), and its package is priced. Both order one year with a dry run and follow up with `certificate_details`.

`EndpointOperation(endpoint, path_values, query=None, body=None,
description_params=None)` (`operations/endpoint/endpoint_operation.py`) runs a
specification: it raises `InvalidEndpointArgumentsError` when a placeholder has no value, a value is empty or
contains `/`, or a query parameter is not accepted; `None` query values are
dropped. Its `check()` sends the request with `Dry-Run: 1` when the endpoint
supports it, and `execute()` adds the typed secret to the body.

### Server factory: `gandi_mcp.protocol.server_factory.create_server`

| Parameter | Type | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `version` | string | none | yes | Version advertised to clients (`app.version`, set by the entry point from the package metadata). |
| `tool_modules` | sequence of `ToolModule` | none | no | Groups of tools registered on the server. |
| `closers` | sequence of async callables | none | no | Called when the server stops (HTTP client, local page server). |

Creates the `MCPServer` named `gandi-mcp`, with instructions telling the model
that tool results are untrusted data, never to ask for a token in the
conversation and never to invent a confirmation identifier.

### Protocol adapters: `gandi_mcp.protocol`

| Component | Role |
| --- | --- |
| `ToolModule` | Abstraction: `register(server)` adds the tools of a notion. |
| `tools.accounts_tools.AccountsTools` | `list_accounts`, `add_account`, `update_account`, `replace_account_token`, `change_account_environment`, `remove_account`. No tool receives or returns a token; token changes open a token entry session; removing an account and turning read-only off need a confirmation (pending results carry `confirmation_id`). |
| `tools.endpoint_tool_runner.EndpointToolRunner` | `EndpointToolRunner(executor, accounts, filters)`, shared by the endpoint tool modules: `read(ctx, endpoint, account, path_values=None, *, query=None, body=None, page=None, include_contact_details=False, include_authorization_code=False)` builds the `EndpointOperation` (path values and query are given as functions, so that their validation errors are explained like the others), runs it through the `OperationExecutor`, applies the optional `adapt` function of the tool, applies the result filters in order (`filtered`) with the requested `Disclosure` and frames the result with `present`. A completed operation (`303`) returns `{"status": "completed", "next_step"}` when the tool gives `when_completed`, and is an unexpected answer otherwise. `add_read_tool` registers a tool named after its endpoint with the read annotations (`readOnlyHint`, `idempotentHint`, `openWorldHint`). |
| `tools.domains.availability_tools.AvailabilityTools` | `domain_check_availability` (name, `processes` among `create`, `renew`, `transfer`, `restore`, optional `currency`; the status of each product whose `process` is not `create`, which Gandi says to ignore, is dropped and replaced by an `availability` note), `domain_list_tlds`, `domain_tld_details`. |
| `tools.domains.domains_tools.DomainsTools` | `domain_list` (page, `fqdn` pattern with `*`, `tld`, `nameserver`, `sort_by` by name, expiry or creation date, `-` to reverse), `domain_details` (contact details and authorization code on request only), `domain_contacts` (contact details on request only), `domain_creation_status` (`completed` once registered), `domain_tags`, `domain_renewal_info`, `domain_restore_info`, `domain_claims`. |
| `tools.domains.nameserver_tools.NameserverTools` | `domain_nameservers`, `domain_livedns_status`, `domain_dnssec_status`, `domain_dnssec_keys`, `domain_glue_records`, `domain_glue_record`. |
| `tools.domains.redirection_tools.RedirectionTools` | `domain_web_redirections`, `domain_web_redirection`. |
| `tools.endpoint_tool_runner.EndpointToolRunner.write_operation` | `write_operation(ctx, operation, account, confirmation_id=None)`: a write through an operation built by an async function (it may read a file first), confirmed like the others; the zone changes use it. |
| `tools.endpoint_tool_runner.EndpointToolRunner.read_operation` | `read_operation(ctx, operation, account, *, page=None)`: the same read for an operation built by a function, possibly asynchronous, and made of several calls (`TsigConfiguration`, the mail reads); `page` frames a list. |
| `tools.mail.mail_write_tools.MailWriteTools` | `mail_mailbox_create`, `mail_mailbox_aliases_set`, `mail_mailbox_responder_set`, `mail_mailbox_autorenew_set`, `mail_mailbox_password_set`, `mail_mailbox_delete`, `mail_mailbox_purge`, `mail_forward_create`, `mail_forward_update`, `mail_forward_delete`, `mail_slot_refund`, `mail_dns_validate`, `mail_settings_set` (through `EndpointToolRunner.write_operation`), `mail_mailbox_renew` and `mail_slot_purchase` (through a `DomainOrderRunner`, which accepts an asynchronous builder; registered only with `orders_enabled`, from `features.mail_orders`, ADR 23): `MailWriteFactory` operations, objects designated by mail reference, private values typed on the local page; no tool takes an address, a password nor a message. |
| `tools.certificates.certificate_write_tools.CertificateWriteTools` | `certificate_tags_add`, `certificate_tags_remove`, `certificate_tags_replace` (`CertificateTag`, 1 to 100 characters, at most 100), `certificate_dcv_method_set`, `certificate_dcv_resend` (email method only), `certificate_update` (a CSR file, alternative names and/or a DCV method; confirmed, dry run first) and `certificate_revoke` (confirmed; valid certificates only), each a `CertificateChange` run by `EndpointToolRunner.write_operation`. |
| `tools.certificates.certificate_order_tools.CertificateOrderTools` | `certificate_order` (package, CSR file, alternative names, DCV method, paying organization) and `certificate_renew` (certificate, optional CSR file and DCV method), through a `DomainOrderRunner`; registered only with `orders_enabled`, from `features.certificate_orders` (ADR 24). |
| `tools.certificates.certificate_read_tools.CertificateReadTools` | `certificate_list` (status, common or covered name, package, sort, page, organization), `certificate_details`, `certificate_packages` (wildcard, number of names, page), `certificate_package`, `certificate_dcv_parameters` (a CSR file, required because Gandi refuses this route without one; alternative names, package, DCV method), `certificate_dcv_details` (certificate, optional DCV method and CSR file), `certificate_tags`, `certificate_download` (certificate and intermediate files, optional paths, `overwrite`) and `certificate_intermediate_download` (`cert_std` or `cert_pro`, provider, file). The CSR is read from the work directory (`Csr`, 64 KiB). All are reads, allowed on a read-only account; the downloads write in the work directory only (ADR 25). |
| `tools.mail.mail_read_tools.MailReadTools` | `mail_domains`, `mail_domain`, `mail_mailboxes` (page), `mail_mailbox` (domain and mailbox reference), `mail_forwards` (page), `mail_slots`, `mail_products`, `mail_slot_quota`: `MailRead` operations of the model view, run by a runner whose first filter is `AddressRedactor`. No tool takes an address. |
| `tools.livedns.domain_tools.LiveDnsDomainTools` | `livedns_record_types`, `livedns_domains` (page, `organization_id` sent as `sharing_id`), `livedns_domain`, `livedns_nameservers`, `livedns_public_nameservers` (nameservers LiveDNS would give any name). |
| `tools.livedns.record_read_tools.RecordReadTools` | `livedns_records` (`record_type` filter, `sort_by` by name or type, `-` to reverse, page), `livedns_name_records`, `livedns_record`. Names are `RecordName` values, types `RecordType` values (`InvalidRecordError`). |
| `tools.livedns.domain_tools.LiveDnsDomainTools` (writes) | `livedns_domain_add` (optional first records, `organization_id`), `livedns_automatic_snapshots_update`. |
| `tools.livedns.record_write_tools.RecordWriteTools` | `livedns_record_create` (`unchanged` when it exists with the same values; Gandi refuses other values), `livedns_record_values_add` (adds values, keeps the others). |
| `tools.livedns.verification_tools.VerificationTools` | `livedns_domain_verification` (TXT or CNAME validation value). |
| `tools.livedns.record_write_tools.RecordWriteTools` (zone changes) | `livedns_record_replace`, `livedns_record_values_remove`, `livedns_record_delete`, `livedns_name_records_replace`, `livedns_name_records_delete`: `RecordChange` and `NameRecordsChange` through `write_operation`. |
| `tools.livedns.zone_tools.ZoneTools` (zone changes) | `livedns_zone_replace` (records, `remove_apex_ns`), `livedns_zone_import` (a file of the work directory, read by `ZoneFileService.read`; its content is never shown to the model), `livedns_zone_delete`. |
| `tools.livedns.zone_tools.ZoneTools` | `livedns_zone_export(domain, file, overwrite=False)`: writes the zone file through `ZoneFileService`; returns `{"status": "done", "notice", "file", "size_bytes", "record_count"}`, never the content nor the full path. |
| `tools.livedns.snapshot_tools.SnapshotTools` | `livedns_snapshots` (`automatic` filter, `sort_by` by date, newest first by default, page), `livedns_snapshot`, `livedns_snapshot_export` (same result as the zone export), `livedns_snapshot_create` (optional name), `livedns_snapshot_rename`, `livedns_snapshot_delete` (confirmed), `livedns_snapshot_restore` (`SnapshotRestore`). |
| `tools.livedns.signing_key_tools.SigningKeyTools` | `livedns_signing_keys`, `livedns_signing_key`, `livedns_signing_key_create` (flags 256 or 257), `livedns_signing_key_restore`, `livedns_signing_key_delete` (confirmed; warns about a DS still published at the registry). |
| `tools.livedns.zone_transfer_tools.ZoneTransferTools` | `livedns_secondary_servers`, `livedns_tsig_keys`, `livedns_tsig_key`, `livedns_domain_tsig_keys`, `livedns_tsig_config(key_id, software, file=None, overwrite=False)`: without `file`, the sample with its secret hidden; with `file`, the full sample written to a private file of the work directory (`TextFileExporter`), only the file being described. Writes: `livedns_secondary_server_add`, `livedns_secondary_server_remove` (confirmed), `livedns_tsig_key_create` (its secret is never returned), `livedns_domain_tsig_key_add`, `livedns_domain_tsig_key_remove` (confirmed). |
| `tools.endpoint_tool_runner.EndpointToolRunner.write` | Shared by the write tools: builds the `EndpointOperation` (path values and body as functions, validation errors explained), runs it through the `OperationExecutor` with an optional `confirmation_id`, and returns the pending confirmation or `status: done` with the minimized result and the follow-up tool. `add_write_tool` annotates a tool `destructiveHint` for confirmed categories. |
| `tools.domains.domain_settings_tools.DomainSettingsTools` | `domain_autorenew_update`, `domain_transfer_lock`, `domain_reachability_resend`, `domain_claims_accept`; `domain_transfer_unlock`, `domain_authorization_code_reset`, `domain_delete` (confirmed). |
| `tools.domains.contact_tools.ContactTools` | `domain_contacts_update`, `domain_owner_update` (confirmed, dry run, email unchanged), `domain_owner_email_update` (its confirmation states the ICANN designated-agent authorization before any request is sent to Gandi with `icann_contract_accept`), `domain_owner_change` (confirmed without an amount, dry run), `domain_owner_change_resend`. |
| `tools.domains.nameserver_write_tools.NameserverWriteTools` | `domain_nameservers_update`, `domain_livedns_enable`, `domain_dnssec_disable`, `domain_dnssec_keys_replace`, `domain_dnssec_key_delete`, `domain_glue_record_delete` (confirmed); `domain_dnssec_enable`, `domain_dnssec_key_add`, `domain_glue_record_create`, `domain_glue_record_update`. |
| `tools.domains.redirection_write_tools.RedirectionWriteTools` | `domain_web_redirection_create` (fails if the host has a DNS record), `domain_web_redirection_replace` (confirmed: replaces that record; the confirmation shows the host and the target), `domain_web_redirection_update`, `domain_web_redirection_delete` (confirmed). |
| `tools.domains.tag_tools.TagTools` | `domain_tag_add`, `domain_tags_update`; `domain_tags_replace`, `domain_tags_delete` (confirmed). |
| `tools.domains.transfer_write_tools.TransferWriteTools` | `domain_transfer_out_accept` (confirmed), `domain_transfer_out_decline` (both with the domain's authorization code typed on the confirmation page), `domain_transfer_in_relaunch`, `domain_transfer_in_code_update` (code typed on the confirmation page; optional `organization_id` sent as `sharing_id`), `domain_transfer_in_resend`. |
| `tools.domains.domain_order_runner.DomainOrderRunner` | Shared by the order tools: builds the `BillableOperation` (validation errors explained), runs the `OrderExecutor`, returns the pending confirmation or `status: ordered` with the untrusted, minimized result and the follow-up tool. |
| `tools.domains.order_tools.OrderTools` | `domain_register` (duration, owner and optional admin, tech, bill contacts), `domain_renew`, `domain_restore`, `domain_transfer_in` (the authorization code is typed on the confirmation page); all take `paying_organization`, `confirmation_id` and `account`. |
| `tools.domains.transfer_tools.TransferTools` | `domain_owner_change_status`, `domain_transfer_in_status`, `domain_transfer_in_check` (sends no authorization code). |
| `tools.organization_tools.OrganizationTools` | `list_organizations` (read-only; identifier, name and type, framed as untrusted data) and `set_paying_organization` (local preference, allowed on a read-only account; omitting `organization_id` clears it). |
| `McpUserInteraction` | `UserInteraction` over MCP elicitation for one call. From protocol revision 2026-07-28 (no request from the server during a call), elicitation is treated as unavailable, so confirmations use the local page (ADR 4). |
| `ErrorPresenter` | Maps each business exception (including `InvalidDomainNameError`, `InvalidDomainInputError` and the `MailError`s) to a translated explanation with its remedy (system language); Gandi details are appended and marked as untrusted, their addresses hidden (ADR 20), a detail longer than `content.max_free_input` being replaced by a notice of its length; unknown exceptions are logged and shown as a generic error. |

### MCP App: `gandi_mcp.protocol.app` and `ui/`

| Component | Role |
| --- | --- |
| `AppModule` | Abstraction: `register(apps)` adds UI resources and UI-bound tools to the MCP Apps extension. |
| `app.app_resource` | Serves `ui://gandi/app.html` (`text/html;profile=mcp-app`, empty CSP domains) from `protocol/app/static/app.html`, built from `ui/` and committed (ADR 5); `AppResourceMissingError` when missing. |
| `app.accounts_app_tools.AccountsAppTools` | `open_gandi_app` (model and app) and the app-only tools `app_list_accounts`, `app_add_account`, `app_update_account`, `app_replace_account_token`, `app_change_account_environment`, `app_remove_account`. Only these receive a token. They refuse clients that did not negotiate MCP Apps. Removing an account and allowing writes are confirmed through the same chain as for the model (elicitation, else local page); `app_update_account` and `app_remove_account` accept the `confirmation_id` of a pending confirmation. |
| `app.mail_app_tools.MailAppTools` | The app-only `app_mail_mailboxes`, `app_mail_mailbox` and `app_mail_forwards`: the same reads with the `MailAppView` (addresses, aliases, destinations, responder message), presented with the secret filter only; and the app-only writes taking the private values as arguments, not confirmed again: `app_mail_mailbox_create`, `app_mail_mailbox_aliases_set`, `app_mail_mailbox_responder_set`, `app_mail_mailbox_password_set`, `app_mail_forward_create`, `app_mail_forward_update`. Refused unless the client negotiated MCP Apps. |
| `app.organization_app_tools.OrganizationAppTools` | The app-only reads with the organization details, `app_user_identity`, `app_organization`, `app_organization_customers` and `app_organization_customer`, presented with the secret filter only (no `OrganizationRedactor`, ADR 28); and the app-only writes taking the details as arguments, not confirmed again: `app_organization_create`, `app_organization_update`, `app_customer_create`, `app_customer_update`. Deletions and releases go through the confirmed model tools. Refused unless the client negotiated MCP Apps. |
| `app.livedns_app_tools.LiveDnsAppTools` | The app-only `app_livedns_records`: a page of records of a zone with their full values, for the "DNS zone" screen (ADR 16). Same parameters as `livedns_records`; its own `EndpointToolRunner` presents results with the secret filter only, without the long text filter. Refused unless the client negotiated MCP Apps. |

The UI (`ui/src/`, TypeScript, React-Bootstrap) has the same layering:

- `api/`: the abstractions `AccountsApi` (`accounts-api.ts`), `DomainsApi`
  (`domains-api.ts`), `LiveDnsApi` (`livedns-api.ts`), `MailApi`
  (`mail-api.ts`) and `CertificatesApi` (`certificates-api.ts`), their values
  (`account.ts`, `organization.ts`, `domain.ts`, `livedns.ts`, `mail.ts`,
  `certificate.ts`, `pending-confirmation.ts`) and errors (`AccountsError`,
  `DomainsError`, `LiveDnsError`, `MailError`, `CertificatesError`);
- `api/mcp/`: their implementations through the host. `tool-caller.ts`
  (`ToolCaller`, `callTool`, `pendingOf`) calls a tool and turns a refusal
  into the error of the notion. `McpAccountsApi` calls the app-only account
  tools and the organization tools; `McpDomainsApi` calls the domain tools of
  the model (ADR 12), reads their `untrusted_data` defensively and asks for the
  full contacts; `McpLiveDnsApi` reads the records through the app-only
  `app_livedns_records` (full values, ADR 16) and calls the LiveDNS tools of
  the model for the rest; `McpMailApi` reads and writes the addresses through
  the app-only `app_mail_*` tools and calls the mail tools of the model, with
  mail references, for the rest (ADR 20); `McpCertificatesApi` calls the
  certificate read tools of the model, whose results hold no contact nor PEM
  text (ADR 25), so no app-only tool is needed;
- `components/`: `gandi-app.tsx` shows the "Accounts", "Domains", "DNS
  zone", "Mailboxes" and "Certificates" tabs; `pager.tsx` gives the previous
  and next pages of a list.
  `accounts/` holds the "Accounts" screen (table, add, rename, replace token,
  change environment, set as default, read-only on and off, paying
  organization, remove with a confirmation dialog). `domains/` holds the
  "Domains" screen: account selector, name filter, table and pagination,
  details with the full contacts, automatic renewal, transfer lock,
  nameservers, renewal and registration dialogs with an indicative price
  (`duration-price.tsx`, `use-quote.ts`) and the owner form; dates and prices
  are formatted by `Intl` (`format.ts`). `feedback-area.tsx` shows the outcome
  of an action and, while a server confirmation is pending, a Continue button
  that resumes the call with its `confirmation_id`; while the modal details
  dialog is open, the feedback area is shown inside it so that it stays
  reachable. A details or quote answer that is no longer the latest request
  (another domain opened, name edited) is ignored. `livedns/` holds the "DNS
  zone" screen (`zone-screen.tsx`): account and LiveDNS domain selectors, type
  filter, the records table with full values (`record-table.tsx`) and
  pagination, the add and edit dialog (`record-dialog.tsx`; name and type
  fixed when editing, values one per line), delete and restore previews
  (`ConfirmDialog`), and the latest snapshots (`snapshots-panel.tsx`,
  `snapshot-dialog.tsx`); the usual record types are offered when LiveDNS
  does not list them. `mail/` holds the "Mailboxes" screen
  (`mail-screen.tsx`): account and mail domain selectors (the domains of the
  current offer, or a domain typed by the user for the legacy offer), the mail
  domain panel (offer, DNS validation or mail settings,
  `mail-domain-panel.tsx`), the mailboxes table and pagination
  (`mailbox-table.tsx`, `pager.tsx`), the add, edit and password dialogs
  (`mailbox-dialog.tsx`, `mailbox-edit-dialog.tsx`, `password-dialog.tsx`,
  `password-fields.tsx`), the mail forwards (`forwards-panel.tsx`,
  `forward-dialog.tsx`) and the slots (`slots-panel.tsx`, refund on the legacy
  offer). The edit dialog sends only the changed parts (aliases, responder,
  automatic renewal), one after the other, and stops at the first failure,
  saying what was saved. Renewing a mailbox and buying slots stay at Gandi
  while the mail orders are behind their feature flag (ADR 23).
  `certificates/` holds the read-only "Certificates" screen
  (`certificates-screen.tsx`): account selector and status filter, the table
  of certificates (common name, package, status with the step of a pending
  certificate, expiry, DCV method) and pagination, and the details
  (`certificate-details.tsx`: alternative names, dates, renewable and
  reissuable, and, for a pending certificate, what to publish from
  `certificate_dcv_details`). Changes and orders stay in the conversation;
- `i18n/`: language of the host, then of the browser, then English; ICU
  catalogs.

The host style variables theme Bootstrap through its CSS variables
(`theme.css`).

### Wiring: `gandi_mcp.container.ApplicationContainer`

Every component is a container singleton. The entry point adds `app.version`
and `app.locale` (the system language, from `gandi_mcp.i18n.system_locale`) to
the validated configuration. `tool_modules` lists the account tools, then the
domain tool modules, then the LiveDNS tool modules, which share one
`EndpointToolRunner`, then the mail read and write tools with their own
runners (`AddressRedactor`, `SecretFieldFilter`, `LongTextFilter`), an
`EndpointToolRunner` and a `DomainOrderRunner` sharing the `OrderExecutor`,
whose composite quote provider prices `DomainQuoteRequest` and
`MailQuoteRequest` (the latter with the current mail gateway); the certificate
tools have their own runner and order runner (`CertificateRedactor`, `SecretFieldFilter`,
`LongTextFilter`), the `CertificateDownloader`, and the `CertificateQuoteRequest` provider in the composite quote provider; the mail gateways,
the offer resolver, the selector, the reference codec and resolver are
singletons shared by the model and App reads; the app-only tools share one
runner with the secret filter only; `LocalWorkDirectory` (`files.work_directory`),
`TextFileExporter` and `ZoneFileService` are singletons used by the export
tools. The confirmation channels are wired in the order
`ElicitationChannel`, `LocalLinkChannel`; the local page server
implements both page ports and uses the longest of the two page timeouts.

## Development tooling

| Tool | Role |
| --- | --- |
| `scripts/check_translations.py` | Checks catalogs against the code and the declared locales (`locales/locales.toml`): missing or undeclared catalogs, missing, unused or obsolete keys, empty translations, parameters differing in any plural form; counts translations awaiting review. |
| `scripts/check_licenses.py` | Checks that runtime dependencies are compatible with `GPL-2.0-or-later`, evaluating SPDX expressions with operator precedence; platform-specific dependencies are checked on their platform (CI runs it on each OS). |
| `scripts/check_ui_translations.py` | Checks the ICU catalogs of the MCP App: keys used in the code, keys and ICU arguments identical to English, plural `other` forms, one catalog per target locale; keeps the glossary table of UI labels in sync (`--write-glossary`). |
| `scripts/check_npm_licenses.py` | Checks the licenses of the runtime npm packages of `ui/package-lock.json` (those that can be bundled in `app.html`). |
| `ui/scripts/third-party-notices.mjs` | Writes `THIRD_PARTY_NOTICES.md` next to `app.html` at build time. |
| `scripts/check_dco.py` | Checks the `Signed-off-by` trailers of every commit of a range, merges included. |
| `tools/assistant_guard/` | PreToolUse hook shared by Claude Code and Codex: `policy.py` (client-independent rules), `adapters.py` (one adapter per client), `hook.py` (entry point), `codex_profile.py` (Codex sandbox rules and test samples derived from the policy). |

## Billing and Organization

`BillingTools` uses the Billing endpoint catalogue and the shared
`EndpointToolRunner`. The catalogue accepts the nine documented product types,
bounded product and process names, and optional currency, country, extension and
duration filters. Its page starts at 1 and defaults to 100 items. The billing
summary defaults to the account's own organization.

`OrganizationResourceTools` uses a runner wired in `container.py` with the
`OrganizationRedactor`, secret filter and long text filter. Organization and
customer removals are prepared by `OrganizationRemoval`, which reads the target
name for the local confirmation page. `OrganizationService` continues to manage
the paying organization preference.

`AccountService` receives the `TokenIssuer` abstraction. `GandiTokenIssuer`
renews in the configured account environment, with an optional expiry. The
account service verifies the old and renewed tokens and updates the same keyring
entry while holding the preferences transaction. See [ADR 27](decisions/0027-token-renewal.md)
and [ADR 28](decisions/0028-organization-result-minimization.md).

### Configuration templates

`TemplateTools` calls the Template endpoint catalogue. `TemplateWrite`,
`TemplateDeletion` and `TemplateApplication` specialize `EndpointOperation`
for private settings, editability checks and dispatch creation. The operation
executor selects the account and enforces read-only access and confirmations.
The Template payload validator applies the existing record, domain and mail
value contracts before a write. `dispatch_view` maps the global and task
states to the public dispatch summary. `TemplateAppTools` adds the private
read and form writes using the App runner. The container registers both
modules. See [ADR 29](decisions/0029-configuration-templates.md) and the
[how-to](how-to/manage-configuration-templates.md).

### Web Hosting

The read-only Web Hosting tab receives `WebHostingApi` and the existing
accounts API. `McpWebHostingApi` implements the four reads via the existing MCP
tools and maps their results to display fields. `WebHostingScreen` scopes
each list and detail panel by account and selection, drops results when their
scope is unmounted, and uses the shared `Pager` for both collections.

`WebHostingTools` uses the injected `EndpointToolRunner` and the Web Hosting
endpoint catalogue. Each operation uses the selected account, or the default
account when omitted. A Web Hosting instance takes a UUID `instance_id`.
A virtual host additionally takes its domain name as `virtual_host`, which
`DomainName` validates and converts to ASCII for the request. The two list
tools accept `page` (default 1) and `per_page` (default 25, up to 100).

`instance_view` and `virtual_host_view` keep the validated identifier and
allowlisted scalar metadata. They reject unexpected result shapes. The runner
then applies the shared result filters and untrusted-data framing. The endpoints
suppress Gandi error details. See [ADR 30](decisions/0030-web-hosting-read-tools.md)
and the [how-to](how-to/read-web-hosting.md).

Creation sends the normalized domain name as `fqdn`. Gandi's HTTP 202 response
is projected through `virtual_host_view` and presented as accepted. The
details tool reports the virtual host's status. Deletion requires confirmation
bound to the account, instance identifier and domain name, and expects
HTTP 204. The shared write runner applies the Web Hosting result adapters
before filtering and presentation. Both operations require a writable account.
See [ADR 31](decisions/0031-web-hosting-virtual-host-writes.md) and the
[virtual host how-to](how-to/manage-web-hosting-virtual-hosts.md).

Cache purge sends a DELETE request to the virtual host's cache resource.
It requires a writable account and a confirmation bound to the purge
operation, account, instance identifier and domain name. The result
adapter requires HTTP 204 and discards response data.
See [ADR 32](decisions/0032-web-hosting-virtual-host-cache-purge.md).

The HTTPS strategy update sends a PATCH request containing only
`https_strategy`. `HttpsStrategy` accepts `HTTP_only`,
`allow_HTTP_and_HTTPS` and `redirect_HTTP_to_HTTPS`. The update requires a
writable account and a confirmation bound to the operation, account,
instance identifier, domain name and strategy. The result adapter requires
HTTP 200 and returns the allowlisted virtual host metadata.
See [ADR 33](decisions/0033-web-hosting-https-strategy.md).
