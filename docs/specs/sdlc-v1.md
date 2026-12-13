---
title: sdlc v1 design
tags: [sdlc, spec]
date: 2026-11-12
status: accepted
---

# sdlc v1 — design

Settled in a grilling session on 2026-11-12. Goal: make personal AI-assisted projects uniform and reliable, the main pain being projects that each work differently. The workflow is modular: a small project takes only what it needs.

## Shape

- A Claude Code plugin named `sdlc` that also ships a mod (UI), distributed from this repo as a git marketplace.
- Installed once, **enabled per project** (`--scope project`), never globally.
- Versioned with semver (`vX.Y.Z` tags) and the commit convention below. No self-validation: it is used and iterated on.

## Project configuration

- `.sdlc.yml` is the single source of truth: modules (à la carte, no presets, chosen by the user), stack profiles, gates, stop check.
- `AGENTS.md` holds a generated block rendered from `.sdlc.yml`; the rest of the file is free. `CLAUDE.md` only imports it (`@AGENTS.md`).
- `.sdlc/state.json` (committed) holds the current BACKLOG item and its phase, updated at phase transitions only. The commands are shortcuts: a hook puts the state before each user message so plain-language approvals and requests move it too, and code edits are refused outside implement, review and commit (2026-11-27).

## Modules

- `core`, always on: AGENTS.md, uniform entry points (`dev`, `test`, `lint`, `build`), guardrails:
  - no `.env*` access (`.env.example` allowed);
  - push allowed except to `main` and except tags, which need the user's explicit request;
  - no destructive docker commands;
  - stop check, lint then test (can be disabled);
  - `.github/workflows/security.yml`: Trivy filesystem scan of every lockfile (HIGH/CRITICAL with a fix fails the run) and gitleaks on the history, on push to `main`, on PRs and weekly; not a required check, which would block trunk-based pushes: a failure mails the owner;
  - `.github/dependabot.yml`: weekly PRs for the profile's ecosystem, GitHub Actions and the Docker base image. Actions are pinned by commit SHA (Node 20 runners are gone since 2026-09-16, so stale majors break).
