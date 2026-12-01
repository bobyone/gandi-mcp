<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Entry points and guarantees

Update this document in the same commit as any code adding, changing or
removing an entry point or a guarantee. Terms come from the
[glossary](../glossary.md).

## Callers

gandi-mcp runs in personal mode only: a local MCP server over `stdio`, started
by the user's MCP client. There are no roles nor tenants: every caller acts for
the local user, on the accounts configured on this computer. Two kinds of
callers are distinguished:

- **the model**, through the MCP client: its arguments are untrusted;
- **the MCP App**, rendered by the client: it calls app-only tools and the
  model tools listed in `APP_CALLED_TOOLS` (ADR 12); its results never reach the
  model.

The local pages are served on `127.0.0.1` to the user's browser, behind a
single-use random code that is never given to the model.

## Entry points

Controls common to every Gandi operation (`operations/operation_executor.py`
`OperationExecutor.run`): resolve the account, refuse a write on a read-only
account, ask for a confirmation outside the model for destructive operations
and operations needing a secret input, check again that the account is still
writable right before the request. Billable operations go through
`operations/order_executor.py` `OrderExecutor.run` (quote, dry run,
price-bound confirmation, price re-check). Results shown to the model go
through the result filters (`protocol/tools/endpoint_tool_runner.py`
`filtered`: `ContactRedactor`, `SecretFieldFilter`, then `LongTextFilter`).
Files are only written in the work directory (`files/local/local_work_directory.py`
`LocalWorkDirectory`: relative path, confined after resolution, no overwrite
unless asked), through `operations/text_file_exporter.py` `TextFileExporter.export`.

