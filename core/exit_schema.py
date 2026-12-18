"""
Exit contract for the coherent debugging loop.

The Claude agent investigates freely (Route A or B), but at the END of its run it
MUST emit exactly one JSON object matching EXIT_SCHEMA. That object is the ONLY
thing the deterministic gates (core/gates.py) read — the prose in between is for
humans, the JSON is the machine contract. Keeping the loop free but the exit
structured is the whole "prompt drives, harness proves" split.
"""

from __future__ import annotations

# Triage verdicts — only "code_bug" proceeds to a fix; the rest are RCA-only.
VERDICTS = (
    "already_fixed",
    "non_reproducible",
    "environment_issue",
    "configuration_issue",
    "external_dependency",   # origin is an external team's module/datasource — flag owner, NO PVS fix
    "code_bug",
    # The run could not establish a cause from evidence it actually observed (no
    # reachable env, no matching log/data, and the code alone admits several causes).
    # Honest "we don't know yet" — posted with what was checked and what evidence is
    # needed (evidence_to_raise); never written to the RCA fields, never learned.
    "insufficient_evidence",
)

ROUTES = ("A_environment_grounded", "B_code_only")

RECOMMENDATIONS = ("OPEN_PR", "RCA_ONLY")

CLAIM_STATUSES = ("confirmed", "refuted", "partially_confirmed", "unverified", "no_technical_claim")

# What caused each reported symptom. "unexplained" = investigated but not established.
SYMPTOM_CAUSES = ("code", "environment", "configuration", "data", "external", "unexplained")

