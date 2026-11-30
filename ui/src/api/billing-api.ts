// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import type { BillingSummary } from "./billing";

/** Billing reads offered to the MCP App; each rejects with a `BillingError`. */
export interface BillingApi {
  /** The billing summary of an account, or of one of its organizations. */
  summary(account: string, organizationId?: string): Promise<BillingSummary>;
}
