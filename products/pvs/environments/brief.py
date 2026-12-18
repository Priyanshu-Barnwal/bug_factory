"""What the fixer is told about a PV Signal environment: the Route A evidence commands, the server
errors logged around the reported time, and whether the ticket runs on a multi-tenant build.
Used by the engine (core/agent_runner.py) and the ticket chat."""
from __future__ import annotations

import logging
import shlex
import sys

from pvs_bug_factory.core.product import cfg as config   # per-request product in the web UI

from pvs_bug_factory.products.pvs.environments import envs_resolver

logger = logging.getLogger("pvs_bug_factory.agent")


def release_at_least(base: str, floor: tuple) -> bool:
    import re as _re
    m = _re.match(r"release_(\d+)\.(\d+)", base or "")
    return bool(m) and (int(m.group(1)), int(m.group(2))) >= floor


def incident_blocks(ticket: dict) -> str:
    """The incident anchor's window first (rejection / operator time), then the reported time's
    when the two windows do not overlap. Without an anchor: the reported-time block only."""
    inc = ticket.get("incident_at") or ""
    if not inc:
        return incident_block(ticket)
    out = incident_block(ticket, at=inc, title=(
        "\n\n## Server errors around the INCIDENT time (auto-collected by the harness — MANDATORY)\n"
        f"Incident time: {inc} ({ticket.get('incident_source') or 'anchor'}); the ticket was created "
        f"{ticket.get('created_at') or '(unknown)'}. The failure being reported is the one seen at the "
        "incident time: match it here first. "))
    try:
        from pvs_bug_factory.products.pvs.environments.evidence import _parse_jira_ts
        a, c = _parse_jira_ts(inc), _parse_jira_ts(ticket.get("created_at") or "")
        far = bool(a and c and abs((a - c).total_seconds()) > 7 * 3600)
    except Exception:  # noqa: BLE001
        far = True
    if far:
        out += incident_block(ticket, max_blocks=6)
    return out


