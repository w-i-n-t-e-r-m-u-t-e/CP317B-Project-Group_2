"""The main screen: one clear verdict, a To do list, and every device one tab away."""
import json
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from PySide6.QtCore import QSettings, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QDesktopServices
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                               QMenu, QMessageBox, QProgressBar, QPushButton, QScrollArea, QStackedWidget,
                               QVBoxLayout, QWidget)
from styles.icons import icon
from tabs.add_device import AddDeviceDialog
from tabs.attention_cards import card_list, empty_state
from tabs.device_tiles import FINE, tile_grid
from tabs.register_dialog import RegisterDialog
from tabs.versions_dialog import VersionsDialog
from tabs.widgets import badge, icon_button
from utils import releases
from utils.advice import where_version, with_check
from utils.attention import attention, headline
from utils.scan import API_URL, fill_types, register_this_computer, save, scan, sync_fleet
from utils.this_computer import my_ip
from utils.version import status_of


def scroller():
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    return area


def stat(icon_name, color, background, caption):
    """A number with an icon, e.g. "3 to fix". Returns the frame and the number label."""
    box = QFrame()
    box.setObjectName("stat")
    row = QHBoxLayout(box)
    row.setContentsMargins(14, 10, 18, 10)
    row.setSpacing(10)
    row.addWidget(badge(icon_name, color, background, 38))
    words = QVBoxLayout()
    words.setSpacing(0)
    number = QLabel("0")
    number.setObjectName("number")
    label = QLabel(caption)
    label.setObjectName("small")
    words.addWidget(number)
    words.addWidget(label)
    row.addLayout(words)
    return box, number


