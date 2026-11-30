<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 34. Browse Web Hosting through the existing read tools

## Status

Accepted for issue #40.

## Context

ADR 30 introduced pure MCP reads for Web Hosting instances and virtual hosts.
The MCP App needs to browse those resources without duplicating account
selection and response filtering on the server.

## Decision

Use the Adapter pattern to implement `WebHostingApi` over the existing MCP
read tools. The adapter sends the selected account and resource identifiers
and projects the server's allowlisted result to the display fields. A malformed
or mismatched response fails the read. The screen uses the existing Bootstrap
components and shared pager. Changing accounts, selections or pages unmounts
their previous result panels.

## Alternatives

- App-specific tools could display additional fields and would require another
  server interface and new access guarantees.
- Loading every virtual host upfront would avoid a separate pagination control
  and would issue more requests than a user needs to browse a single instance.

## Consequences

The tab uses the existing account and token permissions, including read-only
accounts. Data lives in memory while its UI panel is active. Writes continue
through the pure MCP tools. The tab requires no new configuration or dependency.