# JSON Schema the agent's final message must satisfy. Enforced by validate().
EXIT_SCHEMA = {
    "type": "object",
    "required": [
        "ticket", "verdict", "route_used", "reproduced",
        "root_cause", "fix", "verification", "confidence", "recommendation",
    ],
    "properties": {
        "ticket": {"type": "string"},                       # e.g. PVS-100282
        "verdict": {"enum": list(VERDICTS)},
        "route_used": {"enum": list(ROUTES)},

        # Ground truth actually gathered (empty/false on Route B when unavailable).
        "reproduced": {"type": "boolean"},
        "evidence": {
            "type": "object",
            "properties": {
                "stack_trace": {"type": "string"},
                "log_excerpt": {"type": "string"},
                "db_findings": {"type": "string"},
                "repro_steps": {"type": "array", "items": {"type": "string"}},
            },
        },

        # Localization — origin vs symptom kept DISTINCT (this is the whole point).
        "root_cause": {
            "type": "object",
            "required": ["origin_location", "on_failing_path", "why_chain"],
            "properties": {
                # "repo:path:line" — repo is one of the product's repos (pvsignal / pvs-ng for PVS).
                "origin_location": {"type": "string"},
                "symptom_location": {"type": "string"},
                # True == origin_location lies on the observed failing path.
                "on_failing_path": {"type": "boolean"},
                "why_chain": {"type": "array", "items": {"type": "string"}},
            },
        },

        "fix": {
            "type": "object",
            "required": ["files_changed", "corrective_action"],
            "properties": {
                "files_changed": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["repo", "path"],
                        "properties": {
                            # the product's repo key: config.BACKEND_KEY / FRONTEND_KEY / a plugin key
                            "repo": {"type": "string"},
                            "path": {"type": "string"},
                            "line_range": {"type": "string"},
                        },
                    },
                },
                "corrective_action": {"type": "string"},
                "preventive_action": {"type": "string"},
            },
        },

        # Behavioral proof the patch works.
        "verification": {
            "type": "object",
            "required": ["re_reproduced_gone", "compile_pass", "tests_pass"],
            "properties": {
                "re_reproduced_gone": {"type": "boolean"},  # failure no longer reproduces
                "compile_pass": {"type": "boolean"},
                "tests_pass": {"type": "boolean"},
                # Set true ONLY when tests_pass is false because the relevant spec
                # FILE is broken at HEAD by unrelated code (won't compile) and you
                # CONFIRMED it is pre-existing (e.g. git stash your change, re-run,
                # same error). Never set it to excuse a test you simply didn't run.
                "tests_blocked_preexisting": {"type": "boolean"},
                # Pre-existing-failure accounting. When tests_pass is false, list the
                # failing test names WITH the fix (fix_failures) and WITHOUT it — your
                # production change stashed, test changes kept (baseline_failures) —
                # plus the tests you added/extended (new_tests). The gate, not the
                # agent, decides: failures that also fail at baseline don't count.
                "baseline_failures": {"type": "array", "items": {"type": "string"}},
                "fix_failures": {"type": "array", "items": {"type": "string"}},
                "new_tests": {"type": "array", "items": {"type": "string"}},
                # Targeted verification: true when you ran ONLY the fix's own test
                # features (Gradle `--tests 'Spec.feature*'`), once, with the fix in
                # place. tests_run lists every test that actually executed, as the
                # runner printed it; fix_failures lists any of them that failed.
                "targeted_only": {"type": "boolean"},
                "tests_run": {"type": "array", "items": {"type": "string"}},
                "notes": {"type": "string"},
                # The test (a name in tests_run) that replays the failure exactly as observed
                # on the environment — same tenant, labels, config values and data shape as the
                # evidence — and fails without the fix. A control case does not count.
                "observed_case_test": {"type": "string"},
                # Facts the fix relies on that were NOT confirmed on the environment
                # (e.g. "tenant 4 has its own Trend Metric Field override"). Empty when none.
                "unverified_premises": {"type": "array", "items": {"type": "string"}},
                # Revert-and-rerun control: the new_tests run again with ONLY the production
                # change reverted (test changes kept). control_run true when it ran;
                # control_failures = the new tests that FAILED in it (each should).
                "control_run": {"type": "boolean"},
                "control_failures": {"type": "array", "items": {"type": "string"}},
                # Existing spec files of every changed class, run once with the fix
                # (regression check), and any of their tests that failed with the fix.
                "regression_specs": {"type": "array", "items": {"type": "string"}},
                "regression_failures": {"type": "array", "items": {"type": "string"}},
            },
        },

        # Impact on existing functionality: one row per caller / sibling path / persisted-data
        # shape the change reaches. intended=false on any row means a behaviour change nobody
        # asked for (a defect, or a risk to flag).
        "impact": {"type": "array", "items": {"type": "object"}},
        # The same defect class in sibling paths (other alert types, export vs grid, GSP vs
        # pvs-ng, other entities): status fixed | same_defect_out_of_scope | not_affected.
        "sibling_paths": {"type": "array", "items": {"type": "object"}},
        # Content of the seven Jira analysis fields (RCA, CA, PA, Impact Analysis, Application Design
        # Impact, DB Impact, Impact on Legacy Data); integrations/jira_fields.py lays it out.
        "jira_fields": {"type": "object"},

        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "confidence_basis": {"type": "string"},
        "evidence_to_raise": {"type": "string"},

        # Set when verdict == external_dependency: which team/module must fix it,
        # e.g. "PVR/pvreports", "Spotfire", "FAERS", "VigiBase", "VAERS", "JADER",
        # "EudraVigilance/EVDAS". Paired with a clear "no fix at PVS end" statement.
        "external_owner": {"type": "string"},
        # Short hand-off for the owning team, posted as its own Jira comment (the full analysis is
        # too long for another team to act on): summary, concrete checks, key evidence.
        "external_handoff": {
            "type": "object",
            "properties": {
                "summary": {"type": "string"},
                "checks": {"type": "array", "items": {"type": "string"}},
                "evidence": {"type": "array", "items": {"type": "string"}},
            },
        },

        # The agent's own call; the gates re-derive and can override it.
        "recommendation": {"enum": list(RECOMMENDATIONS)},

        # One entry per human comment the TICKET CONTEXT lists under "Comments you MUST
        # answer" (id without the "C"). The gate refuses an RCA that skips one, so a
        # commenter's finding (e.g. a DB team's "wrong schema") is never silently ignored.
        "comment_claims": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["comment_id", "status", "evidence"],
                "properties": {
                    "comment_id": {"type": "string"},
                    "author": {"type": "string"},
                    "claim": {"type": "string"},          # the claim, in one sentence
                    "status": {"enum": list(CLAIM_STATUSES)},
                    "evidence": {"type": "string"},       # what proved/refuted it, or what was tried
                },
            },
        },

        # Every symptom the ticket reports, MAIN complaint first, each with its own cause and
        # whether THIS change fixes it. A ticket can mix an environment failure with a real but
        # minor code defect (PVS-106440: alerts never ran because the scheduler was stuck, and the
        # run date displayed wrongly). The gate drafts a PR that leaves the main symptom unfixed,
        # and the Jira comment leads with it, so a side fix never reads as "the" root cause.
        "reported_symptoms": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["symptom", "cause", "fixed_by_this_change", "evidence"],
                "properties": {
                    "symptom": {"type": "string"},              # in the reporter's terms
                    "cause": {"enum": list(SYMPTOM_CAUSES)},
                    "fixed_by_this_change": {"type": "boolean"},
                    "evidence": {"type": "string"},             # what proved the cause, or what was tried
                    "action_needed": {"type": "string"},        # who/what fixes it when this PR does not
                },
            },
        },

        # OPTIONAL code-grounded Steps-To-Reproduce — a precise reproduction drawn
        # from the ACTUAL code path (config/data preconditions, the branch taken, the
        # observable result), better than the ticket's UI-only STR. Posted to the PR
        # only when the origin+STR flag is on; never gates. An array of ordered steps.
        "developer_str": {"type": "array", "items": {"type": "string"}},

        # OPTIONAL institutional-learning hook. Set should_update ONLY when the run
        # surfaced a REUSABLE symptom→origin pattern worth teaching future runs (not
        # ticket-specific trivia). The harness (core/kb_writer.py) appends it to the
        # learned KB with provenance. Never required; malformed/absent = simply not
        # learned, and it never affects the gate decision.
        "kb_update": {
            "type": "object",
            "properties": {
                "should_update": {"type": "boolean"},
                "id": {"type": "string"},          # stable kebab slug for dedup
                "title": {"type": "string"},       # short "symptom → origin" headline
                "pattern": {"type": "string"},     # the reusable insight
                "applies_when": {"type": "string"},# how a future run recognizes it
                "evidence": {"type": "string"},    # what in THIS ticket proved it
            },
        },
    },
}


