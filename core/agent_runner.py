"""
The coherent-loop engine.

Runs ONE `claude` agentic session per ticket (headless, reusing the Claude Code
license — no API credits, same mechanism AIBF uses). Unlike AIBF, this is a single
continuous investigation with tools across both repos, not 15 one-shot calls. The
agent investigates, fixes in the working tree, verifies, and emits the exit JSON;
this module extracts and returns that JSON for the gates.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from pvs_bug_factory.core.product import cfg as config   # per-request product in the web UI

logger = logging.getLogger("pvs_bug_factory.agent")

# Markers that mean the session died on a TRANSIENT API/network fault mid-flight —
# the model was reachable and working, the pipe just dropped. These are safe to
# retry; a real timeout or a clean "no verdict" exit is NOT (retrying wastes the
# whole budget again for the same result), so those are handled separately.
_TRANSIENT_MARKERS = (
    "connection lost mid-response",
    "connection lost",
    "connection error",
    "connection reset",
    "econnreset",
    "etimedout",
    "socket hang up",
    "api error",
    "overloaded",
    "rate limit",
    "too many requests",
    "internal server error",
    "bad gateway",
    "service unavailable",
    "gateway timeout",
    " 429",
    " 500",
    " 502",
    " 503",
    " 504",
    " 529",
)


def _looks_transient(stderr: str, final_text: str) -> bool:
    """True when a failed run's tail looks like a transient API/network drop
    (retryable) rather than a genuine timeout or a clean no-verdict finish."""
    blob = f"{stderr or ''}\n{(final_text or '')[-1500:]}".lower()
    return any(m in blob for m in _TRANSIENT_MARKERS)

_PKG = Path(__file__).resolve().parent.parent
# Product-specific files live in products/<id>/ (prompts/, knowledge/, skills/). A product without
# its own ticket-chat prompt falls back to PV Signal's.
_PVS_PROMPTS = _PKG / "products" / "pvs" / "prompts"
_NG_SKILLS = _PKG / "products" / "pvs" / "skills"   # bundled ng-code / ng-pr-review (pvs-ng)


def _prompt_path(name: str) -> Path:
    own = Path(config.PROMPT_FILE).parent / name
    return own if own.is_file() else _PVS_PROMPTS / name


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(Path(__file__).resolve().parent.parent))
    except ValueError:
        return str(p)


@dataclass
class AgentRunResult:
    ticket: str
    parsed: dict | None                 # the exit JSON, or None if not found
    raw_text: str = ""                  # final assistant text (for the reviewer)
    usage: dict = field(default_factory=dict)
    error: str | None = None
    required_claims: list = field(default_factory=list)   # human comments the exit must answer


def _nearest_branch_kb(kb_dir: Path, stem: str, base_branch: str):
    """`<stem>_release_<v>.md` with the highest v <= the base's version, else the lowest v
    (products with config.KB_BRANCH_NEAREST, e.g. PVR: release_7.6_sprint_18 → _release_7.6,
    release_7.1.3.2 → _release_7.1.3, release_7.1.1.5 → the lowest file)."""
    m = re.match(r"release_(\d+(?:\.\d+)*)", base_branch or "")
    if not m:
        return None
    ver = lambda s: tuple(int(x) for x in s.split("."))  # noqa: E731
    want = ver(m.group(1))
    files = []
    for f in kb_dir.glob(f"{stem}_release_*.md"):
        fm = re.fullmatch(re.escape(stem) + r"_release_(\d+(?:\.\d+)*)\.md", f.name)
        if fm:
            files.append((ver(fm.group(1)), f))
    if not files:
        return None
    files.sort()
    below = [f for v, f in files if v <= want]
    return below[-1] if below else files[0][1]


def _build_system_prompt(base_branch: str = "", core_prompt: str = "") -> str:
    """Assemble the system prompt: core doctrine + seeded PVS origin knowledge +
    patterns LEARNED by prior runs (the institutional-learning loop).

    KB is branch-aware: a run against base `release_7.5` loads
    `products/pvs/knowledge/pvs_origin_patterns_release_7.5.md` if present, else the default
    (7.1.3-verified) seed — so each release keeps citations that match its code."""
    # The active product's prompt and knowledge (config defaults = PV Signal; core/product.py).
    core = (_prompt_path(core_prompt) if core_prompt else Path(config.PROMPT_FILE)).read_text(encoding="utf-8")
    kb_dir = Path(config.KB_DIR)
    kb_file = kb_dir / f"{config.KB_SEED_PREFIX}.md"
    if base_branch:
        cand = kb_dir / f"{config.KB_SEED_PREFIX}_{base_branch.replace('/', '_')}.md"
        if not cand.is_file() and config.KB_BRANCH_NEAREST:
            cand = _nearest_branch_kb(kb_dir, config.KB_SEED_PREFIX, base_branch) or cand
        if cand.is_file():
            kb_file = cand
            logger.info("using branch-specific KB: %s", cand.name)
    kb = kb_file.read_text(encoding="utf-8") if kb_file.is_file() else ""
    # A branch KB that declares `<!-- extends: <file> -->` on its first line is ADDED to that
    # base KB instead of replacing it (7.6 adds multi-tenant patterns to the default set).
    m = re.match(r"\s*<!--\s*extends:\s*([\w.\-]+)\s*-->", kb)
    if m and (kb_dir / m.group(1)).is_file():
        kb = (kb_dir / m.group(1)).read_text(encoding="utf-8") + "\n\n---\n\n" + kb[m.end():].lstrip()
    out = core
    if kb:
        out += f"\n\n---\n# Seeded {config.PRODUCT_SHORT} knowledge (reference, verify against current code)\n\n{kb}"
    # Intended product behaviour (BQA functional KB): the cross-module business rules, the same
    # for every ticket. The ticket's own module slice goes in the task prompt (run_agent).
    from pvs_bug_factory.products.pvs import functional_kb
    rules = functional_kb.rules_block() if config.FUNCTIONAL_KB else ""
    if rules:
        out += "\n\n---\n" + rules
    learned = kb_dir / config.KB_LEARNED_FILE
    if learned.is_file():
        lt = learned.read_text(encoding="utf-8").strip()
        if lt:
            # Cap the learned KB injected into every prompt: it grows by one entry
            # per run and would otherwise bloat context (and once broke the CLI arg
            # limit). Keep the most-recent whole entries within ~40KB; full history
            # stays on disk. Entries begin with a line "## ".
            CAP = 40000
            if len(lt) > CAP:
                parts = lt.split("\n## ")
                head, kept, size = parts[0], [], 0
                for e in reversed(parts[1:]):
                    if size + len(e) + 4 > CAP:
                        break
                    kept.append(e); size += len(e) + 4
                lt = head + "".join("\n## " + e for e in reversed(kept)) + \
                    f"\n\n_(older learned patterns trimmed to fit; full set in {_rel(learned)})_"
            out += ("\n\n---\n# Learned patterns — from PRIOR runs (agent-authored; "
                    "strong leads, still verify against current code)\n\n" + lt)
    return out


_PVS_DIR = _PKG / "products" / "pvs"


def _incident_block(ticket: dict) -> str:
    """Server errors around the incident anchor (operator / rejection / HAR time) and the reported time."""
    from pvs_bug_factory.products.pvs.environments import brief
    return brief.incident_blocks(ticket)


def _mt_checklist() -> str:
    """The 7.6 multi-tenant checklist (names PV Signal classes), when the product uses it."""
    return (_PVS_DIR / "prompts" / "mt_checklist.md").read_text(encoding="utf-8") if config.MT_CHECKLIST else ""


def _is_multitenant(ticket: dict, base_branch: str) -> bool:
    """7.6+ base, or the ticket's env is marked is_mt in envs.yml."""
    try:
        from pvs_bug_factory.products.pvs.environments import brief
        return brief.is_multitenant(ticket, base_branch)
    except Exception:  # noqa: BLE001
        return False


