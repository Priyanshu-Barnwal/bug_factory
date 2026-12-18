"""PV Signal golden baseline: everything the factory produces for PVS (system and task prompts,
finalise/review instructions, PR body, Jira field layout, config), so an engine change can prove PV
Signal's behaviour did not change.

    python products/pvs/tests/golden.py record   # write golden/*.txt next to this file
    python products/pvs/tests/golden.py check    # compare the current code with them (exit 1 on any diff)

Run with the package importable (PYTHONPATH = the folder that contains pvs_bug_factory). The recorded
files hold this machine's paths, so they stay local (git-ignored) and each developer records their own.
"""
from __future__ import annotations

import copy
import difflib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "golden"


def snapshots() -> dict:
    from pvs_bug_factory import config
    from pvs_bug_factory.core import agent_runner as ar
    from pvs_bug_factory.core import gates
    from pvs_bug_factory.integrations import github_client, jira_fields
    from pvs_bug_factory.webui import server as s
    from pvs_bug_factory.products.pvs import review

    review._observed_case_rule = lambda t, f: "<OBSERVED-CASE-RULE>"   # the finalise prompt calls it from review
    snap = {}

    # Settings a product pack takes over.
    keys = ["PVSIGNAL_PATH", "PVSNG_PATH", "GITHUB_REPO_OWNER", "PVSIGNAL_REPO", "PVSNG_REPO", "PLUGIN_REPOS",
            "DEFAULT_BASE_BRANCH", "JIRA_PROJECT", "JIRA_FILTER_ID", "JIRA_FIELD_RCA", "JIRA_FIELD_CA", "JIRA_FIELD_PA",
            "JIRA_BUG_FACTORY_LABEL", "PR_LABELS", "PR_LABELS_PVSNG", "PR_REVIEWERS", "PR_REVIEWERS_PVSNG",
            "PR_ASSIGNEE", "KB_LEARNED_FILE", "JIRA_FIELD_BUG_CLASS", "BQA_TESTER_PATH"]
    snap["config"] = json.dumps({k: getattr(config, k, None) for k in keys}, indent=1, default=str)

    for b in ["", "release_7.6", "release_7.5", "release_7.1.3"]:
        snap[f"system_prompt_{b or 'default'}"] = ar._build_system_prompt(b)
    t = {"key": "PVS-1", "summary": "Sample", "priority": "High", "environment": "https://pvs-x.dv.rxlogix.com",
         "created": "2026-11-01T10:00:00", "description": "STR: a\nExpected: b"}
    snap["task_prompt_b"] = ar._build_task_prompt(t, False, "CTX", "RESUME")
    snap["task_prompt_a_mt"] = ar._build_task_prompt(t, True, "CTX", "", multitenant=True)

    base = {"ticket": "PVS-1", "verdict": "code_bug", "route_used": "B_code_only", "reproduced": False,
            "root_cause": {"origin_location": "pvsignal:a.groovy:1", "symptom_location": "x", "on_failing_path": True,
                           "why_chain": ["a", "b"]},
            "fix": {"files_changed": [], "corrective_action": "fix it", "preventive_action": "p"},
            "verification": {"re_reproduced_gone": False, "compile_pass": True, "tests_pass": True,
                             "targeted_only": True, "tests_run": ["FooSpec > handles null"],
                             "new_tests": ["FooSpec > handles null"], "fix_failures": [],
                             "control_run": True, "control_failures": ["FooSpec > handles null"]},
            "confidence": 0.9, "recommendation": "OPEN_PR",
            "reported_symptoms": [{"symptom": "s", "cause": "code", "fixed_by_this_change": True, "evidence": "e"}],
            "impact": [{"area": "A.groovy:12", "before": "x", "after": "y", "intended": False, "risk": "med"}],
            "sibling_paths": [{"path": "B.groovy:3", "status": "fixed", "note": "n"}]}
    diff = "diff --git a/grails-app/services/A.groovy b/grails-app/services/A.groovy\n+x\n"
    gate_lines = []
    variants = {"proven": lambda r: None,
                "no_control": lambda r: r["verification"].update(control_run=False, control_failures=[]),
                "off_path_code_proof": lambda r: (r["root_cause"].update(on_failing_path=False), r.update(confidence=0.5)),
                "config_issue": lambda r: r.update(verdict="configuration_issue")}
    for name, mut in variants.items():
        r = copy.deepcopy(base)
        mut(r)
        g = gates.evaluate(r, changed_paths=["grails-app/services/A.groovy"], diff_text=diff)
        gate_lines.append(f"{name}: {g.decision} draft={g.open_as_draft} reason={g.draft_reason} | {' ; '.join(g.reasons)}")
    snap["gates"] = "\n".join(gate_lines)
    snap["pr_body"] = github_client._pr_body(base, draft_reason="code_proof")

    prs = [(config.PVSNG_REPO, "https://github.com/RxLogix/pvs-ng/pull/9"),
           (config.PVSIGNAL_REPO, "https://github.com/RxLogix/pvsignal/pull/8")]
    snap["finalise_prompt_prs"] = s._finalise_prompt("PVS-1", "/tmp/w", prs, {})
    snap["finalise_prompt_nopr"] = s._finalise_prompt("PVS-1", "/tmp/w", [], {"decision": "RCA_ONLY", "verdict": "code_bug",
                                                                               "reasons": ["r1"]})
    snap["finalise_prompt_retest"] = s._finalise_prompt("PVS-1", "/tmp/w", [], {}, "RETEST CONTEXT")
    snap["ng_review_rule"] = s._ng_review_rule("PVS-1", "/tmp/w/pvs-ng", ["https://x/pull/9"], "/tmp/w")
    snap["nightly_jql"] = s._nightly_jql(s._cfg_values()) if hasattr(s, "_nightly_jql") else ""
    jf = {"rca": [{"q": "Why?", "a": "Because."}], "val_rca": "NA.",
          "corrective_action": {"summary": "S", "points": ["p1"]}, "preventive_actions": ["x"],
          "impact_analysis": {"level": "Low", "scope": "s", "user_visible_change": "u", "areas_to_regress": "a"},
          "application_design_impact": {"level": "Low", "text": "t"}, "db_impact": {"text": "d"},
          "legacy_data_impact": "l"}
    snap["jira_fields"] = json.dumps(jira_fields.render(jf), indent=1, sort_keys=True)
    return snap


def main() -> int:
    mode = (sys.argv[1:] or ["check"])[0]
    snap = snapshots()
    if mode == "record":
        OUT.mkdir(parents=True, exist_ok=True)
        for k, v in snap.items():
            (OUT / f"{k}.txt").write_text(v, encoding="utf-8")
        print(f"recorded {len(snap)} snapshots in {OUT}")
        return 0
    bad = 0
    for k, v in snap.items():
        f = OUT / f"{k}.txt"
        old = f.read_text(encoding="utf-8") if f.exists() else None
        if old != v:
            bad += 1
            print(f"DIFF {k}")
            for ln in list(difflib.unified_diff((old or "").splitlines(), v.splitlines(), "recorded", "now", lineterm=""))[:20]:
                print("   ", ln)
    missing = [f.stem for f in OUT.glob("*.txt") if f.stem not in snap]
    for m in missing:
        bad += 1
        print(f"MISSING {m}")
    print("PVS GOLDEN: " + ("ALL SAME" if not bad else f"{bad} DIFFERENT") + f" ({len(snap)} snapshots)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
