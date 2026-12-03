#!/usr/bin/env bash
# t42-run.sh: durable runner for multi-stage research pipelines (thought42 skill).
#
# One run = one folder with a pipeline.t42 file. Stages run in waves (same wave
# = parallel), each through an agent CLI you choose, with per-stage model and
# effort. The runner keeps a pidfile lock, done markers, attempt counts and
# logs, retries on rate limits detected from structured errors, pauses at human
# checkpoints, loops review/fix stages until PASS, and notifies when it stops.
#
#   t42-run.sh init    RUN_DIR             scaffold a pipeline.t42 and prompts/
#   t42-run.sh start   RUN_DIR [--fg]      run (background by default); resumes
#   t42-run.sh status  RUN_DIR             live state from PIDs and log mtimes
#   t42-run.sh stop    RUN_DIR             stop the runner and its stages by PID
#   t42-run.sh approve RUN_DIR STAGE       pass a human checkpoint
#   t42-run.sh reset   RUN_DIR STAGE       forget a stage's done marker to re-run it
#   t42-run.sh check   RUN_DIR             validate pipeline.t42 and print the plan
#
# Environment (all optional):
#   T42_MAX_ATTEMPTS=5   T42_RL_WAIT=600   T42_MAX_WAIT=3600   T42_BACKOFF=60
#   T42_RETRY_UNKNOWN=1  T42_STALE=900     T42_PYTHON=python3
#   T42_NOTIFY='cmd'     run with $T42_TITLE and $T42_MSG in the environment
#
# Works with bash 3.2+ (macOS) and Linux. See references/durable-mode.md.

set -u
shopt -u patsub_replacement 2>/dev/null || true

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SELF="$HERE/$(basename "${BASH_SOURCE[0]}")"
PY="${T42_PYTHON:-python3}"
CLASSIFY="$HERE/t42_classify.py"

die() { echo "t42: $*" >&2; exit 2; }
ts() { date '+%Y-%m-%d %H:%M:%S'; }
now() { date +%s; }
mtime() { stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null || echo 0; }
log() { echo "[$(ts)] $*" | tee -a "$ST/runner.log" >&2; }

pid_alive() { [ -n "${1:-}" ] && kill -0 "$1" 2>/dev/null; }
cmdline_of() {
  if [ -r "/proc/$1/cmdline" ]; then tr '\0' ' ' <"/proc/$1/cmdline"; else ps -o command= -p "$1" 2>/dev/null; fi
}
pid_is_runner() {
  pid_alive "${1:-}" || return 1
  case "$(cmdline_of "$1")" in *t42-run*) return 0 ;; esac
  return 1
}

# ---------------------------------------------------------------- pipeline --
S_NAME=(); S_KIND=(); S_PROMPT=(); S_WAVE=(); S_MODEL=(); S_EFFORT=(); S_OUT=()
S_CHK=(); S_VERDICT=(); S_FIX=(); S_ROUNDS=(); S_AGENT=(); S_CMD=()
A_NAME=(); A_TPL=()

