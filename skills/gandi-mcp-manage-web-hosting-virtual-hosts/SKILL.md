---
name: gandi-mcp-manage-web-hosting-virtual-hosts
description: Create or delete a virtual host on a Gandi Web Hosting instance, or purge its cache. Use when a user asks to add or remove a virtual host or clear its cached responses.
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

Read [the how-to](../../docs/how-to/manage-web-hosting-virtual-hosts.md) for
the scope of these operations.
