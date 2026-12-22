#!/bin/sh
# Register claude-session-handler for claude-session:// links (current user only).
# Usage: ./install.sh [TERMINAL]     e.g. ./install.sh kitty
set -eu

here=$(cd "$(dirname "$0")" && pwd)
handler="$here/claude-session-handler"
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
terminal="${1:-}"

# These characters have a special meaning in a .desktop file
case "$handler" in
    *[\"\`\$\\%]*) echo "Move this folder somewhere without \" \` \$ \\ or % in its path." >&2; exit 1 ;;
esac
case "$terminal" in
    *[!a-z0-9-]*) echo "Not a terminal name: $terminal" >&2; exit 1 ;;
esac

mkdir -p "$apps"
cat > "$apps/claude-session.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Claude Session Handler
Exec="$handler"${terminal:+ --terminal $terminal} %u
MimeType=x-scheme-handler/claude-session;
NoDisplay=true
EOF

xdg-mime default claude-session.desktop x-scheme-handler/claude-session
if command -v update-desktop-database >/dev/null; then
    update-desktop-database "$apps"
fi
echo "Installed. claude-session:// links now open with $handler"
