// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useCallback, useEffect, useId, useState, type SubmitEvent } from "react";
import Badge from "react-bootstrap/Badge";
import Button from "react-bootstrap/Button";
import Col from "react-bootstrap/Col";
import Form from "react-bootstrap/Form";
import Row from "react-bootstrap/Row";
import Spinner from "react-bootstrap/Spinner";
import { useTranslation } from "react-i18next";
import type { Account } from "../../api/account";
import type { AccountsApi } from "../../api/accounts-api";
import {
  MailError,
  type MailDomain,
  type MailForward,
  type Mailbox,
  type MailboxEdit,
  type MailboxSlot,
  type Page,
} from "../../api/mail";
import type { MailApi } from "../../api/mail-api";
import type { PendingConfirmation } from "../../api/pending-confirmation";
import { ConfirmDialog } from "../confirm-dialog";
import { FeedbackArea, type Feedback } from "../feedback-area";
import { ForwardDialog } from "./forward-dialog";
import { ForwardsPanel } from "./forwards-panel";
import { MailDomainPanel } from "./mail-domain-panel";
import { MailboxDialog } from "./mailbox-dialog";
import { MailboxEditDialog } from "./mailbox-edit-dialog";
import { MailboxTable } from "./mailbox-table";
import { PasswordDialog } from "./password-dialog";
import { Pager } from "../pager";
import { SlotsPanel } from "./slots-panel";

export const PER_PAGE = 25;
/** The choice of a domain typed by the user (legacy offer, not listed by Gandi). */
export const OTHER_DOMAIN = "";
const DOMAIN_NAME = /^[^\s.]+(\.[^\s.]+)+$/u;

/** A change sent to the server; called again with the confirmation identifier. */
type Change = (confirmationId?: string) => Promise<PendingConfirmation | null>;

interface Pending {
  readonly change: Change;
  readonly success: string;
  readonly confirmationId: string;
}

type Dialog =
  | { readonly kind: "add" }
  | { readonly kind: "edit"; readonly mailbox: Mailbox }
  | { readonly kind: "password"; readonly mailbox: Mailbox }
  | { readonly kind: "purge"; readonly mailbox: Mailbox }
  | { readonly kind: "delete"; readonly mailbox: Mailbox }
  | { readonly kind: "addForward" }
  | { readonly kind: "editForward"; readonly forward: MailForward }
  | { readonly kind: "deleteForward"; readonly forward: MailForward }
  | { readonly kind: "refund"; readonly slot: MailboxSlot };

interface Loaded<T> {
  readonly key: string;
  readonly value: T | null;
}

export interface MailScreenProps {
  readonly mail: MailApi;
  readonly accounts: AccountsApi;
}

function message(error: unknown): string {
  return (error instanceof MailError || error instanceof Error) && error.message
    ? error.message
    : "";
}

