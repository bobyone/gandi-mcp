// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
/**
 * Values exchanged with the server about the Gandi mail. Addresses, aliases,
 * destinations and responder messages are personal data: the App shows them as
 * text only, never as HTML, and only the app-only tools return them (ADR 20).
 */

/** The legacy offer (Email API) or the current offer (Mailbox API). */
export type MailOffer = "legacy" | "current";

/** Whether Gandi finds each mail record in the zone (current offer). */
export interface DnsValidation {
  readonly mx: boolean | null;
  readonly spf: boolean | null;
  readonly dkim: boolean | null;
  readonly txt: boolean | null;
}

/** The antispam and DKIM of a domain (legacy offer): `active`, `inactive` or `mixed`. */
export interface MailSettings {
  readonly antispam: string | null;
  readonly dkim: string | null;
}

export interface MailDomain {
  /** The domain, in Unicode. */
  readonly name: string;
  readonly offer: MailOffer;
  readonly freeSlots: number | null;
  readonly dnsValidation: DnsValidation | null;
  readonly settings: MailSettings | null;
}

export interface Responder {
  readonly active: boolean;
  /** Present in the details of a mailbox only. */
  readonly message: string | null;
  /** ISO 8601, as Gandi gives it. */
  readonly startsAt: string | null;
  readonly endsAt: string | null;
}

export interface Mailbox {
  /** The mail reference the other tools take. */
  readonly reference: string;
  readonly address: string;
  readonly mailboxType: string | null;
  /** Size and space used, in the unit Gandi gives (kilobytes on the current offer). */
  readonly quota: number | null;
  readonly quotaUsed: number | null;
  readonly expiresAt: string | null;
  readonly autorenew: boolean | null;
  /** Local parts; present in the details of a mailbox only. */
  readonly aliases: readonly string[] | null;
  readonly responder: Responder | null;
}

export interface MailForward {
  readonly reference: string;
  readonly source: string;
  readonly destinations: readonly string[];
}

export interface Page<T> {
  readonly items: readonly T[];
  readonly page: number;
  readonly perPage: number;
  /** Number of items, when Gandi gives it. */
  readonly total: number | null;
}

export interface Money {
  readonly amount: string;
  readonly currency: string;
}

export interface MailboxSlot {
  readonly slotId: string;
  readonly mailboxType: string | null;
  /** `active` (used) or `inactive` (free) on the legacy offer; null on the current one. */
  readonly state: string | null;
  readonly expiresAt: string | null;
  readonly refundable: boolean | null;
  readonly refund: Money | null;
}

/** The paid period of a slot, and of each automatic renewal. */
export type Months = 1 | 12;
export const MONTHS: readonly Months[] = [12, 1];

export interface MailboxDraft {
  readonly localPart: string;
  readonly mailboxType: string;
  readonly password: string;
  readonly aliases: readonly string[];
  /** The paid period of the free slot to use (current offer). */
  readonly durationMonths: Months;
}

export interface ResponderDraft {
  readonly activated: boolean;
  /** Required to turn it on. */
  readonly message: string;
  /** ISO 8601 in UTC, or null. */
  readonly startsAt: string | null;
  readonly endsAt: string | null;
}

export interface AutorenewDraft {
  readonly activated: boolean;
  readonly durationMonths: Months;
}

/** The parts of a mailbox the edit dialog changes; an absent part is left as it is. */
export interface MailboxEdit {
  readonly aliases?: readonly string[];
  readonly responder?: ResponderDraft;
  readonly autorenew?: AutorenewDraft;
}

export class MailError extends Error {
  override readonly name = "MailError";
}

/** A legacy slot that holds no mailbox. */
export const FREE_SLOT = "inactive";
export const MAX_ITEMS = 100;
export const MAX_ADDRESS_LENGTH = 254;
export const MAX_LOCAL_PART = 64;
export const MAX_MESSAGE = 16_384;
export const MIN_PASSWORD = 8;
export const MAX_PASSWORD = 200;
const LOCAL_PART = /^[^\s@]{1,64}$/u;
const ADDRESS = /^[^\s@]{1,64}@[^\s@]+\.[^\s@]+$/u;

/** The lines typed, trimmed, without blanks nor repeats. */
function lines(text: string): string[] {
  return [
    ...new Set(
      text
        .split(/\r?\n/)
        .map((line) => line.trim())
        .filter((line) => line !== ""),
    ),
  ];
}

/** Whether the text is a part of an address before the @; Gandi checks the rest. */
export function isLocalPart(text: string): boolean {
  return LOCAL_PART.test(text.trim());
}

/** The aliases typed one per line (a `*` wildcard accepted), or null when one is invalid. */
export function parseAliases(text: string): string[] | null {
  const aliases = lines(text);
  if (aliases.length > MAX_ITEMS) return null;
  return aliases.every((alias) => LOCAL_PART.test(alias)) ? aliases : null;
}

/** The destinations typed one per line, or null when there are none or one is invalid. */
export function parseDestinations(text: string): string[] | null {
  const destinations = lines(text);
  if (destinations.length === 0 || destinations.length > MAX_ITEMS) return null;
  return destinations.every(
    (destination) => destination.length <= MAX_ADDRESS_LENGTH && ADDRESS.test(destination),
  )
    ? destinations
    : null;
}

/** Whether a password follows the rules of Gandi, checked again by the server. */
export function isMailboxPassword(password: string): boolean {
  return (
    password.length >= MIN_PASSWORD &&
    password.length <= MAX_PASSWORD &&
    /\p{Lu}/u.test(password) &&
    (password.match(/\p{Nd}/gu) ?? []).length >= 3 &&
    /[^\p{L}\p{N}]/u.test(password)
  );
}

/** An ISO date as the value of a `datetime-local` field, in the user's time zone. */
export function toLocalInput(iso: string | null): string {
  if (iso === null) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

/** The value of a `datetime-local` field in UTC; null when empty, undefined when invalid. */
export function fromLocalInput(value: string): string | null | undefined {
  if (value.trim() === "") return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? undefined : date.toISOString().replace(/\.\d{3}Z$/, "Z");
}
