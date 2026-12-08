---
name: add-launchd-job
description: "Creates or fixes a macOS launchd scheduled job in one procedure: design, lint, deploy, real run, notes. A deterministic lint (preflight.py) catches plist interpreter vs shebang mismatches, external CLIs missing from PATH, bare python instead of .venv python, ls+glob counting, log paths, and same-minute schedule collisions, and after kickstart it confirms the exit code of that run. Use for \"make a launchd job\", \"new plist\", \"add a scheduled job\", \"run this daily like cron\", \"kickstart keeps failing\", \"why doesn't my launchd job run\"."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
---

# add-launchd-job

When the author created a new export job, `launchctl kickstart` failed three times in a row. Every mistake was **something you could tell just by reading the files before running them**, so the procedure and a lint pin them down.

| Real mistake | What blocks it |
|---|---|
| A script using bash syntax (`PIPESTATUS`, `shopt`) run by the plist as `/bin/zsh` | P1 |
| `~/.local/bin` missing from the plist PATH, so a CLI there was not found | P2 |
| launchd's `python3` is the system Python (no packages); the interactive shell used another Python | P3 |
| `ls "$D"/*.xlsx` under nullglob: the argument disappears and it counts the cwd | P4 |
| An inventory script run from the wrong cwd | Step 5: absolute-path commands |
| A SQLite snapshot keyed by end date alone, so 7-day and 28-day exports overwrote each other | Design question 1-4 |

## Configure before first use

| Item | What to fill in |
|---|---|
| Label prefix | Your own label prefix, for example `com.yourname.`. Pass `--label-prefix` or set `LAUNCHD_LABEL_PREFIX`. The default `com.example.` is a placeholder. Only jobs with your prefix are compared for schedule collisions. |
| Job inventory | Optional. If you keep a list of your scheduled jobs (a sheet, a Markdown file, a script that generates it), name its update command for step 5. |

## Engine

| Script | Role |
|---|---|
| `scripts/preflight.py --plist P --script S` | Deterministic lint P1-P6, P8. Exit 1 on FAIL. Modifies nothing |
| `scripts/verify_kickstart.sh <label>` | After kickstart, waits for `runs` to go up and returns the exit code of **this run** |
| `tests/run.sh` | Regression: are the reproduced mistakes each caught by their own ID? Run it whenever you change the lint |

```bash
python3 ~/.claude/skills/add-launchd-job/scripts/preflight.py --plist deploy/com.example.foo.plist --script deploy/run_foo.sh --label-prefix com.example.
bash ~/.claude/skills/add-launchd-job/scripts/verify_kickstart.sh com.example.foo
zsh ~/.claude/skills/add-launchd-job/tests/run.sh
```

## Procedure - 6 steps, fixed order

### 1. Design - write the answers before writing files

