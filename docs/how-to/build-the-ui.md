<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Build and test the MCP App

The MCP App sources are in [`ui/`](../../ui/); the built, self-contained
`app.html` is committed in `src/gandi_mcp/protocol/app/static/` (see
[ADR 5](../decisions/0005-mcp-app-build.md)). You only need Node to change the
UI.

## Prerequisites

- Node 24 LTS or later (see `ui/.nvmrc`), with `npm` on the `PATH`.
- Install the exact locked dependencies once:

  ```text
  npm ci --prefix ui
  ```

## Commands

| Task | Command |
| --- | --- |
| Lint and format check (ESLint, Prettier) | `npm --prefix ui run lint` |
| Format | `npm --prefix ui run format` |
| Types (TypeScript) | `npm --prefix ui run typecheck` |
| Tests and coverage (threshold 90 %) | `npm --prefix ui test` |
| Build `app.html` and `THIRD_PARTY_NOTICES.md` | `npm --prefix ui run build` |
| UI catalogs | `uv run python scripts/check_ui_translations.py` |
| Runtime npm licenses | `uv run python -m scripts.check_npm_licenses` |
| npm audit (CI) | `npm audit --prefix ui` |

The pre-commit hook runs them all when `ui/` changes, and rebuilds `app.html`:
if the build changed, the hook fails; add the rebuilt files and commit again.

## Structure

- `src/api/`: `AccountsApi`, `BillingApi`, `OrganizationsApi`, `DomainsApi`,
  `LiveDnsApi` and `MailApi` (abstractions) and, in `mcp/`, `McpAccountsApi`
  (app-only account tools), `McpBillingApi` (the `billing_summary` tool of the
  model), `McpOrganizationsApi` (the app-only organization tools and the
  confirmed removal tools of the model, see ADR 28),
  `McpDomainsApi` (the domain tools of the model, see ADR 12),
  `McpLiveDnsApi` (the app-only `app_livedns_records` and the LiveDNS tools of
  the model, see ADR 16), `McpMailApi` (the app-only `app_mail_*` tools and
  the mail tools of the model, see ADR 20) and `McpCertificatesApi` (the
  certificate read tools of the model, see ADR 25). The `TemplatesApi` and
  `McpTemplatesApi` use model and App-only Template tools (ADR 29).
  `McpWebHostingApi` implements `WebHostingApi` over the existing Web Hosting
  read tools (ADR 34).
- `src/components/`: the tabs, the "Accounts" screen (`accounts/`, with its
  "Billing" panel), the "Organizations" screen (`organizations/`), the
  "Domains" screen (`domains/`), the "DNS zone" screen (`livedns/`) and the
  "Mailboxes" screen (`mail/`) with their dialogs, and the read-only
  "Certificates" screen (`certificates/`). The "Templates" screen
  (`templates/`) follows template dispatches. The read-only "Web Hosting"
  screen (`web-hosting/`) browses instances and their virtual hosts.
- `src/i18n/`: language negotiation, i18next with ICU messages, and one
  catalog per language in `locales/`; `needs-review.json` lists the
  translations awaiting a native speaker.
- `src/theme.css`: Bootstrap variables mapped to the host style variables.
- `tests/`: Vitest and Testing Library, mirroring `src/`.

## Try it in a client

Follow [Connect and open the Gandi MCP App](open-the-gandi-app.md) for your
host. To test the App from a clone, register `uv run --directory <clone> gandi-mcp`
as the launch command, then ask “Open the Gandi app”. Use a
[sandbox](use-the-sandbox.md) account.
