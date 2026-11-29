// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import Button from "react-bootstrap/Button";
import Spinner from "react-bootstrap/Spinner";
import Table from "react-bootstrap/Table";
import { useTranslation } from "react-i18next";
import { FREE_SLOT, type MailboxSlot, type MailOffer } from "../../api/mail";
import { formatDate, formatPrice } from "../domains/format";

export interface SlotsPanelProps {
  /** Null while loading or when the slots could not be read. */
  readonly slots: readonly MailboxSlot[] | null;
  readonly loading: boolean;
  readonly offer: MailOffer;
  readonly readOnly: boolean;
  readonly busy: boolean;
  readonly onRefund: (slot: MailboxSlot) => void;
}

/** Whether a slot of the legacy offer can be given back now. */
export function isRefundable(slot: MailboxSlot): boolean {
  return slot.state === FREE_SLOT && slot.refundable === true;
}

/** The mailbox slots the domain can use; buying and renewing are done at Gandi (ADR 23). */
export function SlotsPanel(props: SlotsPanelProps) {
  const { slots, loading, offer, readOnly, busy } = props;
  const { t, i18n } = useTranslation();
  const none = t("details.none");
  const refunds = offer === "legacy" && !readOnly;
  return (
    <section className="mt-4" aria-labelledby="mail-slots-title">
      <h2 id="mail-slots-title" className="h5">
        {t("mail.slots")}
      </h2>
      <p className="text-body-secondary">{t("mail.ordersAtGandi")}</p>
      {loading ? (
        <div role="status">
          <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
          {t("mail.slotsLoading")}
        </div>
      ) : slots === null ? null : slots.length === 0 ? (
        <p>{t("mail.slotsEmpty")}</p>
      ) : (
        <Table responsive hover className="align-middle">
          <thead>
            <tr>
              <th scope="col">{t("field.mailboxType")}</th>
              {offer === "legacy" && <th scope="col">{t("column.status")}</th>}
              <th scope="col">{t("column.expiry")}</th>
              {offer === "legacy" && <th scope="col">{t("column.refund")}</th>}
              {refunds && (
                <th scope="col">
                  <span className="visually-hidden">{t("column.actions")}</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {slots.map((slot) => {
              const refund =
                slot.refund !== null
                  ? formatPrice(Number(slot.refund.amount), slot.refund.currency, i18n.language)
                  : null;
              return (
                <tr key={slot.slotId}>
                  <th scope="row">{slot.mailboxType ?? none}</th>
                  {offer === "legacy" && (
                    <td>
                      {slot.state === null
                        ? none
                        : slot.state === FREE_SLOT
                          ? t("status.slotFree")
                          : t("status.slotUsed")}
                    </td>
                  )}
                  <td>{formatDate(slot.expiresAt, i18n.language) ?? none}</td>
                  {offer === "legacy" && <td>{refund ?? none}</td>}
                  {refunds && (
                    <td className="text-end text-nowrap">
                      {isRefundable(slot) && (
                        <Button
                          variant="outline-danger"
                          size="sm"
                          disabled={busy}
                          aria-label={t("action.refundFor", { type: slot.mailboxType ?? none })}
                          onClick={() => {
                            props.onRefund(slot);
                          }}
                        >
                          {t("action.refund")}
                        </Button>
                      )}
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </Table>
      )}
    </section>
  );
}
