"""The "To do" cards: one per thing that needs the user, with the fix right there."""
import re
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from styles.icons import icon
from tabs.widgets import badge, icon_button
from utils import releases
from utils.advice import how_to
from utils.attention import attention
from utils.ports import explain

# kind -> icon, colour, background: red is risky, amber needs an update, blue is a question
LOOK = {
    "stranger": ("alert", "#dc2626", "#fef2f2"),
    "failing": ("shield-alert", "#dc2626", "#fef2f2"),
    "risk": ("shield-alert", "#dc2626", "#fef2f2"),
    "unsupported": ("shield-alert", "#dc2626", "#fef2f2"),
    "apps": ("package", "#d97706", "#fffbeb"),
    "outdated": ("arrow-up", "#d97706", "#fffbeb"),
    "new": ("help", "#2563eb", "#eff6ff"),
    "check": ("clock", "#6b7280", "#f3f4f6"),
}


def newest(device, latest):
    typed = latest.get(device["deviceType"])
    if typed:  # the same version the status was worked out from
        return typed
    release = releases.release_for(device["deviceType"], device["deviceVersion"])
    return (release or {}).get("latest") or "the newest version"


def words_for(kind, device, latest):
    name = device["deviceName"]
    fleet = device.get("fleet") or {}
    failing = fleet.get("failing") or []
    apps = fleet.get("risky_apps") or []
    risks = explain(device["openPorts"])
    return {
        "new": (f"New device: {name}", "Is this yours? Tell the app once and it remembers."),
        "stranger": (f"You don't recognise {name}",
                     "If nobody at home owns it, change your Wi-Fi password in your router's settings."),
        "risk": (f"{name} has {' and '.join(service for service, _ in risks)} turned on",
                 "\n".join(text for _, text in risks)),
        "unsupported": (f"{name} no longer gets security updates",
                        "Upgrade to a newer system if it allows it. If not, plan to replace it."),
        "outdated": (f"Update {name}",
                     f"It has {device['deviceVersion']}. Install {newest(device, latest)} from Software update."),
        "failing": (f"{name}: {len(failing)} security check{'s' if len(failing) > 1 else ''} failing",
                    "\n".join(f"Not met: {re.sub(r' [(].*[)]$', '', check)}. {fix}" for check, fix in failing)),
        "apps": (f"{len(apps)} app{'s' if len(apps) > 1 else ''} on {name} "
                 f"{'have' if len(apps) > 1 else 'has'} known security flaws",
                 "Update " + ", ".join(apps[:5]) + (" and others" if len(apps) > 5 else "") + "."),
        "check": (f"Check {name} for updates", how_to(device["deviceType"], device["ip"])),
    }[kind]


def build_card(kind, device, latest, on_trust, on_rename, on_edit, on_checked, on_open):
    fleet = device.get("fleet") or {}
    title, advice = words_for(kind, device, latest)
    box = QFrame()
    box.setObjectName("card")
    row = QHBoxLayout(box)
    row.setContentsMargins(16, 14, 16, 14)
    row.setSpacing(14)
    row.addWidget(badge(*LOOK[kind]), alignment=Qt.AlignmentFlag.AlignTop)

    words = QVBoxLayout()
    words.setSpacing(3)
    for text, name in ((title, "cardTitle"), (advice, ""), (device["ip"], "small")):
        label = QLabel(text)
        label.setObjectName(name)
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.PlainText)  # names come from other devices
        words.addWidget(label)
    row.addLayout(words, 1)

    # the most likely answer comes first and is the filled button
    choices = {
        "new": [("Mine", "check", lambda: on_trust(device, "MINE")),
                ("Guest", "users", lambda: on_trust(device, "GUEST")),
                ("I don't know it", "eye-off", lambda: on_trust(device, "UNKNOWN"))],
        "stranger": [("It's mine", "check", lambda: on_trust(device, "MINE")),
                     ("It's a guest", "users", lambda: on_trust(device, "GUEST"))],
        "outdated": [("I updated it", "check", lambda: on_edit(device))],
        "unsupported": [("I updated it", "check", lambda: on_edit(device))],
        "risk": [],  # scan again after turning the service off
        "check": [("I checked it", "check", lambda: on_checked(device))],
        "failing": [("Show details", "link", lambda: on_open(fleet["url"]))],
        "apps": [("Show apps", "link", lambda: on_open(fleet["url"]))],
    }[kind]
    buttons = QHBoxLayout()
    buttons.setSpacing(8)
    for i, (label, name, action) in enumerate(choices):
        button = QPushButton(label)
        button.setObjectName("primary" if i == 0 else "")
        button.setIcon(icon(name, "white" if i == 0 else "#1f2937", 16))
        button.setIconSize(QSize(16, 16))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda _, action=action: action())
        buttons.addWidget(button)
    rename = icon_button("pencil", "Rename", size=16)
    rename.clicked.connect(lambda: on_rename(device))
    buttons.addWidget(rename)
    row.addLayout(buttons)
    return box


def empty_state(icon_name, color, background, title, text, action=None):
    """What a page shows when there is nothing on it, with the one useful next step."""
    page = QWidget()
    column = QVBoxLayout(page)
    column.addStretch()
    column.addWidget(badge(icon_name, color, background, 88), alignment=Qt.AlignmentFlag.AlignHCenter)
    for words, name in ((title, "emptyTitle"), (text, "sub")):
        label = QLabel(words)
        label.setObjectName(name)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(label)
    if action:
        column.addWidget(action, alignment=Qt.AlignmentFlag.AlignHCenter)
    column.addStretch()
    return page


def card_list(devices, statuses, latest, on_trust, on_rename, on_edit, on_checked, on_open, empty):
    """One card for each thing that needs attention, or `empty` when there is nothing to do."""
    items = attention(devices, statuses)
    if not items:
        return empty
    content = QWidget()
    content_layout = QVBoxLayout(content)
    content_layout.setContentsMargins(0, 0, 4, 0)
    content_layout.setSpacing(10)
    # ponytail: builds every card at once; page them if a network has hundreds of devices
    for kind, device in items:
        content_layout.addWidget(build_card(kind, device, latest, on_trust, on_rename, on_edit, on_checked, on_open))
    content_layout.addStretch()
    return content
