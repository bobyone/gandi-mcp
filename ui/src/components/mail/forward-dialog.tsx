// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useId, useState, type SubmitEvent } from "react";
import Button from "react-bootstrap/Button";
import Form from "react-bootstrap/Form";
import InputGroup from "react-bootstrap/InputGroup";
import Modal from "react-bootstrap/Modal";
import { useTranslation } from "react-i18next";
import { MAX_LOCAL_PART, isLocalPart, parseDestinations, type MailForward } from "../../api/mail";

export interface ForwardDialogProps {
  readonly domain: string;
  /** The mail forward to edit; its source is fixed. Absent to add one. */
  readonly forward?: MailForward;
  readonly busy: boolean;
  /** `source` is the part before the @, empty when editing. */
  readonly onSubmit: (source: string, destinations: string[]) => void;
  readonly onCancel: () => void;
}

/** Dialog adding a mail forward, or replacing the destinations of one. */
export function ForwardDialog({ domain, forward, busy, onSubmit, onCancel }: ForwardDialogProps) {
  const { t } = useTranslation();
  const id = useId();
  const [source, setSource] = useState("");
  const [destinations, setDestinations] = useState(forward?.destinations.join("\n") ?? "");
  const [validated, setValidated] = useState(false);
  const parsed = parseDestinations(destinations);
  const validSource = forward !== undefined || isLocalPart(source);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    setValidated(true);
    if (!validSource || parsed === null) return;
    onSubmit(forward ? "" : source.trim(), parsed);
  }

  return (
    <Modal show onHide={onCancel} aria-labelledby={`${id}-title`} centered size="lg">
      <Form noValidate onSubmit={submit}>
        <Modal.Header closeButton closeLabel={t("action.close")}>
          <Modal.Title id={`${id}-title`} className="text-break">
            {forward
              ? t("dialog.editForward.title", { source: forward.source })
              : t("dialog.addForward.title", { domain })}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {forward === undefined && (
            <Form.Group controlId={`${id}-source`} className="mb-3">
              <Form.Label>{t("field.forwardSource")}</Form.Label>
              <InputGroup hasValidation>
                <Form.Control
                  value={source}
                  required
                  autoFocus
                  spellCheck={false}
                  autoComplete="off"
                  maxLength={MAX_LOCAL_PART}
                  isInvalid={validated && !validSource}
                  onChange={(event) => {
                    setSource(event.target.value);
                  }}
                />
                <InputGroup.Text className="text-break">@{domain}</InputGroup.Text>
                <Form.Control.Feedback type="invalid">
                  {t("validation.localPart")}
                </Form.Control.Feedback>
              </InputGroup>
            </Form.Group>
          )}
          <Form.Group controlId={`${id}-destinations`}>
            <Form.Label>{t("field.destinations")}</Form.Label>
            <Form.Control
              as="textarea"
              rows={4}
              value={destinations}
              required
              autoFocus={forward !== undefined}
              spellCheck={false}
              isInvalid={validated && parsed === null}
              aria-describedby={`${id}-destinations-help`}
              onChange={(event) => {
                setDestinations(event.target.value);
              }}
            />
            <Form.Text id={`${id}-destinations-help`}>{t("field.destinations.help")}</Form.Text>
            <Form.Control.Feedback type="invalid">
              {t("validation.destinations")}
            </Form.Control.Feedback>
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
