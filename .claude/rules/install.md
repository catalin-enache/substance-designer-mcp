---
paths:
  - "install.py"
  - "uninstall.py"
---

# The installer and the registration

(AGENTS.md, Deploying and diagnosing, points here.)

**Both scripts run under uv's Python 3.13** (DECISIONS.md, Project rules): `uv run --python 3.13 install.py`. The
installer finds uv in `UV`, which `uv run` sets, else on PATH (`find_uv`). It installs nothing without one, or with
one that doesn't start or is older than 0.8 (`UV_MIN`). uv makes `mcp_server/venv` (`uv venv --clear`, unless the venv
there runs Python 3.13) and installs into it (`uv pip install`): the venv holds no pip. Both uv calls run in this
folder, so that the uv settings of the folder the installer was started in don't apply. The commands the skill and the
uninstaller's note give run the scripts with `uv run --no-project` (`uv_run`): in a folder with a pyproject.toml, `uv
run` made a .venv and a uv.lock there. With mcp_server/venv active, `uv run` takes its Python, and the uninstaller's
note says to run `deactivate` first.

**Registration is per folder, or in every folder, as the user answers the installer** (README.md, "Where the tools are
available"; ROADMAP item 5). Per folder is `claude mcp add --scope local`: the installer runs it in this folder on that
answer or `--scope folder` (`folder_only` in `install.py`), and a user runs it in another folder. Every folder is
`claude mcp add --scope user`. The installer runs it (`register_every_folder`) on that answer or `--scope every-folder`.
The skill never gives that command to an agent. The repository ships no `.mcp.json` (the user, 2026-12-05), so in this
folder only the installer's registrations exist. Each answer takes ours out of the other place with `claude mcp remove`,
once ours is registered where the answer puts it: the this-folder answer from every folder (`-s user`), and the
every-folder answer from this folder (`-s local`). The every-folder answer leaves other folders' local entries of ours
as they are. Once ours is in every folder, step 3 lists them. The installer runs every `claude` command in this folder, where
Claude Code keys this folder's local entry, by its resolved path. The installer asks before it installs anything, and
only on a terminal; without one and without `--scope`, it takes the default answer: every folder, unless an entry of
ours is in this folder only. It lists every folder first. It writes a user skill (`skill_text`) telling sessions
elsewhere how to register in their folder, or how to run the installer again for every folder. `uninstall.py` removes
the skill, the plugin, the token, every folder's local registration and the user-scope one. It asks first, only on a
terminal: without one and without `--yes`, it removes nothing and says so, and the skill gives its command with
`--yes`, to run on the user's word. Both scripts read `~/.claude.json` with `install.py`'s code, and touch only entries
running this repo's `server.py`.
