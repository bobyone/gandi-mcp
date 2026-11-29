// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useId, useState, type SubmitEvent } from "react";
import Button from "react-bootstrap/Button";
import Col from "react-bootstrap/Col";
import Form from "react-bootstrap/Form";
import Modal from "react-bootstrap/Modal";
import Row from "react-bootstrap/Row";
import { useTranslation } from "react-i18next";
import {
  MAX_MESSAGE,
  MONTHS,
  fromLocalInput,
  parseAliases,
  toLocalInput,
  type Mailbox,
  type MailboxEdit,
  type Months,
} from "../../api/mail";

export interface MailboxEditDialogProps {
  /** The mailbox read with its aliases and responder message. */
  readonly mailbox: Mailbox;
  readonly busy: boolean;
  /** Called with the changed parts only; an empty edit closes the dialog. */
  readonly onSubmit: (edit: MailboxEdit) => void;
  readonly onCancel: () => void;
}

function sameList(left: readonly string[], right: readonly string[]): boolean {
  const sorted = (items: readonly string[]) => [...items].sort().join("\n");
  return sorted(left) === sorted(right);
}

/** Dialog changing the aliases, responder and automatic renewal of a mailbox. */
export function MailboxEditDialog({ mailbox, busy, onSubmit, onCancel }: MailboxEditDialogProps) {
  const { t } = useTranslation();
  const id = useId();
  const original = mailbox.responder;
  const [aliases, setAliases] = useState((mailbox.aliases ?? []).join("\n"));
  const [responderOn, setResponderOn] = useState(original?.active ?? false);
  const [message, setMessage] = useState(original?.message ?? "");
  const [startsAt, setStartsAt] = useState(toLocalInput(original?.startsAt ?? null));
  const [endsAt, setEndsAt] = useState(toLocalInput(original?.endsAt ?? null));
  const [autorenewOn, setAutorenewOn] = useState(mailbox.autorenew ?? false);
  const [months, setMonths] = useState<Months | null>(null);
  const [validated, setValidated] = useState(false);

  const parsedAliases = parseAliases(aliases);
  const start = fromLocalInput(startsAt);
  const end = fromLocalInput(endsAt);
  const datesValid =
    start !== undefined && end !== undefined && (start === null || end === null || start < end);
  const messageValid = !responderOn || (message.trim() !== "" && message.length <= MAX_MESSAGE);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    setValidated(true);
    if (parsedAliases === null || !messageValid || start === undefined || end === undefined) {
      return;
    }
    if (!datesValid) return;
    const responderChanged =
      responderOn !== (original?.active ?? false) ||
      (responderOn &&
        (message !== (original?.message ?? "") ||
          startsAt !== toLocalInput(original?.startsAt ?? null) ||
          endsAt !== toLocalInput(original?.endsAt ?? null)));
    const autorenewChanged = autorenewOn !== (mailbox.autorenew ?? false) || months !== null;
    onSubmit({
      ...(!sameList(parsedAliases, mailbox.aliases ?? []) && { aliases: parsedAliases }),
      ...(responderChanged && {
        responder: {
          activated: responderOn,
          message: responderOn ? message : "",
          startsAt: responderOn ? start : null,
          endsAt: responderOn ? end : null,
        },
      }),
      ...(autorenewChanged && {
        autorenew: { activated: autorenewOn, durationMonths: months ?? 12 },
      }),
    });
  }

  return (
    <Modal show onHide={onCancel} aria-labelledby={`${id}-title`} centered size="lg">
      <Form noValidate onSubmit={submit}>
        <Modal.Header closeButton closeLabel={t("action.close")}>
          <Modal.Title id={`${id}-title`} className="text-break">
            {t("dialog.editMailbox.title", { address: mailbox.address })}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form.Group controlId={`${id}-aliases`} className="mb-4">
            <Form.Label>{t("field.aliases")}</Form.Label>
            <Form.Control
              as="textarea"
              rows={3}
              value={aliases}
              autoFocus
              spellCheck={false}
              isInvalid={validated && parsedAliases === null}
              aria-describedby={`${id}-aliases-help`}
              onChange={(event) => {
                setAliases(event.target.value);
              }}
            />
            <Form.Text id={`${id}-aliases-help`}>{t("field.aliases.help")}</Form.Text>
            <Form.Control.Feedback type="invalid">{t("validation.aliases")}</Form.Control.Feedback>
          </Form.Group>
          <fieldset className="mb-4">
            <legend className="h6">{t("field.responder")}</legend>
            <Form.Check
              type="switch"
              id={`${id}-responder`}
              className="mb-2"
              label={t("field.responderOn")}
              checked={responderOn}
              onChange={(event) => {
                setResponderOn(event.target.checked);
              }}
            />
            {responderOn && (
              <>
                <Form.Group controlId={`${id}-message`} className="mb-2">
                  <Form.Label>{t("field.responderMessage")}</Form.Label>
                  <Form.Control
                    as="textarea"
                    rows={4}
                    value={message}
                    required
                    maxLength={MAX_MESSAGE}
                    isInvalid={validated && !messageValid}
                    onChange={(event) => {
                      setMessage(event.target.value);
                    }}
                  />
                  <Form.Control.Feedback type="invalid">
                    {t("validation.responderMessage")}
                  </Form.Control.Feedback>
                </Form.Group>
                <Row className="g-2">
                  <Col xs={12} md={6}>
                    <Form.Group controlId={`${id}-starts`}>
                      <Form.Label>{t("field.startsAt")}</Form.Label>
                      <Form.Control
                        type="datetime-local"
                        value={startsAt}
                        isInvalid={validated && !datesValid}
                        onChange={(event) => {
                          setStartsAt(event.target.value);
                        }}
                      />
                    </Form.Group>
                  </Col>
                  <Col xs={12} md={6}>
                    <Form.Group controlId={`${id}-ends`}>
                      <Form.Label>{t("field.endsAt")}</Form.Label>
                      <Form.Control
                        type="datetime-local"
                        value={endsAt}
                        isInvalid={validated && !datesValid}
                        aria-describedby={`${id}-dates-help`}
                        onChange={(event) => {
                          setEndsAt(event.target.value);
                        }}
                      />
                      <Form.Control.Feedback type="invalid">
                        {t("validation.responderDates")}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                </Row>
                <Form.Text id={`${id}-dates-help`}>{t("field.responderDates.help")}</Form.Text>
              </>
            )}
          </fieldset>
          <fieldset>
            <legend className="h6">{t("column.autorenew")}</legend>
            <Form.Check
              type="switch"
              id={`${id}-autorenew`}
              className="mb-2"
              label={t("field.autorenewOn")}
              checked={autorenewOn}
              onChange={(event) => {
                setAutorenewOn(event.target.checked);
              }}
            />
            {autorenewOn && (
              <Form.Group controlId={`${id}-months`}>
                <Form.Label>{t("field.renewalPeriod")}</Form.Label>
                <Form.Select
                  value={months ?? 12}
                  aria-describedby={`${id}-months-help`}
                  onChange={(event) => {
                    setMonths(Number(event.target.value) === 1 ? 1 : 12);
                  }}
                >
                  {MONTHS.map((item) => (
                    <option key={item} value={item}>
                      {t("duration.months", { count: item })}
                    </option>
                  ))}
                </Form.Select>
                <Form.Text id={`${id}-months-help`}>{t("field.renewalPeriod.help")}</Form.Text>
              </Form.Group>
            )}
          </fieldset>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={onCancel} disabled={busy}>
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
