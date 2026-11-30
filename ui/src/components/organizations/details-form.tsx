// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useId, useState, type SubmitEvent } from "react";
import Alert from "react-bootstrap/Alert";
import Button from "react-bootstrap/Button";
import Col from "react-bootstrap/Col";
import Form from "react-bootstrap/Form";
import Modal from "react-bootstrap/Modal";
import Row from "react-bootstrap/Row";
import { useTranslation } from "react-i18next";
import {
  COUNTRY_PATTERN,
  EMAIL_PROPAGATIONS,
  LANGUAGES,
  isValidDetail,
  maxLength,
  type DetailField,
  type Details,
  type EmailPropagation,
  type Language,
  type OrganizationType,
} from "../../api/organization";
import { languageName } from "./names";

/** The settings of an organization, which are not personal data. */
export interface DetailsSettings {
  readonly type: OrganizationType;
  readonly country: string;
  /** The language, or null when Gandi does not give it (update only). */
  readonly language: Language | null;
  readonly reseller: boolean;
  readonly emailPropagation: EmailPropagation;
}

/** What the user changed: every value on creation, the changed ones on update. */
export interface DetailsFormResult {
  readonly type?: OrganizationType;
  readonly country?: string;
  readonly language?: Language;
  readonly reseller?: boolean;
  readonly emailPropagation?: EmailPropagation;
  readonly details: Details;
}

export interface DetailsFormProps {
  readonly title: string;
  readonly mode: "create" | "update";
  /** The details the user may type, in display order. */
  readonly fields: readonly DetailField[];
  readonly required: readonly DetailField[];
  /** The settings shown: the allowed types (none to hide), and the other controls. */
  readonly types: readonly OrganizationType[];
  readonly show: {
    readonly country: boolean;
    readonly language: boolean;
    readonly reseller: boolean;
    readonly emailPropagation: boolean;
  };
  readonly initial: DetailsSettings;
  /** The current details, prefilled on update. */
  readonly initialDetails: Details;
  readonly busy: boolean;
  readonly onSubmit: (result: DetailsFormResult) => void;
  readonly onCancel: () => void;
}

