// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { describe, expect, it, vi } from "vitest";
import { BillingError } from "../../../src/api/billing";
import { McpBillingApi, amount } from "../../../src/api/mcp/mcp-billing-api";
import { McpOrganizationsApi } from "../../../src/api/mcp/mcp-organizations-api";
import type { ToolCaller } from "../../../src/api/mcp/tool-caller";
import { OrganizationsError } from "../../../src/api/organization";

type Result = Awaited<ReturnType<ToolCaller["callServerTool"]>>;

function caller(...results: Result[]) {
  const fake = vi.fn<ToolCaller["callServerTool"]>();
  for (const result of results) fake.mockResolvedValueOnce(result);
  return { callServerTool: fake };
}

function framed(data: unknown, extra: Record<string, unknown> = {}): Result {
  return { structuredContent: { notice: "untrusted", untrusted_data: data, ...extra } };
}

function calls(fake: ReturnType<typeof caller>) {
  return fake.callServerTool.mock.calls.map((call) => call[0] as unknown);
}

const WIRE = {
  id: "org-1",
  name: "Ada SARL",
  type: "company",
  country: "FR",
  lang: "fr",
  reseller: true,
  corporate: true,
  orgname: "Ada SARL SAS",
  email: "ada@example.org",
  phone: "+33.123456789",
  streetaddr: "1 Test Street",
  siren: 123456789,
  unknown: "ignored",
};

describe("McpOrganizationsApi", () => {
  it("reads the identity and the details through the app-only tools", async () => {
    const fake = caller(
      framed({ id: "u-1", username: "ada", firstname: "Ada", email: "ada@example.org" }),
      framed(WIRE),
    );
    const api = new McpOrganizationsApi(fake);

    await expect(api.identity("Perso")).resolves.toEqual({
      username: "ada",
      details: { firstname: "Ada", email: "ada@example.org" },
    });
    await expect(api.organization("Perso", "org-1")).resolves.toEqual({
      id: "org-1",
      name: "Ada SARL",
      type: "company",
      country: "FR",
      language: "fr",
      reseller: true,
      details: {
        name: "Ada SARL",
        orgname: "Ada SARL SAS",
        email: "ada@example.org",
        phone: "+33.123456789",
        streetaddr: "1 Test Street",
      },
    });
    expect(calls(fake)).toEqual([
      { name: "app_user_identity", arguments: { account: "Perso" } },
      { name: "app_organization", arguments: { account: "Perso", organization_id: "org-1" } },
    ]);
  });

  it("lists and reads the customers, skipping invalid items", async () => {
    const fake = caller(
      framed([WIRE, { name: "No identifier" }, 3], { total_count: 2 }),
      framed({ withheld: "long_text" }),
      framed([]),
    );
    const api = new McpOrganizationsApi(fake);

    const page = await api.customers("Perso", "org-1", 2, 25);
    await expect(api.customer("Perso", "org-1", "c-1")).rejects.toBeInstanceOf(OrganizationsError);
    const empty = await api.customers("Perso", "org-1", 1, 25);

    expect(page.total).toBe(2);
    expect(page.customers.map((item) => item.id)).toEqual(["org-1"]);
    expect(empty).toEqual({ customers: [], total: null });
    expect(calls(fake)).toEqual([
      {
        name: "app_organization_customers",
        arguments: { account: "Perso", organization_id: "org-1", page: 2, per_page: 25 },
      },
      {
        name: "app_organization_customer",
        arguments: { account: "Perso", organization_id: "org-1", customer_id: "c-1" },
      },
      {
        name: "app_organization_customers",
        arguments: { account: "Perso", organization_id: "org-1", page: 1, per_page: 25 },
      },
    ]);
  });

  it("gives the details to the app-only writes, and only the changed settings", async () => {
    const fake = caller(
      framed({ id: "org-2" }),
      framed(null, { status: "done" }),
      framed(null),
      framed({ id: 4 }),
      framed(null),
    );
    const api = new McpOrganizationsApi(fake);
    const details = { name: "Ada", email: "ada@example.org" };

    await expect(
      api.createOrganization("Perso", {
        type: "company",
        country: "FR",
        language: "fr",
        reseller: false,
        details,
      }),
    ).resolves.toBe("org-2");
    await api.updateOrganization("Perso", "org-1", { language: "en", details: {} });
    await api.updateOrganization("Perso", "org-1", {
      country: "BE",
      reseller: true,
      details: { city: "Lyon" },
    });
    await expect(
      api.createCustomer("Perso", "org-1", { type: "individual", country: "FR", details }),
    ).resolves.toBeNull();
    await api.updateCustomer("Perso", "org-1", "c-1", {
      emailPropagation: "match",
      details: { email: "new@example.org" },
    });

    expect(calls(fake)).toEqual([
      {
        name: "app_organization_create",
        arguments: {
          account: "Perso",
          organization_type: "company",
          country: "FR",
          language: "fr",
          reseller: false,
          details,
        },
      },
      {
        name: "app_organization_update",
        arguments: { account: "Perso", organization_id: "org-1", details: {}, language: "en" },
      },
      {
        name: "app_organization_update",
        arguments: {
          account: "Perso",
          organization_id: "org-1",
          details: { city: "Lyon" },
          country: "BE",
          reseller: true,
        },
      },
      {
        name: "app_customer_create",
        arguments: {
          account: "Perso",
          organization_id: "org-1",
          organization_type: "individual",
          country: "FR",
          details,
        },
      },
      {
        name: "app_customer_update",
        arguments: {
          account: "Perso",
          organization_id: "org-1",
          customer_id: "c-1",
          details: { email: "new@example.org" },
          email_propagation: "match",
        },
      },
    ]);
  });

  it("removes through the confirmed model tools, which may come back pending", async () => {
    const pending = { structuredContent: { status: "confirmation_pending", confirmation_id: "c" } };
    const fake = caller(pending, framed(null, { status: "done" }), pending, pending);
    const api = new McpOrganizationsApi(fake);

    await expect(api.deleteOrganization("Perso", "org-1")).resolves.toEqual({
      confirmationId: "c",
    });
    await expect(api.deleteOrganization("Perso", "org-1", "c")).resolves.toBeNull();
    await api.deleteCustomer("Perso", "org-1", "c-1");
    await api.releaseCustomer("Perso", "org-1", "c-1", "x");

    expect(calls(fake)).toEqual([
      { name: "organization_delete", arguments: { account: "Perso", organization_id: "org-1" } },
      {
        name: "organization_delete",
        arguments: { account: "Perso", organization_id: "org-1", confirmation_id: "c" },
      },
      {
        name: "organization_customer_delete",
        arguments: { account: "Perso", organization_id: "org-1", customer_id: "c-1" },
      },
      {
        name: "organization_customer_release",
        arguments: {
          account: "Perso",
          organization_id: "org-1",
          customer_id: "c-1",
          confirmation_id: "x",
        },
      },
    ]);
  });

  it("explains a refusal with the message of the server", async () => {
    const fake = caller({ isError: true, content: [{ type: "text", text: "Refused." }] });

    await expect(new McpOrganizationsApi(fake).identity("Perso")).rejects.toThrow(
      new OrganizationsError("Refused."),
    );
  });
});

