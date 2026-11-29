// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
/**
 * Values exchanged with the server about the SSL certificates. The server never
 * returns their contacts nor their PEM texts (ADR 25); everything read from Gandi is
 * untrusted data, shown as text only.
 */

/** The statuses Gandi gives a certificate. */
export const STATUSES = ["pending", "valid", "revoked", "replaced", "replaced_rev", "expired"];

/** The steps of a pending certificate, from 0 (starting) to 5 (delivery). */
export const STEPS = [0, 1, 2, 3, 4, 5];

export interface Certificate {
  readonly id: string;
  /** The common name, in Unicode when Gandi gives it. */
  readonly commonName: string;
  readonly alternativeNames: readonly string[];
  readonly packageName: string | null;
  readonly status: string | null;
  /** The step of a pending certificate (0 to 5). */
  readonly step: number | null;
  readonly dcvMethod: string | null;
  /** ISO 8601 dates, as Gandi gives them. */
  readonly startsAt: string | null;
  readonly endsAt: string | null;
  readonly renewable: boolean | null;
  readonly reissuable: boolean | null;
}

export interface CertificatePage {
  readonly certificates: readonly Certificate[];
  readonly page: number;
  readonly perPage: number;
  readonly total: number | null;
}

/** What to publish to prove control of the names of a certificate. */
export interface DcvParameters {
  readonly method: string | null;
  /** The names to prove. */
  readonly names: readonly string[];
  /** The DNS records to publish (DNS method). */
  readonly records: readonly string[];
  /** What Gandi says to do, as it words it (other methods), when it says it. */
  readonly messages: readonly string[];
}

export class CertificatesError extends Error {
  override readonly name = "CertificatesError";
}
