"""
Minimal Jira client — fetch tickets (and, in live mode, post RCA comments).

Read path only needs email + API token (basic auth) against the cloud REST v3 API.
Description arrives as ADF (Atlassian Document Format); we flatten it to text for
the agent prompt. Kept dependency-light (requests only).
"""

from __future__ import annotations

import logging
import re
import requests

from pvs_bug_factory import config

logger = logging.getLogger("pvs_bug_factory.jira")

def _fields() -> list:
    """Fields fetched for every ticket. Built per call: a run activates its product (e.g. PVR's
    Reported Version field) after this module is imported."""
    return (["summary", "description", "priority", "status", "labels", "environment", "created",
             "fixVersions", config.JIRA_FIELD_BUG_CLASS]
            + ([config.JIRA_FIELD_REPORTED_VERSION] if config.JIRA_FIELD_REPORTED_VERSION else [])
            + (["reporter", "assignee"] if config.MISSING_ENV_TO_REPORTER else []))


def _version_names(val) -> list:
    """Names from a version-picker field (single or multi)."""
    vals = val if isinstance(val, list) else [val] if val else []
    return [v.get("name", "") for v in vals if isinstance(v, dict) and v.get("name")]


def _auth():
    return (config.JIRA_USER_EMAIL, config.JIRA_API_TOKEN)


