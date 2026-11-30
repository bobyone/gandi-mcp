// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useEffect, useId, useState } from "react";
import Alert from "react-bootstrap/Alert";
import Button from "react-bootstrap/Button";
import Form from "react-bootstrap/Form";
import ListGroup from "react-bootstrap/ListGroup";
import { useTranslation } from "react-i18next";
import type { Account } from "../../api/account";
import type { AccountsApi } from "../../api/accounts-api";
import type {
  TemplateDetails,
  TemplateDispatch,
  TemplateDraft,
  TemplateSummary,
  TemplatesApi,
} from "../../api/templates-api";

const EMPTY: TemplateDraft = { name: "", description: "", settings: "{}" };
const POLL_MS = 2000;

type Change =
  { kind: "apply"; template: string; domain: string } | { kind: "delete"; template: string };
type Pending = Change & { confirmationId: string };

export function TemplatesScreen({
  accounts,
  api,
}: {
  accounts: Pick<AccountsApi, "list">;
  api: TemplatesApi;
}) {
  const { t } = useTranslation();
  const id = useId();
  const [items, setItems] = useState<Account[]>([]);
  const [name, setName] = useState("");
  const [status, setStatus] = useState<"loading" | "ready" | "failed">("loading");
  useEffect(() => {
    let active = true;
    void accounts.list().then(
      (found) => {
        if (!active) return;
        setItems(found);
        setName((found.find((account) => account.isDefault) ?? found[0])?.name ?? "");
        setStatus("ready");
      },
      () => {
        if (active) setStatus("failed");
      },
    );
    return () => {
      active = false;
    };
  }, [accounts]);
  const account = items.find((item) => item.name === name);
  return (
    <div className="p-3">
      {status === "loading" && <p role="status">{t("accounts.loading")}</p>}
      {status === "failed" && <Alert variant="danger">{t("feedback.failed")}</Alert>}
      {status === "ready" && account === undefined && <p>{t("accounts.empty")}</p>}
      {account !== undefined && (
        <>
          <Form.Group controlId={id} className="mb-3">
            <Form.Label>{t("field.account")}</Form.Label>
            <Form.Select
              value={name}
              onChange={(event) => {
                setName(event.target.value);
              }}
            >
              {items.map((item) => (
                <option key={item.name}>{item.name}</option>
              ))}
            </Form.Select>
          </Form.Group>
          <AccountTemplates key={name} api={api} account={account} />
        </>
      )}
    </div>
  );
}