| Entry point | Caller | Control |
| --- | --- | --- |
| `billing_summary` | model | `BillingTools.billing_summary`; `OperationExecutor.run` |
| `billing_prices` | model | `BillingTools.billing_prices`; `ProductType`; `catalogue_names`; `OperationExecutor.run` |
| `web_hosting_instance_list` | model with a selected account | `WebHostingTools.instance_list`; `OperationExecutor.run`; Gandi checks the token |
| `web_hosting_instance_details` | model with a selected account | `WebHostingTools.instance_details`; UUID validation; `OperationExecutor.run`; Gandi checks instance access |
| `web_hosting_virtual_host_list` | model with a selected account | `WebHostingTools.virtual_host_list`; UUID validation; `OperationExecutor.run`; Gandi checks instance access |
| `web_hosting_virtual_host_details` | model with a selected account | `WebHostingTools.virtual_host_details`; UUID and `DomainName` validation; `OperationExecutor.run`; Gandi checks resource access |
| `web_hosting_virtual_host_create` | model with a writable selected account | `WebHostingTools.virtual_host_create`; UUID and `DomainName` validation; `OperationExecutor.run`; Gandi checks instance access |
| `web_hosting_virtual_host_delete` | model with a writable selected account and user confirmation | `WebHostingTools.virtual_host_delete`; UUID and `DomainName` validation; `OperationExecutor.run`; Gandi checks resource access |
| `web_hosting_virtual_host_cache_purge` | model with a writable selected account and user confirmation | `WebHostingTools.virtual_host_cache_purge`; UUID and `DomainName` validation; `OperationExecutor.run`; Gandi checks resource access |
| `web_hosting_virtual_host_https_strategy_update` | model with a writable selected account and user confirmation | `WebHostingTools.virtual_host_https_strategy_update`; UUID, `DomainName` and `HttpsStrategy` validation; `OperationExecutor.run`; Gandi checks resource access |
| `user_identity` | model | `OrganizationResourceTools.user_identity`; `OrganizationRedactor.filter` |
| `organization_details` | model | `OrganizationResourceTools.organization_details`; `OrganizationRedactor.filter` |
| `organization_customers` | model | `OrganizationResourceTools.organization_customers`; `OrganizationRedactor.filter` |
| `organization_customer` | model | `OrganizationResourceTools.organization_customer`; `OrganizationRedactor.filter` |
| `organization_create` | model | `OrganizationResourceTools.organization_create`; `OrganizationWrite.inputs`; `OperationExecutor.run` |
| `organization_update` | model | `OrganizationResourceTools.organization_update`; `OrganizationChange.prepare`; `OperationExecutor.run` |
| `organization_customer_create` | model | `OrganizationResourceTools.organization_customer_create`; `OrganizationWrite.inputs`; `OperationExecutor.run` |
| `organization_customer_update` | model | `OrganizationResourceTools.organization_customer_update`; `CustomerChange.prepare`; `OperationExecutor.run` |
| `organization_delete` | model | `OrganizationRemoval.prepare`; `OperationExecutor.run` |
| `organization_customer_delete` | model | `OrganizationRemoval.prepare`; `OperationExecutor.run` |
| `organization_customer_release` | model | `OrganizationRemoval.prepare`; `OperationExecutor.run` |
| `renew_account_token` | model | `AccountsTools.renew_account_token`; `AccountService.renew_token` |
| `domain_*` read tools (22) | model, App | `OperationExecutor.run`; filters in `EndpointToolRunner.read` |
| `domain_*` write tools, not confirmed (16) | model, App | `OperationExecutor.run` (read-only refusal); `EndpointToolRunner.write` |
| `domain_*` destructive tools (17) | model, App | `OperationExecutor.run` (confirmation bound to operation, parameters, account and environment) |
| `domain_transfer_in_code_update`, `domain_transfer_out_decline` (writes), `domain_transfer_out_accept` (destructive, also counted above) | model, App | `OperationExecutor.run` (always confirmed; the authorization code is typed on the local confirmation page, never passed by the model, ADR 11) |
| other `livedns_*` read tools (14) | model, App | `OperationExecutor.run`; filters in `EndpointToolRunner.read`; `livedns_record`, `livedns_name_records`, `livedns_records`: `livedns/record_name.py` `RecordName`, `livedns/record_type.py` `RecordType` |
| `livedns_*` write tools, not confirmed (12) | model, App | `OperationExecutor.run` (read-only refusal); `EndpointToolRunner.write`; records built from `livedns/record.py` `Record` (name, type, TTL, values checked) |
| `livedns_snapshot_delete`, `livedns_signing_key_delete`, `livedns_secondary_server_remove`, `livedns_domain_tsig_key_remove` | model, App | `OperationExecutor.run` (confirmation bound to operation, parameters, account and environment) |
| `livedns_record_replace`, `livedns_record_values_remove`, `livedns_record_delete`, `livedns_name_records_replace`, `livedns_name_records_delete`, `livedns_zone_replace`, `livedns_zone_delete`, `livedns_snapshot_restore` | model, App | `OperationExecutor.run` (confirmation with the counted effect read by `operations/livedns/zone_change.py` `ZoneChange.prepare`, snapshot option chosen by the user) |
| `livedns_zone_import` | model, App | as above; the file is read by `livedns/zone_files/zone_file_service.py` `ZoneFileService.read` (work directory, bounded size, UTF-8); the confirmation is bound to the SHA-256 of the file (`EndpointOperation.parameters`) |
| `livedns_tsig_keys`, `livedns_tsig_key`, `livedns_tsig_config` (without `file`) | model, App | `OperationExecutor.run`; `content/secret_field_filter.py` `SecretFieldFilter` hides the key secret, also inside the sample; `operations/livedns/tsig_configuration.py` `TsigConfiguration` refuses a sample whose secret is unknown or absent from it (fail closed) |
| `livedns_zone_export`, `livedns_snapshot_export`, `livedns_tsig_config` (with `file`) | model, App | `TextFileExporter.export`: target checked before the Gandi call, `LocalWorkDirectory` confinement, private file for a TSIG sample; only the file name, size and record count are returned |
| `domain_register`, `domain_renew`, `domain_restore`, `domain_transfer_in` | model, App | `OrderExecutor.run` (`protocol/tools/domains/domain_order_runner.py`) |
| `list_accounts`, `list_organizations` | model, App | `protocol/tools/accounts_tools.py`, `organization_tools.py`: no secret in results |
| `add_account`, `replace_account_token`, `change_account_environment` | model | `accounts_tools.py`: the token is typed on a local page (token entry session), never passed by the model |
| `update_account`, `set_paying_organization` | model, App | `accounts_tools.py`, `organization_tools.py`; allowing writes on a read-only account is confirmed |
| `remove_account` | model | `accounts_tools.py`: confirmed |
| `open_gandi_app` | model, App | `protocol/app/accounts_app_tools.py`: read-only |
| `app_*` tools (6) | App only | `accounts_app_tools.py`: refused unless the client supports MCP Apps (`client_supports_apps`); confirmations still asked by the server |
| `mail_domains`, `mail_domain`, `mail_mailboxes`, `mail_mailbox`, `mail_forwards`, `mail_slots`, `mail_products`, `mail_slot_quota` | model, App | `OperationExecutor.run`; `operations/mail/mail_read_factory.py` `MailReadFactory` (domain name, page, mail reference validated); results rendered by `mail/views/mail_model_view.py` `MailModelView`, then `content/address_redactor.py` `AddressRedactor`; a mail reference is resolved among the domain's for the calling account only (`mail/mail_reference_resolver.py`) |
| `mail_mailbox_create`, `mail_mailbox_aliases_set`, `mail_mailbox_responder_set`, `mail_mailbox_autorenew_set`, `mail_mailbox_password_set`, `mail_mailbox_delete`, `mail_mailbox_purge`, `mail_forward_create`, `mail_forward_update`, `mail_forward_delete`, `mail_slot_refund`, `mail_dns_validate`, `mail_settings_set` | model, App | `OperationExecutor.run` (read-only accounts refused); `operations/mail/mail_write_factory.py` `MailWriteFactory` (domain name, mail reference of the right kind, durations, dates, settings validated); the private values are typed on the local page only (`inputs()`, ADR 17) and the confirmation naming an address is shown there only (`private_description`, ADR 22); results hold mail references only, then `AddressRedactor` |
| `mail_mailbox_renew`, `mail_slot_purchase` (only when `features.mail_orders` is on, ADR 23) | model, App | `OrderExecutor.run` through `DomainOrderRunner`: quote, dry run (renewal), confirmation at the price; `operations/mail/orders/mail_order.py` `MailOrder.prepare` refuses the legacy offer (ADR 21) |
| `certificate_list`, `certificate_details`, `certificate_packages`, `certificate_package`, `certificate_dcv_parameters`, `certificate_dcv_details`, `certificate_tags` | model, App | `OperationExecutor.run`; `protocol/tools/certificates/certificate_read_tools.py` `CertificateReadTools` (identifier, names, package, status, method validated; CSR file read in the work directory only, `Csr`, 64 KiB); results through `content/certificate_redactor.py` `CertificateRedactor` (ADR 25) |
| `certificate_tags_add`, `certificate_tags_remove`, `certificate_tags_replace`, `certificate_dcv_method_set`, `certificate_dcv_resend` | model, App | `OperationExecutor.run` (read-only accounts refused); `operations/certificate/certificate_change.py` `CertificateChange` (identifier, tags, method validated; the DCV email resent only with the email method, checked against the details) |
| `certificate_update`, `certificate_revoke` | model, App | `OperationExecutor.run`: confirmation bound to the operation, its parameters, the account and the environment, naming the certificate; `CertificateChange` requirements (`reissuable`, status `valid`) checked before the confirmation and again before the change; dry run of the update |
| `certificate_order`, `certificate_renew` (only when `features.certificate_orders` is on, ADR 24) | model, App | `OrderExecutor.run` through `DomainOrderRunner`: names checked against the package, renewable checked, quote from the Billing catalogue, dry run, confirmation at the price |
| `certificate_download`, `certificate_intermediate_download` | model, App | reads at Gandi; `operations/certificate/certificate_download.py` `CertificateDownloader` and `TextFileExporter`: both targets checked in the work directory (symbolic links included) before anything is written, an existing file replaced only with `overwrite`; the intermediate file name from Gandi used only when it is a plain file name; the result gives the file names only |
| `app_mail_mailboxes`, `app_mail_mailbox`, `app_mail_forwards` | App only | `protocol/app/mail_app_tools.py` `MailAppTools`: refused unless the client supports MCP Apps; same reads with `MailAppView` (addresses shown to the App only, ADR 20) |
| `app_mail_mailbox_create`, `app_mail_mailbox_aliases_set`, `app_mail_mailbox_responder_set`, `app_mail_mailbox_password_set`, `app_mail_forward_create`, `app_mail_forward_update` | App only | `mail_app_tools.py` `MailAppTools._write`: refused unless the client supports MCP Apps; `OperationExecutor.run` (read-only accounts refused); values validated by the operations (password rules, local parts, destinations); results without the private values |
| `app_user_identity`, `app_organization`, `app_organization_customers`, `app_organization_customer` | App only | `protocol/app/organization_app_tools.py` `OrganizationAppTools._only_apps`: refused unless the client supports MCP Apps; same identifiers and paging checks as the model tools; results without `OrganizationRedactor`, secret filter kept (ADR 28) |
| `app_organization_create`, `app_organization_update`, `app_customer_create`, `app_customer_update` | App only | `OrganizationAppTools._write`: refused unless the client supports MCP Apps; `OperationExecutor.run` (read-only accounts refused); the given details checked by `OrganizationWrite._checked` (accepted fields, formats, required fields, at least one change) before any Gandi call; `CustomerChange.check_given` reads the customer before changing the names of an individual; results hold the new identifier only |
| `app_livedns_records` | App only | `protocol/app/livedns_app_tools.py` `LiveDnsAppTools`: refused unless the client supports MCP Apps; same account resolution and parameter checks as `livedns_records`; results without the long text filter, secret filter kept (ADR 16) |
| `GET`/`POST /token/{code}` | user's browser | `local_pages/starlette/starlette_local_page_server.py` `_token`: local address, single-use code, form origin and size checks |
| `GET`/`POST /confirm/{code}` | user's browser | `starlette_local_page_server.py` `_confirmation`: same checks; untrusted data escaped |

