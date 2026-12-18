#!/usr/bin/env python3
"""
Bug Factory — local operator web UI (standard-library only).

Zero engine changes. It launches runs via `python -m pvs_bug_factory.main` and
READS the transcripts / run logs / knowledge the engine already produces.

Features (all served from one page):
  * submit a JQL or a single ticket key; pick dry-run / live (live default)
  * ticket history with per-ticket verdict / decision / confidence / tokens
  * live status stream (SSE) for a running batch
  * resume a failed/held ticket
  * auto Audit+Fix: when a live run exits, the diff-checker audit+fix runs on every
    PR it opened (opt out per run with the Run screen checkbox)
  * self-heal: retry a ticket, or (on a pipeline crash) diagnose + PROPOSE a
    harness patch for review — never auto-applied
  * tokens consumed (real, from transcript usage) + a self-set budget → "left"
  * knowledge-base visualisation (learned patterns: counts, timeline, provenance)

Run:  python3 -m pvs_bug_factory.webui.server  [--port 8765]
"""

from __future__ import annotations

import sys as _sys
if __name__ == "__main__":
    # Hand over to the importable module: the PV Signal pack modules (products/pvs/…) import this
    # server's shared state, and must share ONE copy of it rather than a second __main__ copy.
    from pathlib import Path as _P
    _sys.path.insert(0, str(_P(__file__).resolve().parents[2]))
    from pvs_bug_factory.webui import server as _real
    _sys.exit(_real.main())

import argparse
import copy
import json
import logging
import os
import re
import shutil
import signal
import socket
import sqlite3
import subprocess
import tempfile
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import urllib.parse
import urllib.request
from urllib.parse import urlparse, parse_qs

_WEBUI_DIR = Path(__file__).resolve().parent
_PKG_DIR = _WEBUI_DIR.parent                     # pvs_bug_factory/
_PROJECTS_DIR = _PKG_DIR.parent                  # cwd for `python -m pvs_bug_factory.main`
_LOGS_DIR = _PKG_DIR / "logs"
_PRODUCTS_DIR = _PKG_DIR / "products"
_DB_PATH = _WEBUI_DIR / "webui_state.db"
_INDEX = _WEBUI_DIR / "index.html"

# Read-only reuse of the engine's own parsers/gates (import only; never mutate).
sys.path.insert(0, str(_PROJECTS_DIR))
from pvs_bug_factory.core import agent_runner as _ar   # noqa: E402
from pvs_bug_factory.core import gates as _gates        # noqa: E402
from pvs_bug_factory import config as _cfg              # noqa: E402
from pvs_bug_factory.products.pvs.environments import envs_resolver as _envs   # noqa: E402
from pvs_bug_factory.products.pvs.environments import evidence as _evidence    # noqa: E402
from pvs_bug_factory.integrations import label_backfill as _label_backfill   # noqa: E402
from pvs_bug_factory.core import ticket_chat as _chat                # noqa: E402
from pvs_bug_factory.products.pvs.snyk import remediation as _snyk           # noqa: E402
from pvs_bug_factory.core import product as _product                 # noqa: E402
from pvs_bug_factory.core import platform_util as _plat              # noqa: E402

_TICKET_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
_PR_OPENED_RE = re.compile(r"\[([A-Z][A-Z0-9]+-\d+)\] PR opened: (\S+)")
# The run's summary table: "  PVS-107328     OPEN_PR    code_bug   88%  ..."
_RESULT_ROW_RE = re.compile(r"^\s+([A-Z][A-Z0-9]+-\d+)\s+(OPEN_PR|RCA_ONLY|FAILED)\s", re.M)
_KILLED_RUNS: set = set()   # run ids hit by the kill switch → no auto Audit+Fix after them
_BIND_HOST = "127.0.0.1"    # set by main(); ticket-chat writes are refused off loopback
_LOOPBACK = ("127.0.0.1", "localhost", "::1")


# ───────────────────────────── state (sqlite) ─────────────────────────────────

def _db() -> sqlite3.Connection:
    c = sqlite3.connect(_DB_PATH, timeout=10)
    c.execute("""CREATE TABLE IF NOT EXISTS runs(
        id INTEGER PRIMARY KEY AUTOINCREMENT, created REAL, input TEXT, mode TEXT,
        base TEXT, env_url TEXT, product TEXT, pid INTEGER, logfile TEXT, status TEXT)""")
    c.execute("CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)")
    c.execute("""CREATE TABLE IF NOT EXISTS ticket_cache(
        ticket TEXT PRIMARY KEY, mtime REAL, data TEXT)""")
    if "ticket" not in {r[1] for r in c.execute("PRAGMA table_info(runs)")}:
        c.execute("ALTER TABLE runs ADD COLUMN ticket TEXT")
    return c


def _setting(k: str, default: str = "") -> str:
    c = _db()
    row = c.execute("SELECT v FROM settings WHERE k=?", (k,)).fetchone()
    c.close()
    return row[0] if row else default


def _set_setting(k: str, v: str) -> None:
    c = _db()
    c.execute("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=?", (k, v, v))
    c.commit(); c.close()


def _del_setting(k: str) -> None:
    c = _db()
    c.execute("DELETE FROM settings WHERE k=?", (k,))
    c.commit(); c.close()


# ── pipeline config knobs exposed in the UI (stored, injected per-run as env) ──
# Each run is a fresh `main.py` subprocess whose config.py reads these env vars at
# startup — so editing a value here takes effect on the NEXT run, no restart.
_SETTINGS_SPEC = [
    {"g": "Quality gates", "key": "PVS_CONFIDENCE_BAR", "type": "float", "default": "0.80",
     "label": "Minimum confidence for a pull request",
     "help": "Fixes at or above this confidence open a pull request; below it, the result is recorded as analysis only."},
    {"g": "Quality gates", "key": "PVS_ENFORCE_REACHABILITY", "type": "bool", "default": "true",
     "label": "Require the root cause on the observed failure path",
     "help": "The cited root-cause line must lie on the path that actually failed."},
    {"g": "Quality gates", "key": "PVS_REQUIRE_REPRO_VERIFICATION", "type": "bool", "default": "false",
     "label": "Require reproduction after the fix",
     "help": "A pull request also requires evidence that the reported symptom no longer occurs."},
    {"g": "Quality gates", "key": "PVS_ALLOW_MIGRATION_ONLY_DRAFT_PR", "type": "bool", "default": "true",
     "label": "Open draft pull requests for migration-only fixes", "help": ""},
    {"g": "Quality gates", "key": "PVS_ALLOW_TEST_BREAK_DRAFT_PR", "type": "bool", "default": "true",
     "label": "Open draft pull requests when tests are blocked by an existing failure", "help": ""},
    {"g": "AI engine", "key": "CLAUDE_MODEL", "type": "enum", "default": "opus",
     "options": ["opus", "sonnet", "haiku"], "option_labels": {"opus": "Claude Opus", "sonnet": "Claude Sonnet",
                                                              "haiku": "Claude Haiku"},
     "label": "Model"},
    {"g": "AI engine", "key": "CLAUDE_TIMEOUT_SECONDS", "type": "int", "default": "7200",
     "label": "Session time limit (seconds)"},
    {"g": "AI engine", "key": "CLAUDE_MAX_ATTEMPTS", "type": "int", "default": "2",
     "label": "Maximum attempts after a transient failure"},
    {"g": "Knowledge Base", "key": "PVS_KB_LEARNING", "type": "bool", "default": "true",
     "label": "Learn reusable patterns from completed runs"},
    {"g": "Knowledge Base", "key": "PVS_KB_MIN_CONFIDENCE", "type": "float", "default": "0.6",
     "label": "Minimum confidence to record a pattern"},
    {"g": "Knowledge Base", "key": "PVS_KB_SHARED", "type": "bool", "default": "true",
     "label": "Share the knowledge base with the team",
     "help": "Before each run, pull the team's patterns and screen maps; push anything learned here. Environment runbooks stay on this computer."},
    {"g": "Repositories and analysis", "key": "PVS_INCLUDE_PLUGIN_REPOS", "type": "bool", "default": "true",
     "label": "Include plugin repositories (pv-dictionary, audit-logging)"},
    {"g": "Repositories and analysis", "key": "PVS_JIRA_EXTERNAL_SUMMARY", "type": "bool", "default": "true",
     "label": "Post a short summary for the owning team on external-dependency tickets",
     "help": "Besides the full analysis, a separate comment lists what the other team must check and the key evidence."},
    {"g": "Repositories and analysis", "key": "PVS_POST_ORIGIN_STR", "type": "bool", "default": "false",
     "label": "Post defect origin and reproduction steps for every ticket",
     "help": "When enabled, every ticket receives this analysis. When disabled, only the bug classifications below do."},
    {"g": "Repositories and analysis", "key": "PVS_AUTO_ORIGIN_STR_CLASSES", "type": "str",
     "default": "Broken Functionality",
     "label": "Bug classifications that always receive origin analysis (comma-separated)",
     "help": "Posted on the pull request, or in the Jira comment when the result is analysis only."},
    {"g": "Run defaults", "key": "BF_DEFAULT_PRODUCT", "type": "enum", "default": "pvs",
     "options": [p["id"] for p in _product.list_products() if p["features"].get("fix")],
     "option_labels": {p["id"]: p["name"] for p in _product.list_products()},
     "label": "Default product",
     "help": "The product Bug Factory opens in, and the product used when a request does not specify one. "
             "The product selector in the header changes it for the current browser session only."},
    {"g": "Run defaults", "key": "PVS_BASE_BRANCH", "type": "str", "default": "release_7.1.3",
     "label": "Fallback base branch",
     "help": "Used only for tickets without a fix version. Otherwise each ticket uses release_<fix version> "
             "(7.6 → release_7.6)."},
    {"g": "Run defaults", "key": "PVS_MAX_TICKETS", "type": "int", "default": "25",
     "label": "Maximum tickets per run"},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_ENABLED", "type": "bool", "default": "true",
     "label": "Enable the scheduler",
     "help": "Within the scheduled window, processes the tickets assigned to you one at a time, in the same way as "
             "a run started from Resolve Tickets, followed by finalization. Requires Bug Factory to be running and "
             "this computer to be awake."},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_PRODUCTS", "type": "str", "default": "pvs", "widget": "multi",
     "source": "products", "label": "Products",
     "help": "Products whose tickets are processed. Each ticket runs in its own product."},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_WINDOW", "type": "str", "default": "20:00-08:00", "widget": "time_window",
     "label": "Scheduled window (local time)",
     "help": "No ticket starts outside this window. A ticket already in progress when it closes is allowed to finish."},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_FIX_VERSIONS", "type": "str", "default": "7.6", "widget": "multi",
     "source": "jira_versions", "label": "Fix versions",
     "help": "Unreleased versions of the selected products' Jira projects. A ticket in any of them is eligible."},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_STATUSES", "type": "str",
     "default": "Open, Ready for Design Development, Ready for Development, Development in Progress, "
                "Code Rejected, Review Rejected",
     "widget": "multi", "source": "jira_statuses", "label": "Eligible statuses",
     "help": "Bug workflow statuses of the selected products' Jira projects, typically those before Ready for Code Review."},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_ASSIGNEE", "type": "str", "default": "currentUser()", "widget": "jira_user",
     "label": "Assignee", "help": "Tickets assigned to this person are processed. \"Me\" is the Jira account configured "
                                  "for this installation."},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_MAX_TICKETS", "type": "int", "default": "10",
     "label": "Maximum tickets per window"},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_MODE", "type": "enum", "default": "live", "options": ["live", "dry"],
     "option_labels": {"live": "Live", "dry": "Preview (no changes)"},
     "label": "Mode", "help": "Live opens pull requests and updates Jira for proven fixes, as on Resolve Tickets."},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_JIRA_FIELDS", "type": "bool", "default": "true",
     "label": "Update Jira analysis fields",
     "help": "Writes the RCA, Corrective Action, Preventive Actions and impact fields in addition to the analysis comment."},
    {"g": "Scheduler", "key": "PVS_NIGHTLY_SKIP_DAYS", "type": "int", "default": "7",
     "label": "Skip tickets processed within the last N days", "help": "Enter 0 to never skip."},
]
_SETTINGS_BY_KEY = {s["key"]: s for s in _SETTINGS_SPEC}


