ACCENT = "#2563eb"

# one stylesheet for the whole app
APP_STYLE = f"""
QWidget {{ background: #f4f6fa; color: #111827; font-size: 14px; }}
QLabel {{ background: transparent; }}
QLabel#title {{ font-size: 20px; font-weight: 700; }}
QLabel#verdict {{ font-size: 24px; font-weight: 700; }}
QLabel#sub, QLabel#small {{ color: #6b7280; }}
QLabel#small {{ font-size: 12px; }}
QLabel#number {{ font-size: 22px; font-weight: 700; }}
QLabel#cardTitle {{ font-weight: 700; font-size: 15px; }}
QLabel#emptyTitle {{ font-size: 20px; font-weight: 700; }}
QPushButton, QToolButton {{ background: white; border: 1px solid #d1d5db; border-radius: 8px; padding: 8px 14px; }}
QPushButton:hover, QToolButton:hover {{ border-color: {ACCENT}; background: #f8faff; }}
QPushButton:disabled {{ color: #9ca3af; }}
QPushButton#primary {{ background: {ACCENT}; border-color: {ACCENT}; color: white; font-weight: 600; }}
QPushButton#primary:hover {{ background: #1d4ed8; }}
QPushButton#primary:disabled {{ background: #93c5fd; border-color: #93c5fd; }}
QPushButton#big {{ background: {ACCENT}; border-color: {ACCENT}; color: white; font-weight: 600; padding: 11px 20px; font-size: 15px; }}
QPushButton#big:hover {{ background: #1d4ed8; }}
QPushButton#big:disabled {{ background: #93c5fd; border-color: #93c5fd; }}
QToolButton#icon {{ padding: 9px; }}
QToolButton#icon::menu-indicator, QToolButton#more::menu-indicator {{ image: none; width: 0; }}
QToolButton#more {{ border: none; background: transparent; padding: 4px; }}
QToolButton#more:hover {{ background: #f3f4f6; }}
QPushButton#choice {{ text-align: left; padding: 18px 16px; font-size: 15px; font-weight: 600; min-height: 56px; }}
QPushButton#small {{ padding: 4px 10px; font-size: 12px; }}
QFrame#tabs {{ background: #e5e7eb; border-radius: 10px; }}
QPushButton#tab {{ border: none; border-radius: 8px; padding: 8px 18px; color: #4b5563; font-weight: 600; background: transparent; }}
QPushButton#tab:checked {{ background: white; color: #111827; }}
QFrame#card, QFrame#tile, QFrame#stat, QFrame#hero {{ background: white; border: 1px solid #e5e7eb; border-radius: 14px; }}
QFrame#card QLabel, QFrame#tile QLabel, QFrame#stat QLabel, QFrame#hero QLabel {{ background: transparent; border: none; }}
QLineEdit {{ background: white; border: 1px solid #d1d5db; border-radius: 8px; padding: 9px; }}
QLineEdit:focus {{ border-color: {ACCENT}; }}
QProgressBar {{ background: #e5e7eb; border: none; border-radius: 4px; }}
QProgressBar::chunk {{ background: #16a34a; border-radius: 4px; }}
QProgressBar#busy::chunk {{ background: {ACCENT}; }}
QLabel#toast {{ background: #111827; color: white; border-radius: 10px; padding: 10px 16px; }}
QMenu {{ background: white; border: 1px solid #e5e7eb; border-radius: 8px; padding: 6px; }}
QMenu::item {{ padding: 8px 18px 8px 10px; border-radius: 6px; }}
QMenu::item:selected {{ background: #eff6ff; color: #111827; }}
QScrollArea {{ border: none; }}
"""
