// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { i18n as I18n } from "i18next";
import { I18nextProvider } from "react-i18next";
import { beforeAll, describe, expect, it, vi } from "vitest";
import type { Account } from "../../../src/api/account";
import type { AccountsApi } from "../../../src/api/accounts-api";
import {
  OrganizationsError,
  isValidDetail,
  type OrganizationDetails,
} from "../../../src/api/organization";
import type { OrganizationsApi } from "../../../src/api/organizations-api";
import { OrganizationsScreen } from "../../../src/components/organizations/organizations-screen";
import { createI18n } from "../../../src/i18n/i18n";

const PERSO: Account = {
  name: "Perso",
  environment: "sandbox",
  readOnly: false,
  isDefault: true,
  removalPending: false,
  payingOrganization: null,
};
const RESELLER: OrganizationDetails = {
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
    city: "Paris",
  },
};
const CUSTOMER: OrganizationDetails = {
  id: "c-1",
  name: "Bob",
  type: "individual",
  country: "BE",
  language: "en",
  reseller: false,
  details: { firstname: "Bob", lastname: "Martin", email: "bob@example.org", city: "Liège" },
};

let i18n: I18n;

beforeAll(async () => {
  i18n = await createI18n("en");
});

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<T>((accept, refuse) => {
    resolve = accept;
    reject = refuse;
  });
  return { promise, resolve, reject };
}

function fakeAccounts() {
  return {
    list: vi
      .fn<AccountsApi["list"]>()
      .mockResolvedValue([PERSO, { ...PERSO, name: "Pro", isDefault: false }]),
    add: vi.fn<AccountsApi["add"]>(),
    update: vi.fn<AccountsApi["update"]>(),
    replaceToken: vi.fn<AccountsApi["replaceToken"]>(),
    changeEnvironment: vi.fn<AccountsApi["changeEnvironment"]>(),
    remove: vi.fn<AccountsApi["remove"]>(),
    organizations: vi
      .fn<AccountsApi["organizations"]>()
      .mockResolvedValue([{ id: "org-1", name: "Ada SARL", type: "company" }]),
    setPayingOrganization: vi.fn<AccountsApi["setPayingOrganization"]>(),
    renewToken: vi.fn<AccountsApi["renewToken"]>(),
  } satisfies AccountsApi;
}

function fakeOrganizations() {
  return {
    identity: vi
      .fn<OrganizationsApi["identity"]>()
      .mockResolvedValue({ username: "ada", details: {} }),
    organization: vi.fn<OrganizationsApi["organization"]>().mockResolvedValue(RESELLER),
    customers: vi
      .fn<OrganizationsApi["customers"]>()
      .mockResolvedValue({ customers: [CUSTOMER], total: 1 }),
    customer: vi.fn<OrganizationsApi["customer"]>().mockResolvedValue(CUSTOMER),
    createOrganization: vi.fn<OrganizationsApi["createOrganization"]>().mockResolvedValue("org-2"),
    updateOrganization: vi.fn<OrganizationsApi["updateOrganization"]>().mockResolvedValue(),
    deleteOrganization: vi.fn<OrganizationsApi["deleteOrganization"]>().mockResolvedValue(null),
    createCustomer: vi.fn<OrganizationsApi["createCustomer"]>().mockResolvedValue("c-2"),
    updateCustomer: vi.fn<OrganizationsApi["updateCustomer"]>().mockResolvedValue(),
    deleteCustomer: vi.fn<OrganizationsApi["deleteCustomer"]>().mockResolvedValue(null),
    releaseCustomer: vi.fn<OrganizationsApi["releaseCustomer"]>().mockResolvedValue(null),
  } satisfies OrganizationsApi;
}

function show(organizations: OrganizationsApi, accounts: AccountsApi = fakeAccounts()) {
  render(
    <I18nextProvider i18n={i18n}>
      <OrganizationsScreen organizations={organizations} accounts={accounts} />
    </I18nextProvider>,
  );
  return userEvent.setup();
}

async function openDetails(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole("button", { name: "Details of Ada SARL" }));
  return screen.findByRole("region", { name: "Ada SARL" });
}

