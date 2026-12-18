"""
Issues reported straight into the Bug Factory, with no Jira ticket.

An issue gets a key ISSUE-<n> and then lives exactly like a ticket in the ticket chat:
logs/chat_ISSUE-<n>/ holds its report (issue.json), its session, turns and uploads; its
code goes on bug/ISSUE-<n>. Its dossier is the developer's report (there is no pipeline
run, RCA or PR yet), so the chat investigates it from scratch the way the pipeline does.
"""

from __future__ import annotations

import datetime
import json
import re
import threading
from pathlib import Path

from pvs_bug_factory.core.product import cfg as config   # per-request product in the web UI

LOGS = Path(config.RUN_DIR)
PREFIX = "ISSUE"
_KEY_RE = re.compile(rf"^{PREFIX}-(\d+)$")
_VERSION_RE = re.compile(r"^\d+(\.\d+){0,3}$")
_BASE_RE = re.compile(r"^[A-Za-z0-9._/-]{1,80}$")
_URL_RE = re.compile(r"^https?://[^\s'\"<>`]{3,500}$")
_NEW_LOCK = threading.Lock()

MAX_TITLE = 200
MAX_DESCRIPTION = 20_000


def is_issue(key: str) -> bool:
    return bool(_KEY_RE.match(key or ""))


def _file(key: str) -> Path:
    return LOGS / f"chat_{key}" / "issue.json"


def load(key: str) -> dict:
    if not is_issue(key):
        return {}
    try:
        return json.loads(_file(key).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _repos() -> list:
    return ([config.PVSIGNAL_REPO] + ([config.PVSNG_REPO] if config.FRONTEND_ENABLED else [])
            + [s["repo"] for s in getattr(config, "PLUGIN_REPOS", [])])


def _clean(fields: dict) -> dict:
    """Validated issue fields, or ValueError with a message for the UI."""
    title = " ".join(str(fields.get("title") or "").split())
    description = str(fields.get("description") or "").strip()
    if not title:
        raise ValueError("give the issue a title")
    if len(title) > MAX_TITLE:
        raise ValueError(f"title longer than {MAX_TITLE} characters")
    if not description:
        raise ValueError("describe the issue: what happens, where, and what was expected")
    if len(description) > MAX_DESCRIPTION:
        raise ValueError(f"description longer than {MAX_DESCRIPTION} characters")
    env = str(fields.get("env_url") or "").strip()
    if env and not _URL_RE.match(env):
        raise ValueError("environment must be an http(s) URL")
    version = str(fields.get("version") or "").strip()
    if version and not _VERSION_RE.match(version):
        raise ValueError("version must look like 7.6 or 7.1.3")
    base = str(fields.get("base") or "").strip()
    if base and not _BASE_RE.match(base):
        raise ValueError("base branch has unexpected characters")
    repo = str(fields.get("repo") or config.PVSIGNAL_REPO).strip()
    if repo not in _repos():
        raise ValueError(f"repo must be one of {', '.join(_repos())}")
    reported = str(fields.get("reported") or "").strip()[:25]
    if reported:
        try:
            datetime.datetime.fromisoformat(reported)
        except ValueError:
            raise ValueError("reported time must be a date/time like 2026-11-02T10:30") from None
    return {"title": title, "description": description, "env_url": env, "version": version,
            "base": base, "repo": repo, "reported": reported}


def create(fields: dict, product_id: str = "") -> str:
    """Validate and store a new issue; returns its key (ISSUE-<n>). `product_id`: the product the
    issue was reported under (the chat investigates it in that product's repos, prompt and KB)."""
    data = _clean(fields)
    if product_id:
        data["product"] = product_id
    with _NEW_LOCK:
        n = 1 + max([int(m.group(1)) for p in LOGS.glob(f"chat_{PREFIX}-*")
                     if (m := _KEY_RE.match(p.name[5:]))] or [0])
        key = f"{PREFIX}-{n}"
        d = LOGS / f"chat_{key}"
        d.mkdir(parents=True, exist_ok=False)
        data.update(key=key, created=datetime.datetime.now().isoformat(timespec="seconds"))
        _file(key).write_text(json.dumps(data, indent=1), encoding="utf-8")
    return key


def list_all() -> list:
    out = []
    for p in LOGS.glob(f"chat_{PREFIX}-*/issue.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        turns = p.parent / "turns.jsonl"
        try:
            n = sum(1 for _ in turns.open(encoding="utf-8"))
            last = turns.stat().st_mtime
        except OSError:
            n, last = 0, p.stat().st_mtime
        out.append({"key": d.get("key"), "title": d.get("title"), "env_url": d.get("env_url"),
                    "version": d.get("version"), "base": d.get("base"), "repo": d.get("repo"),
                    "created": d.get("created"), "turns": n, "last": last,
                    "product": d.get("product") or "pvs"})
    return sorted(out, key=lambda x: -int(_KEY_RE.match(x["key"] or f"{PREFIX}-0").group(1)))


def product_of(key: str) -> str:
    """The product an issue was reported under ("" when unknown: issues from before products)."""
    try:
        return str(load(key).get("product") or "")
    except Exception:  # noqa: BLE001
        return ""


def ticket_like(key: str) -> dict:
    """The issue in the shape base_branch.for_ticket expects (fix version → release branch)."""
    d = load(key)
    return {"key": key, "fix_versions": [d["version"]] if d.get("version") else []}


def base_for(key: str) -> tuple:
    """(base branch, why) for the issue: the explicit base, else from its version."""
    from pvs_bug_factory.core import base_branch
    d = load(key)
    return base_branch.for_ticket(ticket_like(key), d.get("base") or "")


def reported_day(key: str) -> str:
    d = load(key)
    return (d.get("reported") or d.get("created") or "")[:10]


def dossier(key: str) -> tuple:
    """(markdown, meta) for an issue, shaped like ticket_dossier.build's."""
    from pvs_bug_factory.core import ticket_chat, ticket_dossier
    d = load(key)
    if not d:
        raise ValueError(f"no such issue: {key}")
    prs = ticket_chat.ticket_prs(key)
    base, why = base_for(key)
    meta = {"ticket": key, "issue": True, "summary": d.get("title", ""), "decision": "ISSUE",
            "verdict": None, "confidence": None, "draft": False, "reasons": [],
            "pr_urls": [p["url"] for p in prs], "base": base, "base_note": why,
            "env_url": d.get("env_url", ""), "run_at": "", "repo": d.get("repo") or config.PVSIGNAL_REPO,
            "created": d.get("created", ""), "reported": d.get("reported", ""), "version": d.get("version", "")}
    files = ticket_dossier.attachments(key)
    md = [f"# Dossier for {key} — an issue reported without a Jira ticket", "",
          "There is no Jira ticket and no Bug Factory pipeline run for this issue: no RCA, no gate result"
          + (", and a PR exists on bug/" + key + ": " + ", ".join(meta["pr_urls"]) if prs else ", no PR") + ".",
          "Investigate it from scratch, the way the pipeline does.", "",
          "## The developer's report",
          f"- title: {d.get('title', '')}",
          f"- environment: {d.get('env_url') or '(not given — ask for it before pulling live evidence)'}",
          f"- version: {d.get('version') or '(not given)'} → base branch {base} ({why})",
          f"- repo the fix most likely belongs in: {meta['repo']}",
          f"- reported / seen at: {d.get('reported') or d.get('created', '')} (use this day for `evidence logs --date`)",
          "", "### Description", d.get("description", ""), ""]
    if files:
        md += ["## Screenshots and files (Read each one)", *[f"- {f}" for f in files], ""]
    return "\n".join(md), meta
