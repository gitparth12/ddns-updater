# Cloudflare DDNS Updater (Python)

A small, reliable Cloudflare DDNS updater that avoids common issues with incorrect public IP detection (for example, accidentally writing Cloudflare IPs like `104.x.x.x`).

---

## Features

- IPv4-only (avoids unstable IPv6 setups)
- Uses a configurable public IP detection endpoint (default: `api.ipify.org`)
- Rejects invalid or Cloudflare-owned IP ranges
- Updates only when the IP changes
- Minimal Python implementation
- Works with Docker and Docker Compose
- Access through **ghcr** or [docker hub](https://hub.docker.com/repository/docker/dockerparth12/ddns-updater/general)

---

## Quick Start (Docker)

### 1. Create `.env`

```env
CF_API_TOKEN=your_token_here
CF_ZONE_ID=your_zone_id
CF_RECORD_NAME=edge.example.com
IP_CHECK_URL=https://api.ipify.org
CHECK_INTERVAL=300
```

### 2. Run container

```bash
docker run -d \
  --name cloudflare-ddns \
  --env-file .env \
  --restart unless-stopped \
  ghcr.io/gitparth12/ddns-updater:latest
```

---

## Docker Compose

```yaml
services:
  cloudflare-ddns:
    image: ghcr.io/gitparth12/ddns-updater:latest
    container_name: cloudflare-ddns
    env_file:
      - .env
    restart: unless-stopped
```

---

## Required Permissions

Create a Cloudflare API token with:

- Zone → DNS → Edit
- Zone → Zone → Read

---

## Environment Variables

| Variable         | Description                           | Default                 |
| ---------------- | ------------------------------------- | ----------------------- |
| `CF_API_TOKEN`   | Cloudflare API token                  | required                |
| `CF_ZONE_ID`     | Cloudflare zone ID                    | required                |
| `CF_RECORD_NAME` | Full domain (e.g. `edge.example.com`) | required                |
| `IP_CHECK_URL`   | Public IP detection endpoint          | `https://api.ipify.org` |
| `CHECK_INTERVAL` | Seconds between checks                | `300`                   |

---

## How It Works

1. Fetch current public IPv4
2. Validate it (reject private, invalid, or Cloudflare ranges)
3. Fetch existing DNS record from Cloudflare
4. Update only if the IP has changed

---

## Why This Exists

Some DDNS containers occasionally:

- detect incorrect IPs (for example `104.18.0.0`)
- overwrite DNS with Cloudflare IPs
- cause Cloudflare Error 1000

This implementation explicitly avoids that by validating the detected IP before updating DNS.

---

## Debugging

Check logs:

```bash
docker logs -f cloudflare-ddns
```

Test DNS:

```bash
dig edge.example.com A +short
```

---

## Notes

- Only manages A records (IPv4)
- Keeps existing `proxied` setting unchanged
- Designed for simple dynamic IP setups

---

## Image

```
ghcr.io/gitparth12/ddns-updater
```

---

## Contributing

Contributions are welcome.

---

## License

MIT
