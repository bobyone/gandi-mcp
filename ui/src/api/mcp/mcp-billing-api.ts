// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { BillingError, type BillingSummary, type PrepaidAccount } from "../billing";
import type { BillingApi } from "../billing-api";
import { callTool, type ToolCaller } from "./tool-caller";

type Wire = Record<string, unknown>;

function record(value: unknown): Wire | null {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Wire)
    : null;
}

/** A number of Gandi, given as a number or a decimal text; anything else gives null. */
export function amount(value: unknown): number | null {
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  if (typeof value === "string" && /^-?\d+(?:\.\d+)?$/.test(value.trim())) {
    return Number(value.trim());
  }
  return null;
}

function prepaid(value: unknown): PrepaidAccount | null {
  const wire = record(value);
  if (wire === null) return null;
  const currency = typeof wire.currency === "string" && /^[A-Z]{3}$/.test(wire.currency);
  return {
    amount: amount(wire.amount),
    currency: currency ? (wire.currency as string) : null,
    warningThreshold: amount(wire.warning_threshold),
  };
}

/** Calls the `billing_summary` tool shared with the model (ADR 12). */
export class McpBillingApi implements BillingApi {
  constructor(private readonly caller: ToolCaller) {}

  async summary(account: string, organizationId?: string): Promise<BillingSummary> {
    const result = await callTool(
      this.caller,
      "billing_summary",
      { account, ...(organizationId !== undefined && { organization_id: organizationId }) },
      (message) => new BillingError(message),
    );
    const wire = record(result.untrusted_data) ?? {};
    return {
      annualBalance: amount(wire.annual_balance),
      outstandingAmount: amount(wire.outstanding_amount),
      prepaid: prepaid(wire.prepaid),
    };
  }
}
