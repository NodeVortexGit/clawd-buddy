#!/bin/sh
# One-time setup of Clawd's desktop app on macOS and Linux. Safe to run again. Needs no administrator rights and
# changes nothing outside ~/.clawd-buddy.
#   sh setup.sh             set up
#   sh setup.sh --remove    take everything it made away again
set -eu
own="$HOME/.clawd-buddy"
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if [ "${1:-}" = "--remove" ]; then
    run="$own/run"; [ -n "${XDG_RUNTIME_DIR:-}" ] && run="$XDG_RUNTIME_DIR/clawd-buddy"
    if [ -d "$run" ]; then : > "$run/quit"; sleep 1; rm -rf -- "$run"; fi
    rm -rf -- "$own/venv" "$own/run" "$own/config.json" "$own/hidden"
    rmdir "$own" 2>/dev/null || true
    echo "Removed. To take the add-on away too: claude plugin uninstall clawd-buddy@clawd-buddy"
    exit 0
fi

mkdir -p "$own" && chmod 700 "$own"
finish() {
    printf '{"python": "%s"}\n' "$1" > "$own/config.json"
    echo "Clawd is ready. Start a new Claude Code session, or run /reload-plugins in this one."
    exit 0
}

# Linux desktops with layer shell: the system's own GTK does it, nothing to download.
if [ "$(uname -s)" = Linux ] && [ -n "${WAYLAND_DISPLAY:-}" ] && [ -x /usr/bin/python3 ]; then
    if /usr/bin/python3 "$here/app/main.py" --check 2>/dev/null | grep -q '^ok: layer$'; then finish /usr/bin/python3; fi
fi

if command -v uv >/dev/null 2>&1; then
    uv venv --quiet --allow-existing --python '>=3.10' "$own/venv"
    uv pip install --quiet --python "$own/venv/bin/python" 'PySide6-Essentials>=6.7,<7'
else
    py=
    for p in python3 python3.14 python3.13 python3.12 python3.11 python3.10 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
        if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys, venv, ensurepip; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then py=$p; break; fi
    done
    if [ -z "$py" ]; then
        echo "Clawd needs Python 3.10 or newer (with venv), or uv, and found neither." >&2
        echo "  macOS:         brew install python     (or the installer from https://www.python.org/downloads/)" >&2
        echo "  Debian/Ubuntu: sudo apt install python3-venv" >&2
        echo "  Fedora:        sudo dnf install python3" >&2
        exit 2
    fi
    "$py" -m venv "$own/venv"
    "$own/venv/bin/python" -m pip install --quiet --disable-pip-version-check 'PySide6-Essentials>=6.7,<7'
fi
"$own/venv/bin/python" "$here/app/main.py" --check
finish "$own/venv/bin/python"
