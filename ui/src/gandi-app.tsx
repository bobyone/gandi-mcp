// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import type { App } from "@modelcontextprotocol/ext-apps";
import { useHostStyles } from "@modelcontextprotocol/ext-apps/react";
import type { i18n as I18n } from "i18next";
import { useEffect, useMemo, useState } from "react";
import Alert from "react-bootstrap/Alert";
import Tab from "react-bootstrap/Tab";
import Tabs from "react-bootstrap/Tabs";
import { I18nextProvider } from "react-i18next";
import { McpAccountsApi } from "./api/mcp/mcp-accounts-api";
import { McpBillingApi } from "./api/mcp/mcp-billing-api";
import { McpCertificatesApi } from "./api/mcp/mcp-certificates-api";
import { McpDomainsApi } from "./api/mcp/mcp-domains-api";
import { McpLiveDnsApi } from "./api/mcp/mcp-livedns-api";
import { McpMailApi } from "./api/mcp/mcp-mail-api";
import { McpOrganizationsApi } from "./api/mcp/mcp-organizations-api";
import { McpTemplatesApi } from "./api/mcp/mcp-templates-api";
import { McpWebHostingApi } from "./api/mcp/mcp-web-hosting-api";
import { AccountsScreen } from "./components/accounts/accounts-screen";
import { CertificatesScreen } from "./components/certificates/certificates-screen";
import { DomainsScreen } from "./components/domains/domains-screen";
import { ZoneScreen } from "./components/livedns/zone-screen";
import { MailScreen } from "./components/mail/mail-screen";
import { OrganizationsScreen } from "./components/organizations/organizations-screen";
import { TemplatesScreen } from "./components/templates/templates-screen";
import { WebHostingScreen } from "./components/web-hosting/web-hosting-screen";
import { createI18n, negotiate } from "./i18n/i18n";

export interface GandiAppProps {
  /** The connected MCP App, or null while connecting. */
  readonly app: App | null;
  readonly error: Error | null;
}

/** Apply the host theme and language and assemble the MCP App tabs. */
export function GandiApp({ app, error }: GandiAppProps) {
  const context = app?.getHostContext();
  useHostStyles(app, context ?? null);
  const language = negotiate([context?.locale, ...navigator.languages]);
  const [i18n, setI18n] = useState<I18n | null>(null);

  useEffect(() => {
    let active = true;
    void createI18n(language).then((instance) => {
      if (active) setI18n(instance);
    });
    return () => {
      active = false;
    };
  }, [language]);

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dataset.bsTheme = context?.theme === "dark" ? "dark" : "light";
  }, [language, context?.theme]);

  const api = useMemo(
    () =>
      app
        ? {
            accounts: new McpAccountsApi(app),
            billing: new McpBillingApi(app),
            organizations: new McpOrganizationsApi(app),
            domains: new McpDomainsApi(app),
            livedns: new McpLiveDnsApi(app),
            mail: new McpMailApi(app),
            certificates: new McpCertificatesApi(app),
            templates: new McpTemplatesApi(app),
            webHosting: new McpWebHostingApi(app),
          }
        : null,
    [app],
  );

  if (i18n === null) return null;
  return (
    <I18nextProvider i18n={i18n}>
      {error ? (
        <Alert variant="danger" className="m-3">
          {i18n.t("app.connectionFailed")}
        </Alert>
      ) : api === null ? (
        <div role="status" className="m-3">
          {i18n.t("app.connecting")}
        </div>
      ) : (
        <Tabs defaultActiveKey="accounts" mountOnEnter unmountOnExit className="px-3 pt-2">
          <Tab eventKey="accounts" title={i18n.t("tab.accounts")}>
            <AccountsScreen api={api.accounts} billing={api.billing} />
          </Tab>
          <Tab eventKey="organizations" title={i18n.t("tab.organizations")}>
            <OrganizationsScreen organizations={api.organizations} accounts={api.accounts} />
          </Tab>
          <Tab eventKey="domains" title={i18n.t("tab.domains")}>
            <DomainsScreen domains={api.domains} accounts={api.accounts} />
          </Tab>
          <Tab eventKey="zone" title={i18n.t("tab.zone")}>
            <ZoneScreen livedns={api.livedns} accounts={api.accounts} />
          </Tab>
          <Tab eventKey="mail" title={i18n.t("tab.mail")}>
            <MailScreen mail={api.mail} accounts={api.accounts} />
          </Tab>
          <Tab eventKey="certificates" title={i18n.t("tab.certificates")}>
            <CertificatesScreen certificates={api.certificates} accounts={api.accounts} />
          </Tab>
          <Tab eventKey="templates" title={i18n.t("tab.templates")}>
            <TemplatesScreen api={api.templates} accounts={api.accounts} />
          </Tab>
          <Tab eventKey="webHosting" title={i18n.t("tab.webHosting")}>
            <WebHostingScreen api={api.webHosting} accounts={api.accounts} />
          </Tab>
        </Tabs>
      )}
    </I18nextProvider>
  );
}