## Guarantees

| Guarantee | Test trying to violate it |
| --- | --- |
| A read-only account never changes anything at Gandi. | `tests/protocol/tools/mail/test_mail_write_tools.py::test_a_read_only_account_changes_no_mail`, `tests/operations/test_operation_executor.py::test_write_operations_refused_on_a_read_only_account`, `tests/protocol/tools/domains/test_domain_write_tools.py::test_writes_are_refused_on_a_read_only_account`, `tests/operations/test_order_executor.py::test_read_only_accounts_never_buy`, `tests/protocol/tools/livedns/test_livedns_write_tools.py::test_writes_are_refused_on_a_read_only_account`, `test_livedns_zone_change_tools.py::test_a_zone_change_is_refused_on_a_read_only_account` |
| An account made read-only while a write waits does not change anything. | `test_operation_executor.py::test_a_read_only_toggle_during_the_token_read_stops_the_write`, `test_order_executor.py::test_a_read_only_toggle_during_the_last_token_read_does_not_buy` |
| A destructive operation runs only after the user's confirmation, given outside the model. | `test_operation_executor.py::test_refused_confirmation_has_no_effect`, `test_domain_write_tools.py::test_risky_changes_wait_for_the_confirmation`, `tests/protocol/app/test_accounts_app_tools.py::test_an_app_call_alone_never_confirms`, `test_livedns_write_tools.py::test_destructive_writes_wait_for_the_confirmation` |
| A confirmation is valid once, for the same operation, parameters, account and environment. | `tests/confirmation/test_pending_confirmations.py::test_confirmation_for_another_operation`, `::test_accepted_confirmation_is_used_once`, `test_operation_executor.py::test_a_confirmation_is_bound_to_the_account_environment`, `tests/protocol/tools/test_accounts_tools.py::test_invented_or_reused_confirmation_is_refused` |
| An order is placed only at the price the user confirmed. | `test_order_executor.py::test_a_price_change_cancels_the_order`, `::test_a_new_price_does_not_match_the_confirmation` |
| A Personal Access Token never reaches the model nor the logs. | `test_accounts_tools.py::test_list_accounts_never_shows_secrets`, `tests/accounts/test_account_service.py::test_list_is_sorted_and_secret_free` |
| A private input typed by the user never reaches the model: not in the result, not in the Gandi error details, not in the page shown again. | `tests/operations/test_operation_executor.py::test_private_inputs_are_typed_on_the_page_and_kept_from_the_model`, `::test_gandi_details_are_dropped_when_values_were_typed`, `tests/local_pages/starlette/test_starlette_local_page_server.py::test_a_missing_or_invalid_private_input_shows_the_page_again`, `tests/confirmation/test_confirmation_service.py::test_private_inputs_skip_channels_that_cannot_collect_them` |
| An authorization code typed by the user never reaches the model. | `test_operation_executor.py::test_a_short_secret_is_hidden_inside_any_text_of_the_result`, `tests/operations/test_secret_echo.py::test_a_short_secret_is_hidden_inside_any_text`, `test_order_executor.py::test_a_transfer_never_echoes_its_code`, `::test_a_refused_transfer_never_echoes_its_code`, `test_domain_write_tools.py::test_a_typed_code_is_never_echoed_to_the_model` |
| Domain contacts reach the model only as type and country, unless the user asks for details. | `tests/protocol/tools/domains/test_domain_tools.py::test_contacts_and_authorization_code_are_hidden_by_default`, `tests/domains/contacts/test_contact_redactor.py::test_contacts_are_found_at_any_depth_and_in_lists` |
| No mail address (mailbox, alias, forward source or destination) nor responder message reaches the model, in a result, an error or a log. | `tests/protocol/tools/mail/test_mail_read_tools.py::test_no_address_nor_message_reaches_the_model`, `::test_bad_references_and_domains_are_explained`, `tests/protocol/test_error_presenter.py::test_addresses_in_gandi_details_are_hidden`, `tests/content/test_address_redactor.py::test_keys_and_texts_are_filtered_at_any_depth`, `tests/operations/mail/test_mail_reads.py::test_a_mailbox_is_shown_to_the_model_without_personal_data`, `tests/protocol/tools/mail/test_mail_write_tools.py::test_a_mailbox_is_created_without_its_address_nor_password_reaching_the_model`, `::test_a_deletion_shows_the_address_on_the_local_page_only`, `::test_a_responder_message_never_goes_through_the_model`, `::test_mail_forwards_are_managed_with_typed_or_given_values` |
| A mailbox password never reaches the model, a result nor a log; it is typed on the local page, or given by the App. | `tests/protocol/tools/mail/test_mail_write_tools.py::test_a_password_is_typed_on_the_page_or_given_by_the_app_only`, `tests/mail/changes/test_new_mailbox.py::test_addresses_aliases_and_passwords_are_kept_out_of_the_representation` |
| A confirmation naming a mail address is shown outside the model only. | `tests/confirmation/test_confirmation_service.py::test_a_private_description_is_only_shown_outside_the_model`, `tests/protocol/tools/mail/test_mail_write_tools.py::test_a_deletion_shows_the_address_on_the_local_page_only`, `::test_a_renewal_is_checked_quoted_and_confirmed` |
| A mailbox is created only in a free slot, at an address no mailbox nor mail forward of the domain uses. | `tests/protocol/tools/mail/test_mail_write_tools.py::test_a_creation_without_a_free_slot_or_on_a_used_address_is_explained`, `tests/operations/mail/writes/test_mail_writes.py::test_a_creation_is_refused_without_a_free_slot_or_on_a_used_address` |
| The legacy mail offer orders nothing, and a slot is refunded only when free and refundable. | `tests/protocol/tools/mail/test_mail_write_tools.py::test_the_legacy_offer_orders_nothing_and_purges`, `::test_every_model_and_app_write_reaches_gandi`, `tests/operations/mail/orders/test_mail_orders.py::test_the_legacy_offer_orders_nothing`, `tests/mail/gandi/legacy/test_legacy_mail_gateway.py::test_only_a_free_refundable_slot_is_refunded` |
| A mail order is placed only at the price confirmed by the user, quoted again just before the order, after its dry run when Gandi offers one; the mail orders are listed only when `features.mail_orders` is on (ADR 23). | `tests/protocol/tools/mail/test_mail_write_tools.py::test_a_renewal_is_checked_quoted_and_confirmed`, `tests/operations/mail/orders/test_mail_orders.py::test_a_mailbox_is_renewed_at_the_price_of_its_type_after_a_dry_run`, `tests/protocol/tools/mail/test_mail_write_tools.py::test_the_mail_orders_are_hidden_behind_their_feature_flag` |
| No certificate contact (contact, identity, jurisdiction, owner) nor certificate or CSR text reaches the model. | `tests/protocol/tools/certificates/test_certificate_read_tools.py::test_no_contact_nor_pem_text_reaches_the_model`, `tests/content/test_certificate_redactor.py::test_contacts_are_hidden_and_pem_texts_withheld_at_any_depth` |
| A CSR is read from the work directory only, as one bounded PEM signing request; a private key or another file is refused without being shown. | `tests/protocol/tools/certificates/test_certificate_read_tools.py::test_a_missing_or_wrong_csr_file_is_explained`, `tests/certificates/test_certificate_values.py::test_anything_else_is_refused` |
| A certificate download writes inside the work directory only, replaces no file unless asked, and checks both files before writing either. | `tests/protocol/tools/certificates/test_certificate_read_tools.py::test_an_existing_file_stops_the_download_before_anything_is_written`, `tests/operations/certificate/test_certificate_download.py::test_default_names_and_intermediate_names_are_checked` |
| A certificate is revoked only when valid, and updated only when Gandi offers it, after a confirmation naming it; a resumed change is checked again. | `tests/protocol/tools/certificates/test_certificate_write_tools.py::test_only_a_valid_certificate_is_revoked_after_confirmation`, `::test_a_resumed_revocation_checks_the_certificate_again`, `::test_an_update_needs_a_change_and_a_reissuable_certificate` |
| A certificate order is listed only with `features.certificate_orders`, fits its package, and is placed only at the price confirmed by the user, quoted again just before the order, after its dry run. | `tests/protocol/tools/certificates/test_certificate_write_tools.py::test_the_orders_are_listed_only_behind_their_flag`, `::test_an_order_refuses_names_the_package_does_not_cover`, `::test_an_order_without_a_price_is_refused`, `::test_an_order_lists_the_names_and_the_price_then_orders_one_year` |
| A read-only account changes and orders no certificate. | `tests/protocol/tools/certificates/test_certificate_write_tools.py::test_a_read_only_account_changes_and_orders_nothing` |
| A mail reference designates a mailbox or a mail forward of its own account only, and does not reveal the address. | `test_mail_read_tools.py::test_references_are_stable_and_specific_to_the_account`, `tests/mail/hmac/test_hmac_mail_reference_codec.py::test_a_reference_depends_on_the_account_the_kind_and_the_key`, `::test_a_reference_is_stable_and_does_not_reveal_the_address` |
| An address given to the mail tools is refused in linear time when malformed. | `tests/mail/test_mail_values.py::test_a_long_malformed_address_is_refused_quickly`, `tests/content/test_address_redactor.py::test_long_texts_are_scanned_in_linear_time` |
| A long Gandi text never reaches the model. | `test_domain_tools.py::test_follow_up_and_claims_hide_personal_data_and_long_texts`, `::test_long_gandi_error_details_are_withheld`, `test_livedns_app_tools.py::test_the_app_gets_long_values_in_full` |
| The secret of a TSIG key never reaches the model, even inside a configuration sample. | `tests/protocol/tools/livedns/test_livedns_read_tools.py::test_tsig_secrets_never_reach_the_model`, `::test_a_tsig_sample_whose_secret_is_unknown_never_reaches_the_model`, `tests/operations/livedns/test_livedns_endpoints.py::test_a_sample_whose_secret_cannot_be_hidden_is_refused`, `::test_the_full_tsig_sample_goes_to_a_private_file_only`, `tests/content/test_secret_field_filter.py::test_a_secret_repeated_in_a_text_is_hidden` |
| No file is written outside the work directory, and no file is replaced unless the user asked for it. | `tests/files/local/test_local_work_directory.py::test_paths_leading_out_or_not_allowed_are_refused`, `::test_a_symbolic_link_leading_out_is_refused`, `::test_an_existing_file_is_kept_unless_overwriting_is_asked`, `test_livedns_read_tools.py::test_exports_refuse_existing_files_and_paths_out_of_the_directory` |
| A file holding a TSIG secret is readable by its owner only (POSIX). | `test_local_work_directory.py::test_a_private_file_is_readable_by_its_owner_only` |
| The content of an exported file never reaches the model. | `test_livedns_read_tools.py::test_a_zone_is_exported_to_a_file_out_of_the_conversation` |
| A record value with a control character, a newline, or the wrong shape for its type never reaches Gandi. | `tests/protocol/tools/livedns/test_livedns_write_tools.py::test_invalid_records_never_reach_gandi`, `tests/livedns/test_write_values.py::test_invalid_record_values_are_refused`, `::test_values_of_the_wrong_shape_are_refused` |
| A zone change runs only after the user saw its effect and confirmed it outside the model; the snapshot first is the user's choice, never the model's. | `tests/protocol/tools/livedns/test_livedns_zone_change_tools.py::test_a_zone_change_reads_its_effect_then_waits_for_the_user`, `::test_the_option_is_asked_in_the_client_form`, `tests/operations/test_operation_executor.py::test_a_confirmed_operation_is_prepared_once_and_gets_the_option_choice` |
| When the snapshot chosen by the user fails, the zone is not changed. | `tests/operations/livedns/test_zone_change.py::test_a_failed_snapshot_changes_nothing` |
| A confirmed import sends exactly the file the user confirmed; a file changed since needs a new confirmation. | `test_livedns_zone_change_tools.py::test_an_import_sends_the_file_and_a_changed_file_needs_a_new_confirmation`, `tests/operations/livedns/test_zone_change.py::test_an_import_sends_the_zone_file_and_is_bound_to_its_content` |
| The content of an imported file never reaches the model; a file larger than the limit is never read. | `test_livedns_zone_change_tools.py::test_an_imported_file_reaches_gandi_only`, `::test_a_too_large_zone_file_is_refused` |
| User input never changes the structure of a Gandi API path. | `tests/gandi/http/test_http_gandi_client.py::test_encodes_user_input_in_path_segments`, `tests/operations/endpoint/test_endpoint_operation.py::test_refuses_invalid_arguments`, `test_livedns_read_tools.py::test_invalid_record_names_and_types_never_reach_gandi`, `tests/livedns/test_record_name.py::test_invalid_names_are_refused` |
| App-only tools cannot be called outside the MCP App. | `test_accounts_app_tools.py::test_app_tools_are_refused_without_mcp_apps`, `test_livedns_app_tools.py::test_the_records_reader_is_refused_without_mcp_apps`, `test_mail_read_tools.py::test_the_app_tools_show_the_addresses_to_the_app_only`, `tests/protocol/tools/mail/test_mail_write_tools.py::test_a_password_is_typed_on_the_page_or_given_by_the_app_only`, `tests/protocol/app/test_organization_app_tools.py::test_the_tools_are_refused_without_mcp_apps` |
| A local page answers only its single-use code, from the user's browser. | `tests/local_pages/starlette/test_starlette_local_page_server.py::test_untrusted_requests_are_refused`, `::test_unknown_and_expired_pages`, `::test_confirmation_is_answered_once` |
| Untrusted Gandi data shown on a local page cannot inject markup. | `test_starlette_local_page_server.py::test_confirmation_page_escapes_untrusted_data` |

