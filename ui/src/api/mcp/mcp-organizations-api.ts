// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import {
  DETAIL_FIELDS,
  OrganizationsError,
  type CustomerChanges,
  type CustomerDraft,
  type CustomerPage,
  type Details,
  type OrganizationChanges,
  type OrganizationDetails,
  type OrganizationDraft,
  type UserIdentity,
} from "../organization";
import type { OrganizationsApi } from "../organizations-api";
import type { PendingConfirmation } from "../pending-confirmation";
import { callTool, pendingOf, type ToolCaller } from "./tool-caller";

type Wire = Record<string, unknown>;

function record(value: unknown): Wire | null {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Wire)
    : null;
}

function text(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function details(wire: Wire): Details {
  const found: Record<string, string> = {};
  for (const field of DETAIL_FIELDS) {
    const value = text(wire[field]);
    if (value !== null) found[field] = value;
  }
  return found;
}

function organization(value: unknown): OrganizationDetails | null {
  const wire = record(value);
  const id = wire !== null ? text(wire.id) : null;
  if (wire === null || id === null) return null;
  return {
    id,
    name: text(wire.name) ?? "",
    type: text(wire.type) ?? "",
    country: text(wire.country),
    language: text(wire.lang),
    reseller: wire.reseller === true,
    details: details(wire),
  };
}

/** The defined values only: an absent setting is not sent. */
function defined(values: Record<string, unknown>): Record<string, unknown> {
  return Object.fromEntries(Object.entries(values).filter(([, value]) => value !== undefined));
}

/**
 * Calls the app-only tools that read and write the organization details (ADR 28),
 * and the confirmed removal tools of the model (ADR 12).
 */
export class McpOrganizationsApi implements OrganizationsApi {
  constructor(private readonly caller: ToolCaller) {}

  async identity(account: string): Promise<UserIdentity> {
    const result = await this.call("app_user_identity", { account });
    const wire = record(result.untrusted_data) ?? {};
    return { username: text(wire.username) ?? "", details: details(wire) };
  }

  async organization(account: string, organizationId: string): Promise<OrganizationDetails> {
    return this.found(
      await this.call("app_organization", { account, organization_id: organizationId }),
    );
  }

  async customers(
    account: string,
    organizationId: string,
    page: number,
    perPage: number,
  ): Promise<CustomerPage> {
    const result = await this.call("app_organization_customers", {
      account,
      organization_id: organizationId,
      page,
      per_page: perPage,
    });
    const items: unknown[] = Array.isArray(result.untrusted_data) ? result.untrusted_data : [];
    return {
      customers: items.flatMap((item) => {
        const found = organization(item);
        return found !== null ? [found] : [];
      }),
      total: typeof result.total_count === "number" ? result.total_count : null,
    };
  }

  async customer(
    account: string,
    organizationId: string,
    customerId: string,
  ): Promise<OrganizationDetails> {
    return this.found(
      await this.call("app_organization_customer", {
        account,
        organization_id: organizationId,
        customer_id: customerId,
      }),
    );
  }

  async createOrganization(account: string, draft: OrganizationDraft): Promise<string | null> {
    const result = await this.call("app_organization_create", {
      account,
      organization_type: draft.type,
      country: draft.country,
      language: draft.language,
      reseller: draft.reseller,
      details: draft.details,
    });
    return text(record(result.untrusted_data)?.id);
  }

  async updateOrganization(
    account: string,
    organizationId: string,
    changes: OrganizationChanges,
  ): Promise<void> {
    await this.call("app_organization_update", {
      account,
      organization_id: organizationId,
      details: changes.details,
      ...defined({
        country: changes.country,
        language: changes.language,
        reseller: changes.reseller,
      }),
    });
  }

  async deleteOrganization(
    account: string,
    organizationId: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null> {
    return this.confirmed("organization_delete", account, organizationId, null, confirmationId);
  }

  async createCustomer(
    account: string,
    organizationId: string,
    draft: CustomerDraft,
  ): Promise<string | null> {
    const result = await this.call("app_customer_create", {
      account,
      organization_id: organizationId,
      organization_type: draft.type,
      country: draft.country,
      details: draft.details,
    });
    return text(record(result.untrusted_data)?.id);
  }

  async updateCustomer(
    account: string,
    organizationId: string,
    customerId: string,
    changes: CustomerChanges,
  ): Promise<void> {
    await this.call("app_customer_update", {
      account,
      organization_id: organizationId,
      customer_id: customerId,
      details: changes.details,
      ...defined({
        country: changes.country,
        language: changes.language,
        email_propagation: changes.emailPropagation,
      }),
    });
  }

  async deleteCustomer(
    account: string,
    organizationId: string,
    customerId: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null> {
    return this.confirmed(
      "organization_customer_delete",
      account,
      organizationId,
      customerId,
      confirmationId,
    );
  }

  async releaseCustomer(
    account: string,
    organizationId: string,
    customerId: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null> {
    return this.confirmed(
      "organization_customer_release",
      account,
      organizationId,
      customerId,
      confirmationId,
    );
  }

  private async confirmed(
    tool: string,
    account: string,
    organizationId: string,
    customerId: string | null,
    confirmationId: string | undefined,
  ): Promise<PendingConfirmation | null> {
    return pendingOf(
      await this.call(tool, {
        account,
        organization_id: organizationId,
        ...(customerId !== null && { customer_id: customerId }),
        ...(confirmationId !== undefined && { confirmation_id: confirmationId }),
      }),
    );
  }

  private found(result: Record<string, unknown>): OrganizationDetails {
    const found = organization(result.untrusted_data);
    if (found === null) throw new OrganizationsError("");
    return found;
  }

  private call(name: string, args: Record<string, unknown>): Promise<Record<string, unknown>> {
    return callTool(this.caller, name, args, (message) => new OrganizationsError(message));
  }
}
