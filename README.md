# pgu-sdlc

A modular AI SDLC for personal projects, shipped as a Claude Code plugin (`sdlc`) from this marketplace repo.

Each project picks its modules à la carte in `.sdlc.yml`; the plugin renders `AGENTS.md`, uniform entry points (`dev`, `test`, `lint`, `build`, in a `Makefile` or as [mise](https://mise.jdx.dev) tasks) and guardrails from it. Every project gets a security workflow (Trivy on dependencies, gitleaks on secrets; push, PR and weekly) and weekly Dependabot updates. TypeScript projects get the same ESLint and Prettier config, and human docs are written for Obsidian (and can be symlinked into the vault). See [docs/specs/sdlc-v1.md](docs/specs/sdlc-v1.md) for the design.

## Install

```sh
claude plugin marketplace add Fileboss/pgu-sdlc   # once (or a local path while developing)
```

The plugin is enabled per project, never globally. In a project:

```sh
claude plugin install sdlc@pgu-sdlc --scope project   # writes .claude/settings.json
```

Then run `/sdlc:init` in Claude Code.

## Commands

| Command | Effect |
|---|---|
| `/sdlc:init` | Choose stack profiles, modules, gates, stage, runner (make or mise) and check command; generate `.sdlc.yml`, `AGENTS.md`, `CLAUDE.md`, `Makefile` or `mise.toml`, `BACKLOG.md`; optionally protect `main` and turn on Dependabot alerts |
| `/sdlc:status` | Show configuration, stage, phases and the current item |
| `/sdlc:stage [stage]` | Show or change the project stage: `mockup` (front-end demo, all mocked, no cycle), `v0` (road to the first version: fast, minimal tests, no migrations), `product` (everything the modules ask); each move does its transition work (mocks become BACKLOG items, baseline migration) |
| `/sdlc:sync` | Regenerate `AGENTS.md` after editing `.sdlc.yml` |
| `/sdlc:release [bump]` | Propose the semver bump and CHANGELOG entry, bump version files, then commit and tag on one approval (no push) |
| `/sdlc:glossary [area]` | Review GLOSSARY.md against the code and docs (synonyms, missing and stale terms), grill on the gaps, write the settled terms, add code renames to BACKLOG.md; for projects that adopted sdlc late |
| `/sdlc:quick <slug>` | Start a small item that skips spec and plan |
| `/sdlc:next [item]` | Gate approval: move the item to its next phase and run it; with nothing in progress, pick the most relevant BACKLOG item and say why, and the next `/sdlc:next` starts it (quick when small) |

Vendored skills (Matt Pocock, MIT) are namespaced `sdlc:*`; see [plugins/sdlc/skills/VENDORED.md](plugins/sdlc/skills/VENDORED.md). `/sdlc:handoff` and `/sdlc:retro` are user-invoked.

## Band and panel (mod)

In an sdlc project a one-line band sits above the prompt: `▸ sdlc · <item> · <phase> · gates:commit · 5h 23% ↻14:00 · week 41% ↻Mon`: the plan's 5-hour and weekly usage, in yellow past 80% and red past 95% (shown on a subscription only). Press `▸` to expand it: module toggles, a gates switch (commit → all → none) and "Approve <phase> → next". Each press goes through `scripts/sdlc.py set|next`, so `.sdlc.yml` stays the source of truth and `AGENTS.md` is re-rendered.

In mockup and v0 the band names the stage (`▸ sdlc · v0 · <item> · ...`, or just `▸ sdlc · mockup`).

Each user message gets a `sdlc: stage <stage>; <item>, phase <phase>; ...` line in context, so the state holds when you talk without commands: a plain approval at a gate is `/sdlc:next`, a code request with nothing in progress starts an item. Code edits (not `*.md`, `docs/`, `.sdlc*`) are refused with no item in progress or during spec and plan.

With the review module on, the mod denies `git commit` while an item is in progress and not yet in its review or commit phase.

## Stages

The modules in `.sdlc.yml` are the project's target workflow; `stage` holds back what does not apply yet:

| | mockup | v0 | product |
|---|---|---|---|
| Items and gates | none, code edits free | quick by default | as configured |
| Scope | front end only, back end mocked | front, back, hardening; 80/20 | each item finished properly |
| Tests and stop check | none | a few smoke tests, lint and test | `tdd` when on |
| Review | off | light (`code-review` at low effort) | full |
| Data schema | mocks | changed in place, no migrations | migrations, with approval |

A project without `stage` is `product`. The guardrails (`.env`, push to `main`, tags, destructive docker) hold at every stage.

## Layout

```
.claude-plugin/marketplace.json
plugins/sdlc/
  commands/         slash commands
  hooks/            guardrails (.env, destructive docker, push to main/tags, code edits outside
                    implement/review/commit), the sdlc state line before each prompt, the stop check,
                    and register.tsx: the mod (band, panel, commit gate)
  tests/            the mod's tests (make test)
  types/            the mod's state contract
  profiles/         stack profiles: entry-point commands per stack (Makefile or mise); files/ holds shared lint configs
  scripts/sdlc.py   reads .sdlc.yml, renders derived files, moves phases (stdlib only)
  skills/           vendored skills, never edited by hand
  templates/        AGENTS.md block, one snippet per module
```

## Develop

```sh
claude --plugin-dir plugins/sdlc   # load the working copy in a session
make validate
make test
make sync-pocock [REF=<sha>]       # re-vendor the skills, then review the diff
```
