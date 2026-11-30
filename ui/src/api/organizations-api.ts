// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import type {
  CustomerChanges,
  CustomerDraft,
  CustomerPage,
  OrganizationChanges,
  OrganizationDetails,
  OrganizationDraft,
  UserIdentity,
} from "./organization";
import type { PendingConfirmation } from "./pending-confirmation";

/**
 * Organization operations offered to the MCP App; each rejects with an
 * `OrganizationsError`. The details are read and written by app-only tools; the
 * deletions and releases are confirmed by the user outside the App, and may come
 * back pending.
 */
export interface OrganizationsApi {
  identity(account: string): Promise<UserIdentity>;
  organization(account: string, organizationId: string): Promise<OrganizationDetails>;
  customers(
    account: string,
    organizationId: string,
    page: number,
    perPage: number,
  ): Promise<CustomerPage>;
  customer(
    account: string,
    organizationId: string,
    customerId: string,
  ): Promise<OrganizationDetails>;
  /** Returns the identifier of the new organization, when Gandi gives it. */
  createOrganization(account: string, draft: OrganizationDraft): Promise<string | null>;
  updateOrganization(
    account: string,
    organizationId: string,
    changes: OrganizationChanges,
  ): Promise<void>;
  deleteOrganization(
    account: string,
    organizationId: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null>;
  createCustomer(
    account: string,
    organizationId: string,
    draft: CustomerDraft,
  ): Promise<string | null>;
  updateCustomer(
    account: string,
    organizationId: string,
    customerId: string,
    changes: CustomerChanges,
  ): Promise<void>;
  deleteCustomer(
    account: string,
    organizationId: string,
    customerId: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null>;
  releaseCustomer(
    account: string,
    organizationId: string,
    customerId: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null>;
}
