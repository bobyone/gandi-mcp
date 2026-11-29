# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Catalogue of the Gandi Certificate API endpoints (https://api.gandi.net/docs/certificate/)."""

from gandi_mcp.gandi.media_type import MediaType
from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.operation_category import OperationCategory

READ = OperationCategory.READ
CERTIFICATES_PATH = ("certificate", "issued-certs")
CERTIFICATE_PATH = (*CERTIFICATES_PATH, "{certificate}")
PAGE = frozenset({"page", "per_page"})
SHARING = frozenset({"sharing_id"})

CERTIFICATES = Endpoint(
    "certificate_list",
    "GET",
    CERTIFICATES_PATH,
    READ,
    PAGE | SHARING | {"cn", "covered_cn", "package", "status", "sort_by"},
)
CERTIFICATE = Endpoint("certificate_details", "GET", CERTIFICATE_PATH, READ)
PACKAGES = Endpoint(
    "certificate_packages",
    "GET",
    ("certificate", "packages"),
    READ,
    PAGE | {"category", "max_domains", "min_domains", "trustlogo", "warranty", "wildcard"},
)
PACKAGE = Endpoint("certificate_package", "GET", ("certificate", "packages", "{package}"), READ)
# Gandi documents that these two routes change nothing: they are reads (POST with a body).
DCV_PARAMETERS = Endpoint("certificate_dcv_parameters", "POST", ("certificate", "dcv_params"), READ)
CERTIFICATE_DCV_PARAMETERS = Endpoint(
    "certificate_dcv_details", "POST", (*CERTIFICATE_PATH, "dcv_params"), READ
)
TAGS = Endpoint("certificate_tags", "GET", (*CERTIFICATE_PATH, "tags"), READ)
# Texts written to the work directory (certificate_download).
CERTIFICATE_TEXT = Endpoint(
    "certificate_text", "GET", (*CERTIFICATE_PATH, "crt"), READ, accept=MediaType.TEXT
)
INTERMEDIATE_FILE = Endpoint(
    "certificate_intermediate_file",
    "GET",
    ("certificate", "pem", "-", "{filename}"),
    READ,
    accept=MediaType.TEXT,
)
INTERMEDIATE = Endpoint(
    "certificate_intermediate_download",
    "GET",
    ("certificate", "pem", "{type}"),
    READ,
    frozenset({"provider"}),
    accept=MediaType.TEXT,
)
