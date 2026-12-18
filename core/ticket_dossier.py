"""
Ticket dossier — everything the Bug Factory already produced for one ticket, as one
markdown document for the ticket chat (core/ticket_chat.py).

Built only from what is on disk under logs/ plus the PR on GitHub; nothing is
re-fetched from Jira and no environment is queried. Each section is capped so the
dossier stays around 40KB however large the run was.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from pvs_bug_factory.core.product import cfg as config   # per-request product in the web UI
from pvs_bug_factory.core import agent_runner, gates
from pvs_bug_factory.integrations import github_client

LOGS = Path(config.RUN_DIR)
_TICKET_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
_IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp"}


def _cap(text: str, n: int) -> str:
    text = text or ""
    return text if len(text) <= n else text[:n] + f"\n… [truncated, {len(text) - n} more chars]"


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _evidence_commands(transcript: Path, limit: int = 40) -> list:
    """The Bash commands the pipeline agent ran, in order (evidence pulls first)."""
    cmds = []
    try:
        lines = transcript.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return cmds
    for line in lines:
        if '"tool_use"' not in line:
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        for b in (ev.get("message") or {}).get("content") or []:
            if b.get("type") == "tool_use" and b.get("name") == "Bash":
                c = " ".join(((b.get("input") or {}).get("command") or "").split())
                if c:
                    cmds.append(c[:300])
    ev_cmds = [c for c in cmds if "environments.evidence" in c]
    rest = [c for c in cmds if "environments.evidence" not in c]
    return (ev_cmds + rest)[:limit]


def _taskprompt_sections(key: str) -> tuple:
    """(header, body) of the pipeline's task prompt: the ticket header lines, and
    everything from the description on (ticket context, comments, attachments,
    incident errors). The Route A command list is left out; the chat prompt has it."""
    tp = LOGS / f"taskprompt_{key}.txt"
    try:
        text = tp.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return "", ""
    header = "\n".join(l for l in text.splitlines()[:12]
                       if l.split(":", 1)[0] in ("Ticket", "Summary", "Priority", "Environment", "Reported"))
    i = text.find("\nDescription:")
    body = text[i + 1:] if i != -1 else ""
    j = body.find("\nRepos:")     # trailing repo-path boilerplate, irrelevant to the chat
    return header, body[:j] if j != -1 else body


def env_url(key: str) -> str:
    """The ticket's environment URL as the pipeline saw it ("" if none)."""
    header, _ = _taskprompt_sections(key)
    m = re.search(r"^Environment:\s*(\S+)", header, re.M)
    return m.group(1) if m else ""


def attachments(key: str) -> list:
    """Absolute paths of the ticket's Jira attachments and chat uploads."""
    out = []
    for d in (LOGS / f"attachments_{key}", LOGS / f"chat_{key}" / "uploads"):
        if d.is_dir():
            out += sorted(str(p) for p in d.iterdir() if p.is_file())
    return out