def _adf_to_text(node) -> str:
    """Flatten ADF (or plain string) to readable text."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    parts = []
    if isinstance(node, dict):
        if node.get("type") == "text":
            text = node.get("text", "")
            parts.append(text)
            # A link whose visible text is not the URL ("BQA env") keeps its address only in the mark.
            for mark in node.get("marks") or []:
                href = (mark.get("attrs") or {}).get("href") if mark.get("type") == "link" else None
                if href and href not in text:
                    parts.append(f" ({href})")
        # A pasted URL becomes a smart link: a card with the URL in attrs and no text. Without this
        # an Environment field holding only a smart link read as empty and the run dropped to Route B.
        if node.get("type") in ("inlineCard", "blockCard", "embedCard"):
            url = (node.get("attrs") or {}).get("url")
            if url:
                parts.append(url)
        if node.get("type") in ("hardBreak", "paragraph"):
            parts.append("\n")
        for child in node.get("content", []) or []:
            parts.append(_adf_to_text(child))
    elif isinstance(node, list):
        for child in node:
            parts.append(_adf_to_text(child))
    return "".join(parts)


def _normalize(issue: dict) -> dict:
    f = issue.get("fields", {}) or {}
    return {
        "key": issue.get("key", ""),
        "summary": f.get("summary", "") or "",
        "description": _adf_to_text(f.get("description")).strip(),
        "priority": (f.get("priority") or {}).get("name", ""),
        "status": (f.get("status") or {}).get("name", ""),
        "labels": f.get("labels", []) or [],
        "fix_versions": [v.get("name", "") for v in f.get("fixVersions") or [] if isinstance(v, dict)],
        "environment": _adf_to_text(f.get("environment")).strip(),
        "created": (f.get("created") or "")[:10],   # YYYY-MM-DD — anchors the env log search
        "created_at": f.get("created") or "",       # full timestamp + offset — the incident window
        "bug_classification": (bc.get("value", "") if isinstance(
            (bc := f.get(config.JIRA_FIELD_BUG_CLASS)), dict) else (bc or "")),
        # Where the bug was SEEN (PVR: customfield_11895) — base branch when BASE_FROM says so.
        "reported_versions": (_version_names(f.get(config.JIRA_FIELD_REPORTED_VERSION))
                              if config.JIRA_FIELD_REPORTED_VERSION else []),
        **({"reporter_id": (f.get("reporter") or {}).get("accountId", ""),
            "reporter_name": (f.get("reporter") or {}).get("displayName", ""),
            "assignee_id": (f.get("assignee") or {}).get("accountId", "")}
           if config.MISSING_ENV_TO_REPORTER else {}),
    }


def _headers():
    return {"Accept": "application/json"}


def fetch_issue(key: str) -> dict | None:
    """Fetch a single issue by key. Returns a normalized ticket dict or None."""
    if not key or not key.strip():
        raise ValueError("issue key is required")
    url = f"{config.JIRA_API_V3_URL}/issue/{key.strip()}"
    try:
        resp = requests.get(url, params={"fields": ",".join(_fields())},
                            auth=_auth(), headers=_headers(), timeout=30)
        resp.raise_for_status()
        return _normalize(resp.json())
    except requests.RequestException as e:
        logger.error("fetch_issue(%s) failed: %s", key, e)
        return None


def last_status_change(key: str, statuses: list) -> tuple:
    """(timestamp, status) of the latest history change INTO one of `statuses`, or ("", "").
    Read-only; pages through /issue/{key}/changelog. Status names compare case-insensitively."""
    want = {s.lower() for s in statuses or []}
    if not key or not want:
        return "", ""
    url = f"{config.JIRA_API_V3_URL}/issue/{key.strip()}/changelog"
    best, start = ("", ""), 0
    try:
        while True:
            resp = requests.get(url, params={"startAt": start, "maxResults": 100},
                                auth=_auth(), headers=_headers(), timeout=30)
            resp.raise_for_status()
            data = resp.json()
            for h in data.get("values") or []:
                for it in h.get("items") or []:
                    if it.get("field") == "status" and str(it.get("toString", "")).lower() in want:
                        ts = h.get("created") or ""
                        if ts > best[0]:          # same Jira format/offset → string order is time order
                            best = (ts, it.get("toString", ""))
            start += len(data.get("values") or [])
            if data.get("isLast", True) or not data.get("values"):
                break
    except requests.RequestException as e:
        logger.warning("changelog(%s) failed: %s", key, e)
    return best


def search_jql(jql: str, max_results: int = config.MAX_TICKETS_PER_RUN) -> list:
    """Return normalized tickets matching a JQL query."""
    if not jql or not jql.strip():
        raise ValueError("jql is required")
    url = f"{config.JIRA_API_V3_URL}/search/jql"
    tickets, token = [], None
    try:
        while len(tickets) < max_results:
            body = {"jql": jql, "fields": _fields(),
                    "maxResults": min(100, max_results - len(tickets))}
            if token:
                body["nextPageToken"] = token
            resp = requests.post(url, json=body, auth=_auth(), headers=_headers(), timeout=30)
            resp.raise_for_status()
            data = resp.json()
            for issue in data.get("issues", []) or []:
                tickets.append(_normalize(issue))
            token = data.get("nextPageToken")
            if not token:
                break
    except requests.RequestException as e:
        logger.error("search_jql failed: %s", e)
    return tickets[:max_results]


# ─── Comment posting (AIBF-style "AI Bug Analysis" panel) ─────────────────────

def _p(text: str, bold: bool = False) -> dict:
    node = {"type": "text", "text": text}
    if bold:
        node["marks"] = [{"type": "strong"}]
    return {"type": "paragraph", "content": [node]}


_CLAIM_LABELS = {"confirmed": "CONFIRMED", "refuted": "REFUTED", "partially_confirmed": "PARTLY CONFIRMED",
                 "unverified": "NOT VERIFIED", "no_technical_claim": "no technical claim"}


_SYMPTOM_LABELS = {"code": "PVS code defect", "environment": "environment", "configuration": "configuration",
                   "data": "data", "external": "external system", "unexplained": "not established"}


def _symptom_label(cause) -> str:
    if cause == "code":
        return f"{config.PRODUCT_SHORT} code defect"     # the active product's code
    return _SYMPTOM_LABELS.get(cause, cause)


def _rca_ca_adf(exit_json: dict, pr_url: str | None, unaddressed: list | None = None,
                unconfirmed: str = "") -> dict:
    """Build the ADF comment body from an agent exit payload. `unconfirmed` (from
    gates.unconfirmed_reason) turns the analysis into a clearly-labelled hypothesis."""
    rc = exit_json.get("root_cause", {}) or {}
    fix = exit_json.get("fix", {}) or {}
    content = [{"type": "heading", "attrs": {"level": 3},
                "content": [{"type": "text", "text": "AI Bug Analysis (Bug Factory)"}]}]

    if unconfirmed:
        content.append(_p(
            f"⚠ UNCONFIRMED — {unconfirmed}. Treat everything below as a hypothesis to check, "
            "not as the root cause. It was not written to the RCA fields.", bold=True))
        if str(exit_json.get("evidence_to_raise") or "").strip():
            content.append(_p("Evidence needed to confirm or reject it", bold=True))
            content.append(_p(str(exit_json["evidence_to_raise"]).strip()))

    if unaddressed:
        content.append(_p(
            "⚠ This analysis does NOT address the finding(s) in comment(s) by "
            + ", ".join(sorted({c.get('author') or 'a commenter' for c in unaddressed}))
            + ". It was not written to the RCA fields; an engineer must reconcile it with "
              "those comments before relying on it.", bold=True))

    # How each human comment on the ticket was tested — agreement or disagreement is explicit.
    claims = [c for c in (exit_json.get("comment_claims") or [])
              if isinstance(c, dict) and c.get("status") != "no_technical_claim"]
    if claims:
        content.append(_p("Findings from comments on this ticket", bold=True))
        for c in claims:
            who = c.get("author") or f"comment {c.get('comment_id')}"
            label = _CLAIM_LABELS.get(c.get("status"), c.get("status", ""))
            content.append(_p(f"{who}: \"{c.get('claim', '').strip()}\" — {label}. {c.get('evidence', '').strip()}"))

    # Every reported symptom and its own cause, main complaint first, BEFORE the code RCA: a fix for
    # a side defect must not read as the cause of what the reporter saw (PVS-106440).
    symptoms = [r for r in (exit_json.get("reported_symptoms") or []) if isinstance(r, dict)]
    if symptoms and any(not r.get("fixed_by_this_change") for r in symptoms):
        content.append(_p("What the reporter saw, and what caused it", bold=True))
        for i, r in enumerate(symptoms, 1):
            status = ("fixed by this change" if r.get("fixed_by_this_change") else
                      "NOT fixed by this change" if r.get("cause") != "unexplained" else
                      "cause NOT established")
            line = (f"{i}. {r.get('symptom', '').strip()} — cause: {_symptom_label(r.get('cause'))}"
                    f" ({status}). {r.get('evidence', '').strip()}")
            if r.get("action_needed") and not r.get("fixed_by_this_change"):
                line += f" Action: {r['action_needed'].strip()}"
            content.append(_p(line, bold=not r.get("fixed_by_this_change")))

    # External-ownership banner: this is NOT a defect of this product.
    if exit_json.get("verdict") == "external_dependency" and exit_json.get("external_owner"):
        content.append(_p(
            f"⚠ NOT a {config.PRODUCT_SHORT} defect — this must be fixed by: {exit_json['external_owner']}. "
            f"No fix at {config.PRODUCT_SHORT} end.", bold=True))

    content.append(_p("Hypothesis (not confirmed)" if unconfirmed else "Root Cause Analysis", bold=True))
    for i, w in enumerate(rc.get("why_chain", []) or [], 1):
        content.append(_p(f"{i}. {w}"))
    origin = rc.get("origin_location")
    if origin:
        content.append(_p(f"{'Suspected origin' if unconfirmed else 'Origin'}: {origin}", bold=True))

    if fix.get("corrective_action"):
        content.append(_p("Corrective Action", bold=True))
        content.append(_p(fix["corrective_action"]))
    if fix.get("preventive_action"):
        content.append(_p("Preventive Action", bold=True))
        content.append(_p(fix["preventive_action"]))
    if pr_url:
        content.append(_p(f"PR raised: {pr_url}", bold=True))

    panel_info = {"type": "panel", "attrs": {"panelType": "warning" if unconfirmed else "info"},
                  "content": content}
    panel_warn = {"type": "panel", "attrs": {"panelType": "warning"}, "content": [{
        "type": "paragraph",
        "content": [{"type": "text",
                     "text": ("Generated by an automated bug-resolution agent and must be "
                              "reviewed by an engineer before acting on it."),
                     "marks": [{"type": "em"}]}]}]}
    return {"version": 1, "type": "doc", "content": [panel_info, panel_warn]}


_BOT_HEADER = "---- Bug Factory (automated analysis, {date}) ----"


def _append_block(existing: str, block: str) -> str | None:
    """Return `existing` with the pipeline's `block` appended under a marked header,
    or None when that exact block is already present (a re-run adds nothing)."""
    from datetime import date
    existing = (existing or "").rstrip()
    if block in existing:
        return None
    section = _BOT_HEADER.format(date=date.today().isoformat()) + "\n" + block
    return f"{existing}\n\n{section}" if existing else section


def update_rca_fields(issue_key: str, exit_json: dict, pr_url: str | None = None,
                      dry_run: bool = True) -> bool:
    """Append RCA / Corrective Action / Preventive Actions to the dedicated Jira
    custom fields. Opt-in (config.JIRA_WRITE_RCA_FIELDS) — the RCA comment still posts
    by default; this is additive. Same content the comment uses. These are `textarea`
    custom fields, which take a PLAIN STRING via the v2 API (v3 expects ADF).

    NEVER replaces what is there: the current values are read first and the pipeline's
    text is appended below them under a dated header. If the current values cannot be
    read, nothing is written — a failed read must never wipe human-authored entries."""
    rc = exit_json.get("root_cause", {}) or {}
    fix = exit_json.get("fix", {}) or {}
    rca_lines = []
    symptoms = [r for r in (exit_json.get("reported_symptoms") or []) if isinstance(r, dict)]
    if symptoms and any(not r.get("fixed_by_this_change") for r in symptoms):
        rca_lines.append("Reported symptoms and their causes:")
        rca_lines += [f"- {r.get('symptom', '').strip()}: {_symptom_label(r.get('cause'))}"
                      + ("" if r.get("fixed_by_this_change") else " (not fixed by this change)")
                      for r in symptoms]
        rca_lines.append("Code defect fixed by this change:")
    rca_lines += [f"{i}. {w}" for i, w in enumerate(rc.get("why_chain", []) or [], 1)]
    if rc.get("origin_location"):
        rca_lines.append(f"Origin: {rc['origin_location']}")
    if pr_url:
        rca_lines.append(f"PR: {pr_url}")

    fields = {}
    if rca_lines and config.JIRA_FIELD_RCA:
        fields[config.JIRA_FIELD_RCA] = "\n".join(rca_lines).strip()
    if (fix.get("corrective_action") or "").strip() and config.JIRA_FIELD_CA:
        fields[config.JIRA_FIELD_CA] = fix["corrective_action"].strip()
    if (fix.get("preventive_action") or "").strip() and config.JIRA_FIELD_PA:
        fields[config.JIRA_FIELD_PA] = fix["preventive_action"].strip()
    if not fields:
        return False

    if dry_run:
        logger.info("[DRY RUN] would append to Jira fields on %s: %s", issue_key, list(fields))
        return True
    v2 = config.JIRA_API_V3_URL.rsplit("/", 1)[0] + "/2"   # …/rest/api/3 → …/rest/api/2
    issue_url = f"{v2}/issue/{issue_key.strip()}"
    try:
        cur = requests.get(issue_url, params={"fields": ",".join(fields)},
                           auth=_auth(), headers=_headers(), timeout=30)
        cur.raise_for_status()
        current = (cur.json() or {}).get("fields", {}) or {}
    except (requests.RequestException, ValueError) as e:
        logger.error("update_rca_fields(%s): could not read current values (%s) — "
                     "NOT writing, to avoid overwriting existing entries", issue_key, e)
        return False
    for fid in list(fields):
        merged = _append_block(_field_text(current.get(fid)), fields[fid])
        if merged is None:
            del fields[fid]                     # identical block already appended earlier
        else:
            fields[fid] = merged
    if not fields:
        logger.info("RCA/CA/PA on %s already contain this analysis — nothing to append", issue_key)
        return True
    try:
        resp = requests.put(issue_url, json={"fields": fields},
                            auth=_auth(), headers=_headers(), timeout=30)
        resp.raise_for_status()
        logger.info("appended RCA/CA/PA to Jira fields on %s: %s", issue_key, list(fields))
        return True
    except requests.RequestException as e:
        logger.error("update_rca_fields(%s) failed: %s (%s)", issue_key, e,
                     getattr(e.response, "text", "")[:300] if getattr(e, "response", None) else "")
        return False


def post_note(issue_key: str, text: str, dry_run: bool = False) -> bool:
    """Post a short plain-text comment (e.g. a follow-up PR link)."""
    if dry_run:
        logger.info("[DRY RUN] note to %s: %s", issue_key, text)
        return True
    body = {"version": 1, "type": "doc",
            "content": [{"type": "paragraph", "content": [{"type": "text", "text": text}]}]}
    try:
        resp = requests.post(f"{config.JIRA_API_V3_URL}/issue/{issue_key.strip()}/comment",
                             json={"body": body}, auth=_auth(), headers=_headers(), timeout=30)
        resp.raise_for_status()
        logger.info("posted note to %s", issue_key)
        return True
    except requests.RequestException as e:
        logger.error("post_note(%s) failed: %s", issue_key, e)
        return False


def post_text(issue_key: str, text: str) -> bool:
    """Post a multi-line plain-text comment: blank lines split paragraphs, single
    newlines become line breaks. Used for human-approved drafts from the ticket chat."""
    paras = []
    for chunk in re.split(r"\n\s*\n", (text or "").strip()):
        content = []
        for i, line in enumerate(chunk.split("\n")):
            if i:
                content.append({"type": "hardBreak"})
            if line:
                content.append({"type": "text", "text": line})
        if content:
            paras.append({"type": "paragraph", "content": content})
    if not paras:
        return False
    try:
        resp = requests.post(f"{config.JIRA_API_V3_URL}/issue/{issue_key.strip()}/comment",
                             json={"body": {"version": 1, "type": "doc", "content": paras}},
                             auth=_auth(), headers=_headers(), timeout=30)
        resp.raise_for_status()
        logger.info("posted comment to %s", issue_key)
        return True
    except requests.RequestException as e:
        logger.error("post_text(%s) failed: %s", issue_key, e)
        return False


def add_label(issue_key: str, label: str | None = None,
              dry_run: bool = False) -> bool:
    """Add one label without touching the ticket's other labels (Jira's `add` update op).
    Default: the active product's label (config read at call time)."""
    label = label or config.JIRA_BUG_FACTORY_LABEL
    if dry_run:
        logger.info("[DRY RUN] would add label %s to %s", label, issue_key)
        return True
    try:
        resp = requests.put(f"{config.JIRA_API_V3_URL}/issue/{issue_key.strip()}",
                            json={"update": {"labels": [{"add": label}]}},
                            auth=_auth(), headers=_headers(), timeout=30)
        resp.raise_for_status()
        logger.info("added label %s to %s", label, issue_key)
        return True
    except requests.RequestException as e:
        resp = getattr(e, "response", None)
        logger.error("add_label(%s) failed: %s %s", issue_key, e,
                     resp.text[:200] if resp is not None else "")
        return False


