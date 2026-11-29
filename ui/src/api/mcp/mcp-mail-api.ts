// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import {
  MailError,
  type AutorenewDraft,
  type DnsValidation,
  type MailDomain,
  type MailForward,
  type Mailbox,
  type MailboxDraft,
  type MailboxSlot,
  type MailSettings,
  type Money,
  type Page,
  type Responder,
  type ResponderDraft,
} from "../mail";
import type { MailApi } from "../mail-api";
import type { PendingConfirmation } from "../pending-confirmation";
import { callTool, pendingOf, type ToolCaller } from "./tool-caller";

type Wire = Record<string, unknown>;

function record(value: unknown): Wire | null {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Wire)
    : null;
}

function items(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

/** A text of Gandi; a withheld text or any other value gives null. */
function text(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function texts(value: unknown): string[] {
  return items(value).filter((item): item is string => typeof item === "string");
}

function count(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function flag(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

function list<T>(value: unknown, parse: (wire: Wire) => T | null): T[] {
  return items(value).flatMap((item) => {
    const wire = record(item);
    const found = wire !== null ? parse(wire) : null;
    return found !== null ? [found] : [];
  });
}

function dnsValidation(value: unknown): DnsValidation | null {
  const wire = record(value);
  return wire !== null
    ? { mx: flag(wire.mx), spf: flag(wire.spf), dkim: flag(wire.dkim), txt: flag(wire.txt) }
    : null;
}

function settings(value: unknown): MailSettings | null {
  const wire = record(value);
  return wire !== null ? { antispam: text(wire.antispam), dkim: text(wire.dkim) } : null;
}

function mailDomain(wire: Wire): MailDomain | null {
  const name = text(wire.domain);
  const offer = wire.offer === "legacy" || wire.offer === "current" ? wire.offer : null;
  return name !== null && offer !== null
    ? {
        name,
        offer,
        freeSlots: count(wire.free_slots),
        dnsValidation: dnsValidation(wire.dns_validation),
        settings: settings(wire.mail_settings),
      }
    : null;
}

function responder(value: unknown): Responder | null {
  const wire = record(value);
  return wire !== null
    ? {
        active: wire.active === true,
        message: text(wire.message),
        startsAt: text(wire.starts_at),
        endsAt: text(wire.ends_at),
      }
    : null;
}

function mailbox(wire: Wire): Mailbox | null {
  const reference = text(wire.reference);
  const address = text(wire.address);
  return reference !== null && address !== null
    ? {
        reference,
        address,
        mailboxType: text(wire.mailbox_type),
        quota: count(wire.quota),
        quotaUsed: count(wire.quota_used),
        expiresAt: text(wire.expires_at),
        autorenew: flag(wire.autorenew),
        aliases: Array.isArray(wire.aliases) ? texts(wire.aliases) : null,
        responder: responder(wire.responder),
      }
    : null;
}

function forward(wire: Wire): MailForward | null {
  const reference = text(wire.reference);
  const source = text(wire.source);
  return reference !== null && source !== null
    ? { reference, source, destinations: texts(wire.destinations) }
    : null;
}

function money(value: unknown): Money | null {
  const wire = record(value);
  const amount = wire !== null ? text(wire.amount) : null;
  const currency = wire !== null ? text(wire.currency) : null;
  return amount !== null && currency !== null ? { amount, currency } : null;
}

function slot(wire: Wire): MailboxSlot | null {
  const slotId = text(wire.slot_id);
  return slotId !== null
    ? {
        slotId,
        mailboxType: text(wire.mailbox_type),
        state: text(wire.state),
        expiresAt: text(wire.expires_at),
        refundable: flag(wire.refundable),
        refund: money(wire.refund),
      }
    : null;
}

function confirmation(confirmationId: string | undefined): Wire {
  return confirmationId !== undefined ? { confirmation_id: confirmationId } : {};
}

/**
 * Calls the mail tools of the gandi-mcp server: the app-only `app_mail_*` tools,
 * which return and take the addresses, and the model tools with mail references
 * for everything else (ADR 12, ADR 20). A result of a call made by the App never
 * reaches the model.
 */
export class McpMailApi implements MailApi {
  constructor(private readonly caller: ToolCaller) {}

  async domains(account: string): Promise<MailDomain[]> {
    const result = await this.call("mail_domains", { account });
    return list(result.untrusted_data, mailDomain);
  }

  async domain(account: string, name: string): Promise<MailDomain> {
    const result = await this.call("mail_domain", { account, domain: name });
    const wire = record(result.untrusted_data);
    const found = wire !== null ? mailDomain(wire) : null;
    if (found === null) throw new MailError("");
    return found;
  }

  async mailboxes(
    account: string,
    domain: string,
    page: number,
    perPage: number,
  ): Promise<Page<Mailbox>> {
    const result = await this.call("app_mail_mailboxes", {
      account,
      domain,
      page,
      per_page: perPage,
    });
    return this.page(result, list(result.untrusted_data, mailbox), page, perPage);
  }

  async mailbox(account: string, domain: string, reference: string): Promise<Mailbox> {
    const result = await this.call("app_mail_mailbox", { account, domain, mailbox: reference });
    const wire = record(result.untrusted_data);
    const found = wire !== null ? mailbox(wire) : null;
    if (found === null) throw new MailError("");
    return found;
  }

  async forwards(
    account: string,
    domain: string,
    page: number,
    perPage: number,
  ): Promise<Page<MailForward>> {
    const result = await this.call("app_mail_forwards", {
      account,
      domain,
      page,
      per_page: perPage,
    });
    return this.page(result, list(result.untrusted_data, forward), page, perPage);
  }

  async slots(account: string, domain: string): Promise<MailboxSlot[]> {
    const result = await this.call("mail_slots", { account, domain });
    return list(result.untrusted_data, slot);
  }

  async createMailbox(account: string, domain: string, draft: MailboxDraft): Promise<void> {
    await this.call("app_mail_mailbox_create", {
      account,
      domain,
      mailbox_type: draft.mailboxType,
      local_part: draft.localPart.trim(),
      password: draft.password,
      aliases: [...draft.aliases],
      duration_months: draft.durationMonths,
    });
  }

  async setAliases(
    account: string,
    domain: string,
    reference: string,
    aliases: readonly string[],
  ): Promise<void> {
    await this.call("app_mail_mailbox_aliases_set", {
      account,
      domain,
      mailbox: reference,
      aliases: [...aliases],
    });
  }

  async setResponder(
    account: string,
    domain: string,
    reference: string,
    draft: ResponderDraft,
  ): Promise<void> {
    await this.call("app_mail_mailbox_responder_set", {
      account,
      domain,
      mailbox: reference,
      activated: draft.activated,
      ...(draft.activated && { message: draft.message }),
      ...(draft.startsAt !== null && { starts_at: draft.startsAt }),
      ...(draft.endsAt !== null && { ends_at: draft.endsAt }),
    });
  }

  async setAutorenew(
    account: string,
    domain: string,
    reference: string,
    draft: AutorenewDraft,
  ): Promise<void> {
    await this.call("mail_mailbox_autorenew_set", {
      account,
      domain,
      mailbox: reference,
      activated: draft.activated,
      ...(draft.activated && { duration_months: draft.durationMonths }),
    });
  }

  async setPassword(
    account: string,
    domain: string,
    reference: string,
    password: string,
  ): Promise<void> {
    await this.call("app_mail_mailbox_password_set", {
      account,
      domain,
      mailbox: reference,
      password,
    });
  }

  deleteMailbox(
    account: string,
    domain: string,
    reference: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null> {
    return this.change("mail_mailbox_delete", {
      account,
      domain,
      mailbox: reference,
      ...confirmation(confirmationId),
    });
  }

  purgeMailbox(
    account: string,
    domain: string,
    reference: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null> {
    return this.change("mail_mailbox_purge", {
      account,
      domain,
      mailbox: reference,
      ...confirmation(confirmationId),
    });
  }

  async createForward(
    account: string,
    domain: string,
    source: string,
    destinations: readonly string[],
  ): Promise<void> {
    await this.call("app_mail_forward_create", {
      account,
      domain,
      source: source.trim(),
      destinations: [...destinations],
    });
  }

  async updateForward(
    account: string,
    domain: string,
    reference: string,
    destinations: readonly string[],
  ): Promise<void> {
    await this.call("app_mail_forward_update", {
      account,
      domain,
      mail_forward: reference,
      destinations: [...destinations],
    });
  }

  deleteForward(
    account: string,
    domain: string,
    reference: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null> {
    return this.change("mail_forward_delete", {
      account,
      domain,
      mail_forward: reference,
      ...confirmation(confirmationId),
    });
  }

  refundSlot(
    account: string,
    domain: string,
    slotId: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null> {
    return this.change("mail_slot_refund", {
      account,
      domain,
      slot: slotId,
      ...confirmation(confirmationId),
    });
  }

  async validateDns(account: string, domain: string): Promise<void> {
    await this.call("mail_dns_validate", { account, domain });
  }

  setSettings(
    account: string,
    domain: string,
    values: { readonly antispam: string; readonly dkim: string },
    confirmationId?: string,
  ): Promise<PendingConfirmation | null> {
    return this.change("mail_settings_set", {
      account,
      domain,
      antispam: values.antispam,
      dkim: values.dkim,
      ...confirmation(confirmationId),
    });
  }

  private page<T>(result: Wire, found: T[], page: number, perPage: number): Page<T> {
    return {
      items: found,
      page: count(result.page) ?? page,
      perPage: count(result.per_page) ?? perPage,
      total: count(result.total_count),
    };
  }

  private async change(name: string, args: Wire): Promise<PendingConfirmation | null> {
    return pendingOf(await this.call(name, args));
  }

  private call(name: string, args: Wire): Promise<Wire> {
    return callTool(this.caller, name, args, (message) => new MailError(message));
  }
}
