"""Validation and normalization of user input.

Everything the user passes on the command line ends up inside an nginx
configuration file and, for the server name, inside a file path under
/etc/nginx. Both are written as root, so every value is checked against a
strict allowlist before it gets anywhere near a template.
"""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit

from .exceptions import ValidationError

# RFC 1123 hostname label: letters, digits and inner hyphens, 1-63 chars.
_LABEL = r"(?!-)[a-z0-9-]{1,63}(?<!-)"
_HOSTNAME_RE = re.compile(rf"^{_LABEL}(\.{_LABEL})*$")

# Upstream hosts may also be Docker service names, which allow underscores.
_UPSTREAM_LABEL = r"(?!-)[A-Za-z0-9_-]{1,63}(?<!-)"
_UPSTREAM_HOST_RE = re.compile(rf"^{_UPSTREAM_LABEL}(\.{_UPSTREAM_LABEL})*$")

# Characters that could break out of an nginx directive or a quoted string.
_UNSAFE_CHARS_RE = re.compile(r"[\s;{}'\"\\$#`]")

_SIZE_RE = re.compile(r"^\d+[kKmMgG]?$")
_TIME_RE = re.compile(r"^\d+(ms|s|m|h)?$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_server_name(server_name: str) -> str:
    """Return the normalized (lower-case) domain, or raise ValidationError.

    The name is used as a file name in /etc/nginx/sites-available, so only a
    plain hostname is accepted: no wildcards, paths, ports or IP addresses.
    """
    name = server_name.strip().lower().rstrip(".")
    if not name or len(name) > 253 or not _HOSTNAME_RE.match(name):
        raise ValidationError(
            f"Invalid server name {server_name!r}: expected a domain name "
            "such as api.example.com."
        )
    return name


def validate_upstream(address: str) -> str:
    """Return a normalized proxy_pass URL for the application, or raise.

    Accepted forms:
      8000                      -> http://127.0.0.1:8000
      localhost:8000            -> http://localhost:8000
      http://app:8000           -> http://app:8000
      https://10.0.0.5:8443/    -> https://10.0.0.5:8443
    """
    raw = address.strip()
    if not raw or _UNSAFE_CHARS_RE.search(raw):
        raise ValidationError(
            f"Invalid address {address!r}: it must not be empty or contain "
            "whitespace, quotes or any of ; { } $ # \\ `"
        )

    if raw.isdigit():
        raw = f"http://127.0.0.1:{raw}"
    elif "://" not in raw:
        raw = f"http://{raw}"

    parts = urlsplit(raw)
    if parts.scheme not in ("http", "https"):
        raise ValidationError(
            f"Invalid address {address!r}: the scheme must be http or https."
        )
    if parts.username or parts.password:
        raise ValidationError(
            f"Invalid address {address!r}: credentials are not allowed in the URL."
        )
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        # With a URI part, proxy_pass rewrites request paths
        # (e.g. /foo -> /apifoo), which is almost never what is wanted.
        raise ValidationError(
            f"Invalid address {address!r}: only scheme, host and port are "
            "supported, e.g. http://localhost:8000."
        )

    try:
        port = parts.port
    except ValueError as exc:
        raise ValidationError(f"Invalid address {address!r}: bad port.") from exc
    if port == 0:
        raise ValidationError(f"Invalid address {address!r}: bad port.")

    host = parts.hostname or ""
    try:
        ip = ipaddress.ip_address(host)
        host = f"[{ip}]" if ip.version == 6 else str(ip)
    except ValueError:
        if not _UPSTREAM_HOST_RE.match(host):
            raise ValidationError(
                f"Invalid address {address!r}: bad host name."
            ) from None

    return f"{parts.scheme}://{host}" + (f":{port}" if port else "")


def validate_size(value: str) -> str:
    """Validate an nginx size such as 10m, 512k or 0 (no limit)."""
    if not _SIZE_RE.match(value):
        raise ValidationError(
            f"Invalid size {value!r}: expected a number with an optional "
            "k, m or g suffix, e.g. 10m."
        )
    return value


def validate_timeout(value: str) -> str:
    """Validate an nginx time value such as 60s or 5m."""
    if not _TIME_RE.match(value) or int(re.sub(r"\D", "", value)) == 0:
        raise ValidationError(
            f"Invalid timeout {value!r}: expected a positive time such as 60s or 5m."
        )
    return value


def validate_email(email: str) -> str:
    """Validate an email address for Let's Encrypt registration."""
    if not _EMAIL_RE.match(email):
        raise ValidationError(f"Invalid email address {email!r}.")
    return email
