// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { type ReactNode, useCallback, useEffect, useId, useState } from "react";
import Alert from "react-bootstrap/Alert";
import Button from "react-bootstrap/Button";
import Form from "react-bootstrap/Form";
import ListGroup from "react-bootstrap/ListGroup";
import { useTranslation } from "react-i18next";
import type { AccountsApi } from "../../api/accounts-api";
import type { VirtualHost, WebHostingApi, WebHostingInstance } from "../../api/web-hosting-api";
import { Pager } from "../pager";

type ReadState<T> = { state: "loading" } | { state: "failed" } | { state: "ready"; data: T };

function HostingRead<T>({
  load,
  children,
}: {
  load: () => Promise<T>;
  children: (data: T) => ReactNode;
}) {
  const { t } = useTranslation();
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<ReadState<T>>({ state: "loading" });

  useEffect(() => {
    let active = true;
    void load().then(
      (data) => {
        if (active) setResult({ state: "ready", data });
      },
      () => {
        if (active) setResult({ state: "failed" });
      },
    );
    return () => {
      active = false;
    };
  }, [attempt, load]);

  if (result.state === "loading") return <p role="status">{t("hosting.loading")}</p>;
  if (result.state === "failed") {
    return (
      <Alert variant="danger">
        <p>{t("feedback.failed")}</p>
        <Button
          variant="outline-danger"
          onClick={() => {
            setResult({ state: "loading" });
            setAttempt(attempt + 1);
          }}
        >
          {t("hosting.retry")}
        </Button>
      </Alert>
    );
  }
  return children(result.data);
}

interface HostingProps {
  api: WebHostingApi;
  account: string;
}

export function WebHostingScreen({
  api,
  accounts,
}: {
  api: WebHostingApi;
  accounts: Pick<AccountsApi, "list">;
}) {
  const { t } = useTranslation();
  const id = useId();
  const [selectedAccount, setSelectedAccount] = useState<string>();
  const loadAccounts = useCallback(() => accounts.list(), [accounts]);
  return (
    <div className="p-3">
      <HostingRead load={loadAccounts}>
        {(items) => {
          const account =
            items.find((item) => item.name === selectedAccount) ??
            items.find((item) => item.isDefault) ??
            items[0];
          if (!account) return <p>{t("accounts.empty")}</p>;
          return (
            <>
              <Form.Group controlId={id} className="mb-3">
                <Form.Label>{t("field.account")}</Form.Label>
                <Form.Select
                  value={account.name}
                  onChange={(event) => {
                    setSelectedAccount(event.target.value);
                  }}
                >
                  {items.map((item) => (
                    <option key={item.name} value={item.name}>
                      {item.name}
                    </option>
                  ))}
                </Form.Select>
              </Form.Group>
              <InstanceBrowser key={account.name} api={api} account={account.name} />
            </>
          );
        }}
      </HostingRead>
    </div>
  );
}

function InstanceBrowser({ api, account }: HostingProps) {
  const { t } = useTranslation();
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<WebHostingInstance>();
  const load = useCallback(() => api.instances(account, page), [api, account, page]);
  const label = t("hosting.instances");
  return (
    <>
      <h2 className="h5">{label}</h2>
      <HostingRead key={page} load={load}>
        {(listing) => (
          <>
            <ResourceList
              items={listing.items}
              getId={(item) => item.id}
              getName={(item) => item.name ?? item.id}
              selected={selected?.id}
              onSelect={setSelected}
            />
            <Pager
              listing={{ ...listing, shown: listing.items.length }}
              label={label}
              onPage={(next) => {
                setSelected(undefined);
                setPage(next);
              }}
            />
          </>
        )}
      </HostingRead>
      {selected && (
        <InstancePanel key={selected.id} api={api} account={account} instance={selected} />
      )}
    </>
  );
}

function InstancePanel({
  api,
  account,
  instance,
}: HostingProps & { instance: WebHostingInstance }) {
  const { t } = useTranslation();
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<VirtualHost>();
  const id = instance.id;
  const loadInstance = useCallback(() => api.instance(account, id), [api, account, id]);
  const loadHosts = useCallback(
    () => api.virtualHosts(account, id, page),
    [api, account, id, page],
  );
  const label = t("hosting.virtualHosts");
  return (
    <section className="my-3">
      <h3 className="h5 text-break">{instance.name ?? id}</h3>
      <HostingRead load={loadInstance}>
        {(details) => (
          <dl>
            <dt>{t("hosting.instanceId")}</dt>
            <dd className="text-break">{details.id}</dd>
            <dt>{t("column.status")}</dt>
            <dd className="text-break">{details.status ?? t("details.none")}</dd>
          </dl>
        )}
      </HostingRead>
      <h4 className="h6">{label}</h4>
      <HostingRead key={page} load={loadHosts}>
        {(listing) => (
          <>
            <ResourceList
              items={listing.items}
              getId={(item) => item.fqdn}
              getName={(item) => item.fqdn}
              selected={selected?.fqdn}
              onSelect={setSelected}
            />
            <Pager
              listing={{ ...listing, shown: listing.items.length }}
              label={label}
              onPage={(next) => {
                setSelected(undefined);
                setPage(next);
              }}
            />
          </>
        )}
      </HostingRead>
      {selected && (
        <VirtualHostDetails
          key={selected.fqdn}
          api={api}
          account={account}
          instanceId={id}
          fqdn={selected.fqdn}
        />
      )}
    </section>
  );
}

function VirtualHostDetails({
  api,
  account,
  instanceId,
  fqdn,
}: HostingProps & { instanceId: string; fqdn: string }) {
  const { t } = useTranslation();
  const load = useCallback(
    () => api.virtualHost(account, instanceId, fqdn),
    [api, account, instanceId, fqdn],
  );

  function httpsStrategyLabel(value: string | null): string {
    switch (value) {
      case "HTTP_only":
        return t("httpsStrategy.HTTP_only");
      case "allow_HTTP_and_HTTPS":
        return t("httpsStrategy.allow_HTTP_and_HTTPS");
      case "redirect_HTTP_to_HTTPS":
        return t("httpsStrategy.redirect_HTTP_to_HTTPS");
      default:
        return value ?? t("details.none");
    }
  }

  return (
    <section className="my-3">
      <h5 className="h6 text-break">{fqdn}</h5>
      <HostingRead load={load}>
        {(details) => (
          <dl>
            <dt>{t("column.status")}</dt>
            <dd className="text-break">{details.status ?? t("details.none")}</dd>
            <dt>{t("hosting.httpsStrategy")}</dt>
            <dd className="text-break">{httpsStrategyLabel(details.httpsStrategy)}</dd>
          </dl>
        )}
      </HostingRead>
    </section>
  );
}

function ResourceList<T>({
  items,
  getId,
  getName,
  selected,
  onSelect,
}: {
  items: readonly T[];
  getId: (item: T) => string;
  getName: (item: T) => string;
  selected: string | undefined;
  onSelect: (item: T) => void;
}) {
  const { t } = useTranslation();
  if (items.length === 0) return <p>{t("hosting.empty")}</p>;
  return (
    <ListGroup className="mb-2">
      {items.map((item) => {
        const id = getId(item);
        const active = selected === id;
        return (
          <ListGroup.Item
            key={id}
            as="button"
            type="button"
            action
            active={active}
            aria-pressed={active}
            className="text-break"
            onClick={() => {
              onSelect(item);
            }}
          >
            {getName(item)}
          </ListGroup.Item>
        );
      })}
    </ListGroup>
  );
}
