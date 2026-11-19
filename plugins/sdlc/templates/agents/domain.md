# Domain docs

How skills consume this repo's domain documentation. Layout adapted from github.com/mattpocock/skills (MIT).

## Before exploring, read these

- `GLOSSARY.md` at the repo root.
- `docs/adr/`: the ADRs touching the area you are about to work in.

If they do not exist, proceed silently. `sdlc:domain-modeling` (reached through `sdlc:grill-with-docs`) creates them when terms or decisions get resolved.

## Use the glossary's vocabulary

When your output names a domain concept (ticket title, test name, refactor proposal), use the term as `GLOSSARY.md` defines it.

## The user's words

The glossary also maps the user's vocabulary. When the user names a concept with a word of their own (often French), keep the canonical English term and add the word under it, quoted, beside `_Avoid_`:

```md
**Component**:
A reusable block placed on a model.
_Avoid_: Widget, part
_User says_: "brique", "composant"
```

Add or fix such entries the moment they come up, in any phase, without waiting for a grilling session.

## Flag ADR conflicts

If your output contradicts an ADR, say so explicitly instead of silently overriding it: _Contradicts ADR-0007 (...), but worth reopening because..._