def validate(result: dict) -> list:
    """Lightweight structural validation. Returns a list of problems (empty == ok).

    Deliberately dependency-free (no jsonschema) — checks the required shape the
    gates rely on, so a malformed agent emission fails loud instead of silently
    slipping past a gate.
    """
    problems: list = []
    if not isinstance(result, dict):
        return ["exit payload is not a JSON object"]

    for key in EXIT_SCHEMA["required"]:
        if key not in result:
            problems.append(f"missing required field: {key}")

    if result.get("verdict") not in VERDICTS:
        problems.append(f"verdict must be one of {VERDICTS}")
    if result.get("route_used") not in ROUTES:
        problems.append(f"route_used must be one of {ROUTES}")
    if result.get("recommendation") not in RECOMMENDATIONS:
        problems.append(f"recommendation must be one of {RECOMMENDATIONS}")

    conf = result.get("confidence")
    if not isinstance(conf, (int, float)) or not (0 <= conf <= 1):
        problems.append("confidence must be a number in [0, 1]")

    rc = result.get("root_cause")
    if isinstance(rc, dict):
        if "origin_location" not in rc:
            problems.append("root_cause.origin_location is required")
        if not isinstance(rc.get("on_failing_path"), bool):
            problems.append("root_cause.on_failing_path must be boolean")
    elif "root_cause" not in problems:
        problems.append("root_cause must be an object")

    v = result.get("verification")
    if isinstance(v, dict):
        for k in ("baseline_failures", "fix_failures", "new_tests", "tests_run",
                  "control_failures", "regression_specs", "regression_failures"):
            if k in v and not (isinstance(v[k], list) and all(isinstance(t, str) for t in v[k])):
                problems.append(f"verification.{k} must be a list of test-name strings")

    cc = result.get("comment_claims")
    if cc is not None:
        if not isinstance(cc, list):
            problems.append("comment_claims must be a list")
        else:
            for i, c in enumerate(cc):
                if not isinstance(c, dict) or not c.get("comment_id"):
                    problems.append(f"comment_claims[{i}].comment_id is required")
                elif c.get("status") not in CLAIM_STATUSES:
                    problems.append(f"comment_claims[{i}].status must be one of {CLAIM_STATUSES}")

    rs = result.get("reported_symptoms")
    if rs is not None:
        if not isinstance(rs, list):
            problems.append("reported_symptoms must be a list")
        else:
            for i, r in enumerate(rs):
                if not isinstance(r, dict) or not str(r.get("symptom") or "").strip():
                    problems.append(f"reported_symptoms[{i}].symptom is required")
                elif r.get("cause") not in SYMPTOM_CAUSES:
                    problems.append(f"reported_symptoms[{i}].cause must be one of {SYMPTOM_CAUSES}")
                elif not isinstance(r.get("fixed_by_this_change"), bool):
                    problems.append(f"reported_symptoms[{i}].fixed_by_this_change must be boolean")

    return problems
