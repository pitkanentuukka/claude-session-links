#!/bin/sh
# Register claude-session-handler for claude-session:// links (current user only).
# Linux: ./install.sh [TERMINAL]     e.g. ./install.sh kitty
# macOS: ./install.sh
set -eu

here=$(cd "$(dirname "$0")" && pwd)
handler="$here/claude-session-handler"
terminal="${1:-}"

# These characters have a special meaning in the files written below
check_path() {
    case "$1" in
        *[\"\`\$\\%]*) echo "Can't use this path, it contains \" \` \$ \\ or %: $1" >&2; exit 1 ;;
    esac
}
check_path "$handler"

install_linux() {
    case "$terminal" in
        *[!a-z0-9-]*) echo "Not a terminal name: $terminal" >&2; exit 1 ;;
    esac
    apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
    mkdir -p "$apps"
    # Quote only when needed: without a desktop environment, xdg-open can't read quotes
    case "$handler" in
        *[!A-Za-z0-9/._+-]*) exec_path="\"$handler\"" ;;
        *) exec_path=$handler ;;
    esac
    cat > "$apps/claude-session.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Claude Session Handler
Exec=$exec_path${terminal:+ --terminal $terminal} %u
MimeType=x-scheme-handler/claude-session;
NoDisplay=true
EOF
    xdg-mime default claude-session.desktop x-scheme-handler/claude-session
    if command -v update-desktop-database >/dev/null; then
        update-desktop-database "$apps"
    fi
}

# macOS only gives links to apps, so build a tiny one that passes them on.
install_mac() {
    [ -z "$terminal" ] || { echo "Choosing a terminal only works on Linux." >&2; exit 1; }
    python=$(command -v python3) && "$python" -c "" || {
        echo "Python 3 is needed. Install it with: xcode-select --install" >&2; exit 1; }
    check_path "$python"
    app="$HOME/Applications/Claude Session Links.app"
    mkdir -p "$HOME/Applications"
    osacompile -o "$app" - <<EOF
on open location link
    do shell script quoted form of "$python" & " " & quoted form of "$handler" & " " & quoted form of link & " >/dev/null 2>&1 &"
end open location
EOF
    plist="$app/Contents/Info.plist"
    plutil -replace CFBundleIdentifier -string io.github.pitkanentuukka.claude-session-links "$plist"
    plutil -replace CFBundleURLTypes -json '[{"CFBundleURLName": "Claude session", "CFBundleURLSchemes": ["claude-session"]}]' "$plist"
    plutil -replace LSUIElement -bool true "$plist"
    codesign --force --sign - "$app"    # the changes above broke the signature
    /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$app"
}

case "$(uname -s)" in
    Darwin) install_mac ;;
    Linux) install_linux ;;
    *) echo "On Windows, run install.ps1 instead." >&2; exit 1 ;;
esac
echo "Installed. claude-session:// links now open with $handler"
