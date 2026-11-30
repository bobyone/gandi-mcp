// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { i18n as I18n } from "i18next";
import { I18nextProvider } from "react-i18next";
import { beforeAll, describe, expect, it, vi } from "vitest";
import type { Account } from "../../../src/api/account";
import type { AccountsApi } from "../../../src/api/accounts-api";
import {
  CertificatesError,
  type Certificate,
  type CertificatePage,
} from "../../../src/api/certificate";
import type { CertificatesApi } from "../../../src/api/certificates-api";
import { CertificatesScreen } from "../../../src/components/certificates/certificates-screen";
import { createI18n } from "../../../src/i18n/i18n";

const PERSO: Account = {
  name: "Perso",
  environment: "production",
  readOnly: true,
  isDefault: true,
  removalPending: false,
  payingOrganization: null,
};
const WORK: Account = { ...PERSO, name: "Work", isDefault: false };
const VALID: Certificate = {
  id: "c-1",
  commonName: "example.com",
  alternativeNames: ["www.example.com"],
  packageName: "cert_std_3_0_0",
  status: "valid",
  step: 5,
  dcvMethod: "http",
  startsAt: "2026-01-01T00:00:00Z",
  endsAt: "2027-01-01T00:00:00Z",
  renewable: true,
  reissuable: null,
};
const PENDING: Certificate = {
  ...VALID,
  id: "c-2",
  commonName: "shop.example.com",
  alternativeNames: [],
  status: "pending",
  step: 4,
  dcvMethod: null,
  packageName: null,
  endsAt: null,
};

let i18n: I18n;

beforeAll(async () => {
  i18n = await createI18n("en");
});

function page(certificates: Certificate[], total: number | null = certificates.length) {
  return { certificates, page: 1, perPage: 25, total } satisfies CertificatePage;
}

function fakeAccounts(accounts: Account[] = [PERSO, WORK]) {
  return {
    list: vi.fn<AccountsApi["list"]>().mockResolvedValue(accounts),
    add: vi.fn<AccountsApi["add"]>(),
    update: vi.fn<AccountsApi["update"]>(),
    replaceToken: vi.fn<AccountsApi["replaceToken"]>(),
    changeEnvironment: vi.fn<AccountsApi["changeEnvironment"]>(),
    remove: vi.fn<AccountsApi["remove"]>(),
    organizations: vi.fn<AccountsApi["organizations"]>(),
    setPayingOrganization: vi.fn<AccountsApi["setPayingOrganization"]>(),
    renewToken: vi.fn<AccountsApi["renewToken"]>(),
  } satisfies AccountsApi;
}

function fakeCertificates(listing: CertificatePage = page([VALID, PENDING])) {
  return {
    certificates: vi.fn<CertificatesApi["certificates"]>().mockResolvedValue(listing),
    dcvParameters: vi.fn<CertificatesApi["dcvParameters"]>().mockResolvedValue({
      method: "dns",
      names: ["shop.example.com"],
      records: ["_x.shop.example.com CNAME y.sectigo.com"],
      messages: [],
    }),
  } satisfies CertificatesApi;
}

function show(certificates: CertificatesApi, accounts: AccountsApi = fakeAccounts()) {
  render(
    <I18nextProvider i18n={i18n}>
      <CertificatesScreen certificates={certificates} accounts={accounts} />
    </I18nextProvider>,
  );
  return userEvent.setup();
}

