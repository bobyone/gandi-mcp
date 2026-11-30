// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
/** The billing summary of an account, as Gandi describes it: untrusted, every field checked. */

export interface PrepaidAccount {
  readonly amount: number | null;
  /** ISO 4217 code, or null when Gandi gives none. */
  readonly currency: string | null;
  readonly warningThreshold: number | null;
}

export interface BillingSummary {
  readonly annualBalance: number | null;
  readonly outstandingAmount: number | null;
  readonly prepaid: PrepaidAccount | null;
}

/** A billing read refused by the server; its message is already explained for the user. */
export class BillingError extends Error {
  override readonly name = "BillingError";
}
