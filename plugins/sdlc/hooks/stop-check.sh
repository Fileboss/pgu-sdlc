#!/bin/sh
# Stop hook: the agent may not finish on a red tree (lint and test, through
# the project's runner: `make lint test`, or the mise tasks).
# Exit 2 sends the failure back to the agent instead of ending the turn.
# `stop_hook_active` is set when the agent is already continuing because of
# this hook; letting that stop through avoids an endless fix-and-retry loop.
# Disabled with `stop_check: false` in .sdlc.yml (slow builds), and in the
# mockup stage, which has no tests.
input=$(cat)
root=${CLAUDE_PROJECT_DIR:-$(printf '%s' "$input" | jq -r '.cwd // "."')}
[ -f "$root/.sdlc.yml" ] || exit 0
if [ "$(printf '%s' "$input" | jq -r '.stop_hook_active // false')" = "true" ]; then
  exit 0
fi
cd "$root" || exit 0
[ "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" get stop_check)" = "true" ] || exit 0
[ "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" get stage)" = "mockup" ] && exit 0
if [ "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" get runner)" = "mise" ]; then
  [ -f mise.toml ] || exit 0
  check='mise run lint && mise run test'
else
  [ -f Makefile ] || exit 0
  check='make lint test'
fi
# Spec and plan phases produce documents only.
case "$(jq -r '.phase // empty' .sdlc/state.json 2>/dev/null)" in
  spec | plan) exit 0 ;;
esac
# Only code changes are checked: docs and sdlc's own files (as written by
# /sdlc:init on a project that may not build yet) are not.
changed=$(git status --porcelain --untracked-files=all 2>/dev/null | cut -c4- |
  grep -Ev '\.md$|^docs/|^\.sdlc|^\.gitignore$|^Makefile$|^mise\.toml$')
[ -n "$changed" ] || exit 0
if ! out=$(sh -c "$check" 2>&1); then
  printf '%s failed. Fix it before stopping:\n%s\n' "$check" "$(printf '%s' "$out" | tail -25)" >&2
  exit 2
fi
exit 0
