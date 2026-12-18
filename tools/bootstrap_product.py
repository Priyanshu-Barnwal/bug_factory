#!/usr/bin/env python3
"""
Bootstrap a NEW product profile for the Bug Factory engine, from repo access.

WHY THIS EXISTS
    The engine (agent loop, gates, KB-learning, Jira/GitHub/git integration) is
    product-agnostic. What's PVS-specific is a *profile*: a system prompt's
    product-context + a seed knowledge base + a bit of config. This script reads
    a target product's repo(s) and emits that profile under products/<name>/,
    so a new product can be onboarded without hand-writing the prompt.

SAFETY — ZERO IMPACT ON THE RUNNING PVS PIPELINE
    * This is a standalone entry point. It imports NOTHING from the engine hot
      path (agent_runner / gates / routes / config) — only Python stdlib.
    * It is WRITE-ONLY under products/<name>/. It never modifies config.py,
      any other product's files. Running it (or not)
      changes nothing about how PVS runs today.
    * It READS products/pvs/prompts/system_prompt.md (the proven doctrine) to
      reuse the product-agnostic doctrine + the exact exit contract, so a
      generated profile stays parseable by the same harness.

USAGE
    # deterministic profile from one or two repos (fast, no LLM, free):
    python3 -m pvs_bug_factory.bootstrap_product \
        --name pvr --repo ~/projects/pv-reports --jira-project PVR

    # with a separate frontend repo:
    python3 -m pvs_bug_factory.bootstrap_product \
        --name acme --repo ~/proj/acme-api --repo ~/proj/acme-ui --jira-project ACME

    # preview only, write nothing:
    python3 -m pvs_bug_factory.bootstrap_product --name pvr --repo ~/proj/pvr --dry-run

    # richer product-context + seed KB, mined from the code by a one-time
    # headless `claude` pass (opt-in; costs one Claude Code session):
    python3 -m pvs_bug_factory.bootstrap_product --name pvr --repo ~/proj/pvr --deep

Running the generated profile in the engine is a SEPARATE, later step that needs
one small, backward-compatible `--product` selector (default: pvs). This script
does NOT make that change — it only produces the profile and documents the step
in the generated products/<name>/README.md.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

_PKG_DIR = Path(__file__).resolve().parent.parent          # this file lives in tools/
_DOCTRINE_DEFAULT = _PKG_DIR / "products" / "pvs" / "prompts" / "system_prompt.md"

# Directories that never carry product signal and would slow / skew detection.
_SKIP_DIRS = {
    ".git", "node_modules", "build", "target", "dist", ".gradle", ".idea",
    ".vscode", "__pycache__", "vendor", "out", ".next", "coverage", "tmp",
}
_LANG_BY_EXT = {
    ".groovy": "Groovy", ".java": "Java", ".kt": "Kotlin", ".scala": "Scala",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
    ".py": "Python", ".go": "Go", ".rb": "Ruby", ".rs": "Rust", ".php": "PHP",
    ".cs": "C#", ".sql": "SQL",
}


# ─────────────────────────────── detection ────────────────────────────────────

def _walk_bounded(root: Path, max_files: int = 40000):
    """Yield files under root, skipping heavy/noise dirs, capped for speed."""
    seen = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            yield Path(dirpath) / fn
            seen += 1
            if seen >= max_files:
                return


def _read_head(path: Path, lines: int = 40) -> str:
    try:
        out = []
        for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if ln.strip():
                out.append(ln.rstrip())
            if len(out) >= lines:
                break
        return "\n".join(out)
    except Exception:
        return ""


def detect_repo(repo_path: str) -> dict:
    """Deterministically infer stack, build/test commands, frameworks, role."""
    p = Path(repo_path).expanduser().resolve()
    facts = {
        "path": str(p), "name": p.name, "role": "backend", "languages": [],
        "build_tool": None, "test_command": None, "frameworks": [],
        "top_dirs": [], "readme": "", "external_service_hints": [],
    }
    if not p.is_dir():
        facts["error"] = f"not a directory: {p}"
        return facts

    names = {c.name for c in p.iterdir()} if p.is_dir() else set()

    # build tool + test command (root marker files)
    if "build.gradle" in names or "build.gradle.kts" in names or "settings.gradle" in names:
        facts["build_tool"] = "gradle"
        facts["test_command"] = "./gradlew test"
    elif "pom.xml" in names:
        facts["build_tool"] = "maven"
        facts["test_command"] = "mvn -q test"
    elif "package.json" in names:
        facts["build_tool"] = "npm"
        facts["test_command"] = "npm test"
    elif "pyproject.toml" in names or "setup.py" in names:
        facts["build_tool"] = "python"
        facts["test_command"] = "pytest"
    elif "go.mod" in names:
        facts["build_tool"] = "go"
        facts["test_command"] = "go test ./..."
    elif "Cargo.toml" in names:
        facts["build_tool"] = "cargo"
        facts["test_command"] = "cargo test"

    # frameworks + role
    if (p / "grails-app").is_dir():
        facts["frameworks"].append("Grails")
    if "angular.json" in names:
        facts["frameworks"].append("Angular")
        facts["role"] = "frontend"
        facts["test_command"] = "npm test"
    if "manage.py" in names:
        facts["frameworks"].append("Django")
    pkg = p / "package.json"
    if pkg.is_file():
        txt = _read_head(pkg, 200).lower()
        if "@angular" in txt:
            facts["role"] = "frontend"
            if "Angular" not in facts["frameworks"]:
                facts["frameworks"].append("Angular")
        elif '"react"' in txt:
            facts["role"] = "frontend"; facts["frameworks"].append("React")
        elif '"vue"' in txt:
            facts["role"] = "frontend"; facts["frameworks"].append("Vue")

    # language histogram (bounded)
    exts = Counter()
    for f in _walk_bounded(p):
        e = f.suffix.lower()
        if e in _LANG_BY_EXT:
            exts[_LANG_BY_EXT[e]] += 1
    facts["languages"] = [lang for lang, _ in exts.most_common(4)]

    # top-level source dirs (architecture hint)
    facts["top_dirs"] = sorted(
        d.name for d in p.iterdir()
        if d.is_dir() and d.name not in _SKIP_DIRS and not d.name.startswith(".")
    )[:20]

    # README summary
    for cand in ("README.md", "README.rst", "README.txt", "README"):
        if (p / cand).is_file():
            facts["readme"] = _read_head(p / cand, 30)
            break

    # crude external-service hints (for the ownership-boundary section)
    for marker, label in (("application.groovy", "config datasources / external URLs"),
                          ("application.yml", "config datasources / external URLs")):
        for sub in ("grails-app/conf", "src/main/resources", "conf"):
            if (p / sub / marker).is_file():
                facts["external_service_hints"].append(f"{sub}/{marker}")
    return facts


# ─────────────────────────────── rendering ────────────────────────────────────

def extract_doctrine(doctrine_path: Path) -> str:
    """Return the product-AGNOSTIC doctrine (from '## Prime directive' onward,
    including the exit contract verbatim), dropping the PVS title block."""
    text = doctrine_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    start = 0
    for i, ln in enumerate(lines):
        if ln.startswith("## Prime directive"):
            start = i
            break
    return "\n".join(lines[start:]).strip()


def render_product_context(name: str, repos: list, jira: str | None) -> str:
    disp = name.upper()
    langs = sorted({l for r in repos for l in r.get("languages", [])})
    fw = sorted({f for r in repos for f in r.get("frameworks", [])})
    lines = [
        f"# {disp} Bug Resolver — product context",
        "",
        "> GENERATED by bootstrap_product.py. Review and correct before first live run.",
        f"> Generated {_dt.date.today().isoformat()}. This block defines the product;",
        "> where the doctrine below cites PVS/pvsignal, treat those as illustrative examples —",
        f"> **this product is {disp}.**",
        "",
        "## What you are debugging",
        f"- **Product:** {disp}",
        f"- **Languages:** {', '.join(langs) or 'unknown — fill in'}",
        f"- **Frameworks:** {', '.join(fw) or 'unknown — fill in'}",
        f"- **Jira project:** {jira or 'TODO — set the project key'}",
        "",
        "## Repositories",
    ]
    for r in repos:
        if r.get("error"):
            lines.append(f"- ⚠️ {r['path']}: {r['error']}")
            continue
        lines.append(
            f"- **{r['name']}** ({r['role']}) — `{r['path']}`\n"
            f"    - build: `{r.get('build_tool') or '?'}`  ·  tests: `{r.get('test_command') or '?'}`"
            f"  ·  langs: {', '.join(r.get('languages', [])) or '?'}"
            f"{('  ·  frameworks: ' + ', '.join(r['frameworks'])) if r.get('frameworks') else ''}"
        )
        if r.get("top_dirs"):
            lines.append(f"    - top-level: {', '.join(r['top_dirs'])}")
    lines += [
        "",
        "## How to build & prove a fix",
        "Run the repo's own tests to prove a fix compiles and the failure is gone:",
    ]
    for r in repos:
        if r.get("test_command"):
            lines.append(f"- `{r['name']}`: `{r['test_command']}`  (from `{r['path']}`)")
    lines += [
        "",
        "TODO(reviewer): add the real compile/test invocation, any required flags,",
        "and known pre-existing test breakages the agent should treat as not-its-fault.",
        "",
        "## Ownership boundary — not every bug is this product's to fix",
        "A symptom here may originate in an EXTERNAL service/team. Do not patch this",
        "product to paper over an origin you don't own — report it as external instead.",
    ]
    hints = sorted({h for r in repos for h in r.get("external_service_hints", [])})
    if hints:
        lines.append(f"- external integrations are configured in: {', '.join(hints)} — inspect these for owned-vs-external boundaries.")
    lines += ["", "TODO(reviewer): list this product's external dependencies / sister systems."]
    if any(r.get("readme") for r in repos):
        lines += ["", "## From the repo README(s)"]
        for r in repos:
            if r.get("readme"):
                lines.append(f"\n### {r['name']}\n```\n{r['readme']}\n```")
    return "\n".join(lines) + "\n"


def render_seed_kb(name: str) -> str:
    disp = name.upper()
    return f"""# Seeded {disp} knowledge (reference — verify against current code)

