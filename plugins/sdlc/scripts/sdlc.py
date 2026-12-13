#!/usr/bin/env python3
"""Project-side helper of the sdlc plugin.

.sdlc.yml is the single source of truth. This script reads it and renders the
files derived from it (AGENTS.md managed block, CLAUDE.md import, Makefile or mise.toml,
BACKLOG.md, .sdlc/state.json). Hooks and commands call it; the mod panel will
too. Standard library only: macOS ships Python 3.9 without PyYAML, so .sdlc.yml
stays a flat subset of YAML (scalars and lists) parsed below.

Usage:
  sdlc.py init --profiles python-uv[:dir],... --modules spec,plan,... [--gates commit|all|none] [--stage mockup|v0|product] [--runner make|mise] [--check <command>] [--force]
  sdlc.py render
  sdlc.py get <key>
  sdlc.py status [--json]
  sdlc.py next [--item <slug> [--quick]]
  sdlc.py set modules|gates|stop_check|stage|check <value>
  sdlc.py bump X.Y.Z
  sdlc.py lts node|java|python|go
"""
import argparse
import glob
import json
import os
import re
import sys

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = ".sdlc.yml"
STATE = os.path.join(".sdlc", "state.json")
BEGIN = "<!-- sdlc:begin (generated from .sdlc.yml, edit there then run /sdlc:sync) -->"
END = "<!-- sdlc:end -->"

MODULES = [
    "spec", "plan", "tdd", "review", "commit",
    "release", "ci", "docker", "pr", "handoff", "retro",
]
# Folded into core: dropped from an older .sdlc.yml instead of refused.
RETIRED = {"decisions"}
# A project without a stage key predates stages: it keeps its full workflow.
DEFAULTS = {"version": 1, "profiles": [], "modules": [], "gates": "commit", "stop_check": True, "stage": "product",
            "runner": "make", "check": ""}
# The task runner behind the uniform entry points: a Makefile, or mise tasks.
RUNNERS = ("make", "mise")
GATES = ("commit", "all", "none")
# How far along the project is. The modules are the target workflow; the stage
# masks the part of it that does not apply yet, without rewriting the list.
STAGES = ("mockup", "v0", "product")
STAGE_DROPS = {
    "mockup": {"spec", "plan", "tdd", "review", "commit", "release", "ci", "docker", "retro"},
    "v0": {"tdd"},
    "product": set(),
}
TARGETS = ["dev", "test", "lint", "build"]


def die(msg):
    print("sdlc: " + msg, file=sys.stderr)
    sys.exit(1)


# --- flat YAML -------------------------------------------------------------

def _scalar(raw):
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "'\"":
        return raw[1:-1]
    if raw in ("true", "false"):
        return raw == "true"
    if raw.isdigit():
        return int(raw)
    return raw


def parse_yaml(text):
    data, key = {}, None
    for line in text.splitlines():
        line = line.split(" #")[0].rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        stripped = line.strip()
        if stripped.startswith("- ") and key is not None:
            data.setdefault(key, [])
            data[key].append(_scalar(stripped[2:]))
            continue
        if ":" not in stripped:
            die("cannot parse line: " + line)
        key, value = stripped.split(":", 1)
        key, value = key.strip(), value.strip()
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            data[key] = [_scalar(v) for v in inner.split(",")] if inner else []
        elif value == "":
            data[key] = []
        else:
            data[key] = _scalar(value)
    return data