### Web Hosting

| Guarantee | Test |
| --- | --- |
| A read-only account can read Web Hosting instances and virtual hosts through its own token. A virtual host is scoped to one Web Hosting instance. Invalid account, identifier, domain name or page values cause no Gandi request. | `tests/protocol/tools/web_hosting/test_web_hosting_tools.py::test_reads_are_scoped_paginated_and_minimized`, `::test_invalid_inputs_never_reach_gandi` |
| Web Hosting results sent to the model are allowlisted and framed as untrusted. Connection details, application settings and upstream error details stay private. A denied or malformed upstream response returns an error. | `tests/protocol/tools/web_hosting/test_web_hosting_tools.py::test_reads_are_scoped_paginated_and_minimized`, `::test_failed_reads_keep_upstream_content_private` |
| The Web Hosting tab calls the existing read tools with the selected account and instance. It shows only the fields needed for browsing, rejects details with an unrelated identifier and discards results after an account switch. | `ui/tests/api/mcp/mcp-web-hosting-api.test.ts`, `ui/tests/components/web-hosting/web-hosting-screen.test.tsx` |
| Only a writable account can create or delete a virtual host or purge its cache. Invalid instance identifiers or domain names cause no Gandi request. Creation sends only the virtual host domain name. | `tests/protocol/tools/web_hosting/test_web_hosting_tools.py::test_writes_require_writable_account_and_valid_target`, `::test_creation_sends_only_domain_name_and_reports_acceptance` |
| Virtual host deletion and cache purge require a one-use confirmation bound to the operation, account, instance identifier and domain name. | `tests/protocol/tools/web_hosting/test_web_hosting_tools.py::test_destructive_writes_require_one_confirmation_for_the_operation_and_target` |
| Only a writable account can change a virtual host's HTTPS strategy. Invalid strategies or targets cause no Gandi request. The update sends only the strategy after a one-use confirmation bound to the operation, account, instance identifier, domain name and strategy. It returns allowlisted operational metadata and keeps upstream error details private. | `tests/protocol/tools/web_hosting/test_web_hosting_tools.py::test_writes_require_writable_account_and_valid_target`, `::test_https_strategy_update_requires_confirmation_of_the_exact_change`, `::test_failed_writes_keep_upstream_content_private` |
| Creation exposes allowlisted virtual host metadata. A denied or unexpected write response exposes no upstream details. | `tests/protocol/tools/web_hosting/test_web_hosting_tools.py::test_creation_sends_only_domain_name_and_reports_acceptance`, `::test_failed_writes_keep_upstream_content_private` |