def _cfg_values() -> dict:
    """Effective value per knob: stored override, else spec default."""
    out = {}
    for s in _SETTINGS_SPEC:
        v = _setting("cfg:" + s["key"], None)
        out[s["key"]] = s["default"] if v is None else v
    return out


def _cfg_env() -> dict:
    """The config knobs as an env dict to inject into a run subprocess."""
    return {k: str(v) for k, v in _cfg_values().items()}


# ─────────────────────────── transcript parsing ───────────────────────────────

_CACHE_V = 3            # bump to invalidate ticket_cache rows when the parsed shape changes
_LEGACY_PRS: dict | None = None


def _legacy_pr_urls() -> dict:
    """ticket -> PR urls from the "PR opened" lines of run logs — for transcripts from
    before runs saved logs/outcome_<KEY>.json. Built once per server process."""
    global _LEGACY_PRS
    if _LEGACY_PRS is None:
        found: dict = {}
        for f in _LOGS_DIR.glob("*.log"):
            try:
                for t, u in _PR_OPENED_RE.findall(f.read_text(errors="replace")):
                    found.setdefault(t, [])
                    if u not in found[t]:
                        found[t].append(u)
            except OSError:
                pass
        _LEGACY_PRS = found
    return _LEGACY_PRS


def _apply_chat_pr_actions(chat_f: Path, pr_urls: list, draft: bool) -> tuple:
    """Replay the PR actions the ticket chat recorded, oldest first, on top of the run's result:
    open/reopen add the PR, close removes it, ready/draft set the draft flag."""
    urls = list(pr_urls)
    try:
        lines = chat_f.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return urls, draft
    for ln in lines:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        act, url = r.get("action"), (r.get("pr") or "").strip()
        if r.get("kind") != "action" or not url:
            continue
        if act in ("open_pr", "reopen_pr") and url not in urls:
            urls.append(url)
        elif act == "close_pr" and url in urls:
            urls.remove(url)
        elif act == "ready_pr":
            draft = False
        elif act == "draft_pr":
            draft = True
        if act == "open_pr" and r.get("draft") is not None:
            draft = bool(r.get("draft"))
    return urls, draft


def _parse_transcript(path: Path) -> dict:
    """One-time parse of a ticket transcript: verdict / decision / confidence /
    tokens / failed. Cached by (ticket, mtime) so history loads stay fast.
    The decision is the one the run made (logs/outcome_<KEY>.json); a ticket with a PR
    is always OPEN_PR. Only transcripts with neither are re-evaluated through the gates."""
    ticket = path.stem.replace("transcript_", "")
    outcome_f = path.with_name(f"outcome_{ticket}.json")
    t_mtime = path.stat().st_mtime
    o_mtime = outcome_f.stat().st_mtime if outcome_f.is_file() else 0.0
    # PR actions taken later from the ticket chat (open / close / reopen / ready / draft).
    chat_f = path.with_name(f"chat_{ticket}") / "published.jsonl"
    c_mtime = chat_f.stat().st_mtime if chat_f.is_file() else 0.0
    mtime = max(t_mtime, o_mtime, c_mtime)

    c = _db()
    row = c.execute("SELECT mtime, data FROM ticket_cache WHERE ticket=?", (ticket,)).fetchone()
    if row and abs(row[0] - mtime) < 0.5:
        cached = json.loads(row[1])
        if cached.get("v") == _CACHE_V:
            c.close()
            return cached

    ii = oo = cr = cc = 0
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        try:
            o = json.loads(line)
        except Exception:
            continue
        msg = o.get("message")
        u = msg.get("usage") if isinstance(msg, dict) else None
        if u:
            ii += u.get("input_tokens", 0) or 0
            oo += u.get("output_tokens", 0) or 0
            cr += u.get("cache_read_input_tokens", 0) or 0
            cc += u.get("cache_creation_input_tokens", 0) or 0

    verdict = confidence = decision = None
    reasons: list = []
    draft = False
    try:
        ft, _ = _ar._parse_stream(path)
        ej = _ar._extract_exit_json(ft)
    except Exception:
        ej = None
    if ej:
        verdict = ej.get("verdict")
        confidence = ej.get("confidence")
        try:
            claims_file = path.parent / path.name.replace("transcript_", "claims_").replace(".jsonl", ".json")
            try:
                req_claims = json.loads(claims_file.read_text(encoding="utf-8")) if claims_file.is_file() else []
            except (OSError, ValueError):
                req_claims = []
            gr = _gates.evaluate(ej, required_claims=req_claims)
            decision = gr.decision
            reasons = list(gr.reasons or [])
            draft = bool(getattr(gr, "open_as_draft", False))
        except Exception:
            decision = "OPEN_PR" if verdict == "code_bug" else "RCA_ONLY"
    else:
        decision = "NO_VERDICT"   # still running, or genuinely failed

    pr_urls: list = []
    saved = None
    if o_mtime >= t_mtime - 1:    # written by the run that produced this transcript
        try:
            saved = json.loads(outcome_f.read_text())
        except (OSError, ValueError):
            saved = None
    if saved:
        decision = saved.get("decision") or decision
        draft = bool(saved.get("draft"))
        reasons = list(saved.get("reasons") or reasons)
        pr_urls = list(saved.get("pr_urls") or [])
    else:
        pr_urls = list(_legacy_pr_urls().get(ticket, []))
    if c_mtime:
        pr_urls, draft = _apply_chat_pr_actions(chat_f, pr_urls, draft)
    if pr_urls and decision in ("RCA_ONLY", "NO_VERDICT"):
        decision = "OPEN_PR"

    data = {
        "v": _CACHE_V,
        "ticket": ticket, "mtime": mtime, "verdict": verdict,
        "confidence": confidence, "decision": decision, "draft": draft,
        "reasons": reasons[:3], "pr_urls": pr_urls,
        "tokens": {"input": ii, "output": oo, "cache_creation": cc,
                   "cache_read": cr, "consumed": ii + oo + cc},
    }
    c.execute("INSERT INTO ticket_cache(ticket,mtime,data) VALUES(?,?,?) "
              "ON CONFLICT(ticket) DO UPDATE SET mtime=?, data=?",
              (ticket, mtime, json.dumps(data), mtime, json.dumps(data)))
    c.commit(); c.close()
    return data


def _running_tickets() -> set:
    """Tickets whose batch is still alive → shown as RUNNING not FAILED."""
    live = set()
    c = _db()
    for rid, logfile, pid, status in c.execute(
            "SELECT id, logfile, pid, status FROM runs WHERE status='running'"):
        if pid and _pid_alive(pid) and logfile and Path(logfile).exists():
            # tail last ── PVS- line to know the active ticket
            try:
                txt = Path(logfile).read_text(errors="ignore")
                for k in re.findall(r"── (\w+-\d+):", txt):
                    live.add(k)
            except Exception:
                pass
        else:
            c.execute("UPDATE runs SET status='done' WHERE id=?", (rid,))
    c.commit(); c.close()
    return live


def _pid_alive(pid: int) -> bool:
    try:
        return _plat.pid_alive(pid)     # never os.kill(pid, 0): that KILLS the process on Windows
    except Exception:  # noqa: BLE001
        return False