def dump_config(cfg):
    def lst(values):
        return "[" + ", ".join(values) + "]"
    return (
        "# sdlc configuration: single source of truth, see AGENTS.md for its effect.\n"
        "version: {version}\n"
        "# Stack profiles, as name or name:subdir for monorepos.\n"
        "profiles: {profiles}\n"
        "# Optional modules: {all}\n"
        "modules: {modules}\n"
        "# Where the AI stops for approval: commit (before committing, the default), all (every phase), none.\n"
        "gates: {gates}\n"
        "# Run `make lint test` before the AI ends a turn.\n"
        "stop_check: {stop_check}\n"
        "# Project stage: mockup (front-end demo, no cycle), v0 (road to the first version), product.\n"
        "stage: {stage}\n"
        "# Task runner for dev, test, lint, build: make (Makefile) or mise (mise.toml tasks).\n"
        "runner: {runner}\n"
        "# Run before work is declared done, by the stop check and CI. Empty: lint then test through the runner.\n"
        "check: {check}\n"
    ).format(
        version=cfg["version"],
        profiles=lst(cfg["profiles"]),
        all=", ".join(MODULES),
        modules=lst(cfg["modules"]),
        gates=cfg["gates"],
        stop_check=str(cfg["stop_check"]).lower(),
        stage=cfg["stage"],
        runner=cfg["runner"],
        check=cfg["check"],
    )


def load_config():
    if not os.path.exists(CONFIG):
        die("no .sdlc.yml here; run /sdlc:init first")
    with open(CONFIG) as f:
        cfg = dict(DEFAULTS, **parse_yaml(f.read()))
    if cfg["gates"] not in GATES:
        die("gates takes commit, all or none")
    if cfg["stage"] not in STAGES:
        die("stage takes mockup, v0 or product")
    if cfg["runner"] not in RUNNERS:
        die("runner takes make or mise")
    # An empty `check:` parses as an empty list.
    cfg["check"] = cfg["check"] if isinstance(cfg["check"], str) else ""
    cfg["modules"] = [m for m in cfg["modules"] if m not in RETIRED]
    unknown = [m for m in cfg["modules"] if m not in MODULES]
    if unknown:
        die("unknown modules: " + ", ".join(unknown))
    for spec in cfg["profiles"]:
        load_profile(spec.split(":")[0])
    return cfg


def load_profile(name):
    path = os.path.join(PLUGIN_ROOT, "profiles", name + ".yml")
    if not os.path.exists(path):
        available = sorted(p[:-4] for p in os.listdir(os.path.join(PLUGIN_ROOT, "profiles")) if p.endswith(".yml"))
        die("unknown profile {}; available: {}".format(name, ", ".join(available)))
    with open(path) as f:
        return parse_yaml(f.read())


# --- rendering -------------------------------------------------------------

def read(path):
    with open(path) as f:
        return f.read()


def write(path, text):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def active_modules(cfg):
    """The modules that apply at the project's stage."""
    return [m for m in cfg["modules"] if m not in STAGE_DROPS[cfg["stage"]]]


def gates(cfg):
    """Mockup has no items, so nothing to stop at."""
    return "none" if cfg["stage"] == "mockup" else cfg["gates"]


def phases(cfg):
    if cfg["stage"] == "mockup":
        return []
    mods = active_modules(cfg)
    return ([p for p in ("spec", "plan") if p in mods] + ["implement"]
            + (["review"] if "review" in mods else []) + ["commit"])


def item_phases(cfg, state):
    """A quick item skips spec and plan: straight to implementation."""
    order = phases(cfg)
    return [p for p in order if p not in ("spec", "plan")] if state.get("quick") else order


def render_block(cfg):
    templates = os.path.join(PLUGIN_ROOT, "templates")
    profiles = ", ".join(cfg["profiles"]) or "none"
    active = active_modules(cfg)
    cycle = ""
    if cfg["stage"] != "mockup":
        cycle = read(os.path.join(templates, "cycle.md")).format(
            phases=" -> ".join(phases(cfg)),
            gates=read(os.path.join(templates, "gates-" + cfg["gates"] + ".md")).strip(),
        ).strip()
    dropped = [m for m in cfg["modules"] if m not in active]
    modules = ", ".join(active) or "none"
    if dropped:
        modules += " (waiting for a later stage: {})".format(", ".join(dropped))
    core = read(os.path.join(templates, "core.md")).format(
        profiles=profiles,
        modules=modules,
        commands=commands_text(cfg),
        pinning=pinning_text(cfg),
        stage=read(os.path.join(templates, "stage-" + cfg["stage"] + ".md")).strip(),
        cycle=cycle,
    )
    core = core.replace("\n\n\n\n", "\n\n")
    parts = [core.strip()]
    for mod in MODULES:
        if mod in active:
            parts.append(read(os.path.join(templates, "modules", mod + ".md")).strip())
    return BEGIN + "\n" + "\n\n".join(parts) + "\n" + END


