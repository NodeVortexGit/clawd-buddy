# For agents

**Asked to install this for someone?**

1. `claude plugin install clawd-buddy --marketplace NodeVortexGit/clawd-buddy`
2. Follow [skills/setup/SKILL.md](skills/setup/SKILL.md) from step 1. From a clone, use its folder in place of `${CLAUDE_PLUGIN_ROOT}`.

**Asked to change it?**

- `hooks/register.ts` runs inside Claude Code. It writes what the session is doing to a small file and hands back answers. No Node, no imports.
- `app/core.py` holds everything the systems share: the drawing, the states, where he stands. `app/qt.py` (Windows, macOS, other Linux) and `app/layer.py` (Linux with layer shell) only paint. Put behaviour in `core.py`.
- The two sides meet in files only: `ID.json` (state), `ID.cloud` (cloud sessions), `ID.ask` / `ID.answer` (a question), `app.alive`, `quit`.
- Check with `claude plugin validate .` and `python tests/test_app.py` (needs PySide6). CI runs the tests on Windows, macOS and Linux.