> Seed knowledge base for {disp}, in the same format the engine's KB-learning
> loop appends to. Start light; the agent grows this as it resolves tickets.
> Each entry: a reusable symptom → origin pattern. One `## ` heading per entry.

## (example) External-service symptoms are not always this product's bug
**Symptom:** a value shown in the UI is wrong / missing.
**Check first:** is the value produced by an external service or a sister product?
**Origin:** if so, the fix is owned by that team — report as external_dependency.

<!-- Add real, verified {disp} patterns here, or let the agent learn them. -->
"""


def render_profile_yaml(name: str, repos: list, jira: str | None) -> str:
    def q(s):  # minimal YAML string quoting
        return '"' + str(s).replace('"', '\\"') + '"'
    out = [
        f"# Product profile for {name} — consumed by the engine's (future) --product selector.",
        f"name: {name}",
        f"jira_project: {jira or 'TODO'}",
        "repos:",
    ]
    for r in repos:
        out += [
            f"  - name: {r.get('name')}",
            f"    path: {q(r.get('path'))}",
            f"    role: {r.get('role')}",
            f"    build_tool: {r.get('build_tool')}",
            f"    test_command: {q(r.get('test_command') or '')}",
            f"    languages: [{', '.join(r.get('languages', []))}]",
        ]
    out += [
        "system_prompt: system_prompt.md",
        "seed_kb: origin_patterns.md",
        "# route_a: fill in an ~/.pvsignal/envs.yml-style entry to enable env grounding.",
    ]
    return "\n".join(out) + "\n"


def render_readme(name: str, out_dir: Path) -> str:
    disp = name.upper()
    return f"""# {disp} product profile

