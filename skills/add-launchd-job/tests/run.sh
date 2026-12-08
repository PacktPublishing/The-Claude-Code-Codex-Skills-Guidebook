#!/bin/zsh
# Regression test - each of the author's real mistakes is reproduced in an isolated faulty fixture.
# preflight must FAIL each one with the matching ID, and the good fixture must PASS.
# If it cannot catch them, the tool has lost the reason it exists.
set -u
cd "$(dirname "$0")/.." || exit 1
SKILL="$PWD"
PRE="$SKILL/scripts/preflight.py"
PREFIX="com.example."
T=$(mktemp -d "${TMPDIR:-/tmp}/preflight-test.XXXXXX"); mkdir -p "$T/agents" "$T/bin" "$T/logs" "$T/proj/.venv/bin"   # not deleted - the OS cleans it up
touch "$T/proj/.venv/bin/python"; chmod +x "$T/proj/.venv/bin/python"
printf '#!/bin/sh\nexit 0\n' > "$T/bin/fakecli"; chmod +x "$T/bin/fakecli"
export PATH="$T/bin:$PATH"   # mistake 2: a CLI on the session PATH but not on the plist PATH

PASS=0; FAIL=0
# fixture plist generator: label, interp, script, PATH, minute, out, err
mkplist() {
  cat > "$T/$1.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$1</string>
  <key>ProgramArguments</key><array><string>$2</string><string>$3</string></array>
  <key>StartCalendarInterval</key><dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>7</integer><key>Minute</key><integer>$5</integer></dict>
  <key>StandardOutPath</key><string>$6</string>
  <key>StandardErrorPath</key><string>$7</string>
  <key>WorkingDirectory</key><string>$T/proj</string>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>$4</string></dict>
</dict></plist>
PLIST
}
GOODPATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
LOG="$HOME/Library/Logs/preflight-fixture.log"
GOOD_BODY='set -u
cd "$(dirname "$0")/.." || exit 1
INBOX="$PWD/inbox"; mkdir -p "$INBOX"
N=$(find "$INBOX" -maxdepth 1 -name "*.xlsx" | wc -l | tr -d " ")
PY="$PWD/.venv/bin/python"
[ -x "$PY" ] || exit 3
"$PY" -c "print(1)"
echo "count=$N"'

# existing job to collide with (agents folder): Mon 07:40
mkplist ${PREFIX}fixture-existing /bin/zsh "$T/proj/existing.sh" "$GOODPATH" 40 "$LOG" "$LOG"
mv "$T/${PREFIX}fixture-existing.plist" "$T/agents/"

# --- good fixture --------------------------------------------------------------
printf '#!/bin/zsh\n%s\n' "$GOOD_BODY" > "$T/proj/good.sh"
mkplist ${PREFIX}fixture-good /bin/zsh "$T/proj/good.sh" "$GOODPATH" 41 "$LOG" "$LOG"

# --- mistake 1: a bash-syntax script run by zsh (bash shebang + PIPESTATUS/shopt) ---
printf '#!/usr/bin/env bash\nshopt -s nullglob\n%s\necho "${PIPESTATUS[0]}"\n' "$GOOD_BODY" > "$T/proj/m1.sh"
mkplist ${PREFIX}fixture-m1 /bin/zsh "$T/proj/m1.sh" "$GOODPATH" 42 "$LOG" "$LOG"

# --- mistake 2: a CLI the script calls is not on the plist PATH ------------------
printf '#!/bin/zsh\n%s\nfakecli --run\n' "$GOOD_BODY" > "$T/proj/m2.sh"
mkplist ${PREFIX}fixture-m2 /bin/zsh "$T/proj/m2.sh" "$GOODPATH" 43 "$LOG" "$LOG"

# --- mistake 3: calling python3 directly (including a fallback assignment) --------
printf '#!/bin/zsh\n%s\nPY2="$PWD/.venv/bin/python"; [ -x "$PY2" ] || PY2=python3\npython3 import.py\n' "$GOOD_BODY" > "$T/proj/m3.sh"
mkplist ${PREFIX}fixture-m3 /bin/zsh "$T/proj/m3.sh" "$GOODPATH" 44 "$LOG" "$LOG"