def build(key: str) -> tuple:
    """(markdown, meta) for ticket `key`. meta is the short header the UI shows:
    decision, verdict, confidence, draft, reasons, pr_urls, base, summary, env_url."""
    if not _TICKET_RE.match(key or ""):
        raise ValueError(f"not a ticket key: {key!r}")
    from pvs_bug_factory.core import issues
    if issues.is_issue(key):
        return issues.dossier(key)
    outcome = _read_json(LOGS / f"outcome_{key}.json", {})
    transcript = LOGS / f"transcript_{key}.jsonl"
    claims = _read_json(LOGS / f"claims_{key}.json", [])
    header, body = _taskprompt_sections(key)

    exit_json, final_text = None, ""
    if transcript.is_file():
        final_text, _ = agent_runner._parse_stream(transcript)
        exit_json = agent_runner._extract_exit_json(final_text)
    gate_reasons, gate_decision = [], ""
    if exit_json:
        try:
            g = gates.evaluate(exit_json, required_claims=claims)
            gate_reasons, gate_decision = list(g.reasons or []), g.decision
        except Exception as e:  # noqa: BLE001
            gate_reasons = [f"gate re-evaluation failed: {e}"]

    pr_urls = list(outcome.get("pr_urls") or [])
    prs = []
    for url in pr_urls[:3]:
        info = github_client.pr_info(url)
        prs.append((url, info, github_client.pr_diff(url)))
    base = next((i.get("baseRefName") for _, i, _ in prs if i.get("baseRefName")), "")

    meta = {
        "ticket": key,
        "summary": (re.search(r"^Summary:\s*(.*)$", header, re.M) or [None, ""])[1],
        "decision": outcome.get("decision") or gate_decision or ("NO_VERDICT" if not exit_json else ""),
        "verdict": outcome.get("verdict") or (exit_json or {}).get("verdict"),
        "confidence": outcome.get("confidence", (exit_json or {}).get("confidence")),
        "draft": bool(outcome.get("draft")),
        "reasons": list(outcome.get("reasons") or gate_reasons)[:8],
        "pr_urls": pr_urls,
        "base": base,
        "env_url": env_url(key),
        "run_at": outcome.get("at", ""),
    }

    md = [f"# Dossier for {key}", "", header or f"Ticket: {key}", ""]
    md += ["## What the Bug Factory decided",
           f"- decision: {meta['decision']}  (draft PR: {meta['draft']})",
           f"- verdict: {meta['verdict']}  confidence: {meta['confidence']}",
           f"- run finished: {meta['run_at'] or 'unknown'}",
           f"- PRs: {', '.join(pr_urls) or 'none'}"]
    if outcome.get("reasons"):
        md += ["- reasons recorded with the decision:"] + [f"  - {r}" for r in outcome["reasons"]]
    if gate_reasons:
        md += ["- gate re-evaluation of the exit JSON:"] + [f"  - {r}" for r in gate_reasons[:15]]
    md.append("")

    if exit_json:
        md += ["## The agent's RCA (exit JSON)", "```json",
               _cap(json.dumps(exit_json, indent=1, ensure_ascii=False), 14000), "```", ""]
    elif final_text:
        md += ["## The agent's final message (no exit JSON parsed)", _cap(final_text, 6000), ""]
    else:
        md += ["## The agent's RCA", "No transcript on disk: the pipeline has not analysed this ticket "
               "yet, or its logs were removed.", ""]

    for url, info, diff in prs:
        md += [f"## PR {url}",
               f"- title: {info.get('title', '?')}  state: {info.get('state', '?')}",
               f"- {info.get('headRefName', '?')} → {info.get('baseRefName', '?')}  head {str(info.get('headRefOid', ''))[:10]}",
               "", "### Diff", "```diff", _cap(diff, 16000) or "(diff unavailable)", "```", ""]
        comments = info.get("comments") or []
        if comments:
            md.append("### PR comments (bots and reviewers, oldest first; Diff Checker reports included)")
            for c in comments[-8:]:
                who = ((c.get("author") or {}).get("login")) or "?"
                md += [f"**{who}** {c.get('createdAt', '')}:", _cap(c.get("body") or "", 3500), ""]

    if body:
        md += ["## Ticket context the pipeline worked from (Jira fields, comments, attachments, "
               "server errors around the reported time)", _cap(body, 14000), ""]

    cmds = _evidence_commands(transcript)
    if cmds:
        md += ["## Commands the pipeline agent ran (evidence first)"] + [f"- `{c}`" for c in cmds] + [""]

    files = attachments(key)
    if files:
        md += ["## Screenshots and files (Read the images to see them)"] + [f"- {f}" for f in files] + [""]

    if transcript.is_file():
        md += ["## Full investigation transcript",
               f"{transcript} (stream-json, one event per line). It is large: grep it for a class, "
               "method or error; never read it whole.", ""]
    return "\n".join(md), meta
