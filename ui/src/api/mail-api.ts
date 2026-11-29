// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import type {
  AutorenewDraft,
  MailDomain,
  MailForward,
  Mailbox,
  MailboxDraft,
  MailboxSlot,
  Page,
  ResponderDraft,
} from "./mail";
import type { PendingConfirmation } from "./pending-confirmation";

/**
 * Mail operations offered to the MCP App. Every operation rejects with a `MailError`
 * carrying a message for the user. Mailboxes and mail forwards are designated by
 * their mail reference. Destructive changes may come back pending (null means
 * done): the server asks the user on its local page, which names the address, then
 * the App calls again with the confirmation identifier.
 */
export interface MailApi {
  /** The mail domains of the current offer; a legacy domain is read with `domain`. */
  domains(account: string): Promise<MailDomain[]>;
  /** A mail domain of either offer, with its DNS validation or mail settings. */
  domain(account: string, name: string): Promise<MailDomain>;
  /** A page of mailboxes with their addresses. */
  mailboxes(account: string, domain: string, page: number, perPage: number): Promise<Page<Mailbox>>;
  /** A mailbox with its aliases and responder message. */
  mailbox(account: string, domain: string, reference: string): Promise<Mailbox>;
  /** A page of mail forwards with their source and destinations. */
  forwards(
    account: string,
    domain: string,
    page: number,
    perPage: number,
  ): Promise<Page<MailForward>>;
  /** The slots the domain can use (the organization's on the current offer). */
  slots(account: string, domain: string): Promise<MailboxSlot[]>;
  createMailbox(account: string, domain: string, draft: MailboxDraft): Promise<void>;
  setAliases(
    account: string,
    domain: string,
    reference: string,
    aliases: readonly string[],
  ): Promise<void>;
  setResponder(
    account: string,
    domain: string,
    reference: string,
    responder: ResponderDraft,
  ): Promise<void>;
  setAutorenew(
    account: string,
    domain: string,
    reference: string,
    autorenew: AutorenewDraft,
  ): Promise<void>;
  setPassword(account: string, domain: string, reference: string, password: string): Promise<void>;
  deleteMailbox(
    account: string,
    domain: string,
    reference: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null>;
  /** Delete the messages of a mailbox and keep it (legacy offer). */
  purgeMailbox(
    account: string,
    domain: string,
    reference: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null>;
  /** `source` is the part of the address before the @. */
  createForward(
    account: string,
    domain: string,
    source: string,
    destinations: readonly string[],
  ): Promise<void>;
  updateForward(
    account: string,
    domain: string,
    reference: string,
    destinations: readonly string[],
  ): Promise<void>;
  deleteForward(
    account: string,
    domain: string,
    reference: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null>;
  /** Give back a free, refundable slot (legacy offer). */
  refundSlot(
    account: string,
    domain: string,
    slotId: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null>;
  /** Ask Gandi to check the mail records of the zone (current offer). */
  validateDns(account: string, domain: string): Promise<void>;
  /** Set the antispam and DKIM of every mailbox of the domain (legacy offer). */
  setSettings(
    account: string,
    domain: string,
    settings: { readonly antispam: string; readonly dkim: string },
    confirmationId?: string,
  ): Promise<PendingConfirmation | null>;
}