def run(cfg, target):
    return ("make " if cfg["runner"] == "make" else "mise run ") + target


def check_command(cfg):
    """The lint-and-test run the stop check, CI and AGENTS.md share; a project
    whose runner already has its own (`mise run verify`) sets `check`."""
    if cfg["check"]:
        return cfg["check"]
    return "make lint test" if cfg["runner"] == "make" else "mise run lint && mise run test"


def commands_text(cfg):
    where = "Makefile" if cfg["runner"] == "make" else "mise.toml task"
    text = ("Use the {} entry points, never the underlying tools directly: {}.\n"
            "Run `{}` before declaring work done (not in the mockup stage).").format(
        where, ", ".join("`{}`".format(run(cfg, t)) for t in TARGETS), check_command(cfg))
    return text


def pinning_text(cfg):
    if cfg["runner"] == "mise":
        return ("The runtimes are pinned in mise.toml's `[tools]` (and the `go` line of `go.mod`), which CI installs "
                "from: never add `.nvmrc`, `.python-version` or `.java-version`, which would be a second source")
    return ("The runtime is pinned in its version file (`.nvmrc`, `.python-version`, `.java-version`, "
            "the `go` line of `go.mod`), which CI reads")


def render_agents(cfg):
    block = render_block(cfg)
    if not os.path.exists("AGENTS.md"):
        name = os.path.basename(os.getcwd())
        write("AGENTS.md", "# {}\n\n{}\n\n## Project notes\n\n"
              "Free-form notes about this project go here, outside the generated block.\n".format(name, block))
        return
    text = read("AGENTS.md")
    if BEGIN in text and END in text:
        head, rest = text.split(BEGIN, 1)
        tail = rest.split(END, 1)[1]
        write("AGENTS.md", head + block + tail)
    else:
        write("AGENTS.md", text.rstrip() + "\n\n" + block + "\n")


def render_claude_md():
    if not os.path.exists("CLAUDE.md"):
        write("CLAUDE.md", "@AGENTS.md\n")
    elif "@AGENTS.md" not in read("CLAUDE.md"):
        write("CLAUDE.md", "@AGENTS.md\n\n" + read("CLAUDE.md"))


def target_commands(cfg, target):
    """Each profile's command for a target, run from its subdir. A leading @
    (make's silent recipe) is kept first on the line for make to strip."""
    cmds = []
    for spec in cfg["profiles"]:
        name, _, subdir = spec.partition(":")
        cmd = load_profile(name).get(target)
        if cmd and subdir:
            silent = "@" if cmd.startswith("@") else ""
            cmd = "{}cd {} && {}".format(silent, subdir, cmd.lstrip("@"))
        if cmd:
            cmds.append(cmd)
    if target == "dev" and len(cmds) > 1:
        # Dev servers run side by side; Ctrl-C stops them all.
        cmds = ["trap 'kill 0' INT; " + " & ".join("(" + c.lstrip("@") + ")" for c in cmds) + " & wait"]
    return cmds


def render_makefile(cfg):
    if os.path.exists("Makefile"):
        return False
    lines = ["# Uniform entry points (generated by sdlc for profiles: {}).".format(", ".join(cfg["profiles"])),
             "# Edit freely: sdlc never overwrites an existing Makefile.",
             ".PHONY: " + " ".join(TARGETS), ""]
    for target in TARGETS:
        lines.append(target + ":")
        lines.extend("\t" + c for c in target_commands(cfg, target))
        lines.append("")
    write("Makefile", "\n".join(lines))
    return True


