// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useEffect, useState } from "react";
import Button from "react-bootstrap/Button";
import Dropdown from "react-bootstrap/Dropdown";
import Spinner from "react-bootstrap/Spinner";
import Table from "react-bootstrap/Table";
import { useTranslation } from "react-i18next";
import {
  ORGANIZATION_TYPES,
  type CustomerPage,
  type OrganizationDetails,
} from "../../api/organization";
import type { OrganizationsApi } from "../../api/organizations-api";
import { Pager } from "../pager";
import { countryName } from "./names";

export const PER_PAGE = 25;

export interface CustomersPanelProps {
  readonly organizations: OrganizationsApi;
  readonly account: string;
  readonly organization: OrganizationDetails;
  readonly revision: number;
  readonly busy: boolean;
  readonly onFailure: (reason: unknown) => void;
  readonly onCreate: () => void;
  readonly onEdit: (customer: OrganizationDetails) => void;
  readonly onRemove: (
    kind: "deleteCustomer" | "releaseCustomer",
    customer: OrganizationDetails,
  ) => void;
}

/** The customers of a reseller, with their actions. */
export function CustomersPanel(props: CustomersPanelProps) {
  const { organizations, account, organization, revision, busy, onFailure } = props;
  const { t, i18n } = useTranslation();
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<{ key: string; listing: CustomerPage | null } | null>(null);

  const key = JSON.stringify([account, organization.id, page, revision]);
  useEffect(() => {
    let active = true;
    organizations.customers(account, organization.id, page, PER_PAGE).then(
      (listing) => {
        if (active) setResult({ key, listing });
      },
      (reason: unknown) => {
        if (!active) return;
        setResult({ key, listing: null });
        onFailure(reason);
      },
    );
    return () => {
      active = false;
    };
  }, [organizations, account, organization.id, page, key, onFailure]);

  const listing = result?.key === key ? result.listing : null;
  const headingId = `customers-${organization.id}`;
  return (
    <section aria-labelledby={headingId} className="mb-3">
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
        <h2 id={headingId} className="h5 mb-0">
          {t("organizations.customers", { name: organization.name })}
        </h2>
        <Button variant="outline-primary" size="sm" disabled={busy} onClick={props.onCreate}>
          {t("action.addCustomer")}
        </Button>
      </div>
      {result?.key !== key ? (
        <div role="status" className="mb-3">
          <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
          {t("organizations.customersLoading")}
        </div>
      ) : listing === null ? null : listing.customers.length === 0 && page <= 1 ? (
        <p>{t("organizations.noCustomer")}</p>
      ) : (
        <>
          {listing.total !== null && (
            <p className="text-body-secondary">
              {t("organizations.customerCount", { count: listing.total })}
            </p>
          )}
          <Table responsive hover className="align-middle">
            <thead>
              <tr>
                <th scope="col">{t("column.name")}</th>
                <th scope="col">{t("field.organizationType")}</th>
                <th scope="col">{t("field.country")}</th>
                <th scope="col">
                  <span className="visually-hidden">{t("column.actions")}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {listing.customers.map((customer) => {
                const type = ORGANIZATION_TYPES.find((value) => value === customer.type);
                return (
                  <tr key={customer.id}>
                    <th scope="row">{customer.name}</th>
                    <td>{type !== undefined ? t(`organizationType.${type}`) : customer.type}</td>
                    <td>
                      {customer.country !== null
                        ? countryName(customer.country, i18n.language)
                        : t("details.none")}
                    </td>
                    <td className="text-end">
                      <Dropdown align="end">
                        <Dropdown.Toggle
                          variant="outline-secondary"
                          size="sm"
                          disabled={busy}
                          aria-label={t("actions.for", { name: customer.name })}
                        >
                          {t("column.actions")}
                        </Dropdown.Toggle>
                        <Dropdown.Menu>
                          <Dropdown.Item
                            onClick={() => {
                              props.onEdit(customer);
                            }}
                          >
                            {t("action.edit")}
                          </Dropdown.Item>
                          <Dropdown.Divider />
                          <Dropdown.Item
                            className="text-danger"
                            onClick={() => {
                              props.onRemove("releaseCustomer", customer);
                            }}
                          >
                            {t("action.release")}
                          </Dropdown.Item>
                          <Dropdown.Item
                            className="text-danger"
                            onClick={() => {
                              props.onRemove("deleteCustomer", customer);
                            }}
                          >
                            {t("action.delete")}
                          </Dropdown.Item>
                        </Dropdown.Menu>
                      </Dropdown>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </Table>
          <Pager
            listing={{
              page,
              perPage: PER_PAGE,
              total: listing.total,
              shown: listing.customers.length,
            }}
            label={t("pagination.customers")}
            onPage={setPage}
          />
        </>
      )}
    </section>
  );
}
