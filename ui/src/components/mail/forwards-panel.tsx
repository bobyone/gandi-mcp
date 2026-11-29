// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import Button from "react-bootstrap/Button";
import Spinner from "react-bootstrap/Spinner";
import Table from "react-bootstrap/Table";
import { useTranslation } from "react-i18next";
import type { MailForward, Page } from "../../api/mail";
import { Pager } from "../pager";

export interface ForwardsPanelProps {
  /** Null while loading or when the forwards could not be read. */
  readonly listing: Page<MailForward> | null;
  readonly loading: boolean;
  readonly readOnly: boolean;
  readonly busy: boolean;
  readonly onPage: (page: number) => void;
  readonly onAdd: () => void;
  readonly onEdit: (forward: MailForward) => void;
  readonly onDelete: (forward: MailForward) => void;
}

/** The mail forwards of the domain, their addresses shown as text only. */
export function ForwardsPanel(props: ForwardsPanelProps) {
  const { listing, loading, readOnly, busy } = props;
  const { t } = useTranslation();
  return (
    <section className="mt-4" aria-labelledby="mail-forwards-title">
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
        <h2 id="mail-forwards-title" className="h5 mb-0">
          {t("mail.forwards")}
        </h2>
        {!readOnly && (
          <Button variant="outline-primary" size="sm" disabled={busy} onClick={props.onAdd}>
            {t("action.addForward")}
          </Button>
        )}
      </div>
      {loading ? (
        <div role="status">
          <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
          {t("mail.forwardsLoading")}
        </div>
      ) : listing === null ? null : listing.items.length === 0 && listing.page <= 1 ? (
        <p>{t("mail.forwardsEmpty")}</p>
      ) : (
        <>
          <Table responsive hover className="align-middle">
            <thead>
              <tr>
                <th scope="col">{t("field.forwardSource")}</th>
                <th scope="col">{t("field.destinations")}</th>
                {!readOnly && (
                  <th scope="col">
                    <span className="visually-hidden">{t("column.actions")}</span>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {listing.items.map((item) => {
                const label = { source: item.source };
                return (
                  <tr key={item.reference}>
                    <th scope="row" className="text-break">
                      {item.source}
                    </th>
                    <td className="text-break">
                      {item.destinations.map((destination) => (
                        <div key={destination}>{destination}</div>
                      ))}
                    </td>
                    {!readOnly && (
                      <td className="text-end text-nowrap">
                        <Button
                          variant="outline-secondary"
                          size="sm"
                          className="me-2"
                          disabled={busy}
                          aria-label={t("action.editForwardFor", label)}
                          onClick={() => {
                            props.onEdit(item);
                          }}
                        >
                          {t("action.edit")}
                        </Button>
                        <Button
                          variant="outline-danger"
                          size="sm"
                          disabled={busy}
                          aria-label={t("action.deleteForwardFor", label)}
                          onClick={() => {
                            props.onDelete(item);
                          }}
                        >
                          {t("action.delete")}
                        </Button>
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </Table>
          <Pager
            listing={{ ...listing, shown: listing.items.length }}
            label={t("pagination.forwards")}
            onPage={props.onPage}
          />
        </>
      )}
    </section>
  );
}