- `GLOSSARY.md` in core (2026-11-19, after Matt Pocock's own workflow): the project's dictionary, its domain terms plus the user's own words for them (`_User says_`), kept current in every phase; the spec phase always grills with `grill-with-docs`. This replaced the `decisions` module, dropped from older `.sdlc.yml` files. From the same video: the user drives the grilling (one question at a time, stop when aligned), feel questions go to `prototype`, `/compact` after the spec, ADRs proposed rather than written, few code comments, and retro turns review remarks into ratcheted lint rules first.
- Optional: `spec`, `plan`, `tdd`, `review`, `commit`, `release`, `ci`, `docker`, `pr`, `handoff`, `retro`.

## Cycle

- Per BACKLOG item: spec -> plan -> implement -> review -> commit, keeping only active modules. Releases are project-wide.
- `/sdlc:next` advances `.sdlc/state.json` and runs the next phase. `gates` in `.sdlc.yml` says where the AI stops for approval: `commit` (default: once per item, before committing), `all` (every phase) or `none`. Push to `main`, release tags and data schema changes always need approval. Lightened before the first real test (2026-11-12): solo dev, one gate is enough.
- `/sdlc:quick <slug>` starts an item that skips spec and plan: straight to implement → review → commit.
- `/sdlc:next` with nothing in progress (after a merged PR, say) picks the most relevant BACKLOG item, says why, and records it (`next --propose <slug> [--quick]`) without starting it; the next `/sdlc:next` starts it. The band shows `next: <slug>?` meanwhile.
- Scope rule (2026-11-16): 80/20 at project start only, then each item finished properly (edge cases, errors, tests) and kept small. The boundary was BACKLOG's empty Done section until stages made it explicit (below).

## Stages

Added 2026-12-13. Within one project, the right amount of process changes over time, beyond the modules chosen at init. `stage` in `.sdlc.yml` (`mockup | v0 | product`) is project-wide; "phase" stays the word for an item's steps. The modules are the target workflow and the stage masks what does not apply yet, so moving on needs no reconfiguration.

- `mockup`: a front-end demo as fast as possible to validate screens. Front end only, everything else mocked under one `mocks/` folder; no items, phases or gates (the code-edit guard and the stop check are off, `next` refuses), no tests, commits free as `Mockup: ...`. Modules masked: all but `pr` and `handoff`.
- `v0`, the road to the first version: front, back and hardening, built 80/20. Quick items by default, smoke tests only (`tdd` masked), light review, schema changed in place with no migrations.
- `product`: clear features on a stable base, everything the modules ask for; schema changes are migrations. A config without `stage` reads as `product`, so existing projects are unchanged.
- The stage changes only on the user's word, through `/sdlc:stage`, which does the transition work: mockup → v0 turns the mocks into BACKLOG items; v0 → product writes the baseline migration, lists missing tests on the main paths, offers the first release. Going back is allowed (a front-only stretch for a new feature), mocks confined to that feature.
- The guardrails hold at every stage. The band names the stage before product; the state line before each user message always carries it.
- Programmable gates (mod) block only irreversible or outgoing actions (commit without review when `review` is on, push, tag); otherwise the phase is a reminder.

## Artefacts

Files only. BACKLOG.md indexes the items; each item has `docs/specs/<slug>/spec.md` and tickets in `docs/specs/<slug>/issues/NN-*.md` (Pocock's local-markdown tracker, moved from `.scratch/` so it is committed). ADRs in `docs/adr/` and `GLOSSARY.md`, written by `domain-modeling`. `docs/agents/issue-tracker.md` and `domain.md` tell the skills where things live; `/sdlc:init` writes them, replacing `setup-matt-pocock-skills`. Everything is written in English; the user talks in French.

Human docs (`docs/**`, BACKLOG, CHANGELOG, GLOSSARY, README; not AGENTS/CLAUDE) are written for Obsidian: YAML frontmatter (`title`, `tags`, `date`, `status`; none on README, which GitHub would show as a table), relative markdown links rather than wikilinks so they also work on GitHub and for agents, callouts and mermaid. `/sdlc:init` can symlink them into `~/Documents/obsidian/perso/<project>/`: one copy, always current.

## Git conventions

- Trunk-based on `main`, light protection (no force-push, no deletion). Branches and PRs (merge commit, no squash) only with the `pr` module.
- Commits: `Scope: imperative description`, optional milestone prefix (`M11.1: ...`).
- Release: the AI proposes the semver bump and the CHANGELOG entry; the user approves.

## Task runner

The entry points live in a Makefile (`runner: make`, the default: nothing to install) or in `mise.toml` tasks (`runner: mise`, added 2026-12-13 for a user who likes mise). Both are rendered from the same profile commands and written once, then the user's. With mise, `[tools]` pins the runtimes (latest LTS at init) instead of the version files below, so there is still one source; CI installs them with `jdx/mise-action` and keeps only the profiles' dependency steps. A local `mise.toml` must be trusted once (`mise trust`, run by init); the action trusts the checkout.

`check` in `.sdlc.yml` is what the stop check, CI and AGENTS.md run before work is done; empty, it is lint then test through the runner. It exists for projects that come with their own aggregate task (`mise run verify`).

Adopting an existing project (tried on a SvelteKit + Quarkus monorepo with its own mise.toml): sdlc never adds a second source of what the project already defines. Its runner file and its pins are kept; a lint or format config under another name (`prettier.config.js`, `.eslintrc.*`) is reported, not doubled; a workspace member's dependencies are scanned and installed from the workspace root, where the lockfile is.

## Stack profiles

`sveltekit-pnpm`, `node-ts-pnpm`, `python-uv`, `java-spring-maven`, `java-quarkus-maven`, `rust-cargo`, `go`. Several per project for monorepos (`name:subdir`).

Every runtime starts on the most recent LTS (most recent stable where none exists), looked up online at init (`sdlc.py lts`: nodejs.org, Adoptium, endoflife.date, go.dev) and pinned to its major or minor in the file CI reads: `.nvmrc`, `.python-version`, `.java-version`, `go.mod`. Rust follows stable. The same rule applies to frameworks, tools and Docker base images, written in AGENTS.md.

TypeScript profiles share one ESLint and Prettier config, copied at init (marked `sdlc eslint v1`): `js` + `typescript-eslint` recommended + prettier, `no-undef` off; the svelte profile adds `eslint-plugin-svelte` and `svelte/button-has-type`. Prettier: tabs, single quotes, no trailing comma, width 100. No type-checked rules (slow on small projects). Angular stays out until a project needs it.

## External skills

Matt Pocock's skills only, vendored at a pinned commit and updated with `make sync-pocock` after reading the diff. Selection: grilling, grill-with-docs, domain-modeling (called by grill-with-docs), to-spec, to-tickets, tdd, pr, handoff, retro, diagnosing-bugs, prototype, codebase-design, writing-for-agents. Not vendored: `implement` (it chains implement, review and commit without gates; `/sdlc:next` drives those phases instead) and `setup-matt-pocock-skills` (replaced by `/sdlc:init`). Review uses Claude Code's built-in `code-review`. The sync rewrites skill-to-skill calls to the `sdlc:` namespace and makes to-spec, to-tickets and grill-with-docs model-invocable so phases can chain.

## UI (mod)

Collapsed: the current phase. Expanded: module toggles, gates switch, "next phase" button. The panel writes `.sdlc.yml`.

## Delivery order

1. Core and `/sdlc:init`.
2. Pocock skills; spec, plan, tdd and review modules.
3. The mod.
4. Release, CI, docker, remaining profiles.

No migration of existing projects for now.