def incident_block(ticket: dict, at: str = "", title: str = "", max_blocks: int = 15) -> str:
    """Server ERRORs logged around the ticket's reported time, collected by the harness."""
    key = ticket.get("key", "?")
    at = at or ticket.get("created_at") or ""
    head = title or ("\n\n## Server errors around the REPORTED time (auto-collected by the harness — MANDATORY)\n"
                     f"Reported: {at or '(unknown)'}. ")
    try:
        from pvs_bug_factory.products.pvs.environments import evidence
        env = envs_resolver.match_env(ticket.get("environment", ""))
        if not env or not at:
            return head + "Not collected (no matching env or no reported time).\n"
        res = evidence.incident_errors(env, at, max_blocks=max_blocks)
    except Exception as e:  # noqa: BLE001 - evidence must never crash the run
        logger.warning("[%s] incident log collection failed: %s", key, e)
        return head + f"COLLECTION FAILED ({type(e).__name__}) — run `evidence incident --at {at}` yourself.\n"
    if not res.get("available"):
        logger.warning("[%s] incident logs unavailable: %s", key, res.get("reason"))
        return (head + f"COULD NOT READ the server logs: {res.get('reason')}. Retry with "
                f"`evidence incident --env <env> --at {at}`. You may NOT conclude 'no stack trace' "
                "or 'already fixed' while these logs are unread.\n")
    blocks = res.get("blocks") or []
    logger.info("[%s] incident logs: %s distinct / %s total ERRORs in %s", key,
                res.get("distinct_errors", 0), res.get("total_errors", 0), res.get("window"))
    if not blocks:
        msg = head + f"Window {res.get('window')}: {res.get('note') or 'no ERROR lines logged.'}"
        if res.get("nodes"):
            msg += f" Nodes read: {', '.join(n for n in res['nodes'] if n not in (res.get('unreadable_nodes') or {}))}."
        if res.get("unreadable_nodes"):
            msg += (" UNREADABLE NODES: " + "; ".join(f"{h}: {r}" for h, r in res["unreadable_nodes"].items())
                    + ". 'No ERROR lines' covers only the nodes read; you may NOT conclude 'no stack trace' "
                    "or 'already fixed' until the other nodes' logs are read.")
        return msg + "\n"
    parts = [head + f"Window {res.get('window')}: {res.get('distinct_errors')} distinct / "
             f"{res.get('total_errors')} total ERRORs (most frequent first). Before ANY other "
             "conclusion, state which of these is this ticket's failure (match the screen/endpoint "
             "in the STR), or why none is. A verdict of already_fixed / no-root-cause that does not "
             "address these is invalid. Use `evidence logs --date ... --context 60` for more.\n"]
    if res.get("nodes") and res.get("logs_read_via"):
        parts.append(f"**Nodes:** {', '.join(res['nodes'])}, behind a load balancer. Their app log files are on "
                     f"shared storage (one file per node's container) and were read once via {res['logs_read_via']}, "
                     "so the errors below cover every node but are not tagged with one.")
    elif res.get("nodes"):
        parts.append(f"**Nodes:** {', '.join(res['nodes'])}. This env runs several app nodes behind a "
                     "load balancer; the failing request may have hit any of them, so each row and block "
                     "below is tagged with its node.")
    if res.get("unreadable_nodes"):
        parts.append("**UNREADABLE NODES:** " + "; ".join(f"{h}: {r}" for h, r in res["unreadable_nodes"].items())
                     + ". The incident may be on one of these. You may NOT conclude 'no stack trace' or "
                     "'already fixed' until their logs are read (`evidence logs --env <env> --date ...`).")
    if res.get("builds_differ"):
        parts.append("**The nodes run DIFFERENT builds:** " + "; ".join(
            f"{h} `{(b.get('commit') or '?')[:10]}`" for h, b in (res.get("deployed_builds") or {}).items())
                     + ". Check the fix against the build of the node that logged the error.")
    build = res.get("deployed_build") or {}
    if build.get("available"):
        parts.append(f"**Deployed build:** `{build['commit'][:10]}` built {build.get('build_time')} "
                     f"(last merge: {build.get('last_merge', '')[:100]}). A fix merged after this build "
                     "is NOT on the env: check `git merge-base --is-ancestor <fix> "
                     f"{build['commit'][:10]}` before calling anything fixed or unexplained.")
    if res.get("by_origin"):
        parts.append("**Every failing site in the window** (HTTP = user request, bg = background, "
                     "* = logged in the 90 min before the report; count, first-last, logger.method, "
                     "exception). Map EACH screen the ticket names to "
                     "a row here, or state that its endpoint has no row. A 200 in the access log does not "
                     "prove a screen worked: these APIs catch the exception and return resultCode 500 "
                     "in the body, and a screen's grid/list call can fail while its details call "
                     "succeeds. Two screens failing with different exceptions are two defects; name "
                     "both.\n```\n" + "\n".join(res["by_origin"]) + "\n```")
    for b in blocks:
        node = f"  [{b['node']}]" if b.get("node") else ""
        parts.append(f"\n### x{b['count']}  {b.get('origin', '')}{node}  first {b['first']}  last {b['last']}"
                     f"\n```\n{b['text']}\n```")
    return "\n".join(parts) + "\n"


def is_multitenant(ticket: dict, base_branch: str) -> bool:
    """7.6+ base, or the ticket's env is marked is_mt in envs.yml. The checklist is
    PVS-code-specific (TenantContext, RLS, CacheConstants) — off for other products."""
    if not config.MT_CHECKLIST:
        return False
    if release_at_least(base_branch, (7, 6)):
        return True
    try:
        env = envs_resolver.match_env(ticket.get("environment", "")) or {}
        return bool(env.get("is_mt"))
    except Exception:  # noqa: BLE001
        return False


def _incident_hint(py: str, qe: str, incident: str, source: str) -> str:
    """Extra --date line for the incident anchor; empty without one (prompt unchanged)."""
    if not incident:
        return ""
    return (f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence logs  --env {qe} "
            f"--pattern '<regex>' --date {incident[:10]} --context 60\n"
            f"    ^ INCIDENT day: {incident} — {source or 'incident anchor'}. The failure under analysis "
            "happened then; search this day first, then the reported day.\n")