def assign_to_reporter(ticket: dict, comment: str, dry_run: bool = True) -> str:
    """Hand a ticket back to its reporter with `comment` (e.g. its Environment field is empty).
    Returns "assigned", "already" (reporter already holds it: no repeat comment), "dry-run",
    "no-reporter" or "failed". Changes only the assignee and adds one comment."""
    key = (ticket.get("key") or "").strip()
    rid = ticket.get("reporter_id") or ""
    if not key or not rid:
        return "no-reporter"
    if ticket.get("assignee_id") == rid:
        return "already"
    if dry_run:
        logger.info("[DRY RUN] would assign %s to its reporter %s and comment: %s",
                    key, ticket.get("reporter_name") or "(reporter)", comment)
        return "dry-run"
    try:
        resp = requests.put(f"{config.JIRA_API_V3_URL}/issue/{key}/assignee",
                            json={"accountId": rid}, auth=_auth(), headers=_headers(), timeout=30)
        resp.raise_for_status()
    except requests.RequestException as e:
        resp = getattr(e, "response", None)
        logger.error("assign_to_reporter(%s) failed: %s %s", key, e,
                     resp.text[:200] if resp is not None else "")
        return "failed"
    logger.info("assigned %s back to its reporter %s", key, ticket.get("reporter_name") or "")
    post_note(key, comment)
    return "assigned"


