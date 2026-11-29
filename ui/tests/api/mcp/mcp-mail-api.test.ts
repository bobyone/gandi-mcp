// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { describe, expect, it, vi } from "vitest";
import { MailError } from "../../../src/api/mail";
import { McpMailApi } from "../../../src/api/mcp/mcp-mail-api";
import type { ToolCaller } from "../../../src/api/mcp/tool-caller";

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

const PENDING: Result = {
  structuredContent: { status: "confirmation_pending", confirmation_id: "c-1" },
};
const DONE: Result = framed({ reference: "mbx-1" }, { status: "done" });
const ADA = {
  reference: "mbx-1",
  domain: "example.com",
  offer: "current",
  address: "ada@example.com",
  mailbox_type: "standard",
  quota: 3_000_000,
  quota_used: 1_500_000,
  expires_at: "2027-01-01T00:00:00Z",
  autorenew: true,
  aliases: ["info", 3],
  responder: { active: true, message: "Away", starts_at: "2026-12-24T00:00:00Z" },
};

describe("McpMailApi", () => {
  it("lists the mail domains and reads one with its details", async () => {
    const fake = caller(
      framed([{ domain: "example.com", offer: "current", free_slots: 1 }, { domain: 3 }, "odd"]),
      framed({
        domain: "old.example",
        offer: "legacy",
        mail_settings: { antispam: "active", dkim: 4 },
      }),
      framed({
        domain: "example.com",
        offer: "current",
        dns_validation: { mx: true, spf: false, dkim: "odd" },
      }),
      framed({ domain: "x.example", offer: "other" }),
    );
    const api = new McpMailApi(fake);

    expect(await api.domains("Perso")).toEqual([
      {
        name: "example.com",
        offer: "current",
        freeSlots: 1,
        dnsValidation: null,
        settings: null,
      },
    ]);
    expect(await api.domain("Perso", "old.example")).toEqual({
      name: "old.example",
      offer: "legacy",
      freeSlots: null,
      dnsValidation: null,
      settings: { antispam: "active", dkim: null },
    });
    expect((await api.domain("Perso", "example.com")).dnsValidation).toEqual({
      mx: true,
      spf: false,
      dkim: null,
      txt: null,
    });
    await expect(api.domain("Perso", "x.example")).rejects.toBeInstanceOf(MailError);
    expect(calls(fake)[0]).toEqual({ name: "mail_domains", arguments: { account: "Perso" } });
    expect(calls(fake)[1]).toEqual({
      name: "mail_domain",
      arguments: { account: "Perso", domain: "old.example" },
    });
  });

  it("reads the mailboxes and mail forwards with their addresses", async () => {
    const fake = caller(
      framed([ADA, { reference: "mbx-2" }, 5], { page: 2, per_page: 10, total_count: 11 }),
      framed({ ...ADA, responder: "odd", aliases: "odd" }),
      framed("odd"),
      framed([
        { reference: "fwd-1", source: "sales@example.com", destinations: ["a@b.org", 4] },
        { reference: "fwd-2" },
      ]),
    );
    const api = new McpMailApi(fake);

    const page = await api.mailboxes("Perso", "example.com", 2, 10);
    expect(page.total).toBe(11);
    expect(page.page).toBe(2);
    expect(page.items).toEqual([
      {
        reference: "mbx-1",
        address: "ada@example.com",
        mailboxType: "standard",
        quota: 3_000_000,
        quotaUsed: 1_500_000,
        expiresAt: "2027-01-01T00:00:00Z",
        autorenew: true,
        aliases: ["info"],
        responder: {
          active: true,
          message: "Away",
          startsAt: "2026-12-24T00:00:00Z",
          endsAt: null,
        },
      },
    ]);
    const details = await api.mailbox("Perso", "example.com", "mbx-1");
    expect(details.responder).toBeNull();
    expect(details.aliases).toBeNull();
    await expect(api.mailbox("Perso", "example.com", "mbx-1")).rejects.toBeInstanceOf(MailError);
    expect(await api.forwards("Perso", "example.com", 1, 25)).toEqual({
      items: [{ reference: "fwd-1", source: "sales@example.com", destinations: ["a@b.org"] }],
      page: 1,
      perPage: 25,
      total: null,
    });
    expect(calls(fake)).toEqual([
      {
        name: "app_mail_mailboxes",
        arguments: { account: "Perso", domain: "example.com", page: 2, per_page: 10 },
      },
      {
        name: "app_mail_mailbox",
        arguments: { account: "Perso", domain: "example.com", mailbox: "mbx-1" },
      },
      {
        name: "app_mail_mailbox",
        arguments: { account: "Perso", domain: "example.com", mailbox: "mbx-1" },
      },
      {
        name: "app_mail_forwards",
        arguments: { account: "Perso", domain: "example.com", page: 1, per_page: 25 },
      },
    ]);
  });

  it("reads the slots and their refund", async () => {
    const fake = caller(
      framed([
        {
          slot_id: "12",
          mailbox_type: "standard",
          state: "inactive",
          refundable: true,
          refund: { amount: "4.50", currency: "EUR" },
        },
        { slot_id: "13", refund: { amount: 3 } },
        { state: "active" },
      ]),
    );

    expect(await new McpMailApi(fake).slots("Perso", "old.example")).toEqual([
      {
        slotId: "12",
        mailboxType: "standard",
        state: "inactive",
        expiresAt: null,
        refundable: true,
        refund: { amount: "4.50", currency: "EUR" },
      },
      {
        slotId: "13",
        mailboxType: null,
        state: null,
        expiresAt: null,
        refundable: null,
        refund: null,
      },
    ]);
  });

  it("sends the private values to the app-only tools", async () => {
    const fake = caller(DONE, DONE, DONE, DONE, DONE, DONE, DONE);
    const api = new McpMailApi(fake);
    const target = { account: "Perso", domain: "example.com", mailbox: "mbx-1" };

    await api.createMailbox("Perso", "example.com", {
      localPart: " ada ",
      mailboxType: "standard",
      password: "Secret-123",
      aliases: ["info"],
      durationMonths: 1,
    });
    await api.setAliases("Perso", "example.com", "mbx-1", ["sales"]);
    await api.setResponder("Perso", "example.com", "mbx-1", {
      activated: true,
      message: "Away",
      startsAt: "2026-12-24T00:00:00Z",
      endsAt: "2026-12-31T00:00:00Z",
    });
    await api.setResponder("Perso", "example.com", "mbx-1", {
      activated: false,
      message: "",
      startsAt: null,
      endsAt: null,
    });
    await api.setPassword("Perso", "example.com", "mbx-1", "Secret-456");
    await api.createForward("Perso", "example.com", " sales ", ["a@b.org"]);
    await api.updateForward("Perso", "example.com", "fwd-1", ["c@d.org"]);

    expect(calls(fake)).toEqual([
      {
        name: "app_mail_mailbox_create",
        arguments: {
          account: "Perso",
          domain: "example.com",
          mailbox_type: "standard",
          local_part: "ada",
          password: "Secret-123",
          aliases: ["info"],
          duration_months: 1,
        },
      },
      { name: "app_mail_mailbox_aliases_set", arguments: { ...target, aliases: ["sales"] } },
      {
        name: "app_mail_mailbox_responder_set",
        arguments: {
          ...target,
          activated: true,
          message: "Away",
          starts_at: "2026-12-24T00:00:00Z",
          ends_at: "2026-12-31T00:00:00Z",
        },
      },
      { name: "app_mail_mailbox_responder_set", arguments: { ...target, activated: false } },
      { name: "app_mail_mailbox_password_set", arguments: { ...target, password: "Secret-456" } },
      {
        name: "app_mail_forward_create",
        arguments: {
          account: "Perso",
          domain: "example.com",
          source: "sales",
          destinations: ["a@b.org"],
        },
      },
      {
        name: "app_mail_forward_update",
        arguments: {
          account: "Perso",
          domain: "example.com",
          mail_forward: "fwd-1",
          destinations: ["c@d.org"],
        },
      },
    ]);
  });

  it("calls the model tools with references, resuming the confirmed ones", async () => {
    const fake = caller(DONE, DONE, PENDING, DONE, PENDING, DONE, PENDING, DONE, DONE);
    const api = new McpMailApi(fake);
    const target = { account: "Perso", domain: "example.com", mailbox: "mbx-1" };

    await api.setAutorenew("Perso", "example.com", "mbx-1", { activated: true, durationMonths: 1 });
    await api.setAutorenew("Perso", "example.com", "mbx-1", {
      activated: false,
      durationMonths: 12,
    });
    expect(await api.deleteMailbox("Perso", "example.com", "mbx-1")).toEqual({
      confirmationId: "c-1",
    });
    expect(await api.purgeMailbox("Perso", "example.com", "mbx-1", "c-1")).toBeNull();
    expect(await api.deleteForward("Perso", "example.com", "fwd-1")).toEqual({
      confirmationId: "c-1",
    });
    expect(await api.refundSlot("Perso", "old.example", "12", "c-2")).toBeNull();
    expect(
      await api.setSettings("Perso", "old.example", { antispam: "active", dkim: "inactive" }),
    ).toEqual({ confirmationId: "c-1" });
    await api.validateDns("Perso", "example.com");

    expect(calls(fake)).toEqual([
      {
        name: "mail_mailbox_autorenew_set",
        arguments: { ...target, activated: true, duration_months: 1 },
      },
      { name: "mail_mailbox_autorenew_set", arguments: { ...target, activated: false } },
      { name: "mail_mailbox_delete", arguments: target },
      { name: "mail_mailbox_purge", arguments: { ...target, confirmation_id: "c-1" } },
      {
        name: "mail_forward_delete",
        arguments: { account: "Perso", domain: "example.com", mail_forward: "fwd-1" },
      },
      {
        name: "mail_slot_refund",
        arguments: { account: "Perso", domain: "old.example", slot: "12", confirmation_id: "c-2" },
      },
      {
        name: "mail_settings_set",
        arguments: {
          account: "Perso",
          domain: "old.example",
          antispam: "active",
          dkim: "inactive",
        },
      },
      { name: "mail_dns_validate", arguments: { account: "Perso", domain: "example.com" } },
    ]);
  });

  it("rejects with the server message", async () => {
    const fake = caller({
      isError: true,
      content: [{ type: "text", text: "No free slot of this mailbox type." }],
    });

    await expect(new McpMailApi(fake).slots("Perso", "example.com")).rejects.toEqual(
      new MailError("No free slot of this mailbox type."),
    );
  });
});
