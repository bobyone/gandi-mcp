<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Manage configuration templates

The **Templates** screen lists the configuration templates of the selected
Gandi account. Select one to read its description and settings. Public
templates can be applied to a domain. Gandi marks editable templates in
the list. A read-only account can list, inspect and track dispatches.

Create a template with a name and a settings document. For example,
this selects LiveDNS and the default DNS records.

```json
{
  "domain:nameservers": {"service": "livedns", "addresses": []},
  "dns:records": {"default": true}
}
```

A settings document can contain the following sections.

- `dns:records` takes either `{"default": true}` or `{"records": [...]}`.
  A record has a `name`, `type`, `values`, and an optional `ttl`.
- `domain:nameservers` takes `service` and `addresses`. Use
  `livedns` with an empty list or `custom` with your nameservers.
- `domain:webredirs` takes `values`. Each redirection has an HTTP(S)
  `url` and a `type` (`http301`, `http302` or `cloak`). You may
  also supply `host`, `override` and `protocol`.
- `domain:mailboxes` takes `values` with up to two distinct objects such
  as `{"login": "contact"}`. Enter the local part only, in the App or
  private confirmation page.

Editing settings replaces the complete settings document. The maximum
size of a settings document is 16,384 characters. To apply a template,
enter the domain and complete the requested confirmation. Keep the
dispatch identifier to resume tracking. A failed dispatch can contain
successful tasks. Review the domain's resulting settings before applying
again after a failure or if Gandi returns an unusable dispatch reference.

With MCP tools, use `template_list`, `template_details`,
`template_create`, `template_update`, `template_delete`, `template_apply`
and `template_dispatch_status`. Creation and settings changes requested
from the conversation collect the document privately. Set
`replace_settings=true` when editing the settings through
`template_update`. An omitted setting leaves the current document in
place when only the name or description changes. Resume a pending
confirmation with its identifier and the original arguments.

The public sandbox documentation does not include the Template API.
[Template API reference](https://api.gandi.net/docs/template/) ·
[Sandbox API reference](https://api.sandbox.gandi.net/docs/)
