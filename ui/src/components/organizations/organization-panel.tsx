// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { useEffect, useState } from "react";
import Button from "react-bootstrap/Button";
import Card from "react-bootstrap/Card";
import Spinner from "react-bootstrap/Spinner";
import { useTranslation } from "react-i18next";
import type { Organization, OrganizationDetails } from "../../api/organization";
import type { OrganizationsApi } from "../../api/organizations-api";
import { CustomersPanel } from "./customers-panel";
import { DetailList } from "./detail-list";

export interface OrganizationPanelProps {
  readonly organizations: OrganizationsApi;
  readonly account: string;
  readonly organizationId: string;
  /** Changes after each change made on the screen, to read the organization again. */
  readonly revision: number;
  readonly busy: boolean;
  readonly onFailure: (reason: unknown) => void;
  readonly onEdit: (organization: OrganizationDetails) => void;
  readonly onDelete: (organization: OrganizationDetails) => void;
  readonly onCreateCustomer: (organization: OrganizationDetails) => void;
  readonly onEditCustomer: (organization: OrganizationDetails, customer: Organization) => void;
  readonly onRemoveCustomer: (
    kind: "deleteCustomer" | "releaseCustomer",
    organization: OrganizationDetails,
    customer: Organization,
  ) => void;
}

/** The details of an organization, its actions and, for a reseller, its customers. */
export function OrganizationPanel(props: OrganizationPanelProps) {
  const { organizations, account, organizationId, revision, busy, onFailure } = props;
  const { t } = useTranslation();
  const [organization, setOrganization] = useState<OrganizationDetails | null>(null);
  const [failedLoad, setFailedLoad] = useState(false);

  useEffect(() => {
    let active = true;
    organizations.organization(account, organizationId).then(
      (found) => {
        if (!active) return;
        setOrganization(found);
        setFailedLoad(false);
      },
      (reason: unknown) => {
        if (!active) return;
        setFailedLoad(true);
        onFailure(reason);
      },
    );
    return () => {
      active = false;
    };
  }, [organizations, account, organizationId, revision, onFailure]);

  if (organization === null) {
    return failedLoad ? null : (
      <div role="status" className="mb-3">
        <Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />
        {t("organizations.detailsLoading")}
      </div>
    );
  }
  return (
    <section aria-labelledby={`organization-${organization.id}`}>
      <Card className="mb-3">
        <Card.Header className="d-flex flex-wrap align-items-center justify-content-between gap-2">
          <h2 id={`organization-${organization.id}`} className="h5 mb-0">
            {organization.name}
          </h2>
          <div className="d-flex flex-wrap gap-2">
            <Button
              variant="outline-primary"
              size="sm"
              disabled={busy}
              onClick={() => {
                props.onEdit(organization);
              }}
            >
              {t("action.edit")}
            </Button>
            <Button
              variant="outline-danger"
              size="sm"
              disabled={busy}
              onClick={() => {
                props.onDelete(organization);
              }}
            >
              {t("action.delete")}
            </Button>
          </div>
        </Card.Header>
        <Card.Body>
          <DetailList organization={organization} />
        </Card.Body>
      </Card>
      {organization.reseller && (
        <CustomersPanel
          organizations={organizations}
          account={account}
          organization={organization}
          revision={revision}
          busy={busy}
          onFailure={onFailure}
          onCreate={() => {
            props.onCreateCustomer(organization);
          }}
          onEdit={(customer) => {
            props.onEditCustomer(organization, customer);
          }}
          onRemove={(kind, customer) => {
            props.onRemoveCustomer(kind, organization, customer);
          }}
        />
      )}
    </section>
  );
}
