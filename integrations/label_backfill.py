"""
One-time backfill of the Bug_Factory label onto tickets analysed before runs
started adding it (see jira_client.add_label).

A ticket qualifies when this install's logs say a live run posted its RCA comment,
or when it carries a Bug Factory RCA comment written by this user's Jira account.
Only the `add` label operation is used. Once a scan completes, a marker in
~/.pvsignal stops it from running again — also across `bugfactory.py setup --from` updates.
A scan that cannot reach Jira writes no marker, so the next start retries.

Manual:  python -m pvs_bug_factory.integrations.label_backfill [--plan] [--force]
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import time
from pathlib import Path

import requests

from pvs_bug_factory import config
from pvs_bug_factory.integrations import jira_client

logger = logging.getLogger("pvs_bug_factory.label_backfill")

MARKER = Path(config.ENVS_YML_PATH).expanduser().parent / "label_backfill.done"
_LOGS_DIR = Path(__file__).resolve().parent.parent / "logs"
_POSTED_RE = re.compile(r"posted RCA/CA comment to ([A-Z][A-Z0-9]+-\d+)")
_COMMENT_HEADING = "AI Bug Analysis (PVS Bug Factory)"   # comments written before 30-Nov-2026
_COMMENT_HEADINGS = (_COMMENT_HEADING, "AI Bug Analysis (Bug Factory)")


def _api(method: str, path: str, **kw) -> requests.Response:
    """One Jira call, retried on connection drops / 429 / 5xx (a scan makes hundreds)."""
    for attempt in range(4):
        try:
            r = requests.request(method, config.JIRA_API_V3_URL + path, auth=jira_client._auth(),
                                 headers=jira_client._headers(), timeout=40, **kw)
            if r.status_code != 429 and r.status_code < 500:
                return r
        except requests.ConnectionError:
            if attempt == 3:
                raise
        time.sleep(2 ** attempt)
    return r


def _keys_from_logs() -> set:
    keys = set()
    for f in list(_LOGS_DIR.glob("*.log")) + list(_LOGS_DIR.glob("*.out")):
        try:
            keys |= set(_POSTED_RE.findall(f.read_text(errors="replace")))
        except OSError:
            pass
    return keys


def _keys_from_jira(my_account: str, skip: set) -> set:
    """Unlabelled tickets holding a Bug Factory RCA comment authored by `my_account`."""
    label = config.JIRA_BUG_FACTORY_LABEL
    jql = ("(" + " OR ".join(f'comment ~ "\\"{h}\\""' for h in _COMMENT_HEADINGS) + ") "
           f'AND (labels IS EMPTY OR labels != "{label}")')
    found, token = set(), None
    while True:
        body = {"jql": jql, "fields": ["labels"], "maxResults": 100}
        if token:
            body["nextPageToken"] = token
        r = _api("POST", "/search/jql", json=body)
        r.raise_for_status()
        data = r.json()
        found |= {i["key"] for i in data.get("issues", [])}
        token = data.get("nextPageToken")
        if not token or data.get("isLast"):
            break
    mine = set()
    for key in sorted(found - skip):
        r = _api("GET", f"/issue/{key}/comment", params={"maxResults": 100})
        if r.status_code != 200:
            continue
        for c in r.json().get("comments", []):
            if ((c.get("author") or {}).get("accountId") == my_account
                    and any(h in json.dumps(c.get("body")) for h in _COMMENT_HEADINGS)):
                mine.add(key)
                break
    return mine


def run(plan: bool = False) -> dict | None:
    """Scan and label. plan=True only reports what it would label. Returns a summary,
    or None when Jira is not usable (no credentials / unreachable)."""
    if not (config.JIRA_USER_EMAIL and config.JIRA_API_TOKEN):
        logger.info("label backfill: no Jira credentials yet — will retry on next start")
        return None
    label = config.JIRA_BUG_FACTORY_LABEL
    try:
        me = _api("GET", "/myself")
        me.raise_for_status()
        from_logs = _keys_from_logs()
        from_jira = _keys_from_jira(me.json()["accountId"], skip=from_logs)
    except (requests.RequestException, KeyError, ValueError) as e:
        logger.warning("label backfill: Jira not reachable (%s) — will retry on next start", e)
        return None

    todo, already, missing = [], [], []
    for key in sorted(from_logs | from_jira):
        r = _api("GET", f"/issue/{key}", params={"fields": "labels"})
        if r.status_code != 200:
            missing.append(key)
        elif label in (r.json().get("fields", {}).get("labels") or []):
            already.append(key)
        else:
            todo.append(key)

    labelled, failed = [], []
    if not plan:
        for key in todo:
            (labelled if jira_client.add_label(key, label) else failed).append(key)
    summary = {"from_logs": len(from_logs), "from_jira": len(from_jira),
               "already_labelled": len(already), "not_found": missing,
               "to_label" if plan else "labelled": todo if plan else labelled, "failed": failed}
    logger.info("label backfill %s: %s", "plan" if plan else "done",
                {k: (len(v) if isinstance(v, list) else v) for k, v in summary.items()})
    return summary


def run_once() -> None:
    """Startup hook: run the backfill unless a previous scan already completed."""
    if MARKER.exists():
        return
    summary = run()
    if summary is None:
        return
    MARKER.parent.mkdir(parents=True, exist_ok=True)
    MARKER.write_text(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), **summary}, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description="Backfill the Bug_Factory Jira label.")
    ap.add_argument("--plan", action="store_true", help="only list what would be labelled")
    ap.add_argument("--force", action="store_true", help="run even if the one-time marker exists")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.plan:
        print(json.dumps(run(plan=True), indent=1))
    elif args.force:
        MARKER.unlink(missing_ok=True)
        run_once()
    else:
        run_once()


if __name__ == "__main__":
    main()
