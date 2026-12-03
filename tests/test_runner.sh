#!/usr/bin/env bash
# Offline tests for t42-run.sh using a fake agent. Run: bash tests/test_runner.sh
# shellcheck disable=SC2016  # single-quoted strings are templates expanded later, on purpose
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T42="$ROOT/skills/thought42/scripts/t42-run.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export T42_NOTIFY='echo "$T42_TITLE: $T42_MSG" >> notify.log'
export T42_RL_WAIT=1 T42_BACKOFF=1 T42_MAX_WAIT=2 T42_MAX_ATTEMPTS=4
PASS=0 FAIL=0

ok() { PASS=$((PASS + 1)); echo "ok   $1"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL $1"; [ -n "${2:-}" ] && echo "     $2"; }
expect() { # description, command...
  local d="$1"; shift
  if "$@" >/dev/null 2>&1; then ok "$d"; else bad "$d" "$*"; fi
}

# The fake agent runs the stage "prompt" as a shell script; the runner prepends a
# markdown protocol header, so the agent strips lines until the first "#!" line.
fake_agent='sed -n "/^#!/,\$p" {prompt} > {run}/.t42/{stage}.sh && bash {run}/.t42/{stage}.sh'
fake_agent_model='sed -n "/^#!/,\$p" {prompt} > {run}/.t42/{stage}.sh && MODEL={model} bash {run}/.t42/{stage}.sh'

new_run() {
  local d="$TMP/$1"
  mkdir -p "$d/prompts"
  echo "agent = $fake_agent" >"$d/pipeline.t42"
  echo "$d"
}
prompt() { # run name body
  printf '# prompt %s\n#!/bin/bash\n%s\n' "$2" "$3" >"$1/prompts/$2.md"
}

# 1. waves, parallel stages, model routing, outputs, check stage, notify --------
R="$(new_run basic)"
prompt "$R" a 'sleep 3; mkdir -p out; echo "a ran with $MODEL" > out/a.txt'
prompt "$R" b 'sleep 3; mkdir -p out; echo "b ran with $MODEL" > out/b.txt'
prompt "$R" c 'cat out/a.txt out/b.txt > out/c.txt; echo "$MODEL" > out/c-model.txt'
echo "agent.m = $fake_agent_model" >>"$R/pipeline.t42"
cat >>"$R/pipeline.t42" <<'EOF'
stage a prompts/a.md wave=1 agent=m model=small out=out/a.txt
stage b prompts/b.md wave=1 agent=m model=small out=out/b.txt
stage c prompts/c.md wave=2 agent=m model=big out=out/c.txt
check gate wave=3 :: grep -q "a ran with small" out/c.txt
EOF
expect "check validates the pipeline" bash "$T42" check "$R"
start=$(date +%s)
bash "$T42" start "$R" --fg >/dev/null 2>&1; rc=$?
elapsed=$(( $(date +%s) - start ))
expect "basic run exits 0" test "$rc" -eq 0
expect "all done marker" test -f "$R/.t42/ALL.done"
expect "stage c saw both wave-1 outputs" grep -q "b ran with small" "$R/out/c.txt"
expect "per-stage model routing" grep -qx big "$R/out/c-model.txt"
expect "wave 1 ran in parallel (sequential would take 6s+)" test "$elapsed" -le 5
expect "notify on finish" grep -q "t42: finished" "$R/notify.log"
expect "status shows done" sh -c "bash '$T42' status '$R' | grep -q '^c .*done'"
expect "rerun is a no-op" bash "$T42" start "$R" --fg

# 2. missing output after exit 0 fails the stage ---------------------------------
R="$(new_run missing)"
prompt "$R" a 'echo "did nothing"'
echo "stage a prompts/a.md out=never.txt" >>"$R/pipeline.t42"
T42_RETRY_UNKNOWN=1 bash "$T42" start "$R" --fg >/dev/null 2>&1; rc=$?
expect "missing output -> run fails" test "$rc" -eq 1
expect "failed marker written" test -f "$R/.t42/a.failed"
expect "retried once for unknown cause" test "$(cat "$R/.t42/a.attempts")" -eq 2
expect "notify on stop" grep -q "t42: stopped" "$R/notify.log"

# 3. structured rate limit -> wait and retry; plain words do not trigger --------
R="$(new_run ratelimit)"
prompt "$R" a 'n=$(cat count 2>/dev/null || echo 0); echo $((n+1)) > count
if [ "$n" -lt 2 ]; then echo "{\"type\":\"error\",\"error\":{\"type\":\"rate_limit_error\"}}"; exit 1; fi
echo done > a.txt'
echo "stage a prompts/a.md out=a.txt" >>"$R/pipeline.t42"
T42_RETRY_UNKNOWN=0 bash "$T42" start "$R" --fg >/dev/null 2>&1; rc=$?
expect "rate-limited stage succeeds after retries" test "$rc" -eq 0
expect "three attempts" test "$(cat "$R/.t42/a.attempts")" -eq 3
expect "old logs rotated" sh -c "ls '$R/logs' | grep -q 'a.log.'"

R="$(new_run words)"
prompt "$R" a 'echo "my notes: the provider has a rate limit and returns 429 rate_limit_error"; exit 1'
echo "stage a prompts/a.md" >>"$R/pipeline.t42"
T42_RETRY_UNKNOWN=0 bash "$T42" start "$R" --fg >/dev/null 2>&1
expect "words about rate limits are not a rate limit (no retry)" test "$(cat "$R/.t42/a.attempts")" -eq 1

# 4. fatal error is not retried --------------------------------------------------
R="$(new_run fatal)"
prompt "$R" a 'echo "{\"error\":{\"type\":\"authentication_error\"}}"; exit 1'
echo "stage a prompts/a.md" >>"$R/pipeline.t42"
bash "$T42" start "$R" --fg >/dev/null 2>&1
expect "fatal -> one attempt" test "$(cat "$R/.t42/a.attempts")" -eq 1
expect "fatal recorded" grep -q fatal "$R/.t42/a.failed"

# 5. checkpoint, approve, resume ------------------------------------------------
R="$(new_run checkpoint)"
prompt "$R" a 'echo a > a.txt'
prompt "$R" b 'echo b > b.txt'
cat >>"$R/pipeline.t42" <<'EOF'
stage a prompts/a.md wave=1 out=a.txt checkpoint
stage b prompts/b.md wave=2 out=b.txt
EOF
bash "$T42" start "$R" --fg >/dev/null 2>&1; rc=$?
expect "checkpoint pauses with exit 3" test "$rc" -eq 3
expect "b not run before approval" test ! -f "$R/b.txt"
expect "status shows waiting" sh -c "bash '$T42' status '$R' | grep -q WAITING"
expect "approve works" bash "$T42" approve "$R" a
bash "$T42" start "$R" --fg >/dev/null 2>&1; rc=$?
expect "resume after approval finishes" test "$rc" -eq 0 -a -f "$R/b.txt"
expect "a was not re-run" test "$(cat "$R/.t42/a.attempts")" -eq 1

# 6. review loop: CHANGES -> fix -> PASS ----------------------------------------
R="$(new_run review)"
prompt "$R" review 'mkdir -p review; if [ -f fixed ]; then echo PASS > review/VERDICT; else echo CHANGES > review/VERDICT; fi'
prompt "$R" fix 'touch fixed'
cat >>"$R/pipeline.t42" <<'EOF'
stage review prompts/review.md wave=1 verdict=review/VERDICT fix=fix rounds=3
stage fix prompts/fix.md wave=0
EOF
bash "$T42" start "$R" --fg >/dev/null 2>&1; rc=$?
expect "review loop ends in PASS" test "$rc" -eq 0
expect "fix ran once" test "$(cat "$R/.t42/fix.attempts")" -eq 1
expect "round history kept" test -f "$R/review/VERDICT.round-1"

R="$(new_run review-never)"
prompt "$R" review 'mkdir -p review; echo CHANGES > review/VERDICT'
prompt "$R" fix 'true'
cat >>"$R/pipeline.t42" <<'EOF'
stage review prompts/review.md wave=1 verdict=review/VERDICT fix=fix rounds=2
stage fix prompts/fix.md wave=0
EOF
bash "$T42" start "$R" --fg >/dev/null 2>&1; rc=$?
expect "review loop gives up after rounds" test "$rc" -eq 1
expect "loop failure recorded" grep -q "CHANGES after 2" "$R/.t42/review.failed"

# 7. lock, background start, live status, stop by PID ----------------------------
R="$(new_run lock)"
prompt "$R" a 'sleep 30; echo a > a.txt'
echo "stage a prompts/a.md out=a.txt" >>"$R/pipeline.t42"
bash "$T42" start "$R" >/dev/null 2>&1
for _ in 1 2 3 4 5 6 7 8 9 10; do [ -f "$R/.t42/a.pid" ] && break; sleep 0.3; done
expect "background runner holds the lock" sh -c "bash '$T42' start '$R' --fg 2>&1 | grep -q 'already running'"
expect "status shows running stage" sh -c "bash '$T42' status '$R' | grep -q 'running pid'"
spid="$(cat "$R/.t42/a.pid" 2>/dev/null)"
bash "$T42" stop "$R" >/dev/null 2>&1
sleep 1
expect "stop kills the stage process" sh -c "! kill -0 $spid 2>/dev/null"
expect "runner gone after stop" sh -c "bash '$T42' status '$R' | grep -q 'not running'"
expect "stopped stage not marked done" test ! -f "$R/.t42/a.done"

# 8. stale pidfile (crash or reboot) does not block a restart ---------------------
R="$(new_run stale)"
prompt "$R" a 'echo a > a.txt'
echo "stage a prompts/a.md out=a.txt" >>"$R/pipeline.t42"
mkdir -p "$R/.t42"; echo 999999 >"$R/.t42/runner.pid"; echo 999998 >"$R/.t42/a.pid"
expect "status reports interrupted stage" sh -c "bash '$T42' status '$R' | grep -q interrupted"
bash "$T42" start "$R" --fg >/dev/null 2>&1; rc=$?
expect "restart after stale pidfile completes" test "$rc" -eq 0

# 9. reset re-runs a stage; bad pipelines are rejected ---------------------------
bash "$T42" reset "$R" a >/dev/null
expect "reset removes done marker" test ! -f "$R/.t42/a.done"
R2="$(new_run badopt)"; prompt "$R2" a 'true'
echo "stage a prompts/a.md colour=blue" >>"$R2/pipeline.t42"
expect "unknown option rejected" sh -c "! bash '$T42' check '$R2'"
R3="$(new_run nomodel)"; prompt "$R3" a 'true'
echo 'agent.m = echo {model}' >>"$R3/pipeline.t42"
echo "stage a prompts/a.md agent=m" >>"$R3/pipeline.t42"
bash "$T42" start "$R3" --fg >/dev/null 2>&1
expect "missing model for {model} template fails as config" grep -q config "$R3/.t42/a.failed"

# 10. init scaffolds a valid pipeline ------------------------------------------------
expect "init scaffolds" bash "$T42" init "$TMP/scaffold"
expect "scaffold passes check" bash "$T42" check "$TMP/scaffold"
expect "help prints" sh -c "bash '$T42' --help | grep -q 'durable runner'"

echo
echo "runner tests: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