def _list_tickets(limit: int = 150) -> list:
    # Only canonical transcripts (transcript_<KEY>.jsonl) — skip backup sidecars like
    # transcript_<KEY>.failed.jsonl left by the transcript-preservation/retry step.
    files = sorted((f for f in _LOGS_DIR.glob("transcript_*-*.jsonl")
                    if _TICKET_RE.match(f.stem.replace("transcript_", ""))),
                   key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    live = _running_tickets()
    out = []
    for f in files:
        try:
            d = _parse_transcript(f)
        except Exception as e:  # noqa: BLE001
            d = {"ticket": f.stem.replace("transcript_", ""), "decision": "PARSE_ERR",
                 "error": str(e)[:120], "tokens": {"consumed": 0}}
        if d.get("decision") == "NO_VERDICT" and d["ticket"] in live:
            d["decision"] = "RUNNING"
        elif d.get("decision") == "NO_VERDICT":
            d["decision"] = "FAILED"
        out.append(d)
    return out


# ─── Jira-driven options for the Scheduler settings ───────────────────────────
_JIRA_OPT_CACHE: dict = {}


def _projects_for(products_csv: str) -> list:
    """Jira project keys of the given product ids (known products only)."""
    known = {p["id"]: p["project"] for p in _product.list_products()}
    ids = [x.strip().lower() for x in (products_csv or "").split(",") if x.strip()]
    return [known[i] for i in dict.fromkeys(ids) if i in known] or ["PVS"]


def _jira_get(path: str, params: dict | None = None):
    import requests
    from pvs_bug_factory.integrations import jira_client
    r = requests.get(f"{_cfg.JIRA_API_V3_URL}{path}", params=params or {}, auth=jira_client._auth(),
                     headers=jira_client._headers(), timeout=30)
    r.raise_for_status()
    return r.json()


def _jira_options(source: str, products_csv: str) -> dict:
    """{options: [{value, label}]} for a Scheduler multi-select, from Jira (cached 10 minutes)."""
    projects = _projects_for(products_csv)
    ck = (source, tuple(projects))
    hit = _JIRA_OPT_CACHE.get(ck)
    if hit and time.time() - hit[0] < 600:
        return hit[1]
    opts: dict = {}
    try:
        if source == "jira_versions":
            for pk in projects:
                for v in _jira_get(f"/project/{pk}/versions"):
                    if v.get("archived") or v.get("released"):
                        continue
                    opts.setdefault(v["name"], []).append(pk)
        elif source == "jira_statuses":
            for pk in projects:
                for it in _jira_get(f"/project/{pk}/statuses"):
                    if it.get("name") == "Bug":
                        for st in it.get("statuses", []):
                            opts.setdefault(st["name"], []).append(pk)
        else:
            return {"options": [], "error": "Unknown option source."}
    except Exception as e:  # noqa: BLE001
        return {"options": [], "error": f"Jira could not be reached: {str(e)[:160]}"}
    multi = len(projects) > 1

    def order(name: str):
        if source == "jira_statuses":
            return (0, name.lower())
        m = re.fullmatch(r"\d+(?:\.\d+)*", name.strip())          # numeric versions, newest first
        return (0, ([-int(x) for x in name.split(".")] + [0] * 6)[:6]) if m else (1, name.lower())
    out = {"options": [{"value": k, "label": f"{k} ({', '.join(v)})" if multi and len(v) < len(projects) else k}
                       for k, v in sorted(opts.items(), key=lambda kv: order(kv[0]))], "projects": projects}
    _JIRA_OPT_CACHE[ck] = (time.time(), out)
    return out


def _jira_users(query: str, products_csv: str, account: str) -> dict:
    """Assignable people in the selected products' projects ({users: [{accountId, name}]}), or one account's name."""
    try:
        if account:
            if not re.fullmatch(r"[A-Za-z0-9:._-]{6,128}", account):
                return {"users": [], "error": "Invalid account."}
            u = _jira_get("/user", {"accountId": account})
            return {"users": [{"accountId": u.get("accountId"), "name": u.get("displayName") or account}]}
        q = (query or "").strip()[:64]
        if len(q) < 2:
            return {"users": []}
        rows = _jira_get("/user/assignable/multiProjectSearch",
                         {"projectKeys": ",".join(_projects_for(products_csv)), "query": q, "maxResults": 20})
        return {"users": [{"accountId": u.get("accountId"), "name": u.get("displayName")}
                          for u in rows if u.get("active", True) and u.get("accountId")]}
    except Exception as e:  # noqa: BLE001
        return {"users": [], "error": f"Jira could not be reached: {str(e)[:160]}"}


def _default_product() -> str:
    """Settings → Default product, if it is a product that can run here; else PV Signal."""
    want = (_setting("cfg:BF_DEFAULT_PRODUCT", "") or "").strip().lower()
    ok = {p["id"] for p in _product.list_products() if p["features"].get("fix")}
    return want if want in ok else _product.DEFAULT


def _of_product(rows: list, pid: str) -> list:
    """The tickets of one product (by Jira project prefix; ISSUE-n and unknown prefixes are PV Signal's)."""
    return [d for d in rows if _product.for_ticket(d.get("ticket", "")) == pid]


def _run_product(inp: str, prod: str) -> str:
    """Which product a runs row belongs to: its product column, else the first ticket key in its input."""
    ids = {p["id"] for p in _product.list_products()}
    if prod in ids and prod != _product.DEFAULT:
        return prod
    m = re.search(r"\b([A-Z][A-Z0-9]+-\d+)\b", inp or "")
    return _product.for_ticket(m.group(1)) if m else _product.DEFAULT


def _ticket_stats(pid: str = "") -> dict:
    """Dashboard tile counts over ALL tickets (the ticket list itself is capped at 150).
    "PR raised" counts tickets that actually have a PR link, not the gate decision: a ticket can
    pass the gates (OPEN_PR) and still have no PR, e.g. when `gh pr create` failed."""
    every = _list_tickets(limit=10000)
    if pid:
        every = _of_product(every, pid)
    has_pr = [d for d in every if d.get("pr_urls")]
    no_pr = [d for d in every if not d.get("pr_urls")]
    return {
        "tickets": len(every),
        "pr_raised": len(has_pr),
        "rca_only": sum(d.get("decision") == "RCA_ONLY" for d in no_pr),
        "failed": sum(d.get("decision") == "FAILED" for d in no_pr),
        "gates_passed_no_pr": sorted(d["ticket"] for d in no_pr if d.get("decision") == "OPEN_PR"),
    }


def _total_tokens() -> dict:
    consumed = cread = 0
    for d in _list_tickets(limit=10000):
        t = d.get("tokens", {}) or {}
        consumed += t.get("consumed", 0)
        cread += t.get("cache_read", 0)
    budget = int(_setting("token_budget", "0") or 0)
    return {"consumed": consumed, "cache_read": cread, "budget": budget,
            "left": (budget - consumed) if budget else None}


# ───────────────────────────── knowledge base ─────────────────────────────────

def _kb(pid: str = "") -> dict:
    P = _product.view(pid or _product.DEFAULT)
    learned = Path(P.KB_DIR) / P.KB_LEARNED_FILE
    entries = []
    if learned.exists():
        text = learned.read_text(encoding="utf-8", errors="ignore")
        for block in re.split(r"\n(?=## )", text):
            if not block.strip().startswith("## "):
                continue
            title = block.split("\n", 1)[0][3:].strip()
            mt = re.search(r"(\w+-\d+)", block)
            md = re.search(r"(\d{4}-\d{2}-\d{2})", block)
            mc = re.search(r"confidence[:\s]+([0-9.]+)", block, re.I)
            entries.append({
                "title": title,
                "ticket": mt.group(1) if mt else None,
                "date": md.group(1) if md else None,
                "confidence": mc.group(1) if mc else None,
                "body": block.strip()[:1200],
            })
    # timeline by month
    by_month: dict = {}
    for e in entries:
        if e["date"]:
            by_month[e["date"][:7]] = by_month.get(e["date"][:7], 0) + 1
    origin_files = sorted(f.name for f in Path(P.KB_DIR).glob("*origin_patterns*.md"))
    return {"count": len(entries), "entries": entries,
            "by_month": by_month, "origin_files": origin_files}


_KB_SYNC: dict = {}


def _start_kb_sync() -> dict:
    """Sync every active product's KB with the team branch, in the background."""
    from pvs_bug_factory.core import kb_sync as _kbs
    if _KB_SYNC.get("running"):
        return {"ok": True, "already": True}
    _KB_SYNC["running"] = True

    def work() -> None:
        try:
            _kbs.sync(None)
        finally:
            _KB_SYNC["running"] = False
    threading.Thread(target=work, daemon=True).start()
    return {"ok": True}


# ─────────────────────────────── launching ────────────────────────────────────

def _launch(inp: str, mode: str, base: str, env_url: str, product: str,
            resume: bool = False, force_pr: bool = False, jira_fields: bool = False,
            include_processed: bool = True,
            auto_audit: bool = True, incident_at: str = "") -> int:
    _LOGS_DIR.mkdir(exist_ok=True)
    c = _db()
    cur = c.execute("INSERT INTO runs(created,input,mode,base,env_url,product,status) "
                    "VALUES(?,?,?,?,?,?, 'starting')",
                    (time.time(), inp, mode, base, env_url, product))
    rid = cur.lastrowid
    c.commit()

    logfile = str(_LOGS_DIR / f"webui_run_{rid}.log")
    args = [sys.executable, "-m", "pvs_bug_factory.main"]
    keys = [k for k in re.split(r"[\s,;]+", inp.strip()) if k]
    if _TICKET_RE.match(inp.strip()):
        args += ["--issue", inp.strip()]
    elif len(keys) > 1 and all(_TICKET_RE.match(k) for k in keys):
        # A plain list of keys ("PVR-1, PVR-2") is not JQL: Jira rejects it with 400. Wrap it.
        args += ["--jql", "key in (" + ", ".join(keys) + ")"]
    else:
        args += ["--jql", inp]
    if base:                       # blank → subprocess uses the (live) default base from cfg env
        args += ["--base", base]
    if env_url:
        args += ["--env-url", env_url]
    if incident_at and re.fullmatch(r"[0-9T:+.Z -]{10,32}", incident_at):
        args += ["--incident-at", incident_at.strip()]
    if mode == "live":
        args += ["--run"]
    if resume:
        args += ["--resume"]
    if force_pr:
        args += ["--force-pr"]
    if jira_fields:
        args += ["--jira-fields"]
    if include_processed:
        args += ["--include-processed"]
    # The run works in this product's pack (main.py --product); PV Signal is the default.
    if product and product != "pvs":
        args += ["--product", product]
    args += ["--verbose"]

    lf = open(logfile, "w")
    # Inject the current UI config knobs → config.py reads them at subprocess startup,
    # so edits in Settings take effect on THIS (and every next) run, no restart.
    run_env = {**os.environ, **_cfg_env()}
    p = subprocess.Popen(args, cwd=str(_PROJECTS_DIR), stdout=lf,
                         stderr=subprocess.STDOUT, start_new_session=True, env=run_env)
    c.execute("UPDATE runs SET pid=?, logfile=?, status='running' WHERE id=?",
              (p.pid, logfile, rid))
    c.commit(); c.close()
    if mode == "live" and auto_audit:
        threading.Thread(target=_auto_audit_after, args=(rid, p, logfile), daemon=True).start()
    return rid


def _auto_audit_after(rid: int, p: subprocess.Popen, logfile: str) -> None:
    """Wait for run `rid` to exit, then start Audit+Fix (_audit fix=True) for every ticket
    it opened a PR for, as the run log records them. Skipped when the run was killed.
    Lives only as long as this server process — a UI restart mid-run drops it."""
    p.wait()
    if rid in _KILLED_RUNS or (p.returncode or 0) < 0:
        return
    try:
        text = Path(logfile).read_text(errors="replace")
    except OSError:
        return
    tickets = list(dict.fromkeys(k for k, _ in _PR_OPENED_RE.findall(text)))
    # Products without a finalise skill get their PR review skill's Audit+Fix, when they have one.
    no_finalise = [t for t in tickets if not _product.features(_product.for_ticket(t))["finalise"]]
    tickets = [t for t in tickets if t not in no_finalise]
    if no_finalise:
        notes = []
        for t in no_finalise:
            if not _product.features(_product.for_ticket(t))["audit"]:
                notes.append(f"{t} → no PR review skill for this product (diff-checker is PV Signal only)")
                continue
            r = _audit(t, fix=True)
            notes.append(f"{t} → run #{r['run']}" if r.get("ok") else f"{t} → not started: {r.get('error')}")
        with open(logfile, "a") as lf:
            lf.write("\nAUTO AUDIT+FIX: " + "; ".join(notes) + "\n")
    if _cfg.AUTO_FINALISE:
        # Every ticket the run settled (PR or RCA-only), not only the PR ones: the finalise
        # skill triages the rest itself (fix from scratch / decision pending / duplicate).
        settled = list(dict.fromkeys(tickets + [k for k, d in _RESULT_ROW_RE.findall(text)
                                                if d != "FAILED" and k not in no_finalise
                                                and _product.features(_product.for_ticket(k))["finalise"]]))
        _finalise_batch(settled, logfile)
        return
    notes = []
    for t in tickets:   # sequential: each _audit fetches + adds a worktree in the one checkout
        r = _audit(t, fix=True)
        notes.append(f"{t} → run #{r['run']}" if r.get("ok") else f"{t} → not started: {r.get('error')}")
    if notes:
        with open(logfile, "a") as lf:
            lf.write("\nAUTO AUDIT+FIX: " + "; ".join(notes) + "\n")
        print(f"AUTO AUDIT+FIX after run {rid}: {notes}", file=sys.stderr)


def _finalise_batch(tickets: list, logfile: str = "") -> list:
    """Finalise tickets with at most FINALISE_CONCURRENCY at a time (each runs Gradle).
    Blocks until all have finished; call it from a background thread."""
    notes = []
    active = []        # Popen objects
    for t in tickets:
        while True:
            active = [p for p in active if p.poll() is None]
            if len(active) < max(1, _cfg.FINALISE_CONCURRENCY):
                break
            time.sleep(15)
        r = _finalise(t)
        if r.get("ok"):
            active.append(r["proc"])
            notes.append(f"{t} → run #{r['run']}")
        else:
            notes.append(f"{t} → not started: {r.get('error')}")
        if logfile:
            with open(logfile, "a") as lf:
                lf.write(f"AUTO FINALISE: {notes[-1]}\n")
    for p in active:
        p.wait()
    print(f"AUTO FINALISE: {notes}", file=sys.stderr)
    return notes


def _self_heal(ticket: str, kind: str, base: str, env_url: str) -> dict:
    """kind='retry' → resume the ticket. kind='pipeline' → diagnose a harness
    crash and PROPOSE a patch (read-only; written to a review file, not applied)."""
    if kind == "retry":
        rid = _launch(ticket, "live", base, env_url, _product.for_ticket(ticket), resume=True)
        return {"ok": True, "kind": "retry", "run": rid,
                "message": f"Resuming {ticket} (run #{rid})."}

    # pipeline self-debug: gather the traceback, ask claude to diagnose the HARNESS
    tb = _collect_traceback(ticket)
    if not tb:
        return {"ok": False, "message": "no pipeline traceback found for this ticket"}
    out_path = _LOGS_DIR / f"selfheal_{ticket}_{int(time.time())}.md"
    prompt = (
        "You are debugging the Bug Factory HARNESS itself (not a product bug). A run "
        f"for ticket {ticket} crashed with this traceback:\n\n{tb}\n\n"
        "Read the harness code in the provided directory, find the root cause, and OUTPUT "
        "a proposed unified diff to fix it plus a one-paragraph explanation. Do NOT apply "
        "changes — this is a proposal for human review."
    )
    lf = open(out_path, "w")
    lf.write(f"# Self-heal proposal for a pipeline crash on {ticket}\n\n"
             f"_Generated {time.strftime('%Y-%m-%d %H:%M')} — REVIEW before applying._\n\n"
             f"## Traceback\n```\n{tb}\n```\n\n## Proposed fix\n\n")
    lf.flush()
    subprocess.Popen(
        [_cfg.CLAUDE_CLI, "-p", prompt, "--model", _cfg.CLAUDE_MODEL,
         "--output-format", "text", "--permission-mode", "plan",
         "--add-dir", str(_PKG_DIR)],
        cwd=str(_PROJECTS_DIR), stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
    return {"ok": True, "kind": "pipeline", "review_file": str(out_path),
            "message": f"Diagnosing the pipeline failure. A proposed correction will be written to {out_path.name} for review."}


def _collect_traceback(ticket: str) -> str:
    """Find the most recent Python traceback mentioning this ticket in webui/run logs."""
    cand = sorted(_LOGS_DIR.glob("webui_run_*.log"),
                  key=lambda p: p.stat().st_mtime, reverse=True)
    cand += sorted(_LOGS_DIR.glob("run_*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    for f in cand[:20]:
        try:
            txt = f.read_text(errors="ignore")
        except Exception:
            continue
        if ticket in txt and "Traceback (most recent call last)" in txt:
            idx = txt.rfind("Traceback (most recent call last)")
            return txt[idx:idx + 4000]
    return ""


# ─────────────────────────────── Scheduler ───────────────────────────────
_NIGHTLY = {"last_check": 0, "message": "", "error": ""}
_CAFFEINATE: dict = {"proc": None}


def _keep_awake(now, spec: str) -> None:
    """Keep the computer awake until the window ends (macOS caffeinate -s, Windows power request,
    Linux systemd-inhibit)."""
    p = _CAFFEINATE["proc"]
    if p and p.poll() is None:
        return
    a, b = _window(spec)
    t = now.hour * 60 + now.minute
    mins = (b - t) % 1440 or 1440
    _CAFFEINATE["proc"] = _plat.keep_awake(mins * 60)


def _window(spec: str) -> tuple:
    m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})\s*", spec or "")
    if not m:
        raise ValueError(f"bad window {spec!r} (use HH:MM-HH:MM)")
    a, b = int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4])
    if not (0 <= a < 1440 and 0 <= b < 1440) or a == b:
        raise ValueError(f"bad window {spec!r}")
    return a, b