def route_a_block(env_field: str, created: str = "", incident: str = "", incident_source: str = "") -> str:
    """How to gather live evidence from the ticket's environment (Route A)."""
    from pvs_bug_factory.products.pvs.environments import brief
    return brief.route_a_block(env_field, created, incident, incident_source)

def _release_at_least(base: str, floor: tuple) -> bool:
    import re as _re
    m = _re.match(r"release_(\d+)\.(\d+)", base or "")
    return bool(m) and (int(m.group(1)), int(m.group(2))) >= floor


def _build_task_prompt(ticket: dict, env_tools_available: bool = False,
                       context_block: str = "", resume_block: str = "",
                       multitenant: bool = False) -> str:
    """The per-ticket user turn — the ticket, and the marching order."""
    env_field = ticket.get("environment", "") or "(none given)"
    route_a = (route_a_block(env_field, ticket.get("created") or "", ticket.get("incident_at") or "",
                             ticket.get("incident_source") or "") if env_tools_available else "")
    return (
        f"Resolve this {config.PRODUCT_SHORT} bug end to end, following your instructions exactly.\n\n"
        f"Ticket: {ticket.get('key')}\n"
        f"Summary: {ticket.get('summary', '')}\n"
        f"Priority: {ticket.get('priority', '')}\n"
        f"Environment: {env_field}\n"
        f"Reported: {ticket.get('created') or '(unknown)'}\n"
        f"{route_a}{_mt_checklist() if multitenant else ''}\n"
        f"Description:\n{ticket.get('description', '')}\n\n"
        f"{resume_block}\n"
        f"{context_block}\n"
        f"Backend repo ({config.BACKEND_KEY}): {config.PVSIGNAL_PATH}\n"
        + (f"Frontend repo ({config.FRONTEND_KEY}): {config.PVSNG_PATH}\n"
           f"If your fix changes {config.FRONTEND_KEY}, write it to the team's Angular standards so its review finds "
           f"nothing: read {_NG_SKILLS}/ng-pr-review/references/project-rules.md (wins; {config.FRONTEND_KEY} rules), "
           f"{_NG_SKILLS}/ng-pr-review/references/angular-rules.md and "
           f"{_NG_SKILLS}/ng-code/references/angular-writing.md before editing, and for the spec follow "
           f"the positive/negative scenario list in {_NG_SKILLS}/ng-code/references/verify-before-merge.md "
           f"(every branch the fix adds gets a case). Strings from the locale files, data-id on new "
           f"interactive elements, no invented SDK APIs, subscriptions cleaned up.\n"
           if config.FRONTEND_ENABLED else "")
        + "".join(f"Plugin repo ({r['key']}): {r['path']} — in scope & fixable; if the origin is "
                  f"here ({r['label']}), fix it there.\n"
                  for r in getattr(config, "PLUGIN_REPOS", []))
        + "\n"
        f"Investigate (Route A if available above, else Route B), fix at the origin, "
        f"prove it, and finish with exactly one ```json exit block. Do NOT open a PR "
        f"or push — the harness gates your result and decides."
    )


