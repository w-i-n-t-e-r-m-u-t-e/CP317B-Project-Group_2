"""For devices the app cannot check itself: how the user can, and whether they have lately."""
from datetime import date

HOW_TO = {
    "router": "Open the router's app, or http://{ip} in a browser, and look for Firmware update.",
    "macos": "Open System Settings > General > Software Update.",
    "ios": "Open Settings > General > Software Update.",
    "windows": "Open Settings > Windows Update.",
    "android": "Open Settings and look for Software update.",
    "printer": "Look for Firmware update in the printer's menu or the maker's app.",
}
WHERE_VERSION = {
    "ios": "On the iPhone or iPad: Settings > General > About > iOS Version",
    "macos": "On the Mac: Apple menu > About This Mac",
    "android": "On the phone: Settings > About phone > Android version",
    "windows": "On the PC: Settings > System > About > OS build",
    "router": "In the router's app or admin page, under Firmware or System",
}
ANY = "Open the maker's app or the device's settings and look for an update."
REMIND_AFTER_DAYS = 90


def how_to(kind, ip):
    return HOW_TO.get((kind or "").lower(), ANY).format(ip=ip)


def where_version(kind):
    return WHERE_VERSION.get((kind or "").lower(), "In the device's settings, usually under About")


def with_check(status, checked_on, today=None):
    """Turn UNKNOWN into CHECKED if the user checked the device recently."""
    if status != "UNKNOWN" or not checked_on:
        return status
    age = ((today or date.today()) - date.fromisoformat(checked_on)).days
    return "CHECKED" if age <= REMIND_AFTER_DAYS else status


if __name__ == "__main__":  # self-check: python utils/advice.py
    day = date(2026, 11, 26)
    assert with_check("UNKNOWN", "2026-11-01", day) == "CHECKED"
    assert with_check("UNKNOWN", "2026-01-01", day) == "UNKNOWN"
    assert with_check("OUTDATED", "2026-11-01", day) == "OUTDATED"
    assert "http://10.0.0.1" in how_to("Router", "10.0.0.1") and how_to(None, "x") == ANY
    print("ok")