def _in_window(now, spec: str) -> bool:
    a, b = _window(spec)
    t = now.hour * 60 + now.minute
    return a <= t < b if a < b else (t >= a or t < b)


def _night_id(now, spec: str) -> str:
    """The date the current window started on (a 20:00-08:00 window that is at 03:00 belongs to yesterday)."""
    import datetime as _dt
    a, b = _window(spec)
    t = now.hour * 60 + now.minute
    d = now.date() - _dt.timedelta(days=1) if (a > b and t < b) else now.date()
    return d.isoformat()


def _jql_list(csv: str) -> str:
    vals = [v.strip() for v in (csv or "").split(",") if v.strip()]
    return ", ".join('"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"' for v in vals)


def _nightly_jql(v: dict) -> str:
    statuses, versions = _jql_list(v["PVS_NIGHTLY_STATUSES"]), _jql_list(v["PVS_NIGHTLY_FIX_VERSIONS"] or "7.6")
    known = {p["id"]: p["project"] for p in _product.list_products()}
    wanted = [x.strip().lower() for x in str(v.get("PVS_NIGHTLY_PRODUCTS") or "pvs").split(",") if x.strip()]
    projects = [known[x] for x in wanted if x in known and _product.features(x)["nightly"]] or ["PVS"]
    project = f"project = {projects[0]}" if len(projects) == 1 else f"project in ({', '.join(projects)})"
    assignee = (v["PVS_NIGHTLY_ASSIGNEE"] or "currentUser()").strip()
    if not re.fullmatch(r"currentUser\(\)|[A-Za-z0-9:._@-]+", assignee):
        raise ValueError(f"bad assignee {assignee!r}")
    if not statuses:
        raise ValueError("no statuses configured")
    return (f"{project} AND type = Bug AND assignee = {assignee} AND status in ({statuses}) "
            f"AND fixVersion in ({versions}) ORDER BY priority DESC, updated DESC")