def render_mise(cfg):
    """mise.toml tasks for the same entry points, and the runtimes pinned to
    their latest LTS in [tools]: with mise, the one source of versions."""
    if os.path.exists("mise.toml"):
        return False
    runtimes = sorted({load_profile(s.split(":")[0]).get("runtime") for s in cfg["profiles"]} & set(VERSION_FILE))
    lines = ["# Uniform entry points (generated by sdlc for profiles: {}).".format(", ".join(cfg["profiles"])),
             "# Edit freely: sdlc never overwrites an existing mise.toml.", ""]
    tools = []
    for runtime in runtimes:
        try:
            version = latest_lts(runtime)
        except Exception as error:  # offline: the project still renders
            print("could not look up the latest {} LTS ({}); pin it in mise.toml".format(runtime, error))
            continue
        tools.append('{} = "{}{}"'.format(runtime, "temurin-" if runtime == "java" else "", version))
    if tools:
        lines += ["[tools]"] + tools + [""]
    literal = "'" * 3  # TOML literal strings: the commands hold both kinds of quotes
    for target in TARGETS:
        cmds = [literal + c.lstrip("@") + literal for c in target_commands(cfg, target)]
        lines.append("[tasks.{}]".format(target))
        lines.append("run = " + (cmds[0] if len(cmds) == 1 else "[" + ", ".join(cmds) + "]") if cmds
                     else "run = 'echo \"no {} command for these profiles\"'".format(target))
        lines.append("")
    write("mise.toml", "\n".join(lines))
    return True


def ensure_lines(path, wanted):
    existing = read(path).splitlines() if os.path.exists(path) else []
    missing = [w for w in wanted if w not in existing]
    if missing:
        prefix = "\n" if existing and existing[-1] != "" else ""
        with open(path, "a") as f:
            f.write(prefix + "\n".join(missing) + "\n")


def render_agent_docs(cfg):
    # The vendored skills read their tracker and domain-doc layout from docs/agents/.
    wanted = ["domain.md"]
    if {"spec", "plan"} & set(cfg["modules"]):
        wanted.append("issue-tracker.md")
    for name in wanted:
        path = os.path.join("docs", "agents", name)
        if not os.path.exists(path):
            write(path, read(os.path.join(PLUGIN_ROOT, "templates", "agents", name)))


# Lockfiles a workspace keeps at its root while the app lives in a subdir.
WORKSPACE_LOCKS = {"npm": ["pnpm-lock.yaml", "package-lock.json", "yarn.lock"], "uv": ["uv.lock"],
                   "cargo": ["Cargo.lock"]}


def workspace_dir(ecosystem, subdir):
    """Where an app's dependencies install: the root when it is a workspace
    member whose lockfile sits there, else its own directory."""
    locks = WORKSPACE_LOCKS.get(ecosystem, [])
    if subdir and not any(os.path.exists(os.path.join(subdir, lock)) for lock in locks) \
            and any(os.path.exists(lock) for lock in locks):
        return ""
    return subdir


def render_dependabot(cfg):
    """Weekly update PRs: each profile's ecosystem, the workflows' actions, the Docker base image."""
    entries = []
    for spec in cfg["profiles"]:
        name, _, subdir = spec.partition(":")
        ecosystem = load_profile(name).get("dependabot")
        if not ecosystem:
            continue
        directory = "/" + workspace_dir(ecosystem, subdir)
        if (ecosystem, directory) not in entries:
            entries.append((ecosystem, directory))
    entries.append(("github-actions", "/"))
    if "docker" in cfg["modules"] or os.path.exists("Dockerfile"):
        entries.append(("docker", "/"))
    lines = ["# Generated by sdlc (core): weekly update pull requests.", "version: 2", "updates:"]
    for ecosystem, directory in entries:
        lines += ["  - package-ecosystem: " + ecosystem, "    directory: " + directory,
                  "    schedule:", "      interval: weekly"]
    return "\n".join(lines) + "\n"


