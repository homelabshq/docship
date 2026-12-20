import pytest

from docship import __version__
from docship.__main__ import main


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_no_command_prints_help(capsys):
    assert main([]) == 1
    assert "deploy" in capsys.readouterr().out


def test_dry_run_prints_config(capsys):
    code = main(["deploy", "-n", "API.example.com", "-a", "8000", "--dry-run"])
    out = capsys.readouterr().out
    assert code == 0
    assert "server_name api.example.com;" in out
    assert "proxy_pass http://127.0.0.1:8000;" in out
    assert "run Certbot" in out


def test_dry_run_no_ssl(capsys):
    main(["deploy", "-n", "a.example.com", "-a", "8000", "--dry-run", "--no-ssl"])
    assert "run Certbot" not in capsys.readouterr().out


@pytest.mark.parametrize(
    "argv",
    [
        ["deploy", "-n", "../evil", "-a", "8000", "--dry-run"],
        ["deploy", "-n", "a.example.com", "-a", "x; }", "--dry-run"],
        ["deploy", "-n", "a.example.com", "-a", "8000", "--no-ssl", "--hsts"],
        ["deploy", "-n", "a.example.com", "-a", "8000", "--no-ssl", "-e", "a@b.co"],
        ["deploy", "-n", "a.example.com", "-a", "8000", "--max-body-size", "1t"],
    ],
)
def test_bad_input_is_a_clean_error(argv, capsys):
    assert main(argv) == 1
    err = capsys.readouterr().err
    assert err.startswith("error: ")
    assert "Traceback" not in err
