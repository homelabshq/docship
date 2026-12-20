# Contributing to docship

Thanks for taking the time to contribute! Bug reports, ideas and pull requests are all welcome.

## Reporting bugs and suggesting features

Open an issue on the project's GitHub repository. For bugs, please include:

- the exact `docship` command you ran (with `--dry-run` output if relevant),
- the error message, and the output of `sudo nginx -t` if Nginx is involved,
- your OS and versions of Python, Nginx and Certbot (`docship --version`, `nginx -v`, `certbot --version`).

**Security issues** (for example a way to inject configuration through docship's
arguments) should not be reported in a public issue. Contact the maintainers privately instead.

## Development setup

docship uses [uv](https://docs.astral.sh/uv/):

```bash
git clone <your fork>
cd docship
uv sync --group dev --group formatter
uv run pytest
```

Try changes without touching your system with `--dry-run`:

```bash
uv run docship deploy -n api.example.com -a 8000 --dry-run
```

## Project layout

| Path | Purpose |
| --- | --- |
| `src/docship/__main__.py` | Command-line interface |
| `src/docship/validation.py` | Validation of every user-supplied value |
| `src/docship/rendering.py` | Fills the templates |
| `src/docship/templates/` | Nginx configuration templates |
| `src/docship/deploy.py` | The deploy workflow, including rollback |
| `src/docship/nginx.py` | Commands run on the system (nginx, systemctl, certbot) |

## Guidelines

- Anything that reaches a template or a file path must go through `validation.py`.
- Add or update tests in `tests/` for every change; the suite must not run real system commands.
- If you change a template, check it with a real `nginx -t` (e.g. in a Docker container).
- Format with `uv run isort --profile black src tests` and `uv run black src tests`.
- Use [Conventional Commits](https://www.conventionalcommits.org/) style messages
  (`feat: ...`, `fix: ...`), as in the existing history.

By contributing, you agree that your contributions are licensed under the project's MIT license.
