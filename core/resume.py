"""
Resume support — continue a ticket from its prior run instead of restarting.

On a `--resume` re-run we read the ticket's existing transcript, re-apply the edits
the prior agent made into the fresh worktree (best-effort; failures are flagged for
the agent to redo), and build a "resume brief" (prior RCA, verdict, which edits were
re-applied, and where it left off) that gets injected into the prompt. The agent then
verifies the applied changes and finishes what's incomplete (e.g. failing tests)
rather than re-deriving everything.

Must be called BEFORE agent_runner truncates the transcript for the new run.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from pvs_bug_factory import config

logger = logging.getLogger("pvs_bug_factory.resume")

def _repos() -> tuple:
    """Worktree folder names under the run's workroot (routes.resolve_ticket: the product's repo keys).
    Read at call time: the run activates its product after this module is imported."""
    return tuple(dict.fromkeys([config.BACKEND_KEY, "pvsignal", "pvs-ng"]
                               + ([config.FRONTEND_KEY] if config.FRONTEND_ENABLED and config.FRONTEND_KEY else [])
                               + [s["repo"] for s in getattr(config, "PLUGIN_REPOS", [])]))


def load_prior(ticket_key: str) -> dict | None:
    """Parse the ticket's current transcript into {exit_json, ops, last_text}.
    Returns None if there's no usable prior run."""
    T = Path(config.RUN_DIR) / f"transcript_{ticket_key}.jsonl"
    if not T.is_file():
        return None
    res, ops, last = None, [], ""
    for ln in T.read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            res = ev.get("result")
        if ev.get("type") == "assistant":
            for b in ev.get("message", {}).get("content", []) or []:
                if b.get("type") == "tool_use" and b.get("name") in ("Edit", "Write", "MultiEdit"):
                    ops.append((b["name"], b["input"]))
                if b.get("type") == "text" and b.get("text", "").strip():
                    last = b["text"]
    exit_json = None
    if res and "```json" in res:
        m = res.rfind("```json")
        try:
            exit_json = json.loads(res[m + 7:res.find("```", m + 7)])
        except json.JSONDecodeError:
            exit_json = None
    if not ops and not exit_json:
        return None
    return {"exit_json": exit_json, "ops": ops, "last_text": last}


def _relpath(fp: str):
    for repo in _repos():
        key = f"/{repo}/"
        if key in fp:
            return repo, fp.split(key, 1)[1]
    return None, None


def apply_prior_edits(ops: list, work_root: str) -> list:
    """Re-apply prior Edit/Write/MultiEdit ops into the worktrees under work_root.
    Returns [(status, 'repo/path')] where status is ok|nomatch|miss|err."""
    applied = []
    for name, inp in ops:
        repo, rel = _relpath(inp.get("file_path", ""))
        if not repo:
            continue
        f = Path(work_root) / repo / rel
        try:
            if name == "Write":
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(inp["content"], encoding="utf-8")
                applied.append(("ok", f"{repo}/{rel}")); continue
            if not f.exists():
                applied.append(("miss", f"{repo}/{rel}")); continue
            edits = inp["edits"] if name == "MultiEdit" else [
                {"old_string": inp["old_string"], "new_string": inp["new_string"]}]
            text = f.read_text(encoding="utf-8")
            ok = True
            for e in edits:
                if e["old_string"] not in text:
                    ok = False; break
                text = text.replace(e["old_string"], e["new_string"], 1)
            if ok:
                f.write_text(text, encoding="utf-8"); applied.append(("ok", f"{repo}/{rel}"))
            else:
                applied.append(("nomatch", f"{repo}/{rel}"))
        except Exception as ex:  # noqa: BLE001
            applied.append(("err", f"{repo}/{rel}: {ex}"))
    return applied


def brief(prior: dict, applied: list) -> str:
    """The RESUME block injected into the prompt."""
    ej = prior.get("exit_json") or {}
    rc = ej.get("root_cause", {}) or {}
    parts = ["# RESUME — a PREVIOUS run already worked this ticket. CONTINUE it; do NOT restart from scratch."]
    if rc.get("why_chain"):
        parts.append("\nPrior RCA (verify, don't blindly trust):")
        for w in rc["why_chain"]:
            parts.append(f"  - {w}")
    if ej.get("verdict"):
        parts.append(f"\nPrior verdict: {ej.get('verdict')} (conf {ej.get('confidence')}); "
                     f"verification: {ej.get('verification')}")
    ok = sorted({m for s, m in applied if s == "ok"})
    bad = [f"{m} ({s})" for s, m in applied if s != "ok"]
    if ok:
        parts.append(f"\nPrior edits ALREADY re-applied to your worktree ({len(ok)}): " + ", ".join(ok))
    if bad:
        parts.append(f"\nPrior edits that did NOT re-apply cleanly — REDO these yourself: " + ", ".join(bad))
    if prior.get("last_text"):
        parts.append(f"\nWhere the prior run left off:\n{prior['last_text'][-800:]}")
    parts.append("\nVerify the re-applied changes are correct, finish whatever is incomplete "
                 "(e.g. failing tests, the sub-symptom it couldn't reach), and complete the job.")
    return "\n".join(parts)
