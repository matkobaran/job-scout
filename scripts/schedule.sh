#!/usr/bin/env bash
# Run `job-scout run` every few hours on macOS with launchd.
# launchd (unlike cron) also runs a missed job after the Mac wakes from sleep.
#
#   scripts/schedule.sh install [hours]   # default every 3 hours
#   scripts/schedule.sh uninstall
#   scripts/schedule.sh status
set -euo pipefail

LABEL="io.github.matkobaran.job-scout"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$PROJECT_DIR/data/job-scout.log"

case "${1:-}" in
  install)
    hours="${2:-3}"
    uv_bin="$(command -v uv)" || { echo "uv not found in PATH"; exit 1; }
    mkdir -p "$PROJECT_DIR/data" "$HOME/Library/LaunchAgents"
    cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>WorkingDirectory</key><string>$PROJECT_DIR</string>
  <key>ProgramArguments</key>
  <array>
    <string>$uv_bin</string><string>run</string><string>--frozen</string>
    <string>job-scout</string><string>-v</string><string>run</string>
  </array>
  <key>StartInterval</key><integer>$((hours * 3600))</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict>
</plist>
PLIST
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    launchctl bootstrap "gui/$(id -u)" "$PLIST"
    echo "Installed: every $hours h (and once now). Log: $LOG"
    ;;
  uninstall)
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    rm -f "$PLIST"
    echo "Removed."
    ;;
  status)
    launchctl print "gui/$(id -u)/$LABEL" 2>/dev/null | grep -E "state|last exit|run interval" \
      || echo "Not installed."
    echo "--- last log lines ($LOG)"; tail -n 15 "$LOG" 2>/dev/null || true
    ;;
  *)
    sed -n '2,8p' "$0"; exit 1 ;;
esac
