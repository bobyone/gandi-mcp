<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Read the billing

1. Call `billing_summary` to read the annual balance, outstanding amount and
   prepaid account (when present) for the selected account. Give an
   `organization_id` from `list_organizations` to select another organization.
2. Call `billing_prices` with the `product_type`, product `names` and
   `processes`. For example, request the `domain` type, `.com` and `create`.
   Use `currency`, `country`, `extension`, `duration_unit` and
   `max_duration` when the result needs filtering.
3. Interpret a price band as a price per unit of duration. Read the currency of
   the response before quoting a price. A request can return an empty catalogue.

In the MCP App, open the "Accounts" tab and choose "Billing" in the actions of
an account: the panel shows its billing summary and offers "Renew the token".

Both tools work on a read-only account. See the [Billing API](https://api.gandi.net/docs/billing/).
