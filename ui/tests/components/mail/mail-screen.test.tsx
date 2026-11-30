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
  MailError,
  type MailDomain,
  type MailForward,
  type Mailbox,
  type MailboxSlot,
  type Page,
} from "../../../src/api/mail";
import type { MailApi } from "../../../src/api/mail-api";
import { MailScreen } from "../../../src/components/mail/mail-screen";
import { createI18n } from "../../../src/i18n/i18n";

const PERSO: Account = {
  name: "Perso",
  environment: "sandbox",
  readOnly: false,
  isDefault: true,
  removalPending: false,
  payingOrganization: null,
};
const WATCH: Account = { ...PERSO, name: "Watch", readOnly: true, isDefault: false };
const CURRENT: MailDomain = {
  name: "example.com",
  offer: "current",
  freeSlots: 1,
  dnsValidation: { mx: true, spf: false, dkim: null, txt: true },
  settings: null,
};
const LEGACY: MailDomain = {
  name: "old.example",
  offer: "legacy",
  freeSlots: null,
  dnsValidation: null,
  settings: { antispam: "mixed", dkim: "active" },
};
const ADA: Mailbox = {
  reference: "mbx-1",
  address: "ada@example.com",
  mailboxType: "standard",
  quota: 1000,
  quotaUsed: 250,
  expiresAt: "2027-01-01T00:00:00Z",
  autorenew: false,
  aliases: null,
  responder: { active: true, message: null, startsAt: null, endsAt: null },
};
const ADA_DETAILS: Mailbox = {
  ...ADA,
  aliases: ["info"],
  responder: { active: true, message: "Away", startsAt: null, endsAt: null },
};
const SALES: MailForward = {
  reference: "fwd-1",
  source: "sales@example.com",
  destinations: ["bob@example.org", "zoe@example.net"],
};
const FREE: MailboxSlot = {
  slotId: "12",
  mailboxType: "standard",
  state: "inactive",
  expiresAt: null,
  refundable: true,
  refund: { amount: "4.50", currency: "EUR" },
};
const PENDING = { confirmationId: "c-1" };

let i18n: I18n;

beforeAll(async () => {
  i18n = await createI18n("en");
});

function page<T>(items: T[], total: number | null = items.length): Page<T> {
  return { items, page: 1, perPage: 25, total };
}

