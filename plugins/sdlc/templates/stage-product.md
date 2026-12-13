## Stage: product

The project is past its first version (`stage` in `.sdlc.yml`): it grows by clear features on a stable base, with everything the active modules ask for.

- Each item is finished properly: its edge cases, errors and tests are part of it, not a later item. Keep items small rather than half-done.
- Data schema changes go through migrations, with the user's approval.
- To demo a new screen fast, `sdlc:prototype` makes a throwaway variant; `/sdlc:stage mockup` is for a longer front-only stretch, its mocks confined to that feature.