def post_rca_comment(issue_key: str, exit_json: dict, pr_url: str | None = None,
                     dry_run: bool = True, unaddressed: list | None = None,
                     unconfirmed: str = "") -> bool:
    """Post the RCA/CA/PA (+ PR link) as an ADF comment on the ticket.

    Posted for BOTH outcomes: RCA_ONLY (analysis alone) and OPEN_PR (analysis +
    PR link) — matching AIBF's always-post-the-analysis behavior.
    """
    if not issue_key or not issue_key.strip():
        raise ValueError("issue key is required")
    if dry_run:
        logger.info("[DRY RUN] would post %s comment to %s%s",
                    "UNCONFIRMED analysis" if unconfirmed else "RCA/CA",
                    issue_key, f" (PR {pr_url})" if pr_url else "")
        return True
    url = f"{config.JIRA_API_V3_URL}/issue/{issue_key.strip()}/comment"
    try:
        resp = requests.post(url, json={"body": _rca_ca_adf(exit_json, pr_url, unaddressed, unconfirmed)},
                             auth=_auth(), headers=_headers(), timeout=30)
        resp.raise_for_status()
        logger.info("posted RCA/CA comment to %s", issue_key)
        return True
    except requests.RequestException as e:
        logger.error("post_rca_comment(%s) failed: %s", issue_key, e)
        return False


