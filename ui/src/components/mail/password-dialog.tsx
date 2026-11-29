// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useId, useState, type SubmitEvent } from "react";
import Button from "react-bootstrap/Button";
import Form from "react-bootstrap/Form";
import Modal from "react-bootstrap/Modal";
import { useTranslation } from "react-i18next";
import { PasswordFields } from "./password-fields";

export interface PasswordDialogProps {
  readonly address: string;
  readonly busy: boolean;
  readonly onSubmit: (password: string) => void;
  readonly onCancel: () => void;
}

/** Dialog changing the password of a mailbox. */
export function PasswordDialog({ address, busy, onSubmit, onCancel }: PasswordDialogProps) {
  const { t } = useTranslation();
  const id = useId();
  const [password, setPassword] = useState<string | null>(null);
  const [validated, setValidated] = useState(false);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    setValidated(true);
    if (password !== null) onSubmit(password);
  }

  return (
    <Modal show onHide={onCancel} aria-labelledby={`${id}-title`} centered>
      <Form noValidate onSubmit={submit}>
        <Modal.Header closeButton closeLabel={t("action.close")}>
          <Modal.Title id={`${id}-title`} className="text-break">
            {t("dialog.password.title", { address })}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <PasswordFields validated={validated} onChange={setPassword} />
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
