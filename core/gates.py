"""
Deterministic accuracy gates — the "harness proves" half of the design.

The agent's exit JSON is a set of CLAIMS. These gates decide, in code, whether a
fix has earned an auto-PR or must degrade to an RCA-only comment. A prompt can be
talked past; a gate cannot. This is what makes the autonomy safe: nothing becomes
a PR unless the agent's own reported evidence clears every bar.

A ticket earns OPEN_PR only if ALL hard gates pass. Any failure → RCA_ONLY, with
the reasons recorded so the Jira comment can say exactly what evidence was missing.
"""

from __future__ import annotations
import re
from dataclasses import dataclass, field

from pvs_bug_factory import config
from pvs_bug_factory.core import exit_schema


@dataclass
class GateResult:
    decision: str                       # "OPEN_PR" | "RCA_ONLY"
    reasons: list = field(default_factory=list)   # why (esp. for RCA_ONLY)
    passed: dict = field(default_factory=dict)    # gate name -> bool
    schema_problems: list = field(default_factory=list)
    human_flagged: bool = False         # sensitive area -> PR opened as DRAFT
    open_as_draft: bool = False         # sensitive / migration / test-infra -> DRAFT PR
    draft_reason: str = ""              # "migration" | "test_infra" | "" (banner selector)
    unaddressed_claims: list = field(default_factory=list)  # human comments the RCA skipped


def unaddressed_claims(result: dict, required: list | None) -> list:
    """Required human comments (ticket_context.claim_comments) that the exit payload does
    not answer: no comment_claims entry, or no evidence for a status other than
    no_technical_claim. Ids are compared without the "C" prefix the context shows."""
    answered = {}
    for c in result.get("comment_claims") or []:
        if isinstance(c, dict) and c.get("comment_id"):
            answered[str(c["comment_id"]).lstrip("Cc")] = c
    missing = []
    for r in required or []:
        a = answered.get(str(r.get("comment_id", "")).lstrip("Cc"))
        if not a or (a.get("status") != "no_technical_claim" and not str(a.get("evidence") or "").strip()):
            missing.append(r)
    return missing


def unconfirmed_reason(result: dict, decision: str) -> str:
    """Why an analysis must be presented as UNCONFIRMED (empty == it may be presented as
    the RCA). An unconfirmed analysis gets a banner in the Jira comment, is never written
    to the RCA/CA/PA fields, and never teaches the learned KB.

      - verdict insufficient_evidence: the agent itself established no cause;
      - UNCONFIRMED_BELOW_BAR (on for non-PVS products): an RCA-only result whose
        confidence is under the bar — a hypothesis, not a finding (27-Nov-2026 PVR trial:
        confident-sounding but wrong RCAs were posted as fact)."""
    if not isinstance(result, dict):
        return ""
    if result.get("verdict") == "insufficient_evidence":
        return "insufficient evidence: the run could not establish a cause from observed evidence"
    if config.UNCONFIRMED_BELOW_BAR and decision != "OPEN_PR":
        try:
            conf = float(result.get("confidence", 0.0))
        except (TypeError, ValueError):
            conf = 0.0
        if conf < config.CONFIDENCE_BAR:
            return (f"confidence {conf:.2f} is below the bar {config.CONFIDENCE_BAR:.2f}: "
                    "a hypothesis, not a confirmed root cause")
    return ""


def symptom_gaps(result: dict) -> tuple:
    """(main_unfixed, unexplained): the ticket's main reported symptom when this change does not
    fix it, and every symptom the agent could not explain. Empty when reported_symptoms is absent."""
    rs = [r for r in (result.get("reported_symptoms") or []) if isinstance(r, dict)]
    main = rs[0] if rs and not rs[0].get("fixed_by_this_change") else None
    return main, [r for r in rs if r.get("cause") == "unexplained"]