def _clip(s, n: int = 300) -> str:
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def external_summary(exit_json: dict) -> dict | None:
    """{owner, summary, checks, evidence} for an external-dependency verdict, or None.
    Uses the agent's `external_handoff`; falls back to the root-cause chain."""
    ej = exit_json or {}
    if ej.get("verdict") != "external_dependency":
        return None
    owner = _clip(ej.get("external_owner") or "the owning team", 80)
    h = ej.get("external_handoff") if isinstance(ej.get("external_handoff"), dict) else {}
    rc = ej.get("root_cause") or {}
    why = [w for w in (rc.get("why_chain") or []) if isinstance(w, str) and w.strip()]
    summary = _clip(h.get("summary") or " ".join(why[-2:]) or rc.get("summary") or "", 600)
    checks = [_clip(c) for c in (h.get("checks") or []) if isinstance(c, str) and c.strip()][:6]
    if not checks:
        ca = ((ej.get("fix") or {}).get("corrective_action") or "").strip()
        if ca:
            checks = [_clip(ca, 500)]
        if rc.get("origin_location"):
            checks.append(_clip(f"Origin: {rc['origin_location']}"))
    evidence = [_clip(e) for e in (h.get("evidence") or []) if isinstance(e, str) and e.strip()][:4]
    if not summary and not checks:
        return None
    return {"owner": owner, "summary": summary, "checks": checks, "evidence": evidence}