def _nightly_state(night: str) -> dict:
    try:
        st = json.loads(_setting("nightly_state", "{}") or "{}")
    except ValueError:
        st = {}
    return st if st.get("night") == night else {"night": night, "started": []}


def _nightly_tick() -> dict:
    """Start the next bug when inside the window and nothing else live is running. One ticket per run, so
    a run never crosses far past the window's end."""
    import datetime as _dt
    v = _cfg_values()
    now = _dt.datetime.now()
    _NIGHTLY["last_check"] = time.time()
    if str(v["PVS_NIGHTLY_ENABLED"]).lower() != "true":
        _NIGHTLY["message"] = "The scheduler is disabled."
        return _NIGHTLY
    try:
        win = v["PVS_NIGHTLY_WINDOW"]
        inside = _in_window(now, win)
        jql = _nightly_jql(v)
    except ValueError as e:
        _NIGHTLY.update(error=str(e), message="The scheduler settings are invalid.")
        return _NIGHTLY
    _NIGHTLY["error"] = ""
    if not inside:
        _NIGHTLY["message"] = f"Idle. Outside the scheduled window ({win})."
        return _NIGHTLY
    _keep_awake(now, win)
    night = _nightly_state(_night_id(now, win))
    started = night["started"]
    c = _db()
    live = [r for r in c.execute("SELECT id, pid, mode FROM runs WHERE status IN ('running','starting')")
            if r[2] in ("live", "dry", "finalise", "audit-fix") and r[1] and _pid_alive(r[1])]
    c.close()
    if live:
        _NIGHTLY["message"] = f"Within the scheduled window. Waiting for run #{live[0][0]} to complete."
        return _NIGHTLY
    if len(started) >= int(v["PVS_NIGHTLY_MAX_TICKETS"] or 10):
        _NIGHTLY["message"] = f"Window limit reached: {len(started)} ticket(s) started in the current window."
        return _NIGHTLY
    from pvs_bug_factory.integrations import jira_client
    try:
        found = [t["key"] for t in jira_client.search_jql(jql, max_results=100)]
    except Exception as e:  # noqa: BLE001
        _NIGHTLY.update(error=f"Jira search failed: {e}"[:300], message="Unable to query Jira.")
        return _NIGHTLY
    skip_days = int(v["PVS_NIGHTLY_SKIP_DAYS"] or 0)
    pick = None
    for k in found:
        if k in [s["ticket"] for s in started] or _ticket_busy(k):
            continue
        oc = _LOGS_DIR / f"outcome_{k}.json"
        if skip_days and oc.exists() and time.time() - oc.stat().st_mtime < skip_days * 86400:
            continue
        pick = k
        break
    if not pick:
        _NIGHTLY["message"] = (f"Within the scheduled window. No eligible tickets remain ({len(found)} matching, "
                               f"{len(started)} started in the current window).")
        return _NIGHTLY
    pid = _product.for_ticket(pick)
    # A product whose pack says safety.rca_fields: false (PVR) never gets its RCA fields written by an
    # unattended run, whatever the global "Update Jira analysis fields" switch says.
    rca_ok = ((_product.load(pid).get("safety") or {}).get("rca_fields", True)
              if pid != _product.DEFAULT else True)
    rid = _launch(pick, v["PVS_NIGHTLY_MODE"] or "live", "", "", pid, auto_audit=True,
                  jira_fields=str(v["PVS_NIGHTLY_JIRA_FIELDS"]).lower() == "true" and bool(rca_ok))
    started.append({"ticket": pick, "run": rid, "at": time.time()})
    _set_setting("nightly_state", json.dumps(night))
    _NIGHTLY["message"] = f"Started {pick} (run #{rid}). {len(started)} ticket(s) started in the current window."
    print(f"SCHEDULER: started {pick} as run #{rid}", file=sys.stderr)
    return _NIGHTLY


def _nightly_loop() -> None:
    time.sleep(30)
    while True:
        try:
            _nightly_tick()
        except Exception as e:  # noqa: BLE001
            _NIGHTLY["error"] = f"{type(e).__name__}: {e}"[:300]
        time.sleep(300)


def _nightly_status() -> dict:
    v = _cfg_values()
    try:
        jql = _nightly_jql(v)
    except ValueError as e:
        jql = f"(settings error: {e})"
    import datetime as _dt
    try:
        night = _nightly_state(_night_id(_dt.datetime.now(), v["PVS_NIGHTLY_WINDOW"]))
    except ValueError:
        night = {"started": []}
    return {"enabled": str(v["PVS_NIGHTLY_ENABLED"]).lower() == "true", "window": v["PVS_NIGHTLY_WINDOW"],
            "fix_versions": v["PVS_NIGHTLY_FIX_VERSIONS"], "mode": v["PVS_NIGHTLY_MODE"],
            "max": v["PVS_NIGHTLY_MAX_TICKETS"], "products": v.get("PVS_NIGHTLY_PRODUCTS") or "pvs", "jira_fields": str(v["PVS_NIGHTLY_JIRA_FIELDS"]).lower() == "true",
            "jql": jql, "tonight": night.get("started", []), **_NIGHTLY}


def _kill(run_id=None, ticket: str = "") -> dict:
    """Hard kill switch. Terminates a run's ENTIRE process group (python + claude +
    gradle + git — each run is its own session via start_new_session), then scrubs
    every trace: the ticket worktrees (/tmp/pvsbf_<KEY>_*) across all repos, the
    sysprompt files, and any straggler process referencing them. Marks the run killed.
    Target by run_id (from the live panel) or by ticket (from a RUNNING row)."""
    import glob
    c = _db()
    if run_id:
        rows = c.execute("SELECT id,pid,input FROM runs WHERE id=?", (int(run_id),)).fetchall()
    elif ticket:
        rows = [r for r in c.execute("SELECT id,pid,input FROM runs WHERE status='running'").fetchall()
                if ticket in (r[2] or "")]
    else:
        rows = []
    if not rows:
        c.close()
        return {"ok": False, "error": "No matching run was found."}

    killed, tickets = [], set()
    repo_paths = [_cfg.PVSIGNAL_PATH, _cfg.PVSNG_PATH] + [s["path"] for s in getattr(_cfg, "PLUGIN_REPOS", [])]
    for pr_ in _product.list_products()[1:]:          # other products' repos (worktree prune)
        v_ = _product.view(pr_["id"])
        repo_paths += [v_.PVSIGNAL_PATH] + ([v_.PVSNG_PATH] if v_.FRONTEND_ENABLED else []) \
            + [s["path"] for s in getattr(v_, "PLUGIN_REPOS", [])]
    repo_paths = [r for r in dict.fromkeys(repo_paths) if r and Path(r).is_dir()]
    for rid, pid, inp in rows:
        _KILLED_RUNS.add(rid)
        # 1. kill the whole process group (main.py + its claude session + gradle/git children)
        if pid:
            if _plat.kill_tree(pid):
                killed.append(pid)
            time.sleep(0.2)
            for _ in range(3 if not _plat.IS_WINDOWS else 0):   # reap the zombie (the run is our child)
                try:
                    if os.waitpid(pid, os.WNOHANG)[0]:
                        break
                    time.sleep(0.2)
                except (ChildProcessError, OSError):
                    break
        # 2. per-ticket: kill stragglers + remove worktrees, tmp dirs, sysprompt files
        for k in re.findall(r"[A-Z][A-Z0-9]+-\d+", inp or ""):
            tickets.add(k)
            _plat.kill_matching(f"sysprompt_{k}")
            _plat.kill_matching(f"pvsbf_{k}_")
            # tempfile.mkdtemp puts worktrees in $TMPDIR (/var/folders/... on macOS), not /tmp.
            roots = {_plat.temp_root(), tempfile.gettempdir()}
            for wt in sorted({w for r in roots for w in glob.glob(os.path.join(r, f"pvsbf_{k}_*"))}):
                KP = _product.view(_product.for_ticket(k))     # the ticket's product: its repos and folder names
                for rpath, sub in ([(KP.PVSIGNAL_PATH, KP.BACKEND_KEY)]
                                   + ([(KP.PVSNG_PATH, KP.FRONTEND_KEY)] if KP.FRONTEND_ENABLED else [])
                                   + [(s["path"], s["repo"]) for s in getattr(KP, "PLUGIN_REPOS", [])]):
                    subprocess.run(["git", "worktree", "remove", "--force", os.path.join(wt, sub)],
                                   cwd=rpath, capture_output=True)
                shutil.rmtree(wt, ignore_errors=True)
            for sp in glob.glob(str(_LOGS_DIR / f"sysprompt_{k}.txt")):
                try:
                    os.remove(sp)
                except OSError:
                    pass
        c.execute("UPDATE runs SET status='killed' WHERE id=?", (rid,))
    for rpath in repo_paths:
        subprocess.run(["git", "worktree", "prune"], cwd=rpath, capture_output=True)
    c.commit(); c.close()
    print(f"KILLED run(s)={[r[0] for r in rows]} pids={killed} tickets={sorted(tickets)}", file=sys.stderr)
    return {"ok": True, "killed_pids": killed, "tickets": sorted(tickets)}


