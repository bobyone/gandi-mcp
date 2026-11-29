// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useEffect, useState } from "react";
import Alert from "react-bootstrap/Alert";
import Card from "react-bootstrap/Card";
import Spinner from "react-bootstrap/Spinner";
import { useTranslation } from "react-i18next";
import { CertificatesError, type Certificate, type DcvParameters } from "../../api/certificate";
import type { CertificatesApi } from "../../api/certificates-api";
import { formatDate } from "../domains/format";

export interface CertificateDetailsProps {
  readonly api: CertificatesApi;
  readonly account: string;
  readonly certificate: Certificate;
}

type Validation =
  | { readonly kind: "loading" }
  | { readonly kind: "ready"; readonly parameters: DcvParameters }
  | { readonly kind: "failed"; readonly message: string };

/** Lines of Gandi text; the index keys them, since two lines may be equal. */
function Lines({ lines }: { lines: readonly string[] }) {
  return (
    <ul className="font-monospace small text-break">
      {lines.map((line, index) => (
        <li key={index}>{line}</li>
      ))}
    </ul>
  );
}

/**
 * The names to prove and what to publish: the DNS records, or what Gandi says for
 * another method. Gandi documents no field for the other methods: without any, the
 * user is sent to the conversation rather than told that nothing is needed.
 */
function ValidationSteps({ parameters }: { parameters: DcvParameters }) {
  const { t } = useTranslation();
  const { method, names, records, messages } = parameters;
  return (
    <>
      {names.length > 0 && (
        <p className="text-break">
          {t("certificates.validationNames", { names: names.join(", ") })}
        </p>
      )}
      {records.length > 0 ? (
        <>
          <p>{t("certificates.validationHelp")}</p>
          <Lines lines={records} />
        </>
      ) : messages.length > 0 ? (
        <Lines lines={messages} />
      ) : method !== null && method !== "dns" ? (
        <p>{t("certificates.validationInConversation", { method })}</p>
      ) : (
        <p>{t("certificates.validationNothing")}</p>
      )}
    </>
  );
}

/** The dates and flags of a certificate, and what to publish while it is pending. */
export function CertificateDetails({ api, account, certificate }: CertificateDetailsProps) {
  const { t, i18n } = useTranslation();
  const pending = certificate.status === "pending";
  const [validation, setValidation] = useState<Validation>({ kind: "loading" });
  const none = t("details.none");
  const yesNo = (value: boolean | null) =>
    value === null ? none : value ? t("value.yes") : t("value.no");

  useEffect(() => {
    if (!pending) return;
    let active = true;
    api.dcvParameters(account, certificate.id).then(
      (parameters) => {
        if (active) setValidation({ kind: "ready", parameters });
      },
      (error: unknown) => {
        if (!active) return;
        const message = error instanceof CertificatesError ? error.message : "";
        setValidation({ kind: "failed", message });
      },
    );
    return () => {
      active = false;
    };
  }, [api, account, certificate.id, pending]);

  return (
    <Card className="mt-3" aria-labelledby="certificate-details-title">
      <Card.Body>
        <Card.Title as="h2" id="certificate-details-title" className="h5 text-break">
          {t("certificates.detailsTitle", { name: certificate.commonName })}
        </Card.Title>
        <dl className="row mb-0">
          <dt className="col-sm-4">{t("field.alternativeNames")}</dt>
          <dd className="col-sm-8 text-break">
            {certificate.alternativeNames.length > 0
              ? certificate.alternativeNames.join(", ")
              : none}
          </dd>
          <dt className="col-sm-4">{t("certificates.startsAt")}</dt>
          <dd className="col-sm-8">{formatDate(certificate.startsAt, i18n.language) ?? none}</dd>
          <dt className="col-sm-4">{t("column.expiry")}</dt>
          <dd className="col-sm-8">{formatDate(certificate.endsAt, i18n.language) ?? none}</dd>
          <dt className="col-sm-4">{t("certificates.renewable")}</dt>
          <dd className="col-sm-8">{yesNo(certificate.renewable)}</dd>
          <dt className="col-sm-4">{t("certificates.reissuable")}</dt>
          <dd className="col-sm-8">{yesNo(certificate.reissuable)}</dd>
        </dl>
        {pending && (
          <section className="mt-3" aria-labelledby="certificate-validation-title">
            <h3 id="certificate-validation-title" className="h6">
              {t("certificates.validation")}
            </h3>
            {validation.kind === "loading" ? (
              <div role="status">
                <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
                {t("certificates.validationLoading")}
              </div>
            ) : validation.kind === "failed" ? (
              <Alert variant="danger">{validation.message || t("feedback.failed")}</Alert>
            ) : (
              <ValidationSteps parameters={validation.parameters} />
            )}
          </section>
        )}
      </Card.Body>
    </Card>
  );
}
