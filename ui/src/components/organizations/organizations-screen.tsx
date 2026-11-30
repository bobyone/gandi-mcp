// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useCallback, useEffect, useId, useRef, useState } from "react";
import Button from "react-bootstrap/Button";
import Col from "react-bootstrap/Col";
import Form from "react-bootstrap/Form";
import Row from "react-bootstrap/Row";
import Spinner from "react-bootstrap/Spinner";
import Table from "react-bootstrap/Table";
import { useTranslation } from "react-i18next";
import type { Account } from "../../api/account";
import type { AccountsApi } from "../../api/accounts-api";
import {
  LANGUAGES,
  ORGANIZATION_TYPES,
  type Organization,
  type OrganizationDetails,
  type UserIdentity,
} from "../../api/organization";
import type { OrganizationsApi } from "../../api/organizations-api";
import type { PendingConfirmation } from "../../api/pending-confirmation";
import { ConfirmDialog } from "../confirm-dialog";
import { FeedbackArea, type Feedback } from "../feedback-area";
import { DetailsForm, type DetailsFormResult, type DetailsSettings } from "./details-form";
import {
  CUSTOMER_FIELDS,
  ORGANIZATION_CREATE_TYPES,
  ORGANIZATION_FIELDS,
  ORGANIZATION_REQUIRED,
  ORGANIZATION_UPDATE_FIELDS,
  REQUIRED_CONTACT,
  customerUpdateFields,
} from "./fields";
import { OrganizationPanel } from "./organization-panel";

/** A removal the user confirms in the App, then again outside it (server confirmation). */
type Removal = "deleteOrganization" | "deleteCustomer" | "releaseCustomer";

type DialogKind =
  | { kind: "createOrganization" }
  | { kind: "editOrganization"; organization: OrganizationDetails }
  | { kind: "createCustomer"; organization: OrganizationDetails }
  | { kind: "editCustomer"; organization: OrganizationDetails; customer: OrganizationDetails }
  | { kind: Removal; organization: Organization; customer: Organization | null };

/** A dialog stays bound to the account selected when it was opened. */
type Dialog = DialogKind & { readonly account: string };

/** A removal awaiting its server confirmation, bound to the account that started it. */
type Pending = {
  account: string;
  kind: Removal;
  organization: Organization;
  customer: Organization | null;
} & PendingConfirmation;

export interface OrganizationsScreenProps {
  readonly organizations: OrganizationsApi;
  readonly accounts: AccountsApi;
}

function message(error: unknown): string {
  return error instanceof Error ? error.message : "";
}

const DEFAULTS: DetailsSettings = {
  type: "company",
  country: "",
  language: "en",
  reseller: false,
  emailPropagation: "never",
};

function settingsOf(organization: OrganizationDetails): DetailsSettings {
  const type = ORGANIZATION_TYPES.find((item) => item === organization.type) ?? "company";
  const language = LANGUAGES.find((item) => item === organization.language) ?? null;
  return {
    type,
    country: organization.country ?? "",
    language,
    reseller: organization.reseller,
    emailPropagation: "never",
  };
}