1. **Pick one interpreter.** Default `/bin/zsh` (it reads `~/.zshenv`, but still declare PATH in the plist). Use the same shell in the shebang and only that shell's syntax. Check: `zsh -n script.sh` (`-n` misses bashisms; P1 scans for them statically).
2. **List external CLIs and their real paths.** For every command the script calls, find its folder with `which <cmd>` and put it in the plist `EnvironmentVariables.PATH`: for example `~/.local/bin`, `/opt/homebrew/bin`, or nvm paths (`~/.nvm/versions/node/<ver>/bin`, a version-pinned path that changes when you upgrade Node).
3. **For Python, create `uv venv .venv` + `uv pip install pkg==x.y.z`** in the project, and have the script call only the absolute `$PWD/.venv/bin/python`. No `|| PY=python3` fallback: if the venv is missing, exit so the failure shows.
4. **State key: "can the same key arrive twice?"** For jobs that write to SQLite, a sheet, or JSON, write down the unique key. A period export must include **an axis that distinguishes periods**, such as `(start date, end date)` or `(end date, period days)`, so 7-day and 28-day exports do not overwrite each other. Decide here whether a rerun upserts or appends.
5. **Logs go to `~/Library/Logs/<label>.log` + `.err.log`.** macOS clears `/tmp` every 3 days. No state files in `/tmp` either.
6. **Side effects and probes.** If the job sends mail, writes to external APIs, or drives a browser, give the script a harmless path such as a `DRY_RUN` env variable. kickstart cannot pass arguments, so before a real run, run it once by hand with `env -i PATH=<plist PATH> /bin/zsh script.sh`.
7. **Time slot.** Keep morning batches in one window (the author's: 06:00-09:00) and never two jobs in the same minute. Once you pick a minute, P6 checks it against the installed jobs.
8. **Label** `<prefix><project-slug>[-<verb>]`, plist file name = label. Keep the plist's source of truth in the repository that owns the job (`deploy/` or `scripts/`), with `REPLACE_HOME` as the home-path placeholder.

### 2. Lint - preflight PASS

```bash
python3 ~/.claude/skills/add-launchd-job/scripts/preflight.py --plist <source plist> --script <script>
```

| ID | Check | FAIL when |
|---|---|---|
| P1 | Interpreter, shebang, syntax | plist shell != shebang / `<shell> -n` fails / zsh with bashisms |
| P2 | PATH | a script command is on the session PATH but not the plist PATH / no PATH declared |
| P3 | Python | `python` or `python3` without a `.venv/bin/` prefix (including assignments and fallbacks) / the venv it points to does not exist |
| P4 | Glob counting | `ls DIR/*.ext`, `$(ls ...`, `ls ... \| wc -l` |
| P5 | Logs | Out/Err missing / `/tmp` / outside `~/Library/Logs` |
| P6 | Schedule | same minute as another job with your prefix in `~/Library/LaunchAgents` |
| P8 | Consistency | `plutil -lint`, Label = file name, label prefix, script and WorkingDirectory exist, `REPLACE_HOME` left in a deployed copy |

A person judges warnings (a `P2` command found nowhere may be a CLI for another machine).

### 3. Deploy

```bash
sed "s#REPLACE_HOME#$HOME#g" deploy/com.example.foo.plist > ~/Library/LaunchAgents/com.example.foo.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.example.foo.plist   # bootout first when redeploying
launchctl print gui/$(id -u)/com.example.foo | grep -E 'state|program'
```

For a job on another Mac: commit the source, push, pull on that machine, and run the same three lines there over ssh. Running preflight once more on the deployed copy lets P8 catch a leftover `REPLACE_HOME`.

### 4. Real-run verification - done means this run's exit code

```bash
bash ~/.claude/skills/add-launchd-job/scripts/verify_kickstart.sh com.example.foo
```

PASS is `last exit code = 0` after `runs` has gone up by one and `state = not running`. Reading `launchctl print` right after kickstart shows the previous run's value. If it is not 0, the script appends the tail of `.err.log`.
For jobs with side effects, replace this with the hand-run dry run from 1-6, and confirm kickstart by watching the log of the next scheduled run.

### 5. Inventory - absolute paths, from any cwd

If you keep an inventory of scheduled jobs, update it now with a command that uses absolute paths (never `cd` first), and commit it in the repository that holds the inventory, even if the job's own repository is elsewhere.

### 6. Operations note

Add a short section in the owning repository's documentation: purpose, machine, time, prerequisites (logged-in session, wake-on-LAN), how to probe it, and when to retire it. Add one line in a plist comment: "runs after/before job X at N:MM".

## Hard rules

1. **Never bootstrap while preflight FAILs.** Three failed kickstarts cost more than a 10-second lint.
2. **kickstart is a real run.** Never kickstart a job that moves money, sends mail, or writes externally without the dry run from 1-6.
3. Keep environment conventions in one place. If you have a separate environment lint, change rules there only, not in two copies.
4. Inventory commands are always absolute-path one-liners. Do not `cd`.

## Out of scope

| Target | Where it belongs |
|---|---|
| Scanning all deployed jobs, retiring and re-enabling them | A separate sweep procedure |
| n8n workflow creation or migration | `n8n-route` |
| Verifying the script's own business logic | The owning project's tests |
