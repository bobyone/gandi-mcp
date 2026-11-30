// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later

function displayName(type: "language" | "region", code: string, language: string): string {
  try {
    return new Intl.DisplayNames([language], { type, fallback: "code" }).of(code) ?? code;
  } catch {
    return code;
  }
}

/** The name of a Gandi language (`zh-hans`) in the user's language, by the library. */
export function languageName(code: string, language: string): string {
  return displayName("language", code, language);
}

/** The name of a country (ISO 3166-1 code) in the user's language, by the library. */
export function countryName(code: string, language: string): string {
  return displayName("region", code, language);
}
