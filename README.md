<p align="center">
    <img src="./artwork/dockership-logo.png" width="10%" />
    <h1 align="center">docship ⛴️</h1>
    <h3 align="center">A tool to deploy stuff running on docker</h3>
</p>

## Installation

Install docship with pip

```bash
  pip3 install docship

  docship --version
```

Install from source

```bash
  git clone https://github.com/homelabshq/docship

  cd docship

  python3 -m pip install .

  docship --version
```

## Requirements

- A Debian/Ubuntu-style server with Nginx (`/etc/nginx/sites-available` and `sites-enabled`)
- `sudo` rights (or run as root)
- For HTTPS: Certbot with the Nginx plugin (`sudo apt install certbot python3-certbot-nginx`)
  and a DNS record pointing the domain at the server

## Usage

Put an app listening on port 8000 behind `api.example.com` with HTTPS:

```bash
docship deploy -n api.example.com -a http://localhost:8000 -e ops@example.com
```

docship then:

1. validates the domain and address (so nothing unexpected ends up in the Nginx config),
2. writes `/etc/nginx/sites-available/api.example.com` and enables it,
3. tests the configuration with `nginx -t` and **rolls back** if it fails,
4. reloads Nginx without dropping connections,
5. runs Certbot to get a Let's Encrypt certificate and redirect HTTP to HTTPS.

Preview the generated configuration without changing anything:

```bash
docship deploy -n api.example.com -a 8000 --dry-run
```

More examples:

```bash
# Plain HTTP only (no Certbot)
docship deploy -n internal.example.com -a 8000 --no-ssl

# Allow 100 MB uploads and long-running requests, enable HSTS
docship deploy -n files.example.com -a localhost:9000 --max-body-size 100m --timeout 5m --hsts

# Regenerate an existing site's configuration
docship deploy -n api.example.com -a 8001 --force
```

The address can be a full URL (`http://localhost:8000`, `https://10.0.0.5:8443`,
`http://my_container:8000`), `host:port`, or just a port (proxied to `127.0.0.1`).

### Options

```
usage: docship deploy [-h] --name NAME --address ADDRESS [--email EMAIL]
                      [--no-ssl] [--hsts] [--max-body-size MAX_BODY_SIZE]
                      [--timeout TIMEOUT] [--no-security-headers] [--force]
                      [--dry-run]

  --name, -n NAME          the domain the site is served on, e.g. api.example.com
  --address, -a ADDRESS    where the application listens, e.g. http://localhost:8000
  --force, -f              overwrite an existing site configuration with the same name
  --dry-run                print the generated configuration and planned steps, change nothing

HTTPS:
  --email, -e EMAIL        email for Let's Encrypt; when given, Certbot runs without prompts
  --no-ssl                 serve plain HTTP only and skip Certbot
  --hsts                   send Strict-Transport-Security (only use when HTTPS will stay)

proxy:
  --max-body-size SIZE     largest request body accepted, e.g. 512k, 100m, 0 for no limit (default: 10m)
  --timeout TIMEOUT        upstream connect/read/send timeout (default: 60s)
  --no-security-headers    don't add X-Frame-Options and the other security headers
```

### What the generated configuration does

- Passes `Host`, `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`, `-Host` and `-Port` to the app
- Supports WebSockets (via a shared map in `/etc/nginx/conf.d/docship.conf`)
- Hides the Nginx version (`server_tokens off`)
- Adds `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` and `Permissions-Policy` headers
- Returns 404 for dotfiles such as `/.git` or `/.env`, while keeping `/.well-known/` for Certbot
- Limits request body size and upstream timeouts
- Writes per-site access and error logs to `/var/log/nginx/<domain>.{access,error}.log`

The templates live in [`src/docship/templates/`](src/docship/templates/).

## Contributing

Contributions are always welcome!

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to set up a development environment and run the tests.

## Authors

- [@Mr-Sunglasses](https://www.github.com/Mr-Sunglasses)

## License

[MIT](https://choosealicense.com/licenses/mit/)

## 💪 Thanks to all Wonderful Contributors

Thanks a lot for spending your time helping docship grow.
Thanks a lot! Keep rocking 🍻

## 🙏 Support++

This project needs your shiny star ⭐.
Don't forget to leave a star ⭐️

[![forthebadge made-with-python](http://ForTheBadge.com/images/badges/made-with-python.svg)](https://www.python.org/) [![forthebadge](https://forthebadge.com/images/badges/built-with-love.svg)](https://forthebadge.com)
