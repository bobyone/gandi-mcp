# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate a complete configuration template payload from a private editor."""

import json
import unicodedata
from typing import Annotated, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from gandi_mcp.confirmation.private.private_input import MAX_PRIVATE_LENGTH
from gandi_mcp.domains.domain_name import DomainName, HostLabel
from gandi_mcp.domains.exceptions import InvalidDomainInputError, InvalidDomainNameError
from gandi_mcp.domains.write_values import RedirectionUrl
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.livedns.exceptions import InvalidRecordError
from gandi_mcp.livedns.record import MAX_VALUES, Record
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.exceptions import InvalidAddressError
from gandi_mcp.templates.exceptions import InvalidTemplateInputError

MAX_TEMPLATE_TEXT = 280


class _Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class _Record(_Settings):
    name: str
    type: str
    values: Annotated[list[str], Field(min_length=1, max_length=MAX_VALUES)]
    ttl: int | None = None


class _Dns(_Settings):
    default: Literal[True] | None = None
    records: Annotated[list[_Record], Field(min_length=1, max_length=500)] | None = None


class _Nameservers(_Settings):
    service: Literal["livedns", "custom"]
    addresses: Annotated[list[str], Field(max_length=13)]


class _Redirection(_Settings):
    type: Literal["cloak", "http301", "http302"]
    url: str
    host: str | None = None
    override: bool = False
    protocol: Literal["http", "https", "httpsonly"] | None = None


class _Redirections(_Settings):
    values: Annotated[list[_Redirection], Field(max_length=100)]


class _Mailbox(_Settings):
    login: str


class _Mailboxes(_Settings):
    values: Annotated[list[_Mailbox], Field(max_length=2)]


class _Payload(_Settings):
    dns: _Dns | None = Field(None, alias="dns:records")
    nameservers: _Nameservers | None = Field(None, alias="domain:nameservers")
    redirections: _Redirections | None = Field(None, alias="domain:webredirs")
    mailboxes: _Mailboxes | None = Field(None, alias="domain:mailboxes")


def _unique(values: list[str]) -> None:
    if len(set(values)) != len(values):
        raise InvalidTemplateInputError("Configuration template settings contain duplicates")


def _dns_body(settings: _Dns) -> JsonValue:
    if settings.default is True and settings.records is None:
        return {"default": True}
    if settings.default is not None or settings.records is None:
        raise InvalidTemplateInputError("Select default DNS records or provide custom records")
    records = [Record.of(r.name, r.type, r.values, r.ttl) for r in settings.records]
    _unique([f"{record.name.value}:{record.type.value}" for record in records])
    result: list[JsonValue] = []
    for record in records:
        item: dict[str, JsonValue] = {
            "name": record.name.value,
            "type": record.type.value,
            "values": [value.value for value in record.values],
        }
        if record.ttl is not None:
            item["ttl"] = record.ttl.seconds
        result.append(item)
    return {"records": result}


def _nameserver_body(settings: _Nameservers) -> JsonValue:
    addresses = [DomainName(host).value for host in settings.addresses]
    _unique(addresses)
    if settings.service == "livedns" and addresses:
        raise InvalidTemplateInputError("LiveDNS chooses its own nameservers")
    if settings.service == "custom" and not addresses:
        raise InvalidTemplateInputError("Custom delegation needs at least one nameserver")
    return {"service": settings.service, "addresses": list(addresses)}


def _redirection_body(settings: _Redirections) -> JsonValue:
    values: list[JsonValue] = []
    for redirection in settings.values:
        item = cast("dict[str, JsonValue]", redirection.model_dump(exclude_none=True))
        item["url"] = RedirectionUrl(redirection.url).value
        if redirection.host is not None:
            item["host"] = HostLabel(redirection.host).value
        values.append(item)
    return {"values": values}


def _mailbox_body(settings: _Mailboxes) -> JsonValue:
    logins = [
        Address(mailbox.login, DomainName("example.invalid")).local_part
        for mailbox in settings.values
    ]
    _unique([login.lower() for login in logins])
    return {"values": [{"login": login} for login in logins]}


def _object(pairs: list[tuple[str, JsonValue]]) -> dict[str, JsonValue]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InvalidTemplateInputError("Configuration template settings contain duplicate fields")
    return result


def payload_from_text(text: str) -> dict[str, JsonValue]:
    """Read a bounded settings document. Private field values never appear in errors."""
    if len(text) > MAX_PRIVATE_LENGTH:
        raise InvalidTemplateInputError("Configuration template settings exceed the size limit")
    try:
        settings = _Payload.model_validate(json.loads(text, object_pairs_hook=_object))
        result: dict[str, JsonValue] = {}
        if settings.dns is not None:
            result["dns:records"] = _dns_body(settings.dns)
        if settings.nameservers is not None:
            result["domain:nameservers"] = _nameserver_body(settings.nameservers)
        if settings.redirections is not None:
            result["domain:webredirs"] = _redirection_body(settings.redirections)
        if settings.mailboxes is not None:
            result["domain:mailboxes"] = _mailbox_body(settings.mailboxes)
    except (
        ValidationError,
        json.JSONDecodeError,
        RecursionError,
        InvalidRecordError,
        InvalidAddressError,
        InvalidDomainInputError,
        InvalidDomainNameError,
        UnicodeError,
        ValueError,
    ) as error:
        if isinstance(error, InvalidTemplateInputError):
            raise
        raise InvalidTemplateInputError("Invalid configuration template settings") from None
    return result


def template_text(value: str, *, required: bool) -> str:
    """Validate bounded single-line metadata without echoing it."""
    if (
        (required and not value.strip())
        or len(value) > MAX_TEMPLATE_TEXT
        or any(unicodedata.category(character).startswith("C") for character in value)
    ):
        raise InvalidTemplateInputError("Invalid configuration template text")
    return value