/** The "Organizations" screen: the organizations of an account, their details and customers. */
export function OrganizationsScreen({ organizations, accounts }: OrganizationsScreenProps) {
  const { t } = useTranslation();
  const id = useId();
  const [accountList, setAccountList] = useState<Account[] | null>(null);
  const [account, setAccount] = useState("");
  const [listing, setListing] = useState<{ key: string; items: Organization[] | null } | null>(
    null,
  );
  const [identity, setIdentity] = useState<{
    account: string;
    identity: UserIdentity;
  } | null>(null);
  const [selected, setSelected] = useState<Organization | null>(null);
  const [revision, setRevision] = useState(0);
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [writing, setWriting] = useState(false);
  const [loadingCustomer, setLoadingCustomer] = useState(false);
  const busy = writing || loadingCustomer;
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [pending, setPending] = useState<Pending | null>(null);
  /** Incremented on each account change, to discard the reads started before it. */
  const generation = useRef(0);

  function open(kind: DialogKind) {
    setDialog({ ...kind, account });
  }

  const failed = useCallback(
    (reason: unknown) => {
      setFeedback({ variant: "danger", text: message(reason) || t("feedback.failed") });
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
      (reason: unknown) => {
        if (!active) return;
        setAccountList([]);
        failed(reason);
      },
    );
    return () => {
      active = false;
    };
  }, [accounts, failed]);

  const key = JSON.stringify([account, revision]);
  useEffect(() => {
    if (account === "") return;
    let active = true;
    accounts.organizations(account).then(
      (items) => {
        if (active) setListing({ key, items });
      },
      (reason: unknown) => {
        if (!active) return;
        setListing({ key, items: null });
        failed(reason);
      },
    );
    return () => {
      active = false;
    };
  }, [accounts, account, key, failed]);

  useEffect(() => {
    if (account === "") return;
    let active = true;
    organizations.identity(account).then(
      (found) => {
        if (active) setIdentity({ account, identity: found });
      },
      () => {
        // The identity is a convenience: the screen works without it.
      },
    );
    return () => {
      active = false;
    };
  }, [organizations, account]);

  /** Run a change; it returns its success text, or null while a confirmation is pending. */
  async function run(action: () => Promise<string | null>) {
    setWriting(true);
    setFeedback(null);
    setPending(null);
    try {
      const text = await action();
      setDialog(null);
      if (text !== null) setFeedback({ variant: "success", text });
      setRevision((value) => value + 1);
    } catch (error) {
      setDialog(null);
      failed(error);
    } finally {
      setWriting(false);
    }
  }

  function createOrganization(owner: string, result: DetailsFormResult) {
    void run(async () => {
      await organizations.createOrganization(owner, {
        type: result.type ?? "company",
        country: result.country ?? "",
        language: result.language ?? "en",
        reseller: result.reseller ?? false,
        details: result.details,
      });
      return t("feedback.organizationCreated", { name: result.details.name ?? "" });
    });
  }

  function updateOrganization(
    owner: string,
    organization: OrganizationDetails,
    result: DetailsFormResult,
  ) {
    void run(async () => {
      await organizations.updateOrganization(owner, organization.id, {
        ...(result.country !== undefined && { country: result.country }),
        ...(result.language !== undefined && { language: result.language }),
        ...(result.reseller === true && { reseller: true }),
        details: result.details,
      });
      return t("feedback.organizationUpdated", { name: organization.name });
    });
  }

  function createCustomer(
    owner: string,
    organization: OrganizationDetails,
    result: DetailsFormResult,
  ) {
    void run(async () => {
      await organizations.createCustomer(owner, organization.id, {
        type: result.type ?? "company",
        country: result.country ?? "",
        details: result.details,
      });
      return t("feedback.customerCreated", { name: organization.name });
    });
  }

  function updateCustomer(
    owner: string,
    organization: OrganizationDetails,
    customer: OrganizationDetails,
    result: DetailsFormResult,
  ) {
    void run(async () => {
      await organizations.updateCustomer(owner, organization.id, customer.id, {
        ...(result.country !== undefined && { country: result.country }),
        ...(result.language !== undefined && { language: result.language }),
        ...(result.emailPropagation !== undefined && {
          emailPropagation: result.emailPropagation,
        }),
        details: result.details,
      });
      return t("feedback.customerUpdated", { name: customer.name });
    });
  }

  function remove(
    owner: string,
    kind: Removal,
    organization: Organization,
    customer: Organization | null,
    confirmationId?: string,
  ) {
    const started = generation.current;
    void run(async () => {
      const result =
        kind === "deleteOrganization"
          ? await organizations.deleteOrganization(owner, organization.id, confirmationId)
          : kind === "deleteCustomer" && customer !== null
            ? await organizations.deleteCustomer(
                owner,
                organization.id,
                customer.id,
                confirmationId,
              )
            : await organizations.releaseCustomer(
                owner,
                organization.id,
                customer?.id ?? "",
                confirmationId,
              );
      if (result !== null) {
        setPending({ account: owner, kind, organization, customer, ...result });
        return null;
      }
      if (kind === "deleteOrganization" && owner === account && generation.current === started) {
        setSelected((current) => (current?.id === organization.id ? null : current));
      }
      return t(`feedback.${kind}`, { name: (customer ?? organization).name });
    });
  }

  function editCustomer(organization: OrganizationDetails, customer: Organization) {
    const owner = account;
    const started = generation.current;
    setLoadingCustomer(true);
    setFeedback(null);
    organizations.customer(owner, organization.id, customer.id).then(
      (found) => {
        if (generation.current !== started) return;
        setLoadingCustomer(false);
        setDialog({ kind: "editCustomer", organization, customer: found, account: owner });
      },
      (reason: unknown) => {
        if (generation.current !== started) return;
        setLoadingCustomer(false);
        failed(reason);
      },
    );
  }

  const cancel = () => {
    setDialog(null);
  };
  const items = listing?.key === key ? listing.items : null;
  const loading = account !== "" && listing?.key !== key;

  return (
    <main className="container-fluid py-3">
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
        <h1 className="h4 mb-0">{t("organizations.title")}</h1>
        {account !== "" && (
          <Button
            variant="primary"
            disabled={busy}
            onClick={() => {
              open({ kind: "createOrganization" });
            }}
          >
            {t("action.createOrganization")}
          </Button>
        )}
      </div>
      <FeedbackArea
        pending={pending !== null}
        feedback={feedback}
        busy={busy}
        onContinue={() => {
          if (pending)
            remove(
              pending.account,
              pending.kind,
              pending.organization,
              pending.customer,
              pending.confirmationId,
            );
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
                    generation.current += 1;
                    setAccount(event.target.value);
                    setSelected(null);
                    setLoadingCustomer(false);
                    if (!writing) setDialog(null);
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
          </Row>
          {identity?.account === account && identity.identity.username !== "" && (
            <p className="text-body-secondary">
              {t("organizations.user", { username: identity.identity.username })}
            </p>
          )}
          {loading ? (
            <div role="status" className="mb-3">
              <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
              {t("organizations.loading")}
            </div>
          ) : items === null ? null : items.length === 0 ? (
            <p>{t("organizations.empty")}</p>
          ) : (
            <Table responsive hover className="align-middle">
              <thead>
                <tr>
                  <th scope="col">{t("column.name")}</th>
                  <th scope="col">{t("field.organizationType")}</th>
                  <th scope="col">
                    <span className="visually-hidden">{t("column.actions")}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => {
                  const type = ORGANIZATION_TYPES.find((value) => value === item.type);
                  return (
                    <tr key={item.id} className={selected?.id === item.id ? "table-active" : ""}>
                      <th scope="row">{item.name}</th>
                      <td>{type !== undefined ? t(`organizationType.${type}`) : item.type}</td>
                      <td className="text-end">
                        <Button
                          variant="outline-secondary"
                          size="sm"
                          aria-label={t("action.detailsFor", { name: item.name })}
                          aria-pressed={selected?.id === item.id}
                          onClick={() => {
                            setSelected(item);
                          }}
                        >
                          {t("action.details")}
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </Table>
          )}
          {selected !== null && (
            <OrganizationPanel
              key={`${account}:${selected.id}`}
              organizations={organizations}
              account={account}
              organizationId={selected.id}
              revision={revision}
              busy={busy}
              onFailure={failed}
              onEdit={(organization) => {
                open({ kind: "editOrganization", organization });
              }}
              onDelete={(organization) => {
                open({ kind: "deleteOrganization", organization, customer: null });
              }}
              onCreateCustomer={(organization) => {
                open({ kind: "createCustomer", organization });
              }}
              onEditCustomer={editCustomer}
              onRemoveCustomer={(kind, organization, customer) => {
                open({ kind, organization, customer });
              }}
            />
          )}
        </>
      )}
      {dialog?.kind === "createOrganization" && (
        <DetailsForm
          title={t("dialog.createOrganization.title")}
          mode="create"
          fields={ORGANIZATION_FIELDS}
          required={ORGANIZATION_REQUIRED}
          types={ORGANIZATION_CREATE_TYPES}
          show={{ country: true, language: true, reseller: true, emailPropagation: false }}
          initial={DEFAULTS}
          initialDetails={{}}
          busy={busy}
          onSubmit={(result) => {
            createOrganization(dialog.account, result);
          }}
          onCancel={cancel}
        />
      )}
      {dialog?.kind === "editOrganization" && (
        <DetailsForm
          title={t("dialog.editOrganization.title", { name: dialog.organization.name })}
          mode="update"
          fields={ORGANIZATION_UPDATE_FIELDS}
          required={[]}
          types={[]}
          show={{ country: true, language: true, reseller: true, emailPropagation: false }}
          initial={settingsOf(dialog.organization)}
          initialDetails={dialog.organization.details}
          busy={busy}
          onSubmit={(result) => {
            updateOrganization(dialog.account, dialog.organization, result);
          }}
          onCancel={cancel}
        />
      )}
      {dialog?.kind === "createCustomer" && (
        <DetailsForm
          title={t("dialog.createCustomer.title", { name: dialog.organization.name })}
          mode="create"
          fields={CUSTOMER_FIELDS}
          required={REQUIRED_CONTACT}
          types={ORGANIZATION_TYPES}
          show={{ country: true, language: false, reseller: false, emailPropagation: false }}
          initial={{ ...DEFAULTS, type: "individual" }}
          initialDetails={{}}
          busy={busy}
          onSubmit={(result) => {
            createCustomer(dialog.account, dialog.organization, result);
          }}
          onCancel={cancel}
        />
      )}
      {dialog?.kind === "editCustomer" && (
        <DetailsForm
          title={t("dialog.editCustomer.title", { name: dialog.customer.name })}
          mode="update"
          fields={customerUpdateFields(dialog.customer.type)}
          required={[]}
          types={[]}
          show={{ country: true, language: true, reseller: false, emailPropagation: true }}
          initial={settingsOf(dialog.customer)}
          initialDetails={dialog.customer.details}
          busy={busy}
          onSubmit={(result) => {
            updateCustomer(dialog.account, dialog.organization, dialog.customer, result);
          }}
          onCancel={cancel}
        />
      )}
      {(dialog?.kind === "deleteOrganization" ||
        dialog?.kind === "deleteCustomer" ||
        dialog?.kind === "releaseCustomer") && (
        <ConfirmDialog
          title={t(`dialog.${dialog.kind}.title`, {
            name: (dialog.customer ?? dialog.organization).name,
          })}
          body={t(`dialog.${dialog.kind}.body`)}
          confirmLabel={t(dialog.kind === "releaseCustomer" ? "action.release" : "action.delete")}
          variant="danger"
          busy={busy}
          onConfirm={() => {
            remove(dialog.account, dialog.kind, dialog.organization, dialog.customer);
          }}
          onCancel={cancel}
        />
      )}
    </main>
  );
}
