## Stage: v0 (road to the first version)

The project is on its road to v0 (`stage` in `.sdlc.yml`): build the real application, front end, back end and hardening, fast. Apply 80/20: the 20% of effort that gives 80% of the result, the smallest working version of the core use case, defaults over configuration; edge cases and polish go to BACKLOG.md instead of being built.

- Items are quick by default (`/sdlc:quick`): spec and plan only when the user asks or the item is large.
- Tests stay minimal: no test-first (the tdd module waits for the product stage), a few smoke tests on the main path so the test entry point means something.
- Hardening is part of v0: authentication, input validation at the boundaries, errors, secrets out of the code.
- Data schema: change it in place, no migrations; reset the development database when it changes. Ask first only if it holds data that is not throwaway.
- Review, when the module is on, stays light: the built-in `code-review` at `low` effort, bugs and security only.
- The stage changes only on the user's word, through `/sdlc:stage`. When the first version works end to end, suggest `/sdlc:stage product`.