Generated by `bootstrap_product.py` — a **draft** profile for running the Bug
Factory engine against {disp}. Nothing here has touched the PVS pipeline.

## Files
- `system_prompt.md` — product context (generated) + the reused, product-agnostic
  debugging doctrine incl. the exact exit contract the harness parses.
- `product_context.md` — just the generated product-specific header (edit this).
- `origin_patterns.md` — seed knowledge base; the agent grows it as it learns.
- `profile.yml` — detected config (repos, build/test, jira project).

## Before the first run (human review — do not skip)
1. Read `product_context.md` and fix every `TODO(reviewer)`.
2. Confirm the build/test commands actually compile + run tests in each repo.
3. (Optional) add real seed patterns to `origin_patterns.md`.
4. (Optional, for Route A / env grounding) add an env entry in
   `~/.pvsignal/envs.yml` for this product's DB / logs.

## To actually RUN this profile (one small, backward-compatible engine change)
The engine currently hardcodes the PVS prompt/KB paths. Add a `--product`
selector that defaults to `pvs`, so omitting it keeps today's behavior byte-for-byte:
- `agent_runner._build_system_prompt` → load `products/<product>/system_prompt.md`
  and `products/<product>/origin_patterns.md` when a product is selected.
- `config.py` → repos + jira project from `products/<product>/profile.yml`.

**Regression check before trusting it:** run one known PVS ticket in dry-run
BEFORE and AFTER adding the selector and diff the verdict/decision/routing —
they must be identical (proves PVS is unaffected).

