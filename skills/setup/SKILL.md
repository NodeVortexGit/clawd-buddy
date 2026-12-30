---
name: setup
description: Set up, repair or remove the clawd-buddy desktop app (the small Clawd on the person's desktop). Use when clawd-buddy asks for its one-time setup, when Clawd does not appear, or when the person wants him gone.
---

# Setting up Clawd on the desktop

The add-on's files are in `${CLAUDE_PLUGIN_ROOT}`. Setup makes `~/.clawd-buddy` and nothing else: no administrator rights, no change to the shell, PATH or settings.

1. Tell the person in one line what will happen: on Windows, macOS and some Linux desktops this downloads Qt (PySide6, roughly 100 MB) from PyPI into `~/.clawd-buddy/venv`; on Hyprland, Sway and KDE with GTK 4 and gtk4-layer-shell installed it downloads nothing.
2. Run the script for this system:
   - macOS or Linux: `sh "${CLAUDE_PLUGIN_ROOT}/setup.sh"`
   - Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}\setup.ps1"`
3. Exit code 2 means neither Python 3.10+ nor uv was found. The script prints the install command for this system. Installing Python is the person's decision: show them the command and ask before running it.
4. When it ends with "Clawd is ready", ask the person to type `/reload-plugins` or start a new session. Clawd appears in the bottom right corner within about 15 seconds.
5. Ask whether they see him. You cannot see their screen, so do not say he is there until they do.

## If he does not appear

- `/clawd on`, in case he was hidden.
- The app's messages: `$XDG_RUNTIME_DIR/clawd-buddy/log` on Linux, `~/.clawd-buddy/run/log` elsewhere.
- Does a painter work here: run the `python` named in `~/.clawd-buddy/config.json` with `"${CLAUDE_PLUGIN_ROOT}/app/main.py" --check`.
- Over SSH, in a container or in a cloud session there is no desktop to stand on. That is expected.

## Cloud sessions

They show only while a session on this computer is connected to Remote Control (`/remote-control`). Turning it on lets the person reach that session from claude.ai, so leave that choice to them.

## Removing him

Run the same script with `--remove` (macOS, Linux) or `-Remove` (Windows), then `claude plugin uninstall clawd-buddy@clawd-buddy`.