# ─────────────────────────────── ticket chat ───────────────────────────────────

def _ticket_busy(ticket: str) -> str:
    """Why a chat turn can't start now ("" if it can): another turn of this chat, or a
    pipeline / audit run on the same ticket, is still alive."""
    c = _db()
    rows = c.execute("SELECT id, pid, input, mode FROM runs WHERE status IN ('running','starting')").fetchall()
    c.close()
    for rid, pid, inp, mode in rows:
        if pid and _pid_alive(pid) and re.search(rf"\b{re.escape(ticket)}\b", inp or ""):
            return f"run #{rid} ({mode}) is still working on {ticket}"
    if ticket in _running_tickets():
        return f"a pipeline run is still working on {ticket}"
    return ""


def _evidence_upload(b: dict) -> tuple:
    """HAR / AWR upload → summary (core.evidence_files). The raw HAR is never kept."""
    import base64 as _b64
    from pvs_bug_factory.core import evidence_files as _ef
    key = (b.get("ticket") or "").strip()
    if not _TICKET_RE.match(key):
        return {"ok": False, "error": "evidence files need a single ticket key (not a JQL)"}, 400
    try:
        raw = _b64.b64decode(b.get("b64") or "", validate=True)
    except (ValueError, TypeError):
        return {"ok": False, "error": "file is not valid base64"}, 400
    try:
        res = _ef.store(key, str(b.get("name") or "upload"), raw, source="upload")
    except ValueError as e:
        return {"ok": False, "error": str(e)}, 400
    return {"ok": True, "kind": res["kind"], "file": res["meta"].get("file"),
            "started": res["meta"].get("started", ""), "window": res["meta"].get("window", "")}, 200


def _ticket_pid(key: str, fallback: str = "") -> str:
    """The product a ticket or issue belongs to: an issue's stored product, else the Jira key's project."""
    from pvs_bug_factory.core import issues
    if issues.is_issue(key or ""):
        return issues.product_of(key) or fallback or _product.DEFAULT
    return _product.for_ticket(key or "")


def _chat_send(b: dict) -> tuple:
    if _BIND_HOST not in _LOOPBACK:
        return {"ok": False, "error": "The Ticket Assistant is available only when Bug Factory is accessed on this computer."}, 403
    ticket = (b.get("ticket") or "").strip()
    if not _TICKET_RE.match(ticket):
        return {"ok": False, "error": "Enter a valid ticket key."}, 400
    busy = _ticket_busy(ticket)
    if busy:
        return {"ok": False, "error": busy}, 409
    mode = b.get("mode", "ask")
    try:
        images = _chat.save_images(ticket, b.get("images") or [])
    except ValueError as e:
        return {"ok": False, "error": str(e)}, 400
    _LOGS_DIR.mkdir(exist_ok=True)
    c = _db()
    rid = c.execute("INSERT INTO runs(created,input,mode,status,ticket) VALUES(?,?,?, 'starting', ?)",
                    (time.time(), f"chat {ticket}", f"chat-{mode}", ticket)).lastrowid
    c.commit()
    logfile = str(_LOGS_DIR / f"webui_run_{rid}.log")
    try:
        p = _chat.start_turn(ticket, b.get("text") or "", images, mode, logfile, rid)
    except (ValueError, RuntimeError, OSError) as e:
        c.execute("UPDATE runs SET status='done', logfile=? WHERE id=?", (logfile, rid))
        c.commit(); c.close()
        return {"ok": False, "error": str(e)[:300]}, 400
    c.execute("UPDATE runs SET pid=?, logfile=?, status='running' WHERE id=?", (p.pid, logfile, rid))
    c.commit(); c.close()
    return {"ok": True, "run": rid}, 200


def _issue_create(b: dict) -> tuple:
    """Report an issue with no Jira ticket, then (by default) start its first chat turn."""
    if _BIND_HOST not in _LOOPBACK:
        return {"ok": False, "error": "The issue assistant is available only when Bug Factory is accessed on this computer."}, 403
    from pvs_bug_factory.core import issues
    try:
        key = issues.create(b, b.get("_product") or "")
    except ValueError as e:
        return {"ok": False, "error": str(e)}, 400
    try:   # part of the report: the dossier lists them for every turn
        _chat.save_images(key, b.get("images") or [])
    except ValueError as e:
        return {"ok": True, "key": key, "start_error": f"screenshots not saved: {e}"}, 200
    if not b.get("start", True):
        return {"ok": True, "key": key}, 200
    res, code = _chat_send({"ticket": key, "mode": "ask", "images": [],
                            "text": "Investigate this issue: find what fails, where and why, from the live "
                                    "evidence and the code. Tell me the root cause and what the fix should be."})
    return {**res, "key": key, "ok": True, **({"start_error": res.get("error")} if not res.get("ok") else {})}, 200


def _chat_state(ticket: str) -> dict:
    """Everything the ticket view shows: dossier header, turns with parsed replies,
    pending commits in the chat worktree, and what was already published."""
    if not _TICKET_RE.match(ticket or ""):
        return {"ok": False, "error": "Enter a valid ticket key."}
    try:
        _, meta = _chat.ticket_dossier.build(ticket)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"The ticket summary could not be prepared: {e}"[:300]}
    c = _db()
    status = {r[0]: (r[1], r[2]) for r in c.execute("SELECT id, status, pid FROM runs WHERE ticket=?", (ticket,))}
    c.close()
    out = []
    for t in _chat.turns(ticket):
        st, pid = status.get(t.get("run_id"), ("done", None))
        running = st in ("running", "starting") and pid and _pid_alive(pid)
        out.append({**t, "running": bool(running), **({} if running else _chat.turn_reply(t.get("log")))})
    published = []
    try:
        for line in (_chat.rec_dir(ticket) / "published.jsonl").read_text(encoding="utf-8").splitlines():
            published.append(json.loads(line))
    except (OSError, ValueError):
        pass
    s = _chat.load_session(ticket)
    return {"ok": True, "meta": meta, "turns": out, "session_id": s.get("session_id"),
            "worktree": s.get("worktree"), "pending": _chat.pending_commits(ticket),
            "published": published, "prs": _chat.ticket_prs(ticket)}


def _chat_action(path: str, b: dict) -> tuple:
    """push | action | publish | reset — each a human click in the ticket view."""
    if _BIND_HOST not in _LOOPBACK:
        return {"ok": False, "error": "The Ticket Assistant is available only when Bug Factory is accessed on this computer."}, 403
    ticket = (b.get("ticket") or "").strip()
    if not _TICKET_RE.match(ticket):
        return {"ok": False, "error": "Enter a valid ticket key."}, 400
    busy = _ticket_busy(ticket)
    if busy and path != "/api/chat/publish":
        return {"ok": False, "error": busy}, 409
    if path == "/api/chat/push":
        return _chat.push(ticket, force=bool(b.get("force"))), 200
    if path == "/api/chat/action":
        return _chat.run_action(ticket, b.get("spec") or {}), 200
    if path == "/api/chat/publish":
        return _chat.publish(ticket, b.get("kind", ""), b.get("text", "")), 200
    return _chat.reset(ticket), 200