def observed_case_gaps(result: dict) -> list:
    """Reasons a Route-A code fix is not shown to clear the failure AS OBSERVED on the env:
    no named test replaying the env's failing values (or it did not run), or the fix rests
    on premises never confirmed there. Empty when the flag is off or it does not apply."""
    if not (config.REQUIRE_OBSERVED_CASE_TEST and result.get("verdict") == "code_bug"
            and str(result.get("route_used", "")).startswith("A")):
        return []
    v = result.get("verification") or {}
    out = []
    t = str(v.get("observed_case_test") or "").strip()
    ran = [str(r).strip() for r in (v.get("tests_run") or [])]
    if not t:
        out.append("no test replays the failure as observed on the environment (observed_case_test "
                   "missing) — the fix may cover a different case than the one that failed; "
                   "opened as DRAFT")
    elif ran and not any(r == t or r.startswith(t) or t.startswith(r) for r in ran):
        out.append(f"observed-case test '{t[:80]}' is not among the tests that ran — opened as DRAFT")
    prem = [str(p).strip() for p in (v.get("unverified_premises") or []) if str(p).strip()]
    if prem:
        out.append("fix relies on premise(s) not confirmed on the environment: "
                   + "; ".join(f"'{p[:90]}'" for p in prem[:3]) + " — opened as DRAFT")
    return out


def _is_migration_only(changed_paths: list) -> bool:
    """True when EVERY changed file is a DB migration / non-compiled changelog
    (Liquibase groovy under migrations/, a .sql, or a changelog registration) and
    there is at least one change. Uses the REAL git-changed paths, so a compiled
    source edit can never be disguised as migration-only."""
    if not changed_paths:
        return False

    def _is_migration(p: str) -> bool:
        p = p.lower()
        return ("/migrations/" in p or "grails-app/migrations/" in p
                or p.endswith(".sql") or "changelog" in p)

    return all(_is_migration(p) for p in changed_paths)


# Front-end asset extensions that pvsignal has no unit-test seam for. A .groovy,
# .java or .sql edit is deliberately absent: anything compiled or test-ownable must
# go through the normal verification gate.
_NO_SEAM_SUFFIXES = (".js", ".gsp", ".hbs", ".handlebars", ".css", ".scss", ".tag")


def _is_no_test_seam(changed_paths: list) -> bool:
    """True when EVERY changed file is a front-end asset with no unit-test seam in
    pvsignal (no package.json / karma), and there is at least one change.

    Uses the REAL git-changed paths, so a compiled source edit can never be
    disguised as asset-only. A change touching a spec file is excluded too — if the
    agent could write a spec, the normal test gate applies."""
    if not changed_paths:
        return False

    def _is_asset(p: str) -> bool:
        p = p.lower()
        if "/test/" in p or p.endswith("spec.groovy"):
            return False
        return p.endswith(_NO_SEAM_SUFFIXES)

    return all(_is_asset(p) for p in changed_paths)


# Any tenant mention in a changed production line: TenantContext, tenant ids, RLS
# (f_tenant_security / pvs.tenant_id), multi-tenant cache regions, DEFAULT_TENANT_ID…
_TENANT_CODE = re.compile(r"tenant", re.I)
_TEST_PATH = re.compile(r"(^|/)src/test/|Spec\.groovy$|Test\.groovy$|\.spec\.ts$")


def touches_tenant_code(diff_text: str) -> bool:
    """True if a changed (+/-) line in a NON-test file mentions tenant handling."""
    in_test = False
    for line in (diff_text or "").splitlines():
        if line.startswith("diff --git "):
            in_test = bool(_TEST_PATH.search(line.split(" b/")[-1]))
            continue
        if in_test or line.startswith(("+++", "---")):
            continue
        if line[:1] in "+-" and _TENANT_CODE.search(line):
            return True
    return False


def preexisting_only(v: dict) -> tuple:
    """Did the tests 'fail' only because of failures that predate the fix?

    Returns (ok, ignored, regressions, new_failing), computed from the agent's
    reported test-name lists rather than a self-declared boolean. ok is True only
    when there ARE failures, every one of them also fails at baseline (fix's
    production change stashed), and none of the fix's own new/extended tests fail.
    Missing lists → (False, …): we can't tell old from new, so nothing is excused.
    """
    base, fixf = v.get("baseline_failures"), v.get("fix_failures")
    new = v.get("new_tests") or []
    if not (isinstance(base, list) and isinstance(fixf, list)):
        return False, [], [], []
    baseline = {t.strip() for t in base}
    failing = {t.strip() for t in fixf}
    regressions = sorted(failing - baseline)
    new_failing = sorted({t.strip() for t in new} & failing)
    ok = bool(failing) and not regressions and not new_failing
    return ok, sorted(failing & baseline), regressions, new_failing