load_pipeline() {
  local f="$RUN/pipeline.t42" line n=0
  [ -f "$f" ] || die "no pipeline.t42 in $RUN (try: t42-run.sh init $RUN)"
  while IFS= read -r line || [ -n "$line" ]; do
    n=$((n + 1))
    line="${line%$'\r'}"
    line="${line#"${line%%[![:space:]]*}"}"
    case "$line" in '' | '#'*) continue ;; esac
    case "$line" in
      agent=* | agent\ * | agent.*)
        local key="${line%%=*}" tpl="${line#*=}" aname=default
        key="${key%% *}"
        tpl="${tpl# }"
        case "$key" in agent) ;; agent.*) aname="${key#agent.}" ;; *) die "pipeline.t42:$n: bad agent line" ;; esac
        [ "$tpl" != "$line" ] || die "pipeline.t42:$n: agent line needs '= <command template>'"
        A_NAME+=("$aname"); A_TPL+=("$tpl")
        ;;
      stage\ * | check\ *)
        local cmdpart="" body="$line"
        if [ "${line#* :: }" != "$line" ]; then cmdpart="${line#* :: }"; body="${line%% :: *}"; fi
        set -f
        # shellcheck disable=SC2086
        set -- $body
        set +f
        local kw="$1" name="${2:-}" prompt="" opt
        shift 2 || die "pipeline.t42:$n: stage needs a name"
        if [ "$kw" = stage ]; then
          prompt="${1:-}"; [ -n "$prompt" ] || die "pipeline.t42:$n: stage $name needs a prompt file"; shift
        else
          [ -n "$cmdpart" ] || die "pipeline.t42:$n: check $name needs ' :: <command>'"
        fi
        [[ "$name" =~ ^[A-Za-z0-9._-]+$ ]] || die "pipeline.t42:$n: bad stage name '$name'"
        [ -z "$(idx_of "$name")" ] || die "pipeline.t42:$n: duplicate stage '$name'"
        local wave=1 model="" effort="" out="" chk=0 verdict="" fix="" rounds=3 agent=default
        for opt in "$@"; do
          case "$opt" in
            wave=*) wave="${opt#wave=}" ;;
            model=*) model="${opt#model=}" ;;
            effort=*) effort="${opt#effort=}" ;;
            out=*) out="${opt#out=}" ;;
            agent=*) agent="${opt#agent=}" ;;
            verdict=*) verdict="${opt#verdict=}" ;;
            fix=*) fix="${opt#fix=}" ;;
            rounds=*) rounds="${opt#rounds=}" ;;
            checkpoint) chk=1 ;;
            *) die "pipeline.t42:$n: unknown option '$opt'" ;;
          esac
        done
        [[ "$wave" =~ ^[0-9]+$ ]] || die "pipeline.t42:$n: wave must be a number"
        [[ "$rounds" =~ ^[0-9]+$ ]] || die "pipeline.t42:$n: rounds must be a number"
        S_NAME+=("$name"); S_KIND+=("$kw"); S_PROMPT+=("$prompt"); S_WAVE+=("$wave"); S_MODEL+=("$model")
        S_EFFORT+=("$effort"); S_OUT+=("$out"); S_CHK+=("$chk"); S_VERDICT+=("$verdict"); S_FIX+=("$fix")
        S_ROUNDS+=("$rounds"); S_AGENT+=("$agent"); S_CMD+=("$cmdpart")
        ;;
      *) die "pipeline.t42:$n: cannot parse: $line" ;;
    esac
  done <"$f"
  [ "${#S_NAME[@]}" -gt 0 ] || die "pipeline.t42 has no stages"
  local i
  for ((i = 0; i < ${#S_NAME[@]}; i++)); do
    if [ "${S_KIND[$i]}" = stage ]; then
      [ -f "$RUN/${S_PROMPT[$i]}" ] || die "stage ${S_NAME[$i]}: prompt file not found: ${S_PROMPT[$i]}"
      [ -n "$(agent_tpl "${S_AGENT[$i]}")" ] || die "stage ${S_NAME[$i]}: no 'agent${S_AGENT[$i]/#default/} = ...' line"
    fi
    if [ -n "${S_FIX[$i]}" ]; then
      [ -n "$(idx_of "${S_FIX[$i]}")" ] || die "stage ${S_NAME[$i]}: fix stage '${S_FIX[$i]}' not defined"
      [ -n "${S_VERDICT[$i]}" ] || die "stage ${S_NAME[$i]}: fix= needs verdict="
    fi
  done
}

idx_of() {
  local i
  for ((i = 0; i < ${#S_NAME[@]}; i++)); do
    [ "${S_NAME[$i]}" = "$1" ] && { echo "$i"; return 0; }
  done
  return 0
}

agent_tpl() {
  local i
  for ((i = 0; i < ${#A_NAME[@]}; i++)); do
    [ "${A_NAME[$i]}" = "$1" ] && { echo "${A_TPL[$i]}"; return 0; }
  done
  return 0
}

waves() {
  local w
  for w in "${S_WAVE[@]}"; do [ "$w" -gt 0 ] && echo "$w"; done | sort -n | uniq
}

# ------------------------------------------------------------------ stages --
notify() {
  local title="$1" msg="$2"
  log "notify: $title: $msg"
  if [ -n "${T42_NOTIFY:-}" ]; then
    T42_TITLE="$title" T42_MSG="$msg" bash -c "$T42_NOTIFY" >/dev/null 2>&1 || true
  elif command -v notify-send >/dev/null 2>&1; then
    notify-send "$title" "$msg" >/dev/null 2>&1 || true
  elif command -v osascript >/dev/null 2>&1; then
    osascript -e "display notification \"${msg//\"/}\" with title \"${title//\"/}\"" >/dev/null 2>&1 || true
  fi
}

write_prompt() { # idx attempt -> path of the prompt actually sent
  local i="$1" attempt="$2" out="$ST/${S_NAME[$1]}.prompt.md"
  {
    echo "<!-- t42 stage ${S_NAME[$i]}, attempt $attempt, $(ts) -->"
    echo "Durable stage protocol: this stage may be a retry after a crash, a rate limit or a reboot."
    echo "Before new work, read the files you already produced, summarize the recovered state in one"
    echo "line in your progress file, and continue from there. A write in flight may be incomplete:"
    echo "check that the last file you wrote is whole. Save progress after every step."
    echo
    cat "$RUN/${S_PROMPT[$i]}"
  } >"$out"
  echo "$out"
}

render_cmd() { # idx prompt_path log_path
  local i="$1" tpl q
  tpl="$(agent_tpl "${S_AGENT[$i]}")"
  case "$tpl" in *'{model}'*) [ -n "${S_MODEL[$i]}" ] || { echo "stage ${S_NAME[$i]}: agent uses {model} but the stage has no model=" >&2; return 1; } ;; esac
  case "$tpl" in *'{effort}'*) [ -n "${S_EFFORT[$i]}" ] || { echo "stage ${S_NAME[$i]}: agent uses {effort} but the stage has no effort=" >&2; return 1; } ;; esac
  q=$(printf %q "$2"); tpl="${tpl//\{prompt\}/$q}"
  q=$(printf %q "${S_MODEL[$i]}"); tpl="${tpl//\{model\}/$q}"
  q=$(printf %q "${S_EFFORT[$i]}"); tpl="${tpl//\{effort\}/$q}"
  q=$(printf %q "${S_NAME[$i]}"); tpl="${tpl//\{stage\}/$q}"
  q=$(printf %q "$RUN"); tpl="${tpl//\{run\}/$q}"
  q=$(printf %q "$3"); tpl="${tpl//\{log\}/$q}"
  echo "$tpl"
}

outputs_ok() { # idx
  local f IFS=,
  for f in ${S_OUT[$1]}; do
    [ -s "$RUN/$f" ] || { echo "$f"; return 1; }
  done
  return 0
}

stopping() { [ -f "$ST/STOP" ]; }

run_stage() { # name -> 0 done, 1 failed
  local name="$1" i attempt=0 max="${T42_MAX_ATTEMPTS:-5}" unknown=0
  i="$(idx_of "$name")"
  [ -f "$ST/$name.done" ] && return 0
  rm -f "$ST/$name.failed"
  [ -f "$ST/$name.attempts" ] && attempt="$(cat "$ST/$name.attempts")"
  while :; do
    stopping && return 1
    attempt=$((attempt + 1))
    echo "$attempt" >"$ST/$name.attempts"
    local lg="$LOGS/$name.log" cmd rc kind wait missing=""
    [ -s "$lg" ] && mv "$lg" "$lg.$(now).$attempt"
    if [ "${S_KIND[$i]}" = check ]; then
      cmd="${S_CMD[$i]}"
    else
      cmd="$(render_cmd "$i" "$(write_prompt "$i" "$attempt")" "$lg")" || {
        echo "config" >"$ST/$name.failed"; return 1; }
    fi
    log "stage $name: attempt $attempt/$max start"
    if command -v setsid >/dev/null 2>&1; then
      (cd "$RUN" && exec setsid bash -c "$cmd") >>"$lg" 2>&1 </dev/null &
    else
      (cd "$RUN" && exec bash -c "$cmd") >>"$lg" 2>&1 </dev/null &
    fi
    local pid=$!
    echo "$pid" >"$ST/$name.pid"
    wait "$pid"; rc=$?
    rm -f "$ST/$name.pid"
    stopping && { log "stage $name: stopped (rc=$rc)"; return 1; }
    read -r kind wait <<<"$("$PY" "$CLASSIFY" "$lg" 2>/dev/null || echo "unknown 0")"
    if [ "$rc" -eq 0 ] && [ "$kind" != rate_limit ]; then
      if missing="$(outputs_ok "$i")"; then
        date '+%Y-%m-%d %H:%M:%S' >"$ST/$name.done"
        log "stage $name: done"
        return 0
      fi
      log "stage $name: exit 0 but expected output missing or empty: $missing"
      kind=unknown
    fi
    [ "${S_KIND[$i]}" = check ] && [ "$rc" -ne 0 ] && kind=fatal
    log "stage $name: rc=$rc kind=$kind"
    if [ "$attempt" -ge "$max" ]; then
      echo "rc=$rc kind=$kind attempts=$attempt" >"$ST/$name.failed"; return 1
    fi
    case "$kind" in
      rate_limit)
        [ "$wait" -gt 0 ] 2>/dev/null || wait=$(( ${T42_RL_WAIT:-600} * attempt )) ;;
      transient)
        [ "$wait" -gt 0 ] 2>/dev/null || wait=$(( ${T42_BACKOFF:-60} * attempt )) ;;
      fatal)
        echo "rc=$rc kind=fatal" >"$ST/$name.failed"; return 1 ;;
      *)
        unknown=$((unknown + 1))
        if [ "$unknown" -gt "${T42_RETRY_UNKNOWN:-1}" ]; then
          echo "rc=$rc kind=unknown" >"$ST/$name.failed"; return 1
        fi
        wait=$(( ${T42_BACKOFF:-60} * attempt )) ;;
    esac
    [ "$wait" -gt "${T42_MAX_WAIT:-3600}" ] && wait="${T42_MAX_WAIT:-3600}"
    log "stage $name: waiting ${wait}s before retry"
    local t=0
    while [ "$t" -lt "$wait" ]; do stopping && return 1; sleep 1; t=$((t + 1)); done
  done
}

run_entry() { # name: a stage, or a review stage with its fix loop
  local name="$1" i verdict fix rounds round v
  i="$(idx_of "$name")"; verdict="${S_VERDICT[$i]}"; fix="${S_FIX[$i]}"; rounds="${S_ROUNDS[$i]}"
  if [ -z "$verdict" ]; then run_stage "$name"; return $?; fi
  round=0; [ -f "$ST/$name.round" ] && round="$(cat "$ST/$name.round")"
  while :; do
    run_stage "$name" || return 1
    v="$(head -n 1 "$RUN/$verdict" 2>/dev/null | tr -d '[:space:]*#')"
    case "$v" in
      PASS) log "stage $name: verdict PASS (round $((round + 1)))"; return 0 ;;
      CHANGES) ;;
      *) log "stage $name: verdict file $verdict missing or not PASS/CHANGES"
         echo "bad verdict" >"$ST/$name.failed"; rm -f "$ST/$name.done"; return 1 ;;
    esac
    round=$((round + 1)); echo "$round" >"$ST/$name.round"
    if [ "$round" -ge "$rounds" ] || [ -z "$fix" ]; then
      log "stage $name: still CHANGES after $round round(s)"
      echo "CHANGES after $round rounds" >"$ST/$name.failed"; return 1
    fi
    cp "$RUN/$verdict" "$RUN/$verdict.round-$round" 2>/dev/null || true
    log "stage $name: verdict CHANGES, running $fix (round $round)"
    rm -f "$ST/$fix.done" "$ST/$fix.attempts"
    run_stage "$fix" || return 1
    rm -f "$ST/$name.done" "$ST/$name.attempts" "$RUN/$verdict"
  done
}