# ──────────────────────────────── http layer ──────────────────────────────────

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    def _send(self, code: int, ctype: str, body: bytes):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200):
        self._send(code, "application/json", json.dumps(obj).encode())

    def _pid(self, b: dict | None = None) -> str:
        """The product the page is working in (top-bar switch): body "product", else the X-BF-Product header,
        else the Default product setting."""
        want = str((b or {}).get("product") or self.headers.get("X-BF-Product") or "").strip().lower()
        return want if want in {p["id"] for p in _product.list_products()} else _default_product()

    def _evidence_raw(self, q: dict) -> tuple:
        """A log / HAR / AWR file sent as the raw request body (?ticket=&name=), streamed to disk in
        chunks so a 500 MB log never sits in memory, then summarised (core.evidence_files.store_file)."""
        from pvs_bug_factory.core import evidence_files as _ef
        key = (q.get("ticket", [""])[0] or "").strip()
        name = Path((q.get("name", [""])[0] or "upload").strip()).name
        n = int(self.headers.get("Content-Length", 0) or 0)
        if not _TICKET_RE.match(key) and not re.match(r"^ISSUE-\d+$", key):
            self._drain(n)
            return {"ok": False, "error": "Evidence files need a single ticket or issue key."}, 400
        if n <= 0 or n > _ef.MAX_LOG_BYTES:
            self._drain(n)
            return {"ok": False, "error": f"The file is empty or larger than {_ef.MAX_LOG_BYTES // 2**20} MB."}, 400
        d = _ef.evidence_dir(key)
        tmp = d / f".upload_{os.getpid()}_{threading.get_ident()}_{int(time.time() * 1000)}"
        try:
            with open(tmp, "wb") as f:
                os.chmod(tmp, 0o600)
                left = n
                while left > 0:
                    chunk = self.rfile.read(min(1 << 20, left))
                    if not chunk:
                        break
                    f.write(chunk)
                    left -= len(chunk)
            if left:
                return {"ok": False, "error": "The upload was interrupted."}, 400
            res = _ef.store_file(key, name, tmp, source="upload")
        except ValueError as e:
            return {"ok": False, "error": str(e)}, 400
        finally:
            if tmp.exists():
                tmp.unlink()
        m = res["meta"]
        return {"ok": True, "kind": res["kind"], "file": m.get("file"), "started": m.get("started", ""),
                "window": m.get("window", ""), "first": m.get("first", ""), "last": m.get("last", ""),
                "lines": m.get("lines", 0), "errors": m.get("errors", 0)}, 200

    def _drain(self, n: int) -> None:
        while n > 0:
            chunk = self.rfile.read(min(1 << 20, n))
            if not chunk:
                break
            n -= len(chunk)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length", 0) or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}

    # ---- GET ----
    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            try:
                self._send(200, "text/html; charset=utf-8", _INDEX.read_bytes())
            except FileNotFoundError:
                self._send(500, "text/plain", b"index.html missing")
            return
        if u.path in ("/styles.css", "/app.js", "/logo.png", "/logo-mark.png"):
            f = _WEBUI_DIR / u.path.lstrip("/")
            ctype = {"css": "text/css", "js": "application/javascript",
                     "png": "image/png"}[u.path.rsplit(".", 1)[-1]]
            if not u.path.endswith(".png"):
                ctype += "; charset=utf-8"
            try:
                self._send(200, ctype, f.read_bytes())
            except FileNotFoundError:
                self._send(404, "text/plain", b"not found")
            return
        if u.path == "/api/tickets":
            pid = self._pid()
            return self._json({"tickets": _of_product(_list_tickets(), pid), "stats": _ticket_stats(pid)})
        if u.path == "/api/tokens":
            return self._json(_total_tokens())
        if u.path == "/api/kb":
            return self._json(_kb(self._pid()))
        if u.path == "/api/kb/shared":
            from pvs_bug_factory.core import kb_sync as _kbs
            return self._json({**_kbs.status(), "running": _KB_SYNC.get("running", False)})
        if u.path == "/api/envs":
            return self._json({"envs": _list_envs_masked()})
        if u.path == "/api/envs/discover":
            return self._json(_discover_status(q.get("job", [""])[0]))
        if u.path == "/api/tests":
            return self._json({"batches": _test_batches(), "running": _test_running(),
                               "approvals": _approvals(), "chrome": _cdp_alive(),
                               "tester_problem": _retest.tester_problem(), "envs": _retest.env_options(),
                               "auto_post": _cfg.TEST_AUTO_POST_VERIFIED})
        if u.path == "/api/approvals":
            return self._json({"approvals": _approvals()})
        if u.path == "/api/jira/options":
            return self._json(_jira_options(q.get("source", [""])[0], q.get("products", ["pvs"])[0]))
        if u.path == "/api/jira/users":
            return self._json(_jira_users(q.get("q", [""])[0], q.get("products", ["pvs"])[0],
                                          q.get("account", [""])[0]))
        if u.path == "/api/nightly":
            return self._json(_nightly_status())
        if u.path == "/api/config":
            return self._json({"jira_base": _cfg.JIRA_BASE_URL})
        if u.path == "/api/settings":
            cur = _cfg_values()
            groups = {}
            for s in _SETTINGS_SPEC:
                item = {k: s.get(k) for k in ("key", "type", "label", "help", "options", "option_labels", "default",
                                              "widget", "source")}
                item["value"] = cur[s["key"]]
                groups.setdefault(s["g"], []).append(item)
            return self._json({"groups": groups})
        if u.path == "/api/products":
            return self._json({"products": _product.list_products(), "default": _default_product()})
        if u.path == "/api/runs":
            c = _db()
            for rid, pid in c.execute("SELECT id, pid FROM runs WHERE status='running'"):
                if not pid or not _pid_alive(pid):
                    c.execute("UPDATE runs SET status='done' WHERE id=?", (rid,))
            c.commit()
            try:
                limit = max(1, min(int(q.get("limit", ["100"])[0]), 500))
            except ValueError:
                limit = 100
            pid = self._pid()
            rows = [dict(zip(["id", "created", "input", "mode", "base", "status", "logfile", "ticket", "product"], r))
                    for r in c.execute("SELECT id,created,input,mode,base,status,logfile,ticket,product "
                                       "FROM runs ORDER BY id DESC LIMIT ?", (limit * 3,))]
            rows = [r for r in rows if _run_product(r["input"], r["product"]) == pid][:limit]
            for r in rows:
                lf = Path(r["logfile"]) if r["logfile"] else None
                try:
                    st = lf.stat() if lf else None
                except OSError:
                    st = None
                r["log_bytes"] = st.st_size if st else 0
                r["updated"] = st.st_mtime if st else r["created"]
            c.close()
            return self._json({"runs": rows})
        if u.path == "/api/stream":
            return self._stream(q.get("run", [""])[0])
        if u.path == "/api/log":
            return self._log_file(q.get("run", [""])[0])
        if u.path == "/api/issues":
            from pvs_bug_factory.core import issues
            pid = self._pid()
            with _product.scoped(pid):     # this product's repos; its own issues only
                items = issues.list_all()
                if pid == "pvr":    # PV Reports shows its own issues; other products list as before
                    items = [i for i in items if i.get("product") == "pvr"]
                return self._json({"issues": items, "repos": issues._repos()})
        if u.path == "/api/chat":
            t = (q.get("ticket", [""])[0]).strip()
            with _product.scoped(_ticket_pid(t)):
                return self._json(_chat_state(t))
        if u.path == "/api/snyk/runs":
            return self._json({"runs": _snyk_runs(), "epic": _snyk.SNYK_EPIC,
                               "products": {k: v["label"] for k, v in _snyk.PRODUCTS.items()}})
        if u.path == "/api/snyk/report":
            rid = q.get("run", [""])[0]
            f = _SNYK_DIR / rid / "report.md" if rid.isdigit() else None
            if not f or not f.is_file():
                f = _SNYK_DIR / rid / "comparison.md" if rid.isdigit() else None
            if not f or not f.is_file():
                return self._send(404, "text/plain", b"no report yet")
            return self._send(200, "text/plain; charset=utf-8", f.read_bytes())
        self._send(404, "text/plain", b"not found")

    # ---- POST ----
    def do_POST(self):
        u = urlparse(self.path)
        # A page on another site can't drive this UI (no auth: localhost is the boundary).
        origin = self.headers.get("Origin")
        if origin and (urlparse(origin).hostname or "") not in _LOOPBACK:
            return self._json({"ok": False, "error": "Requests from other sites are not accepted."}, 403)
        if u.path == "/api/evidence/raw":         # large files: streamed, never parsed as JSON
            return self._json(*self._evidence_raw(parse_qs(u.query)))
        b = self._body()
        if u.path == "/api/issues":
            pid = self._pid(b)
            with _product.scoped(pid):
                return self._json(*_issue_create({**b, "_product": pid}))
        if u.path == "/api/chat/send" or u.path in ("/api/chat/push", "/api/chat/action",
                                                     "/api/chat/publish", "/api/chat/reset"):
            with _product.scoped(_ticket_pid((b.get("ticket") or "").strip(), self._pid(b))):
                if u.path == "/api/chat/send":
                    return self._json(*_chat_send(b))
                return self._json(*_chat_action(u.path, b))
        if u.path == "/api/chat/send":
            return self._json(*_chat_send(b))
        if u.path in ("/api/chat/push", "/api/chat/action", "/api/chat/publish", "/api/chat/reset"):
            return self._json(*_chat_action(u.path, b))
        if u.path == "/api/run":
            inp = (b.get("input") or "").strip()
            if not inp:
                return self._json({"ok": False, "error": "Enter ticket keys or a JQL query."}, 400)
            if not _product.features(self._pid(b))["fix"]:
                pv = _product.view(self._pid(b))
                return self._json({"ok": False, "error": f"{pv.PRODUCT_NAME} is not yet configured to run on this "
                                                         "computer. Its product pack is planned."})
            rid = _launch(inp, b.get("mode", "live"), b.get("base", ""),
                          b.get("env_url", ""), self._pid(b),
                          force_pr=bool(b.get("force_pr")), jira_fields=bool(b.get("jira_fields")),
                          include_processed=bool(b.get("include_processed")),
                          incident_at=str(b.get("incident_at") or "").strip(),
                          auto_audit=bool(b.get("auto_audit", True)))
            return self._json({"ok": True, "run": rid})
        if u.path == "/api/evidence":
            return self._json(*_evidence_upload(b))
        if u.path == "/api/resume":
            t = (b.get("ticket") or "").strip()
            rid = _launch(t, b.get("mode", "live"), b.get("base", ""),
                          b.get("env_url", ""), _product.for_ticket(t), resume=True)
            return self._json({"ok": True, "run": rid})
        if u.path == "/api/selfheal":
            return self._json(_self_heal((b.get("ticket") or "").strip(),
                                         b.get("kind", "retry"),
                                         b.get("base", ""), b.get("env_url", "")))
        if u.path == "/api/audit":
            return self._json(_audit((b.get("ticket") or "").strip(), fix=bool(b.get("fix"))))
        if u.path == "/api/finalise":
            keys = [k for k in re.findall(r"[A-Z][A-Z0-9]+-\d+", str(b.get("tickets") or b.get("ticket") or ""))]
            if not keys:
                return self._json({"ok": False, "error": "Enter at least one ticket key."})
            if len(keys) == 1:
                r = _finalise(keys[0])
                r.pop("proc", None)
                return self._json(r)
            threading.Thread(target=_finalise_batch, args=(list(dict.fromkeys(keys)),), daemon=True).start()
            return self._json({"ok": True, "queued": keys,
                               "message": f"Finalizing {len(keys)} tickets, {_cfg.FINALISE_CONCURRENCY} at a time."})
        if u.path == "/api/test":
            if not _product.features(self._pid(b))["test"]:
                return self._json({"ok": False, "error": "Verification is currently available for PV Signal only."})
            return self._json(_test_start(b))
        if u.path == "/api/test/stop":
            (_retest.tester() / "runs" / "_bulk" / "STOP").touch()
            return self._json({"ok": True, "message": "the batch stops after the ticket it is on"})
        if u.path == "/api/test/post":
            return self._json(_test_post((b.get("ticket") or "").strip(), b.get("run")))
        if u.path == "/api/test/open":
            return self._json(_test_open((b.get("ticket") or "").strip(), b.get("run"), b.get("what", "doc")))
        if u.path == "/api/test/signin":
            return self._json(_test_signin(b.get("env") or ""))
        if u.path == "/api/test/restore":
            return self._json(_test_restore(b.get("run")))
        if u.path == "/api/test/fix":
            t = (b.get("ticket") or "").strip()
            if not _TICKET_RE.match(t):
                return self._json({"ok": False, "error": "Enter a valid ticket key."})
            ctx = _retest.fix_context(t)
            if not ctx:
                return self._json({"ok": False, "error": f"{t} has no completed verification to fix from."})
            r = _finalise(t, retest_ctx=ctx)
            r.pop("proc", None)
            return self._json(r)
        if u.path == "/api/approvals":
            return self._json(_approve(b.get("id", ""), b.get("decision", "")))
        if u.path == "/api/snyk":
            return self._json(_snyk_launch(b.get("product", "pvs"), b.get("release", ""), b.get("ticket", ""),
                                           full_suite=bool(b.get("full_suite", True)),
                                           auto_audit=bool(b.get("auto_audit", True))))
        if u.path == "/api/kill":
            return self._json(_kill(run_id=b.get("run"), ticket=(b.get("ticket") or "").strip()))
        if u.path == "/api/budget":
            _set_setting("token_budget", str(int(b.get("budget", 0) or 0)))
            return self._json({"ok": True})
        if u.path == "/api/settings":
            saved = 0
            for k, v in (b.get("settings") or {}).items():
                spec = _SETTINGS_BY_KEY.get(k)
                if not spec:
                    continue
                sv = v
                if spec["type"] == "bool":
                    sv = "true" if (v is True or str(v).lower() in ("true", "1", "yes", "on")) else "false"
                elif spec["type"] in ("int", "float"):
                    try:
                        sv = str(int(v)) if spec["type"] == "int" else str(float(v))
                    except (TypeError, ValueError):
                        continue
                elif spec["type"] == "enum" and v not in (spec.get("options") or []):
                    continue
                _set_setting("cfg:" + k, str(sv))
                saved += 1
            return self._json({"ok": True, "saved": saved})
        if u.path == "/api/settings/reset":
            for s in _SETTINGS_SPEC:
                _del_setting("cfg:" + s["key"])
            return self._json({"ok": True})
        if u.path == "/api/envs":
            try:
                return self._json(_write_env(b))
            except Exception as e:  # noqa: BLE001
                return self._json({"ok": False, "error": str(e)[:200]}, 500)
        if u.path == "/api/envs/discover":
            return self._json(_start_discover(b))
        if u.path == "/api/kb/sync":
            return self._json(_start_kb_sync())
        if u.path == "/api/envs/test":
            return self._json(_test_env((b.get("name") or "").strip()))
        self._send(404, "text/plain", b"not found")

    # ---- SSE live log ----
    def _run_log(self, run_id: str):
        """(logfile, pid) of a run, or None. The path comes from the runs table only."""
        if not str(run_id).isdigit():
            return None
        c = _db()
        row = c.execute("SELECT logfile, pid FROM runs WHERE id=?", (int(run_id),)).fetchone()
        c.close()
        return (Path(row[0]), row[1]) if row and row[0] else None

    def _log_file(self, run_id: str):
        """The whole log of one run as plain text (the page shows only its tail)."""
        found = self._run_log(run_id)
        if not found or not found[0].is_file():
            self._send(404, "text/plain", b"no such run")
            return
        self._send(200, "text/plain; charset=utf-8", found[0].read_bytes())

    def _stream(self, run_id: str):
        """SSE: the run's log, interleaved with the live agent transcript of the ticket being worked.

        The pipeline log only says "launching coherent agent session"; the agent's own steps go to
        RUN_DIR/transcript_<KEY>.jsonl (stream-json), which the page already knows how to render.
        Each event id is "<log offset>|<KEY>|<transcript offset>" so a reconnect resumes both."""
        found = self._run_log(run_id)
        if not found:
            self._send(404, "text/plain", b"no such run")
            return
        logfile, pid = found
        try:   # the agent's live transcript is shown for PV Reports runs only
            c = _db(); row = c.execute("SELECT product FROM runs WHERE id=?", (int(run_id),)).fetchone(); c.close()
            follow = bool(row and (row[0] or "") == "pvr")
        except Exception:  # noqa: BLE001
            follow = False
        pos, tkey, tpos = 0, "", 0
        last_id = (self.headers.get("Last-Event-ID") or "").split("|")
        try:
            pos = max(0, int(last_id[0] or 0))
            if len(last_id) == 3 and _TICKET_RE.match(last_id[1]):
                tkey, tpos = last_id[1], max(0, int(last_id[2] or 0))
        except ValueError:
            pos, tkey, tpos = 0, "", 0
        launch_re = re.compile(r"\[([A-Z][A-Z0-9]+-\d+)\] launching coherent agent session")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        deadline = time.time() + 3600

        def send_lines(text: str) -> None:
            for ln in text.splitlines():
                self.wfile.write(f"data: {ln}\n\n".encode())

        try:
            while time.time() < deadline:
                alive = bool(pid and _pid_alive(pid))
                wrote = False
                if logfile.exists():
                    with open(logfile, "rb") as fh:
                        fh.seek(pos)
                        raw = fh.read()
                    if alive and raw and not raw.endswith(b"\n"):
                        raw = raw[:raw.rfind(b"\n") + 1]     # a line still being written waits
                    chunk = raw.decode("utf-8", errors="replace")
                    pos += len(raw)
                    if chunk:
                        send_lines(chunk)
                        wrote = True
                        for m in (launch_re.finditer(chunk) if follow else ()):   # new session / retry: from the top
                            tkey, tpos = m.group(1), 0
                if tkey:
                    tf = _LOGS_DIR / f"transcript_{tkey}.jsonl"
                    # A finished run: show the transcript only if no later run of the ticket rewrote it.
                    stale = (not alive and tf.is_file() and logfile.exists()
                             and tf.stat().st_mtime > logfile.stat().st_mtime + 120)
                    if tf.is_file() and not stale:
                        size = tf.stat().st_size
                        if size < tpos:                       # truncated by a retry
                            tpos = 0
                        if size > tpos:
                            with open(tf, "rb") as fh:
                                fh.seek(tpos)
                                traw = fh.read(4_000_000)
                            traw = traw[:traw.rfind(b"\n") + 1]
                            tpos += len(traw)
                            if traw:
                                send_lines(traw.decode("utf-8", errors="replace"))
                                wrote = True
                if wrote:
                    self.wfile.write(f"id: {pos}|{tkey}|{tpos}\n\n".encode())
                    self.wfile.flush()
                elif not alive and logfile.exists():
                    # the run exited and its log is drained: tell the page to close
                    # (else EventSource reconnects and replays the whole log)
                    self.wfile.write(b"event: end\ndata: done\n\n")
                    self.wfile.flush()
                    return
                time.sleep(1.0)
        except (BrokenPipeError, ConnectionResetError):
            return

