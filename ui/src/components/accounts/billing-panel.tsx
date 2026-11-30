// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { Fragment, useEffect, useId, useState } from "react";
import Alert from "react-bootstrap/Alert";
import Button from "react-bootstrap/Button";
import Modal from "react-bootstrap/Modal";
import Spinner from "react-bootstrap/Spinner";
import { useTranslation } from "react-i18next";
import type { Account } from "../../api/account";
import { BillingError, type BillingSummary } from "../../api/billing";
import type { BillingApi } from "../../api/billing-api";
import { formatPrice } from "../domains/format";

export interface BillingPanelProps {
  readonly billing: BillingApi;
  readonly account: Account;
  readonly busy: boolean;
  /** Renew the token of the account; the screen asks for the confirmation. */
  readonly onRenewToken: () => void;
  readonly onClose: () => void;
}

/** The "Billing" panel of an account: its billing summary, and the token renewal. */
export function BillingPanel({ billing, account, busy, onRenewToken, onClose }: BillingPanelProps) {
  const { t, i18n } = useTranslation();
  const id = useId();
  const [summary, setSummary] = useState<BillingSummary | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    billing.summary(account.name).then(
      (found) => {
        if (active) setSummary(found);
      },
      (failure: unknown) => {
        if (!active) return;
        setError(
          failure instanceof BillingError && failure.message
            ? failure.message
            : t("feedback.failed"),
        );
      },
    );
    return () => {
      active = false;
    };
  }, [billing, account.name, t]);

  const currency = summary?.prepaid?.currency ?? null;
  const money = (value: number | null | undefined) => {
    if (value === null || value === undefined) return t("details.none");
    const formatted = currency !== null ? formatPrice(value, currency, i18n.language) : null;
    return formatted ?? new Intl.NumberFormat(i18n.language).format(value);
  };
  const rows: [string, string][] =
    summary === null
      ? []
      : [
          [t("billing.annualBalance"), money(summary.annualBalance)],
          [t("billing.outstandingAmount"), money(summary.outstandingAmount)],
          ...(summary.prepaid !== null
            ? ([
                [t("billing.prepaidAccount"), money(summary.prepaid.amount)],
                [t("billing.warningThreshold"), money(summary.prepaid.warningThreshold)],
              ] as [string, string][])
            : []),
        ];

  return (
    <Modal show onHide={onClose} aria-labelledby={`${id}-title`} centered>
      <Modal.Header closeButton closeLabel={t("action.close")}>
        <Modal.Title id={`${id}-title`}>
          {t("dialog.billing.title", { name: account.name })}
        </Modal.Title>
      </Modal.Header>
      <Modal.Body>
        {error !== "" ? (
          <Alert variant="danger">{error}</Alert>
        ) : summary === null ? (
          <div role="status">
            <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
            {t("billing.loading")}
          </div>
        ) : (
          <dl className="row mb-0">
            {rows.map(([label, value]) => (
              <Fragment key={label}>
                <dt className="col-sm-6">{label}</dt>
                <dd className="col-sm-6">{value}</dd>
              </Fragment>
            ))}
          </dl>
        )}
        {summary !== null && summary.prepaid === null && (
          <p className="text-body-secondary mb-0">{t("billing.noPrepaidAccount")}</p>
        )}
        <hr />
        <p className="text-body-secondary">{t("billing.renewTokenHelp")}</p>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={onClose} disabled={busy}>
          {t("action.close")}
        </Button>
        <Button variant="warning" onClick={onRenewToken} disabled={busy}>
          {t("action.renewToken")}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}
