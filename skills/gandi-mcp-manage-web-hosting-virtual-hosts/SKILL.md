---
name: gandi-mcp-manage-web-hosting-virtual-hosts
description: Manage virtual hosts on a Gandi Web Hosting instance. Use when a user asks to create or delete a virtual host, change its HTTPS strategy, or purge its cache.
---

# Manage Web Hosting virtual hosts

1. Select the requested writable account, or omit `account` to use the
   default account. Call `web_hosting_instance_list` to find the instance
   identifier when needed.
2. To create a virtual host, call `web_hosting_virtual_host_create` with
   `instance_id` and its domain name under `virtual_host`. Report acceptance
   and use `web_hosting_virtual_host_details` to check its status.
3. To delete a virtual host, verify the account, instance identifier and
   domain name with the user. Call `web_hosting_virtual_host_delete` with
   the same identifiers, and wait for the user to confirm through the
   server's confirmation prompt. If the tool returns
   `confirmation_pending`, repeat the call with the original arguments and
   its `confirmation_id` once the user has answered.
4. To purge a virtual host cache, verify the same target identifiers with
   the user and call `web_hosting_virtual_host_cache_purge`. Follow the
   same server confirmation flow. Report completion once the tool returns
   `status: done`.
5. To change the HTTPS strategy, call
   `web_hosting_virtual_host_https_strategy_update` with the same target
   identifiers and the requested `https_strategy`. Map HTTP only to
   `HTTP_only`, HTTP and HTTPS to `allow_HTTP_and_HTTPS`, and redirection
   to HTTPS to `redirect_HTTP_to_HTTPS`. Follow the server confirmation
   flow and report completion when the tool returns `status: done`.

Read [the how-to](../../docs/how-to/manage-web-hosting-virtual-hosts.md) for
the scope of these operations.