def _label_backfill_once() -> None:
    """First start only: label the tickets analysed before runs added the Bug_Factory label.
    Logs to logs/label_backfill.log; the marker in ~/.pvsignal keeps it one-time."""
    if _label_backfill.MARKER.exists():
        return
    _LOGS_DIR.mkdir(exist_ok=True)
    h = logging.FileHandler(_LOGS_DIR / "label_backfill.log")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    for name in ("pvs_bug_factory.label_backfill", "pvs_bug_factory.jira"):
        lg = logging.getLogger(name)
        lg.addHandler(h)
        lg.setLevel(logging.INFO)
    try:
        _label_backfill.run_once()
    except Exception as e:  # noqa: BLE001
        logging.getLogger("pvs_bug_factory.label_backfill").error("label backfill crashed: %s", e)


# ───────────────────────── PV Signal pack features (products/pvs/) ─────────────────────────
# Imported last: these modules import the server's shared state and helpers defined above.
from pvs_bug_factory.products.pvs.review import (  # noqa: E402,F401
    _FACTORY_OWNED_SKILLS,
    _NG_SKILLS,
    _SKILL_OUTPUT_RULE,
    _audit,
    _bundled_skill,
    _diff_check,
    _ensure_ng_skills,
    _ensure_skill,
    _finalise,
    _finalise_prompt,
    _ng_audit,
    _ng_review_rule,
    _ng_spec_how,
    _observed_case_rule,
    _ticket_prs,
    _write_run_spec,
)
from pvs_bug_factory.products.pvs.environments.web import (  # noqa: E402,F401
    _DISCOVER_JOBS,
    _DISCOVER_LOCK,
    _MASK,
    _build_block,
    _discover_status,
    _list_envs_masked,
    _mask_env,
    _preserve_secrets,
    _start_discover,
    _tcp,
    _test_env,
    _write_env,
)
from pvs_bug_factory.products.pvs.tester.web import (  # noqa: E402,F401
    _CDP,
    _approvals,
    _approve,
    _cdp_alive,
    _retest,
    _test_batches,
    _test_find,
    _test_open,
    _test_post,
    _test_restore,
    _test_running,
    _test_signin,
    _test_start,
)
from pvs_bug_factory.products.pvs.snyk.web import (  # noqa: E402,F401
    _SNYK_DIR,
    _snyk_after,
    _snyk_cleanup,
    _snyk_launch,
    _snyk_result,
    _snyk_runs,
)


def main():
    ap = argparse.ArgumentParser(description="Bug Factory local web UI (stdlib only).")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    global _BIND_HOST
    _BIND_HOST = args.host
    _db().close()  # ensure schema
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    threading.Thread(target=_label_backfill_once, daemon=True).start()
    threading.Thread(target=_nightly_loop, daemon=True).start()
    print(f"Bug Factory UI → http://{args.host}:{args.port}   (Ctrl-C to stop)")
    print(f"  launching runs from: {_PROJECTS_DIR}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")

