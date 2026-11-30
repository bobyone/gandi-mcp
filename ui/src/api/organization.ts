// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later

/** A Gandi organization of an account; its name is untrusted data, shown as text only. */
export interface Organization {
  readonly id: string;
  readonly name: string;
  /** Gandi kind of organization (individual, company...), untrusted. */
  readonly type: string;
}

export const ORGANIZATION_TYPES = ["individual", "company", "association", "publicbody"] as const;
export type OrganizationType = (typeof ORGANIZATION_TYPES)[number];

/** The languages Gandi writes to an organization in. */
export const LANGUAGES = ["en", "es", "fr", "ja", "zh-hans", "zh-hant"] as const;
export type Language = (typeof LANGUAGES)[number];

/** How a new customer email applies to the owners of its domains. */
export const EMAIL_PROPAGATIONS = ["never", "match", "always"] as const;
export type EmailPropagation = (typeof EMAIL_PROPAGATIONS)[number];

/** The organization details: names, contact details and tax identifiers (personal data). */
export const DETAIL_FIELDS = [
  "name",
  "orgname",
  "firstname",
  "lastname",
  "email",
  "phone",
  "fax",
  "streetaddr",
  "streetaddr2",
  "zip",
  "city",
  "state",
  "siren",
  "vat_number",
  "reference",
] as const;
export type DetailField = (typeof DETAIL_FIELDS)[number];
export type Details = Partial<Record<DetailField, string>>;

/** An organization or a customer with its details: untrusted, shown as text only. */
export interface OrganizationDetails {
  readonly id: string;
  readonly name: string;
  readonly type: string;
  readonly country: string | null;
  readonly language: string | null;
  readonly reseller: boolean;
  readonly details: Details;
}

/** The Gandi user behind the token of an account. */
export interface UserIdentity {
  readonly username: string;
  readonly details: Details;
}

export interface CustomerPage {
  readonly customers: OrganizationDetails[];
  readonly total: number | null;
}

/** A new organization: its settings, then the details typed on the screen. */
export interface OrganizationDraft {
  readonly type: OrganizationType;
  readonly country: string;
  readonly language: Language;
  readonly reseller: boolean;
  readonly details: Details;
}

/** A new customer of a reseller. */
export interface CustomerDraft {
  readonly type: OrganizationType;
  readonly country: string;
  readonly details: Details;
}

/** The changed values only. */
export interface OrganizationChanges {
  readonly country?: string;
  readonly language?: Language;
  readonly reseller?: true;
  readonly details: Details;
}

export interface CustomerChanges {
  readonly country?: string;
  readonly language?: Language;
  readonly emailPropagation?: EmailPropagation;
  readonly details: Details;
}

/** An operation refused by the server; its message is already explained for the user. */
export class OrganizationsError extends Error {
  override readonly name = "OrganizationsError";
}

const PHONE = /^\+[1-9][0-9]{0,2}\.[0-9]{1,14}$/;
const FORMATS: Partial<Record<DetailField, RegExp>> = {
  email: /^[^\s@<>]+@[^\s@<>.]+(?:\.[^\s@<>.]+)+$/u,
  phone: PHONE,
  fax: PHONE,
  state: /^[A-Z]{2}-[A-Z0-9]{1,3}$/,
  siren: /^[0-9]{9}$/,
  vat_number: /^[A-Za-z0-9][A-Za-z0-9 .-]{0,31}$/,
};
const LIMITS: Partial<Record<DetailField, number>> = {
  email: 254,
  phone: 17,
  fax: 17,
  zip: 32,
  state: 6,
  siren: 9,
  vat_number: 32,
};
export const COUNTRY_PATTERN = /^[A-Z]{2}$/;

export function maxLength(field: DetailField): number {
  return LIMITS[field] ?? 150;
}

/** Whether a typed detail is accepted, as the server checks it again. */
export function isValidDetail(field: DetailField, value: string, country: string): boolean {
  const text = value.trim();
  if (text === "" || value.length > maxLength(field)) return false;
  const pattern = FORMATS[field];
  if (pattern !== undefined && !pattern.test(text)) return false;
  return field !== "state" || country === "" || text.startsWith(`${country}-`);
}