describe("McpBillingApi", () => {
  it("reads the billing summary of an account or an organization", async () => {
    const fake = caller(
      framed({
        annual_balance: 120.5,
        outstanding_amount: "0.00",
        prepaid: { amount: "42.10", currency: "EUR", warning_threshold: 10 },
      }),
      framed({ annual_balance: "n/a", prepaid: { amount: 1, currency: "euro" } }),
      framed("unexpected"),
    );
    const api = new McpBillingApi(fake);

    await expect(api.summary("Perso")).resolves.toEqual({
      annualBalance: 120.5,
      outstandingAmount: 0,
      prepaid: { amount: 42.1, currency: "EUR", warningThreshold: 10 },
    });
    await expect(api.summary("Perso", "org-1")).resolves.toEqual({
      annualBalance: null,
      outstandingAmount: null,
      prepaid: { amount: 1, currency: null, warningThreshold: null },
    });
    await expect(api.summary("Perso")).resolves.toEqual({
      annualBalance: null,
      outstandingAmount: null,
      prepaid: null,
    });
    expect(calls(fake)).toEqual([
      { name: "billing_summary", arguments: { account: "Perso" } },
      { name: "billing_summary", arguments: { account: "Perso", organization_id: "org-1" } },
      { name: "billing_summary", arguments: { account: "Perso" } },
    ]);
  });

  it("rejects with a billing error", async () => {
    const fake = caller({ isError: true, content: [{ type: "text", text: "No access." }] });

    await expect(new McpBillingApi(fake).summary("Perso")).rejects.toBeInstanceOf(BillingError);
  });

  it("reads amounts given as numbers or decimal texts only", () => {
    expect(amount(3)).toBe(3);
    expect(amount(" -2.5 ")).toBe(-2.5);
    expect(amount(Number.NaN)).toBeNull();
    expect(amount("1e3")).toBeNull();
    expect(amount(null)).toBeNull();
  });
});