/** Read a value for a key; a newer key makes an older answer ignored. */
function useLoad<T>(
  key: string | null,
  load: () => Promise<T>,
  failed: (error: unknown) => void,
): Loaded<T> | null {
  const [loaded, setLoaded] = useState<Loaded<T> | null>(null);
  useEffect(() => {
    if (key === null) return;
    let active = true;
    load().then(
      (value) => {
        if (active) setLoaded({ key, value });
      },
      (error: unknown) => {
        if (!active) return;
        setLoaded({ key, value: null });
        failed(error);
      },
    );
    return () => {
      active = false;
    };
    // `load` reads only what the key holds.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, failed]);
  return loaded;
}

/** The "Mailboxes" screen: mailboxes, mail forwards and slots of a mail domain. */
export function MailScreen({ mail, accounts }: MailScreenProps) {
  const { t, i18n } = useTranslation();
  const id = useId();
  const [accountList, setAccountList] = useState<Account[] | null>(null);
  const [account, setAccount] = useState("");
  const [choice, setChoice] = useState<string | null>(null);
  const [typed, setTyped] = useState("");
  const [typedValid, setTypedValid] = useState(true);
  const [other, setOther] = useState("");
  const [mailboxPage, setMailboxPage] = useState(1);
  const [forwardPage, setForwardPage] = useState(1);
  const [version, setVersion] = useState(0);
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [pending, setPending] = useState<Pending | null>(null);

  const failed = useCallback(
    (error: unknown) => {
      setFeedback({ variant: "danger", text: message(error) || t("feedback.failed") });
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
      (error: unknown) => {
        if (!active) return;
        setAccountList([]);
        failed(error);
      },
    );
    return () => {
      active = false;
    };
  }, [accounts, failed]);

  const domains = useLoad(account !== "" ? account : null, () => mail.domains(account), failed);
  const listed = domains?.key === account ? domains.value : null;
  const domainsReady = domains?.key === account;
  /** The listed domain chosen, or the first one; the typed one when "Other domain". */
  const selected = choice ?? (domainsReady ? (listed?.[0]?.name ?? OTHER_DOMAIN) : null);
  const domain = selected === null ? "" : selected === OTHER_DOMAIN ? other : selected;

  const ready = account !== "" && domain !== "";
  const detailsKey = ready ? JSON.stringify([account, domain, version]) : null;
  const details = useLoad(detailsKey, () => mail.domain(account, domain), failed);
  const mailDomain: MailDomain | null =
    details !== null && details.key === detailsKey ? details.value : null;
  const valid = mailDomain !== null;

  const mailboxesKey = valid ? JSON.stringify([account, domain, mailboxPage, version]) : null;
  const mailboxes = useLoad<Page<Mailbox>>(
    mailboxesKey,
    () => mail.mailboxes(account, domain, mailboxPage, PER_PAGE),
    failed,
  );
  const forwardsKey = valid ? JSON.stringify([account, domain, forwardPage, version]) : null;
  const forwards = useLoad<Page<MailForward>>(
    forwardsKey,
    () => mail.forwards(account, domain, forwardPage, PER_PAGE),
    failed,
  );
  const slotsKey = valid ? JSON.stringify([account, domain, version]) : null;
  const slots = useLoad<MailboxSlot[]>(slotsKey, () => mail.slots(account, domain), failed);

  const mailboxListing = mailboxes?.key === mailboxesKey ? mailboxes.value : null;
  const slotList = slots?.key === slotsKey ? slots.value : null;
  const types = [
    ...new Set((slotList ?? []).flatMap((slot) => (slot.mailboxType ? [slot.mailboxType] : []))),
  ];

  function reset() {
    setMailboxPage(1);
    setForwardPage(1);
    setPending(null);
  }

  /** Send a change; a pending confirmation is resumed with Continue. */
  async function run(change: Change, success: string, confirmationId?: string) {
    setBusy(true);
    setFeedback(null);
    setPending(null);
    try {
      const outcome = await change(confirmationId);
      setDialog(null);
      if (outcome !== null) {
        setPending({ change, success, confirmationId: outcome.confirmationId });
        return;
      }
      setFeedback({ variant: "success", text: success });
      setVersion((value) => value + 1);
    } catch (error) {
      setDialog(null);
      failed(error);
    } finally {
      setBusy(false);
    }
  }

  /** A change the server does not confirm again. */
  function act(change: () => Promise<void>, success: string) {
    void run(async () => {
      await change();
      return null;
    }, success);
  }

  async function openEdit(mailbox: Mailbox) {
    setBusy(true);
    setFeedback(null);
    try {
      const found = await mail.mailbox(account, domain, mailbox.reference);
      setDialog({ kind: "edit", mailbox: found });
    } catch (error) {
      failed(error);
    } finally {
      setBusy(false);
    }
  }

  /** Send the changed parts one after the other; stop at the first failure. */
  async function saveEdit(mailbox: Mailbox, edit: MailboxEdit) {
    const steps: { label: string; send: () => Promise<void> }[] = [];
    const { reference } = mailbox;
    const { aliases, responder, autorenew } = edit;
    if (aliases !== undefined) {
      steps.push({
        label: t("field.aliases"),
        send: () => mail.setAliases(account, domain, reference, aliases),
      });
    }
    if (responder !== undefined) {
      steps.push({
        label: t("field.responder"),
        send: () => mail.setResponder(account, domain, reference, responder),
      });
    }
    if (autorenew !== undefined) {
      steps.push({
        label: t("column.autorenew"),
        send: () => mail.setAutorenew(account, domain, reference, autorenew),
      });
    }
    if (steps.length === 0) {
      setDialog(null);
      return;
    }
    setBusy(true);
    setFeedback(null);
    setPending(null);
    const saved: string[] = [];
    try {
      for (const step of steps) {
        await step.send();
        saved.push(step.label);
      }
      setFeedback({
        variant: "success",
        text: t("feedback.mailboxUpdated", { address: mailbox.address }),
      });
    } catch (error) {
      const reason = message(error) || t("feedback.failed");
      setFeedback({
        variant: "danger",
        text:
          saved.length > 0
            ? t("feedback.mailboxPartlySaved", {
                saved: new Intl.ListFormat(i18n.language).format(saved),
                error: reason,
              })
            : reason,
      });
    } finally {
      setDialog(null);
      setBusy(false);
      setVersion((value) => value + 1);
    }
  }

  function chooseAccount(name: string) {
    setAccount(name);
    setChoice(null);
    setOther("");
    setTyped("");
    reset();
  }

  function showOther(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = typed.trim().toLowerCase();
    const validName = DOMAIN_NAME.test(name);
    setTypedValid(validName);
    if (!validName) return;
    setOther(name);
    reset();
  }

  const current = accountList?.find((item) => item.name === account) ?? null;
  const readOnly = current?.readOnly === true;
  const offer = mailDomain?.offer ?? "current";

  return (
    <main className="container-fluid py-3">
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
        <h1 className="h4 mb-0">{t("mail.title")}</h1>
        {valid && !readOnly && types.length > 0 && (
          <Button
            variant="primary"
            disabled={busy}
            onClick={() => {
              setDialog({ kind: "add" });
            }}
          >
            {t("action.addMailbox")}
          </Button>
        )}
      </div>
      <FeedbackArea
        pending={pending !== null}
        feedback={feedback}
        busy={busy}
        onContinue={() => {
          if (pending) void run(pending.change, pending.success, pending.confirmationId);
        }}
        onDismiss={() => {
          setFeedback(null);
        }}
      />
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
                    chooseAccount(event.target.value);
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
            {domainsReady && (
              <Col xs={12} md={4}>
                <Form.Group controlId={`${id}-domain`}>
                  <Form.Label>{t("field.mailDomain")}</Form.Label>
                  <Form.Select
                    value={selected ?? OTHER_DOMAIN}
                    onChange={(event) => {
                      setChoice(event.target.value);
                      reset();
                    }}
                  >
                    {(listed ?? []).map((item) => (
                      <option key={item.name} value={item.name}>
                        {item.name}
                      </option>
                    ))}
                    <option value={OTHER_DOMAIN}>{t("mail.otherDomain")}</option>
                  </Form.Select>
                </Form.Group>
              </Col>
            )}
            {selected === OTHER_DOMAIN && (
              <Col xs={12} md={4}>
                <Form noValidate onSubmit={showOther}>
                  <Form.Group controlId={`${id}-other`}>
                    <Form.Label>{t("field.otherDomain")}</Form.Label>
                    <div className="d-flex gap-2">
                      <Form.Control
                        value={typed}
                        spellCheck={false}
                        isInvalid={!typedValid}
                        aria-describedby={`${id}-other-help`}
                        onChange={(event) => {
                          setTyped(event.target.value);
                        }}
                      />
                      <Button type="submit" variant="outline-primary" disabled={busy}>
                        {t("action.show")}
                      </Button>
                    </div>
                    <Form.Text id={`${id}-other-help`}>{t("field.otherDomain.help")}</Form.Text>
                    {!typedValid && (
                      <div className="invalid-feedback d-block">{t("validation.domain")}</div>
                    )}
                  </Form.Group>
                </Form>
              </Col>
            )}
          </Row>
          {readOnly && (
            <p>
              <Badge bg="secondary">{t("status.readOnly")}</Badge>
            </p>
          )}
          {!domainsReady ? (
            <div role="status" className="mb-3">
              <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
              {t("domains.loading")}
            </div>
          ) : !ready ? null : details?.key !== detailsKey ? (
            <div role="status" className="mb-3">
              <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
              {t("mail.domainLoading")}
            </div>
          ) : mailDomain === null ? null : (
            <>
              <MailDomainPanel
                key={detailsKey}
                domain={mailDomain}
                readOnly={readOnly}
                busy={busy}
                onValidateDns={() => {
                  act(() => mail.validateDns(account, domain), t("feedback.dnsValidationAsked"));
                }}
                onSettings={(values) => {
                  void run(
                    (confirmationId) => mail.setSettings(account, domain, values, confirmationId),
                    t("feedback.settingsSaved", { domain }),
                  );
                }}
              />
              <section aria-labelledby={`${id}-mailboxes`}>
                <h2 id={`${id}-mailboxes`} className="h5">
                  {t("mail.mailboxes")}
                </h2>
                {mailboxes?.key !== mailboxesKey ? (
                  <div role="status" className="mb-3">
                    <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
                    {t("mail.mailboxesLoading")}
                  </div>
                ) : mailboxListing === null ? null : mailboxListing.items.length === 0 &&
                  mailboxListing.page <= 1 ? (
                  <p>{t("mail.mailboxesEmpty")}</p>
                ) : (
                  <>
                    {mailboxListing.total !== null && (
                      <p className="text-body-secondary">
                        {t("mail.mailboxCount", { count: mailboxListing.total })}
                      </p>
                    )}
                    <MailboxTable
                      mailboxes={mailboxListing.items}
                      offer={offer}
                      readOnly={readOnly}
                      busy={busy}
                      onEdit={(mailbox) => {
                        void openEdit(mailbox);
                      }}
                      onPassword={(mailbox) => {
                        setDialog({ kind: "password", mailbox });
                      }}
                      onPurge={(mailbox) => {
                        setDialog({ kind: "purge", mailbox });
                      }}
                      onDelete={(mailbox) => {
                        setDialog({ kind: "delete", mailbox });
                      }}
                    />
                    <Pager
                      listing={{ ...mailboxListing, shown: mailboxListing.items.length }}
                      label={t("pagination.mailboxes")}
                      onPage={setMailboxPage}
                    />
                  </>
                )}
              </section>
              <ForwardsPanel
                listing={forwards?.key === forwardsKey ? forwards.value : null}
                loading={forwards?.key !== forwardsKey}
                readOnly={readOnly}
                busy={busy}
                onPage={setForwardPage}
                onAdd={() => {
                  setDialog({ kind: "addForward" });
                }}
                onEdit={(forward) => {
                  setDialog({ kind: "editForward", forward });
                }}
                onDelete={(forward) => {
                  setDialog({ kind: "deleteForward", forward });
                }}
              />
              <SlotsPanel
                slots={slotList}
                loading={slots?.key !== slotsKey}
                offer={offer}
                readOnly={readOnly}
                busy={busy}
                onRefund={(slot) => {
                  setDialog({ kind: "refund", slot });
                }}
              />
            </>
          )}
        </>
      )}
      {dialog?.kind === "add" && (
        <MailboxDialog
          domain={domain}
          offer={offer}
          types={types}
          busy={busy}
          onSubmit={(draft) => {
            act(
              () => mail.createMailbox(account, domain, draft),
              t("feedback.mailboxCreated", { address: `${draft.localPart}@${domain}` }),
            );
          }}
          onCancel={() => {
            setDialog(null);
          }}
        />
      )}
      {dialog?.kind === "edit" && (
        <MailboxEditDialog
          mailbox={dialog.mailbox}
          busy={busy}
          onSubmit={(edit) => {
            void saveEdit(dialog.mailbox, edit);
          }}
          onCancel={() => {
            setDialog(null);
          }}
        />
      )}
      {dialog?.kind === "password" && (
        <PasswordDialog
          address={dialog.mailbox.address}
          busy={busy}
          onSubmit={(password) => {
            const { reference, address } = dialog.mailbox;
            act(
              () => mail.setPassword(account, domain, reference, password),
              t("feedback.passwordChanged", { address }),
            );
          }}
          onCancel={() => {
            setDialog(null);
          }}
        />
      )}
      {(dialog?.kind === "delete" || dialog?.kind === "purge") && (
        <ConfirmDialog
          title={
            dialog.kind === "delete"
              ? t("dialog.deleteMailbox.title")
              : t("dialog.purgeMailbox.title")
          }
          body={
            dialog.kind === "delete"
              ? t("dialog.deleteMailbox.body", { address: dialog.mailbox.address })
              : t("dialog.purgeMailbox.body", { address: dialog.mailbox.address })
          }
          confirmLabel={dialog.kind === "delete" ? t("action.delete") : t("action.purge")}
          variant="danger"
          busy={busy}
          onConfirm={() => {
            const { reference, address } = dialog.mailbox;
            if (dialog.kind === "delete") {
              void run(
                (confirmationId) => mail.deleteMailbox(account, domain, reference, confirmationId),
                t("feedback.mailboxDeleted", { address }),
              );
              return;
            }
            void run(
              (confirmationId) => mail.purgeMailbox(account, domain, reference, confirmationId),
              t("feedback.mailboxPurged", { address }),
            );
          }}
          onCancel={() => {
            setDialog(null);
          }}
        />
      )}
      {(dialog?.kind === "addForward" || dialog?.kind === "editForward") && (
        <ForwardDialog
          domain={domain}
          {...(dialog.kind === "editForward" && { forward: dialog.forward })}
          busy={busy}
          onSubmit={(source, destinations) => {
            if (dialog.kind === "editForward") {
              const { reference, source: shown } = dialog.forward;
              act(
                () => mail.updateForward(account, domain, reference, destinations),
                t("feedback.forwardSaved", { source: shown }),
              );
              return;
            }
            act(
              () => mail.createForward(account, domain, source, destinations),
              t("feedback.forwardSaved", { source: `${source}@${domain}` }),
            );
          }}
          onCancel={() => {
            setDialog(null);
          }}
        />
      )}
      {dialog?.kind === "deleteForward" && (
        <ConfirmDialog
          title={t("dialog.deleteForward.title")}
          body={t("dialog.deleteForward.body", { source: dialog.forward.source })}
          confirmLabel={t("action.delete")}
          variant="danger"
          busy={busy}
          onConfirm={() => {
            const { reference, source } = dialog.forward;
            void run(
              (confirmationId) => mail.deleteForward(account, domain, reference, confirmationId),
              t("feedback.forwardDeleted", { source }),
            );
          }}
          onCancel={() => {
            setDialog(null);
          }}
        />
      )}
      {dialog?.kind === "refund" && (
        <ConfirmDialog
          title={t("dialog.refundSlot.title")}
          body={t("dialog.refundSlot.body", { type: dialog.slot.mailboxType ?? "" })}
          confirmLabel={t("action.refund")}
          variant="danger"
          busy={busy}
          onConfirm={() => {
            const { slotId } = dialog.slot;
            void run(
              (confirmationId) => mail.refundSlot(account, domain, slotId, confirmationId),
              t("feedback.slotRefunded"),
            );
          }}
          onCancel={() => {
            setDialog(null);
          }}
        />
      )}
    </main>
  );
}