function fakeAccounts(accounts: Account[] = [PERSO, WATCH]) {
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

function fakeMail() {
  return {
    domains: vi.fn<MailApi["domains"]>().mockResolvedValue([CURRENT]),
    domain: vi
      .fn<MailApi["domain"]>()
      .mockImplementation((_account, name) =>
        Promise.resolve(name === LEGACY.name ? LEGACY : CURRENT),
      ),
    mailboxes: vi.fn<MailApi["mailboxes"]>().mockResolvedValue(page([ADA])),
    mailbox: vi.fn<MailApi["mailbox"]>().mockResolvedValue(ADA_DETAILS),
    forwards: vi.fn<MailApi["forwards"]>().mockResolvedValue(page([SALES])),
    slots: vi.fn<MailApi["slots"]>().mockResolvedValue([{ ...FREE, state: null }]),
    createMailbox: vi.fn<MailApi["createMailbox"]>().mockResolvedValue(undefined),
    setAliases: vi.fn<MailApi["setAliases"]>().mockResolvedValue(undefined),
    setResponder: vi.fn<MailApi["setResponder"]>().mockResolvedValue(undefined),
    setAutorenew: vi.fn<MailApi["setAutorenew"]>().mockResolvedValue(undefined),
    setPassword: vi.fn<MailApi["setPassword"]>().mockResolvedValue(undefined),
    deleteMailbox: vi.fn<MailApi["deleteMailbox"]>().mockResolvedValue(null),
    purgeMailbox: vi.fn<MailApi["purgeMailbox"]>().mockResolvedValue(null),
    createForward: vi.fn<MailApi["createForward"]>().mockResolvedValue(undefined),
    updateForward: vi.fn<MailApi["updateForward"]>().mockResolvedValue(undefined),
    deleteForward: vi.fn<MailApi["deleteForward"]>().mockResolvedValue(null),
    refundSlot: vi.fn<MailApi["refundSlot"]>().mockResolvedValue(null),
    validateDns: vi.fn<MailApi["validateDns"]>().mockResolvedValue(undefined),
    setSettings: vi.fn<MailApi["setSettings"]>().mockResolvedValue(null),
  } satisfies MailApi;
}

function show(mail: MailApi, accounts: AccountsApi = fakeAccounts()) {
  render(
    <I18nextProvider i18n={i18n}>
      <MailScreen mail={mail} accounts={accounts} />
    </I18nextProvider>,
  );
  return userEvent.setup();
}

async function openLegacy(user: ReturnType<typeof userEvent.setup>) {
  await user.selectOptions(await screen.findByLabelText("Mail domain"), "");
  await user.type(screen.getByLabelText("Domain name"), "Old.Example");
  await user.click(screen.getByRole("button", { name: "Show" }));
  await screen.findByText("Legacy offer");
}

describe("MailScreen", () => {
  it("shows the mailboxes, mail forwards and slots of the first mail domain", async () => {
    const mail = fakeMail();
    show(mail);

    expect(await screen.findByRole("rowheader", { name: "ada@example.com" })).toBeInTheDocument();
    expect(screen.getByText("25%")).toBeInTheDocument();
    expect(screen.getByText("1 mailbox")).toBeInTheDocument();
    expect(screen.getByText("Current offer")).toBeInTheDocument();
    expect(screen.getAllByText("found", { selector: ".badge" })).toHaveLength(2);
    expect(screen.getByText("missing")).toBeInTheDocument();
    expect(await screen.findByText("zoe@example.net")).toBeInTheDocument();
    expect(await screen.findByRole("rowheader", { name: "standard" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Purge/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Refund/ })).not.toBeInTheDocument();
    expect(mail.mailboxes).toHaveBeenCalledWith("Perso", "example.com", 1, 25);
    expect(mail.domain).toHaveBeenCalledWith("Perso", "example.com");
  });

  it("asks Gandi to validate the DNS of a current domain", async () => {
    const mail = fakeMail();
    const user = show(mail);

    await user.click(await screen.findByRole("button", { name: "Validate DNS" }));

    expect(mail.validateDns).toHaveBeenCalledWith("Perso", "example.com");
    expect(await screen.findByText(/Gandi is checking the mail records/)).toBeInTheDocument();
  });

  it("opens a legacy domain typed by the user, with its settings, purge and refund", async () => {
    const mail = fakeMail();
    mail.domains.mockResolvedValue([]);
    mail.slots.mockResolvedValue([FREE, { ...FREE, slotId: "13", state: "active", refund: null }]);
    mail.refundSlot.mockResolvedValueOnce(PENDING).mockResolvedValueOnce(null);
    mail.setSettings.mockResolvedValueOnce(PENDING).mockResolvedValueOnce(null);
    const user = show(mail);

    await user.click(await screen.findByRole("button", { name: "Show" }));
    expect(screen.getByText("Enter a domain name, for example example.com.")).toBeInTheDocument();
    await user.type(screen.getByLabelText("Domain name"), "Old.Example");
    await user.click(screen.getByRole("button", { name: "Show" }));

    expect(await screen.findByText("Legacy offer")).toBeInTheDocument();
    expect(mail.domain).toHaveBeenCalledWith("Perso", "old.example");
    expect(screen.getByRole("button", { name: "Purge ada@example.com" })).toBeInTheDocument();
    expect(await screen.findByText("Free")).toBeInTheDocument();
    expect(screen.getByText("Used")).toBeInTheDocument();
    expect(screen.getByText("€4.50")).toBeInTheDocument();

    const save = screen.getByRole("button", { name: "Save" });
    expect(save).toBeDisabled();
    expect(screen.getByLabelText("Antispam")).toHaveDisplayValue("Mixed");
    await user.selectOptions(screen.getByLabelText("Antispam"), "inactive");
    await user.click(save);
    await user.click(await screen.findByRole("button", { name: "Continue" }));
    expect(mail.setSettings).toHaveBeenLastCalledWith(
      "Perso",
      "old.example",
      { antispam: "inactive", dkim: "active" },
      "c-1",
    );
    expect(
      await screen.findByText("The mail settings of old.example are saved."),
    ).toBeInTheDocument();

    await user.click(await screen.findByRole("button", { name: "Refund the standard slot" }));
    await user.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Refund" }),
    );
    await user.click(await screen.findByRole("button", { name: "Continue" }));
    expect(mail.refundSlot).toHaveBeenLastCalledWith("Perso", "old.example", "12", "c-1");
    expect(await screen.findByText("The slot is refunded.")).toBeInTheDocument();
  });

  it("purges a mailbox of the legacy offer after the user's confirmation", async () => {
    const mail = fakeMail();
    const user = show(mail);
    await openLegacy(user);

    await user.click(await screen.findByRole("button", { name: "Purge ada@example.com" }));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("All the messages of ada@example.com");
    await user.click(within(dialog).getByRole("button", { name: "Purge" }));

    expect(mail.purgeMailbox).toHaveBeenCalledWith("Perso", "old.example", "mbx-1", undefined);
    expect(
      await screen.findByText("The messages of ada@example.com are deleted."),
    ).toBeInTheDocument();
  });

  it("adds a mailbox in a free slot of its type", async () => {
    const mail = fakeMail();
    const user = show(mail);

    await user.click(await screen.findByRole("button", { name: "Add mailbox" }));
    const dialog = await screen.findByRole("dialog");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(within(dialog).getByText("Enter the part before the @, without spaces.")).toBeVisible();
    await user.type(within(dialog).getByLabelText("Address"), "eve");
    await user.selectOptions(within(dialog).getByLabelText("Period of the slot"), "1");
    await user.type(within(dialog).getByLabelText("Mailbox password"), "Secret-123");
    await user.type(within(dialog).getByLabelText("Confirm the password"), "Secret-12");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(within(dialog).getByText("The two passwords differ.")).toBeVisible();
    await user.type(within(dialog).getByLabelText("Confirm the password"), "3");
    await user.type(within(dialog).getByLabelText("Aliases"), "eve.smith");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));

    expect(mail.createMailbox).toHaveBeenCalledWith("Perso", "example.com", {
      localPart: "eve",
      mailboxType: "standard",
      password: "Secret-123",
      aliases: ["eve.smith"],
      durationMonths: 1,
    });
    expect(await screen.findByText(/Gandi is creating the mailbox eve@example.com/)).toBeVisible();
  });

  it("sends only the changed parts of a mailbox, one after the other", async () => {
    const mail = fakeMail();
    const user = show(mail);

    await user.click(await screen.findByRole("button", { name: "Edit ada@example.com" }));
    const dialog = await screen.findByRole("dialog");
    expect(mail.mailbox).toHaveBeenCalledWith("Perso", "example.com", "mbx-1");
    expect(within(dialog).getByLabelText("Message of the responder")).toHaveValue("Away");
    const aliases = within(dialog).getByLabelText("Aliases");
    await user.clear(aliases);
    await user.type(aliases, "sales{enter}info");
    await user.click(within(dialog).getByLabelText("Reply automatically"));
    await user.click(within(dialog).getByLabelText("Renew automatically"));
    await user.selectOptions(within(dialog).getByLabelText("Period of each renewal"), "1");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));

    expect(await screen.findByText("The mailbox ada@example.com is updated.")).toBeVisible();
    expect(mail.setAliases).toHaveBeenCalledWith("Perso", "example.com", "mbx-1", [
      "sales",
      "info",
    ]);
    expect(mail.setResponder).toHaveBeenCalledWith("Perso", "example.com", "mbx-1", {
      activated: false,
      message: "",
      startsAt: null,
      endsAt: null,
    });
    expect(mail.setAutorenew).toHaveBeenCalledWith("Perso", "example.com", "mbx-1", {
      activated: true,
      durationMonths: 1,
    });
  });

  it("says what was saved when a part of a mailbox change fails", async () => {
    const mail = fakeMail();
    mail.setResponder.mockRejectedValue(new MailError("The responder is badly formed."));
    const user = show(mail);

    await user.click(await screen.findByRole("button", { name: "Edit ada@example.com" }));
    const dialog = await screen.findByRole("dialog");
    await user.type(within(dialog).getByLabelText("Aliases"), "{enter}sales");
    const message = within(dialog).getByLabelText("Message of the responder");
    await user.clear(message);
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(within(dialog).getByText("Enter the message of the responder.")).toBeVisible();
    await user.type(message, "Back soon");
    await user.type(within(dialog).getByLabelText("Start"), "2026-12-31T10:00");
    await user.type(within(dialog).getByLabelText("End"), "2026-12-24T10:00");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(
      within(dialog).getByText("Enter valid dates; the end comes after the start."),
    ).toBeVisible();
    await user.clear(within(dialog).getByLabelText("End"));
    await user.click(within(dialog).getByRole("button", { name: "Save" }));

    expect(
      await screen.findByText(
        "Saved: Aliases. The rest is not saved: The responder is badly formed.",
      ),
    ).toBeVisible();
    expect(mail.setAutorenew).not.toHaveBeenCalled();
    const sent = mail.setResponder.mock.calls[0]?.[3];
    expect(sent?.message).toBe("Back soon");
    expect(sent?.startsAt).toMatch(/^2026-12-31T\d{2}:00:00Z$/);
    expect(sent?.endsAt).toBeNull();
  });

  it("closes the edit dialog without a call when nothing changed", async () => {
    const mail = fakeMail();
    const user = show(mail);

    await user.click(await screen.findByRole("button", { name: "Edit ada@example.com" }));
    await user.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Save" }),
    );

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(mail.setAliases).not.toHaveBeenCalled();
    expect(mail.setResponder).not.toHaveBeenCalled();
    expect(mail.setAutorenew).not.toHaveBeenCalled();
  });

  it("shows the error when the details of a mailbox cannot be read", async () => {
    const mail = fakeMail();
    mail.mailbox.mockRejectedValue(new MailError("Gandi cannot be reached."));
    const user = show(mail);

    await user.click(await screen.findByRole("button", { name: "Edit ada@example.com" }));

    expect(await screen.findByText("Gandi cannot be reached.")).toBeVisible();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("changes the password of a mailbox", async () => {
    const mail = fakeMail();
    const user = show(mail);

    await user.click(
      await screen.findByRole("button", { name: "Change the password of ada@example.com" }),
    );
    const dialog = await screen.findByRole("dialog");
    await user.type(within(dialog).getByLabelText("Mailbox password"), "weak");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(within(dialog).getByText(/Use 8 to 200 characters/)).toBeVisible();
    await user.clear(within(dialog).getByLabelText("Mailbox password"));
    await user.type(within(dialog).getByLabelText("Mailbox password"), "Secret-456");
    await user.type(within(dialog).getByLabelText("Confirm the password"), "Secret-456");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));

    expect(mail.setPassword).toHaveBeenCalledWith("Perso", "example.com", "mbx-1", "Secret-456");
    expect(await screen.findByText("The password of ada@example.com is changed.")).toBeVisible();
  });

  it("deletes a mailbox once confirmed on the local page", async () => {
    const mail = fakeMail();
    mail.deleteMailbox.mockResolvedValueOnce(PENDING).mockResolvedValueOnce(null);
    const user = show(mail);

    await user.click(await screen.findByRole("button", { name: "Delete ada@example.com" }));
    await user.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Delete" }),
    );
    expect(await screen.findByText(/Confirm or refuse this operation/)).toBeVisible();
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(mail.deleteMailbox).toHaveBeenLastCalledWith("Perso", "example.com", "mbx-1", "c-1");
    expect(await screen.findByText("The mailbox ada@example.com is deleted.")).toBeVisible();
    await waitFor(() => {
      expect(mail.mailboxes).toHaveBeenCalledTimes(2);
    });
  });

  it("adds, changes and deletes a mail forward", async () => {
    const mail = fakeMail();
    const user = show(mail);

    await user.click(await screen.findByRole("button", { name: "Add mail forward" }));
    let dialog = await screen.findByRole("dialog");
    await user.type(within(dialog).getByLabelText("Forwarded address"), "hello");
    await user.type(within(dialog).getByLabelText("Forward destinations"), "nope");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(within(dialog).getByText("Enter 1 to 100 addresses, one per line.")).toBeVisible();
    await user.clear(within(dialog).getByLabelText("Forward destinations"));
    await user.type(within(dialog).getByLabelText("Forward destinations"), "eve@example.org");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(mail.createForward).toHaveBeenCalledWith("Perso", "example.com", "hello", [
      "eve@example.org",
    ]);
    expect(await screen.findByText("The mail forward hello@example.com is saved.")).toBeVisible();

    await user.click(await screen.findByRole("button", { name: "Edit sales@example.com" }));
    dialog = await screen.findByRole("dialog");
    expect(within(dialog).queryByLabelText("Forwarded address")).not.toBeInTheDocument();
    await user.type(within(dialog).getByLabelText("Forward destinations"), "{enter}ann@ex.org");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(mail.updateForward).toHaveBeenCalledWith("Perso", "example.com", "fwd-1", [
      "bob@example.org",
      "zoe@example.net",
      "ann@ex.org",
    ]);

    await user.click(await screen.findByRole("button", { name: "Delete sales@example.com" }));
    await user.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Delete" }),
    );
    expect(mail.deleteForward).toHaveBeenCalledWith("Perso", "example.com", "fwd-1", undefined);
    expect(await screen.findByText("The mail forward sales@example.com is deleted.")).toBeVisible();
  });

  it("offers no change on a read-only account", async () => {
    const mail = fakeMail();
    const user = show(mail);

    await user.selectOptions(await screen.findByLabelText("Account"), "Watch");

    expect(await screen.findByText("Read-only")).toBeInTheDocument();
    expect(await screen.findByRole("rowheader", { name: "ada@example.com" })).toBeInTheDocument();
    expect(mail.domains).toHaveBeenLastCalledWith("Watch");
    expect(screen.queryByRole("button", { name: "Add mailbox" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Edit/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Add mail forward" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Validate DNS" })).not.toBeInTheDocument();
  });

  it("goes from page to page of mailboxes and mail forwards", async () => {
    const mail = fakeMail();
    mail.mailboxes.mockResolvedValue(page([ADA], 30));
    mail.forwards.mockResolvedValue({
      items: Array(25).fill(SALES) as MailForward[],
      page: 1,
      perPage: 25,
      total: null,
    });
    const user = show(mail);

    expect(await screen.findByText("Page 1 of 2")).toBeInTheDocument();
    await user.click(
      within(screen.getByRole("navigation", { name: "Pages of mailboxes" })).getByLabelText(
        "Next page",
      ),
    );
    await waitFor(() => {
      expect(mail.mailboxes).toHaveBeenLastCalledWith("Perso", "example.com", 2, 25);
    });
    const forwards = await screen.findByRole("navigation", { name: "Pages of mail forwards" });
    expect(within(forwards).getByText("Page 1")).toBeInTheDocument();
    await user.click(within(forwards).getByLabelText("Next page"));
    await waitFor(() => {
      expect(mail.forwards).toHaveBeenLastCalledWith("Perso", "example.com", 2, 25);
    });
  });

  it("says when there is nothing to show", async () => {
    const mail = fakeMail();
    mail.mailboxes.mockResolvedValue(page([], null));
    mail.forwards.mockResolvedValue(page([], null));
    mail.slots.mockResolvedValue([]);
    show(mail);

    expect(await screen.findByText("No mailbox.")).toBeInTheDocument();
    expect(await screen.findByText("No mail forward.")).toBeInTheDocument();
    expect(await screen.findByText("No mailbox slot.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Add mailbox" })).not.toBeInTheDocument();
  });

  it("explains the failures of the reads", async () => {
    const mail = fakeMail();
    mail.domains.mockRejectedValue(new MailError("Gandi cannot be reached."));
    mail.domain.mockRejectedValue(new MailError("This domain has no Gandi mail."));
    const user = show(mail);

    expect(await screen.findByText("Gandi cannot be reached.")).toBeVisible();
    await user.type(screen.getByLabelText("Domain name"), "nomail.example");
    await user.click(screen.getByRole("button", { name: "Show" }));

    expect(await screen.findByText("This domain has no Gandi mail.")).toBeVisible();
    expect(screen.queryByText("Mailboxes", { selector: "h2" })).not.toBeInTheDocument();
  });

  it("asks for an account first", async () => {
    show(fakeMail(), fakeAccounts([]));

    expect(
      await screen.findByText("Add a Gandi account first, in the Accounts tab."),
    ).toBeVisible();
  });

  it("shows a generic message when the accounts cannot be read", async () => {
    const accounts = fakeAccounts();
    accounts.list.mockRejectedValue(new Error(""));
    show(fakeMail(), accounts);

    expect(await screen.findByText("The operation failed")).toBeVisible();
  });
});
