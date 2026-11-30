<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Manage Web Hosting virtual hosts

1. [Add a writable Gandi account](add-a-gandi-account.md) with a Personal
   Access Token that can change the Web Hosting instance. Omit the
   `account` parameter to use the default account.
2. [Find the instance identifier](read-web-hosting.md). Pass it as
   `instance_id` and pass the virtual host's domain name as `virtual_host`.
   Internationalized domain names are accepted.
3. To create a virtual host, use `web_hosting_virtual_host_create`. Gandi
   accepts the request asynchronously. Check its status with
   `web_hosting_virtual_host_details`. Configure DNS or applications
   separately when needed.
4. To delete a virtual host, use `web_hosting_virtual_host_delete`. Verify
   the account, instance identifier and domain name shown in the server's
   confirmation prompt before approving the deletion.
5. To purge the cached responses of a virtual host, use
   `web_hosting_virtual_host_cache_purge`. Verify the account, instance
   identifier and domain name in the confirmation prompt. The tool reports
   completion when Gandi confirms the purge.
6. To change the HTTPS strategy, use
   `web_hosting_virtual_host_https_strategy_update` with `https_strategy`
   set to `HTTP_only`, `allow_HTTP_and_HTTPS` or `redirect_HTTP_to_HTTPS`.
   Verify the account, instance identifier, domain name and strategy in the
   server's confirmation prompt. Gandi requires a certificate for HTTPS.

The integration tests use simulated responses based on the
[Gandi Web Hosting API](https://api.gandi.net/docs/simplehosting/).
The public sandbox reference omits Web Hosting.