def _bullets(items: list) -> dict:
    return {"type": "bulletList", "content": [
        {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": t}]}]}
        for t in items]}


def external_summary_adf(s: dict) -> dict:
    content = [{"type": "heading", "attrs": {"level": 3},
                "content": [{"type": "text", "text": f"Summary for {s['owner']} (Bug Factory)"}]},
               _p(f"This issue originates outside {config.PRODUCT_SHORT}. No change is needed at the "
                  f"{config.PRODUCT_SHORT} end.", bold=True)]
    if s["summary"]:
        content.append(_p(s["summary"]))
    if s["checks"]:
        content.append(_p("Please check", bold=True))
        content.append(_bullets(s["checks"]))
    if s["evidence"]:
        content.append(_p("Key evidence", bold=True))
        content.append(_bullets(s["evidence"]))
    content.append({"type": "paragraph", "content": [{"type": "text", "marks": [{"type": "em"}], "text": (
        "The full analysis is in the previous Bug Factory comment. Generated by an automated agent; "
        "an engineer should confirm it before acting.")}]})
    return {"version": 1, "type": "doc", "content": [
        {"type": "panel", "attrs": {"panelType": "note"}, "content": content}]}


def post_external_summary(issue_key: str, exit_json: dict, dry_run: bool = True) -> bool:
    """Post the short hand-off comment for the owning team (external-dependency verdicts only)."""
    s = external_summary(exit_json)
    if not s or not config.JIRA_EXTERNAL_SUMMARY:
        return False
    if dry_run:
        logger.info("[DRY RUN] would post a summary for %s to %s (%d check(s))", s["owner"], issue_key,
                    len(s["checks"]))
        return True
    try:
        resp = requests.post(f"{config.JIRA_API_V3_URL}/issue/{issue_key.strip()}/comment",
                             json={"body": external_summary_adf(s)}, auth=_auth(), headers=_headers(), timeout=30)
        resp.raise_for_status()
        logger.info("posted the summary for %s to %s", s["owner"], issue_key)
        return True
    except requests.RequestException as e:
        logger.error("post_external_summary(%s) failed: %s", issue_key, e)
        return False


# ─── Full ticket context (comments, human RCA/CA/PA, attachments) ─────────────

# PVS custom fields (discovered live; same IDs as PVCM). Human-authored = ground truth.
_HUMAN_FIELDS = {
    "customfield_11906": "RCA (human-authored)",
    "customfield_11850": "Corrective Action (human-authored)",
    "customfield_11898": "Preventive Actions (human-authored)",
    "customfield_11851": "Impact Analysis",
    "customfield_11977": "Application Design Impact",
    "customfield_11978": "DB Impact",
    "customfield_12199": "Impact on Legacy Data",
    "customfield_11786": "Bug Classification",
    "customfield_11839": "Root cause (field)",
    "customfield_11935": "Dev Root Cause (why it missed Development)",
    "customfield_11936": "BQA Root Cause (why it missed Testing)",
}
_CTX_FIELDS = (["summary", "description", "priority", "status", "labels",
                "environment", "comment", "attachment", "issuelinks"]
               + list(_HUMAN_FIELDS))
_REJECT_HINTS = ("reject", "incomplete", "incorrect", "not working", "still ",
                 "does not", "doesn't", "not fixed", "reopen", "regression", "rework")
# Our own output, as it reads back from Jira. ADF flattening drops the leading "----" of
# _BOT_HEADER, so match the dated core. A bot comment is recognised by its heading/footer.
# Any product's header: "Bug Factory", "PVS Bug Factory", "PVR Bug Factory" (PVR build, Nov-2026).
_BOT_FIELD_MARK = re.compile(r"-*\s*(?:[A-Za-z0-9]+ )?Bug Factory \(automated analysis, \d{4}-\d{2}-\d{2}\)\s*-*")
_BOT_COMMENT_MARKS = ("AI Bug Analysis (PVS Bug Factory)", "AI Bug Analysis (Bug Factory)",
                      "AI Bug Analysis (PVR Bug Factory)",
                      "Generated by an automated bug-resolution agent")


def _split_bot_field(text: str) -> tuple:
    """(human part, bot part) of a custom-field value. update_rca_fields only ever
    appends dated bot sections, so everything from the first bot header on is ours."""
    m = _BOT_FIELD_MARK.search(text or "")
    if not m:
        return (text or "").strip(), ""
    return text[:m.start()].strip(), text[m.start():].strip()


def _field_text(val) -> str:
    """Flatten a Jira field value (ADF doc, select dict, list, scalar) to text."""
    if val is None:
        return ""
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, dict):
        if val.get("type") == "doc":
            return _adf_to_text(val)
        return str(val.get("value") or val.get("name") or _adf_to_text(val))
    if isinstance(val, list):
        return ", ".join(filter(None, (_field_text(v) for v in val)))
    return str(val)


