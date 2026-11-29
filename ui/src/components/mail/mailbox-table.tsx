// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import Button from "react-bootstrap/Button";
import Table from "react-bootstrap/Table";
import { useTranslation } from "react-i18next";
import type { Mailbox, MailOffer } from "../../api/mail";
import { formatDate } from "../domains/format";

export interface MailboxTableProps {
  readonly mailboxes: readonly Mailbox[];
  readonly offer: MailOffer;
  readonly readOnly: boolean;
  readonly busy: boolean;
  readonly onEdit: (mailbox: Mailbox) => void;
  readonly onPassword: (mailbox: Mailbox) => void;
  readonly onPurge: (mailbox: Mailbox) => void;
  readonly onDelete: (mailbox: Mailbox) => void;
}

/** The mailboxes of a page, their addresses shown as text only. */
export function MailboxTable(props: MailboxTableProps) {
  const { mailboxes, offer, readOnly, busy } = props;
  const { t, i18n } = useTranslation();
  const percent = new Intl.NumberFormat(i18n.language, {
    style: "percent",
    maximumFractionDigits: 0,
  });
  const none = t("details.none");
  const onOff = (value: boolean | null) =>
    value === null ? none : value ? t("value.on") : t("value.off");
  return (
    <Table responsive hover className="align-middle">
      <thead>
        <tr>
          <th scope="col">{t("field.address")}</th>
          <th scope="col">{t("field.mailboxType")}</th>
          <th scope="col">{t("column.spaceUsed")}</th>
          <th scope="col">{t("column.expiry")}</th>
          <th scope="col">{t("column.autorenew")}</th>
          <th scope="col">{t("field.responder")}</th>
          {!readOnly && (
            <th scope="col">
              <span className="visually-hidden">{t("column.actions")}</span>
            </th>
          )}
        </tr>
      </thead>
      <tbody>
        {mailboxes.map((item) => {
          const label = { address: item.address };
          const used =
            item.quota !== null && item.quota > 0 && item.quotaUsed !== null
              ? percent.format(item.quotaUsed / item.quota)
              : none;
          return (
            <tr key={item.reference}>
              <th scope="row" className="text-break">
                {item.address}
              </th>
              <td>{item.mailboxType ?? none}</td>
              <td>{used}</td>
              <td>{formatDate(item.expiresAt, i18n.language) ?? none}</td>
              <td>{onOff(item.autorenew)}</td>
              <td>{onOff(item.responder?.active ?? null)}</td>
              {!readOnly && (
                <td className="text-end text-nowrap">
                  <Button
                    variant="outline-secondary"
                    size="sm"
                    className="me-2"
                    disabled={busy}
                    aria-label={t("action.editMailboxFor", label)}
                    onClick={() => {
                      props.onEdit(item);
                    }}
                  >
                    {t("action.edit")}
                  </Button>
                  <Button
                    variant="outline-secondary"
                    size="sm"
                    className="me-2"
                    disabled={busy}
                    aria-label={t("action.passwordFor", label)}
                    onClick={() => {
                      props.onPassword(item);
                    }}
                  >
                    {t("action.password")}
                  </Button>
                  {offer === "legacy" && (
                    <Button
                      variant="outline-warning"
                      size="sm"
                      className="me-2"
                      disabled={busy}
                      aria-label={t("action.purgeFor", label)}
                      onClick={() => {
                        props.onPurge(item);
                      }}
                    >
                      {t("action.purge")}
                    </Button>
                  )}
                  <Button
                    variant="outline-danger"
                    size="sm"
                    disabled={busy}
                    aria-label={t("action.deleteMailboxFor", label)}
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
  );
}
