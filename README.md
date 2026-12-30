# clawd-buddy

A small Clawd on your desktop for every Claude Code session. He stands in the bottom right corner above your other windows, wears a face for what the session is doing, and opens a window when Claude has a question. Works on Windows, macOS and Linux.

![Clawd's faces](docs/faces.png)

*An unofficial fan project, not made or endorsed by Anthropic. Clawd and Claude belong to Anthropic.*

## Install

At the prompt of a Claude Code terminal session:

```
/plugin install clawd-buddy --marketplace NodeVortexGit/clawd-buddy
```

Then, once:

```
/clawd-buddy:setup
```

Or tell your Claude Code: *"Install clawd-buddy from github.com/NodeVortexGit/clawd-buddy and follow its AGENTS.md."*

Setup needs Python 3.10+ or [uv](https://docs.astral.sh/uv/). It keeps to `~/.clawd-buddy` and needs no administrator rights. To run it yourself from a clone: `sh setup.sh` (macOS, Linux) or `powershell -ExecutionPolicy Bypass -File setup.ps1` (Windows).

## What he does

- **Faces**: ready, thinking, reading, writing, on the web, working, question, permission, done, a small slip, an error, tidying memory, asleep.
- **Hover** shows the session's title, what it is doing, your last message, how full its context is, the model and the folder.
- **Drag** him anywhere. **Double-click** sends him home.
- **Questions** open in a window next to him: pick an answer or type your own. The terminal shows the same question, and whichever you answer first counts. Permission requests are still answered in the terminal.
- **Cloud sessions** that are running get a Clawd standing on a cloud, while a session on your computer is connected to Remote Control (`/remote-control`). Anthropic's list gives only a name and whether it is running. Right-click opens claude.ai/code.
- `/clawd off` hides him, `/clawd on` brings him back.

## Privacy

Everything stays on your computer. The add-on writes small files with the session's state, folder and the first 160 characters of your last message, in `$XDG_RUNTIME_DIR/clawd-buddy` on Linux and `~/.clawd-buddy/run` elsewhere, and removes a session's files when it ends. It uses no tokens. Only setup downloads anything (Qt, from PyPI).

## Limits

- On GNOME, fullscreen apps can cover him: GNOME gives no program a place above them.
- The faces and the size are at the top of `app/core.py` (`PX`).

## Remove

`sh setup.sh --remove` or `setup.ps1 -Remove`, then `claude plugin uninstall clawd-buddy@clawd-buddy`.

## To Anthropic

If you would like Clawd on the desktop to be part of Claude Code by default, I'm willing to give you this project for that. Write to me at [ivelinbonev6@pm.me](mailto:ivelinbonev6@pm.me).

MIT licensed (the code, not the character).