def fetch_full_context(key: str) -> dict:
    """Full ticket context: standard fields + ALL comments (rejection-flagged) +
    human RCA/CA/PA/Impact/Bug-Classification fields + attachment list."""
    try:
        resp = requests.get(f"{config.JIRA_API_V3_URL}/issue/{key.strip()}",
                            params={"fields": ",".join(_CTX_FIELDS)},
                            auth=_auth(), headers=_headers(), timeout=40)
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.error("fetch_full_context(%s) failed: %s", key, e)
        return {}
    f = resp.json().get("fields", {}) or {}
    ctx = _normalize(resp.json())
    # Split our own appended sections out of the human fields: a prior bot RCA read back
    # as "human-authored ground truth" makes every re-run confirm its own earlier answer.
    ctx["human_fields"], ctx["prior_bot_fields"] = {}, {}
    for fid, label in _HUMAN_FIELDS.items():
        human, bot = _split_bot_field(_field_text(f.get(fid)))
        if human:
            ctx["human_fields"][label] = human
        if bot:
            ctx["prior_bot_fields"][label.replace(" (human-authored)", "")] = bot
    ctx["comments"] = []
    for c in ((f.get("comment") or {}).get("comments") or []):
        text = _adf_to_text(c.get("body"))
        is_bot = any(m in text for m in _BOT_COMMENT_MARKS)
        ctx["comments"].append({
            "id": str(c.get("id") or ""),
            "author": (c.get("author") or {}).get("displayName", ""),
            "created": (c.get("created") or "")[:19], "text": text,
            "is_bot": is_bot,
            "looks_like_rejection": not is_bot and any(h in text.lower() for h in _REJECT_HINTS),
        })
    ctx["attachments"] = [{"filename": a.get("filename"), "mimeType": a.get("mimeType"),
                           "size": a.get("size"), "url": a.get("content")}
                          for a in (f.get("attachment") or [])]
    return ctx


