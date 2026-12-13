Each BACKLOG.md item goes through these phases: {phases}. Releases are project-wide, not per item.

- `.sdlc/state.json` holds the current item and phase. Change it only through `sdlc:next` (a phase transition; at a gate, the user runs it); commit it with the work. `/sdlc:quick <slug>` starts an item that skips spec and plan.
- The commands are shortcuts, not the only way in: the user often talks without them, and the state must follow the work all the same. A line `sdlc: ...` before each user message gives the current state.
  - At a gate, an approval in plain words ("ok", "go", "c'est bon, on commit") is `sdlc:next`: run it.
  - A request to change code with no item in progress starts one first: `/sdlc:quick` when it is small, otherwise propose the item and its phases. During spec or plan, a request to write code is a request to finish that phase: say so and ask to move on.
  - Edits to code (anything but `*.md`, `docs/`, `.sdlc*`) are refused outside the implement, review and commit phases.
- On a new session, read `.sdlc/state.json`, BACKLOG.md and GLOSSARY.md first, then resume where they say.

{gates}
