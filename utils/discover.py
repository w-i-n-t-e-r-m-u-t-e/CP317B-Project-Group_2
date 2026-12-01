"""Ask devices to describe themselves: UPnP (routers, TVs) and Bonjour (Apple devices, printers).

The UPnP step is adapted from iot_monitor.py on the team's new_ipgrabber branch.
Replies come from other devices, so they are treated as untrusted text.
"""
import html
import platform
import re
import socket
import subprocess
import time
from urllib.request import HTTPRedirectHandler, build_opener

SERVICES = {"_companion-link._tcp": None, "_airplay._tcp": None, "_ipp._tcp": "Printer", "_ipps._tcp": "Printer"}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # a device must not send us somewhere else


def read_name(data, pos):
    """Read a DNS name starting at pos; return (name, position after it)."""
    labels = []
    end = None
    for _ in range(64):  # a bad reply could otherwise loop forever
        length = data[pos]
        if length >= 0xC0:  # pointer to a name earlier in the packet
            end = end or pos + 2
            pos = (length & 0x3F) << 8 | data[pos + 1]
        elif length:
            labels.append(data[pos + 1:pos + 1 + length].decode(errors="replace"))
            pos += 1 + length
        else:
            return ".".join(labels), end or pos + 1
    raise ValueError("bad name")


def question(name):
    """A DNS query asking for the PTR records of a name."""
    encoded = b"".join(bytes([len(part)]) + part.encode() for part in name.split("."))
    return bytes([0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0]) + encoded + bytes([0, 0, 12, 0, 1])


def ptr_answers(data):
    """[(record name, target name)] from a DNS reply; [] if it makes no sense."""
    answers = []
    try:
        pos = 12
        for _ in range(int.from_bytes(data[4:6], "big")):  # skip the echoed question
            pos = read_name(data, pos)[1] + 4
        for _ in range(int.from_bytes(data[6:8], "big")):
            name, pos = read_name(data, pos)
            kind = int.from_bytes(data[pos:pos + 2], "big")
            length = int.from_bytes(data[pos + 8:pos + 10], "big")
            if kind == 12:
                answers.append((name, read_name(data, pos + 10)[0]))
            pos += 10 + length
    except (IndexError, ValueError):
        pass
    return answers


def collect(sock, seconds):
    """(data, sender ip) for every reply that arrives in time."""
    end = time.time() + seconds
    while time.time() < end:
        sock.settimeout(max(end - time.time(), 0.05))
        try:
            data, address = sock.recvfrom(4000)
        except socket.timeout:
            break
        yield data, address[0]


def bonjour():
    """{ip: (name, kind or None)} for devices announcing a service."""
    found = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        for service in SERVICES:
            sock.sendto(question(f"{service}.local"), ("224.0.0.251", 5353))
        for data, ip in collect(sock, 3):
            for record, target in ptr_answers(data):
                service = record.removesuffix(".local")
                if service in SERVICES:
                    name = target.removesuffix(f".{service}.local")
                    kind = SERVICES[service] or found.get(ip, (None, None))[1]
                    found[ip] = (name, kind)
    return found


def parse_description(xml):
    """The friendly name from a UPnP description, or None."""
    for tag in ("friendlyName", "modelName"):
        match = re.search(f"<{tag}>([^<]+)</{tag}>", xml)
        if match:
            return html.unescape(match.group(1)).strip()
    return None


def upnp():
    """{ip: (name, None)} for devices that publish a UPnP description."""
    search = ('M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\n'
              "MX: 2\r\nST: ssdp:all\r\n\r\n")
    locations = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(search.encode(), ("239.255.255.250", 1900))
        for data, ip in collect(sock, 3):
            match = re.search(rb"(?i)location:\s*(http://[^\r\n]+)", data)
            url = match.group(1).decode(errors="replace").strip() if match else ""
            # only read from the device that answered
            if re.match(rf"http://{re.escape(ip)}[:/]", url):
                locations.setdefault(ip, url)
    found = {}
    for ip, url in locations.items():
        try:
            with build_opener(NoRedirect).open(url, timeout=3) as response:
                name = parse_description(response.read(50000).decode(errors="replace"))
        except (OSError, ValueError):
            continue
        if name:
            found[ip] = (name, None)
    return found


def discover():
    """Everything devices say about themselves. UPnP names (usually a model) win."""
    found = {}
    for method in (bonjour, upnp):
        try:
            for ip, (name, kind) in method().items():
                found[ip] = (name, kind or found.get(ip, (None, None))[1])
        except OSError:
            pass  # no multicast on this network
    return found


def gateway():
    """The router's address, or None."""
    system = platform.system()
    command = {"Darwin": ["route", "-n", "get", "default"], "Linux": ["ip", "route", "show", "default"]}.get(system)
    if not command:
        return None  # ponytail: no router detection on Windows yet
    try:
        out = subprocess.run(command, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    match = re.search(r"(?:gateway:|via)\s*(\d+\.\d+\.\d+\.\d+)", out)
    return match.group(1) if match else None


def guess_type(name, ip, router, said):
    """A device type, only where there is evidence for it."""
    if ip == router:
        return "Router"
    for word, kind in (("macbook", "macOS"), ("routerboard", "Router"), ("imac", "macOS"), ("mac mini", "macOS"), ("mac-mini", "macOS"),
                       ("iphone", "iOS"), ("ipad", "iOS")):
        if word in (name or "").lower():
            return kind
    return said


if __name__ == "__main__":  # self-check: python utils/discover.py
    target = b"\x04Test\x08_airplay\x04_tcp\x05local\x00"
    query = question("_airplay._tcp.local")
    reply = (query[:2] + b"\x84\x00\x00\x01\x00\x01\x00\x00\x00\x00" + query[12:]
             + b"\xc0\x0c\x00\x0c\x00\x01\x00\x00\x00\x78" + len(target).to_bytes(2, "big") + target)
    assert ptr_answers(reply) == [("_airplay._tcp.local", "Test._airplay._tcp.local")]
    assert ptr_answers(b"junk") == []
    assert parse_description("<root><friendlyName>Archer &amp; Co</friendlyName></root>") == "Archer & Co"
    assert guess_type("Archer AX55", "10.0.0.1", "10.0.0.1", None) == "Router"
    assert guess_type("Alex's MacBook Air", "10.0.0.2", "10.0.0.1", None) == "macOS"
    assert guess_type("Resideo (.202)", "10.0.0.3", "10.0.0.1", None) is None
    print("ok")
