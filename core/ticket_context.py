"""
Assemble the FULL ticket context the agent reads before investigating.

Pulls everything attached to the ticket into one markdown block: all comments
(esp. Code-Rejected reasons), the human RCA/CA/PA fields, attachments (downloaded
so the agent can Read the screenshots/logs), and prior/related PRs with their
reviewer feedback. Prior rejection feedback and the human RCA are the highest-value
signals for a re-attempt — the agent must not repeat what a reviewer already rejected.
"""

from __future__ import annotations

import logging

from pvs_bug_factory.integrations import jira_client, github_client

logger = logging.getLogger("pvs_bug_factory.context")


_MIN_CLAIM_CHARS = 40   # shorter human comments ("FYI @x", "please check") carry no claim


def claim_comments(comments: list) -> list:
    """Human comments the agent must answer in `comment_claims`: everything substantive
    that the bug factory did not write itself. The agent decides whether a comment holds a
    technical claim (status no_technical_claim is allowed) — but it cannot skip one silently."""
    out = []
    for c in comments or []:
        if c.get("is_bot") or not c.get("id"):
            continue
        body = "\n".join(l for l in (c.get("text") or "").splitlines()
                         if not l.strip().lower().startswith("fyi"))
        if len("".join(body.split())) >= _MIN_CLAIM_CHARS:
            out.append({"comment_id": c["id"], "author": c.get("author", ""),
                        "created": c.get("created", "")})
    return out


def build(ticket_key: str, attach_dir: str) -> str:
    return build_with_claims(ticket_key, attach_dir)[0]


def build_with_claims(ticket_key: str, attach_dir: str) -> tuple:
    """(context markdown, comments the agent must answer in comment_claims)."""
    ctx = jira_client.fetch_full_context(ticket_key)
    if not ctx:
        return "", []
    try:
        prs = github_client.find_related_prs(ticket_key)
    except Exception as e:  # noqa: BLE001 - never fail the run over context
        logger.warning("find_related_prs failed: %s", e)
        prs = []

    parts = ["# TICKET CONTEXT — read ALL of this before you investigate"]

    hf = ctx.get("human_fields") or {}
    if hf:
        parts.append("\n## Human-authored fields (treat as GROUND TRUTH)")
        for label, text in hf.items():
            parts.append(f"**{label}:** {text[:1800]}")

    bot = ctx.get("prior_bot_fields") or {}
    if bot:
        parts.append("\n## Prior AUTOMATED analysis (written by Bug Factory — NOT human, NOT ground "
                     "truth; it may be the very conclusion a human comment below disputes)")
        for label, text in bot.items():
            parts.append(f"**{label} (automated):** {text[:1200]}")

    comments = ctx.get("comments") or []
    claims = claim_comments(comments)
    if comments:
        rej = sum(1 for c in comments if c.get("looks_like_rejection"))
        head = f"\n## Comments ({len(comments)} total"
        parts.append(head + (f", {rej} look like rejection/rework)" if rej else ")"))
        claim_ids = {c["comment_id"] for c in claims}
        for c in comments:
            txt = (c.get("text") or "").strip()
            if not txt:
                continue
            if c.get("is_bot"):
                parts.append(f"- [{c.get('created','')}] (automated — Bug Factory's own earlier "
                             f"output, not a human signal): {txt[:600]}")
                continue
            flag = "  ⚠REJECTION/REWORK" if c.get("looks_like_rejection") else ""
            cid = f" [C{c['id']}]" if c.get("id") in claim_ids else ""
            parts.append(f"- [{c.get('created','')}]{cid} {c.get('author','')}{flag}: {txt[:2500]}")
    if claims:
        parts.append(
            "\n## Comments you MUST answer in `comment_claims` — "
            + ", ".join(f"C{c['comment_id']} ({c['author']})" for c in claims)
            + "\nThese are people's own findings (DB team, devs, testers). Treat each technical claim as a "
              "hypothesis to TEST with evidence, not a fact to adopt or ignore. Report every one as "
              "confirmed / refuted / partially_confirmed / unverified / no_technical_claim, with the "
              "evidence, and say in the RCA where you agree or disagree with the commenter. "
              "The harness will not write an RCA that leaves one of these unanswered.")

    if prs:
        parts.append(f"\n## Prior / related PRs ({len(prs)}) — an EXISTING PR means the prior fix was "
                     "INSUFFICIENT. Study its diff below, then IMPROVE on it — do NOT repeat a "
                     "rejected approach, and do NOT re-open the same change.")
        for p in prs:
            parts.append(f"- {p['repo']}#{p['number']} [{p['state']}] {p.get('title','')} — {p.get('url','')}")
            if p.get("files"):
                parts.append(f"    files: {', '.join(p['files'][:12])}")
            for fb in (p.get("feedback") or []):
                parts.append(f"    {fb}")
            if p.get("diff"):
                parts.append(f"    --- diff of the prior attempt ({p['repo']}#{p['number']}) — "
                             "what was already tried; make YOUR fix strictly better ---")
                parts.append("```diff\n" + p["diff"] + "\n```")

    atts = ctx.get("attachments") or []
    if atts:
        downloaded = jira_client.download_attachments(atts, attach_dir, evidence_key=ticket_key)
        parts.append(f"\n## Attachments ({len(atts)}) — Read the screenshots/logs; they show the bug")
        for name, path, mime in downloaded:
            if path:
                parts.append(f"- {name} ({mime}) → Read this file: {path}")
            else:
                parts.append(f"- {name} ({mime}) — not downloaded (too large/video); it exists on the ticket")

    try:
        from pvs_bug_factory.core import evidence_files
        ev = evidence_files.context_block(ticket_key)
        if ev:
            parts.append(ev)
    except Exception:  # noqa: BLE001 - evidence is a lead; never fail the context over it
        pass

    return "\n".join(parts), claims
