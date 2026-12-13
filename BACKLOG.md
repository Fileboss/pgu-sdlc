---
title: Backlog
tags: [backlog, sdlc]
---

# Backlog

## In progress

- Stages (branch `stage-mockup-v0-product`): `stage: mockup|v0|product` in `.sdlc.yml` masks the modules that do not apply yet; `/sdlc:stage` moves between them with the transition work. Replaces the "Done is empty" 80/20 boundary.
- Task runner choice (same branch): `runner: make|mise` in `.sdlc.yml`; mise renders `mise.toml` tasks that read the runtime versions from the version files, CI runs them through `jdx/mise-action`.
- Adopting existing projects (same branch): `java-quarkus-maven` profile, `check` in `.sdlc.yml` (e.g. `mise run verify`), mise pins in `[tools]`, no doubled lint configs, workspace lockfile at the root. Next: run `/sdlc:init` on palais_divin_monorepo once its work in progress is committed.

## To do

- Watch typescript-eslint for TypeScript 7 support, then drop the `typescript@^6` pin in the profiles.
- Try the whole cycle on a real new project and trim whatever slows it down.
- Decide what to do with the 10 skill copies in ~/.claude/skills (the plugin is per project, so deleting them removes them from other projects).

## Done

- v0.12.0 — State follows plain-language work: the sdlc state is put before every user message, plain approvals and code requests move it, code edits are refused with no item or during spec/plan. `/sdlc:glossary` reviews GLOSSARY.md against code and docs, grills on the gaps and turns code renames into BACKLOG items; offered by init on existing code.
- v0.11.0 — `/sdlc:next` with nothing in progress picks the most relevant BACKLOG item, says why and records it (`next --propose`); the next `/sdlc:next` starts it, quick when small. The band shows `next: <slug>?`.
- v0.10.0 — After Matt Pocock's own workflow: GLOSSARY.md in core (domain terms plus the user's own words, `_User says_`, kept current in every phase), spec always grills with `grill-with-docs`, `decisions` module folded into core; user-driven grilling, prototype for feel questions, `/compact` after spec, ADRs proposed not written, few code comments, retro turns review remarks into ratcheted lint rules.
- v0.9.0 — Scope rule: 80/20 at project start only (while BACKLOG's Done is empty), then each item finished properly; recalled at the end of `/sdlc:init`.
- v0.8.0 — Latest LTS everywhere: init looks up and pins Node, Java, Python (and Go via `go mod edit`) in version files that CI reads; AGENTS.md rule for runtimes, frameworks, tools and base images.
- v0.7.0 — Security in core: Trivy + gitleaks workflow and Dependabot for every project, GitHub setup also turns on Dependabot alerts; all workflow actions pinned by SHA to current majors (Node 24). pgu-sdlc runs the same workflow.
- v0.6.0 — Human docs written for Obsidian (frontmatter, relative markdown links, callouts, mermaid) and linked into the central vault by symlinks; shared ESLint/Prettier config for every TypeScript profile (sdlc eslint v1), new `node-ts-pnpm` profile.
- v0.5.0 — Lighter process: `gates: commit|all|none` (default one stop before commit, replaces autonomy), `/sdlc:quick` items that skip spec and plan, spec and plan asked to stay proportionate.
- v0.4.0 — Step 4: `/sdlc:release` (one approval: bump, CHANGELOG, version files, commit, tag), ci module (GitHub Actions per profile calling `make lint test`), docker module (ghcr image on tag), monorepo `make dev` in parallel.
- v0.3.1 — Band shows the plan's 5-hour and weekly usage with reset times.
- v0.3.0 — Step 3: the mod — band above the prompt (item, phase, gates/auto), expandable panel (module toggles, autonomy, approve next), commit gate when review is on; `sdlc.py set` and `status --json`.

- v0.2.0 — Step 2: Pocock skills vendored at a pinned commit (`make sync-pocock`), spec/plan/decisions/tdd/review wired to them, local-markdown tracker under `docs/specs/`, `/sdlc:next` phase gate, stop check limited to code changes outside spec/plan.

- v0.1.0 — Step 1: marketplace, plugin skeleton, `.sdlc.yml`, core guardrails, stack profiles, `/sdlc:init`, `/sdlc:status`, `/sdlc:sync`.
