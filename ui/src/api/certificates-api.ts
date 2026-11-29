// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import type { Certificate, CertificatePage, DcvParameters } from "./certificate";

/**
 * Certificate reads offered to the MCP App. Every operation rejects with a
 * `CertificatesError` carrying a message for the user. The screen is read-only:
 * changes and orders stay in the conversation.
 */
export interface CertificatesApi {
  /** A page of certificates, sorted by end date; `status` filters them. */
  certificates(
    account: string,
    page: number,
    perPage: number,
    status?: string,
  ): Promise<CertificatePage>;
  certificate(account: string, id: string): Promise<Certificate>;
  /** What to publish to prove control of its names (changes nothing at Gandi). */
  dcvParameters(account: string, id: string): Promise<DcvParameters>;
}
