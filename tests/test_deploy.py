"""Deploy workflow tests against a fake filesystem; no real commands run."""

from pathlib import Path

import pytest

from docship import deploy as deploy_module
from docship import nginx
from docship.exceptions import NginxConfigError, SiteExistsError
from docship.rendering import SiteOptions, render_shared

NAME = "api.example.com"
SITE = nginx.SITES_AVAILABLE / NAME
LINK = nginx.SITES_ENABLED / NAME


class FakeSystem:
    def __init__(self, monkeypatch, files=None, links=(), test_results=None):
        self.files = dict(files or {})
        self.links = set(links)
        self.calls = []
        # Results of successive `nginx -t` runs (True = pass); default all pass.
        self.test_results = list(test_results or [])

        fake = {
            "ensure_nginx_installed": lambda: None,
            "ensure_certbot_installed": lambda: None,
            "read_file": lambda p: self.files.get(Path(p)),
            "write_file": self.write_file,
            "remove_file": self.remove_file,
            "link_exists": lambda p: Path(p) in self.links,
            "enable_site": self.enable_site,
            "test_config": self.test_config,
            "reload": lambda: self.calls.append("reload"),
            "obtain_certificate": self.obtain_certificate,
        }
        for name, func in fake.items():
            monkeypatch.setattr(nginx, name, func)

    def write_file(self, path, content):
        self.files[Path(path)] = content

    def remove_file(self, path):
        self.files.pop(Path(path), None)
        self.links.discard(Path(path))

    def enable_site(self, name):
        self.links.add(nginx.SITES_ENABLED / name)

    def test_config(self):
        self.calls.append("test")
        if self.test_results and not self.test_results.pop(0):
            raise NginxConfigError("nginx: [emerg] bad config")

    def obtain_certificate(self, name, email=None, hsts=False):
        self.calls.append(("certbot", name, email, hsts))


OPTIONS = SiteOptions(server_name=NAME, upstream="http://127.0.0.1:8000")


def run(**kwargs):
    deploy_module.deploy(OPTIONS, log=lambda _: None, **kwargs)


def test_successful_deploy(monkeypatch):
    system = FakeSystem(monkeypatch)
    run(email="ops@example.com", hsts=True)
    assert "proxy_pass http://127.0.0.1:8000;" in system.files[SITE]
    assert system.files[nginx.SHARED_CONF] == render_shared()
    assert LINK in system.links
    assert system.calls == [
        "test",
        "test",
        "reload",
        ("certbot", NAME, "ops@example.com", True),
    ]


def test_no_ssl_skips_certbot(monkeypatch):
    system = FakeSystem(monkeypatch)
    run(ssl=False)
    assert system.calls == ["test", "test", "reload"]


def test_existing_site_requires_force(monkeypatch):
    system = FakeSystem(monkeypatch, files={SITE: "old"})
    with pytest.raises(SiteExistsError):
        run()
    assert system.files[SITE] == "old"
    assert system.calls == []


def test_force_overwrites(monkeypatch):
    system = FakeSystem(monkeypatch, files={SITE: "old"}, links={LINK})
    run(force=True, ssl=False)
    assert system.files[SITE] != "old"


def test_already_broken_config_changes_nothing(monkeypatch):
    system = FakeSystem(monkeypatch, test_results=[False])
    with pytest.raises(NginxConfigError, match="already invalid"):
        run()
    assert system.files == {}
    assert not system.links


def test_failed_test_rolls_back_new_site(monkeypatch):
    system = FakeSystem(monkeypatch, test_results=[True, False])
    with pytest.raises(NginxConfigError):
        run()
    assert system.files == {}
    assert not system.links
    assert "reload" not in system.calls


def test_failed_test_restores_previous_site(monkeypatch):
    shared = render_shared()
    system = FakeSystem(
        monkeypatch,
        files={SITE: "old", nginx.SHARED_CONF: shared},
        links={LINK},
        test_results=[True, False],
    )
    with pytest.raises(NginxConfigError):
        run(force=True)
    assert system.files == {SITE: "old", nginx.SHARED_CONF: shared}
    assert system.links == {LINK}
