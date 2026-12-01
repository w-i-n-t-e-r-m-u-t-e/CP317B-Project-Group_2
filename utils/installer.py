"""Builds the Mac installer that connects a computer to this network's Fleet (needs fleetctl and Fleet running)."""
import re
import subprocess
from pathlib import Path

FLEETCTL = Path.home() / ".local" / "bin" / "fleetctl"
FOLDER = Path(__file__).resolve().parent.parent / "cp317-backend" / "public" / "downloads"
PKG = FOLDER / "DeviceManager-mac.pkg"
BUILT_FOR = FOLDER / "DeviceManager-mac.address"  # the address the installer points at


def mac_installer(ip):
    """The Mac installer for Fleet at this address, building it if needed. Raises OSError if it can't."""
    if PKG.is_file() and BUILT_FOR.is_file() and BUILT_FOR.read_text() == ip:
        return PKG
    if not FLEETCTL.is_file():
        raise OSError("Fleet is not set up on this computer")
    try:
        found = subprocess.run([str(FLEETCTL), "get", "enroll_secret", "--yaml"],
                               capture_output=True, text=True, timeout=30).stdout
        secret = re.search(r"secret:\s*(\S+)", found)
        if not secret:
            raise OSError("Fleet is not running")
        FOLDER.mkdir(parents=True, exist_ok=True)
        host = f"[{ip}]" if ":" in ip else ip
        # ponytail: --insecure because the preview server's certificate is self-signed; a real Fleet has a proper one
        built = subprocess.run([str(FLEETCTL), "package", "--type=pkg", f"--fleet-url=https://{host}:8412",
                                f"--enroll-secret={secret.group(1)}", "--insecure", "--fleet-desktop",
                                "--disable-open-folder", f"--outfile={PKG}"],
                               capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired as error:
        raise OSError("building the installer took too long") from error
    if built.returncode != 0 or not PKG.is_file():
        raise OSError("could not build the installer")
    BUILT_FOR.write_text(ip)
    return PKG