def targeted_only(v: dict) -> tuple:
    """Did a targeted run (only the fix's own test features, once, with the fix)
    actually prove the fix?

    Returns (applies, ok, problem). applies is False unless the run declared
    targeted_only and the config allows it — callers then fall back to the
    baseline accounting. ok is True only when tests were really run, the fix's
    new/extended tests are among them (exact name or an @Unroll iteration of it),
    and none of them failed. Re-derived from the lists, never the agent's boolean.
    """
    if not (config.TARGETED_TESTS_ONLY and v.get("targeted_only")):
        return False, False, ""
    ran = [t.strip() for t in (v.get("tests_run") or []) if str(t).strip()]
    new = [t.strip() for t in (v.get("new_tests") or []) if str(t).strip()]
    failed = [t.strip() for t in (v.get("fix_failures") or []) if str(t).strip()]
    if not ran:
        return True, False, "targeted run reported no executed tests (tests_run empty)"
    if not new:
        return True, False, "targeted run names no tests added/changed by the fix (new_tests empty)"
    not_run = [t for t in new if not any(r == t or r.startswith(t) for r in ran)]
    if not_run:
        return True, False, "fix's test(s) not in the targeted run: " + ", ".join(not_run[:5])
    if failed:
        return True, False, "targeted test(s) fail with the fix: " + ", ".join(failed[:5])
    return True, True, ""


def _named_in(test: str, names: list) -> bool:
    """A test name matches a runner-printed name exactly or as an @Unroll iteration of it."""
    return any(n == test or n.startswith(test) or test.startswith(n) for n in names)


def control_gaps(v: dict) -> tuple:
    """(proven, problems) for the revert-and-rerun control and the regression run.

    proven: every new test failed with only the production change reverted, so the tests
    really exercise the fix. problems: reasons to open the PR as a DRAFT — no control run,
    tests that pass without the fix, or existing specs of the changed classes that fail with
    the fix and are not listed as failing without it (baseline_failures)."""
    new = [t.strip() for t in (v.get("new_tests") or []) if str(t).strip()]
    ctrl = [t.strip() for t in (v.get("control_failures") or []) if str(t).strip()]
    problems = []
    proven = False
    if not new:
        pass                                   # the targeted/baseline gates already report it
    elif not v.get("control_run"):
        problems.append("no revert-and-rerun control: the new tests were not run with the "
                        "production change reverted, so nothing shows they fail without the fix")
    else:
        weak = [t for t in new if not _named_in(t, ctrl)]
        if weak:
            problems.append("test(s) also pass WITHOUT the fix, so they do not prove it: "
                            + ", ".join(weak[:5]))
        else:
            proven = True
    base = [t.strip() for t in (v.get("baseline_failures") or []) if str(t).strip()]
    regress = [t.strip() for t in (v.get("regression_failures") or []) if str(t).strip()
               and not _named_in(t.strip(), base)]
    if regress:
        proven = False
        problems.append("existing spec(s) of the changed classes fail with the fix and are not shown "
                        "to fail without it: " + ", ".join(regress[:5]))
    return proven, problems