def _loads_lenient(blob: str):
    """json.loads, tolerant of the single most common LLM slip: a trailing comma
    before a closing } or ]. Strict parse is tried FIRST, so valid payloads are
    never altered; the repair runs only on failure. Raises the ORIGINAL error if
    even the repaired text won't parse. (A whole proven fix was once discarded over
    one trailing comma — see PVS-103619.)"""
    s = blob.strip()
    try:
        return json.loads(s)
    except json.JSONDecodeError as first:
        repaired = re.sub(r",(\s*[}\]])", r"\1", s)
        if repaired != s:
            try:
                return json.loads(repaired)
            except json.JSONDecodeError:
                pass
        raise first


def _extract_exit_json(text: str) -> dict | None:
    """Pull the LAST ```json ... ``` block out of the agent's final message.

    The agent may emit intermediate blocks while reasoning; the contract is the
    final one. Falls back to a bare-brace scan if no fence is present. Parsing is
    lenient about a trailing comma (the most common malformed-JSON failure).
    """
    if not text:
        return None
    marker = "```json"
    idx = text.rfind(marker)
    if idx != -1:
        start = idx + len(marker)
        end = text.find("```", start)
        blob = text[start:end] if end != -1 else text[start:]
        try:
            return _loads_lenient(blob)
        except json.JSONDecodeError:
            pass
    # Fallback: last balanced {...} that parses (also trailing-comma tolerant).
    depth, begin = 0, None
    candidate = None
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                begin = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and begin is not None:
                try:
                    candidate = _loads_lenient(text[begin:i + 1])
                except json.JSONDecodeError:
                    pass
    return candidate


