#!/bin/sh
# Makes "Device Manager.app" in ~/Applications, so the app opens like any other Mac app.
# It starts this project folder's run.py; run this script again if you move the folder.
set -eu
ROOT=$(cd "$(dirname "$0")" && pwd)
APP="$HOME/Applications/Device Manager.app"
[ -x "$ROOT/.venv/bin/python" ] || { echo "Set up the project first (see README)."; exit 1; }

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Device Manager</string>
  <key>CFBundleDisplayName</key><string>Device Manager</string>
  <key>CFBundleIdentifier</key><string>ca.cp317.group2.devicemanager</string>
  <key>CFBundleVersion</key><string>1.0</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleExecutable</key><string>DeviceManager</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>LSUIElement</key><true/>
</dict></plist>
PLIST

# the launcher: starts the backend and the window, and logs any errors
cat > "$APP/Contents/MacOS/DeviceManager" <<LAUNCH
#!/bin/sh
cd "$ROOT" || exit 1
if pgrep -f "$ROOT/main/main.py" >/dev/null; then exit 0; fi  # already open
osascript -e 'display notification "Starting… the first time can take a minute." with title "Device Manager"'
exec ./.venv/bin/python run.py >> "\$HOME/Library/Logs/DeviceManager.log" 2>&1
LAUNCH
chmod +x "$APP/Contents/MacOS/DeviceManager"

# the icon: the app's Wi-Fi badge at every size macOS asks for
ICONSET=$(mktemp -d)/AppIcon.iconset
mkdir -p "$ICONSET"
QT_QPA_PLATFORM=offscreen "$ROOT/.venv/bin/python" - "$ICONSET" "$ROOT" <<'PY' 2>/dev/null
import sys
sys.path.insert(0, sys.argv[2])
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter
from PySide6.QtWidgets import QApplication
app = QApplication([])
from styles.icons import pixmap
for size in (16, 32, 128, 256, 512):
    for scale in (1, 2):
        px = size * scale
        image = QImage(px, px, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        p = QPainter(image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        fill = QLinearGradient(0, 0, 0, px)
        fill.setColorAt(0, QColor("#3b82f6"))
        fill.setColorAt(1, QColor("#1d4ed8"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(fill)
        margin = px * 0.1
        p.drawRoundedRect(QRectF(margin, margin, px - 2 * margin, px - 2 * margin), px * 0.2, px * 0.2)
        mark = pixmap("wifi", "white", max(8, int(px * 0.5 / 2)))
        p.drawPixmap(QRectF(px * 0.25, px * 0.25, px * 0.5, px * 0.5), mark, QRectF(mark.rect()))
        p.end()
        image.save(f"{sys.argv[1]}/icon_{size}x{size}{'@2x' if scale == 2 else ''}.png")
PY
iconutil -c icns "$ICONSET" -o "$APP/Contents/Resources/AppIcon.icns"
touch "$APP"  # make Finder notice the new icon
echo "Made $APP"
echo "Open it from Launchpad, Spotlight, or drag it to the Dock."
