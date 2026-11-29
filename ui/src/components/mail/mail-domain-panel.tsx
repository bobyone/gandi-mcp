// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useId, useState, type SubmitEvent } from "react";
import Badge from "react-bootstrap/Badge";
import Button from "react-bootstrap/Button";
import Col from "react-bootstrap/Col";
import Form from "react-bootstrap/Form";
import Row from "react-bootstrap/Row";
import { useTranslation } from "react-i18next";
import type { DnsValidation, MailDomain } from "../../api/mail";

const SETTING_VALUES = ["active", "inactive"] as const;
const RECORDS = ["mx", "spf", "dkim", "txt"] as const;

export interface MailDomainPanelProps {
  readonly domain: MailDomain;
  readonly readOnly: boolean;
  readonly busy: boolean;
  readonly onValidateDns: () => void;
  readonly onSettings: (settings: { antispam: string; dkim: string }) => void;
}

function DnsState({ validation }: { validation: DnsValidation }) {
  const { t } = useTranslation();
  return (
    <ul className="list-inline mb-2">
      {RECORDS.map((record) => {
        const state = validation[record];
        return (
          <li key={record} className="list-inline-item">
            {record.toUpperCase()}{" "}
            <Badge bg={state === true ? "success" : state === false ? "danger" : "secondary"}>
              {state === true
                ? t("status.recordFound")
                : state === false
                  ? t("status.recordMissing")
                  : t("details.none")}
            </Badge>
          </li>
        );
      })}
    </ul>
  );
}

/** The mail offer of the domain, its DNS validation (current) or mail settings (legacy). */
export function MailDomainPanel({
  domain,
  readOnly,
  busy,
  onValidateDns,
  onSettings,
}: MailDomainPanelProps) {
  const { t } = useTranslation();
  const id = useId();
  const [antispam, setAntispam] = useState(domain.settings?.antispam ?? "");
  const [dkim, setDkim] = useState(domain.settings?.dkim ?? "");
  const ready =
    (SETTING_VALUES as readonly string[]).includes(antispam) &&
    (SETTING_VALUES as readonly string[]).includes(dkim);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (ready) onSettings({ antispam, dkim });
  }

  const select = (label: string, value: string, change: (next: string) => void, key: string) => (
    <Col xs={12} md={4}>
      <Form.Group controlId={`${id}-${key}`}>
        <Form.Label>{label}</Form.Label>
        <Form.Select
          value={value}
          disabled={readOnly}
          onChange={(event) => {
            change(event.target.value);
          }}
        >
          {!(SETTING_VALUES as readonly string[]).includes(value) && (
            <option value={value}>
              {value === "mixed" ? t("value.mixed") : t("details.none")}
            </option>
          )}
          {SETTING_VALUES.map((item) => (
            <option key={item} value={item}>
              {item === "active" ? t("value.on") : t("value.off")}
            </option>
          ))}
        </Form.Select>
      </Form.Group>
    </Col>
  );

  return (
    <section className="mb-3" aria-labelledby={`${id}-title`}>
      <h2 id={`${id}-title`} className="h5">
        {t("mail.domainTitle", { domain: domain.name })}{" "}
        <Badge bg={domain.offer === "legacy" ? "warning" : "info"} text="dark">
          {domain.offer === "legacy" ? t("mail.offerLegacy") : t("mail.offerCurrent")}
        </Badge>
      </h2>
      {domain.offer === "current" ? (
        <>
          <h3 className="h6">{t("mail.dnsValidation")}</h3>
          {domain.dnsValidation !== null && <DnsState validation={domain.dnsValidation} />}
          {!readOnly && (
            <Button variant="outline-primary" size="sm" disabled={busy} onClick={onValidateDns}>
              {t("action.validateDns")}
            </Button>
          )}
        </>
      ) : (
        <Form noValidate onSubmit={submit}>
          <h3 className="h6">{t("mail.settings")}</h3>
          <Row className="g-2 align-items-end">
            {select(t("field.antispam"), antispam, setAntispam, "antispam")}
            {select(t("field.dkim"), dkim, setDkim, "dkim")}
            {!readOnly && (
              <Col xs={12} md={4}>
                <Button type="submit" variant="outline-primary" disabled={busy || !ready}>
                  {t("action.save")}
                </Button>
              </Col>
            )}
          </Row>
        </Form>
      )}
    </section>
  );
}
