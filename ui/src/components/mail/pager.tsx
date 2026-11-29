// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import Pagination from "react-bootstrap/Pagination";
import { useTranslation } from "react-i18next";
import type { Page } from "../../api/mail";

export interface PagerProps {
  readonly listing: Page<unknown>;
  /** Names the list the pages belong to, for assistive technologies. */
  readonly label: string;
  readonly onPage: (page: number) => void;
}

/** Previous and next pages of a list, with the number of pages when Gandi gives it. */
export function Pager({ listing, label, onPage }: PagerProps) {
  const { t } = useTranslation();
  const { page, perPage, total } = listing;
  const pages = total !== null ? Math.max(1, Math.ceil(total / perPage)) : null;
  const hasNext = pages !== null ? page < pages : listing.items.length === perPage;
  if (page <= 1 && !hasNext) return null;
  return (
    <nav aria-label={label}>
      <Pagination className="flex-wrap align-items-center">
        <Pagination.Prev
          disabled={page <= 1}
          aria-label={t("pagination.previous")}
          onClick={() => {
            onPage(page - 1);
          }}
        />
        <li className="px-3" aria-current="page">
          {pages !== null
            ? t("pagination.pageOf", { page, pages })
            : t("pagination.page", { page })}
        </li>
        <Pagination.Next
          disabled={!hasNext}
          aria-label={t("pagination.next")}
          onClick={() => {
            onPage(page + 1);
          }}
        />
      </Pagination>
    </nav>
  );
}
