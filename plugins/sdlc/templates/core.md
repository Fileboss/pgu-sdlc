## Workflow (sdlc)

Stack profiles: {profiles}. Active modules: {modules}.

Each BACKLOG.md item goes through these phases: {phases}. Releases are project-wide, not per item.

- `.sdlc/state.json` holds the current item and phase. Change it only through `sdlc:next` (a phase transition; at a gate, the user runs it); commit it with the work. `/sdlc:quick <slug>` starts an item that skips spec and plan.
- The commands are shortcuts, not the only way in: the user often talks without them, and the state must follow the work all the same. A line `sdlc: ...` before each user message gives the current state.
  - At a gate, an approval in plain words ("ok", "go", "c'est bon, on commit") is `sdlc:next`: run it.
  - A request to change code with no item in progress starts one first: `/sdlc:quick` when it is small, otherwise propose the item and its phases. During spec or plan, a request to write code is a request to finish that phase: say so and ask to move on.
  - Edits to code (anything but `*.md`, `docs/`, `.sdlc*`) are refused outside the implement, review and commit phases.
- On a new session, read `.sdlc/state.json`, BACKLOG.md and GLOSSARY.md first, then resume where they say.

{gates}

## Scope: 80/20 at the start only

- Project start (scaffolding and the first version, while BACKLOG.md's Done section is empty): apply 80/20. Aim for the 20% of effort that gives 80% of the result: the smallest working version of the core use case, defaults over configuration, edge cases and polish written down in BACKLOG.md instead of built.
- Iterations (from the first Done item on): drop 80/20. Each item is finished properly: its edge cases, errors and tests are part of it, not a later item. Keep items small rather than half-done.

## Project language (GLOSSARY.md)

- GLOSSARY.md is the project's dictionary: its domain terms and the user's own words for them. The language becomes the data model and the code's names, so settle it first; between candidate terms, prefer the one the user naturally says and test them on concrete sentences. Use its terms in code, tests, tickets and commits; when the user says one of their words, read it as the term it maps to.
- Keep it current in every phase, quick items included: when a term gets settled, renamed, or the user calls a concept by a word of their own (often French), fix the entry right then, in the format of `sdlc:domain-modeling` (see `docs/agents/domain.md`). Create the file with its first term. `/sdlc:glossary` reviews it against the code and docs on request.
- ADRs in `docs/adr/` only for a decision that is hard to reverse, surprising without context and a real trade-off: propose one, write it on the user's yes.

## Commands

Use the Makefile entry points, never the underlying tools directly: `make dev`, `make test`, `make lint`, `make build`.
Run `make lint test` before declaring work done.

## Conventions

- Write everything in English: code, comments, commits, docs, BACKLOG.md. The user may write in French; answer in French.
- Commit messages: `Scope: imperative description`, the scope a capitalised word (`Auth: add SameSite cookie`, `Backlog: mark M11 done`). Prefix a milestone id when there is one (`M11.1: ...`). One logical change per commit.
- Git: trunk-based on `main` unless the `pr` module is active. Pushing to `main` needs the user's explicit request; other branches may be pushed.
- Comments only for a why the code cannot show. A workaround that needs a comment is a design to fix; a lasting why goes to an ADR. Never leave notes for a future session in code.
- Never read or write `.env` files; `.env.example` is the committed template.
- Versions: when creating the project or adding a runtime, framework, tool or Docker base image, take the most recent LTS (the most recent stable release where there is no LTS: Python, Go, Rust). Look it up online, never from memory: memory is out of date. The runtime is pinned in its version file (`.nvmrc`, `.python-version`, `.java-version`, the `go` line of `go.mod`), which CI reads; keep Docker base images and `engines` fields in line with it.
- Security: `.github/workflows/security.yml` (Trivy on dependencies, gitleaks on the history) must stay green. Fix a HIGH or CRITICAL finding by updating the dependency; merge Dependabot's weekly PRs rather than letting them pile up. GitHub Actions are pinned by commit, with the version in a comment.

## Docs for humans (read in Obsidian)

Human docs are `docs/**`, BACKLOG.md, CHANGELOG.md, GLOSSARY.md and README.md (not AGENTS.md or CLAUDE.md). The user reads them in Obsidian, so:

- Start each with YAML frontmatter: `title`, `tags` (a list), `date` (YYYY-MM-DD, creation), and `status` where it means something (`draft`, `accepted`, `done`). README.md has none: GitHub would show it as a table.
- Link with relative markdown links (`[ADR 0001](../adr/0001-x.md)`), never `[[wikilinks]]`, so links work in Obsidian, on GitHub and for agents.
- Use Obsidian callouts (`> [!note]`, `> [!warning]`) for asides and mermaid for diagrams.