Route B (code-only) needs only the repos + this prompt; Route A adds the env entry.
"""


# ─────────────────────────── optional LLM enrichment ──────────────────────────

def deep_enrich(name: str, repos: list, out_dir: Path) -> bool:
    """Opt-in: one headless `claude` pass mines the repo for a richer product
    context + seed KB. Best-effort; returns True if it wrote enrichment."""
    claude = os.environ.get("CLAUDE_CLI", "claude")
    add_dirs = []
    for r in repos:
        if not r.get("error"):
            add_dirs += ["--add-dir", r["path"]]
    if not add_dirs:
        return False
    prompt = (
        f"You are profiling the software product '{name}' for an autonomous bug-fixing agent. "
        f"Explore the provided repo(s). Output TWO fenced markdown blocks:\n"
        f"(1) a PRODUCT CONTEXT section — stack, architecture (main modules & what they do), "
        f"build & test commands, code conventions, and the product's EXTERNAL dependencies / "
        f"sister systems (ownership boundaries).\n"
        f"(2) a SEED KNOWLEDGE BASE — 5-15 concrete, verifiable 'symptom -> likely origin' "
        f"patterns a debugger should know, one '## ' heading each.\n"
        f"Be specific and grounded in the actual code. Do not invent."
    )
    try:
        r = subprocess.run(
            [claude, "-p", prompt, "--model", os.environ.get("CLAUDE_MODEL", "opus"),
             "--output-format", "text", "--permission-mode", "bypassPermissions", *add_dirs],
            capture_output=True, text=True, timeout=1800,
        )
    except Exception as e:  # noqa: BLE001
        print(f"  [deep] skipped — claude invocation failed: {e}")
        return False
    if r.returncode != 0 or not (r.stdout or "").strip():
        print(f"  [deep] skipped — no output (rc={r.returncode})")
        return False
    (out_dir / "deep_profile.md").write_text(
        f"# {name.upper()} — LLM-mined profile (review before merging into the .md files)\n\n"
        + r.stdout, encoding="utf-8")
    print(f"  [deep] wrote {out_dir / 'deep_profile.md'} — review and fold into "
          f"product_context.md / origin_patterns.md")
    return True


# ──────────────────────────────────── main ────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description="Bootstrap a new product profile for the Bug Factory engine (write-only; "
                    "does not touch the running PVS pipeline).")
    ap.add_argument("--name", required=True, help="product short name, e.g. pvr")
    ap.add_argument("--repo", action="append", required=True, metavar="PATH",
                    help="repo path (repeatable: backend, then frontend)")
    ap.add_argument("--jira-project", default=None, help="Jira project key, e.g. PVR")
    ap.add_argument("--out", default=None, help="output dir (default: products/<name>/)")
    ap.add_argument("--doctrine", default=str(_DOCTRINE_DEFAULT),
                    help="path to the product-agnostic doctrine source")
    ap.add_argument("--deep", action="store_true",
                    help="also run a one-time headless `claude` pass to enrich the profile")
    ap.add_argument("--dry-run", action="store_true", help="print what would be written; write nothing")
    args = ap.parse_args()

    doctrine_path = Path(args.doctrine).expanduser()
    if not doctrine_path.is_file():
        print(f"ERROR: doctrine not found: {doctrine_path}", file=sys.stderr)
        sys.exit(2)

    print(f"Profiling {len(args.repo)} repo(s) for product '{args.name}' …")
    repos = [detect_repo(r) for r in args.repo]
    for r in repos:
        tag = f"ERROR: {r['error']}" if r.get("error") else \
            f"{r['role']}, {r.get('build_tool')}, langs={r.get('languages')}, fw={r.get('frameworks')}"
        print(f"  - {r['path']}: {tag}")

    out_dir = Path(args.out).expanduser() if args.out else (_PKG_DIR / "products" / args.name)

    product_context = render_product_context(args.name, repos, args.jira_project)
    doctrine = extract_doctrine(doctrine_path)
    system_prompt = (
        product_context
        + "\n\n---\n# Core debugging doctrine (product-agnostic; reused verbatim)\n\n"
        + doctrine + "\n"
    )
    files = {
        "product_context.md": product_context,
        "prompts/system_prompt.md": system_prompt,
        f"knowledge/{args.name}_origin_patterns.md": render_seed_kb(args.name),
        "profile.yml": render_profile_yaml(args.name, repos, args.jira_project),
        "README.md": render_readme(args.name, out_dir),
    }

    if args.dry_run:
        print(f"\n[dry-run] would create {out_dir}/ with:")
        for fn, body in files.items():
            print(f"  - {fn}  ({len(body)} bytes)")
        print("[dry-run] no files written.")
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    for fn, body in files.items():
        (out_dir / fn).parent.mkdir(parents=True, exist_ok=True)
        (out_dir / fn).write_text(body, encoding="utf-8")
    print(f"\nWrote profile → {out_dir}/")
    for fn in files:
        print(f"  - {fn}")

    if args.deep:
        print("Running optional --deep enrichment (headless claude) …")
        deep_enrich(args.name, repos, out_dir)

    print("\nNext: review the TODO(reviewer) items in product_context.md, then see README.md "
          "for the one backward-compatible engine change needed to run this profile.")


if __name__ == "__main__":
    main()