describe("OrganizationsScreen", () => {
  it("lists the organizations of the default account with the Gandi user", async () => {
    const organizations = fakeOrganizations();
    show(organizations);

    const rows = await screen.findAllByRole("row");
    expect(within(rows[1]!).getByRole("rowheader")).toHaveTextContent("Ada SARL");
    expect(within(rows[1]!).getByText("Company")).toBeInTheDocument();
    expect(await screen.findByText("Gandi user: ada")).toBeInTheDocument();
    expect(organizations.identity).toHaveBeenCalledWith("Perso");
  });

  it("shows the details of a reseller and its customers", async () => {
    const organizations = fakeOrganizations();
    const user = show(organizations);

    const panel = await openDetails(user);
    expect(await within(panel).findByText("ada@example.org")).toBeInTheDocument();
    expect(within(panel).getByText("France")).toBeInTheDocument();
    expect(within(panel).getByText("Ada SARL SAS")).toBeInTheDocument();
    const customers = await screen.findByRole("region", { name: "Customers of Ada SARL" });
    expect(await within(customers).findByText("Bob")).toBeInTheDocument();
    expect(within(customers).getByText("Belgium")).toBeInTheDocument();
    expect(within(customers).getByText("1 customer")).toBeInTheDocument();
    expect(organizations.customers).toHaveBeenCalledWith("Perso", "org-1", 1, 25);
  });

  it("creates an organization with the typed details, checking their format", async () => {
    const organizations = fakeOrganizations();
    const user = show(organizations);

    await user.click(await screen.findByRole("button", { name: "Create an organization" }));
    const dialog = screen.getByRole("dialog", { name: "Create an organization" });
    await user.type(within(dialog).getByLabelText("Country"), "fr");
    const fill: [string, string][] = [
      ["Organization name", "Test"],
      ["Legal name", "Test SAS"],
      ["First name", "Ada"],
      ["Last name", "Lovelace"],
      ["Email address", "not-an-address"],
      ["Phone number", "+33.123456789"],
      ["Street address", "1 Test Street"],
      ["City", "Paris"],
    ];
    for (const [label, value] of fill) {
      await user.type(within(dialog).getByLabelText(new RegExp(`^${label}`)), value);
    }
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(organizations.createOrganization).not.toHaveBeenCalled();
    expect(within(dialog).getAllByText("Check the format of this value.")).not.toHaveLength(0);

    const email = within(dialog).getByLabelText(/^Email address/);
    await user.clear(email);
    await user.type(email, "ada@example.org");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));

    await waitFor(() => {
      expect(organizations.createOrganization).toHaveBeenCalledWith("Perso", {
        type: "company",
        country: "FR",
        language: "en",
        reseller: false,
        details: {
          name: "Test",
          orgname: "Test SAS",
          firstname: "Ada",
          lastname: "Lovelace",
          email: "ada@example.org",
          phone: "+33.123456789",
          streetaddr: "1 Test Street",
          city: "Paris",
        },
      });
    });
    expect(await screen.findByText("The organization Test is created.")).toBeInTheDocument();
  });

  it("updates an organization with the changed values only", async () => {
    const organizations = fakeOrganizations();
    const user = show(organizations);

    const panel = await openDetails(user);
    await user.click(await within(panel).findByRole("button", { name: "Edit" }));
    const dialog = screen.getByRole("dialog", { name: "Edit Ada SARL" });
    expect(within(dialog).queryByLabelText(/^Legal name/)).not.toBeInTheDocument();
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(within(dialog).getByText("Change at least one value before saving.")).toBeVisible();

    const city = within(dialog).getByLabelText("City");
    expect(city).toHaveValue("Paris");
    await user.clear(city);
    await user.type(city, "Lyon");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));

    await waitFor(() => {
      expect(organizations.updateOrganization).toHaveBeenCalledWith("Perso", "org-1", {
        details: { city: "Lyon" },
      });
    });
    expect(await screen.findByText("The organization Ada SARL is updated.")).toBeInTheDocument();
  });

  it("updates an organization without a country, unless the user types an invalid one", async () => {
    const organizations = fakeOrganizations();
    organizations.organization.mockResolvedValue({ ...RESELLER, country: null });
    const user = show(organizations);

    const panel = await openDetails(user);
    await user.click(await within(panel).findByRole("button", { name: "Edit" }));
    const dialog = screen.getByRole("dialog", { name: "Edit Ada SARL" });
    const country = within(dialog).getByLabelText("Country");
    expect(country).toHaveValue("");
    await user.type(country, "F");
    await user.type(within(dialog).getByLabelText("Phone number"), "+33.123456789");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(organizations.updateOrganization).not.toHaveBeenCalled();
    expect(within(dialog).getByText("Enter a two-letter country code.")).toBeVisible();

    await user.clear(country);
    await user.click(within(dialog).getByRole("button", { name: "Save" }));

    await waitFor(() => {
      expect(organizations.updateOrganization).toHaveBeenCalledWith("Perso", "org-1", {
        details: { phone: "+33.123456789" },
      });
    });
  });

  it("deletes an organization after both confirmations", async () => {
    const organizations = fakeOrganizations();
    organizations.deleteOrganization
      .mockResolvedValueOnce({ confirmationId: "c-9" })
      .mockResolvedValueOnce(null);
    const user = show(organizations);

    const panel = await openDetails(user);
    await user.click(await within(panel).findByRole("button", { name: "Delete" }));
    const dialog = screen.getByRole("dialog", { name: "Delete the organization Ada SARL?" });
    await user.click(within(dialog).getByRole("button", { name: "Delete" }));
    await user.click(await screen.findByRole("button", { name: "Continue" }));

    expect(organizations.deleteOrganization).toHaveBeenNthCalledWith(2, "Perso", "org-1", "c-9");
    expect(await screen.findByText("The organization Ada SARL is deleted.")).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Ada SARL" })).not.toBeInTheDocument();
  });

  it("adds, edits, releases and deletes the customers of a reseller", async () => {
    const organizations = fakeOrganizations();
    const user = show(organizations);
    await openDetails(user);
    const customers = await screen.findByRole("region", { name: "Customers of Ada SARL" });

    await user.click(within(customers).getByRole("button", { name: "Add a customer" }));
    let dialog = screen.getByRole("dialog", { name: "Add a customer to Ada SARL" });
    await user.type(within(dialog).getByLabelText("Country"), "BE");
    for (const [label, value] of [
      ["First name", "Eve"],
      ["Last name", "Doe"],
      ["Email address", "eve@example.org"],
      ["Phone number", "+32.123456789"],
      ["Street address", "2 Test Street"],
      ["City", "Namur"],
    ] as const) {
      await user.type(within(dialog).getByLabelText(new RegExp(`^${label}`)), value);
    }
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    await waitFor(() => {
      expect(organizations.createCustomer).toHaveBeenCalledWith("Perso", "org-1", {
        type: "individual",
        country: "BE",
        details: {
          firstname: "Eve",
          lastname: "Doe",
          email: "eve@example.org",
          phone: "+32.123456789",
          streetaddr: "2 Test Street",
          city: "Namur",
        },
      });
    });

    await user.click(await within(customers).findByRole("button", { name: "Actions for Bob" }));
    await user.click(within(customers).getByRole("button", { name: "Edit" }));
    dialog = await screen.findByRole("dialog", { name: "Edit the customer Bob" });
    expect(within(dialog).queryByLabelText("First name")).not.toBeInTheDocument();
    const email = within(dialog).getByLabelText("Email address");
    await user.clear(email);
    await user.type(email, "bob@example.net");
    await user.type(within(dialog).getByLabelText("SIREN"), "123456789");
    await user.type(within(dialog).getByLabelText("VAT number"), "BE0123456789");
    await user.selectOptions(
      within(dialog).getByLabelText("Email propagation"),
      "Update the domain owners with the same email address",
    );
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    await waitFor(() => {
      expect(organizations.updateCustomer).toHaveBeenCalledWith("Perso", "org-1", "c-1", {
        emailPropagation: "match",
        details: { email: "bob@example.net", siren: "123456789", vat_number: "BE0123456789" },
      });
    });

    await user.click(await within(customers).findByRole("button", { name: "Actions for Bob" }));
    await user.click(within(customers).getByRole("button", { name: "Release" }));
    dialog = screen.getByRole("dialog", { name: "Release the customer Bob?" });
    await user.click(within(dialog).getByRole("button", { name: "Release" }));
    expect(await screen.findByText("The customer Bob is released.")).toBeInTheDocument();

    await user.click(await within(customers).findByRole("button", { name: "Actions for Bob" }));
    await user.click(within(customers).getByRole("button", { name: "Delete" }));
    dialog = screen.getByRole("dialog", { name: "Delete the customer Bob?" });
    await user.click(within(dialog).getByRole("button", { name: "Delete" }));
    expect(await screen.findByText("The customer Bob is deleted.")).toBeInTheDocument();
    expect(organizations.releaseCustomer).toHaveBeenCalledWith("Perso", "org-1", "c-1", undefined);
    expect(organizations.deleteCustomer).toHaveBeenCalledWith("Perso", "org-1", "c-1", undefined);
  });

  it.each(["success", "failure"])(
    "ignores a customer read from the previous account on %s",
    async (outcome) => {
      const organizations = fakeOrganizations();
      const previousRead = deferred<OrganizationDetails>();
      organizations.customer.mockReturnValueOnce(previousRead.promise);
      const user = show(organizations);
      await openDetails(user);
      let customers = await screen.findByRole("region", { name: "Customers of Ada SARL" });
      await user.click(await within(customers).findByRole("button", { name: "Actions for Bob" }));
      await user.click(within(customers).getByRole("button", { name: "Edit" }));
      expect(organizations.customer).toHaveBeenNthCalledWith(1, "Perso", "org-1", "c-1");

      await user.selectOptions(screen.getByLabelText("Account"), "Pro");
      await openDetails(user);
      customers = await screen.findByRole("region", { name: "Customers of Ada SARL" });
      await user.click(await within(customers).findByRole("button", { name: "Actions for Bob" }));
      await user.click(within(customers).getByRole("button", { name: "Edit" }));
      const dialog = await screen.findByRole("dialog", { name: "Edit the customer Bob" });

      await act(async () => {
        if (outcome === "success") {
          previousRead.resolve({ ...CUSTOMER, id: "previous-customer", name: "Previous customer" });
        } else {
          previousRead.reject(new OrganizationsError("Previous account refused."));
        }
        await previousRead.promise.catch(() => undefined);
      });
      expect(dialog).toBeVisible();
      expect(screen.queryByText("Previous account refused.")).not.toBeInTheDocument();
      const city = within(dialog).getByLabelText("City");
      await user.clear(city);
      await user.type(city, "Namur");
      await user.click(within(dialog).getByRole("button", { name: "Save" }));

      expect(organizations.customer).toHaveBeenNthCalledWith(2, "Pro", "org-1", "c-1");
      expect(organizations.updateCustomer).toHaveBeenCalledExactlyOnceWith("Pro", "org-1", "c-1", {
        details: { city: "Namur" },
      });
    },
  );

  it("continues a customer release with the original account after switching during confirmation", async () => {
    const organizations = fakeOrganizations();
    const confirmation = deferred<{ confirmationId: string }>();
    organizations.releaseCustomer.mockReturnValueOnce(confirmation.promise);
    const user = show(organizations);
    await openDetails(user);
    const customers = await screen.findByRole("region", { name: "Customers of Ada SARL" });
    await user.click(await within(customers).findByRole("button", { name: "Actions for Bob" }));
    await user.click(within(customers).getByRole("button", { name: "Release" }));
    const dialog = screen.getByRole("dialog", { name: "Release the customer Bob?" });
    await user.click(within(dialog).getByRole("button", { name: "Release" }));
    expect(organizations.releaseCustomer).toHaveBeenNthCalledWith(
      1,
      "Perso",
      "org-1",
      "c-1",
      undefined,
    );

    await user.selectOptions(screen.getByLabelText("Account"), "Pro");
    await act(async () => {
      confirmation.resolve({ confirmationId: "c-9" });
      await confirmation.promise;
    });
    await user.click(await screen.findByRole("button", { name: "Continue" }));

    expect(organizations.releaseCustomer).toHaveBeenNthCalledWith(
      2,
      "Perso",
      "org-1",
      "c-1",
      "c-9",
    );
    expect(await screen.findByText("The customer Bob is released.")).toBeInTheDocument();
    expect(screen.getByLabelText("Account")).toHaveValue("Pro");
  });

  it("sets English explicitly when the customer language is missing", async () => {
    const organizations = fakeOrganizations();
    organizations.customer.mockResolvedValue({ ...CUSTOMER, language: null });
    const user = show(organizations);
    await openDetails(user);
    const customers = await screen.findByRole("region", { name: "Customers of Ada SARL" });
    await user.click(await within(customers).findByRole("button", { name: "Actions for Bob" }));
    await user.click(within(customers).getByRole("button", { name: "Edit" }));
    const dialog = await screen.findByRole("dialog", { name: "Edit the customer Bob" });
    const language = within(dialog).getByLabelText("Language");
    const save = within(dialog).getByRole("button", { name: "Save" });
    expect(language).toHaveDisplayValue("Not set");
    await user.click(save);
    expect(organizations.updateCustomer).not.toHaveBeenCalled();

    await user.selectOptions(language, "en");
    await user.click(save);

    expect(organizations.updateCustomer).toHaveBeenCalledExactlyOnceWith("Perso", "org-1", "c-1", {
      language: "en",
      details: {},
    });
  });

  it("explains a refused read", async () => {
    const organizations = fakeOrganizations();
    organizations.organization.mockRejectedValue(new OrganizationsError("Gandi refused."));
    const user = show(organizations);

    await user.click(await screen.findByRole("button", { name: "Details of Ada SARL" }));

    expect(await screen.findByText("Gandi refused.")).toBeInTheDocument();
  });

  it("says when an account has no organization or no account exists", async () => {
    const accounts = fakeAccounts();
    accounts.organizations.mockResolvedValue([]);
    show(fakeOrganizations(), accounts);

    expect(await screen.findByText("This account has no organization.")).toBeInTheDocument();
  });
});

describe("isValidDetail", () => {
  it("checks the formats Gandi accepts", () => {
    expect(isValidDetail("phone", "+33.123456789", "")).toBe(true);
    expect(isValidDetail("phone", "0123456789", "")).toBe(false);
    expect(isValidDetail("state", "FR-IDF", "FR")).toBe(true);
    expect(isValidDetail("state", "DE-BE", "FR")).toBe(false);
    expect(isValidDetail("siren", "123456789", "")).toBe(true);
    expect(isValidDetail("city", "   ", "")).toBe(false);
    expect(isValidDetail("city", "x".repeat(151), "")).toBe(false);
  });
});
