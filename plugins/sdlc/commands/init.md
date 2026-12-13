---
description: Set up the sdlc workflow in this project (.sdlc.yml, AGENTS.md, Makefile or mise.toml, guardrails)
argument-hint: "[profiles] [modules]"
allowed-tools: Bash, Read, AskUserQuestion
---

Set up the sdlc workflow in the current project. The user decides everything; propose, never pick silently.

1. If `.sdlc.yml` already exists, stop and point to `/sdlc:status` and `/sdlc:sync`.
2. If this is not a git repository, run `git init -b main`.
3. Look at the repo (lockfiles, build files) and propose stack profiles. Available profiles are the file names in `${CLAUDE_PLUGIN_ROOT}/profiles/`. A monorepo takes one `name:subdir` per part (`python-uv:apps/api`). Ask the user to confirm with AskUserQuestion. Arguments, if given: $ARGUMENTS
4. Ask which optional modules to enable (multi-select): spec, plan, tdd, review, commit, release, ci, docker, pr, handoff, retro. Nothing is preselected; describe each in a few words.
5. Ask where the AI stops for approval: `commit` (once per item, before committing; the default and the right one for most projects), `all` (every phase) or `none`.
6. Ask the project's stage: `mockup` (a front-end demo with everything mocked, no tests, no item cycle; for trying screens before building), `v0` (the real application built fast: front, back, hardening, minimal tests, no migrations; the right one for a new project) or `product` (clear features on a stable base, everything the modules ask for; the right one when sdlc comes to a project that already works). The modules chosen above are the target: the stage holds back the ones that do not apply yet.
7. Ask the task runner behind `dev`, `test`, `lint`, `build`: `make` (a Makefile, nothing to install; the default) or `mise` (mise.toml tasks, runtimes pinned in its `[tools]` and installed by mise). Offer mise only if `command -v mise` finds it, or say how to install it. A project that already has one of the two files keeps it and is adopted as it is: read its tasks or targets, and if it already has a task that runs everything CI should (`verify`, `check`, `ci`), propose it as the check (`--check "mise run verify"`), which the stop check and CI then run instead of lint then test.
8. Run from the project root:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" init --profiles <p1,p2> --modules <m1,m2> [--gates commit|all|none] --stage mockup|v0|product [--runner make|mise] [--check "<command>"]`
   It writes `.sdlc.yml`, the generated block of `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`), the `Makefile` or `mise.toml` if absent, `BACKLOG.md`, `.sdlc/state.json`, `.gitignore` entries, `.github/workflows/security.yml` (Trivy and gitleaks) and `.github/dependabot.yml` for every project, and each profile's shared lint configs (`eslint.config.js`, `.prettierrc` for TypeScript profiles).
   - It pins each profile's runtime to the most recent LTS, looked up online: in `.nvmrc`, `.python-version`, `.java-version` with make, in mise.toml's `[tools]` with mise (an existing mise.toml keeps its own pins); report the versions. For Go, run `go mod edit -go=<python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" lts go>` once `go.mod` exists. If a lookup failed (offline), say so.
   - When the project is scaffolded now (`sv create`, `uv init`, Spring Initializr, `cargo new`), use those LTS versions and the latest stable framework, never versions from memory.
   - For each `differs from sdlc:` line (the project has its own lint or format config, under any of its file names), show the diff and offer to replace the project's file with sdlc's (keep the project's own rules in the last block). Replace only on approval.
   - With mise, run `mise trust` so its tasks run (CI trusts the checkout on its own); say so.
   - TypeScript profiles list their lint packages under `dev_deps` in `${CLAUDE_PLUGIN_ROOT}/profiles/<profile>.yml`: if `package.json` lacks some, offer `pnpm add -D <missing>` (in the profile's subdir).
9. Offer to show the project's docs in the Obsidian vault (symlinks, nothing copied): `sh "${CLAUDE_PLUGIN_ROOT}/scripts/link-obsidian.sh"` (default vault `~/Documents/obsidian/perso`; pass another path as argument). Run it only on approval.
10. If the repo has a GitHub remote, offer to set up GitHub: protect `main` (no force-push, no deletion) and turn on Dependabot alerts and security updates: `sh "${CLAUDE_PLUGIN_ROOT}/scripts/setup-github.sh"`. Run it only on approval. If gh is missing or the API refuses a step (rulesets on a private repo on a free plan), report it and move on.
11. If the project already has code (sdlc comes late), offer `/sdlc:glossary` to write down the language the code already speaks.
12. Show `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py" status`, list the files created, and remind the user that nothing is committed yet. Recall the stage in one line and that `/sdlc:stage` moves on (mockup → v0 → product) when the user says so.