def _evidence_attachment(a: dict, key: str) -> "tuple | None":
    """HAR / AWR attachment → (name, summary_path_or_None, kind). None = not evidence (normal path).
    The raw bytes go straight to the summariser; a HAR is never written to disk."""
    from pvs_bug_factory.core import evidence_files as ef
    name = a.get("filename") or "attachment"
    low = name.lower()
    if not key or not (low.endswith(".har") or low.endswith(".html") or low.endswith(".htm")):
        return None
    limit = ef.MAX_HAR_BYTES if low.endswith(".har") else ef.MAX_AWR_BYTES
    done = [f for f, m in ef.list_summaries(key) if m.get("file") == name and m.get("source") == "jira"]
    if done:                                       # already summarised on an earlier run
        return (name, str(done[0]), "evidence")
    if (a.get("size") or 0) > limit or not a.get("url"):
        return (name, None, "evidence (too large)")
    try:
        r = requests.get(a["url"], auth=_auth(), timeout=120)
        r.raise_for_status()
        res = ef.store(key, name, r.content, source="jira")
        return (name, res["summary"], f"evidence/{res['kind']}")
    except ValueError:
        return None                                # an .html that is not an AWR: treat as a normal file
    except requests.RequestException as e:
        logger.warning("evidence attachment download failed (%s): %s", name, e)
        return (name, None, "evidence (download failed)")


def download_attachments(attachments: list, dest_dir: str, max_bytes: int = 8_000_000,
                         evidence_key: str = "") -> list:
    """Download attachments to dest_dir (skipping oversize non-images). Returns
    [(filename, local_path_or_None, mimeType)] — images/text the agent can Read.
    With `evidence_key`, HAR / AWR attachments are summarised instead (evidence_files)."""
    from pathlib import Path
    Path(dest_dir).mkdir(parents=True, exist_ok=True)
    out = []
    for a in attachments:
        url, name = a.get("url"), (a.get("filename") or "attachment")
        ev = _evidence_attachment(a, evidence_key) if evidence_key else None
        if ev is not None:
            out.append(ev)
            continue
        is_img = str(a.get("mimeType", "")).startswith("image/")
        if not url or ((a.get("size") or 0) > max_bytes and not is_img):
            out.append((name, None, a.get("mimeType")))
            continue
        try:
            r = requests.get(url, auth=_auth(), timeout=60)
            r.raise_for_status()
            p = Path(dest_dir) / name
            p.write_bytes(r.content)
            out.append((name, str(p), a.get("mimeType")))
        except requests.RequestException as e:
            logger.warning("attachment download failed (%s): %s", name, e)
            out.append((name, None, a.get("mimeType")))
    return out