# --- mistake 4: counting files with ls + glob ------------------------------------
printf '#!/bin/zsh\nsetopt null_glob\n%s\nM=$(ls "$INBOX"/*.xlsx | wc -l)\n' "$GOOD_BODY" > "$T/proj/m4.sh"
mkplist ${PREFIX}fixture-m4 /bin/zsh "$T/proj/m4.sh" "$GOODPATH" 45 "$LOG" "$LOG"

# --- extra faults (P5, P6): /tmp logs + same minute as an existing job ------------
printf '#!/bin/zsh\n%s\n' "$GOOD_BODY" > "$T/proj/m56.sh"
mkplist ${PREFIX}fixture-m56 /bin/zsh "$T/proj/m56.sh" "$GOODPATH" 40 "/tmp/x.log" "/tmp/x.err"

run() { python3 "$PRE" --plist "$T/$1.plist" --script "$T/proj/$2" --agents-dir "$T/agents" --label-prefix "$PREFIX" 2>&1; }
expect_fail_only() {  # name script id - that ID FAILs, no other ID FAILs
  local out; out=$(run "$1" "$2"); local rc=$?
  local hit other
  hit=$(printf '%s\n' "$out" | grep -c "^\[FAIL\] $3 ")
  other=$(printf '%s\n' "$out" | grep "^\[FAIL\]" | grep -vc "^\[FAIL\] $3 ")
  if [ "$rc" -ne 0 ] && [ "$hit" -ge 1 ] && [ "$other" -eq 0 ]; then
    echo "PASS  $1 -> $3 FAIL ($hit, other IDs FAIL 0)"; PASS=$((PASS+1))
  else
    echo "FAIL  $1 -> expected only $3 to FAIL, got rc=$rc hit=$hit other=$other"; printf '%s\n' "$out" | sed 's/^/      /'; FAIL=$((FAIL+1))
  fi
}

echo "=== faulty fixtures (each must FAIL with its own ID only) ==="
expect_fail_only ${PREFIX}fixture-m1 m1.sh P1
expect_fail_only ${PREFIX}fixture-m2 m2.sh P2
expect_fail_only ${PREFIX}fixture-m3 m3.sh P3
expect_fail_only ${PREFIX}fixture-m4 m4.sh P4

# m56 must FAIL both P5 and P6
out=$(run ${PREFIX}fixture-m56 m56.sh); rc=$?
p5=$(printf '%s\n' "$out" | grep -c "^\[FAIL\] P5 "); p6=$(printf '%s\n' "$out" | grep -c "^\[FAIL\] P6 ")
other=$(printf '%s\n' "$out" | grep "^\[FAIL\]" | grep -vcE "^\[FAIL\] P[56] ")
if [ "$rc" -ne 0 ] && [ "$p5" -ge 2 ] && [ "$p6" -ge 1 ] && [ "$other" -eq 0 ]; then
  echo "PASS  fixture-m56 -> P5 FAIL $p5 + P6 FAIL $p6"; PASS=$((PASS+1))
else
  echo "FAIL  fixture-m56 -> rc=$rc p5=$p5 p6=$p6 other=$other"; printf '%s\n' "$out" | sed 's/^/      /'; FAIL=$((FAIL+1))
fi

echo "=== good fixture ==="
out=$(run ${PREFIX}fixture-good good.sh); rc=$?
if [ "$rc" -eq 0 ]; then echo "PASS  fixture-good -> exit 0"; PASS=$((PASS+1))
else echo "FAIL  fixture-good -> exit $rc"; printf '%s\n' "$out" | sed 's/^/      /'; FAIL=$((FAIL+1)); fi

echo "=== mistake 5: independent of cwd (default paths resolve from another cwd) ==="
out=$(cd / && python3 "$PRE" --plist "$T/${PREFIX}fixture-good.plist" --script "$T/proj/good.sh" --label-prefix "$PREFIX" 2>&1); rc=$?   # default agents dir: ~/Library/LaunchAgents
if [ "$rc" -eq 0 ] && printf '%s\n' "$out" | grep -qE "^\[ok  \] P6 .*LaunchAgents as installed"; then
  echo "PASS  from cwd=/ P6 still compares against ~/Library/LaunchAgents"; PASS=$((PASS+1))
else
  echo "FAIL  cwd=/ run rc=$rc"; printf '%s\n' "$out" | sed 's/^/      /'; FAIL=$((FAIL+1))
fi

echo
echo "================ Verdict: $PASS PASS / $FAIL FAIL ================"
[ "$FAIL" -eq 0 ]
