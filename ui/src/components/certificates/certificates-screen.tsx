// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useCallback, useEffect, useId, useState } from "react";
import Alert from "react-bootstrap/Alert";
import Button from "react-bootstrap/Button";
import Col from "react-bootstrap/Col";
import Form from "react-bootstrap/Form";
import Row from "react-bootstrap/Row";
import Spinner from "react-bootstrap/Spinner";
import Table from "react-bootstrap/Table";
import { useTranslation } from "react-i18next";
import type { Account } from "../../api/account";
import type { AccountsApi } from "../../api/accounts-api";
import {
  CertificatesError,
  STATUSES,
  STEPS,
  type Certificate,
  type CertificatePage,
} from "../../api/certificate";
import type { CertificatesApi } from "../../api/certificates-api";
import { formatDate } from "../domains/format";
import { Pager } from "../pager";
import { CertificateDetails } from "./certificate-details";

export const PER_PAGE = 25;

export interface CertificatesScreenProps {
  readonly certificates: CertificatesApi;
  readonly accounts: AccountsApi;
}

function message(error: unknown): string {
  return error instanceof CertificatesError || error instanceof Error ? error.message : "";
}

/** The read-only "Certificates" screen: the SSL certificates of an account. */
export function CertificatesScreen({ certificates, accounts }: CertificatesScreenProps) {
  const { t, i18n } = useTranslation();
  const id = useId();
  const [accountList, setAccountList] = useState<Account[] | null>(null);
  const [account, setAccount] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<{ key: string; listing: CertificatePage | null } | null>(
    null,
  );
  const [selected, setSelected] = useState<Certificate | null>(null);
  const [error, setError] = useState("");

  const failed = useCallback(
    (reason: unknown) => {
      setError(message(reason) || t("feedback.failed"));
    },
    [t],
  );

  useEffect(() => {
    let active = true;
    accounts.list().then(
      (found) => {
        if (!active) return;
        setAccountList(found);
        setAccount((found.find((item) => item.isDefault) ?? found[0])?.name ?? "");
      },
      (reason: unknown) => {
        if (!active) return;
        setAccountList([]);
        failed(reason);
      },
    );
    return () => {
      active = false;
    };
  }, [accounts, failed]);

  const key = JSON.stringify([account, status, page]);
  useEffect(() => {
    if (account === "") return;
    let active = true;
    certificates.certificates(account, page, PER_PAGE, status).then(
      (listing) => {
        if (active) setResult({ key, listing });
      },
      (reason: unknown) => {
        if (!active) return;
        setResult({ key, listing: null });
        failed(reason);
      },
    );
    return () => {
      active = false;
    };
  }, [certificates, account, status, page, key, failed]);

  const none = t("details.none");
  const listing = result?.key === key ? result.listing : null;
  const statusLabel = (value: string | null) =>
    value !== null && STATUSES.includes(value) ? t(`certificateStatus.${value}`) : (value ?? none);
  const stepLabel = (item: Certificate) =>
    item.status === "pending" && item.step !== null && STEPS.includes(item.step)
      ? t(`certificateStep.${String(item.step)}`)
      : null;

  return (
    <main className="container-fluid py-3">
      <h1 className="h4 mb-3">{t("certificates.title")}</h1>
      <div aria-live="polite">
        {error !== "" && (
          <Alert
            variant="danger"
            dismissible
            closeLabel={t("action.close")}
            onClose={() => {
              setError("");
            }}
          >
            {error}
          </Alert>
        )}
      </div>
      {accountList === null ? (
        <div role="status" className="mb-3">
          <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
          {t("accounts.loading")}
        </div>
      ) : accountList.length === 0 ? (
        <p>{t("domains.noAccount")}</p>
      ) : (
        <>
          <Row className="g-2 align-items-end mb-3">
            <Col xs={12} md={4}>
              <Form.Group controlId={`${id}-account`}>
                <Form.Label>{t("field.account")}</Form.Label>
                <Form.Select
                  value={account}
                  onChange={(event) => {
                    setAccount(event.target.value);
                    setPage(1);
                    setSelected(null);
                  }}
                >
                  {accountList.map((item) => (
                    <option key={item.name} value={item.name}>
                      {item.name}
                    </option>
                  ))}
                </Form.Select>
              </Form.Group>
            </Col>
            <Col xs={12} md={4}>
              <Form.Group controlId={`${id}-status`}>
                <Form.Label>{t("field.certificateStatus")}</Form.Label>
                <Form.Select
                  value={status}
                  onChange={(event) => {
                    setStatus(event.target.value);
                    setPage(1);
                    setSelected(null);
                  }}
                >
                  <option value="">{t("certificates.allStatuses")}</option>
                  {STATUSES.map((item) => (
                    <option key={item} value={item}>
                      {t(`certificateStatus.${item}`)}
                    </option>
                  ))}
                </Form.Select>
              </Form.Group>
            </Col>
          </Row>
          <p className="text-body-secondary">{t("certificates.changesInConversation")}</p>
          {result?.key !== key ? (
            <div role="status" className="mb-3">
              <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
              {t("certificates.loading")}
            </div>
          ) : listing === null ? null : listing.certificates.length === 0 && page <= 1 ? (
            <p>{t("certificates.empty")}</p>
          ) : (
            <>
              {listing.total !== null && (
                <p className="text-body-secondary">
                  {t("certificates.count", { count: listing.total })}
                </p>
              )}
              <Table responsive hover className="align-middle">
                <thead>
                  <tr>
                    <th scope="col">{t("field.commonName")}</th>
                    <th scope="col">{t("field.certificatePackage")}</th>
                    <th scope="col">{t("field.certificateStatus")}</th>
                    <th scope="col">{t("column.expiry")}</th>
                    <th scope="col">{t("field.dcvMethod")}</th>
                    <th scope="col">
                      <span className="visually-hidden">{t("column.actions")}</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {listing.certificates.map((item) => {
                    const step = stepLabel(item);
                    return (
                      <tr key={item.id}>
                        <th scope="row" className="text-break">
                          {item.commonName}
                        </th>
                        <td>{item.packageName ?? none}</td>
                        <td>
                          {statusLabel(item.status)}
                          {step !== null && <div className="small text-body-secondary">{step}</div>}
                        </td>
                        <td>{formatDate(item.endsAt, i18n.language) ?? none}</td>
                        <td>{item.dcvMethod ?? none}</td>
                        <td className="text-end">
                          <Button
                            variant="outline-secondary"
                            size="sm"
                            aria-label={t("action.detailsFor", { name: item.commonName })}
                            onClick={() => {
                              setSelected(item);
                            }}
                          >
                            {t("action.details")}
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </Table>
              <Pager
                listing={{ ...listing, shown: listing.certificates.length }}
                label={t("pagination.certificates")}
                onPage={(next) => {
                  setPage(next);
                  setSelected(null);
                }}
              />
            </>
          )}
          {selected !== null && (
            <CertificateDetails
              key={selected.id}
              api={certificates}
              account={account}
              certificate={selected}
            />
          )}
        </>
      )}
    </main>
  );
}
