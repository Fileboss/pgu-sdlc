---
description: Approve the current phase and start the next one (the sdlc gate); with nothing in progress, pick the next item
argument-hint: "[item-slug to start a new item]"
allowed-tools: Bash, Read, Edit, Write, Skill
---

The user approves the current phase. Run from the project root:

`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" next` — or, to start a given item when none is in progress, `... next --item <slug>` with a short kebab-case slug (from the arguments: $ARGUMENTS; `/sdlc:quick` for one that skips spec and plan). It updates `.sdlc/state.json` and prints the new phase. If it prints `done:`, move the item to "Done" in BACKLOG.md, then pick the next item as below.

## Picking the next item

When the script says no item is in progress or proposed (or right after `done:`), and no slug was given: read BACKLOG.md "To do", GLOSSARY.md and the recent history, and pick the single most relevant item now: what unblocks others, what the last item made possible or revealed, value for its size; in the v0 stage, the first version. In the mockup stage there are no items: the script refuses, so say so and point to `/sdlc:stage v0`. If the pr module is on, check the last PR is merged (`gh pr list --state open`) and that `main` is up to date. Then record it without starting it:

`... next --propose <slug>`, adding `--quick` when it is small enough to skip spec and plan (in the v0 stage, unless it is large).

Tell the user in a few lines which item and why, quick or full, and the runner-up; then stop. Their next `/sdlc:next` starts it (the script reads the proposal); naming another slug starts that one instead.

When starting a new item, add it under "In progress" in BACKLOG.md (moving it from "To do"), linking `docs/specs/<slug>/` when the spec module is on.

## Running the phase

Run the new phase, following AGENTS.md:

| Phase | Do |
|---|---|
| spec | `sdlc:grill-with-docs`, then `sdlc:to-spec` |
| plan | `sdlc:to-tickets` |
| implement | Work the tickets frontier first, or the item itself without the plan module; use `sdlc:tdd` when the tdd module is on. Lint and test must pass (the check command in AGENTS.md). |
| review | the built-in `code-review` skill on the item's diff |
| commit | propose the commit message(s) following the conventions, commit on approval, mark tickets `done` |

At the end of the phase, follow the `gates` setting of `.sdlc.yml` (it is in AGENTS.md): `commit` (default) stops only before the commit phase, `all` stops after every phase, `none` never stops. Where you do not stop, invoke `sdlc:next` yourself. Always ask before pushing to `main`, tagging or changing a data schema.
