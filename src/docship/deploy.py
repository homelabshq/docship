"""The `docship deploy` workflow."""

from __future__ import annotations

from typing import Callable, Optional

from . import nginx
from .exceptions import DockshipException, NginxConfigError, SiteExistsError
from .rendering import SiteOptions, render_shared, render_site

Log = Callable[[str], None]


def plan(options: SiteOptions, *, ssl: bool) -> str:
    """Describe what deploy() would do, for --dry-run."""
    name = options.server_name
    steps = [
        f"write {nginx.SHARED_CONF}",
        f"write {nginx.SITES_AVAILABLE / name}",
        f"link it into {nginx.SITES_ENABLED / name}",
        "test the configuration with `nginx -t` (rolling back on failure)",
        "reload nginx",
    ]
    if ssl:
        steps.append(f"run Certbot to enable HTTPS for {name}")
    return "\n".join(f"  {i}. {step}" for i, step in enumerate(steps, 1))


def deploy(
    options: SiteOptions,
    *,
    ssl: bool = True,
    email: Optional[str] = None,
    hsts: bool = False,
    force: bool = False,
    log: Log = print,
) -> None:
    name = options.server_name
    site_path = nginx.SITES_AVAILABLE / name
    link_path = nginx.SITES_ENABLED / name

    # Check every precondition before changing anything on the system.
    log("Checking prerequisites...")
    nginx.ensure_nginx_installed()
    if ssl:
        nginx.ensure_certbot_installed()

    previous_site = nginx.read_file(site_path)
    if previous_site is not None and not force:
        raise SiteExistsError(
            f"{site_path} already exists. Use --force to overwrite it "
            "(Certbot's HTTPS settings in it will be regenerated)."
        )
    link_existed = nginx.link_exists(link_path)
    previous_shared = nginx.read_file(nginx.SHARED_CONF)

    try:
        nginx.test_config()
    except NginxConfigError as exc:
        raise NginxConfigError(
            "The current nginx configuration is already invalid; fix it before "
            f"deploying.\n{exc.message}"
        ) from exc

    shared = render_shared()
    log(f"Writing {site_path}...")
    try:
        if previous_shared != shared:
            nginx.write_file(nginx.SHARED_CONF, shared)
        nginx.write_file(site_path, render_site(options))
        nginx.enable_site(name)
        log("Testing nginx configuration...")
        nginx.test_config()
    except DockshipException:
        log("Rolling back changes...")
        _rollback(
            site_path, previous_site, link_path, link_existed, previous_shared, shared
        )
        raise

    log("Reloading nginx...")
    nginx.reload()
    log(f"http://{name} now proxies to {options.upstream}")

    if ssl:
        log("Requesting an SSL certificate with Certbot...")
        try:
            nginx.obtain_certificate(name, email=email, hsts=hsts)
        except DockshipException as exc:
            raise DockshipException(
                f"{exc.message}\nThe site is live over plain HTTP; fix the issue "
                "above (usually DNS not pointing at this server) and re-run with "
                "--force, or run Certbot yourself."
            ) from exc
        log(f"https://{name} is live.")


def _rollback(
    site_path, previous_site, link_path, link_existed, previous_shared, shared
):
    """Best-effort restore of the files deploy() may have changed."""
    actions = []
    if previous_site is None:
        actions.append(lambda: nginx.remove_file(site_path))
    else:
        actions.append(lambda: nginx.write_file(site_path, previous_site))
    if not link_existed:
        actions.append(lambda: nginx.remove_file(link_path))
    if previous_shared is None:
        actions.append(lambda: nginx.remove_file(nginx.SHARED_CONF))
    elif previous_shared != shared:
        actions.append(lambda: nginx.write_file(nginx.SHARED_CONF, previous_shared))
    for action in actions:
        try:
            action()
        except DockshipException:
            pass