def evaluate(result: dict, changed_paths: list | None = None,
             diff_text: str | None = None, required_claims: list | None = None) -> GateResult:
    """Run all gates over a (parsed) agent exit payload and return the decision.

    changed_paths: the REAL repo-relative files git says changed (from the
    worktrees). Used only to detect a migration-only change; None disables it.
    required_claims: human comments the agent had to answer (ticket_context.claim_comments).
    """
    # An extra claim with no comment_id answers nothing (required ones are matched by id
    # below), so drop it rather than fail the whole payload. PVS-106454: the agent added
    # an id-less entry for an "FYI:" comment and a verified fix was thrown away as RCA_ONLY.
    dropped = 0
    if isinstance(result, dict) and isinstance(result.get("comment_claims"), list):
        kept = [c for c in result["comment_claims"] if not (isinstance(c, dict) and not c.get("comment_id"))]
        dropped = len(result["comment_claims"]) - len(kept)
        if dropped:
            result = {**result, "comment_claims": kept}
    skipped = unaddressed_claims(result if isinstance(result, dict) else {}, required_claims)
    gate = _evaluate(result, changed_paths, diff_text)
    if dropped:
        gate.reasons.append(f"ignored {dropped} comment_claims entr{'y' if dropped == 1 else 'ies'} "
                            "with no comment_id (not a comment the harness asked about)")
    if gate.decision == "OPEN_PR" and isinstance(result, dict):
        # A real fix for a side defect must not read as the ticket's fix (PVS-106440: the PR fixed
        # a run-date display bug; the alerts never ran because the scheduler was stuck).
        main, unexplained = symptom_gaps(result)
        notes = []
        if main:
            notes.append(f"this PR does not fix the ticket's main symptom ('{main.get('symptom', '')[:90]}', "
                         f"cause: {main.get('cause')}) — opened as DRAFT; the RCA comment leads with it")
        if unexplained:
            notes.append("cause not established for: "
                         + "; ".join(f"'{r.get('symptom', '')[:70]}'" for r in unexplained)
                         + " — opened as DRAFT")
        if (not result.get("reported_symptoms") and diff_text is not None
                and result.get("verdict") == "code_bug"):
            notes.append("reported_symptoms missing: no statement of which reported symptoms this fix "
                         "covers — opened as DRAFT")
        notes += observed_case_gaps(result) if diff_text is not None else []
        if notes:
            gate.reasons[0:0] = notes
            gate.open_as_draft = True
            gate.draft_reason = gate.draft_reason or "partial_fix"
    gate.passed["comment_claims_addressed"] = not skipped
    if skipped:
        # A fix or RCA that ignores a person's finding on the ticket is not trustworthy
        # enough to auto-PR or to write into the RCA fields, whatever else it proves.
        gate.decision = "RCA_ONLY"
        gate.unaddressed_claims = skipped
        gate.reasons.insert(0, "RCA does not answer human comment(s) "
                            + ", ".join(f"C{c['comment_id']} ({c.get('author', '')})" for c in skipped)
                            + " — not written to the RCA fields; needs a human to reconcile")
    return gate


