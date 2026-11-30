// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import type { DetailField, OrganizationType } from "../../api/organization";

/** The details Gandi accepts for each write, as the server checks them again. */
const CONTACT: readonly DetailField[] = [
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
];
export const REQUIRED_CONTACT: readonly DetailField[] = [
  "firstname",
  "lastname",
  "email",
  "phone",
  "streetaddr",
  "city",
];

export const ORGANIZATION_FIELDS: readonly DetailField[] = [
  "name",
  "orgname",
  ...CONTACT,
  "siren",
  "vat_number",
  "reference",
];
export const ORGANIZATION_REQUIRED: readonly DetailField[] = [
  "name",
  "orgname",
  ...REQUIRED_CONTACT,
];
/** Gandi does not change the legal name of an organization. */
export const ORGANIZATION_UPDATE_FIELDS = ORGANIZATION_FIELDS.filter(
  (field) => field !== "orgname",
);
/** Gandi does not create an individual organization. */
export const ORGANIZATION_CREATE_TYPES: readonly OrganizationType[] = [
  "company",
  "association",
  "publicbody",
];

export const CUSTOMER_FIELDS: readonly DetailField[] = ["orgname", ...CONTACT, "reference"];

/**
 * Neither the names of a customer nor, for an individual, its personal names change;
 * its tax identifiers, which Gandi asks for on update only, do.
 */
export function customerUpdateFields(type: string): readonly DetailField[] {
  const fields: readonly DetailField[] = [
    ...CUSTOMER_FIELDS.filter((field) => field !== "reference"),
    "siren",
    "vat_number",
    "reference",
  ];
  return fields.filter(
    (field) =>
      field !== "orgname" &&
      (type !== "individual" || (field !== "firstname" && field !== "lastname")),
  );
}
