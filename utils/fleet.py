"""Read enrolled computers from Fleet (https://fleetdm.com), which does the hard work:
its agent on each computer reports the system version, failing security checks and vulnerable apps.

Uses the login fleetctl saves in ~/.fleet/config. If Fleet is not set up, everything here returns nothing.
"""
import json
import re
import ssl
from pathlib import Path
from urllib.request import Request, urlopen

CONFIG = Path.home() / ".fleet" / "config"
TYPES = {"darwin": "macOS", "windows": "Windows", "ubuntu": "Ubuntu", "ios": "iOS", "ipados": "iOS",
         "android": "Android"}


def connection():
    """(address, token) from fleetctl's config, or None."""
    try:
        text = CONFIG.read_text()
    except OSError:
        return None
    address = re.search(r"address:\s*(\S+)", text)
    token = re.search(r"token:\s*(\S+)", text)
    return (address.group(1).rstrip("/"), token.group(1)) if address and token else None


def get(path, address, token):
    context = None
    if re.match(r"https://(localhost|127\.0\.0\.1)[:/]", address):
        # ponytail: the local preview server uses a self-signed certificate; a real Fleet has a proper one
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    request = Request(address + path, headers={"Authorization": "Bearer " + token})
    with urlopen(request, timeout=3, context=context) as response:
        return json.load(response)


def system(host):
    """("macOS", "26.6") from Fleet's platform and os_version."""
    kind = TYPES.get(host.get("platform"), host.get("platform") or None)
    text = host.get("os_version") or ""
    if kind == "Windows":  # matched with release data by build number
        match = re.search(r"10\.0\.\d+", text)
    else:
        match = re.search(r"\d+(\.\d+)*\s*$", text) or re.search(r"\d+(\.\d+)+", text)
    return kind, match.group(0).strip() if match else "unknown"


def summary(host, detail, address):
    """What the app needs from one Fleet host."""
    kind, version = system(host)
    policies = detail.get("policies") or []
    risky_apps = sorted({s["name"] for s in detail.get("software") or [] if s.get("vulnerabilities")})
    return {
        "mac": (host.get("primary_mac") or "").replace(":", "").upper() or None,
        "ip": host.get("primary_ip") or None,
        "name": (host.get("computer_name") or host.get("hostname") or "Computer")[:25],
        "type": kind,
        "version": version,
        "online": host.get("status") == "online",
        "failing": [(p["name"], p.get("resolution") or "") for p in policies if p.get("response") == "fail"],
        "risky_apps": risky_apps,
        "url": f"{address}/hosts/{host['id']}",
    }


def computers():
    """[summary] for every enrolled computer; [] if Fleet is not set up or not running."""
    login = connection()
    if not login:
        return []
    try:
        # ponytail: one request per computer; fine for a home, page it for an office
        hosts = get("/api/v1/fleet/hosts?per_page=200", *login).get("hosts") or []
        return [summary(h, get(f"/api/v1/fleet/hosts/{h['id']}", *login).get("host") or {}, login[0])
                for h in hosts]
    except (OSError, ValueError, KeyError):
        return []


if __name__ == "__main__":  # self-check: python utils/fleet.py
    host = {"id": 7, "platform": "darwin", "os_version": "macOS 26.6", "primary_mac": "aa:5a:22:66:b4:e5",
            "primary_ip": "10.0.0.2", "computer_name": "Sam's Mac", "status": "online"}
    detail = {"policies": [{"name": "Firewall", "response": "fail", "resolution": "Turn it on."},
                           {"name": "Disk", "response": "pass"}],
              "software": [{"name": "Chrome", "vulnerabilities": [{"cve": "CVE-1"}]}, {"name": "Notes"}]}
    s = summary(host, detail, "https://fleet.test")
    assert (s["type"], s["version"], s["mac"]) == ("macOS", "26.6", "AA5A2266B4E5")
    assert s["failing"] == [("Firewall", "Turn it on.")] and s["risky_apps"] == ["Chrome"]
    assert system({"platform": "windows", "os_version": "Windows 11 Pro 24H2 10.0.26100.4652"}) == ("Windows", "10.0.26100")
    assert system({"platform": "ubuntu", "os_version": "Ubuntu 24.04.1 LTS"})[1] == "24.04.1"
    print("ok")
