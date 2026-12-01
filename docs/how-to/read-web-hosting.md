<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Read your Web Hosting resources

## MCP App

1. Open the **Web Hosting** tab and choose a configured account. A read-only
   account with access to the resources is sufficient.
2. Select an instance to see its identifier and status and browse its virtual
   hosts. Use the pagination controls under each list to browse more results.
3. Select a virtual host to inspect its status and HTTPS strategy. Use
   **Retry** if a read fails.

## Pure MCP

1. [Add a Gandi account](add-a-gandi-account.md) with a Personal Access Token
   that can read the Web Hosting resources. A read-only account can use every
   tool in this guide.
2. Use `web_hosting_instance_list` to find the instance identifier. Use
   `web_hosting_instance_details` with that identifier to read its name,
   status, size and dates, when provided by Gandi.
3. Use `web_hosting_virtual_host_list` with the instance identifier to find
   its virtual hosts. Use `web_hosting_virtual_host_details` with the same
   identifier and the virtual host's domain name to read its status and HTTPS
   metadata. Internationalized domain names are accepted.

Every tool accepts an optional account name. Omit it to use the default
account. Both list tools accept `page` (starting at 1) and `per_page` (1–100,
default 25). An empty page is a valid result.

The assistant sees operational metadata. Use the Gandi administration
interface for credentials and connection settings. Gandi's public sandbox
reference omits Web Hosting. The integration tests use simulated responses
based on the [production API reference](https://api.gandi.net/docs/simplehosting/).
