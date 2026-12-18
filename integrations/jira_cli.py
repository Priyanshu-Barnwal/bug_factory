"""
Jira command line for headless skills (finalise), on the factory's own REST client.

Headless `claude -p` runs cannot rely on any Jira MCP being installed on the operator's
machine, so the finalise skill calls this instead:

  python -m pvs_bug_factory.integrations.jira_cli get        --ticket PVR-1
  python -m pvs_bug_factory.integrations.jira_cli comment    --ticket PVR-1 --file c.md [--dry-run]
  python -m pvs_bug_factory.integrations.jira_cli set-fields --ticket PVR-1 --file f.json [--dry-run]
  python -m pvs_bug_factory.integrations.jira_cli link       --type Duplicate --inward PVR-1 --outward PVR-2 [--dry-run]
  python -m pvs_bug_factory.integrations.jira_cli whoami
  python -m pvs_bug_factory.integrations.jira_cli find-user  --query "First Last"
  python -m pvs_bug_factory.integrations.jira_cli transition --ticket PVR-1 --to-review --pr <url> [--dry-run]

Deliberately absent: assignee changes, worklogs, deletes, free transitions. set-fields only
writes the allow-listed attribution/classification fields and never replaces a value
that is already set (reported as kept_existing) — except a Bug Classification that still
holds a workflow placeholder (config.BUG_CLASS_PLACEHOLDERS, e.g. "Being Reviewed").
`transition --to-review` only walks the product pack's finalise.move_path (off when the pack
has none), only with an open, non-draft PR for the ticket, and never sends an assignee. The seven analysis fields (RCA, CA,
PA, impacts) go through integrations/jira_fields.py, which has the same rule.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

import requests

from pvs_bug_factory import config
from pvs_bug_factory.core import product as _product
from pvs_bug_factory.integrations import jira_client as jc

_KEY_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")

# Fields set-fields may write (Jira select/user/text fields of the bug workflow).
SETTABLE = {
    "customfield_11750": "Internal Release Bug (IRB)",
    "customfield_11874": "Introduced by Developer",
    "customfield_11896": "Injected Phase",
    "customfield_11935": "Dev Root Cause",
    "customfield_11897": "Earliest Detection Phase",
    "customfield_11786": "Bug Classification",
    "customfield_11887": "Client Bug ID",
}


def _key(k: str) -> str:
    k = (k or "").strip().upper()
    if not _KEY_RE.match(k):
        raise SystemExit(f"invalid ticket key: {k!r}")
    return k


def _req(method: str, path: str, **kw):
    r = requests.request(method, f"{config.JIRA_API_V3_URL}{path}", auth=jc._auth(),
                         headers={"Accept": "application/json"}, timeout=30, **kw)
    if r.status_code >= 400:
        raise SystemExit(f"Jira {method} {path} -> HTTP {r.status_code}: {r.text[:300]}")
    return r.json() if r.text.strip() else {}


def _empty(v) -> bool:
    return v in (None, "", [], {}) or (isinstance(v, dict) and not any(v.values()))


def _replaceable(fid: str, v, placeholders) -> bool:
    """Empty, or a Bug Classification still on its workflow placeholder ("Being Reviewed")."""
    if _empty(v):
        return True
    return (fid == "customfield_11786" and isinstance(v, dict)
            and str(v.get("value", "")).strip().lower() in {p.lower() for p in placeholders})


def cmd_get(a) -> dict:
    k = _key(a.ticket)
    fields = ["summary", "status", "assignee", "fixVersions", "issuelinks", "labels", "comment",
              "environment", "description"] + list(SETTABLE) + ([config.JIRA_FIELD_REPORTED_VERSION]
                                                               if config.JIRA_FIELD_REPORTED_VERSION else [])
    f = _req("GET", f"/issue/{k}", params={"fields": ",".join(fields)}).get("fields", {})
    comments = [{"id": c.get("id"), "author": (c.get("author") or {}).get("displayName", ""),
                 "created": c.get("created", ""), "text": jc._adf_to_text(c.get("body")).strip()[:4000]}
                for c in ((f.get("comment") or {}).get("comments") or [])]
    links = []
    for ln in f.get("issuelinks") or []:
        other = ln.get("outwardIssue") or ln.get("inwardIssue") or {}
        links.append({"type": (ln.get("type") or {}).get("name", ""), "key": other.get("key", ""),
                      "direction": "outward" if ln.get("outwardIssue") else "inward"})
    return {
        "key": k, "summary": f.get("summary", ""),
        "status": (f.get("status") or {}).get("name", ""),
        "assignee": (f.get("assignee") or {}).get("displayName", ""),
        "fix_versions": [v.get("name") for v in f.get("fixVersions") or []],
        "reported_versions": jc._version_names(f.get(config.JIRA_FIELD_REPORTED_VERSION))
        if config.JIRA_FIELD_REPORTED_VERSION else [],
        "labels": f.get("labels") or [],
        "environment": jc._adf_to_text(f.get("environment")).strip(),
        "description": jc._adf_to_text(f.get("description")).strip()[:8000],
        "fields": {fid: f.get(fid) for fid in SETTABLE},
        "links": links, "comments": comments,
    }


def cmd_comment(a) -> dict:
    k = _key(a.ticket)
    text = open(a.file, encoding="utf-8").read().strip()
    if not text:
        raise SystemExit("comment file is empty")
    if a.dry_run:
        return {"ok": True, "dry_run": True, "ticket": k, "chars": len(text)}
    return {"ok": jc.post_text(k, text), "ticket": k}


def cmd_set_fields(a) -> dict:
    k = _key(a.ticket)
    want = json.load(open(a.file, encoding="utf-8"))
    if not isinstance(want, dict):
        raise SystemExit("fields file must be a JSON object {field_id: value}")
    bad = [fid for fid in want if fid not in SETTABLE]
    if bad:
        raise SystemExit(f"refused: not settable here: {bad} (allowed: {sorted(SETTABLE)})")
    cur = _req("GET", f"/issue/{k}", params={"fields": ",".join(want)}).get("fields", {})
    ph = _product.view(_product.for_ticket(k)).BUG_CLASS_PLACEHOLDERS
    write = {fid: v for fid, v in want.items() if _replaceable(fid, cur.get(fid), ph)}
    kept = sorted(set(want) - set(write))
    if a.dry_run or not write:
        return {"ok": True, "dry_run": a.dry_run, "would_write": sorted(write), "kept_existing": kept}
    _req("PUT", f"/issue/{k}", json={"fields": write})
    return {"ok": True, "written": sorted(write), "kept_existing": kept}


def cmd_link(a) -> dict:
    inward, outward = _key(a.inward), _key(a.outward)
    body = {"type": {"name": a.type}, "inwardIssue": {"key": inward}, "outwardIssue": {"key": outward}}
    if a.dry_run:
        return {"ok": True, "dry_run": True, **body}
    _req("POST", "/issueLink", json=body)
    return {"ok": True, "type": a.type, "inward": inward, "outward": outward}


_PR_URL_RE = re.compile(r"^https://github\.com/[\w.-]+/[\w.-]+/pull/\d+$")


def _pr_ready(url: str, key: str) -> str:
    """'' when `url` is an open, non-draft PR whose title or branch names `key`; else the reason."""
    if not _PR_URL_RE.match(url or ""):
        return f"not a GitHub PR URL: {url!r}"
    try:
        r = subprocess.run(["gh", "pr", "view", url, "--json", "state,isDraft,title,headRefName"],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"gh pr view failed: {e}"
    if r.returncode != 0:
        return f"gh pr view failed: {r.stderr.strip()[:200]}"
    pr = json.loads(r.stdout or "{}")
    if pr.get("state") != "OPEN":
        return f"PR is {pr.get('state')}, not OPEN"
    if pr.get("isDraft"):
        return "PR is still a draft"
    if key not in (pr.get("title", "") + " " + pr.get("headRefName", "")).upper():
        return f"PR title/branch does not name {key}"
    return ""


def cmd_transition(a) -> dict:
    """Walk the product's finalise.move_path (e.g. Development in Progress → Ready for Code Review).
    Each hop takes the one available transition whose target is the next status; nothing else."""
    k = _key(a.ticket)
    P = _product.view(_product.for_ticket(k))
    path = list(P.FINALISE_MOVE_PATH or [])
    if not path:
        raise SystemExit(f"refused: {P.PRODUCT_NAME} has no finalise.move_path — the factory does not "
                         "transition its tickets")
    why = _pr_ready(a.pr, k)
    if why:
        raise SystemExit(f"refused: {why}")
    status = (_req("GET", f"/issue/{k}", params={"fields": "status"}).get("fields", {})
              .get("status") or {}).get("name", "")
    start = status
    if status == path[-1]:
        return {"ok": True, "ticket": k, "status": status, "moved": [], "note": "already there"}
    # Resume from wherever the ticket already is on the path (e.g. already Development in Progress).
    todo = path[path.index(status) + 1:] if status in path else path
    moved = []
    for target in todo:
        ts = _req("GET", f"/issue/{k}/transitions", params={"expand": "transitions.fields"}).get("transitions", [])
        hits = [t for t in ts if (t.get("to") or {}).get("name") == target]
        if not hits:
            avail = [f"{t.get('id')} {t.get('name')} -> {(t.get('to') or {}).get('name')}" for t in ts]
            raise SystemExit(json.dumps({"ok": False, "ticket": k, "status": status, "moved": moved,
                                         "error": f"no transition from {status!r} to {target!r}",
                                         "available": avail}))
        t = hits[0]
        screen = t.get("fields") or {}
        fields = {fid: v for fid, v in (P.FINALISE_TRANSITION_FIELDS or {}).items()
                  if fid in screen and fid != "assignee"}
        hop = {"id": t.get("id"), "name": t.get("name"), "from": status, "to": target, "fields": sorted(fields)}
        if not a.dry_run:
            body = {"transition": {"id": t.get("id")}}
            if fields:
                body["fields"] = fields
            _req("POST", f"/issue/{k}/transitions", json=body)
        moved.append(hop)
        status = target
        if a.dry_run:      # the next hop's transitions only exist after this one really happens
            break
    if not a.dry_run:
        status = (_req("GET", f"/issue/{k}", params={"fields": "status"}).get("fields", {})
                  .get("status") or {}).get("name", "")
    return {"ok": True, "dry_run": a.dry_run, "ticket": k, "from": start, "status": status, "moved": moved}


def cmd_whoami(_a) -> dict:
    me = _req("GET", "/myself")
    return {"accountId": me.get("accountId"), "displayName": me.get("displayName")}


def cmd_find_user(a) -> dict:
    users = _req("GET", "/user/search", params={"query": a.query, "maxResults": 5})
    return {"users": [{"accountId": u.get("accountId"), "displayName": u.get("displayName")}
                      for u in users if u.get("accountType") == "atlassian"]}


def main() -> int:
    ap = argparse.ArgumentParser(prog="jira_cli", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("get"); g.add_argument("--ticket", required=True)
    c = sub.add_parser("comment"); c.add_argument("--ticket", required=True); c.add_argument("--file", required=True)
    c.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("set-fields"); s.add_argument("--ticket", required=True); s.add_argument("--file", required=True)
    s.add_argument("--dry-run", action="store_true")
    ln = sub.add_parser("link"); ln.add_argument("--type", required=True, choices=["Duplicate", "Relates"])
    ln.add_argument("--inward", required=True); ln.add_argument("--outward", required=True)
    ln.add_argument("--dry-run", action="store_true")
    tr = sub.add_parser("transition"); tr.add_argument("--ticket", required=True)
    tr.add_argument("--to-review", action="store_true", required=True,
                    help="walk the product's finalise.move_path (the only transition offered)")
    tr.add_argument("--pr", required=True, help="the ticket's open, non-draft PR URL")
    tr.add_argument("--dry-run", action="store_true")
    sub.add_parser("whoami")
    fu = sub.add_parser("find-user"); fu.add_argument("--query", required=True)
    a = ap.parse_args()
    out = {"get": cmd_get, "comment": cmd_comment, "set-fields": cmd_set_fields, "link": cmd_link,
           "transition": cmd_transition, "whoami": cmd_whoami, "find-user": cmd_find_user}[a.cmd](a)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