def route_a_block(env_field: str, created: str = "", incident: str = "", incident_source: str = "") -> str:
    """How to gather live evidence from the ticket's environment (Route A). Shared by the
    pipeline's task prompt and the ticket chat, so both debug the same way."""
    qe = shlex.quote(env_field)
    # The harness's own interpreter: the system python3 lacks pyyaml/oracledb and
    # silently reports "Route A disabled" (PVS-106415's first evidence call).
    py = shlex.quote(sys.executable)
    sources = ""
    try:
                sources = ",".join(sorted(((envs_resolver.match_env(env_field) or {})
                                   .get("oracle_sources") or {})))
    except Exception:  # noqa: BLE001 - prompt help only
        pass
    if not config.ROUTE_A_PVS_EXTRAS:
        # Generic block (no Postgres / integrated-alert legs / Quartz scheduler — PVS-only).
        return (
            "\nROUTE A IS AVAILABLE for this environment. Gather real evidence FIRST "
            f"with these read-only commands (run from any directory; use exactly {py}, "
            "not a bare python3):\n"
            f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence check --env {qe}\n"
            f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence logs  --env {qe} "
            "--pattern '<regex: Exception|ERROR|failing class/correlationId>' --since 6h\n"
            f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence logs  --env {qe} "
            f"--pattern '<regex>' --date {created or 'YYYY-MM-DD'} --context 60\n"
            "    ^ use --date for the day the ticket was REPORTED (--since reaches back 14 days only); "
            "--context 60 returns the whole stack trace. Search the reported day BEFORE concluding "
            "'no stack trace available'.\n"
            + _incident_hint(py, qe, incident, incident_source) +
            f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence oracle --env {qe} --source <name> "
            "--sql 'SELECT ... read-only'\n"
            f"    ^ Oracle sources configured here: {sources or '(none)'}. Each is a DIFFERENT schema; "
            "query the one that owns the data. Add --tenant <id> (-99999 = all tenants) for "
            "VPD-protected tables (AUDIT_LOG, tenant data): without it they return 0 rows, no error.\n"
            "SLOWNESS tickets — measure, do not infer:\n"
            f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence threads --env {qe} --samples 20 --interval 2\n"
            "    ^ sampled thread dumps of the app JVM; the dominant top application frame is where the "
            "slow request spends its time. It only shows something while the slow action is running, so "
            "in ticket chat ask the user to trigger it as you start sampling.\n"
            "    Oracle side: snapshot v$sql (executions, elapsed_time, sql_text of the statements on the "
            "path, e.g. INSERT INTO AUDIT_LOG) before and after one run of the action; the deltas give "
            "statement counts and DB seconds per action. If v$sql is not readable, say so.\n"
            "Use the real stack traces / log lines / rows to localize the ORIGIN. If the env is "
            "unreachable or yields nothing relevant, say so and fall back to Route B.\n"
        )
    route_a = (
        "\nROUTE A IS AVAILABLE for this environment. Gather real evidence FIRST "
        f"with these read-only commands (run from any directory; use exactly {py}, "
        "not a bare python3):\n"
        f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence check --env {qe}\n"
        f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence logs  --env {qe} "
        "--pattern '<regex: Exception|ERROR|failing class/correlationId>' --since 6h\n"
        f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence logs  --env {qe} "
        f"--pattern '<regex>' --date {created or 'YYYY-MM-DD'} --context 60\n"
        "    ^ use --date for the day the ticket was REPORTED: --since only reaches back 14 days "
        "from today, but the server keeps months of dated logs. --context 60 returns the whole "
        "stack trace, not just its first line. Search the reported day BEFORE concluding "
        "'no stack trace available'.\n"
        + _incident_hint(py, qe, incident, incident_source) +
        f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence pg    --env {qe} "
        "--sql 'SELECT ... read-only'   # only if a DB block exists\n"
        f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence oracle --env {qe} --source <name> "
        "--sql 'SELECT ... read-only'\n"
        f"    ^ Oracle sources configured here: {sources or '(none)'}. Each is a DIFFERENT schema. "
        "An integrated alert (selected_data_source like 'pva,vaers') runs one leg per source, "
        "each with its own master execution id (master_executed_configuration.integrated_ex_id / "
        "datasource) and its own status rows in ITS OWN schema. Check every leg in its own "
        "--source; querying a VAERS/FAERS/EVDAS leg's id in 'pva' proves nothing.\n"
        f"  {py} -m pvs_bug_factory.products.pvs.environments.evidence scheduler --env {qe}\n"
        "    ^ REQUIRED when the ticket says an alert/report never ran, stays 'Scheduled', is stuck "
        "or is late. It reads Quartz's own trigger table: STALLED means no alert of any type or "
        "tenant can start (environment — usually heap/restart), whatever the alert's own data "
        "looks like. Logs cannot prove this: the executor jobs log nothing when idle.\n"
        "Use the real stack traces / log lines to localize the ORIGIN. If the env is "
        "unreachable or yields nothing relevant, say so and fall back to Route B.\n"
    )
    return route_a
