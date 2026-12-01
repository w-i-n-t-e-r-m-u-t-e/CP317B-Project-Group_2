#!/bin/sh
# Device Manager helper for macOS and Linux.
# Reports this computer's system and version, and nothing else.
#
#   sh helper.sh install TOKEN SERVER   report now, then every hour
#   sh helper.sh report                 report once
#   sh helper.sh status                 show what the server has stored
#   sh helper.sh uninstall              stop, and delete this computer's data from the server
set -eu

DIR="$HOME/.device-manager"
CONFIG="$DIR/config"
LABEL="com.cp317.device-manager"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

fail() { echo "$*" >&2; exit 1; }

load_config() {
  [ -f "$CONFIG" ] || fail "The helper is not installed."
  TOKEN=$(sed -n 1p "$CONFIG")
  SERVER=$(sed -n 2p "$CONFIG")
}

system_info() {
  if [ "$(uname)" = Darwin ]; then
    TYPE=macOS
    VERSION=$(sw_vers -productVersion)
  else
    TYPE=$(. /etc/os-release && echo "${NAME:-Linux}")
    VERSION=$(. /etc/os-release && echo "${VERSION_ID:-}")
    [ -n "$VERSION" ] || VERSION=$(uname -r)
  fi
  # keep only characters that are safe inside JSON
  TYPE=$(printf '%s' "$TYPE" | tr -cd 'A-Za-z0-9 ._-' | cut -c1-30)
  VERSION=$(printf '%s' "$VERSION" | tr -cd 'A-Za-z0-9._-' | cut -c1-30)
}

call() {  # call METHOD PATH [JSON]
  if [ $# -ge 3 ]; then
    curl -fsSg -m 20 -X "$1" "$SERVER$2" -H "Authorization: Bearer $TOKEN" \
      -H "Content-Type: application/json" -d "$3"
  else
    curl -fsSg -m 20 -X "$1" "$SERVER$2" -H "Authorization: Bearer $TOKEN"
  fi
}

report() {
  system_info
  call POST /api/v1/report "{\"type\":\"$TYPE\",\"version\":\"$VERSION\"}" >/dev/null
  echo "Reported $TYPE $VERSION"
}

schedule() {
  if [ "$(uname)" = Darwin ]; then
    mkdir -p "$(dirname "$PLIST")"
    cat > "$PLIST" <<PLIST_END
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/sh</string><string>$DIR/helper.sh</string><string>report</string></array>
  <key>StartInterval</key><integer>3600</integer>
  <key>RunAtLoad</key><true/>
</dict></plist>
PLIST_END
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    launchctl bootstrap "gui/$(id -u)" "$PLIST"
  else
    { crontab -l 2>/dev/null | grep -vF "$DIR/helper.sh" || true
      echo "17 * * * * /bin/sh '$DIR/helper.sh' report >/dev/null 2>&1"; } | crontab -
  fi
}

unschedule() {
  if [ "$(uname)" = Darwin ]; then
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    rm -f "$PLIST"
  else
    { crontab -l 2>/dev/null | grep -vF "$DIR/helper.sh" || true; } | crontab -
  fi
}

case "${1:-}" in
  install)
    [ $# -eq 3 ] || fail "Usage: sh helper.sh install TOKEN SERVER"
    printf '%s' "$2" | grep -Eq '^[A-Za-z0-9_-]{20,100}$' || fail "That code does not look right."
    printf '%s' "$3" | grep -Eq '^https?://[^[:space:]"]+$' || fail "The server must start with http:// or https://"
    TOKEN=$2
    SERVER=${3%/}
    report || fail "Could not reach $SERVER. Nothing was installed."
    mkdir -p "$DIR"
    chmod 700 "$DIR"
    cp "$0" "$DIR/helper.sh"
    printf '%s\n%s\n' "$TOKEN" "$SERVER" > "$CONFIG"
    chmod 600 "$CONFIG"
    schedule
    echo "Installed. This computer now reports every hour."
    echo "To stop and delete your data: sh $DIR/helper.sh uninstall"
    ;;
  report) load_config; report ;;
  status) load_config; call GET /api/v1/me; echo ;;
  uninstall)
    load_config
    unschedule
    if call DELETE /api/v1/me >/dev/null; then
      echo "Your data was deleted from the server."
    else
      echo "Could not reach the server. Ask its owner to delete this device."
    fi
    rm -rf "$DIR"
    echo "Uninstalled."
    ;;
  *) fail "Usage: sh helper.sh install TOKEN SERVER | report | status | uninstall" ;;
esac
