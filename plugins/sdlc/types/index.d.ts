// What `sdlc.py status --json` reports; null outside sdlc projects.
export type Status = {
  modules: string[]
  allModules: string[]
  // How far along the project is; mockup has no items and gates 'none'.
  stage: 'mockup' | 'v0' | 'product'
  runner: 'make' | 'mise'
  // What the stop check and CI run before work is done.
  check: string
  gates: 'commit' | 'all' | 'none'
  quick: boolean
  phases: string[]
  item: string | null
  phase: string | null
  // The item picked for next by `sdlc.py next --propose`, not started yet.
  proposed?: string | null
}

declare module 'claude-code' {
  interface PluginState {
    sdlc: { status: Shaped<Status | null>; isExpanded: boolean; limits: Shaped<SessionRateLimit[]> }
  }
}
