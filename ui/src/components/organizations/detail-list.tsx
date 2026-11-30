// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { Fragment } from "react";
import { useTranslation } from "react-i18next";
import {
  DETAIL_FIELDS,
  ORGANIZATION_TYPES,
  type OrganizationDetails,
} from "../../api/organization";
import { countryName, languageName } from "./names";

export interface DetailListProps {
  readonly organization: OrganizationDetails;
}

/** The settings and details of an organization or a customer, shown as text only. */
export function DetailList({ organization }: DetailListProps) {
  const { t, i18n } = useTranslation();
  const type = ORGANIZATION_TYPES.find((item) => item === organization.type);
  const rows: [string, string][] = [
    [
      t("field.organizationType"),
      type !== undefined ? t(`organizationType.${type}`) : organization.type,
    ],
    ...(organization.country !== null
      ? ([[t("field.country"), countryName(organization.country, i18n.language)]] as [
          string,
          string,
        ][])
      : []),
    ...(organization.language !== null
      ? ([
          [t("field.organizationLanguage"), languageName(organization.language, i18n.language)],
        ] as [string, string][])
      : []),
    [t("field.reseller"), organization.reseller ? t("value.yes") : t("value.no")],
    ...DETAIL_FIELDS.flatMap((field) => {
      const value = organization.details[field];
      return value !== undefined && value !== ""
        ? ([[t(`detail.${field}`), value]] as [string, string][])
        : [];
    }),
  ];
  return (
    <dl className="row mb-0">
      {rows.map(([label, value]) => (
        <Fragment key={label}>
          <dt className="col-sm-4">{label}</dt>
          <dd className="col-sm-8 text-break">{value}</dd>
        </Fragment>
      ))}
    </dl>
  );
}
