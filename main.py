#!/usr/bin/env python3
"""
Bug Factory — entrypoint.

Autonomous bug resolution for pvsignal + pvs-ng. HITL only at PR review/merge.

    # Dry run (default) — no Jira writes, no PRs
    python -m pvs_bug_factory.main --issue PVS-100282
    python -m pvs_bug_factory.main --jql "project = PVS AND fixVersion = 7.1.3 AND type = Bug"
    python -m pvs_bug_factory.main --filter 25127

    # Live mode (posts RCA comment / opens a PR for proven fixes) — opt-in
    python -m pvs_bug_factory.main --issue PVS-100282 --run
"""

import sys
import json
import time
import argparse
import logging
from pathlib import Path

from pvs_bug_factory import config
from pvs_bug_factory.integrations import jira_client
from pvs_bug_factory.core import base_branch, routes


def parse_args():
    p = argparse.ArgumentParser(description="Bug Factory — autonomous bug resolution")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--issue", help="single ticket, e.g. PVS-100282")
    src.add_argument("--jql", help="JQL query string")
    src.add_argument("--filter", help="Jira filter id (resolved as filter=<id>)")
    p.add_argument("--base", default="",
                   help="base branch for every ticket. Default: per ticket from its Jira fix "
                        f"version (7.6 → release_7.6), else {config.DEFAULT_BASE_BRANCH}")
    p.add_argument("--env-url", default=None,
                   help="Force this environment string for ALL tickets (overrides the "
                        "Jira Environment field). Activates Route A when it matches an "
                        "~/.pvsignal/envs.yml entry.")
    p.add_argument("--incident-at", default="",
                   help="When the failure happened, e.g. 2026-11-26T12:05+05:30 (no offset = UTC). "
                        "Centres the server-log window on it instead of the ticket's created time "
                        "(created time is still searched). Applies to every ticket in the run.")
    p.add_argument("--max", type=int, default=config.MAX_TICKETS_PER_RUN)
    p.add_argument("--resume", action="store_true",
                   help="Continue each ticket from its prior run's transcript: re-apply the "
                        "prior fix into the fresh worktree and brief the agent to finish, "
                        "instead of starting over.")
    p.add_argument("--run", action="store_true", help="LIVE mode (post comment / open PR)")
    p.add_argument("--post-origin-str", action="store_true",
                   help="After opening a PR, post a comment with the bug-origin analysis "
                        "(introducing commit/author/date/ticket + first merge) and a "
                        "code-grounded developer STR. Off unless set (or PVS_POST_ORIGIN_STR=true).")
    p.add_argument("--force-pr", action="store_true",
                   help="Open a DRAFT PR even if the gate holds the fix to RCA-only "
                        "(below the confidence bar / unverified). Marked forced in the body.")
    p.add_argument("--jira-fields", action="store_true",
                   help="Also write RCA / Corrective Action / Preventive Actions into the "
                        "dedicated Jira custom fields (default: RCA comment only).")
    p.add_argument("--include-processed", action="store_true",
                   help="Also run tickets that already carry the Bug Factory label (by default they are "
                        "skipped, since Bug Factory has already analysed them).")
    p.add_argument("--product", default="pvs",
                   help="the product pack to work in (products/<id>/product.yml); default pvs (PV Signal)")
    p.add_argument("--verbose", action="store_true")
    return p.parse_args()


def _load_tickets(args) -> list:
    if args.issue:
        t = jira_client.fetch_issue(args.issue)
        return [t] if t else []
    jql = args.jql if args.jql else f"filter={args.filter}"
    return jira_client.search_jql(jql, max_results=args.max)