def render_workflows(cfg):
    """GitHub files: security and Dependabot always, ci and docker by module.

    Each is written once, then the user's."""
    made = []
    github = os.path.join(PLUGIN_ROOT, "templates", "github")
    ci = os.path.join(".github", "workflows", "ci.yml")
    if "ci" in cfg["modules"] and not os.path.exists(ci):
        steps = []
        for spec in cfg["profiles"]:
            name, _, subdir = spec.partition(":")
            snippet = read(os.path.join(PLUGIN_ROOT, "profiles", "ci", name + ".yml"))
            install_dir = workspace_dir(load_profile(name).get("dependabot"), subdir)
            snippet = snippet.replace("{dir}", install_dir + "/" if install_dir else "")
            if cfg["runner"] == "mise":
                # mise installs the runtimes from [tools], and pnpm when an existing mise.toml pins it.
                managed = r"actions/setup-(node|java|python)@"
                if os.path.exists("mise.toml") and re.search(r"(?m)^pnpm\s*=", read("mise.toml")):
                    managed += r"|pnpm/action-setup@"
                snippet = "".join(s for s in re.split(r"(?m)^(?=      - )", snippet) if not re.search(managed, s))
            if snippet.strip():
                steps.append(snippet.rstrip("\n"))
        if cfg["runner"] == "mise":
            steps.insert(0, "      - uses: jdx/mise-action@138657d3802327733c2c415677eb495ff96a46ca # v5.6.0")
        check = "      - run: " + check_command(cfg)
        text = read(os.path.join(github, "ci.yml")).replace("{setup}", "\n".join(steps))
        write(ci, text.replace("{check}", check))
        made.append(ci)
    security = os.path.join(".github", "workflows", "security.yml")
    if not os.path.exists(security):
        write(security, read(os.path.join(github, "security.yml")))
        made.append(security)
    dependabot = os.path.join(".github", "dependabot.yml")
    if not os.path.exists(dependabot):
        write(dependabot, render_dependabot(cfg))
        made.append(dependabot)
    docker = os.path.join(".github", "workflows", "docker.yml")
    if "docker" in cfg["modules"] and not os.path.exists(docker):
        write(docker, read(os.path.join(github, "docker.yml")))
        made.append(docker)
    return made


PROFILE_MARK = "sdlc eslint"
# Other names a project may give the same tool's config; one of them already
# there means the project has its own, which sdlc reports instead of adding.
CONFIG_ALIASES = {
    ".prettierrc": [".prettierrc", ".prettierrc.*", "prettier.config.*"],
    "eslint.config.js": ["eslint.config.*", ".eslintrc", ".eslintrc.*"],
}


# Where to read the latest LTS (latest stable where a runtime has none), and how
# to cut it to what a version file pins: the major (or minor) so patches flow in.
LTS_SOURCES = {
    "node": ("https://nodejs.org/dist/index.json",
             lambda d: next(r["version"] for r in d if r["lts"]).lstrip("v").split(".")[0]),
    "java": ("https://api.adoptium.net/v3/info/available_releases",
             lambda d: str(d["most_recent_lts"])),
    "python": ("https://endoflife.date/api/python.json",
               lambda d: d[0]["cycle"]),
    "go": ("https://go.dev/dl/?mode=json",
           lambda d: ".".join(d[0]["version"][2:].split(".")[:2])),
}
VERSION_FILE = {"node": ".nvmrc", "java": ".java-version", "python": ".python-version"}


def latest_lts(runtime):
    from urllib.request import Request, urlopen
    url, pick = LTS_SOURCES[runtime]
    # Some APIs (Adoptium) refuse Python's default user agent.
    with urlopen(Request(url, headers={"User-Agent": "sdlc"}), timeout=10) as response:
        return pick(json.load(response))


