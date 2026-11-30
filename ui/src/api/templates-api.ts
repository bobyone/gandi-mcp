// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import type { PendingConfirmation } from "./pending-confirmation";

export interface TemplateSummary {
  readonly id: string;
  readonly name: string;
  readonly editable: boolean;
}

export interface TemplateDraft {
  readonly name: string;
  readonly description: string;
  readonly settings: string;
}

export type TemplateDetails = TemplateSummary & TemplateDraft;

export type TemplateChanges = Omit<TemplateDraft, "settings"> & { readonly settings?: string };

export type DispatchState = "pending" | "running" | "done" | "failed";

export interface TemplateDispatch {
  readonly state: DispatchState;
  readonly tasks: Readonly<Record<string, DispatchState>>;
}

export interface TemplatesApi {
  list(account: string, page: number): Promise<{ items: TemplateSummary[]; hasNext: boolean }>;
  details(account: string, id: string): Promise<TemplateDetails>;
  save(account: string, id: string | null, draft: TemplateChanges): Promise<void>;
  remove(account: string, id: string, confirmationId?: string): Promise<PendingConfirmation | null>;
  apply(
    account: string,
    id: string,
    domain: string,
    confirmationId?: string,
  ): Promise<PendingConfirmation | { dispatchId: string }>;
  dispatch(account: string, id: string): Promise<TemplateDispatch>;
}
