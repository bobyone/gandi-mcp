// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { describe, expect, it, vi } from "vitest";
import { McpTemplatesApi } from "../../src/api/mcp/mcp-templates-api";
import type { ToolCaller } from "../../src/api/mcp/tool-caller";

function caller(...responses: unknown[]) {
  const callServerTool = vi.fn<ToolCaller["callServerTool"]>();
  for (const structuredContent of responses)
    callServerTool.mockResolvedValueOnce({ structuredContent });
  return { api: new McpTemplatesApi({ callServerTool }), callServerTool };
}

describe("McpTemplatesApi", () => {
  it("uses the public list and private read", async () => {
    const item = { id: "template", name: "Starter", editable: true };
    const { api, callServerTool } = caller(
      { untrusted_data: [item], total_count: 50 },
      { untrusted_data: { ...item, description: "Example", payload: {} } },
    );
    expect(await api.list("Personal", 1)).toEqual({ items: [item], hasNext: true });
    expect(await api.details("Personal", "template")).toEqual({
      ...item,
      description: "Example",
      settings: "{}",
    });
    expect(callServerTool).toHaveBeenNthCalledWith(2, {
      name: "app_template_details",
      arguments: { account: "Personal", template_id: "template" },
    });
  });

  it("passes settings to the App-only tool and follows the same confirmation", async () => {
    const { api, callServerTool } = caller(
      { status: "done" },
      { status: "confirmation_pending", confirmation_id: "confirm" },
      { untrusted_data: { dispatch_id: "dispatch" } },
      { untrusted_data: { state: "done", tasks: { "dns:records": "done" } } },
      { status: "confirmation_pending", confirmation_id: "delete" },
      { status: "done" },
    );
    await api.save("Personal", null, { name: "Starter", description: "", settings: "{}" });
    expect(callServerTool).toHaveBeenNthCalledWith(1, {
      name: "app_template_create",
      arguments: { account: "Personal", name: "Starter", description: "", settings: "{}" },
    });
    expect(await api.apply("Personal", "template", "example.net")).toEqual({
      confirmationId: "confirm",
    });
    expect(await api.apply("Personal", "template", "example.net", "confirm")).toEqual({
      dispatchId: "dispatch",
    });
    expect(callServerTool).toHaveBeenNthCalledWith(3, {
      name: "template_apply",
      arguments: {
        account: "Personal",
        template_id: "template",
        domain: "example.net",
        confirmation_id: "confirm",
      },
    });
    expect(await api.dispatch("Personal", "dispatch")).toEqual({
      state: "done",
      tasks: { "dns:records": "done" },
    });
    expect(await api.remove("Personal", "template")).toEqual({ confirmationId: "delete" });
    expect(await api.remove("Personal", "template", "delete")).toBeNull();
  });
});