def render_version_files(cfg):
    """Pin each profile's runtime to the latest LTS, once, in the file CI and local tools read.
    With mise, mise.toml's [tools] holds them instead."""
    made = []
    if cfg["runner"] == "mise":
        return made
    for spec in cfg["profiles"]:
        name, _, subdir = spec.partition(":")
        runtime = load_profile(name).get("runtime")
        if runtime not in VERSION_FILE:
            continue
        path = os.path.join(subdir, VERSION_FILE[runtime]) if subdir else VERSION_FILE[runtime]
        if os.path.exists(path):
            continue
        try:
            version = latest_lts(runtime)
        except Exception as error:  # offline: the project still renders
            print("could not look up the latest {} LTS ({}); pin it in {}".format(runtime, error, path))
            continue
        write(path, version + "\n")
        made.append("{} ({} {})".format(path, runtime, version))
    return made


def render_profile_files(cfg):
    """Copy each profile's shared files (lint configs) into its directory, once.

    A file the project already has stays; a lint config that is not sdlc's is
    reported so /sdlc:init can offer to replace it."""
    made, differs = [], []
    for spec in cfg["profiles"]:
        name, _, subdir = spec.partition(":")
        source = os.path.join(PLUGIN_ROOT, "profiles", "files", name)
        if not os.path.isdir(source):
            continue
        for filename in sorted(os.listdir(source)):
            path = os.path.join(subdir, filename) if subdir else filename
            template = read(os.path.join(source, filename))
            if not os.path.exists(path):
                own = [p for pattern in CONFIG_ALIASES.get(filename, [])
                       for p in sorted(glob.glob(os.path.join(subdir or ".", pattern)))]
                if filename == ".prettierrc" and '"prettier"' in (
                        read(os.path.join(subdir or ".", "package.json"))
                        if os.path.exists(os.path.join(subdir or ".", "package.json")) else ""):
                    own.append(os.path.join(subdir or ".", "package.json"))
                if own:
                    differs.append("{} (sdlc's: {})".format(os.path.normpath(own[0]), os.path.join(source, filename)))
                    continue
                write(path, template)
                made.append(path)
            elif read(path) != template and (PROFILE_MARK not in read(path) or filename == ".prettierrc"):
                differs.append("{} (sdlc's: {})".format(path, os.path.join(source, filename)))
    return made, differs


def render(cfg):
    render_agents(cfg)
    render_claude_md()
    render_agent_docs(cfg)
    workflows = render_workflows(cfg)
    copied, differs = render_profile_files(cfg)
    copied += render_version_files(cfg)
    runner_file = "Makefile" if cfg["runner"] == "make" else "mise.toml"
    made = render_makefile(cfg) if cfg["runner"] == "make" else render_mise(cfg)
    if not os.path.exists("BACKLOG.md"):
        write("BACKLOG.md", read(os.path.join(PLUGIN_ROOT, "templates", "BACKLOG.md")))
    if not os.path.exists(STATE):
        write(STATE, json.dumps({"item": None, "phase": None, "quick": False}, indent=2) + "\n")
    ensure_lines(".gitignore", [".env", ".env.*", "!.env.example"])
    print("rendered AGENTS.md, CLAUDE.md" + (", " + runner_file if made else " ({} kept)".format(runner_file))
          + "".join(", " + w for w in workflows + copied))
    for line in differs:
        print("differs from sdlc: " + line)


# --- commands --------------------------------------------------------------

def cmd_init(args):
    if os.path.exists(CONFIG) and not args.force:
        die(".sdlc.yml already exists; edit it and run /sdlc:sync, or pass --force")
    cfg = dict(DEFAULTS)
    cfg["profiles"] = [p for p in args.profiles.split(",") if p]
    cfg["modules"] = [m for m in args.modules.split(",") if m]
    cfg["gates"] = args.gates
    cfg["stage"] = args.stage
    cfg["runner"] = args.runner
    cfg["check"] = args.check
    write(CONFIG, dump_config(cfg))
    render(load_config())


def cmd_get(args):
    cfg = load_config()
    if args.key not in cfg:
        sys.exit(1)
    value = cfg[args.key]
    if isinstance(value, list):
        print(" ".join(str(v) for v in value))
    elif isinstance(value, bool):
        print(str(value).lower())
    else:
        print(value)