describe("CertificatesScreen", () => {
  it("lists the certificates of the default account, with their status and step", async () => {
    const certificates = fakeCertificates();
    show(certificates);

    const rows = await screen.findAllByRole("row");
    expect(within(rows[1]!).getByRole("rowheader")).toHaveTextContent("example.com");
    expect(within(rows[1]!).getByText("Valid")).toBeInTheDocument();
    expect(within(rows[1]!).queryByText("Delivery")).not.toBeInTheDocument();
    expect(within(rows[2]!).getByText("Pending")).toBeInTheDocument();
    expect(within(rows[2]!).getByText("Domain control validation")).toBeInTheDocument();
    expect(screen.getByText("2 certificates")).toBeInTheDocument();
    expect(screen.getByText(/This screen is read-only/)).toBeInTheDocument();
    expect(certificates.certificates).toHaveBeenCalledWith("Perso", 1, 25, "");
  });

  it("shows the details of a certificate, and what to publish while it is pending", async () => {
    const certificates = fakeCertificates();
    const user = show(certificates);

    await user.click(await screen.findByRole("button", { name: "Details of example.com" }));
    const valid = screen.getByRole("heading", { name: "Certificate example.com" });
    expect(valid).toBeInTheDocument();
    expect(screen.getByText("www.example.com")).toBeInTheDocument();
    expect(screen.getByText("Yes")).toBeInTheDocument();
    expect(certificates.dcvParameters).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Details of shop.example.com" }));
    expect(await screen.findByText("_x.shop.example.com CNAME y.sectigo.com")).toBeInTheDocument();
    expect(certificates.dcvParameters).toHaveBeenCalledWith("Perso", "c-2");
  });

  it("says when Gandi asks for nothing to publish", async () => {
    const certificates = fakeCertificates(page([PENDING]));
    certificates.dcvParameters.mockResolvedValue({
      method: "dns",
      names: [],
      records: [],
      messages: [],
    });
    const user = show(certificates);
    const details = await screen.findByRole("button", { name: "Details of shop.example.com" });

    await user.click(details);
    expect(await screen.findByText("Gandi asks for nothing to publish.")).toBeInTheDocument();
  });

  it("names what to prove and sends another method to the conversation", async () => {
    const certificates = fakeCertificates(page([PENDING]));
    certificates.dcvParameters.mockResolvedValue({
      method: "email",
      names: ["shop.example.com", "www.shop.example.com"],
      records: [],
      messages: [],
    });
    const user = show(certificates);

    await user.click(await screen.findByRole("button", { name: "Details of shop.example.com" }));

    expect(
      await screen.findByText("Names to prove: shop.example.com, www.shop.example.com"),
    ).toBeInTheDocument();
    expect(screen.getByText(/For the email method, ask the assistant/)).toBeInTheDocument();
    expect(screen.queryByText("Gandi asks for nothing to publish.")).not.toBeInTheDocument();
  });

  it("shows what Gandi says for another method, twice the same line included", async () => {
    const certificates = fakeCertificates(page([PENDING]));
    certificates.dcvParameters.mockResolvedValue({
      method: "file",
      names: [],
      records: [],
      messages: ["Put the file on the server", "Put the file on the server"],
    });
    const user = show(certificates);

    await user.click(await screen.findByRole("button", { name: "Details of shop.example.com" }));

    expect(await screen.findAllByText("Put the file on the server")).toHaveLength(2);
  });

  it("explains a validation that cannot be read", async () => {
    const certificates = fakeCertificates(page([PENDING]));
    certificates.dcvParameters.mockRejectedValue(new CertificatesError("Gandi cannot be reached."));
    const user = show(certificates);

    await user.click(await screen.findByRole("button", { name: "Details of shop.example.com" }));

    expect(await screen.findByText("Gandi cannot be reached.")).toBeInTheDocument();
  });

  it("filters by status, changes the account and goes from page to page", async () => {
    const certificates = fakeCertificates(page([VALID], 30));
    const user = show(certificates);

    expect(await screen.findByText("Page 1 of 2")).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Certificate status"), "expired");
    await waitFor(() => {
      expect(certificates.certificates).toHaveBeenLastCalledWith("Perso", 1, 25, "expired");
    });
    await user.selectOptions(screen.getByLabelText("Account"), "Work");
    await waitFor(() => {
      expect(certificates.certificates).toHaveBeenLastCalledWith("Work", 1, 25, "expired");
    });
    await user.click(await screen.findByLabelText("Next page"));
    await waitFor(() => {
      expect(certificates.certificates).toHaveBeenLastCalledWith("Work", 2, 25, "expired");
    });
  });

  it("says when there is no certificate", async () => {
    show(fakeCertificates(page([], null)));

    expect(await screen.findByText("No certificate.")).toBeInTheDocument();
  });

  it("explains a failure of the list and lets the user close it", async () => {
    const certificates = fakeCertificates();
    certificates.certificates.mockRejectedValue(new CertificatesError("Gandi cannot be reached."));
    const user = show(certificates);

    expect(await screen.findByText("Gandi cannot be reached.")).toBeVisible();
    await user.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByText("Gandi cannot be reached.")).not.toBeInTheDocument();
  });

  it("asks for an account first", async () => {
    show(fakeCertificates(), fakeAccounts([]));
    expect(
      await screen.findByText("Add a Gandi account first, in the Accounts tab."),
    ).toBeVisible();
  });

  it("shows a generic message when the accounts cannot be read", async () => {
    const accounts = fakeAccounts();
    accounts.list.mockRejectedValue("odd");
    show(fakeCertificates(), accounts);

    expect(await screen.findByText("The operation failed")).toBeVisible();
  });

  it("shows an unknown status as Gandi gives it", async () => {
    show(
      fakeCertificates(
        page([
          { ...VALID, status: "frozen" },
          { ...VALID, id: "c-3", status: null },
        ]),
      ),
    );

    expect(await screen.findByText("frozen")).toBeInTheDocument();
  });
});
