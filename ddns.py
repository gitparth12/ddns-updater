import ipaddress
import json
import os
import sys
import time
import typing
import urllib.error
import urllib.request
from http.client import HTTPResponse

JSON: typing.TypeAlias = (
    dict[str, "JSON"] | list["JSON"] | str | int | float | bool | None
)
JSON_OBJECT: typing.TypeAlias = dict[str, "JSON"]

CF_API_TOKEN = os.environ["CF_API_TOKEN"]
CF_ZONE_ID = os.environ["CF_ZONE_ID"]
CF_RECORD_NAME = os.environ["CF_RECORD_NAME"]
IP_CHECK_URL = os.getenv("IP_CHECK_URL", "https://api.ipify.org").strip()
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "300"))

CLOUDFLARE_IPV4_RANGES = [
    ipaddress.ip_network("103.21.244.0/22"),
    ipaddress.ip_network("103.22.200.0/22"),
    ipaddress.ip_network("103.31.4.0/22"),
    ipaddress.ip_network("104.16.0.0/13"),
    ipaddress.ip_network("104.24.0.0/14"),
    ipaddress.ip_network("108.162.192.0/18"),
    ipaddress.ip_network("131.0.72.0/22"),
    ipaddress.ip_network("141.101.64.0/18"),
    ipaddress.ip_network("162.158.0.0/15"),
    ipaddress.ip_network("172.64.0.0/13"),
    ipaddress.ip_network("173.245.48.0/20"),
    ipaddress.ip_network("188.114.96.0/20"),
    ipaddress.ip_network("190.93.240.0/20"),
    ipaddress.ip_network("197.234.240.0/22"),
    ipaddress.ip_network("198.41.128.0/17"),
]


def log(msg: str) -> None:
    print(msg, flush=True)


def http_json(method: str, url: str, data: dict[str, str] | None = None) -> JSON_OBJECT:
    body = None
    headers = {
        "Authorization": f"Bearer {CF_API_TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "custom-cloudflare-ddns/1.0",
    }

    if data is not None:
        body = json.dumps(data).encode("utf-8")

    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        resp: HTTPResponse
        return json.loads(resp.read().decode("utf-8"))


def http_text(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "custom-cloudflare-ddns/1.0"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8").strip()


def is_valid_public_ipv4(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False

    if ip.version != 4:
        return False
    if not ip.is_global:
        return False
    if any(ip in net for net in CLOUDFLARE_IPV4_RANGES):
        return False
    return True


def get_public_ip() -> str:
    ip = http_text(IP_CHECK_URL)
    if not is_valid_public_ipv4(ip):
        raise ValueError(f"Refusing suspicious IP detection result: {ip}")
    return ip


def get_record() -> dict | None:
    url = (
        f"https://api.cloudflare.com/client/v4/zones/{CF_ZONE_ID}/dns_records"
        f"?type=A&name={CF_RECORD_NAME}"
    )
    result: JSON = http_json("GET", url)
    if not result.get("success"):
        raise RuntimeError(f"Cloudflare list failed: {result}")
    records = result.get("result", [])
    if not records:
        return None
    return records[  # pyright: ignore[reportIndexIssue, reportArgumentType, reportOptionalSubscript, reportReturnType]
        0
    ]


def create_record(ip: str) -> None:
    url = f"https://api.cloudflare.com/client/v4/zones/{CF_ZONE_ID}/dns_records"
    payload = {
        "type": "A",
        "name": CF_RECORD_NAME,
        "content": ip,
        "ttl": 300,
        "proxied": False,
    }
    result = http_json("POST", url, payload)
    if not result.get("success"):
        raise RuntimeError(f"Cloudflare create failed: {result}")
    log(f"Created A record {CF_RECORD_NAME} -> {ip}")


def update_record(record_id: str, ip: str, proxied: bool) -> None:
    url = f"https://api.cloudflare.com/client/v4/zones/{CF_ZONE_ID}/dns_records/{record_id}"
    payload = {
        "type": "A",
        "name": CF_RECORD_NAME,
        "content": ip,
        "ttl": 300,
        "proxied": proxied,
    }
    result = http_json("PUT", url, payload)
    if not result.get("success"):
        raise RuntimeError(f"Cloudflare update failed: {result}")
    log(f"Updated A record {CF_RECORD_NAME} -> {ip}")


def sync_once() -> None:
    public_ip = get_public_ip()
    record = get_record()

    if record is None:
        create_record(public_ip)
        return

    current_ip = record["content"]
    record_id = record["id"]
    proxied = bool(record.get("proxied", False))

    if current_ip == public_ip:
        log(f"No change. {CF_RECORD_NAME} already points to {public_ip}")
        return

    log(f"IP changed: {current_ip} -> {public_ip}")
    update_record(record_id, public_ip, proxied)


def main() -> int:
    log("Starting Cloudflare DDNS updater")
    while True:
        try:
            sync_once()
        except urllib.error.URLError as e:
            log(f"Network error: {e}")
        except Exception as e:
            log(f"Error: {e}")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    sys.exit(main())
