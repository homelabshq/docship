"""Rendering of the nginx configuration templates in docship/templates/.

Templates use ``{{name}}`` placeholders, because nginx syntax already uses
both ``$`` and ``{}``. Values must be validated (see validation.py) before
they are rendered.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from importlib.resources import files

_PLACEHOLDER_RE = re.compile(r"\{\{(\w+)\}\}")


@dataclass(frozen=True)
class SiteOptions:
    """Validated settings for one proxied site."""

    server_name: str
    upstream: str
    max_body_size: str = "10m"
    proxy_timeout: str = "60s"
    security_headers: bool = True


def load_template(name: str) -> str:
    """Return the text of a bundled template."""
    return (files(__package__) / "templates" / name).read_text(encoding="utf-8")


def render(template: str, **values: str) -> str:
    """Fill every ``{{name}}`` placeholder; unknown or unused names are errors."""
    used = set()

    def substitute(match: re.Match) -> str:
        key = match.group(1)
        if key not in values:
            raise KeyError(f"No value for template placeholder {key!r}")
        used.add(key)
        return values[key]

    result = _PLACEHOLDER_RE.sub(substitute, template)
    unused = set(values) - used
    if unused:
        raise KeyError(f"Unused template values: {sorted(unused)}")
    return result


def render_site(options: SiteOptions) -> str:
    """Render the server block for a site."""
    if options.security_headers:
        headers = load_template("security_headers.conf")
    else:
        headers = "    # Security headers disabled with --no-security-headers.\n"
    return render(
        load_template("site.conf"),
        server_name=options.server_name,
        upstream=options.upstream,
        max_body_size=options.max_body_size,
        proxy_timeout=options.proxy_timeout,
        security_headers=headers,
    )


def render_shared() -> str:
    """Render the http-level snippet shared by all docship sites."""
    return load_template("docship.conf")
