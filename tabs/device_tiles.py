"""Every device as a tile: what it is, whose it is, and whether it is up to date."""
from datetime import datetime
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QPushButton, QVBoxLayout, QWidget
from styles.icons import device_icon, icon
from tabs.widgets import badge, icon_button, pill

# status -> words, icon, colour, background
STATUS = {
    "UPDATED": ("Up to date", "check-circle", "#15803d", "#f0fdf4"),
    "SUPPORTED": ("Supported", "check-circle", "#15803d", "#f0fdf4"),
    "CHECKED": ("Checked", "check-circle", "#15803d", "#f0fdf4"),
    "OUTDATED": ("Update available", "arrow-up", "#b45309", "#fffbeb"),
    "UNSUPPORTED": ("No more updates", "shield-alert", "#b91c1c", "#fef2f2"),
    "UNKNOWN": ("Version unknown", "help", "#4b5563", "#f3f4f6"),
}
FINE = {"UPDATED", "SUPPORTED", "CHECKED"}
OWNER = {"MINE": ("Mine", "user", "#1d4ed8", "#eff6ff"), "GUEST": ("Guest", "users", "#4b5563", "#f3f4f6"),
         "UNKNOWN": ("Not recognised", "alert", "#b91c1c", "#fef2f2"), None: ("New", "help", "#1d4ed8", "#eff6ff")}


def seen(value):
    """When the device last reported itself, in local time, or None."""
    return datetime.fromisoformat(value).astimezone().strftime("%b %d, %H:%M") if value else None


def tile(device, status, on_version, on_edit, on_delete):
    box = QFrame()
    box.setObjectName("tile")
    column = QVBoxLayout(box)
    column.setContentsMargins(16, 14, 12, 14)
    column.setSpacing(6)

    top = QHBoxLayout()
    top.addWidget(badge(device_icon(device["deviceType"], device["deviceName"]), "#2563eb", "#eff6ff", 46, 12))
    top.addStretch()
    more = icon_button("more", f"More for {device['deviceName']}", "more", 18)
    more.setPopupMode(more.ToolButtonPopupMode.InstantPopup)
    menu = QMenu(more)
    actions = ([("keyboard", "Get version", on_version)] if status == "UNKNOWN" else []) + [
        ("pencil", "Edit details", on_edit), ("trash", "Delete", on_delete)]
    for name, text, handler in actions:
        action = QAction(icon(name, size=16), text, menu)
        action.triggered.connect(lambda _=False, handler=handler: handler(device))
        menu.addAction(action)
    more.setMenu(menu)
    top.addWidget(more, alignment=Qt.AlignmentFlag.AlignTop)
    column.addLayout(top)

    known = device["deviceVersion"] not in (None, "", "unknown")
    for text, name in ((device["deviceName"], "cardTitle"),
                       (f"{device['deviceType'] or 'Unknown type'}  ·  "
                        f"{device['deviceVersion'] if known else 'version not known'}", "sub"),
                       ("  ·  ".join(filter(None, [device["ip"], seen(device.get("lastSeen")) and
                                                   f"seen {seen(device.get('lastSeen'))}"])), "small")):
        label = QLabel(text)
        label.setObjectName(name)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setToolTip(text)
        column.addWidget(label)

    bottom = QHBoxLayout()
    bottom.setSpacing(6)
    bottom.addWidget(pill(*STATUS[status]))
    bottom.addWidget(pill(*OWNER[device["trust"]]))
    bottom.addStretch()
    if status == "UNKNOWN":  # the fix sits on the tile, not only in the menu
        ask = QPushButton("Get version")
        ask.setObjectName("small")
        ask.setIcon(icon("keyboard", size=14))
        ask.setIconSize(QSize(14, 14))
        ask.setCursor(Qt.CursorShape.PointingHandCursor)
        ask.clicked.connect(lambda: on_version(device))
        bottom.addWidget(ask)
    column.addLayout(bottom)
    return box


def tile_grid(devices, statuses, on_version, on_edit, on_delete, query="", columns=3):
    """Tiles for the devices whose name, address or type contains the query."""
    words = query.strip().lower()
    shown = [(d, s) for d, s in zip(devices, statuses)
             if not words or any(words in (d[key] or "").lower() for key in ("deviceName", "ip", "deviceType"))]
    content = QWidget()
    grid = QGridLayout(content)
    grid.setContentsMargins(0, 0, 4, 0)
    grid.setSpacing(14)
    for i, (device, status) in enumerate(shown):
        grid.addWidget(tile(device, status, on_version, on_edit, on_delete), i // columns, i % columns)
    for column in range(columns):
        grid.setColumnStretch(column, 1)
    if not shown:
        note = QLabel("No devices match your search." if devices else "No devices yet. Press Scan network.")
        note.setObjectName("sub")
        grid.addWidget(note, 0, 0, 1, columns)
    grid.setRowStretch(len(shown) // columns + 1, 1)
    return content