def cmd_next(args):
    """Advance the current item to its next phase: the gate approval."""
    cfg = load_config()
    if cfg["stage"] == "mockup":
        die("the mockup stage has no items; /sdlc:stage v0 starts the cycle")
    state = json.loads(read(STATE)) if os.path.exists(STATE) else {}
    if args.propose:
        # Pick the next item without starting it: the next approval starts it.
        if state.get("phase"):
            die("item {} is still in progress (phase {})".format(state["item"], state["phase"]))
        state = {"item": None, "phase": None, "quick": False,
                 "proposed": args.propose, "proposedQuick": args.quick}
        write(STATE, json.dumps(state, indent=2) + "\n")
        print("proposed: {}{}".format(args.propose, " (quick)" if args.quick else ""))
        return
    if not state.get("phase"):
        if not args.item and state.get("proposed"):
            args.item, args.quick = state["proposed"], state.get("proposedQuick", False)
        if not args.item:
            die("no item in progress or proposed; pass --propose <slug> or --item <slug>")
        state = {"item": args.item, "phase": None, "quick": args.quick}
    order = item_phases(cfg, state)
    if state["phase"] is None:
        state["phase"] = order[0]
    elif args.item and args.item != state["item"]:
        die("item {} is still in progress (phase {})".format(state["item"], state["phase"]))
    elif state["phase"] == order[-1]:
        print("done: " + state["item"])
        state = {"item": None, "phase": None, "quick": False}
    else:
        current = state["phase"]
        # A module switched off mid-item: restart from the first remaining phase.
        state["phase"] = order[order.index(current) + 1] if current in order else order[0]
    write(STATE, json.dumps(state, indent=2) + "\n")
    print("current: {} / {}".format(state["item"] or "no item", state["phase"] or "idle"))


def cmd_set(args):
    """Change one setting and re-render: what the mod's panel calls."""
    cfg = load_config()
    if args.key == "modules":
        cfg["modules"] = [m for m in args.value.split(",") if m]
    elif args.key == "stop_check":
        if args.value not in ("true", "false"):
            die("stop_check takes true or false")
        cfg["stop_check"] = args.value == "true"
    elif args.key == "gates":
        if args.value not in GATES:
            die("gates takes commit, all or none")
        cfg["gates"] = args.value
    elif args.key == "check":
        cfg["check"] = args.value
    elif args.key == "stage":
        if args.value not in STAGES:
            die("stage takes mockup, v0 or product")
        state = json.loads(read(STATE)) if os.path.exists(STATE) else {}
        if args.value == "mockup" and state.get("phase"):
            die("item {} is still in progress (phase {}); finish it before mockup".format(state["item"], state["phase"]))
        cfg["stage"] = args.value
    else:
        die("set takes modules, gates, stop_check, stage or check")
    write(CONFIG, dump_config(cfg))
    render(load_config())


VERSION_FILES = [
    # (file, pattern of the line holding the version); the first match is bumped.
    ("package.json", r'^(\s*"version"\s*:\s*")[^"]+(")'),
    ("pyproject.toml", r'^(version\s*=\s*")[^"]+(")'),
    ("Cargo.toml", r'^(version\s*=\s*")[^"]+(")'),
]


def cmd_bump(args):
    """Write the release version into the manifests the profiles use."""
    if not re.match(r"^\d+\.\d+\.\d+$", args.version):
        die("version must be X.Y.Z")
    dirs = [spec.partition(":")[2] or "." for spec in load_config()["profiles"]] or ["."]
    for d in dirs:
        for name, pattern in VERSION_FILES:
            path = os.path.normpath(os.path.join(d, name))
            if not os.path.exists(path):
                continue
            text, n = re.subn(pattern, r"\g<1>" + args.version + r"\g<2>", read(path), count=1, flags=re.M)
            if n:
                write(path, text)
                print("bumped " + path)


