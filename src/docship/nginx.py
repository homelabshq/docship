"""Low-level operations on the local nginx installation.

Commands that touch /etc/nginx or system services run through sudo, unless
docship itself already runs as root (e.g. inside a container).
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional

from .exceptions import (
    CertbotNotInstalled,
    CommandError,
    NginxConfigError,
    NginxNotInstalled,
)

SITES_AVAILABLE = Path("/etc/nginx/sites-available")
SITES_ENABLED = Path("/etc/nginx/sites-enabled")
SHARED_CONF = Path("/etc/nginx/conf.d/docship.conf")

# nginx and certbot often live in sbin, which is not always on a user's PATH.
_SEARCH_PATH = os.pathsep.join(
    [os.environ.get("PATH", ""), "/usr/local/sbin", "/usr/sbin", "/sbin", "/snap/bin"]
)


def is_root() -> bool:
    geteuid = getattr(os, "geteuid", None)
    return geteuid is not None and geteuid() == 0


def _privileged(cmd: List[str]) -> List[str]:
    return cmd if is_root() else ["sudo", *cmd]


def find_executable(name: str) -> Optional[str]:
    return shutil.which(name, path=_SEARCH_PATH)


def run(
    cmd: List[str], *, input_text: Optional[str] = None, capture: bool = True
) -> subprocess.CompletedProcess:
    """Run a command with root privileges and raise CommandError on failure.

    With capture=False the command talks to the terminal directly, which is
    needed for interactive tools such as Certbot.
    """
    full = _privileged(cmd)
    try:
        return subprocess.run(
            full, input=input_text, text=True, capture_output=capture, check=True
        )
    except FileNotFoundError as exc:
        raise CommandError(f"Command not found: {full[0]}") from exc
    except subprocess.CalledProcessError as exc:
        detail = ((exc.stderr or "") + (exc.stdout or "")).strip()
        message = f"`{' '.join(full)}` failed with exit code {exc.returncode}"
        raise CommandError(f"{message}:\n{detail}" if detail else message) from exc


def ensure_nginx_installed() -> None:
    if not find_executable("nginx"):
        raise NginxNotInstalled(
            "Nginx is not installed. Install it first, e.g. `sudo apt install nginx`."
        )
    if not SITES_AVAILABLE.is_dir() or not SITES_ENABLED.is_dir():
        raise NginxNotInstalled(
            f"{SITES_AVAILABLE} or {SITES_ENABLED} is missing. docship expects "
            "the Debian/Ubuntu nginx layout."
        )


def ensure_certbot_installed() -> None:
    if not find_executable("certbot"):
        raise CertbotNotInstalled(
            "Certbot is not installed. Install it (e.g. `sudo apt install certbot "
            "python3-certbot-nginx`) or deploy without HTTPS using --no-ssl."
        )


def read_file(path: Path) -> Optional[str]:
    """Return a file's contents, or None if it does not exist."""
    if not path.exists():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except PermissionError:
        return run(["cat", str(path)]).stdout


def write_file(path: Path, content: str) -> None:
    run(["tee", str(path)], input_text=content)


def remove_file(path: Path) -> None:
    run(["rm", "-f", str(path)])


def link_exists(path: Path) -> bool:
    return path.is_symlink() or path.exists()


def enable_site(server_name: str) -> None:
    run(
        [
            "ln",
            "-sfn",
            str(SITES_AVAILABLE / server_name),
            str(SITES_ENABLED / server_name),
        ]
    )


def test_config() -> None:
    """Run `nginx -t`, raising NginxConfigError with nginx's output on failure."""
    try:
        run(["nginx", "-t"])
    except CommandError as exc:
        raise NginxConfigError(exc.message) from exc


def reload() -> None:
    """Reload nginx without dropping connections (start it if it is stopped)."""
    if find_executable("systemctl"):
        run(["systemctl", "reload-or-restart", "nginx"])
    else:
        run(["nginx", "-s", "reload"])


def obtain_certificate(
    server_name: str, email: Optional[str] = None, hsts: bool = False
) -> None:
    """Get a Let's Encrypt certificate and let Certbot enable HTTPS for the site.

    Without an email Certbot runs interactively and asks for one.
    """
    cmd = ["certbot", "--nginx", "-d", server_name, "--redirect"]
    if email:
        cmd += ["--non-interactive", "--agree-tos", "-m", email]
    if hsts:
        cmd.append("--hsts")
    run(cmd, capture=False)
