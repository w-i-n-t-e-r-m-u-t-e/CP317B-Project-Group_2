"""Small building blocks shared by the screens."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QToolButton, QWidget
from styles.icons import icon, pixmap


def badge(name, color, background, size=44, radius=None):
    """An icon on a tinted circle (or rounded square)."""
    label = QLabel()
    label.setFixedSize(size, size)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setPixmap(pixmap(name, color, size // 2))
    label.setStyleSheet(f"background: {background}; border-radius: {size // 2 if radius is None else radius}px;")
    return label


def pill(text, icon_name, color, background):
    """A small coloured label such as "Up to date"."""
    box = QWidget()
    box.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)  # lets a plain widget draw its background
    box.setStyleSheet(f"background: {background}; border-radius: 10px;")
    row = QHBoxLayout(box)
    row.setContentsMargins(8, 3, 10, 3)
    row.setSpacing(5)
    mark = QLabel()
    mark.setPixmap(pixmap(icon_name, color, 14))
    words = QLabel(text)
    words.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: 600;")
    row.addWidget(mark)
    row.addWidget(words)
    return box


def icon_button(name, tip, object_name="icon", size=20):
    """A button that is just an icon; the tooltip says what it does."""
    button = QToolButton()
    button.setObjectName(object_name)
    button.setIcon(icon(name, size=size))
    button.setIconSize(QSize(size, size))
    button.setToolTip(tip)
    button.setAccessibleName(tip)  # screen readers say the tooltip
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button
