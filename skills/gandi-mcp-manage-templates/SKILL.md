---
name: gandi-mcp-manage-templates
description: List, inspect, create, edit, delete or apply Gandi configuration templates and track template dispatches.
---

<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Manage configuration templates

Select the Gandi account, use `template_list` to identify a configuration
template, and use `template_details` for metadata. When the user needs to
see full settings, direct them to the "Templates" screen of the Gandi App.

Use `template_create` and `template_update` for changes. A settings edit
replaces the complete settings document. Ask the user to enter the
configuration in the App or in the private confirmation form. Keep
mailbox logins and settings out of the conversation.

Use `template_delete` or `template_apply` only at the user's request.
When the server returns a pending confirmation, wait for the user to
reply on the confirmation channel and resume with the same arguments
and the confirmation identifier.

Use `template_dispatch_status` on the same account with the returned
dispatch identifier. Recheck a pending or running dispatch on request.
Report failed tasks and successful tasks separately. A failed or
ambiguous result requires checking the domain settings before attempting
another application.
