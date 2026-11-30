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
4. On a writable account, call `organization_delete` or
   `organization_customer_delete` to delete the selected resource. Call
   `organization_customer_release` to release a customer from the reseller.
   Confirm on the private local page. Once you have answered, call again with
   the same arguments and the returned `confirmation_id`.

Gandi can refuse deletion if the organization or customer holds products, or
if the organization still has prepaid money. See the
[Organization API](https://api.gandi.net/docs/organization/).