def _parse_stream(path: Path) -> tuple:
    """Parse a stream-json (JSONL) transcript. Returns (final_text, usage).

    Prefers the terminal `result` event; if the run was killed before it (timeout),
    salvages the concatenated assistant text so we still see what it did and can
    recover a partial exit JSON.
    """
    final_text, usage, assistant_texts = "", {}, []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            etype = ev.get("type")
            if etype == "assistant":
                for block in ev.get("message", {}).get("content", []) or []:
                    if block.get("type") == "text":
                        assistant_texts.append(block.get("text", ""))
            elif etype == "result":
                final_text = ev.get("result") or final_text
                usage = ev.get("usage", {}) or usage
                if "total_cost_usd" in ev:
                    usage["total_cost_usd"] = ev["total_cost_usd"]
    except FileNotFoundError:
        pass
    if not final_text and assistant_texts:
        final_text = "\n".join(assistant_texts)   # salvage on timeout
    return final_text, usage


_HUMAN_RCA_LABELS = ("**RCA (human-authored):**", "**Corrective Action (human-authored):**",
                     "**Preventive Actions (human-authored):**")

_EXISTING_RCA_CHECK = """

---
# EXISTING-RCA CHECK (this session only — overrides the investigation steps above)

This ticket already carries a human-written RCA, Corrective Action and Preventive Actions (in the
ticket context, "Human-authored fields"). Your ONLY job: decide whether they answer THIS ticket.

- Read the ticket (summary, description, comments, attachments list) and the three fields.
- Spot-check the code they name (Read/Grep, a few files at most) so you know the classes/methods exist
  and the described cause can produce the reported symptom. Do NOT edit files, build, run tests,
  connect to any environment or database.
- "sufficient" = the RCA explains the reported symptom (every main complaint), the Corrective Action
  addresses that cause, nothing later on the ticket (a rejection, a new symptom, a comment that
  disputes it) contradicts it, and the code you checked agrees.
- Anything else (vague, generic, contradicted, a different symptom, a rejected fix) = "insufficient".
  When unsure, say "insufficient": a deeper run follows; a wrong "sufficient" stops it.

Finish with the normal exit JSON plus two keys:
  "existing_rca": "sufficient" | "insufficient",
  "existing_rca_reason": "one or two sentences: why",
with route_used "B_code_only", fix.files_changed [], recommendation "RCA_ONLY", and root_cause /
jira_fields summarising the human RCA in your words (cite file:line you verified). Keep it short.
"""

_EVIDENCE_AGENT = {
    "evidence-collector": {
        "description": ("Reads the environment's server logs and runs read-only DB extraction (the "
                        "Bug Factory evidence CLI) and returns a SHORT digest. Use it for every log "
                        "search and SQL query on the environment."),
        "prompt": ("You collect evidence from one test environment for a bug investigation, using ONLY the "
                   "evidence CLI the caller names (python -m pvs_bug_factory.products.pvs.environments.evidence "
                   "...: logs / grep / oracle / threads). Run exactly what is asked; read-only SQL only "
                   "(SELECT / WITH), never DML/DDL, never print passwords or connection strings. "
                   "Return a digest under ~60 lines: for logs, each DISTINCT error/exception with "
                   "count, first and last timestamp, the message, and the first application stack "
                   "frames (com.rxlogix...) verbatim; for SQL, the query you ran and the rows (at most "
                   "20, say how many in total). Quote values exactly; never guess or summarise away "
                   "an error. If a command fails, give its exact error line. No opinions on the root cause."),
        "tools": ["Bash", "Read", "Grep", "Glob"],
    }
}