def _save_outcome(o, dry_run: bool) -> None:
    """Record the decision this run actually made (logs/outcome_<KEY>.json), so the web UI
    History shows it instead of re-deriving it from the transcript without the run's
    settings or diff."""
    try:
        Path(config.RUN_DIR).mkdir(parents=True, exist_ok=True)
        (Path(config.RUN_DIR) / f"outcome_{o.ticket}.json").write_text(json.dumps({
            "ticket": o.ticket, "decision": o.decision, "verdict": o.verdict,
            "confidence": o.confidence, "draft": o.draft, "reasons": o.reasons[:5],
            "pr_urls": o.pr_urls, "dry_run": dry_run,
            "unaddressed_claims": getattr(o, "unaddressed_claims", []),
            "unconfirmed": getattr(o, "unconfirmed", ""), "product": config.PRODUCT_ID,
            "at": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1))
    except OSError as e:
        logging.getLogger("pvs_bug_factory").warning("could not save outcome for %s: %s", o.ticket, e)


def _print_summary(outcomes: list, dry_run: bool):
    w = 82
    print("\n" + "─" * w)
    mode = "DRY RUN" if dry_run else "LIVE"
    print(f"  BUG FACTORY — {mode}")
    print(f"  {'TICKET':<14} {'DECISION':<10} {'VERDICT':<20} {'CONF':>5}  NOTE")
    print(f"  {'─'*12}   {'─'*8}   {'─'*18}   {'─'*4}  {'─'*22}")
    for o in outcomes:
        note = (o.error or (o.reasons[0] if o.reasons else "")) or "—"
        print(f"  {o.ticket:<14} {o.decision:<10} {o.verdict:<20} "
              f"{o.confidence:>4.0%}  {note[:40]}")
    print("─" * w)
    from collections import Counter
    for dec, n in Counter(o.decision for o in outcomes).most_common():
        print(f"    {dec:<12} {n}")
    print("─" * w + "\n")


def _jira_ts(value: str) -> str:
    """ISO time (any of 2026-11-26T12:05, ...Z, ...+05:30) → Jira's format; '' if unparseable.
    No offset = UTC."""
    import datetime as _dt
    v = (value or "").strip().replace(" ", "T")
    if not v:
        return ""
    if v.endswith("Z"):
        v = v[:-1] + "+00:00"
    try:
        d = _dt.datetime.fromisoformat(v)
    except ValueError:
        return ""
    if d.tzinfo is None:
        d = d.replace(tzinfo=_dt.timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%S.000%z")


def _set_incident_anchor(t: dict, override: str) -> None:
    """t["incident_at"] / t["incident_source"]: where the failure was seen, when it is not the
    created time. Operator override first, then (if configured) the latest rejection in history."""
    log = logging.getLogger("pvs_bug_factory")
    if override:
        ts = _jira_ts(override)
        if ts:
            t["incident_at"], t["incident_source"] = ts, "incident time given by the operator"
            log.info("[%s] log anchor: %s (operator)", t.get("key"), ts)
            return
        log.warning("[%s] --incident-at %r not understood (use 2026-11-26T12:05+05:30); "
                    "using the ticket's times", t.get("key"), override)
    if config.INCIDENT_FROM_STATUSES:
        ts, status = jira_client.last_status_change(t.get("key", ""), config.INCIDENT_FROM_STATUSES)
        if ts:
            t["incident_at"], t["incident_source"] = ts, f"last moved to '{status}' (QA re-test failed)"
            log.info("[%s] log anchor: %s (last moved to %s)", t.get("key"), ts, status)


def main():
    args = parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    log = logging.getLogger("pvs_bug_factory")

    # The product decides repos, Jira project, prompt and knowledge. Set it before anything reads config.
    from pvs_bug_factory.core import product
    try:
        product.activate(args.product)
    except ValueError as e:
        log.error("%s", e)
        sys.exit(2)
    if args.product != product.DEFAULT:
        log.info("product: %s (%s) — repo %s, Jira %s, base %s", config.PRODUCT_NAME, args.product,
                 config.PVSIGNAL_PATH, config.JIRA_PROJECT, config.DEFAULT_BASE_BRANCH)

    errors = config.validate_config()
    if errors:
        for e in errors:
            log.error("config: %s", e)
        sys.exit(2)

    # Team knowledge base: pull what teammates learned, share what this laptop learned.
    from pvs_bug_factory.core import kb_sync
    kb_sync.sync(args.product, log=log.info)

    dry_run = not args.run
    if args.run:
        log.warning("LIVE MODE — proven fixes will be pushed as PRs; RCA comments posted")
    if args.post_origin_str:
        config.POST_BUG_ORIGIN_STR = True
        log.info("origin+STR: will post bug-origin analysis + developer STR as a PR comment")
    if args.force_pr:
        config.FORCE_PR = True
        log.warning("--force-pr: RCA-only fixes will still be opened as DRAFT PRs (unverified)")
    if args.jira_fields:
        config.JIRA_WRITE_RCA_FIELDS = True
        log.info("jira-fields: will also write RCA/CA/PA into the dedicated Jira fields")

    tickets = _load_tickets(args)
    if not tickets:
        log.error("no tickets resolved from the given input")
        sys.exit(1)
    # Tickets Bug Factory already analysed carry its label (the old PVS_BUG_FACTORY name counts too).
    if not args.include_processed:
        done = {config.JIRA_BUG_FACTORY_LABEL.lower(), "pvs_bug_factory", "bug_factory"}
        seen = [t for t in tickets if done & {str(l).lower() for l in (t.get("labels") or [])}]
        if seen:
            log.info("skipping %d ticket(s) already processed by Bug Factory (label %s): %s. "
                     "Select 'Include tickets already processed' to run them again.",
                     len(seen), config.JIRA_BUG_FACTORY_LABEL, ", ".join(t.get("key", "") for t in seen))
            tickets = [t for t in tickets if t not in seen]
        if not tickets:
            log.info("nothing to run: every ticket was already processed by Bug Factory")
            sys.exit(0)
    log.info("resolved %d ticket(s); base=%s (route chosen per-ticket)",
             len(tickets), args.base or "per ticket from its fix version")

    # Route A activates per-ticket when the ticket's Environment matches an
    # entry in ~/.pvsignal/envs.yml; otherwise the agent uses Route B (code-only).
    from pvs_bug_factory.products.pvs.environments import envs_resolver

    outcomes = []
    for t in tickets:
        if args.env_url:
            t["environment"] = args.env_url            # force the env for the whole batch
        log.info("── %s: %s", t.get("key"), (t.get("summary") or "")[:70])
        # No Environment on the ticket (and none forced): not analysed, handed back to the reporter.
        if config.MISSING_ENV_TO_REPORTER and not (t.get("environment") or "").strip():
            res = jira_client.assign_to_reporter(t, config.MISSING_ENV_COMMENT, dry_run=dry_run)
            log.warning("[%s] Environment field empty — skipped; back to reporter: %s", t.get("key"), res)
            continue
        _set_incident_anchor(t, args.incident_at)
        env_tools_available = envs_resolver.route_a_available_for(t.get("environment", ""))
        log.info("[%s] route %s", t.get("key"),
                 "A (env-grounded)" if env_tools_available else "B (code-only)")
        base, why = base_branch.for_ticket(t, args.base)
        log.info("[%s] base %s (%s)", t.get("key"), base, why)
        t["base_note"] = why
        outcome = routes.resolve_ticket(t, base_branch=base,
                                        env_tools_available=env_tools_available,
                                        dry_run=dry_run, resume=args.resume)
        outcomes.append(outcome)
        _save_outcome(outcome, dry_run)
        if outcome.diff:
            suffix = " — dry run, not applied to your tree" if dry_run else ""
            log.info("[%s] proposed diff (%d lines)%s", outcome.ticket,
                     outcome.diff.count("\n"), suffix)
        # Post the RCA/CA analysis to the ticket for BOTH outcomes (PR link when present).
        # In dry-run this only logs "would post"; nothing is written.
        if outcome.exit_json and outcome.decision != "FAILED":
            pr_url = outcome.pr_urls[0] if outcome.pr_urls else None
            jira_client.post_rca_comment(t.get("key"), outcome.exit_json,
                                         pr_url=pr_url, dry_run=dry_run,
                                         unaddressed=outcome.unaddressed_claims,
                                         unconfirmed=outcome.unconfirmed)
            # External dependency: a short, separate hand-off for the team that owns the fix.
            jira_client.post_external_summary(t.get("key"), outcome.exit_json, dry_run=dry_run)
            # An RCA that skips a person's finding on the ticket stays a comment only: the
            # RCA/CA/PA fields are the record, and later runs read them back. Same for an
            # unconfirmed analysis (insufficient evidence / below the confidence bar).
            if outcome.unconfirmed and config.JIRA_WRITE_RCA_FIELDS:
                log.warning("[%s] RCA fields NOT written: %s", t.get("key"), outcome.unconfirmed)
            elif config.JIRA_WRITE_RCA_FIELDS and not outcome.unaddressed_claims:
                if outcome.exit_json.get("jira_fields"):
                    # The team's format for all seven analysis fields (integrations/jira_fields.py).
                    from pvs_bug_factory.integrations import jira_fields
                    res = jira_fields.write(t.get("key"), dict(outcome.exit_json["jira_fields"], pr_url=pr_url),
                                            dry_run=dry_run)
                    log.info("[%s] Jira analysis fields: %s", t.get("key"), res)
                else:
                    jira_client.update_rca_fields(t.get("key"), outcome.exit_json,
                                                  pr_url=pr_url, dry_run=dry_run)
            elif outcome.unaddressed_claims:
                log.warning("[%s] RCA fields NOT written: analysis does not answer comment(s) %s",
                            t.get("key"), ", ".join(f"C{c['comment_id']}" for c in outcome.unaddressed_claims))
            jira_client.add_label(t.get("key"), dry_run=dry_run)
        for u in outcome.pr_urls:
            log.info("[%s] PR opened: %s", outcome.ticket, u)
        if outcome.kb_note and not outcome.kb_note.startswith("dup:"):
            verb = "would learn" if outcome.kb_note.startswith("would:") else "learned KB pattern"
            log.info("[%s] %s: %s", outcome.ticket, verb, outcome.kb_note.split(":", 1)[-1])

    _print_summary(outcomes, dry_run)
    sys.exit(0 if all(o.decision != "FAILED" for o in outcomes) else 1)


if __name__ == "__main__":
    main()