def cmd_lts(args):
    if args.runtime not in LTS_SOURCES:
        die("lts knows " + ", ".join(sorted(LTS_SOURCES)))
    print(latest_lts(args.runtime))


def status_line(cfg, state):
    """The one line the UserPromptSubmit hook puts before every user message."""
    if cfg["stage"] == "mockup":
        return ("sdlc: stage mockup: front-end demo, everything mocked, no items, no tests; "
                "commit freely; /sdlc:stage changes the stage on the user's word.")
    if state.get("phase"):
        where = "item {}, phase {}{}".format(state["item"], state["phase"], " (quick)" if state.get("quick") else "")
    else:
        where = "no item in progress"
        if state.get("proposed"):
            where += ", proposed {}{}".format(state["proposed"], " (quick)" if state.get("proposedQuick") else "")
    return "sdlc: stage {}; {}; phases {}; gates {}.".format(
        cfg["stage"], where, " -> ".join(item_phases(cfg, state)), cfg["gates"])


def cmd_status(args):
    cfg = load_config()
    state = json.loads(read(STATE)) if os.path.exists(STATE) else {}
    if args.line:
        print(status_line(cfg, state))
        return
    if args.json:
        print(json.dumps({
            "modules": cfg["modules"],
            "allModules": MODULES,
            "stage": cfg["stage"],
            "runner": cfg["runner"],
            "check": check_command(cfg),
            "gates": gates(cfg),
            "phases": item_phases(cfg, state),
            "item": state.get("item"),
            "phase": state.get("phase"),
            "quick": bool(state.get("quick")),
            "proposed": state.get("proposed"),
        }))
        return
    print("profiles: " + (", ".join(cfg["profiles"]) or "none"))
    print("stage:    " + cfg["stage"])
    print("runner:   " + cfg["runner"])
    print("check:    " + check_command(cfg))
    waiting = [m for m in cfg["modules"] if m not in active_modules(cfg)]
    print("modules:  " + (", ".join(cfg["modules"]) or "none")
          + (" (not at this stage: {})".format(", ".join(waiting)) if waiting else ""))
    print("phases:   " + " -> ".join(item_phases(cfg, state)))
    print("gates:    " + gates(cfg))
    print("current:  {} / {}{}".format(state.get("item") or "no item", state.get("phase") or "idle",
                                      " (quick)" if state.get("quick") else ""))
    if state.get("proposed"):
        print("proposed: {}{}".format(state["proposed"], " (quick)" if state.get("proposedQuick") else ""))


def main():
    parser = argparse.ArgumentParser(prog="sdlc")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--profiles", required=True)
    p.add_argument("--modules", default="")
    p.add_argument("--gates", default="commit", choices=GATES)
    p.add_argument("--stage", default="product", choices=STAGES)
    p.add_argument("--runner", default="make", choices=RUNNERS)
    p.add_argument("--check", default="")
    p.add_argument("--force", action="store_true")
    sub.add_parser("render")
    p = sub.add_parser("get")
    p.add_argument("key")
    p = sub.add_parser("status")
    p.add_argument("--json", action="store_true")
    p.add_argument("--line", action="store_true")
    p = sub.add_parser("next")
    p.add_argument("--item")
    p.add_argument("--propose")
    p.add_argument("--quick", action="store_true")
    p = sub.add_parser("lts")
    p.add_argument("runtime")
    p = sub.add_parser("bump")
    p.add_argument("version")
    p = sub.add_parser("set")
    p.add_argument("key")
    p.add_argument("value")
    args = parser.parse_args()
    if args.cmd == "init":
        cmd_init(args)
    elif args.cmd == "set":
        cmd_set(args)
    elif args.cmd == "bump":
        cmd_bump(args)
    elif args.cmd == "lts":
        cmd_lts(args)
    elif args.cmd == "next":
        cmd_next(args)
    elif args.cmd == "render":
        render(load_config())
    elif args.cmd == "get":
        cmd_get(args)
    else:
        cmd_status(args)


if __name__ == "__main__":
    main()
