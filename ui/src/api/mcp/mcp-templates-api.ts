// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import type { PendingConfirmation } from "../pending-confirmation";
import type {
  DispatchState,
  TemplateDetails,
  TemplateDispatch,
  TemplateChanges,
  TemplateSummary,
  TemplatesApi,
} from "../templates-api";
import { callTool, pendingOf, type ToolCaller } from "./tool-caller";

const PAGE_SIZE = 25;

function object(value: unknown): Record<string, unknown> {
  if (value === null || typeof value !== "object" || Array.isArray(value)) throw new Error();
  return value as Record<string, unknown>;
}

function text(value: unknown): string {
  if (typeof value !== "string") throw new Error();
  return value;
}

function summary(value: unknown): TemplateSummary {
  const item = object(value);
  const id = text(item.id);
  return {
    id,
    name: typeof item.name === "string" ? item.name : id,
    editable: item.editable === true,
  };
}

function state(value: unknown): DispatchState {
  if (value === "pending" || value === "running" || value === "done" || value === "failed") {
    return value;
  }
  throw new Error();
}

export class McpTemplatesApi implements TemplatesApi {
  constructor(private readonly caller: ToolCaller) {}

  async list(account: string, page: number) {
    const result = await this.call("template_list", { account, page, per_page: PAGE_SIZE });
    if (!Array.isArray(result.untrusted_data)) throw new Error();
    const items = (result.untrusted_data as unknown[]).map(summary);
    const hasNext =
      typeof result.total_count === "number"
        ? page * PAGE_SIZE < result.total_count
        : items.length === PAGE_SIZE;
    return { items, hasNext };
  }

  async details(account: string, id: string): Promise<TemplateDetails> {
    const result = await this.call("app_template_details", { account, template_id: id });
    const item = object(result.untrusted_data);
    return {
      ...summary(item),
      description: typeof item.description === "string" ? item.description : "",
      settings: JSON.stringify(item.payload ?? {}, null, 2),
    };
  }

  async save(account: string, id: string | null, draft: TemplateChanges): Promise<void> {
    await this.call(id === null ? "app_template_create" : "app_template_update", {
      account,
      ...draft,
      ...(id === null ? {} : { template_id: id }),
    });
  }

  async remove(
    account: string,
    id: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | null> {
    return pendingOf(
      await this.call("template_delete", {
        account,
        template_id: id,
        ...(confirmationId === undefined ? {} : { confirmation_id: confirmationId }),
      }),
    );
  }

  async apply(account: string, id: string, domain: string, confirmationId?: string) {
    const result = await this.call("template_apply", {
      account,
      template_id: id,
      domain,
      ...(confirmationId === undefined ? {} : { confirmation_id: confirmationId }),
    });
    return pendingOf(result) ?? { dispatchId: text(object(result.untrusted_data).dispatch_id) };
  }

  async dispatch(account: string, id: string): Promise<TemplateDispatch> {
    const result = await this.call("template_dispatch_status", { account, dispatch_id: id });
    const item = object(result.untrusted_data);
    const tasks = Object.fromEntries(
      Object.entries(object(item.tasks)).map(([key, value]) => [key, state(value)]),
    );
    return { state: state(item.state), tasks };
  }

  private call(name: string, args: Record<string, unknown>) {
    return callTool(this.caller, name, args, (message) => new Error(message));
  }
}
