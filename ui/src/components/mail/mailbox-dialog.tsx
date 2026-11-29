// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useId, useState, type SubmitEvent } from "react";
import Button from "react-bootstrap/Button";
import Form from "react-bootstrap/Form";
import InputGroup from "react-bootstrap/InputGroup";
import Modal from "react-bootstrap/Modal";
import { useTranslation } from "react-i18next";
import {
  MAX_LOCAL_PART,
  MONTHS,
  isLocalPart,
  parseAliases,
  type MailboxDraft,
  type MailOffer,
  type Months,
} from "../../api/mail";
import { PasswordFields } from "./password-fields";

export interface MailboxDialogProps {
  readonly domain: string;
  readonly offer: MailOffer;
  /** The mailbox types of the slots the domain can use. */
  readonly types: readonly string[];
  readonly busy: boolean;
  readonly onSubmit: (draft: MailboxDraft) => void;
  readonly onCancel: () => void;
}

/** Dialog adding a mailbox in a free slot of its type. */
export function MailboxDialog(props: MailboxDialogProps) {
  const { domain, offer, types, busy, onCancel } = props;
  const { t } = useTranslation();
  const id = useId();
  const [localPart, setLocalPart] = useState("");
  const [mailboxType, setMailboxType] = useState(types[0] ?? "");
  const [months, setMonths] = useState<Months>(12);
  const [password, setPassword] = useState<string | null>(null);
  const [aliases, setAliases] = useState("");
  const [validated, setValidated] = useState(false);
  const parsedAliases = parseAliases(aliases);
  const validLocalPart = isLocalPart(localPart);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    setValidated(true);
    if (!validLocalPart || parsedAliases === null || password === null || mailboxType === "") {
      return;
    }
    props.onSubmit({
      localPart: localPart.trim(),
      mailboxType,
      password,
      aliases: parsedAliases,
      durationMonths: months,
    });
  }

  return (
    <Modal show onHide={onCancel} aria-labelledby={`${id}-title`} centered size="lg">
      <Form noValidate onSubmit={submit}>
        <Modal.Header closeButton closeLabel={t("action.close")}>
          <Modal.Title id={`${id}-title`} className="text-break">
            {t("dialog.addMailbox.title", { domain })}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form.Group controlId={`${id}-local`} className="mb-3">
            <Form.Label>{t("field.address")}</Form.Label>
            <InputGroup hasValidation>
              <Form.Control
                value={localPart}
                required
                autoFocus
                spellCheck={false}
                autoComplete="off"
                maxLength={MAX_LOCAL_PART}
                isInvalid={validated && !validLocalPart}
                onChange={(event) => {
                  setLocalPart(event.target.value);
                }}
              />
              <InputGroup.Text className="text-break">@{domain}</InputGroup.Text>
              <Form.Control.Feedback type="invalid">
                {t("validation.localPart")}
              </Form.Control.Feedback>
            </InputGroup>
          </Form.Group>
          <Form.Group controlId={`${id}-type`} className="mb-3">
            <Form.Label>{t("field.mailboxType")}</Form.Label>
            <Form.Select
              value={mailboxType}
              onChange={(event) => {
                setMailboxType(event.target.value);
              }}
            >
              {types.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </Form.Select>
          </Form.Group>
          {offer === "current" && (
            <Form.Group controlId={`${id}-months`} className="mb-3">
              <Form.Label>{t("field.slotPeriod")}</Form.Label>
              <Form.Select
                value={months}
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
              <Form.Text id={`${id}-months-help`}>{t("field.slotPeriod.help")}</Form.Text>
            </Form.Group>
          )}
          <PasswordFields validated={validated} onChange={setPassword} />
          <Form.Group controlId={`${id}-aliases`}>
            <Form.Label>{t("field.aliases")}</Form.Label>
            <Form.Control
              as="textarea"
              rows={3}
              value={aliases}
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
