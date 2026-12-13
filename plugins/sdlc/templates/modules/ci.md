### Module: ci

`.github/workflows/ci.yml` runs lint and test through the task runner on pushes to `main` and on pull requests. Keep CI calling the runner's entry points, never tools directly; when a stack needs a new setup step, add it to the workflow.
