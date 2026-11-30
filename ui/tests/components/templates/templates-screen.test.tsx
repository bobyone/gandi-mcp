// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { i18n as I18n } from "i18next";
import { I18nextProvider } from "react-i18next";
import { beforeAll, describe, expect, it, vi } from "vitest";
import type { Account } from "../../../src/api/account";
import type { AccountsApi } from "../../../src/api/accounts-api";
import type { TemplateDetails, TemplatesApi } from "../../../src/api/templates-api";
import { TemplatesScreen } from "../../../src/components/templates/templates-screen";
import { createI18n } from "../../../src/i18n/i18n";

const ACCOUNT: Account = {
  name: "Personal",
  environment: "sandbox",
  readOnly: false,
  isDefault: true,
  removalPending: false,
  payingOrganization: null,
};
const TEMPLATE: TemplateDetails = {
  id: "template-id",
  name: "Starter",
  editable: true,
  description: "Example settings",
  settings: '{"domain:mailboxes":{"values":[{"login":"private-login"}]}}',
};
const DISPATCH = "0f7326c2-0264-11eb-b47b-00163e7504b8";
let i18n: I18n;
beforeAll(async () => {
  i18n = await createI18n("en");
});

function show(accounts = [ACCOUNT], draft = TEMPLATE) {
  const api = {
    list: vi.fn<TemplatesApi["list"]>().mockResolvedValue({ items: [draft], hasNext: false }),
    details: vi.fn<TemplatesApi["details"]>().mockResolvedValue(draft),
    save: vi.fn<TemplatesApi["save"]>().mockResolvedValue(undefined),
    remove: vi.fn<TemplatesApi["remove"]>().mockResolvedValue(null),
    apply: vi
      .fn<TemplatesApi["apply"]>()
      .mockResolvedValueOnce({ confirmationId: "confirmation" })
      .mockResolvedValue({ dispatchId: DISPATCH }),
    dispatch: vi.fn<TemplatesApi["dispatch"]>().mockResolvedValue({
      state: "failed",
      tasks: { "domain:mailboxes": "done", "dns:records": "failed" },
    }),
  };
  const accountApi: Pick<AccountsApi, "list"> = {
    list: vi.fn<AccountsApi["list"]>().mockResolvedValue(accounts),
  };
  render(
    <I18nextProvider i18n={i18n}>
      <TemplatesScreen accounts={accountApi} api={api} />
    </I18nextProvider>,
  );
  return { api, user: userEvent.setup() };
}

describe("Templates screen", () => {
  it("requires the server confirmation and tracks individual task states", async () => {
    const { api, user } = show();
    await user.click(await screen.findByRole("button", { name: "Starter" }));
    await user.type(await screen.findByLabelText("Domain"), "example.net");
    await user.click(screen.getByRole("button", { name: "Apply template" }));
    expect(api.apply).toHaveBeenCalledWith("Personal", TEMPLATE.id, "example.net", undefined);
    expect(api.dispatch).not.toHaveBeenCalled();
    await user.click(await screen.findByRole("button", { name: "Continue" }));
    expect(api.apply).toHaveBeenLastCalledWith(
      "Personal",
      TEMPLATE.id,
      "example.net",
      "confirmation",
    );
    expect(await screen.findByText("Mailboxes · Done")).toBeInTheDocument();
    expect(screen.getByText("DNS zone · Failed")).toBeInTheDocument();
    expect(screen.getByLabelText("Template dispatch")).toHaveValue(DISPATCH);
    expect(api.dispatch).toHaveBeenCalledExactlyOnceWith("Personal", DISPATCH);
  });

  it("does not send the settings document when only editing metadata", async () => {
    const { api, user } = show();
    await user.click(await screen.findByRole("button", { name: "Starter" }));
    await user.click(await screen.findByRole("button", { name: "Edit" }));
    const name = screen.getByLabelText("Name");
    await user.clear(name);
    await user.type(name, "Updated");
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(api.save).toHaveBeenCalledExactlyOnceWith("Personal", TEMPLATE.id, {
      name: "Updated",
      description: TEMPLATE.description,
    });
    expect(await screen.findByText("Template saved.")).toBeInTheDocument();
  });

  it("keeps a pending confirmation bound to the account that started it", async () => {
    const { api, user } = show([
      ACCOUNT,
      { ...ACCOUNT, name: "Other", isDefault: false, readOnly: true },
    ]);
    await user.click(await screen.findByRole("button", { name: "Starter" }));
    await user.type(await screen.findByLabelText("Domain"), "example.net");
    await user.click(screen.getByRole("button", { name: "Apply template" }));
    expect(await screen.findByRole("button", { name: "Continue" })).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Account"), "Other");
    await user.click(await screen.findByRole("button", { name: "Starter" }));
    await waitFor(() => {
      expect(screen.getByText("Example settings")).toBeInTheDocument();
    });
    expect(screen.queryByRole("button", { name: "Continue" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Apply template" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Edit" })).not.toBeInTheDocument();
    expect(api.apply).toHaveBeenCalledTimes(1);
  });

  it("creates a template with private settings and removes the selected template", async () => {
    const { api, user } = show();
    await user.click(await screen.findByRole("button", { name: "Create template" }));
    await user.type(screen.getByLabelText("Name"), "New template");
    await user.type(screen.getByLabelText("Description"), "Private form");
    const settings = screen.getByLabelText("Settings (JSON)");
    await user.clear(settings);
    await user.paste(TEMPLATE.settings);
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(api.save).toHaveBeenCalledExactlyOnceWith("Personal", null, {
      name: "New template",
      description: "Private form",
      settings: TEMPLATE.settings,
    });
    await user.click(await screen.findByRole("button", { name: "Starter" }));
    await user.click(await screen.findByRole("button", { name: "Delete" }));
    expect(api.remove).toHaveBeenCalledExactlyOnceWith("Personal", TEMPLATE.id, undefined);
    expect(await screen.findByText("Template deleted.")).toBeInTheDocument();
  });

  it("can resume a dispatch read after a transport failure without applying a template", async () => {
    const { api, user } = show();
    api.dispatch.mockRejectedValueOnce(new Error("network unavailable"));
    await user.type(await screen.findByLabelText("Template dispatch"), DISPATCH);
    await user.click(screen.getByRole("button", { name: "Track dispatch" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("The operation failed");
    await user.click(screen.getByRole("button", { name: "Track dispatch" }));
    expect(await screen.findByText("Mailboxes · Done")).toBeInTheDocument();
    expect(api.dispatch).toHaveBeenCalledTimes(2);
    expect(api.apply).not.toHaveBeenCalled();
  });
});
