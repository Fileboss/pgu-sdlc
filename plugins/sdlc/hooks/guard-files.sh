#!/bin/sh
# PreToolUse hook (Read|Edit|Write|MultiEdit). Inert outside sdlc projects.
# - No file tool may open a .env file; .env.example is the committed template.
# - Code is edited only within an item past spec and plan, so the work and
#   .sdlc/state.json never drift apart. Docs and sdlc's own files stay free,
#   as in stop-check.sh; files outside the project are not ours to gate. The
#   mockup stage has no items, so its code is free too.
input=$(cat)
root=${CLAUDE_PROJECT_DIR:-$(printf '%s' "$input" | jq -r '.cwd // "."')}
[ -f "$root/.sdlc.yml" ] || exit 0
path=$(printf '%s' "$input" | jq -r '.tool_input.file_path // empty')
case "$(basename "${path:-x}")" in
  .env.example) ;;
  .env | .env.*)
    echo "Blocked by sdlc: $path holds secrets. Use .env.example." >&2
    exit 2
    ;;
esac
[ "$(printf '%s' "$input" | jq -r '.tool_name // empty')" = "Read" ] && exit 0
case "$path" in
  "$root"/*) rel=${path#"$root"/} ;;
  /*) exit 0 ;;
  *) rel=$path ;;
esac
case "$rel" in
  *.md | docs/* | .sdlc* | .gitignore | Makefile | mise.toml) exit 0 ;;
esac
grep -Eq '^stage:[[:space:]]*mockup\b' "$root/.sdlc.yml" && exit 0
state=$(cat "$root/.sdlc/state.json" 2>/dev/null)
phase=$(printf '%s' "$state" | jq -r '.phase // empty' 2>/dev/null)
case "$phase" in
  implement | review | commit) exit 0 ;;
  "")
    echo "Blocked by sdlc: no item is in progress, so $rel cannot change yet. Start one first: \`python3 \"\${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py\" next --quick --item <slug>\` for a small change (then add it under In progress in BACKLOG.md), or /sdlc:next for a full one." >&2
    ;;
  *)
    echo "Blocked by sdlc: $(printf '%s' "$state" | jq -r .item) is in phase $phase, which writes documents only. Finish it and move on with sdlc:next (at a gate, on the user's approval) before editing $rel." >&2
    ;;
esac
exit 2
