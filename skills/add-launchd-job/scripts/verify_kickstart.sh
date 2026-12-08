#!/bin/zsh
# Fire a launchd job once now and return the exit code of **this run**.
#
#   verify_kickstart.sh <label> [--timeout 180]
#
# Why not just read launchctl print (found in a cross-review):
#   right after kickstart, `state = not running` cannot tell "not started yet" from "already finished",
#   and `last exit code` is the previous run's value. So save `runs` before kickstart and read
#   last exit code only after runs has gone up by one and the state is not running.
#
# This script does not judge side effects - kickstart is a real run. For jobs that send mail or write
# to external services, decide a dry-run path in SKILL.md step 1 (design) and run it once by hand before kickstart.
set -u
LABEL="${1:-}"; [ -n "$LABEL" ] || { echo "usage: $0 <label> [--timeout SEC]"; exit 64; }
TIMEOUT=180
[ "${2:-}" = "--timeout" ] && TIMEOUT="${3:-180}"
DOMAIN="gui/$(id -u)"
SVC="$DOMAIN/$LABEL"

snapshot() { launchctl print "$SVC" 2>/dev/null; }
field() { printf '%s\n' "$1" | grep -E "^[[:space:]]*$2 = " | head -1 | sed -E "s/^[[:space:]]*$2 = //"; }   # BSD sed: no \s

BEFORE=$(snapshot)
if [ -z "$BEFORE" ]; then
  echo "[verify] $LABEL is not in $DOMAIN - bootstrap it first:"
  echo "         launchctl bootstrap $DOMAIN ~/Library/LaunchAgents/$LABEL.plist"
  exit 65
fi
RUNS0=$(field "$BEFORE" runs); RUNS0=${RUNS0:-0}
PROG=$(printf '%s\n' "$BEFORE" | grep -A4 -E '^[[:space:]]*arguments = \{' | grep -vE 'arguments|\}' | tr -d '\t' | tr '\n' ' ')
echo "[verify] $LABEL  runs(before)=$RUNS0  argv: $PROG"
echo "[verify] kickstart -k ... (this is a real run from here on)"
launchctl kickstart -k "$SVC" || { echo "[verify] kickstart failed"; exit 66; }

ELAPSED=0
while [ "$ELAPSED" -lt "$TIMEOUT" ]; do
  sleep 2; ELAPSED=$((ELAPSED + 2))
  NOW=$(snapshot)
  RUNS=$(field "$NOW" runs); RUNS=${RUNS:-0}
  STATE=$(field "$NOW" state)
  if [ "$RUNS" -gt "$RUNS0" ] && [ "$STATE" = "not running" ]; then
    CODE=$(field "$NOW" "last exit code"); CODE=${CODE:-?}
    OUT=$(printf '%s\n' "$NOW" | grep -E '^[[:space:]]*stdout path = ' | sed -E 's/^[[:space:]]*stdout path = //')
    ERR=$(printf '%s\n' "$NOW" | grep -E '^[[:space:]]*stderr path = ' | sed -E 's/^[[:space:]]*stderr path = //')
    echo "[verify] runs=$RUNS (+$((RUNS - RUNS0)))  last exit code = $CODE  (${ELAPSED}s)"
    if [ "$CODE" = "0" ]; then
      echo "[verify] PASS"; [ -n "$OUT" ] && [ -f "$OUT" ] && { echo "--- $OUT (tail 5)"; tail -5 "$OUT"; }
      exit 0
    fi
    echo "[verify] FAIL - exit $CODE"
    for f in "$ERR" "$OUT"; do [ -n "$f" ] && [ -f "$f" ] && { echo "--- $f (tail 20)"; tail -20 "$f"; }; done
    case "$CODE" in ''|*[!0-9]*) exit 1;; *) exit "$CODE";; esac
  fi
done
echo "[verify] TIMEOUT ${TIMEOUT}s - still running (state=$STATE runs=$RUNS). Check the logs directly or raise --timeout"
exit 124