### Billing, Organization and token renewal

| Guarantee | Tests that try to break it |
| --- | --- |
| A read-only account can read its own billing summary and prices. Gandi controls access to another organization's billing summary. | `tests/protocol/tools/billing/test_billing_tools.py::test_read_only_account_can_read_its_billing_and_gandi_controls_other_access`, `::test_read_only_account_can_read_prices_with_filters` |
| User identity exposes only the sharing identifier, user name and language. Organization and customer results expose only the public fields allowed by `OrganizationRedactor.filter`. Organization API errors omit upstream free text. | `tests/protocol/tools/organizations/test_organization_resource_tools.py::test_account_can_read_minimized_identity_and_organizations`, `::test_deletion_waits_for_confirmation_and_explains_a_gandi_conflict`, `tests/protocol/tools/test_organization_tools.py::test_list_organizations_filters_and_sorts_public_fields`, `tests/content/test_organization_redactor.py::test_personal_names_in_orgname_are_withheld`, `::test_nested_and_mistyped_fields_cannot_expose_private_data` |
| Deleting an organization, deleting a customer and releasing a customer require a writable account and confirmation for that target on the local page. | `tests/protocol/tools/organizations/test_organization_resource_tools.py::test_read_only_account_cannot_remove_organizations_or_customers`, `::test_deletion_waits_for_confirmation_and_explains_a_gandi_conflict`, `::test_customer_release_requires_confirmation_of_the_target`, `::test_removal_confirmation_cannot_be_reused_for_another_target` |
| Organization and customer creation and updates require a writable account and local confirmation for the requested fields and settings. Current and edited private details stay outside the model, and unchanged prefilled values are omitted. Customer email propagation beyond the customer requires an edited email in that confirmation. | `tests/protocol/tools/organizations/test_organization_resource_tools.py::test_read_only_account_cannot_edit_organizations_or_customers`, `::test_creation_requires_private_inputs_and_returns_only_the_id`, `::test_updates_prefill_only_selected_fields_and_bind_the_confirmation`, `::test_organization_settings_alone_require_confirmation`, `::test_customer_email_propagation_requires_the_confirmed_email`, `tests/local_pages/starlette/test_starlette_local_page_server.py::test_prefill_is_escaped_and_unchanged_values_are_omitted` |
| Renewal accepts writable and read-only accounts and runs only after confirmation of the account and its valid expiry, when provided. The result gives the expiry and next step without exposing either token. | `tests/protocol/tools/test_accounts_tools.py::test_token_renewal_waits_for_confirmation_and_hides_tokens`, `::test_invalid_token_expiry_is_refused_before_confirmation`, `::test_renewal_confirmation_is_bound_to_its_account_and_expiry` |
| Renewal replaces the saved token only after Gandi verifies the same sharing identifier. | `tests/accounts/test_token_renewal.py::test_renewal_keeps_the_previous_token_until_identity_matches` |
| Organization details reach the App only: the model tools keep minimizing them, and the App tools are refused to a client without MCP Apps. | `tests/protocol/app/test_organization_app_tools.py::test_the_app_reads_the_full_details`, `::test_the_model_tool_still_hides_the_details`, `::test_the_tools_are_refused_without_mcp_apps` |
| Details given by the App reach Gandi only when they are fields the write accepts, in the expected format, without control characters, with every required field; a read-only account writes nothing; an individual customer's names stay unchanged. | `tests/protocol/app/test_organization_app_tools.py::test_invalid_details_send_nothing`, `::test_a_read_only_account_writes_nothing`, `::test_individual_customer_names_stay_read_only`, `::test_updates_send_only_the_changed_values` |