_EVIDENCE_DELEGATION = """

## Evidence collection — delegate it (cost rule for this product)
Run EVERY further server-log search and every DB query on the environment through the
`evidence-collector` subagent (Agent tool), not yourself: tell it the exact evidence-CLI command(s)
or what to look for (time window, class, SQL) and use its digest. Do the analysis, code reading,
RCA and fix yourself. Run the CLI directly only to re-check one exact line the digest quoted.
"""


def _sum_usage(a: dict, b: dict) -> dict:
    out = dict(a or {})
    for k, v in (b or {}).items():
        if isinstance(v, (int, float)) and isinstance(out.get(k, 0), (int, float)):
            out[k] = (out.get(k) or 0) + v
    return out


def _existing_rca_check(key: str, working_dir: str, task_prompt: str, run_env: dict):
    """Cheap first pass for a ticket that already has a human RCA/CA/PA. Returns
    (parsed exit JSON or None, usage, transcript path)."""
    core = Path(config.PROMPT_FILE).read_text(encoding="utf-8")   # doctrine + exit contract, no KB
    sp = Path(config.RUN_DIR) / f"sysprompt_{key}.rcacheck.txt"
    sp.write_text(core + _EXISTING_RCA_CHECK, encoding="utf-8")
    cmd = [config.CLAUDE_CLI, "-p", "--append-system-prompt-file", str(sp),
           "--model", config.MODEL_EXISTING_RCA, "--output-format", "stream-json", "--verbose",
           "--permission-mode", "bypassPermissions",
           "--disallowedTools", "Edit", "Write", "NotebookEdit", "Bash(git push:*)", "Bash(git commit:*)",
           "Bash(gh pr:*)", "Bash(gh api:*)"]
    if config.AGENT_ISOLATE_USER_CONTEXT:
        cmd += ["--setting-sources", "project,local"]
    tr = Path(config.RUN_DIR) / f"rcacheck_{key}.jsonl"
    try:
        with open(tr, "w", encoding="utf-8") as tf:
            subprocess.run(cmd, cwd=working_dir, input=task_prompt, stdout=tf, stderr=subprocess.PIPE,
                           text=True, env=run_env, timeout=min(1800, config.CLAUDE_TIMEOUT_SECONDS))
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.warning("[%s] existing-RCA check did not finish (%s); running the full analysis", key, e)
        return None, {}, tr
    final_text, usage = _parse_stream(tr)
    return _extract_exit_json(final_text), usage, tr


