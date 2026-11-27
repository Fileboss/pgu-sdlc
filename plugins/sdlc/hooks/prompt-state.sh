#!/bin/sh
# UserPromptSubmit hook: put the sdlc state before every user message, so the
# agent knows the item and phase even when the user talks without commands or
# after a compaction. Stdout is added to the context. Inert outside sdlc projects.
input=$(cat)
root=${CLAUDE_PROJECT_DIR:-$(printf '%s' "$input" | jq -r '.cwd // "."')}
[ -f "$root/.sdlc.yml" ] || exit 0
cd "$root" && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" status --line 2>/dev/null
exit 0