# ---------------------------------------------------------------- commands --
acquire_lock() {
  local pf="$ST/runner.pid" old
  if [ -f "$pf" ]; then
    old="$(cat "$pf" 2>/dev/null)"
    if pid_is_runner "$old" && [ "$old" != "$$" ]; then die "already running (pid $old)"; fi
    rm -f "$pf"
  fi
  (set -C; echo "$$" >"$pf") 2>/dev/null || die "lost the lock race; another runner started"
}

on_term() {
  touch "$ST/STOP"
  local f p
  for f in "$ST"/*.pid; do
    [ -f "$f" ] || continue
    case "$f" in */runner.pid) continue ;; esac
    p="$(cat "$f")"
    kill -TERM -- "-$p" 2>/dev/null || kill -TERM "$p" 2>/dev/null || true
  done
  log "runner: stopped by signal"
  exit 143
}

cmd_start() {
  local fg=0
  [ "${1:-}" = "--fg" ] || [ "${1:-}" = "--foreground" ] && fg=1
  load_pipeline
  if [ "$fg" -eq 0 ]; then
    local old; old="$(cat "$ST/runner.pid" 2>/dev/null || true)"
    pid_is_runner "$old" && die "already running (pid $old)"
    nohup "$SELF" start "$RUN" --fg >>"$ST/runner.out" 2>&1 </dev/null &
    echo "t42: started in background (pid $!). Status: $SELF status $RUN"
    return 0
  fi
  acquire_lock
  rm -f "$ST/STOP" "$ST/ALL.done"
  trap 'rm -f "$ST/runner.pid"' EXIT
  trap on_term TERM INT HUP
  log "runner: start pid $$ ($(cmdline_of $$ | cut -c1-120))"
  local w name i pids failed
  for w in $(waves); do
    pids=(); failed=0
    for ((i = 0; i < ${#S_NAME[@]}; i++)); do
      [ "${S_WAVE[$i]}" = "$w" ] || continue
      name="${S_NAME[$i]}"
      if [ -f "$ST/$name.done" ] && [ -z "${S_VERDICT[$i]}" ]; then continue; fi
      run_entry "$name" &
      pids+=("$!")
    done
    if [ "${#pids[@]}" -gt 0 ]; then
      for p in "${pids[@]}"; do wait "$p" || failed=1; done
    fi
    stopping && { log "runner: stop requested"; exit 1; }
    if [ "$failed" -ne 0 ]; then
      notify "t42: stopped" "$(basename "$RUN"): a stage in wave $w failed. See: t42-run.sh status"
      exit 1
    fi
    for ((i = 0; i < ${#S_NAME[@]}; i++)); do
      [ "${S_WAVE[$i]}" = "$w" ] && [ "${S_CHK[$i]}" = 1 ] || continue
      if [ ! -f "$ST/${S_NAME[$i]}.approved" ]; then
        echo "${S_NAME[$i]}" >"$ST/WAITING"
        notify "t42: checkpoint" "$(basename "$RUN"): review ${S_NAME[$i]}, then: t42-run.sh approve RUN ${S_NAME[$i]} and start again"
        exit 3
      fi
    done
  done
  rm -f "$ST/WAITING"
  date '+%Y-%m-%d %H:%M:%S' >"$ST/ALL.done"
  notify "t42: finished" "$(basename "$RUN"): all stages done"
  exit 0
}

human_age() {
  local s="$1"
  if [ "$s" -lt 120 ]; then echo "${s}s"; elif [ "$s" -lt 7200 ]; then echo "$((s / 60))m"; else echo "$((s / 3600))h"; fi
}

cmd_status() {
  load_pipeline
  local rp t i name state lg age p extra
  t="$(now)"
  rp="$(cat "$ST/runner.pid" 2>/dev/null || true)"
  if pid_is_runner "$rp"; then
    echo "runner: RUNNING pid $rp"
  elif [ -f "$ST/ALL.done" ]; then
    echo "runner: FINISHED $(cat "$ST/ALL.done")"
  elif [ -f "$ST/WAITING" ]; then
    echo "runner: WAITING for approval of $(cat "$ST/WAITING")"
  else
    echo "runner: not running"
  fi
  printf '%-18s %-5s %-24s %-9s %s\n' STAGE WAVE STATE LOG-AGE TRIES
  for ((i = 0; i < ${#S_NAME[@]}; i++)); do
    name="${S_NAME[$i]}"; lg="$LOGS/$name.log"; extra=""
    age="-"; [ -f "$lg" ] && age="$(human_age $((t - $(mtime "$lg"))))"
    p="$(cat "$ST/$name.pid" 2>/dev/null || true)"
    if [ -f "$ST/$name.done" ]; then
      state="done"
      [ "${S_CHK[$i]}" = 1 ] && { [ -f "$ST/$name.approved" ] && state="done, approved" || state="done, needs approval"; }
    elif pid_alive "$p"; then
      state="running pid $p"
      [ -f "$lg" ] && [ $((t - $(mtime "$lg"))) -gt "${T42_STALE:-900}" ] && extra=" (quiet; check the log)"
    elif [ -n "$p" ]; then
      state="interrupted"
    elif [ -f "$ST/$name.failed" ]; then
      state="failed: $(cat "$ST/$name.failed")"
    else
      state="pending"
    fi
    printf '%-18s %-5s %-24s %-9s %s%s\n' "$name" "${S_WAVE[$i]}" "$state" "$age" "$(cat "$ST/$name.attempts" 2>/dev/null || echo 0)" "$extra"
  done
}

cmd_stop() {
  local rp
  rp="$(cat "$ST/runner.pid" 2>/dev/null || true)"
  touch "$ST/STOP"
  if pid_is_runner "$rp"; then
    kill -TERM "$rp" 2>/dev/null || true
    local n=0
    while pid_alive "$rp" && [ "$n" -lt 20 ]; do sleep 0.5; n=$((n + 1)); done
    pid_alive "$rp" && kill -KILL "$rp" 2>/dev/null
    echo "t42: stopped runner pid $rp"
  else
    echo "t42: runner not running"
  fi
  local f p
  for f in "$ST"/*.pid; do
    [ -f "$f" ] || continue
    case "$f" in */runner.pid) continue ;; esac
    p="$(cat "$f")"
    if pid_alive "$p"; then kill -TERM -- "-$p" 2>/dev/null || kill -TERM "$p" 2>/dev/null; echo "t42: stopped stage pid $p"; fi
    rm -f "$f"
  done
}

cmd_reset() {
  load_pipeline
  local name="${1:-}"
  [ -n "$name" ] && [ -n "$(idx_of "$name")" ] || die "reset: unknown stage '${name}'"
  pid_is_runner "$(cat "$ST/runner.pid" 2>/dev/null || true)" && die "reset: stop the runner first"
  rm -f "$ST/$name.done" "$ST/$name.attempts" "$ST/$name.failed" "$ST/$name.round" "$ST/$name.approved" "$ST/ALL.done"
  echo "t42: $name will run again on the next start (its outputs were kept)"
}

cmd_approve() {
  load_pipeline
  local name="${1:-}"
  [ -n "$name" ] && [ -n "$(idx_of "$name")" ] || die "approve: unknown stage '${name}'"
  [ -f "$ST/$name.done" ] || die "approve: $name is not done yet"
  date '+%Y-%m-%d %H:%M:%S' >"$ST/$name.approved"
  rm -f "$ST/WAITING"
  echo "t42: approved $name. Continue with: $SELF start $RUN"
}

cmd_check() {
  load_pipeline
  local w i
  for w in $(waves); do
    echo "wave $w:"
    for ((i = 0; i < ${#S_NAME[@]}; i++)); do
      [ "${S_WAVE[$i]}" = "$w" ] || continue
      printf '  %-6s %-16s model=%-10s effort=%-7s %s%s%s\n' "${S_KIND[$i]}" "${S_NAME[$i]}" "${S_MODEL[$i]:--}" \
        "${S_EFFORT[$i]:--}" "${S_OUT[$i]:+out=${S_OUT[$i]} }" "${S_VERDICT[$i]:+loop:${S_FIX[$i]}x${S_ROUNDS[$i]} }" \
        "$([ "${S_CHK[$i]}" = 1 ] && echo checkpoint)"
    done
  done
  echo "ok"
}

cmd_init() {
  [ -e "$RUN/pipeline.t42" ] && die "init: $RUN/pipeline.t42 already exists"
  mkdir -p "$RUN/prompts" "$RUN/tracks" "$RUN/shared"
  cat >"$RUN/pipeline.t42" <<'EOF'
# thought42 durable pipeline. One stage per line:
#   stage NAME PROMPT [wave=N] [model=M] [effort=E] [agent=A] [out=f1,f2] [checkpoint]
#         [verdict=FILE fix=STAGE rounds=N]      (review loop: PASS or CHANGES on line 1)
#   check NAME [wave=N] [out=...] :: shell command   (a gate; non-zero exit fails the run)
# wave=0 stages only run when a review loop calls them.
# Agent templates: {prompt} {model} {effort} {stage} {run} {log}. Pick one and edit:
agent = claude -p --model {model} --effort {effort} --permission-mode acceptEdits < {prompt}
# agent = codex exec -m {model} -c model_reasoning_effort={effort} --sandbox workspace-write - < {prompt}
# agent = gemini -m {model} --yolo -p "$(cat {prompt})"
# agent = opencode run -m {model} "$(cat {prompt})"
# agent = hermes chat --query-file {prompt} -m {model} --reasoning {effort} --yolo --max-turns 300

stage track-a  prompts/track-a.md  wave=1 model=sonnet effort=medium out=tracks/a/REPORT.md
stage track-b  prompts/track-b.md  wave=1 model=sonnet effort=medium out=tracks/b/REPORT.md
stage synth    prompts/synth.md    wave=2 model=opus   effort=high   out=REPORT.md checkpoint
stage review   prompts/review.md   wave=3 model=opus   effort=high   verdict=review/VERDICT fix=fix rounds=3
stage fix      prompts/fix.md      wave=0 model=opus   effort=high
check privacy  wave=4 :: ! grep -rnE '/(home|Users)/[a-z]|@[a-z0-9-]+\.(com|org|net)\b|BEGIN [A-Z ]*PRIVATE KEY' REPORT.md
EOF
  local p
  for p in track-a track-b synth review fix; do
    printf '# Stage: %s\n\nWrite the prompt for this stage. See references/durable-mode.md for the template.\n' "$p" >"$RUN/prompts/$p.md"
  done
  echo "t42: scaffolded $RUN (edit pipeline.t42 and prompts/, then: $SELF check $RUN)"
}

main() {
  local cmd="${1:-}"
  case "$cmd" in -h | --help | help | '') sed -n '2,24p' "$SELF" | sed 's/^# \{0,1\}//'; exit 0 ;; esac
  [ -n "${2:-}" ] || die "usage: t42-run.sh $cmd RUN_DIR"
  if [ "$cmd" = init ]; then mkdir -p "$2" || die "cannot create $2"; fi
  [ -d "$2" ] || die "no such run folder: $2"
  RUN="$(cd "$2" && pwd)"
  ST="$RUN/.t42"; LOGS="$RUN/logs"
  mkdir -p "$ST" "$LOGS"
  cd "$RUN" || die "cannot enter $RUN"
  shift 2
  case "$cmd" in
    init) cmd_init ;;
    start) cmd_start "$@" ;;
    status) cmd_status ;;
    stop) cmd_stop ;;
    reset) cmd_reset "$@" ;;
    approve) cmd_approve "$@" ;;
    check) cmd_check ;;
    *) die "unknown command '$cmd' (see --help)" ;;
  esac
}

main "$@"