def create_devices_screen():
    screen = QWidget()
    layout = QVBoxLayout(screen)
    layout.setContentsMargins(24, 20, 24, 16)
    layout.setSpacing(14)
    # latest versions typed by hand, the last scan time; remembered on this computer only
    settings = QSettings("CP317-Group2", "DeviceManager")
    types = []  # types of the devices currently listed
    shown = {"devices": [], "statuses": []}  # what the Devices tab draws from

    # ---- header: one obvious main action, the rest as labelled icons
    header = QHBoxLayout()
    header.setSpacing(10)
    header.addWidget(badge("wifi", "white", "#2563eb", 40, 11))
    names = QVBoxLayout()
    names.setSpacing(0)
    title = QLabel("My network")
    title.setObjectName("title")
    last_scan = QLabel()
    last_scan.setObjectName("small")
    names.addWidget(title)
    names.addWidget(last_scan)
    header.addLayout(names)
    header.addStretch()
    add_button = icon_button("plus", "Add a device")
    settings_button = icon_button("settings", "Settings")
    settings_button.setPopupMode(settings_button.ToolButtonPopupMode.InstantPopup)
    settings_menu = QMenu(settings_button)
    # off unless ticked each time, so the app never scans a new network on its own
    auto_rescan = QAction("Rescan every 15 minutes", settings_menu, checkable=True)
    versions_action = QAction(icon("pencil", size=16), "Set latest versions…", settings_menu)
    settings_menu.addAction(auto_rescan)
    settings_menu.addAction(versions_action)
    settings_button.setMenu(settings_menu)
    scan_button = QPushButton("Scan network")
    scan_button.setObjectName("big")
    scan_button.setIcon(icon("scan", "white", 18))
    scan_button.setIconSize(QSize(18, 18))
    scan_button.setCursor(Qt.CursorShape.PointingHandCursor)
    scan_button.setToolTip("Find the devices on this Wi-Fi. Only scan networks you have permission to scan.")
    for widget in (add_button, settings_button, scan_button):
        header.addWidget(widget)

    busy = QProgressBar()  # moves while a scan runs, so the wait never looks frozen
    busy.setObjectName("busy")
    busy.setRange(0, 0)
    busy.setFixedHeight(4)
    busy.setTextVisible(False)
    busy.hide()

    # ---- summary: the verdict, how close to "all fine", and three numbers
    hero = QFrame()
    hero.setObjectName("hero")
    hero_row = QHBoxLayout(hero)
    hero_row.setContentsMargins(20, 16, 20, 16)
    hero_row.setSpacing(14)
    verdict_column = QVBoxLayout()
    verdict_column.setSpacing(8)
    verdict = QLabel()
    verdict.setObjectName("verdict")
    progress = QProgressBar()
    progress.setFixedHeight(8)
    progress.setTextVisible(False)
    progress_text = QLabel()
    progress_text.setObjectName("sub")
    verdict_column.addWidget(verdict)
    verdict_column.addWidget(progress)
    verdict_column.addWidget(progress_text)
    hero_row.addLayout(verdict_column, 1)
    fix_stat, fix_number = stat("alert", "#dc2626", "#fef2f2", "to fix")
    fine_stat, fine_number = stat("check-circle", "#15803d", "#f0fdf4", "up to date")
    unknown_stat, unknown_number = stat("help", "#4b5563", "#f3f4f6", "version unknown")
    for box in (fix_stat, fine_stat, unknown_stat):
        hero_row.addWidget(box)

    # ---- two familiar tabs instead of a hidden toggle
    tabs = QFrame()
    tabs.setObjectName("tabs")
    tabs_row = QHBoxLayout(tabs)
    tabs_row.setContentsMargins(4, 4, 4, 4)
    tabs_row.setSpacing(4)
    todo_tab = QPushButton("To do")
    devices_tab = QPushButton("Devices")
    group = QButtonGroup(screen)
    for i, (button, name) in enumerate(((todo_tab, "list"), (devices_tab, "grid"))):
        button.setObjectName("tab")
        button.setCheckable(True)
        button.setIcon(icon(name, size=16))
        button.setIconSize(QSize(16, 16))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        group.addButton(button, i)
        tabs_row.addWidget(button)
    todo_tab.setChecked(True)
    pages = QStackedWidget()
    cards = scroller()
    pages.addWidget(cards)
    devices_page = QWidget()
    devices_column = QVBoxLayout(devices_page)
    devices_column.setContentsMargins(0, 0, 0, 0)
    devices_column.setSpacing(12)
    search = QLineEdit()
    search.setPlaceholderText("Search by name, address or type")
    search.setClearButtonEnabled(True)
    search.addAction(icon("search", "#6b7280", 16), QLineEdit.ActionPosition.LeadingPosition)
    tiles = scroller()
    devices_column.addWidget(search)
    devices_column.addWidget(tiles)
    pages.addWidget(devices_page)
    group.idClicked.connect(pages.setCurrentIndex)

    # ---- short messages that go away by themselves
    toast = QLabel()
    toast.setObjectName("toast")
    toast.hide()
    toast_timer = QTimer(screen)
    toast_timer.setSingleShot(True)
    toast_timer.timeout.connect(toast.hide)

    def say(text):
        toast.setText(text)
        toast.show()
        toast_timer.start(6000)

    def show_last_scan():
        when = settings.value("last_scan")
        last_scan.setText(f"Last scan {datetime.fromisoformat(when):%b %d, %H:%M}" if when else "Not scanned yet")

    # ---- actions
    def change(device, name=None, trust=None, checked_on=None, version=None):
        body = {"Device_Name": name or device["deviceName"], "IP": device["ip"],
                "Device_Version": version or device["deviceVersion"], "Trust": trust, "Checked_On": checked_on}
        try:
            save(body, device["id"])
        except HTTPError as error:
            try:
                say("Could not save: " + json.load(error)["error"])
            except (ValueError, KeyError):
                say("The backend rejected that change.")
            return
        except OSError:
            say("Could not save that. Is the backend running?")
            return
        reload()

    def rename(device):
        name, ok = QInputDialog.getText(screen, "Rename device", "Name:", QLineEdit.EchoMode.Normal,
                                        device["deviceName"])
        if ok and name.strip():
            change(device, name=name.strip()[:25])

    def edit(device):
        if RegisterDialog(screen, device).exec():
            reload()

    def delete(device):
        answer = QMessageBox.question(screen, "Delete device",
                                      f"Remove {device['deviceName']} from the list? A later scan may add it again.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            urlopen(Request(f"{API_URL}/{device['id']}", method="DELETE"), timeout=3).close()
        except OSError:
            say("Could not delete. Is the backend running?")
            return
        say(f"Removed {device['deviceName']}.")
        reload()

    def draw_tiles():
        tiles.setWidget(tile_grid(shown["devices"], shown["statuses"], get_version, edit, delete, search.text()))

    def draw_summary(devices, statuses, latest):
        items = attention(devices, statuses)
        fine = sum(status in FINE for status in statuses)
        verdict.setText(headline(devices, statuses))
        progress.setRange(0, max(len(devices), 1))
        progress.setValue(fine)
        progress.setVisible(bool(devices))
        progress_text.setText(f"{fine} of {len(devices)} {'device is' if len(devices) == 1 else 'devices are'} up to date"
                              if devices else "Your devices will appear here after a scan.")
        fix_number.setText(str(len(items)))
        fine_number.setText(str(fine))
        unknown_number.setText(str(statuses.count("UNKNOWN")))
        todo_tab.setText(f"To do  {len(items)}" if items else "To do")
        devices_tab.setText(f"Devices  {len(devices)}")
        if devices:
            empty = empty_state("check-circle", "#15803d", "#f0fdf4", "You're all set",
                                "Nothing needs your attention right now.")
        else:
            start = QPushButton("Scan network")
            start.setObjectName("big")
            start.setIcon(icon("scan", "white", 18))
            start.clicked.connect(run_scan)
            empty = empty_state("wifi", "#2563eb", "#eff6ff", "Let's see what's on your Wi-Fi",
                                "Scan to find the devices on this network.", start)
        cards.setWidget(card_list(devices, statuses, latest, lambda device, trust: change(device, trust=trust),
                                  rename, edit, lambda device: change(device, checked_on=date.today().isoformat()),
                                  lambda url: QDesktopServices.openUrl(QUrl(url)), empty))

    def reload():
        try:
            # computers enrolled in Fleet report themselves; nothing to type or scan for those
            linked = sync_fleet()
            fill_types()
        except OSError:
            linked = {}
        try:
            # ponytail: blocks the UI up to 3s; use a thread if the backend gets slow
            with urlopen(API_URL, timeout=3) as response:
                devices = json.load(response)
        except OSError:
            verdict.setText("Can't reach your device list")
            progress_text.setText("The backend is not running. Start the app with run.py.")
            cards.setWidget(QWidget())
            return
        for device in devices:
            device["fleet"] = linked.get(device["id"])
        latest = settings.value("latest_by_type", {}) or {}
        types[:] = sorted({device["deviceType"] for device in devices if device["deviceType"]})
        # a version typed under "Latest versions" wins; otherwise use the published release data
        statuses = [status_of(device["deviceVersion"], latest[device["deviceType"]])
                    if latest.get(device["deviceType"]) else
                    releases.status(device["deviceType"], device["deviceVersion"]) for device in devices]
        statuses = [with_check(s, device.get("checkedOn")) for s, device in zip(statuses, devices)]
        fetch_releases(types)
        shown["devices"], shown["statuses"] = devices, statuses
        draw_summary(devices, statuses, latest)
        draw_tiles()

    # release data comes from the internet, so fetch it off the window's thread
    loader = ThreadPoolExecutor(1)
    loading = None
    loading_timer = QTimer(screen)
    loading_timer.setInterval(300)

    def fetch_releases(kinds):
        nonlocal loading
        wanted = releases.missing(kinds)
        if wanted and (loading is None or loading.done()):
            loading = loader.submit(releases.load, wanted)
            loading_timer.start()

    def releases_ready():
        if loading.done():
            loading_timer.stop()
            reload()

    loading_timer.timeout.connect(releases_ready)

    def make_link(device=None):
        """A one-time invite link, or None (after saying why)."""
        body = {"label": device["deviceName"][:40] if device else "Add device", "deviceId": device and device["id"]}
        request = Request(API_URL.removesuffix("/devices") + "/invites",
                          json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=3) as response:
                token = json.load(response)["token"]
            host = my_ip()
        except OSError:
            say("Could not make an invite. Is the backend running?")
            return None
        # ponytail: a link to this computer works on the same Wi-Fi; put the backend online to invite anyone
        return f"http://{f'[{host}]' if ':' in host else host}:8080/join.html#{token}"

    def invite(device):
        """For a device already in the list: the link fills in that device."""
        who = device["deviceName"]
        link = make_link(device)
        if not link:
            return
        QApplication.clipboard().setText(link)
        box = QMessageBox(QMessageBox.Icon.Information, "Invite link copied",
                          f"Text this link to the owner of {who}:\n\n{link}\n\n"
                          "It works once, for 7 days, on the same Wi-Fi as this computer.", parent=screen)
        box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.exec()

    def type_version(device):
        version, ok = QInputDialog.getText(screen, "Type the version",
                                           f"Version of {device['deviceName']}\n{where_version(device['deviceType'])}")
        if ok and version.strip():
            change(device, version=version.strip()[:30])

    def get_version(device):
        box = QMessageBox(QMessageBox.Icon.Question, "Get version",
                          f"The app can't read the version of {device['deviceName']} from the network.\n\n"
                          "Send its owner a link so the device reports it, or type it in yourself.", parent=screen)
        link = box.addButton("Send them a link", QMessageBox.ButtonRole.AcceptRole)
        typed = box.addButton("Type it in", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        if box.clickedButton() is link:
            invite(device)
        elif box.clickedButton() is typed:
            type_version(device)

    def add_this_computer():
        try:
            register_this_computer()
        except OSError:
            say("Could not add this computer. Is the backend running?")
            return
        say("Added this computer.")
        reload()

    def add_device():
        AddDeviceDialog(screen, make_link, add_this_computer, run_scan, register).exec()
        reload()

    def register():
        if RegisterDialog(screen).exec():  # true only after a successful save
            reload()

    # the scan runs on its own thread; only the timer below touches the window
    worker = ThreadPoolExecutor(1)
    timer = QTimer(screen)
    timer.setInterval(200)
    job = None

    def run_scan():
        nonlocal job
        if job is not None and not job.done():
            return
        scan_button.setEnabled(False)
        scan_button.setText("Scanning…")
        busy.show()
        job = worker.submit(scan)
        timer.start()

    def finish_scan(message):
        timer.stop()
        busy.hide()
        scan_button.setEnabled(True)
        scan_button.setText("Scan network")
        say(message)

    def check_scan():
        if not job.done():
            return
        try:
            found, added = job.result()
        except OSError:
            finish_scan("Scan failed. Check your Wi-Fi and that the backend is running.")
            return
        except Exception as error:  # never leave the screen saying "Scanning…"
            traceback.print_exc()  # keep the details for whoever has to fix it
            finish_scan(f"Scan failed unexpectedly ({type(error).__name__}).")
            return
        settings.setValue("last_scan", datetime.now().isoformat(timespec="minutes"))
        show_last_scan()
        reload()
        finish_scan(f"Found {found} devices, {added} new." if added else f"Found {found} devices. Nothing new.")
        if added:
            todo_tab.click()  # new devices wait in To do
            QApplication.alert(screen.window())  # draw attention if the app is in the background

    timer.timeout.connect(check_scan)

    def edit_versions():
        latest = settings.value("latest_by_type", {}) or {}
        dialog = VersionsDialog(types, latest, screen)
        if dialog.exec():
            settings.setValue("latest_by_type", {**latest, **dialog.values()})
            reload()

    rescan_timer = QTimer(screen)
    rescan_timer.setInterval(15 * 60 * 1000)
    rescan_timer.timeout.connect(run_scan)
    auto_rescan.toggled.connect(lambda on: rescan_timer.start() if on else rescan_timer.stop())
    versions_action.triggered.connect(edit_versions)
    search.textChanged.connect(draw_tiles)
    scan_button.clicked.connect(run_scan)
    add_button.clicked.connect(add_device)

    layout.addLayout(header)
    layout.addWidget(busy)
    layout.addWidget(hero)
    layout.addWidget(tabs, alignment=Qt.AlignmentFlag.AlignLeft)
    layout.addWidget(pages, 1)
    layout.addWidget(toast, alignment=Qt.AlignmentFlag.AlignHCenter)
    show_last_scan()
    reload()
    return screen
