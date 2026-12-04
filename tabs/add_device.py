"""Add a device: four big choices, then just the next step for that choice."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
import qrcode
from PySide6.QtCore import QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QStackedWidget, QVBoxLayout, QWidget)
from styles.icons import icon, pixmap
from utils.installer import mac_installer
from utils.this_computer import my_ip

CHOICES = [  # icon, title, what happens
    ("laptop", "This computer", "Add the computer you're using now"),
    ("users", "Someone else's computer", "They open a link and install a small app"),
    ("phone", "A phone or tablet", "They point the camera at a code"),
    ("tv", "TV, printer or other", "Find it with a scan, or type it in"),
]


def qr_pixmap(text, size=220):
    code = qrcode.QRCode(border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
    code.add_data(text)
    code.make(fit=True)
    cells = code.get_matrix()
    image = QImage(size * 2, size * 2, QImage.Format.Format_RGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    step = size * 2 / len(cells)
    for y, row in enumerate(cells):
        for x, dark in enumerate(row):
            if dark:
                painter.fillRect(int(x * step), int(y * step), int(step + 1), int(step + 1), QColor("#111827"))
    painter.end()
    picture = QPixmap.fromImage(image)
    picture.setDevicePixelRatio(2)
    return picture


class AddDeviceDialog(QDialog):
    def __init__(self, parent, make_link, add_this_computer, scan_network, type_it_in):
        super().__init__(parent)
        self.setWindowTitle("Add a device")
        self.setMinimumWidth(620)
        self.make_link, self.add_this_computer = make_link, add_this_computer
        self.scan_network, self.type_it_in = scan_network, type_it_in
        self.pages = QStackedWidget()
        self.pages.addWidget(self.choose_page())
        self.pages.addWidget(self.share_page())
        self.pages.addWidget(self.other_page())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.addWidget(self.pages)
        self.worker = ThreadPoolExecutor(1)
        self.job = None
        self.timer = QTimer(self)
        self.timer.setInterval(300)
        self.timer.timeout.connect(self.check_installer)

    def heading(self, text, sub=None):
        box = QVBoxLayout()
        title = QLabel(text)
        title.setObjectName("emptyTitle")
        box.addWidget(title)
        if sub:
            line = QLabel(sub)
            line.setObjectName("sub")
            line.setWordWrap(True)
            box.addWidget(line)
        return box

    def choose_page(self):
        page = QWidget()
        column = QVBoxLayout(page)
        column.addLayout(self.heading("What are you adding?"))
        grid = QGridLayout()
        grid.setSpacing(12)
        for i, (name, title, text) in enumerate(CHOICES):
            button = QPushButton()
            button.setObjectName("choice")
            button.setAccessibleName(title)  # what screen readers say
            button.setMinimumHeight(92)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            row = QHBoxLayout(button)
            row.setContentsMargins(16, 12, 16, 12)
            row.setSpacing(14)
            picture = QLabel()
            picture.setPixmap(pixmap(name, "#2563eb", 30))
            words = QVBoxLayout()
            words.setSpacing(2)
            heading = QLabel(title)
            heading.setStyleSheet("font-weight: 700; font-size: 15px;")
            detail = QLabel(text)
            detail.setObjectName("sub")
            detail.setWordWrap(True)
            for part in (picture, heading, detail):  # clicks go to the button underneath
                part.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            words.addWidget(heading)
            words.addWidget(detail)
            row.addWidget(picture)
            row.addLayout(words, 1)
            button.clicked.connect(lambda _, i=i: self.choose(i))
            grid.addWidget(button, i // 2, i % 2)
        column.addLayout(grid)
        return page

    def share_page(self):
        page = QWidget()
        column = QVBoxLayout(page)
        self.share_title = QLabel()
        self.share_title.setObjectName("emptyTitle")
        self.share_text = QLabel()
        self.share_text.setObjectName("sub")
        self.share_text.setWordWrap(True)
        column.addWidget(self.share_title)
        column.addWidget(self.share_text)
        self.code = QLabel()
        self.code.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(self.code)
        self.link = QLineEdit()
        self.link.setReadOnly(True)
        column.addWidget(self.link)
        self.note = QLabel()
        self.note.setObjectName("small")
        self.note.setWordWrap(True)
        column.addWidget(self.note)
        row = QHBoxLayout()
        copy = QPushButton("Copy link")
        copy.setIcon(icon("link", size=16))
        copy.clicked.connect(lambda: (QApplication.clipboard().setText(self.link.text()), copy.setText("Copied")))
        text = QPushButton("Send by text")
        text.setIcon(icon("phone", size=16))
        text.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(
            "sms:&body=" + quote("Add your device to my network check: " + self.link.text()))))
        done = QPushButton("Done")
        done.setObjectName("primary")
        done.clicked.connect(self.accept)
        row.addWidget(copy)
        row.addWidget(text)
        row.addStretch()
        row.addWidget(done)
        column.addLayout(row)
        return page

    def other_page(self):
        page = QWidget()
        column = QVBoxLayout(page)
        column.addLayout(self.heading("TV, printer or other",
                                      "These can't install an app. Find them on the network, or add one yourself."))
        for name, title, action in (("scan", "Scan the network", self.scan_network),
                                    ("keyboard", "Type in its details", self.type_it_in)):
            button = QPushButton(f"  {title}")
            button.setObjectName("choice")
            button.setIcon(icon(name, "#2563eb", 26))
            button.setIconSize(QSize(26, 26))
            button.clicked.connect(lambda _, action=action: (self.accept(), action()))
            column.addWidget(button)
        column.addStretch()
        return page

    def choose(self, i):
        if i == 0:
            self.accept()
            self.add_this_computer()
            return
        if i == 3:
            self.pages.setCurrentIndex(2)
            return
        link = self.make_link()
        if not link:
            return  # make_link already said why
        computer = i == 1
        self.share_title.setText("Send them this link" if computer else "Point the phone's camera at this code")
        self.share_text.setText(
            "They open it on the computer they're adding, agree, and install a small app. It reports by itself."
            if computer else "Or text them the link. They agree and confirm their version. Nothing to install.")
        self.code.setPixmap(qr_pixmap(link))
        self.link.setText(link)
        self.link.setCursorPosition(0)  # show the start of the link
        self.note.setText("Works once, for 7 days, on this Wi-Fi.")
        self.pages.setCurrentIndex(1)
        if computer:  # have the Mac installer ready for when they open the link
            self.note.setText("Preparing the Mac installer…  Works once, for 7 days, on this Wi-Fi.")
            self.job = self.worker.submit(mac_installer, my_ip())
            self.timer.start()

    def check_installer(self):
        if not self.job.done():
            return
        self.timer.stop()
        try:
            self.job.result()
            self.note.setText("Mac installer ready.  Works once, for 7 days, on this Wi-Fi.")
        except OSError as error:
            self.note.setText(f"Mac installer unavailable ({error}); they'll get a Terminal command instead. "
                              "Works once, for 7 days, on this Wi-Fi.")
