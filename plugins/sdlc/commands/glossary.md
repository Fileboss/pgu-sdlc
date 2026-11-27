---
description: Review and grow GLOSSARY.md from the code and docs, then grill the user on the gaps; for projects that adopted sdlc late
argument-hint: "[area or path to focus on]"
allowed-tools: Bash, Read, Edit, Write, Skill, AskUserQuestion
---

The user wants the project's language reviewed and improved. It matters most where sdlc came late: the code already speaks a language nobody wrote down. Focus: $ARGUMENTS (the whole project when empty).

## 1. Harvest

Read `GLOSSARY.md` (or `GLOSSARY-MAP.md` and its contexts), `docs/agents/domain.md`, then the places where the domain shows, within the focus:

- the code's domain names: types, entities, tables and columns, routes, modules, enum values, events;
- README.md, `docs/` (specs, ADRs), BACKLOG.md, and the last 50 commit subjects (`git log --format=%s -50`);
- the user's own words in this conversation.

Keep only terms specific to this project (the rules of GLOSSARY-FORMAT.md in `sdlc:domain-modeling`), not general programming concepts.

## 2. Report

Show a short list, the worst first, each with where it shows (`file:line` or the doc):

- **Synonyms**: one concept under several names (`client` in the API, `customer` in the database).
- **Overloaded**: one name for several concepts.
- **Missing**: a domain term the code or docs use that the glossary lacks.
- **Stale**: a glossary term the code no longer uses, or uses with another meaning.
- **Off-format**: implementation details, a definition of what a term does instead of what it is, a general programming concept.

With no glossary yet, the report is the candidate list: the 5 to 15 terms that carry the domain.

## 3. Grill

Invoke `sdlc:grill-with-docs` on the report, one question at a time, synonyms and overloads first. Test candidate terms on concrete sentences from the code or the backlog; prefer the word the user naturally says, and record theirs under `_User says_`. Write each entry to GLOSSARY.md the moment it is settled, in the format of `sdlc:domain-modeling`. Create the file, with its frontmatter, at the first entry. The user may stop at any question: what is settled is already written.

## 4. Follow-ups

Do not rename anything in the code here. For each settled term the code contradicts (another name, a mixed name), add one line to BACKLOG.md "To do", grouped when they touch the same area: `Rename <old> to <Term> in <area> (GLOSSARY.md)`. Propose an ADR only on the three conditions of `sdlc:domain-modeling`.

End with what changed in GLOSSARY.md, the BACKLOG lines added, and the questions left open. Commit nothing; the user commits it (`Glossary: ...`) or it goes with the current item.
