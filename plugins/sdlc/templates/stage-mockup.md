## Stage: mockup

The project is in its mockup stage (`stage` in `.sdlc.yml`): a front-end demo, built as fast as possible to try out screens and flows. The item cycle is off: no BACKLOG item, no phases, no gates, no tests.

- Front end only: use the front-end stack, no back end, no database. Mock everything else (data, API, auth) with fixtures and a fake API kept under one `mocks/` folder, so the next stage can find and replace them.
- Speed over quality: no tests, no hardening, no edge cases; lint is not checked. Say so when it matters ("mocked", "hard-coded").
- Commit freely on your own, in small steps, as `Mockup: imperative description`.
- The guardrails still hold: no `.env`, no push to `main` or tags without the user's request, no destructive docker.
- The stage changes only on the user's word, through `/sdlc:stage` (a plain "on passe en v0" means `/sdlc:stage v0`). Never leave mockup on your own.
- On a new session, read BACKLOG.md and GLOSSARY.md first.
