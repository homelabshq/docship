import pytest

from docship.exceptions import ValidationError
from docship.validation import (
    validate_email,
    validate_server_name,
    validate_size,
    validate_timeout,
    validate_upstream,
)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("api.example.com", "api.example.com"),
        ("API.Example.COM.", "api.example.com"),
        (" app.example.org ", "app.example.org"),
        ("localhost", "localhost"),
        ("xn--bcher-kva.example", "xn--bcher-kva.example"),
    ],
)
def test_valid_server_names(raw, expected):
    assert validate_server_name(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "../../etc/passwd",
        "example.com/evil",
        "example.com; include /etc/shadow",
        "*.example.com",
        "-bad.example.com",
        "bad-.example.com",
        "exa mple.com",
        "example.com:443",
        "a" * 64 + ".com",
        "under_score.example.com",
    ],
)
def test_invalid_server_names(raw):
    with pytest.raises(ValidationError):
        validate_server_name(raw)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("http://localhost:8000", "http://localhost:8000"),
        ("http://localhost:8000/", "http://localhost:8000"),
        ("https://10.0.0.5:8443", "https://10.0.0.5:8443"),
        ("localhost:3000", "http://localhost:3000"),
        ("8080", "http://127.0.0.1:8080"),
        ("http://my_app:5000", "http://my_app:5000"),
        ("http://[::1]:8000", "http://[::1]:8000"),
        ("http://backend", "http://backend"),
    ],
)
def test_valid_upstreams(raw, expected):
    assert validate_upstream(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "ftp://localhost:21",
        "http://localhost:8000; }",
        "http://localhost:8000\n}\nserver {",
        "http://localhost:$port",
        "http://user:pass@localhost:8000",
        "http://localhost:8000/api",
        "http://localhost:8000/?a=b",
        "http://localhost:99999",
        "http://localhost:0",
        "http://-bad:80",
        "unix:/run/app.sock",
    ],
)
def test_invalid_upstreams(raw):
    with pytest.raises(ValidationError):
        validate_upstream(raw)


@pytest.mark.parametrize("value", ["0", "10m", "512k", "1g", "1024"])
def test_valid_sizes(value):
    assert validate_size(value) == value


@pytest.mark.parametrize("value", ["", "10mb", "-1", "10 m", "1t"])
def test_invalid_sizes(value):
    with pytest.raises(ValidationError):
        validate_size(value)


@pytest.mark.parametrize("value", ["60s", "5m", "1h", "500ms", "30"])
def test_valid_timeouts(value):
    assert validate_timeout(value) == value


@pytest.mark.parametrize("value", ["", "0", "0s", "1d", "abc"])
def test_invalid_timeouts(value):
    with pytest.raises(ValidationError):
        validate_timeout(value)


def test_email():
    assert validate_email("ops@example.com") == "ops@example.com"
    with pytest.raises(ValidationError):
        validate_email("not-an-email")
