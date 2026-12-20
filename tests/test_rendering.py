import pytest

from docship.rendering import SiteOptions, render, render_shared, render_site


def _options(**kwargs):
    defaults = dict(server_name="api.example.com", upstream="http://127.0.0.1:8000")
    defaults.update(kwargs)
    return SiteOptions(**defaults)


def test_site_contains_inputs():
    conf = render_site(_options(max_body_size="50m", proxy_timeout="5m"))
    assert "server_name api.example.com;" in conf
    assert "proxy_pass http://127.0.0.1:8000;" in conf
    assert "client_max_body_size 50m;" in conf
    assert "proxy_read_timeout    5m;" in conf
    assert "{{" not in conf and "}}" not in conf


def test_site_hardening():
    conf = render_site(_options())
    assert "server_tokens off;" in conf
    assert 'add_header X-Content-Type-Options "nosniff" always;' in conf
    assert 'add_header X-Frame-Options "SAMEORIGIN" always;' in conf
    assert "proxy_set_header X-Forwarded-Proto $scheme;" in conf
    assert "proxy_set_header Connection $docship_connection_upgrade;" in conf
    assert r"location ~ /\.(?!well-known/)" in conf
    # HSTS is opt-in through Certbot, never on by default.
    assert "add_header Strict-Transport-Security" not in conf


def test_security_headers_can_be_disabled():
    conf = render_site(_options(security_headers=False))
    assert "add_header" not in conf


def test_braces_are_balanced():
    for conf in (render_site(_options()), render_shared()):
        assert conf.count("{") == conf.count("}")


def test_shared_defines_upgrade_map():
    assert "map $http_upgrade $docship_connection_upgrade" in render_shared()


def test_render_rejects_missing_and_unused_values():
    with pytest.raises(KeyError):
        render("{{a}} {{b}}", a="1")
    with pytest.raises(KeyError):
        render("{{a}}", a="1", b="2")