## Configuration template entry points

| Entry point | Who can call it | Control |
| --- | --- | --- |
| `template_list` | MCP client with a selected account | `TemplateTools.template_list`, `OperationExecutor.run` |
| `template_details` | MCP client with a selected account | `TemplateTools.template_details`, `OperationExecutor.run` |
| `template_dispatch_status` | MCP client with a selected account | `TemplateTools.template_dispatch_status`, `OperationExecutor.run` |
| `template_create` | Writable account with private confirmation | `TemplateTools.template_create`, `OperationExecutor.run` |
| `template_update` | Writable account, with private confirmation for settings | `TemplateTools.template_update`, `OperationExecutor.run`, `TemplateWrite.execute` |
| `template_delete` | Writable account and user confirmation | `TemplateTools.template_delete`, `OperationExecutor.run`, `TemplateDeletion.execute` |
| `template_apply` | Writable account and user confirmation | `TemplateTools.template_apply`, `OperationExecutor.run`, `TemplateApplication.execute` |
| `app_template_details` | MCP App and selected account | `TemplateAppTools._only_apps`, `OperationExecutor.run` |
| `app_template_create` | MCP App and writable account | `TemplateAppTools._only_apps`, `OperationExecutor.run` |
| `app_template_update` | MCP App and writable account | `TemplateAppTools._only_apps`, `OperationExecutor.run`, `TemplateWrite.execute` |

| Guarantee | Regression test |
| --- | --- |
| A read-only account changes no configuration template or domain. | `tests/protocol/tools/templates/test_template_tools.py::test_read_only_accounts_refuse_all_template_writes` |
| Template settings stay private. The model sees metadata and dispatch states only. | `tests/protocol/tools/templates/test_template_tools.py::test_metadata_stays_minimized_and_app_reads_private_settings`, `::test_create_collects_settings_privately_and_ignores_echo`, `::test_edit_and_delete_enforce_editability_and_hide_errors` |
| A configuration template is applied only to the confirmed domain. A template dispatch is read from a fixed Gandi path. | `tests/protocol/tools/templates/test_template_tools.py::test_application_requires_confirmation_and_returns_dispatch_id`, `tests/templates/test_template_values.py::test_extract_reference_without_exposing_the_url` |
| Only editable configuration templates can be updated or deleted. Deletion requires confirmation. | `tests/protocol/tools/templates/test_template_tools.py::test_edit_and_delete_enforce_editability_and_hide_errors` |
| Malformed settings are refused without revealing private values. | `tests/templates/test_template_values.py::test_invalid_settings_are_refused_without_private_values` |