def run_agent(ticket: dict, working_dir: str, extra_dirs: list | None = None,
              env_tools_available: bool = False, resume_block: str = "",
              base_branch: str = "") -> AgentRunResult:
    """Run one coherent debugging session for a ticket.

    working_dir: primary repo (usually a pvsignal worktree so the user's tree is
                 never touched). extra_dirs: additional dirs in scope (pvs-ng).
    env_tools_available: whether Route A (env-evidence) MCP tools are wired.
    base_branch: selects the branch-specific KB (release_7.5 → its own patterns).
    """
    key = ticket.get("key", "UNKNOWN")
    system_prompt = _build_system_prompt(base_branch)
    # Gather the FULL ticket context (comments, human RCA/CA, prior PRs+reviews,
    # attachments) so the agent walks in fully briefed — never fail the run over it.
    required_claims: list = []
    try:
        from pvs_bug_factory.core import ticket_context
        attach_dir = str(Path(config.RUN_DIR) / f"attachments_{key}")
        context_block, required_claims = ticket_context.build_with_claims(key, attach_dir)
        if context_block:
            logger.info("[%s] gathered ticket context (%d chars, %d human comment(s) to answer)",
                        key, len(context_block), len(required_claims))
    except Exception as e:  # noqa: BLE001
        logger.warning("[%s] ticket context build failed: %s", key, e)
        context_block = ""
    # Let the agent invoke `python -m pvs_bug_factory.products.pvs.environments.evidence` from the
    # worktree by putting the package parent (~/projects) on PYTHONPATH.
    pkg_parent = str(Path(__file__).resolve().parent.parent.parent)
    run_env = dict(os.environ)
    run_env["PYTHONPATH"] = pkg_parent + (
        os.pathsep + run_env["PYTHONPATH"] if run_env.get("PYTHONPATH") else "")
    # The harness's own interpreter first on PATH, so an improvised `python3` in the
    # agent's shell still has pyyaml/oracledb (the system python3 silently loses Route A).
    run_env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + run_env.get("PATH", "")
    if config.AGENT_ISOLATE_USER_CONTEXT:
        # No operator auto-memory (see config.AGENT_ISOLATE_USER_CONTEXT).
        run_env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    # Tier 1: the ticket already has a human RCA + CA + PA → a cheaper model checks whether they
    # answer it. Sufficient = that is the result: no environment evidence, no deep run.
    if config.MODEL_EXISTING_RCA and all(lbl in (context_block or "") for lbl in _HUMAN_RCA_LABELS):
        logger.info("[%s] ticket has a human RCA, Corrective Action and Preventive Actions — "
                    "checking them first (%s)", key, config.MODEL_EXISTING_RCA)
        Path(config.RUN_DIR).mkdir(parents=True, exist_ok=True)
        chk_prompt = _build_task_prompt(ticket, False, context_block, resume_block)
        chk, chk_usage, chk_tr = _existing_rca_check(key, working_dir, chk_prompt, run_env)
        if chk and str(chk.get("existing_rca", "")).lower() == "sufficient":
            logger.info("[%s] existing RCA/CA/PA answer the ticket: %s — no environment evidence, "
                        "no deep run", key, (chk.get("existing_rca_reason") or "")[:200])
            transcript = Path(config.RUN_DIR) / f"transcript_{key}.jsonl"
            if transcript.is_file():   # keep the prior run's trail (resume) next to it
                transcript.replace(transcript.with_name(transcript.name + ".prev"))
            chk_tr.replace(transcript)
            (Path(config.RUN_DIR) / f"taskprompt_{key}.txt").write_text(chk_prompt, encoding="utf-8")
            (Path(config.RUN_DIR) / f"claims_{key}.json").write_text(json.dumps(required_claims),
                                                                      encoding="utf-8")
            return AgentRunResult(ticket=key, parsed=chk, raw_text=_parse_stream(transcript)[0],
                                  usage=chk_usage, required_claims=required_claims)
        logger.info("[%s] existing RCA/CA/PA not enough (%s) — full analysis with %s", key,
                    ((chk or {}).get("existing_rca_reason") or "no verdict")[:200], config.CLAUDE_MODEL)
        pre_usage = chk_usage
    else:
        pre_usage = {}
    # MANDATORY reported-time evidence: when the env is reachable, the HARNESS reads the
    # server log around the ticket's reported time and hands the agent every distinct
    # ERROR (with stack). Not left to the agent — recent-logs-only searching is how real
    # exceptions were missed and tickets were wrongly closed as "no trace"/"already fixed".
    # A HAR records exactly when the slow/failing request ran: unless the operator gave a time,
    # its capture start becomes the incident anchor for the server-log window.
    if not str(ticket.get("incident_source") or "").startswith("incident time given by the operator"):
        try:
            from pvs_bug_factory.core import evidence_files
            hs = evidence_files.har_started(key)
            if hs:
                import datetime as _dt
                ticket["incident_at"] = _dt.datetime.fromisoformat(hs).strftime("%Y-%m-%dT%H:%M:%S.000%z")
                ticket["incident_source"] = "start of the attached HAR capture"
                logger.info("[%s] log anchor: %s (HAR capture start)", key, ticket["incident_at"])
        except Exception as e:  # noqa: BLE001
            logger.warning("[%s] HAR start time not usable: %s", key, e)
    if env_tools_available:
        context_block = (context_block or "") + _incident_block(ticket)
    # What the product is MEANT to do in the ticket's module (BQA functional KB slice + screen maps).
    try:
        from pvs_bug_factory.products.pvs import functional_kb
        if config.FUNCTIONAL_KB:
            context_block = (context_block or "") + functional_kb.ticket_block(ticket, base_branch)
    except Exception as e:  # noqa: BLE001 - knowledge is a lead; never fail the run over it
        logger.warning("[%s] functional KB block failed: %s", key, e)
    mt = _is_multitenant(ticket, base_branch)
    if mt and config.MT_CHECKLIST:
        logger.info("[%s] multi-tenant release/env: adding the 7.6 tenant checklist", key)
    task_prompt = _build_task_prompt(ticket, env_tools_available, context_block, resume_block,
                                     multitenant=mt)
    if env_tools_available and config.MODEL_EVIDENCE:
        task_prompt += _EVIDENCE_DELEGATION

    # Saved for audit: the task prompt (with the ticket context) goes over stdin and is
    # otherwise invisible after the run; claims let the gate and the web UI re-check it.
    Path(config.RUN_DIR).mkdir(parents=True, exist_ok=True)
    (Path(config.RUN_DIR) / f"taskprompt_{key}.txt").write_text(task_prompt, encoding="utf-8")
    (Path(config.RUN_DIR) / f"claims_{key}.json").write_text(json.dumps(required_claims), encoding="utf-8")

    # The task prompt is piped via STDIN, NOT passed as an argv value: a single
    # command-line argument is capped at ~128KB (Linux MAX_ARG_STRLEN), and a large
    # ticket context (comments/prior-PRs) + the growing learned-KB blew past it,
    # aborting the whole run with "OSError: Argument list too long". `claude -p`
    # reads the prompt from stdin when no positional prompt is given.
    # System prompt goes via a FILE (--append-system-prompt-file), not an argv value:
    # it includes the KB + learned patterns and can exceed the ~128KB single-arg cap.
    sysprompt_path = str(Path(config.RUN_DIR) / f"sysprompt_{key}.txt")
    Path(config.RUN_DIR).mkdir(parents=True, exist_ok=True)
    Path(sysprompt_path).write_text(system_prompt, encoding="utf-8")

    cmd = [
        config.CLAUDE_CLI, "-p",
        "--append-system-prompt-file", sysprompt_path,
        "--model", config.CLAUDE_MODEL,
        "--output-format", "stream-json", "--verbose",
        # Autonomous run: the agent must edit files and run builds/tests itself.
        # Isolation comes from running against a throwaway worktree (see routes.py),
        # NOT from withholding permissions — so it can actually verify the fix.
        "--permission-mode", "bypassPermissions",
    ]
    if config.AGENT_ISOLATE_USER_CONTEXT:
        # Skip ~/.claude/settings.json (user plugins, hooks, output styles): only the repo's
        # own project/local settings apply. Login (OAuth) is unaffected.
        cmd += ["--setting-sources", "project,local"]
    if not config.OPEN_PRS:
        # Assessment-only mode: hard-deny any commit / push / PR the agent might attempt.
        cmd += ["--disallowedTools", "Bash(git push:*)", "Bash(git commit:*)",
                "Bash(gh pr:*)", "Bash(gh api:*)"]
    if env_tools_available and config.MODEL_EVIDENCE:
        agents = {k: dict(v, model=config.MODEL_EVIDENCE) for k, v in _EVIDENCE_AGENT.items()}
        ap = Path(config.RUN_DIR) / f"agents_{key}.json"
        ap.write_text(json.dumps(agents), encoding="utf-8")
        cmd += ["--agents", str(ap)]
        logger.info("[%s] logs / DB extraction → evidence-collector subagent (%s); RCA on %s",
                    key, config.MODEL_EVIDENCE, config.CLAUDE_MODEL)
    for d in (extra_dirs or []):
        cmd += ["--add-dir", d]
    evd = Path(config.RUN_DIR) / f"evidence_{key}"
    if evd.is_dir():
        cmd += ["--add-dir", str(evd)]   # logs / HAR / AWR the developer attached (summaries + raw logs)
    cmd += ["--add-dir", str(config.KB_DIR)]   # read access to the product KB (PVS: functional KB, screen maps)
    if config.NG_RULES_ENABLED and _NG_SKILLS.is_dir():
        cmd += ["--add-dir", str(_NG_SKILLS)]   # Angular rules for pvs-ng changes

    # Stream the transcript to a file live, so a timeout still leaves a full trail.
    transcript = Path(config.RUN_DIR) / f"transcript_{key}.jsonl"
    transcript.parent.mkdir(parents=True, exist_ok=True)

    # Preserve a prior VERDICT/edit-bearing transcript before we truncate it: if
    # this run fails without producing a verdict, we restore the good one so a later
    # `--resume` still has a trail to continue from. (A transient failure that
    # clobbered the prior transcript is exactly what broke a resume chain before.)
    prior_backup = None
    if transcript.is_file():
        try:
            _prev = transcript.read_text(encoding="utf-8", errors="ignore")
            if '"tool_use"' in _prev or "```json" in _prev:
                prior_backup = _prev
        except OSError:
            prior_backup = None

    # Retry the session on a TRANSIENT drop only. Any partial edits the failed
    # attempt already wrote stay in the worktree, so the retry effectively resumes
    # from them (it re-runs the same brief and reconciles against what's on disk)
    # rather than losing the work. Each attempt overwrites the transcript — fine,
    # a transient-failed attempt has no verdict worth keeping.
    attempts = max(1, config.CLAUDE_MAX_ATTEMPTS)
    final_text, usage, parsed, err = "", {}, None, None
    for attempt in range(1, attempts + 1):
        logger.info("[%s] launching coherent agent session (route %s, attempt %d/%d)",
                    key, "A+B" if env_tools_available else "B", attempt, attempts)
        timed_out, returncode, stderr = False, None, ""
        try:
            with open(transcript, "w", encoding="utf-8") as tf:
                proc = subprocess.run(
                    cmd, cwd=working_dir, input=task_prompt,
                    stdout=tf, stderr=subprocess.PIPE, text=True,
                    env=run_env, timeout=config.CLAUDE_TIMEOUT_SECONDS,
                )
            returncode, stderr = proc.returncode, proc.stderr or ""
        except subprocess.TimeoutExpired:
            timed_out = True
        except FileNotFoundError:
            return AgentRunResult(ticket=key, parsed=None,
                                  error=f"`{config.CLAUDE_CLI}` not found on PATH")

        final_text, usage = _parse_stream(transcript)
        parsed = _extract_exit_json(final_text)
        if parsed is not None:
            # Got a verdict — even a partial one emitted before a timeout counts.
            return AgentRunResult(ticket=key, parsed=parsed, raw_text=final_text,
                                  usage=_sum_usage(usage, pre_usage), required_claims=required_claims)

        if timed_out:
            # A real timeout already burned the whole budget — retrying just burns
            # it again for the same non-result. Fail out; use --resume to continue.
            err = (f"agent timed out after {config.CLAUDE_TIMEOUT_SECONDS}s with no exit "
                   f"JSON (transcript: {transcript})")
            break
        if returncode not in (0, None):
            err = f"claude exited {returncode}: {stderr[:300]} (transcript: {transcript})"
        else:
            err = f"no parseable exit JSON in agent output (transcript: {transcript})"

        # Retry ONLY a transient API/network drop, and only while attempts remain.
        if attempt < attempts and _looks_transient(stderr, final_text):
            logger.warning("[%s] transient failure on attempt %d/%d — retrying in %ds "
                           "(partial worktree edits kept): %s",
                           key, attempt, attempts, config.CLAUDE_RETRY_BACKOFF_SECONDS,
                           err[:160])
            time.sleep(config.CLAUDE_RETRY_BACKOFF_SECONDS)
            continue
        break

    # Run failed with no verdict: keep the failed trail as a .failed sidecar and
    # restore the prior good transcript so `--resume` still finds a usable one.
    if parsed is None and prior_backup:
        failed_sidecar = transcript.with_suffix(".failed.jsonl")
        try:
            failed_sidecar.write_text(transcript.read_text(encoding="utf-8", errors="ignore"),
                                      encoding="utf-8")
            transcript.write_text(prior_backup, encoding="utf-8")
            logger.warning("[%s] run failed with no verdict — restored prior transcript so "
                           "--resume stays usable (failed trail: %s)", key, failed_sidecar)
        except OSError:
            pass

    return AgentRunResult(ticket=key, parsed=parsed, raw_text=final_text, usage=_sum_usage(usage, pre_usage),
                          error=err, required_claims=required_claims)
