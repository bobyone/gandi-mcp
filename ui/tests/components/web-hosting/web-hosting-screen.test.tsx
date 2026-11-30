// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { i18n as I18n } from "i18next";
import { I18nextProvider } from "react-i18next";
import { beforeAll, describe, expect, it, vi } from "vitest";
import type { Account } from "../../../src/api/account";
import type { WebHostingApi, WebHostingInstance } from "../../../src/api/web-hosting-api";
import { WebHostingScreen } from "../../../src/components/web-hosting/web-hosting-screen";
import { createI18n } from "../../../src/i18n/i18n";

const ACCOUNT: Account = {
  name: "Default",
  environment: "production",
  readOnly: true,
  isDefault: true,
  removalPending: false,
  payingOrganization: null,
};
const OTHER = { ...ACCOUNT, name: "Other", isDefault: false };
const INSTANCE = { id: "initial-id", name: "First instance", status: "created" };
const HOST = {
  fqdn: "www.example.net",
  status: "running",
  httpsStrategy: "redirect_HTTP_to_HTTPS",
};
let i18n: I18n;

beforeAll(async () => {
  i18n = await createI18n("en");
});

function show(accounts = [OTHER, ACCOUNT], translations = i18n) {
  const api = {
    instances: vi.fn<WebHostingApi["instances"]>().mockResolvedValue({
      items: [INSTANCE],
      total: 26,
      page: 1,
      perPage: 25,
    }),
    instance: vi.fn<WebHostingApi["instance"]>().mockResolvedValue(INSTANCE),
    virtualHosts: vi.fn<WebHostingApi["virtualHosts"]>().mockResolvedValue({
      items: [HOST],
      total: 26,
      page: 1,
      perPage: 25,
    }),
    virtualHost: vi.fn<WebHostingApi["virtualHost"]>().mockResolvedValue(HOST),
  };
  const list = vi.fn().mockResolvedValue(accounts);
  render(
    <I18nextProvider i18n={translations}>
      <WebHostingScreen accounts={{ list }} api={api} />
    </I18nextProvider>,
  );
  return { api, user: userEvent.setup() };
}

describe("Web Hosting screen", () => {
  it("shows operational details and clears selections on page changes", async () => {
    const { api, user } = show();
    await user.click(await screen.findByRole("button", { name: INSTANCE.name }));
    expect(screen.getByLabelText("Account")).toHaveValue("Default");
    expect(await screen.findByText("created")).toBeInTheDocument();
    expect(api.instance).toHaveBeenCalledWith("Default", INSTANCE.id);
    await user.click(await screen.findByRole("button", { name: HOST.fqdn }));
    expect(await screen.findByText("Redirect HTTP to HTTPS")).toBeInTheDocument();
    expect(api.virtualHost).toHaveBeenCalledWith("Default", INSTANCE.id, HOST.fqdn);
    api.virtualHosts.mockResolvedValueOnce({ items: [], total: 26, page: 2, perPage: 25 });
    const hostPager = screen.getByRole("navigation", { name: "Virtual hosts" });
    await user.click(within(hostPager).getByLabelText("Next page"));
    expect(await screen.findByText("No results.")).toBeInTheDocument();
    expect(screen.queryByText("Redirect HTTP to HTTPS")).not.toBeInTheDocument();
    expect(api.virtualHosts).toHaveBeenLastCalledWith("Default", INSTANCE.id, 2);

    api.instances.mockResolvedValueOnce({ items: [], total: 26, page: 2, perPage: 25 });
    const instancePager = screen.getByRole("navigation", { name: "Web Hosting instances" });
    await user.click(within(instancePager).getByLabelText("Next page"));
    expect(await screen.findByText("No results.")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Virtual hosts" })).not.toBeInTheDocument();
    expect(api.instances).toHaveBeenLastCalledWith("Default", 2);
  });

  it.each([
    ["HTTP_only", "HTTP uniquement"],
    ["allow_HTTP_and_HTTPS", "Autoriser HTTP et HTTPS"],
    ["redirect_HTTP_to_HTTPS", "Rediriger HTTP vers HTTPS"],
    ["future_strategy", "future_strategy"],
    [null, "Aucun"],
  ])("shows the French label for HTTPS strategy %s", async (httpsStrategy, label) => {
    const { api, user } = show([ACCOUNT], await createI18n("fr"));
    api.virtualHost.mockResolvedValueOnce({ ...HOST, httpsStrategy });

    await user.click(await screen.findByRole("button", { name: INSTANCE.name }));
    await user.click(await screen.findByRole("button", { name: HOST.fqdn }));

    expect(await screen.findByText(label)).toBeInTheDocument();
  });

  it("discards a pending detail read when the account changes", async () => {
    const { api, user } = show();
    let finish!: (value: WebHostingInstance) => void;
    const pending = new Promise<WebHostingInstance>((resolve) => {
      finish = resolve;
    });
    api.instance.mockReturnValueOnce(pending);
    await user.click(await screen.findByRole("button", { name: INSTANCE.name }));
    await user.selectOptions(screen.getByLabelText("Account"), "Other");
    await act(async () => {
      finish({ ...INSTANCE, status: "stale-status" });
      await pending;
    });
    expect(screen.queryByText("stale-status")).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Virtual hosts" })).not.toBeInTheDocument();
    expect(api.instances).toHaveBeenLastCalledWith("Other", 1);
  });

  it("offers a retry with a generic error and falls back to the first account", async () => {
    const { api, user } = show([OTHER]);
    api.instances.mockRejectedValueOnce(new Error("provider-private"));
    expect(await screen.findByRole("alert")).toHaveTextContent("The operation failed");
    expect(screen.queryByText("provider-private")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByRole("button", { name: INSTANCE.name })).toBeInTheDocument();
    expect(api.instances.mock.calls).toEqual([
      ["Other", 1],
      ["Other", 1],
    ]);
  });

  it("directs a user without an account to setup", async () => {
    const { api } = show([]);
    expect(await screen.findByText(/No Gandi account yet/u)).toBeInTheDocument();
    expect(api.instances).not.toHaveBeenCalled();
  });
});
