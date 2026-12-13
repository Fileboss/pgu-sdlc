---
description: Regenerate AGENTS.md and derived files after editing .sdlc.yml
allowed-tools: Bash, Read
---

`.sdlc.yml` was edited. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" render` from the project root, then show the diff of `AGENTS.md` (`git diff AGENTS.md`) and summarise what changed in the workflow. An existing Makefile or mise.toml is never overwritten: if a profile was added, propose the matching targets or tasks and edit the file only on approval. After a switch of `runner`, the other file stays: offer to delete it once the new one works. For each `differs from sdlc:` line, offer to replace the project's file with sdlc's, as `/sdlc:init` does.
