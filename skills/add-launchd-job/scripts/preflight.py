#!/usr/bin/env python3
"""Deterministic lint before creating a launchd job: takes one plist + one script and prints PASS/FAIL.

When the author created a new export job, `launchctl kickstart` failed three times in a row. Every mistake
was "something you could tell just by reading the files before running them". So the checks live here.

  python3 preflight.py --plist deploy/foo.plist --script deploy/run_foo.sh
  python3 preflight.py ... --agents-dir DIR      # override the LaunchAgents folder (tests)
  python3 preflight.py ... --label-prefix com.example.   # your label prefix (or set LAUNCHD_LABEL_PREFIX)

Check IDs (attached to every output line; the regression test judges by these IDs):
  P1 interpreter <-> shebang <-> syntax (including a static bashism scan)
  P2 do the external commands the script calls resolve on the plist PATH
  P3 no bare python calls (.venv/bin/python required)
  P4 no counting files with ls + glob (with nullglob it counts the cwd)
  P5 log paths under ~/Library/Logs
  P6 same-minute schedule collisions (against the jobs in ~/Library/LaunchAgents)
  P8 basic consistency (plutil, Label = file name, label prefix, paths exist)

exit 1 = at least one FAIL. Modifies nothing.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HOME = str(Path.home())

# Configure: the label prefix your own jobs use (e.g. "com.yourname."). Only jobs with this prefix are
# compared for schedule collisions, and new labels must start with it.
DEFAULT_LABEL_PREFIX = os.environ.get("LAUNCHD_LABEL_PREFIX", "com.example.")

SHELLS = {"zsh", "bash", "sh"}
# bash-only syntax that zsh -n does not catch (all returned rc=0 when measured)
BASHISMS = [
    (r"\bPIPESTATUS\b", "PIPESTATUS -> zsh uses lowercase pipestatus"),
    (r"^\s*shopt\b", "shopt -> zsh uses setopt"),
    (r"\bmapfile\b|\breadarray\b", "no mapfile/readarray"),
    (r"\bread\s+(-[a-zA-Z]*a)", "read -a -> zsh uses read -A"),
    (r"\bdeclare\s+-[a-zA-Z]*A", "declare -A -> zsh uses typeset -A"),
    (r"\blocal\s+-n\b", "no local -n (nameref)"),
]
SHELL_BUILTINS = set("""
. : [ [[ alias bg break builtin case cd command continue declare dirs disown do done echo elif else
emulate enable esac eval exec exit export false fc fg fi for function getopts hash history if in jobs
kill let local logout popd printf pushd pwd read readonly return select set setopt shift shopt source
suspend test then time times trap true type typeset ulimit umask unalias unset unsetopt until wait
while { } ! autoload zmodload print integer float
""".split())
# wrappers that pass the command position to the next token - what follows is the real command
WRAPPERS = {"exec", "command", "builtin", "nohup", "time", "sudo", "env", "xargs", "nice", "caffeinate"}
# tokens after which the next token is not a command
NOT_CMD_AFTER = {"function"}


# ---------------------------------------------------------------------------
# utilities
# ---------------------------------------------------------------------------
def expand(p: str | None) -> str | None:
    if p is None:
        return None
    p = p.replace("REPLACE_HOME", HOME).replace("$HOME", HOME).replace("${HOME}", HOME)
    if p.startswith("~/"):
        p = HOME + p[1:]
    return p


def plist_json(path: Path) -> tuple[dict | None, str]:
    r = subprocess.run(["plutil", "-convert", "json", "-o", "-", str(path)], capture_output=True, text=True)
    if r.returncode != 0:
        return None, r.stderr.strip() or r.stdout.strip()
    try:
        return json.loads(r.stdout), ""
    except json.JSONDecodeError as e:
        return None, str(e)


def strip_heredocs(text: str) -> str:
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        m = re.search(r"<<-?\s*['\"]?(\w+)['\"]?", line)
        out.append(line)
        i += 1
        if m:
            tag = m.group(1)
            while i < len(lines) and lines[i].strip() != tag:
                i += 1
            i += 1
    return "\n".join(out)


def strip_comment(line: str) -> str:
    """Remove everything after a # outside quotes. Keeps the shebang."""
    if line.startswith("#!"):
        return line
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == q:
                q = None
        elif ch in "'\"":
            q = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t;("):
            return line[:i]
    return line


def code_lines(text: str) -> list[tuple[int, str]]:
    """(line number, code with comments and heredocs removed), excluding the shebang line"""
    res = []
    for n, line in enumerate(strip_heredocs(text).splitlines(), 1):
        if n == 1 and line.startswith("#!"):
            continue
        c = strip_comment(line)
        if c.strip():
            res.append((n, c))
    return res


# ---------------------------------------------------------------------------
# checks
# ---------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.rows: list[tuple[str, str, str]] = []  # (sev, id, msg)

    def fail(self, cid, msg):
        self.rows.append(("FAIL", cid, msg))

    def warn(self, cid, msg):
        self.rows.append(("warn", cid, msg))

    def ok(self, cid, msg):
        self.rows.append(("ok", cid, msg))

    def has_fail(self, cid=None):
        return any(s == "FAIL" and (cid is None or c == cid) for s, c, _ in self.rows)


def interp_of(argv: list[str]) -> tuple[str | None, str | None]:
    """ProgramArguments -> (interpreter basename, script path). (None, path) if the script runs directly."""
    if not argv:
        return None, None
    first = expand(argv[0])
    base = os.path.basename(first)
    if base == "env" and len(argv) > 1:
        return os.path.basename(argv[1]), (expand(argv[2]) if len(argv) > 2 else None)
    if base in SHELLS or base.startswith("python") or base in {"node", "ruby", "perl"}:
        script = next((expand(a) for a in argv[1:] if not a.startswith("-")), None)
        return base, script
    return None, first


def shebang_of(text: str) -> str | None:
    first = text.splitlines()[0] if text else ""
    if not first.startswith("#!"):
        return None
    parts = first[2:].split()
    if not parts:
        return None
    base = os.path.basename(parts[0])
    if base == "env" and len(parts) > 1:
        base = parts[1]
    return base


def p1_interpreter(rep: Report, argv: list[str], script: Path, text: str) -> str | None:
    interp, _ = interp_of(argv)
    shebang = shebang_of(text)
    shell = None
    if interp is None:
        # the script runs directly -> the shebang is the interpreter
        if shebang is None:
            rep.fail("P1", f"the plist runs the script directly but it has no shebang: {script.name}")
            return None
        if not os.access(script, os.X_OK):
            rep.fail("P1", f"the script runs directly but is not executable: chmod +x {script}")
        interp = shebang
    if shebang and interp and shebang.rstrip("0123456789.") != interp.rstrip("0123456789.") and \
            not (interp in SHELLS and shebang in SHELLS and interp == shebang):
        if interp in SHELLS or shebang in SHELLS:
            rep.fail("P1", f"plist interpreter {interp} != script shebang {shebang} - align them, then write in that shell's syntax")
        else:
            rep.warn("P1", f"plist interpreter {interp} != shebang {shebang}")
    if interp in SHELLS:
        shell = interp
        r = subprocess.run([shell, "-n", str(script)], capture_output=True, text=True)
        if r.returncode != 0:
            rep.fail("P1", f"{shell} -n syntax error: {(r.stderr or r.stdout).strip().splitlines()[-1][:160]}")
        if shell == "zsh":
            for n, line in code_lines(text):
                for pat, why in BASHISMS:
                    if re.search(pat, line):
                        rep.fail("P1", f"L{n} bash-only syntax ({why}) - the plist runs zsh: {line.strip()[:80]}")
        if not rep.has_fail("P1"):
            rep.ok("P1", f"interpreter {shell} = shebang, {shell} -n passes, no bashisms")
    elif interp:
        rep.ok("P1", f"interpreter {interp} (not a shell - syntax check skipped)")
    return shell


def extract_commands(text: str, script_functions: set[str]) -> list[tuple[int, str]]:
    """Extract only tokens in command position, after removing quotes, comments, and heredocs."""
    found = []
    for n, line in code_lines(text):
        try:
            lex = shlex.shlex(line, posix=True, punctuation_chars=True)
            lex.whitespace_split = True
            toks = list(lex)
        except ValueError:
            continue  # unclosed quote (multi-line string) - skip that line
        expect_cmd = True
        for t in toks:
            if t in {";", "|", "||", "&&", "&", "(", ")", "{", "}", "|&"}:
                expect_cmd = True
                continue
            if not expect_cmd:
                continue
            if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):  # skip VAR=...; the next token is the command
                continue
            if t in {"if", "then", "else", "elif", "do", "while", "until", "!", "time"}:
                continue
            if t in WRAPPERS:
                continue
            if t in NOT_CMD_AFTER:
                expect_cmd = False
                continue
            expect_cmd = False
            if t in SHELL_BUILTINS or t in script_functions:
                continue
            if t.startswith(("$", "\"", "'", "-", "`")) or t in {"for", "case", "esac", "fi", "done", "in"}:
                continue
            if "/" in t:
                found.append((n, t))  # absolute/relative path commands: check existence only
                continue
            if not re.match(r"^[A-Za-z0-9_.+-]+$", t):
                continue
            found.append((n, t))
    return found


def p2_path(rep: Report, text: str, env: dict, workdir: str | None):
    plist_path = expand(env.get("PATH")) if env.get("PATH") else None
    funcs = set(re.findall(r"^\s*(?:function\s+)?([A-Za-z_][\w-]*)\s*\(\)\s*\{?", text, re.M))
    funcs |= set(re.findall(r"^\s*function\s+([A-Za-z_][\w-]*)", text, re.M))
    cmds = extract_commands(text, funcs)
    if not plist_path:
        rep.fail("P2", "no EnvironmentVariables.PATH in the plist - launchd's default PATH is only /usr/bin:/bin:/usr/sbin:/sbin (do not rely on ~/.zshenv; declare it in new jobs)")
        plist_path = "/usr/bin:/bin:/usr/sbin:/sbin"
    seen, missing_in_plist, unknown = set(), [], []
    for n, c in cmds:
        if c in seen:
            continue
        seen.add(c)
        if "/" in c:
            cand = expand(c)
            if cand.startswith("/") and not os.path.exists(cand):
                rep.fail("P2", f"L{n} absolute-path command does not exist: {cand}")
            continue
        if shutil.which(c, path=plist_path):
            continue
        sess = shutil.which(c)
        if sess:
            missing_in_plist.append((n, c, os.path.dirname(sess)))
        else:
            unknown.append((n, c))
    for n, c, d in missing_in_plist:
        rep.fail("P2", f"L{n} `{c}` is on the session PATH ({d.replace(HOME, '~')}) but not on the plist PATH - add `{d.replace(HOME, 'REPLACE_HOME')}` to EnvironmentVariables.PATH")
    for n, c in unknown:
        rep.warn("P2", f"L{n} `{c}` not found anywhere on this machine (ignore if it is a function in the script or a CLI for another machine)")
    if not rep.has_fail("P2"):
        rep.ok("P2", f"all {len(seen)} external commands resolve on the plist PATH")


def p3_python(rep: Report, text: str, argv: list[str], workdir: str | None):
    hits = []
    for n, line in code_lines(text):
        for m in re.finditer(r"(?<![\w/.\-])python3?(?![\w.\-])", line):
            hits.append((n, line.strip()[:90]))
            break
    interp, _ = interp_of(argv)
    if interp and interp.startswith("python") and ".venv/bin/" not in expand(argv[0]):
        rep.fail("P3", f"the plist calls `{argv[0]}` directly - launchd's python3 is the system Python (no packages). Use the absolute `.venv/bin/python` path")
    for n, l in hits:
        rep.fail("P3", f"L{n} bare python call or assignment - only `.venv/bin/python` is allowed (no `|| PY=python3` fallback either; exit if the venv is missing): {l}")
    for m in re.finditer(r"([^\s\"'=;]*\.venv/bin/python[0-9.]*)", text):
        ref = expand(m.group(1))
        cand = ref
        if not cand.startswith("/"):
            base = workdir or os.getcwd()
            cand = os.path.normpath(os.path.join(base, cand.replace("$PWD/", "").replace("${PWD}/", "")))
        if not os.path.exists(cand):
            rep.fail("P3", f"the Python that `{m.group(1)}` points to does not exist ({cand} relative to WorkingDirectory) - run `uv venv .venv` first")
        break
    if not rep.has_fail("P3"):
        rep.ok("P3", "no bare python calls" + (" (.venv exists)" if ".venv/bin/python" in text else ""))


def p4_glob(rep: Report, text: str):
    nullglob = bool(re.search(r"nullglob|null_glob", text))
    for n, line in code_lines(text):
        bad = (
            re.search(r"(^|[\s;(|&])ls\s+[^|;&\n]*[*?\[]", line)
            or re.search(r"\$\(\s*ls\b", line)
            or re.search(r"(^|[\s;(])ls\b[^|\n]*\|\s*wc\s+-l", line)
        )
        if bad:
            extra = " (nullglob is set - with zero matches the argument disappears and it counts the whole cwd)" if nullglob else ""
            rep.fail("P4", f"L{n} counts or lists files with ls + glob{extra} - use `find DIR -maxdepth 1 -name 'PAT' | wc -l`: {line.strip()[:90]}")
    if not rep.has_fail("P4"):
        rep.ok("P4", "no ls + glob counting pattern")


def p5_logs(rep: Report, p: dict):
    want = f"{HOME}/Library/Logs/"
    for key in ("StandardOutPath", "StandardErrorPath"):
        v = expand(p.get(key))
        if not v:
            rep.fail("P5", f"no {key} - a failure leaves no trace")
        elif v.startswith("/tmp") or v.startswith("/private/tmp"):
            rep.fail("P5", f"{key}={v} - macOS clears /tmp every 3 days. Use ~/Library/Logs/")
        elif not v.startswith(want):
            rep.fail("P5", f"{key}={v} - must be under ~/Library/Logs/")
    if not rep.has_fail("P5"):
        rep.ok("P5", "both logs under ~/Library/Logs/")


def cal_slots(p: dict) -> list[tuple[int | None, int | None, int | None, int | None]]:
    """StartCalendarInterval -> [(weekday, day, hour, minute)] (None = wildcard)"""
    cal = p.get("StartCalendarInterval")
    if cal is None:
        return []
    entries = cal if isinstance(cal, list) else [cal]
    out = []
    for e in entries:
        wd = e.get("Weekday")
        out.append((None if wd is None else wd % 7, e.get("Day"), e.get("Hour"), e.get("Minute")))
    return out


def slots_collide(a, b) -> bool:
    """If all four fields (weekday, day, hour, minute) are compatible, they fire in the same minute. None is a wildcard."""
    return all(x is None or y is None or x == y for x, y in zip(a, b))


def local_agents(agents_dir: Path) -> list[tuple[str, dict]]:
    res = []
    for f in sorted(agents_dir.glob("*.plist")):
        d, _ = plist_json(f)
        if d:
            res.append((d.get("Label", f.stem), d))
    return res


def p6_schedule(rep: Report, p: dict, label: str, agents_dir: Path, prefix: str):
    mine = cal_slots(p)
    if not mine:
        rep.ok("P6", "no StartCalendarInterval (interval or always-on job) - not subject to same-minute check")
        return
    others = local_agents(agents_dir)
    src = f"{str(agents_dir).replace(HOME, '~')} as installed"
    others = [(l, d) for l, d in others if l.startswith(prefix) and l != label]
    hits = []
    for l, d in others:
        for s in cal_slots(d):
            if any(slots_collide(m, s) for m in mine):
                hits.append((l, s))
                break
    for l, s in hits:
        wd = {0: "Sun", 1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat"}.get(s[0], "daily" if s[1] is None else f"monthly day {s[1]}")
        hh = "**" if s[2] is None else f"{s[2]:02d}"
        rep.fail("P6", f"`{l}` already runs in the same minute ({wd} {hh}:{s[3]:02d}) - move the minute (never two jobs in the same minute)")
    if not hits:
        rep.ok("P6", f"no same-minute collision with {len(others)} job(s) ({src})")


def p8_basic(rep: Report, plist: Path, p: dict, argv: list[str], script: Path, prefix: str):
    lint = subprocess.run(["plutil", "-lint", str(plist)], capture_output=True, text=True)
    if lint.returncode != 0:
        rep.fail("P8", f"plutil -lint failed: {lint.stdout.strip()[:120]}")
    label = p.get("Label", "")
    stem = plist.name.split(".plist")[0]
    if label != stem:
        rep.fail("P8", f"Label `{label}` != file name `{stem}` - launchctl finds jobs by label, people find them by file name")
    if not label.startswith(prefix):
        rep.fail("P8", f"Label does not start with your prefix `{prefix}` (recommended `{prefix}<project-slug>[-<verb>]`): {label}")
    _, sp = interp_of(argv)
    if sp and os.path.realpath(sp) != os.path.realpath(script):
        rep.warn("P8", f"the script the plist points to ({sp.replace(HOME, '~')}) differs from --script - normal for a deployed copy")
    if sp and not os.path.exists(sp):
        rep.fail("P8", f"ProgramArguments script does not exist: {sp}")
    wd = expand(p.get("WorkingDirectory"))
    if wd and not os.path.isdir(wd):
        rep.fail("P8", f"WorkingDirectory does not exist: {wd}")
    if "REPLACE_HOME" in json.dumps(p) and str(plist).startswith(f"{HOME}/Library/LaunchAgents"):
        rep.fail("P8", "REPLACE_HOME is left in the deployed copy - deploy after the sed substitution")
    if not rep.has_fail("P8"):
        rep.ok("P8", "plutil OK, Label = file name, paths exist")


# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plist", required=True)
    ap.add_argument("--script", required=True, help="the script the plist runs (source-of-truth path)")
    ap.add_argument("--agents-dir", default=f"{HOME}/Library/LaunchAgents", help="LaunchAgents folder to compare schedules against")
    ap.add_argument("--label-prefix", default=DEFAULT_LABEL_PREFIX,
                    help="label prefix of your own jobs (default: $LAUNCHD_LABEL_PREFIX or com.example.)")
    args = ap.parse_args()

    plist, script = Path(args.plist).expanduser().resolve(), Path(args.script).expanduser().resolve()
    rep = Report()
    if not plist.exists():
        print(f"[FAIL] P8 plist not found: {plist}")
        return 1
    if not script.exists():
        print(f"[FAIL] P8 script not found: {script}")
        return 1
    p, err = plist_json(plist)
    if p is None:
        print(f"[FAIL] P8 plist parse failed: {err}")
        return 1
    argv = p.get("ProgramArguments") or ([p["Program"]] if p.get("Program") else [])
    text = script.read_text(encoding="utf-8", errors="replace")
    workdir = expand(p.get("WorkingDirectory"))

    p8_basic(rep, plist, p, argv, script, args.label_prefix)
    shell = p1_interpreter(rep, argv, script, text)
    if shell:
        p2_path(rep, text, p.get("EnvironmentVariables") or {}, workdir)
        p4_glob(rep, text)
    else:
        rep.ok("P2", "not a shell script - command extraction skipped")
        rep.ok("P4", "not a shell script - skipped")
    p3_python(rep, text, argv, workdir)
    p5_logs(rep, p)
    p6_schedule(rep, p, p.get("Label", ""), Path(args.agents_dir).expanduser(), args.label_prefix)

    order = {"FAIL": 0, "warn": 1, "ok": 2}
    print(f"# preflight - {plist.name} + {script.name}")
    for sev, cid, msg in sorted(rep.rows, key=lambda r: (order[r[0]], r[1])):
        print(f"[{sev:4}] {cid} {msg}")
    fails = sum(1 for s, _, _ in rep.rows if s == "FAIL")
    warns = sum(1 for s, _, _ in rep.rows if s == "warn")
    print(f"\nResult: {'FAIL' if fails else 'PASS'} - FAIL {fails}, warn {warns}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