function AccountTemplates({ api, account }: { api: TemplatesApi; account: Account }) {
  const { t } = useTranslation();
  const id = useId();
  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);
  const [listing, setListing] = useState<{ items: TemplateSummary[]; hasNext: boolean } | null>(
    null,
  );
  const [selected, setSelected] = useState<TemplateDetails | null>(null);
  const [draft, setDraft] = useState<TemplateDraft | null>(null);
  const [domain, setDomain] = useState("");
  const [dispatchInput, setDispatchInput] = useState("");
  const [dispatchId, setDispatchId] = useState("");
  const [dispatch, setDispatch] = useState<TemplateDispatch | null>(null);
  const [dispatchError, setDispatchError] = useState(false);
  const [pollRevision, setPollRevision] = useState(0);
  const [pending, setPending] = useState<Pending | null>(null);
  const [busy, setBusy] = useState(false);
  const [listFailed, setListFailed] = useState(false);
  const [feedback, setFeedback] = useState<{ success: boolean; text: string } | null>(null);

  useEffect(() => {
    let active = true;
    void api.list(account.name, page).then(
      (value) => {
        if (active) setListing(value);
      },
      () => {
        if (active) setListFailed(true);
      },
    );
    return () => {
      active = false;
    };
  }, [api, account.name, page, revision]);

  useEffect(() => {
    if (dispatchId === "") return;
    let active = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function poll() {
      try {
        const status = await api.dispatch(account.name, dispatchId);
        if (!active) return;
        setDispatch(status);
        if (status.state === "pending" || status.state === "running") {
          timer = setTimeout(() => void poll(), POLL_MS);
        }
      } catch {
        if (active) setDispatchError(true);
      }
    }
    void poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [api, account.name, dispatchId, pollRevision]);

  function follow(value: string) {
    setDispatchInput(value);
    setDispatchId(value);
    setDispatch(null);
    setDispatchError(false);
    setPollRevision((previous) => previous + 1);
  }

  function reload() {
    setListing(null);
    setListFailed(false);
    setRevision((value) => value + 1);
  }

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setFeedback(null);
    try {
      await action();
    } catch (error) {
      setFeedback({
        success: false,
        text: error instanceof Error && error.message ? error.message : t("feedback.failed"),
      });
    } finally {
      setBusy(false);
    }
  }

  async function submit(action: Change, confirmationId?: string) {
    const result =
      action.kind === "apply"
        ? await api.apply(account.name, action.template, action.domain, confirmationId)
        : await api.remove(account.name, action.template, confirmationId);
    if (result !== null && "confirmationId" in result) {
      setPending({ ...action, confirmationId: result.confirmationId });
      return;
    }
    setPending(null);
    if (result !== null && "dispatchId" in result) follow(result.dispatchId);
    if (action.kind === "delete") {
      setSelected(null);
      reload();
      setFeedback({ success: true, text: t("template.deleted") });
    }
  }

  const locked = busy || pending !== null;
  return (
    <>
      {busy && <p role="status">{t("feedback.saving")}</p>}
      {feedback && <Alert variant={feedback.success ? "success" : "danger"}>{feedback.text}</Alert>}
      {!account.readOnly && (
        <Button
          className="mb-2"
          disabled={locked}
          onClick={() => {
            setSelected(null);
            setDraft(EMPTY);
          }}
        >
          {t("template.create")}
        </Button>
      )}
      {listFailed ? (
        <Alert variant="danger">{t("feedback.failed")}</Alert>
      ) : listing === null ? (
        <p role="status">{t("template.loading")}</p>
      ) : listing.items.length === 0 ? (
        <p>{t("template.empty")}</p>
      ) : (
        <ListGroup className="mb-2">
          {listing.items.map((item) => (
            <ListGroup.Item
              key={item.id}
              action
              active={selected?.id === item.id}
              disabled={locked}
              onClick={() =>
                void run(async () => {
                  setSelected(await api.details(account.name, item.id));
                  setDraft(null);
                })
              }
            >
              {item.name}
            </ListGroup.Item>
          ))}
        </ListGroup>
      )}
      {page > 1 && (
        <Button
          className="me-2"
          variant="secondary"
          disabled={locked}
          onClick={() => {
            setListing(null);
            setListFailed(false);
            setPage(page - 1);
          }}
        >
          {t("pagination.previous")}
        </Button>
      )}
      {listing?.hasNext && (
        <Button
          variant="secondary"
          disabled={locked}
          onClick={() => {
            setListing(null);
            setListFailed(false);
            setPage(page + 1);
          }}
        >
          {t("pagination.next")}
        </Button>
      )}
      {selected && draft === null && (
        <section className="my-3">
          <h2 className="h5">{selected.name}</h2>
          {selected.description && <p>{selected.description}</p>}
          <pre className="overflow-auto">{selected.settings}</pre>
          {!account.readOnly && selected.editable && (
            <div className="d-flex flex-wrap gap-2 mb-3">
              <Button
                variant="secondary"
                disabled={locked}
                onClick={() => {
                  setDraft(selected);
                }}
              >
                {t("action.edit")}
              </Button>
              <Button
                variant="danger"
                disabled={locked}
                onClick={() => void run(() => submit({ kind: "delete", template: selected.id }))}
              >
                {t("action.delete")}
              </Button>
            </div>
          )}
          {!account.readOnly && (
            <Form
              onSubmit={(event) => {
                event.preventDefault();
                void run(() =>
                  submit({ kind: "apply", template: selected.id, domain: domain.trim() }),
                );
              }}
            >
              <Form.Group controlId={id + "-domain"} className="mb-2">
                <Form.Label>{t("column.domain")}</Form.Label>
                <Form.Control
                  value={domain}
                  maxLength={253}
                  required
                  disabled={locked}
                  onChange={(event) => {
                    setDomain(event.target.value);
                  }}
                />
              </Form.Group>
              <Button type="submit" disabled={locked || !domain.trim()}>
                {t("template.apply")}
              </Button>
            </Form>
          )}
        </section>
      )}
      {draft && (
        <Form
          className="my-3"
          onSubmit={(event) => {
            event.preventDefault();
            void run(async () => {
              const settingsChanged = selected === null || selected.settings !== draft.settings;
              await api.save(account.name, selected?.id ?? null, {
                name: draft.name,
                description: draft.description,
                ...(settingsChanged ? { settings: draft.settings } : {}),
              });
              setDraft(null);
              setSelected(null);
              reload();
              setFeedback({ success: true, text: t("template.saved") });
            });
          }}
        >
          <Form.Group controlId={id + "-name"} className="mb-2">
            <Form.Label>{t("column.name")}</Form.Label>
            <Form.Control
              value={draft.name}
              maxLength={280}
              required
              disabled={locked}
              onChange={(event) => {
                setDraft({ ...draft, name: event.target.value });
              }}
            />
          </Form.Group>
          <Form.Group controlId={id + "-description"} className="mb-2">
            <Form.Label>{t("template.description")}</Form.Label>
            <Form.Control
              value={draft.description}
              maxLength={280}
              disabled={locked}
              onChange={(event) => {
                setDraft({ ...draft, description: event.target.value });
              }}
            />
          </Form.Group>
          <Form.Group controlId={id + "-settings"} className="mb-2">
            <Form.Label>{t("template.settings")}</Form.Label>
            <Form.Control
              as="textarea"
              rows={8}
              value={draft.settings}
              maxLength={16384}
              required
              disabled={locked}
              spellCheck={false}
              onChange={(event) => {
                setDraft({ ...draft, settings: event.target.value });
              }}
            />
          </Form.Group>
          <div className="d-flex gap-2">
            <Button
              variant="secondary"
              disabled={locked}
              onClick={() => {
                setDraft(null);
              }}
            >
              {t("action.cancel")}
            </Button>
            <Button type="submit" disabled={locked}>
              {t("action.save")}
            </Button>
          </div>
        </Form>
      )}
      {pending && (
        <Alert variant="info" className="my-3">
          <p>{t("feedback.confirmPending")}</p>
          <div className="d-flex gap-2">
            <Button
              variant="secondary"
              disabled={busy}
              onClick={() => {
                setPending(null);
              }}
            >
              {t("action.cancel")}
            </Button>
            <Button
              disabled={busy}
              onClick={() => void run(() => submit(pending, pending.confirmationId))}
            >
              {t("action.continue")}
            </Button>
          </div>
        </Alert>
      )}
      <Form
        className="mt-3"
        onSubmit={(event) => {
          event.preventDefault();
          follow(dispatchInput.trim());
        }}
      >
        <Form.Group controlId={id + "-dispatch"} className="mb-2">
          <Form.Label>{t("template.dispatch")}</Form.Label>
          <Form.Control
            value={dispatchInput}
            maxLength={36}
            required
            onChange={(event) => {
              setDispatchInput(event.target.value);
            }}
          />
        </Form.Group>
        <Button variant="secondary" type="submit" disabled={!dispatchInput.trim()}>
          {t("template.follow")}
        </Button>
      </Form>
      {dispatchError && (
        <Alert variant="danger" className="my-2">
          {t("feedback.failed")}
        </Alert>
      )}
      {dispatchId && !dispatch && !dispatchError && <p role="status">{t("template.loading")}</p>}
      {dispatch && (
        <div role="status" className="my-2">
          <p>{t(`template.state.${dispatch.state}`)}</p>
          {Object.keys(dispatch.tasks).length > 0 && (
            <ul>
              {Object.entries(dispatch.tasks).map(([task, state]) => (
                <li key={task}>
                  {t(`template.task.${task.split(":")[1]}`)} · {t(`template.state.${state}`)}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </>
  );
}