/** Dialog to type the details of an organization or a customer, with its settings. */
export function DetailsForm(props: DetailsFormProps) {
  const { title, mode, fields, required, types, show, initial, initialDetails, busy } = props;
  const { t, i18n } = useTranslation();
  const id = useId();
  const [settings, setSettings] = useState<DetailsSettings>(initial);
  const [values, setValues] = useState<Details>(initialDetails);
  const [checked, setChecked] = useState(false);

  const country = settings.country.trim().toUpperCase();
  const changed = (field: DetailField) =>
    (values[field] ?? "").trim() !== (initialDetails[field] ?? "").trim();
  const typed = fields.filter((field) =>
    mode === "create" ? (values[field] ?? "").trim() !== "" : changed(field),
  );
  const invalid = new Set(
    fields.filter(
      (field) =>
        (typed.includes(field) || (mode === "create" && required.includes(field))) &&
        !isValidDetail(field, values[field] ?? "", country),
    ),
  );
  /** A country is required on creation; on update, only when the user changes it. */
  const countryInvalid =
    show.country &&
    (mode === "create" || country !== initial.country) &&
    !COUNTRY_PATTERN.test(country);
  /** An unknown language stays unset until the user picks one, English included. */
  const language =
    show.language && settings.language !== initial.language
      ? (settings.language ?? undefined)
      : undefined;
  const settingsChanged =
    (show.country && country !== initial.country) ||
    language !== undefined ||
    (show.reseller && settings.reseller !== initial.reseller);
  const nothing = mode === "update" && typed.length === 0 && !settingsChanged;
  const propagationInvalid =
    show.emailPropagation && settings.emailPropagation !== "never" && !typed.includes("email");

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    setChecked(true);
    if (invalid.size > 0 || countryInvalid || nothing || propagationInvalid) return;
    const details = Object.fromEntries(
      typed.map((field) => [field, (values[field] ?? "").trim()]),
    ) as Details;
    if (mode === "create") {
      props.onSubmit({
        type: settings.type,
        country,
        language: settings.language ?? "en",
        reseller: settings.reseller,
        details,
      });
      return;
    }
    props.onSubmit({
      ...(show.country && country !== initial.country && { country }),
      ...(language !== undefined && { language }),
      ...(show.reseller && settings.reseller !== initial.reseller && { reseller: true }),
      ...(show.emailPropagation &&
        settings.emailPropagation !== "never" && {
          emailPropagation: settings.emailPropagation,
        }),
      details,
    });
  }

  const help = (field: DetailField) =>
    field === "phone" || field === "fax"
      ? t("detail.phone.help")
      : field === "state"
        ? t("detail.state.help")
        : null;

  return (
    <Modal show onHide={props.onCancel} aria-labelledby={`${id}-title`} centered size="lg">
      <Form noValidate onSubmit={submit}>
        <Modal.Header closeButton closeLabel={t("action.close")}>
          <Modal.Title id={`${id}-title`}>{title}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <p className="text-body-secondary">{t("organizations.detailsPrivate")}</p>
          {checked && nothing && (
            <Alert variant="danger">{t("organizations.nothingChanged")}</Alert>
          )}
          <Row className="g-3 mb-3">
            {types.length > 0 && (
              <Col xs={12} md={6}>
                <Form.Group controlId={`${id}-type`}>
                  <Form.Label>{t("field.organizationType")}</Form.Label>
                  <Form.Select
                    value={settings.type}
                    onChange={(event) => {
                      setSettings({ ...settings, type: event.target.value as OrganizationType });
                    }}
                  >
                    {types.map((type) => (
                      <option key={type} value={type}>
                        {t(`organizationType.${type}`)}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>
              </Col>
            )}
            {show.country && (
              <Col xs={12} md={6}>
                <Form.Group controlId={`${id}-country`}>
                  <Form.Label>{t("field.country")}</Form.Label>
                  <Form.Control
                    value={settings.country}
                    maxLength={2}
                    required={mode === "create"}
                    autoComplete="country"
                    isInvalid={checked && countryInvalid}
                    aria-describedby={`${id}-country-help`}
                    onChange={(event) => {
                      setSettings({ ...settings, country: event.target.value.toUpperCase() });
                    }}
                  />
                  <Form.Text id={`${id}-country-help`}>{t("field.country.help")}</Form.Text>
                  <Form.Control.Feedback type="invalid">
                    {t("field.country.invalid")}
                  </Form.Control.Feedback>
                </Form.Group>
              </Col>
            )}
            {show.language && (
              <Col xs={12} md={6}>
                <Form.Group controlId={`${id}-language`}>
                  <Form.Label>{t("field.organizationLanguage")}</Form.Label>
                  <Form.Select
                    value={settings.language ?? ""}
                    onChange={(event) => {
                      const value = event.target.value;
                      setSettings({
                        ...settings,
                        language: value === "" ? null : (value as Language),
                      });
                    }}
                  >
                    {initial.language === null && (
                      <option value="">{t("field.organizationLanguage.unset")}</option>
                    )}
                    {LANGUAGES.map((language) => (
                      <option key={language} value={language}>
                        {languageName(language, i18n.language)}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>
              </Col>
            )}
            {show.reseller && (
              <Col xs={12} md={6} className="d-flex align-items-end">
                <Form.Check
                  id={`${id}-reseller`}
                  type="switch"
                  label={t("field.reseller")}
                  checked={settings.reseller}
                  disabled={mode === "update" && initial.reseller}
                  onChange={(event) => {
                    setSettings({ ...settings, reseller: event.target.checked });
                  }}
                />
              </Col>
            )}
          </Row>
          <Row className="g-3">
            {fields.map((field) => {
              const fieldHelp = help(field);
              return (
                <Col key={field} xs={12} md={6}>
                  <Form.Group controlId={`${id}-${field}`}>
                    <Form.Label>
                      {t(`detail.${field}`)}
                      {mode === "create" && required.includes(field) && (
                        <span className="text-body-secondary"> {t("field.required")}</span>
                      )}
                    </Form.Label>
                    <Form.Control
                      type={
                        field === "email"
                          ? "email"
                          : field === "phone" || field === "fax"
                            ? "tel"
                            : "text"
                      }
                      value={values[field] ?? ""}
                      maxLength={maxLength(field)}
                      required={mode === "create" && required.includes(field)}
                      isInvalid={checked && invalid.has(field)}
                      aria-describedby={fieldHelp !== null ? `${id}-${field}-help` : undefined}
                      onChange={(event) => {
                        setValues({ ...values, [field]: event.target.value });
                      }}
                    />
                    {fieldHelp !== null && (
                      <Form.Text id={`${id}-${field}-help`}>{fieldHelp}</Form.Text>
                    )}
                    <Form.Control.Feedback type="invalid">
                      {t("detail.invalid")}
                    </Form.Control.Feedback>
                  </Form.Group>
                </Col>
              );
            })}
          </Row>
          {show.emailPropagation && (
            <Form.Group controlId={`${id}-propagation`} className="mt-3">
              <Form.Label>{t("field.emailPropagation")}</Form.Label>
              <Form.Select
                value={settings.emailPropagation}
                isInvalid={checked && propagationInvalid}
                onChange={(event) => {
                  setSettings({
                    ...settings,
                    emailPropagation: event.target.value as EmailPropagation,
                  });
                }}
              >
                {EMAIL_PROPAGATIONS.map((value) => (
                  <option key={value} value={value}>
                    {t(`emailPropagation.${value}`)}
                  </option>
                ))}
              </Form.Select>
              <Form.Control.Feedback type="invalid">
                {t("field.emailPropagation.invalid")}
              </Form.Control.Feedback>
            </Form.Group>
          )}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={props.onCancel} disabled={busy}>
            {t("action.cancel")}
          </Button>
          <Button type="submit" variant="primary" disabled={busy}>
            {busy ? t("feedback.saving") : t("action.save")}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
