<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# gandi-mcp

Manage your [Gandi](https://www.gandi.net) domains, DNS, email, certificates,
hosting and billing from your AI assistant.

`gandi-mcp` is a local MCP server (personal mode, `stdio`) for Windows, macOS
and Linux. Use its tools from conversation or
[open the MCP App in a compatible host](docs/how-to/open-the-gandi-app.md).
The server covers the Gandi public API v5. Your Personal Access Token stays
in your operating system keyring and never reaches the model.

> **Status: pre-alpha.** Manage accounts, domains, DNS, mail, certificates,
> organizations and configuration templates, and consult billing and Web
> Hosting resources. Create and delete Web Hosting virtual hosts, change
> their HTTPS strategy and purge their caches. See
> [ADR 1](docs/decisions/0001-project-framing.md) for the delivery plan.

## Documentation

- [Quick-start](docs/quick-start.md)
- [Architecture](docs/architecture.md)
- How-to guides: [add a Gandi account](docs/how-to/add-a-gandi-account.md),
  [use the Gandi sandbox](docs/how-to/use-the-sandbox.md),
  [manage your domains](docs/how-to/manage-domains.md),
  [buy or renew a domain](docs/how-to/buy-or-renew-a-domain.md),
  [manage your DNS records](docs/how-to/manage-dns-records.md),
  [export and import a zone](docs/how-to/export-and-import-a-zone.md),
  [set up zone transfers](docs/how-to/set-up-zone-transfers.md),
  [manage your mailboxes](docs/how-to/manage-mailboxes.md),
  [manage your SSL certificates](docs/how-to/manage-certificates.md),
  [read the billing](docs/how-to/read-the-billing.md),
  [manage organizations and customers](docs/how-to/manage-organizations.md),
  [manage configuration templates](docs/how-to/manage-configuration-templates.md),
  [read Web Hosting resources](docs/how-to/read-web-hosting.md),
  [manage Web Hosting virtual hosts](docs/how-to/manage-web-hosting-virtual-hosts.md),
  [add a Gandi operation](docs/how-to/add-an-operation.md),
  [run the checks](docs/how-to/run-the-checks.md),
  [build and test the MCP App](docs/how-to/build-the-ui.md),
  [add a language](docs/how-to/add-a-language.md),
  [configure the assistant guard](docs/how-to/configure-the-assistant-guard.md)
- [Glossary](docs/glossary.md)
- [Architecture decision records](docs/decisions/)
- [Entry points and guarantees](docs/security/entry-points.md)
- Privacy: [records of processing](docs/privacy/records-of-processing.md),
  privacy policy (draft): [French, authoritative](docs/privacy/privacy-policy.fr.md),
  [English](docs/privacy/privacy-policy.md)
- [Changelog](CHANGELOG.md)

## Contributing

Contributions are welcome: read [CONTRIBUTING.md](CONTRIBUTING.md) and the
[code of conduct](CODE_OF_CONDUCT.md). Report vulnerabilities privately as
described in [SECURITY.md](SECURITY.md).

## License

`GPL-2.0-or-later`; see [LICENSE](LICENSE). The project follows the
[REUSE](https://reuse.software) specification.
