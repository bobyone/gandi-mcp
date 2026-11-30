# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later


class OrganizationDeletionConflictError(Exception):
    """Gandi refused to delete an organization or a customer in its current state."""
