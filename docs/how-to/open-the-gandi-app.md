<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Connect and open the Gandi MCP App

The Gandi server runs locally over standard input and output (stdio). An MCP
App host launches it and renders the interface returned by `open_gandi_app`.
All Gandi operations are also available through MCP tools in conversation.

| Client or surface | Gandi MCP App |
| --- | --- |
| [Claude Desktop, Chat](#claude-desktop-chat) | Confirmed with local server registration |
| [ChatGPT desktop](#chatgpt-desktop) | Documented local plugin route, pending end-to-end verification with gandi-mcp |
| [VS Code with GitHub Copilot](#vs-code-with-github-copilot) | Documented host support, pending end-to-end verification with gandi-mcp |
| [Goose Desktop](#goose-desktop) | Documented host support, pending end-to-end verification with gandi-mcp |
| [MCPJam Inspector](#mcpjam-inspector) | Local MCP App preview |
| Claude Code CLI, IDE extensions and Claude Desktop Code tab | Gandi tools in conversation via the Claude Code plugin |
| Claude Desktop Cowork with the Gandi plugin | Gandi tools in conversation for the local plugin setup reported in [#42](https://github.com/bobyone/gandi-mcp/issues/42). [Cowork also supports interactive connectors](https://support.claude.com/en/articles/13454812-use-interactive-connectors-in-claude) in supported setups. |
| Codex CLI, IDE extension and Codex sessions | Gandi tools in conversation via the Codex plugin |

For Claude Code and Codex installation, see the [quick-start](../quick-start.md#2-register-the-server-in-your-client).
For another host, consult the [MCP Apps host list](https://modelcontextprotocol.io/extensions/apps/overview)
and check whether that surface can launch a local stdio server as well as render
MCP Apps. Hosts that connect only to a remote HTTP endpoint cannot directly
launch this server.

## Before connecting

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) on the
machine that will run the server and verify the command:

```text
uvx --from git+https://github.com/bobyone/gandi-mcp gandi-mcp --version
```

In the examples, the command is `uvx` and the arguments are `--from`,
`git+https://github.com/bobyone/gandi-mcp`, and `gandi-mcp`. If the host
cannot find `uvx`, use the absolute path from `Get-Command uvx` in
PowerShell or `command -v uvx` in a POSIX shell. For a local checkout, use
`uv run --directory <clone> gandi-mcp` after running `uv sync` in the clone.

## Claude Desktop Chat

1. In Claude Desktop, open the Developer settings and edit the local MCP
   configuration, `claude_desktop_config.json`. Merge this entry into
   `mcpServers` if you already have servers configured.

   ```json
   {
     "mcpServers": {
       "gandi": {
         "command": "uvx",
         "args": ["--from", "git+https://github.com/bobyone/gandi-mcp", "gandi-mcp"]
       }
     }
   }
   ```

2. Fully quit and reopen Claude Desktop. In a new Chat, enable the local
   server if prompted and ask **“Open the Gandi app”**.

See the [SDK guide to Claude Desktop setup](https://py.sdk.modelcontextprotocol.io/get-started/real-host/#claude-desktop)
for file locations and logs. A packaged Claude Desktop extension (`.mcpb`)
is planned.

## ChatGPT desktop

1. Clone the [gandi-mcp repository](https://github.com/bobyone/gandi-mcp).
   It contains a local marketplace at `.agents/plugins/marketplace.json`
   and a plugin with the stdio launch command in its root `mcp.json`.
2. In the ChatGPT desktop app, open the clone as a local workspace in
   **Work** mode. Restart the app to discover the marketplace. In
   **Plugins**, select the **Gandi MCP** marketplace and install `gandi-mcp`.
3. Start a Work conversation that runs locally, select the plugin with `@`, and
   ask **“Open the Gandi app”**. Availability depends on the client and
   workspace policy for local plugins.

See OpenAI's [local plugin setup](https://developers.openai.com/plugins/build/plugins#install-a-local-plugin-manually)
and [MCP App UI documentation](https://developers.openai.com/plugins/build/chatgpt-ui).

## VS Code with GitHub Copilot

1. Open a local workspace and select **Copilot** as the session target.
   Run **MCP: Add Server**, choose **Command (stdio)**, enter the launch
   command and name the server `gandi`. Select **Global > Copilot Global**.
   The Copilot user file, `mcp-config.json`, uses this format:

   ```json
   {
     "mcpServers": {
       "gandi": {
         "type": "stdio",
         "command": "uvx",
         "args": ["--from", "git+https://github.com/bobyone/gandi-mcp", "gandi-mcp"],
         "tools": ["*"]
       }
     }
   }
   ```

2. Enable `chat.mcp.apps.enabled` in VS Code settings if needed, review the
   trust prompt, and ask **“Open the Gandi app”** in the Copilot chat.

See Microsoft's [MCP setup](https://code.visualstudio.com/docs/agent-customization/mcp-servers)
and [configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration).

## Goose Desktop

1. Open **Extensions > Add custom extension**. Select **Standard IO**,
   set the ID to `gandi`, name it **Gandi**, and enter the launch command.
   The equivalent entry in Goose's `config.yaml` is:

   ```yaml
   extensions:
     gandi:
       type: stdio
       name: gandi
       display_name: Gandi
       enabled: true
       cmd: uvx
       args: ["--from", "git+https://github.com/bobyone/gandi-mcp", "gandi-mcp"]
   ```

2. Restart Goose Desktop and ask **“Open the Gandi app”** in a new chat.

See the [Goose MCP Apps guide](https://goose-docs.ai/docs/tutorials/building-mcp-apps/)
and [extension configuration](https://goose-docs.ai/docs/guides/config-files/#extensions-configuration).

## MCPJam Inspector

1. Open the [desktop or locally running Inspector](https://docs.mcpjam.com/inspector/connecting-servers).
   Choose **Servers > Add Server**, select **STDIO**, set the name to
   `gandi`, and enter the launch command. If the interface exposes separate
   fields, enter `uvx` as the executable and the three arguments in order.
2. In **Playground**, ask **“Open the Gandi app”** with the server enabled.
   You can also call `open_gandi_app` directly in the tool inspector to
   preview its UI.

## If the App does not show

1. If regular Gandi tools are missing, check the server connection, launch
   command and host logs. Restart the host after changing its configuration.
2. If the tools work, check the surface in the table above and explicitly
   request **“Open the Gandi app”**. If the host reports an error, check that
   it enables MCP Apps for the server and can read the resource
   `ui://gandi/app.html`.
3. To continue in conversation, ask for the operation directly, for example
   **“List my Gandi accounts”**. To set up an account, follow
   [Add a Gandi account](add-a-gandi-account.md).
