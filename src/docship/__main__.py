from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__
from .deploy import deploy, plan
from .exceptions import DockshipException
from .rendering import SiteOptions, render_shared, render_site
from .validation import (
    validate_email,
    validate_server_name,
    validate_size,
    validate_timeout,
    validate_upstream,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docship",
        description="Put an app (e.g. a Docker container) behind Nginx with HTTPS.",
    )
    parser.add_argument(
        "--version",
        "-v",
        action="version",
        version=f"docship: {__version__}",
        help="show the docship version and exit",
    )

    subparsers = parser.add_subparsers(
        title="Commands", dest="command", metavar="{deploy}"
    )

    deploy_parser = subparsers.add_parser(
        "deploy",
        help="Deploy an application to a server",
        description="Create an Nginx reverse proxy for an application and "
        "enable HTTPS with Let's Encrypt.",
    )
    deploy_parser.add_argument(
        "--name",
        "-n",
        required=True,
        help="the domain the site is served on, e.g. api.example.com",
    )
    deploy_parser.add_argument(
        "--address",
        "-a",
        required=True,
        help="where the application listens, e.g. http://localhost:8000, "
        "localhost:8000 or just 8000",
    )

    https = deploy_parser.add_argument_group("HTTPS")
    https.add_argument(
        "--email",
        "-e",
        help="email for Let's Encrypt; when given, Certbot runs without prompts",
    )
    https.add_argument(
        "--no-ssl",
        action="store_true",
        help="serve plain HTTP only and skip Certbot",
    )
    https.add_argument(
        "--hsts",
        action="store_true",
        help="send Strict-Transport-Security (browsers will refuse plain HTTP "
        "for this domain for a long time; only use when HTTPS will stay)",
    )

    proxy = deploy_parser.add_argument_group("proxy")
    proxy.add_argument(
        "--max-body-size",
        default="10m",
        help="largest request body accepted, e.g. 512k, 100m, 0 for no limit "
        "(default: %(default)s)",
    )
    proxy.add_argument(
        "--timeout",
        default="60s",
        help="upstream connect/read/send timeout (default: %(default)s)",
    )
    proxy.add_argument(
        "--no-security-headers",
        action="store_true",
        help="don't add X-Frame-Options and the other security headers "
        "(e.g. if the app must be embedded in iframes on other sites)",
    )

    deploy_parser.add_argument(
        "--force",
        "-f",
        action="store_true",
        help="overwrite an existing site configuration with the same name",
    )
    deploy_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the generated configuration and planned steps, change nothing",
    )
    return parser


def run_deploy(args: argparse.Namespace) -> None:
    if args.hsts and args.no_ssl:
        raise DockshipException("--hsts cannot be used with --no-ssl.")
    if args.email and args.no_ssl:
        raise DockshipException("--email is only used for HTTPS; drop --no-ssl.")

    options = SiteOptions(
        server_name=validate_server_name(args.name),
        upstream=validate_upstream(args.address),
        max_body_size=validate_size(args.max_body_size),
        proxy_timeout=validate_timeout(args.timeout),
        security_headers=not args.no_security_headers,
    )
    email = validate_email(args.email) if args.email else None
    ssl = not args.no_ssl

    if args.dry_run:
        print("# Dry run: nothing will be changed.\n# Steps:")
        print("\n".join(f"#{line}" for line in plan(options, ssl=ssl).splitlines()))
        print("\n# /etc/nginx/conf.d/docship.conf")
        print(render_shared())
        print(f"# /etc/nginx/sites-available/{options.server_name}")
        print(render_site(options), end="")
        return

    print(f"Deploying {options.server_name} -> {options.upstream}")
    deploy(options, ssl=ssl, email=email, hsts=args.hsts, force=args.force)
    print("Deployment successful!")


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 1

    try:
        if args.command == "deploy":
            run_deploy(args)
    except DockshipException as exc:
        print(f"error: {exc.message}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