def _evaluate(result: dict, changed_paths: list | None = None,
              diff_text: str | None = None) -> GateResult:
    problems = exit_schema.validate(result)
    if problems:
        # A malformed emission cannot be trusted to auto-PR — fail safe.
        return GateResult(
            decision="RCA_ONLY",
            reasons=["agent exit payload failed schema validation"],
            schema_problems=problems,
        )

    passed: dict = {}
    reasons: list = []

    # 1. Verdict gate — only an actual code bug is fixable by a PR.
    verdict = result.get("verdict")
    passed["verdict_is_code_bug"] = verdict == "code_bug"
    if verdict == "external_dependency":
        owner = result.get("external_owner") or "an external module"
        reasons.append(f"external dependency — origin owned by {owner}; NO fix at {config.PRODUCT_SHORT} end")
    elif verdict == "insufficient_evidence":
        reasons.append("insufficient evidence — no root cause established from observed evidence; "
                       "posted as open questions + the evidence needed, RCA fields not written")
    elif not passed["verdict_is_code_bug"]:
        reasons.append(f"verdict is '{verdict}', not a code bug — RCA only")

    # 2. Reachability oracle — origin must sit on the observed failing path.
    on_path = bool(result.get("root_cause", {}).get("on_failing_path"))
    if config.ENFORCE_REACHABILITY:
        passed["reachability"] = on_path
        if not on_path:
            reasons.append("root cause not confirmed on the observed failing path "
                           "(wrong-place risk) — RCA only")
    else:
        passed["reachability"] = True

    # 3. Verification gate — build + tests must pass. Behavioral re-reproduction
    # (re_reproduced_gone) is required only when REQUIRE_REPRO_VERIFICATION is on.
    # EXCEPTION: a migration-only change (Liquibase/SQL, no compiled source) has no
    # unit-test seam and can't be test-proven headlessly; if it compiles clean we
    # relax to compile-only and open it as a DRAFT (human applies + verifies),
    # rather than burying a real DB fix as RCA-only.
    # A SECOND exception: the fix is proven (compiles + the failure no longer
    # re-reproduces + direct execution) but tests_pass=false only because the spec
    # FILE is broken at HEAD by unrelated code — a branch limitation, not the fix.
    # If the agent CONFIRMED that (tests_blocked_preexisting) and proved the failure
    # is gone behaviorally, we accept that stronger proof in lieu of a suite run and
    # open a DRAFT. This demands re_reproduced_gone — we waive the suite, not proof.
    v = dict(result.get("verification", {}) or {})
    # Targeted run: only the fix's own features ran, so there is no baseline to
    # compare — tests_pass is re-derived from what actually ran and failed.
    tgt_applies, tgt_ok, tgt_problem = targeted_only(v)
    if tgt_applies:
        v["tests_pass"] = tgt_ok
        reasons.append(f"tests: targeted run of the fix's own test(s) — "
                       f"{len(v.get('tests_run') or [])} ran, all passed" if tgt_ok
                       else f"tests: {tgt_problem}")
    # Old failures don't count: if every failing test also fails without the fix and
    # the fix's own tests pass, treat the suite as passed (a normal PR, not a draft).
    pre_ok, pre_ignored, pre_regressions, pre_new_failing = preexisting_only(v)
    if tgt_applies:
        pass
    elif config.IGNORE_PREEXISTING_TEST_FAILURES and not v.get("tests_pass") and pre_ok:
        v["tests_pass"] = True
        reasons.append(f"tests: {len(pre_ignored)} pre-existing failure(s) ignored — they fail "
                       "identically without this fix; no new failures and the fix's own tests pass")
    elif not v.get("tests_pass"):
        if pre_regressions:
            reasons.append("tests: fix introduces new failure(s): " + ", ".join(pre_regressions[:5]))
        if pre_new_failing:
            reasons.append("tests: the fix's own test(s) fail: " + ", ".join(pre_new_failing[:5]))
    migration_only = (config.ALLOW_MIGRATION_ONLY_DRAFT_PR
                      and _is_migration_only(changed_paths or []))
    test_infra_ok = (config.ALLOW_PREEXISTING_TEST_BREAK_DRAFT_PR
                     and bool(v.get("tests_blocked_preexisting"))
                     and bool(v.get("compile_pass"))
                     and bool(v.get("re_reproduced_gone")))
    # A THIRD exception: the change is entirely front-end assets, which pvsignal has
    # no unit-test seam for at all (no package.json/karma) — so unlike the case
    # above, no spec could be written rather than one being broken. We accept the
    # same stronger proof: it compiles and the failure no longer re-reproduces.
    no_seam_ok = (config.ALLOW_NO_TEST_SEAM_DRAFT_PR
                  and _is_no_test_seam(changed_paths or [])
                  and bool(v.get("compile_pass"))
                  and bool(v.get("re_reproduced_gone")))
    need = ["compile_pass", "tests_pass"]
    if config.REQUIRE_REPRO_VERIFICATION:
        need.append("re_reproduced_gone")
    if migration_only and v.get("compile_pass"):
        need = ["compile_pass"]                       # tests/repro N/A to a migration
    elif test_infra_ok or no_seam_ok:
        need = ["compile_pass", "re_reproduced_gone"]  # suite waived; behavioral proof required
    missing = [k for k in need if not v.get(k)]
    passed["verification"] = not missing
    if missing:
        reasons.append(f"fix not verified (missing: {', '.join(missing)}) — RCA only")
    # Relaxed == we let a not-fully-tested change through on the stronger/other proof.
    migration_relaxed = migration_only and passed["verification"] and not v.get("tests_pass")
    test_infra_relaxed = (test_infra_ok and not migration_relaxed
                          and passed["verification"] and not v.get("tests_pass"))
    no_seam_relaxed = (no_seam_ok and not migration_relaxed and not test_infra_relaxed
                       and passed["verification"] and not v.get("tests_pass"))

    # 4. Confidence bar.
    conf = float(result.get("confidence", 0.0))
    passed["confidence"] = conf >= config.CONFIDENCE_BAR
    if not passed["confidence"]:
        reasons.append(f"confidence {conf:.2f} < bar {config.CONFIDENCE_BAR:.2f} — RCA only")

    # 5. Human-review flag — sensitive area (auth/authz/crypto/payments/PII, or a
    # change to what safety data is shown). This does NOT block the PR: a PR is
    # reviewed by a human before merge anyway, so we OPEN it — as a DRAFT, clearly
    # marked — rather than forcing RCA-only and making the reviewer recreate it.
    flagged = bool(result.get("flag_for_human_review"))
    passed["not_human_flagged"] = True   # informational only; never blocks the PR

    decision = "OPEN_PR" if all(passed.values()) else "RCA_ONLY"
    open_as_draft = False
    draft_reason = ""
    # Revert-and-rerun control (live runs only: saved results predate the fields).
    ctrl_proven, ctrl_problems = control_gaps(v)
    ctrl_applies = (config.REQUIRE_CONTROL_RUN and diff_text is not None
                    and verdict == "code_bug" and bool(v.get("tests_pass")))
    # A tested fix the control run proves, held only by reachability/confidence (Route B
    # without an env to confirm the failing path): open it as a DRAFT for the finalise stage
    # instead of discarding it.
    held_by = {k for k, ok in passed.items() if not ok}
    if (decision == "RCA_ONLY" and config.ALLOW_CODE_PROOF_DRAFT_PR and diff_text is not None
            and held_by and held_by <= {"reachability", "confidence"}
            and conf >= config.CODE_PROOF_MIN_CONFIDENCE and ctrl_proven
            and bool(v.get("tests_pass")) and not migration_relaxed
            and not test_infra_relaxed and not no_seam_relaxed):
        decision = "OPEN_PR"
        open_as_draft, draft_reason = True, "code_proof"
        reasons = [r.replace(" — RCA only", " — held, see below") for r in reasons]
        reasons.append("held by " + " + ".join(sorted(held_by)) + ", but the fix is proven in code "
                       "(compiles, its tests pass, and they fail with the production change "
                       "reverted) — opened as a DRAFT PR for the finalise stage to confirm the "
                       "reported flow")
    if decision == "OPEN_PR":
        if migration_relaxed:
            reasons.append("migration-only change (no compiled source; compiles clean) — "
                           "tests N/A; opened as DRAFT PR for human application + verification")
            open_as_draft, draft_reason = True, "migration"
        elif test_infra_relaxed:
            reasons.append("fix proven (compiles + failure no longer re-reproduces) but the spec "
                           "file is broken at HEAD by unrelated code — opened as DRAFT PR; run the "
                           "spec once that pre-existing break is repaired")
            open_as_draft, draft_reason = True, "test_infra"
        elif no_seam_relaxed:
            reasons.append(f"front-end assets only — {config.BACKEND_KEY} has no JS/GSP unit-test seam, so no "
                           "spec could be written; fix proven behaviorally (compiles + failure no "
                           "longer re-reproduces) — opened as DRAFT PR for human verification in a "
                           "real browser")
            open_as_draft, draft_reason = True, "no_test_seam"
        # Live runs only (History re-evaluates saved results without a diff → unchanged).
        if (config.REQUIRE_TENANT_TEST and diff_text is not None and touches_tenant_code(diff_text)
                and not any("tenant" in str(t).lower() for t in (v.get("new_tests") or []))):
            reasons.append("fix changes tenant handling but adds no test under a non-default tenant "
                           "— opened as DRAFT PR; add a tenant-scoped test before marking ready")
            open_as_draft = True
            draft_reason = draft_reason or "tenant_test"
        if ctrl_applies and ctrl_problems:
            reasons.extend(p + " — opened as DRAFT" for p in ctrl_problems)
            open_as_draft = True
            draft_reason = draft_reason or "weak_tests"
        if flagged:
            reasons.append("flagged as sensitive — opened as a DRAFT PR for human review")
            open_as_draft = True
    return GateResult(decision=decision, reasons=reasons, passed=passed,
                      human_flagged=flagged, open_as_draft=open_as_draft,
                      draft_reason=draft_reason)
