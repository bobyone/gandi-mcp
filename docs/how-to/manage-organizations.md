<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Manage organizations and customers

1. Call `user_identity` for the Gandi user behind the selected account.
2. Call `list_organizations` to find an organization. It accepts optional
   exact name and organization type filters and sorting by name, type or ID.
3. Call `organization_details` with that identifier. For a reseller, call
   `organization_customers` and use `organization_customer` for a single
   customer.
4. On a writable account, call `organization_create` with the organization
   type, country and language, or `organization_customer_create` with the
   reseller identifier, customer type and country. Enter the contact details
   on the private page. Use the international format `+33.123456789` for a
   phone or fax number, and a subdivision code such as `FR-IDF` for a state.
5. To edit, call `organization_update` or `organization_customer_update`
   with the target identifiers and the field names to edit. The private page
   shows their current values. Leave a field unchanged or blank to omit it
   from the update. For customer email changes, domain owners keep their current
   email by default. Select `match` to update matching addresses or `always`
   to update all domain owner addresses.
6. Call `organization_delete` or
   `organization_customer_delete` to delete the selected resource. Call
   `organization_customer_release` to release a customer from the reseller.

For each write, confirm on the private local page. Once you have answered, call
again with the same arguments and the returned `confirmation_id`.

## In the MCP App

Open the Gandi app and choose the "Organizations" tab. Select the account, then
"Details" on an organization: its details are shown, with "Edit" and "Delete".
A reseller also lists its customers, with "Add a customer" and, for each one,
"Edit", "Release" and "Delete". "Create an organization" opens the same form.
The details typed in the App go to Gandi only, never to the assistant. A
deletion or a release is confirmed in the App, then again outside it. Choose
"Continue" to finish it on the account where it started, even after switching
accounts. When the current language is unknown, the edit form shows "Not set".
Choose a language to set it, including English.

Gandi can refuse deletion if the organization or customer holds products, or
if the organization still has prepaid money. See the
[Organization API](https://api.gandi.net/docs/organization/).
