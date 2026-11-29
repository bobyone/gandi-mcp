// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useId, useState } from "react";
import Form from "react-bootstrap/Form";
import { useTranslation } from "react-i18next";
import { MAX_PASSWORD, isMailboxPassword } from "../../api/mail";

export interface PasswordFieldsProps {
  /** Show the errors once the form was submitted. */
  readonly validated: boolean;
  /** The password when it is valid and confirmed, else null. */
  readonly onChange: (password: string | null) => void;
}

/** A mailbox password and its confirmation; never shown again nor kept by the App. */
export function PasswordFields({ validated, onChange }: PasswordFieldsProps) {
  const { t } = useTranslation();
  const id = useId();
  const [password, setPassword] = useState("");
  const [again, setAgain] = useState("");
  const valid = isMailboxPassword(password);
  const same = password === again;

  function update(nextPassword: string, nextAgain: string) {
    setPassword(nextPassword);
    setAgain(nextAgain);
    onChange(isMailboxPassword(nextPassword) && nextPassword === nextAgain ? nextPassword : null);
  }

  return (
    <>
      <Form.Group controlId={`${id}-password`} className="mb-3">
        <Form.Label>{t("field.mailboxPassword")}</Form.Label>
        <Form.Control
          type="password"
          value={password}
          required
          autoComplete="new-password"
          maxLength={MAX_PASSWORD}
          isInvalid={validated && !valid}
          aria-describedby={`${id}-password-help`}
          onChange={(event) => {
            update(event.target.value, again);
          }}
        />
        <Form.Text id={`${id}-password-help`}>{t("field.mailboxPassword.help")}</Form.Text>
        <Form.Control.Feedback type="invalid">{t("validation.password")}</Form.Control.Feedback>
      </Form.Group>
      <Form.Group controlId={`${id}-again`} className="mb-3">
        <Form.Label>{t("field.passwordAgain")}</Form.Label>
        <Form.Control
          type="password"
          value={again}
          required
          autoComplete="new-password"
          maxLength={MAX_PASSWORD}
          isInvalid={validated && !same}
          onChange={(event) => {
            update(password, event.target.value);
          }}
        />
        <Form.Control.Feedback type="invalid">
          {t("validation.passwordAgain")}
        </Form.Control.Feedback>
      </Form.Group>
    </>
  );
}
