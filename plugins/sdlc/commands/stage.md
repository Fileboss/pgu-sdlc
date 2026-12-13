---
description: Show or change the project stage - mockup (front-end demo), v0 (road to the first version), product
argument-hint: "[mockup|v0|product]"
allowed-tools: Bash, Read, Edit, Write, Glob, Grep
---

The stage says how much of the workflow applies now (see the Stage section of AGENTS.md): `mockup` is a front-end demo with everything mocked and no item cycle, `v0` builds the real application fast with minimal tests and no migrations, `product` grows it by clear features with everything the modules ask for.

With no argument ($ARGUMENTS), run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" status` from the project root, say the stage in one line and what the next one would change, and stop.

With a stage, do the transition work below, then run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" set stage <stage>` (it refuses mockup while an item is in progress: finish it first) and summarise what changed in AGENTS.md. Commit `.sdlc.yml`, AGENTS.md and the BACKLOG.md changes together as `Stage: move to <stage>`, on approval unless the target is mockup.

- **mockup → v0**: list what is mocked (the `mocks/` folder, fixtures, hard-coded data, fake auth) and write one BACKLOG.md "To do" item per screen or endpoint to wire for real, the back end and the hardening first. Run lint and test (the check command in AGENTS.md): fix lint now if it is quick, otherwise add an item. The mocks go as those items land.
- **v0 → product**: if the project has a database, write the baseline migration from the current schema: from now on, schema changes are migrations. Check the main paths have tests and add an item for each one missing. Offer `/sdlc:release` for the first version if none is tagged.
- **back to v0 or mockup** (from product): say what loosens. A mockup stretch keeps its mocks inside the feature it demos, never in the flows already wired, and coming back lists them as items as above.
