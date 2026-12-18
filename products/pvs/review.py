"""PR review and finalisation with the PV Signal skills (diff-checker, ng-pr-review/ng-code, pvs-finalise-ticket).

Moved out of webui/server.py; the server re-exports these names for its request handlers."""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import time

from pathlib import Path
from pvs_bug_factory import config as _cfg
from pvs_bug_factory.core import platform_util as _plat
from pvs_bug_factory.core import product as _product
from pvs_bug_factory.core import ticket_chat as _chat
from pvs_bug_factory.products.pvs.snyk import remediation as _snyk



# Skills the factory ships live with their product: products/<id>/skills/<name>/.


def _bundled_skill(name: str, pid: str = "pvs") -> Path:
    """SKILL.md the factory ships for `name` in product `pid`."""
    return _PRODUCTS_DIR / (pid or "pvs") / "skills" / name / "SKILL.md"
# Skills the factory ships and keeps in sync in the checkout (the bundled copy is the source).
_FACTORY_OWNED_SKILLS = {"pvs-finalise-ticket", "ng-code", "ng-pr-review"}
# pvs-ng PRs are reviewed with the team's Angular skills instead of diff-checker.
_NG_SKILLS = ("ng-pr-review", "ng-code")


def _ensure_skill(name: str, repo_path: str, pid: str = "pvs") -> str:
    """Make sure <repo>/.claude/skills/<name>/SKILL.md exists, installing the copy the Bug
    Factory ships when it's missing (a teammate's fresh clone has no .claude/). Keeps .claude/
    out of git via the clone's own .git/info/exclude. Returns "" on success, else an error."""
    dst = Path(repo_path) / ".claude" / "skills" / name / "SKILL.md"
    src = _bundled_skill(name, pid)
    owned = name in _FACTORY_OWNED_SKILLS or (pid or "pvs") != "pvs"   # another product's own skills
    if dst.is_file() and not (src.is_file() and owned):
        return ""                     # the repo's own copy wins (e.g. diff-checker)
    if not src.is_file():
        return "" if dst.is_file() else \
            f"skill '{name}' is missing from {dst.parent} and not bundled in {src.parent}"
    shutil.copytree(src.parent, dst.parent, dirs_exist_ok=True)   # SKILL.md + reference/
    excl = Path(repo_path) / ".git" / "info" / "exclude"
    try:
        if excl.parent.is_dir() and "/.claude/" not in (excl.read_text() if excl.exists() else ""):
            with excl.open("a") as f:
                f.write("\n/.claude/\n")
    except OSError:
        pass
    return ""


def _iso_args(P) -> list:
    """Headless audit / finalise sessions run in the developer's checkout: keep the operator's
    personal Claude memory, plugins and hooks out of them (product safety.isolate_agent)."""
    return ["--setting-sources", "project,local"] if P.AGENT_ISOLATE_USER_CONTEXT else []


def _iso_env(P) -> dict | None:
    if not P.AGENT_ISOLATE_USER_CONTEXT:
        return None                     # inherit, exactly as before
    return {**os.environ, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def _bf_cmd() -> str:
    """Shell prefix for the factory's CLIs: `<prefix>.jira_cli get ...` etc."""
    return f"PYTHONPATH={_PROJECTS_DIR} {sys.executable} -m pvs_bug_factory.integrations"


# The skill's own output is the audit record reviewers look for — never let the harness
# instructions crowd it out (5 PRs once got only a brief follow-up and no report).


# The skill's own output is the audit record reviewers look for — never let the harness
# instructions crowd it out (5 PRs once got only a brief follow-up and no report).
_SKILL_OUTPUT_RULE = (
    "FIRST run the skill IN FULL and post BOTH of its standard comments on each PR exactly as the "
    "skill specifies — the '<key> — Diff Checker' hunk-by-hunk report, then the review.md summary. "
    "These are mandatory; do not shorten, merge or skip them. Write review.md to "
    "/tmp/review_<PR number>.md instead of the repo root (never touch the main checkout) and post "
    "it from there. ")


def _observed_case_rule(ticket: str, fix: bool) -> str:
    """The audit's check that the PR clears the failure AS OBSERVED on the environment, not
    only that its code is clean. The diff alone can't tell: the audit needs the evidence
    (PVS-106329's PR passed its audit, yet the logged tenant-4 case still failed)."""
    try:
        md, _meta = _chat.ticket_dossier.build(ticket)
    except Exception as e:  # noqa: BLE001
        logging.getLogger("pvs_bug_factory.webui").warning("audit dossier for %s failed: %s", ticket, e)
        return ""
    path = _LOGS_DIR / f"audit_dossier_{ticket}.md"
    path.write_text(md, encoding="utf-8")
    act = ("If NOT COVERED, treat it as a CODE-LEVEL finding and fix it like the others: make the "
           "code handle the observed case and add a spec that replays the observed values (fails "
           "before, passes after); run it. " if fix else
           "If NOT COVERED, say exactly which observed value still fails and what the code would need. ")
    return (
        f"ALSO run an OBSERVED-FAILURE CHECK. The Bug Factory's record of what actually failed on the "
        f"environment is in {path} (its RCA exit JSON: evidence.log_excerpt / db_findings, the "
        f"why_chain, verification.tests_run, evidence_to_raise; plus the ticket and server errors). "
        f"Take the exact failing values from that evidence (tenant, field labels, config values, data "
        f"shape, the logged message) and trace the PR's code with THEM: after this PR, can the observed "
        f"failure (the logged message / the reported symptom) still happen for those values? Check that "
        f"the PR's tests replay those values rather than a control case (another tenant, tidier data), and "
        f"that the fix does not silently depend on configuration the evidence does not show is set (look "
        f"at evidence_to_raise and preventive_action for such premises). {act}"
        f"Post one more PR comment headed '{ticket} — Observed-failure check' with the verdict COVERED / "
        f"NOT COVERED / CANNOT TELL, the observed values you used, and the code path that decides it. "
        f"QA steps you recommend must reproduce the observed conditions, never a precondition that "
        f"would hide the failure. ")


def _ensure_ng_skills() -> str:
    """Install ng-pr-review and ng-code into the pvs-ng checkout (git-excluded .claude/)."""
    for name in _NG_SKILLS:
        err = _ensure_skill(name, _cfg.PVSNG_PATH)
        if err:
            return err
    return ""


def _write_run_spec(work: str) -> str:
    """The factory's single-spec runner (core/routes.py), kept outside the worktree."""
    from pvs_bug_factory.core import routes as _routes
    path = Path(work) / "run-spec.sh"
    path.write_text(_routes.RUN_SPEC_SH)
    path.chmod(0o755)
    return str(path)


def _ng_spec_how(work: str) -> str:
    """How to run one pvs-ng spec here. release_7.6's wider suite does not type-check (broken specs
    in other files), so plain `ng test --include` fails; run-spec.sh compiles only the one spec."""
    return (f"Run specs from the pvs-ng worktree root: `ln -s {_cfg.PVSNG_PATH}/node_modules node_modules` "
            f"once, then `{work}/run-spec.sh <spec-path> --code-coverage` per spec (it compiles only that "
            "spec, so failures elsewhere in the suite do not block it; it rewrites tsconfig.spec.json and "
            "angular.json, so `git checkout -- tsconfig.spec.json angular.json` after). Coverage is in "
            "coverage/. A spec that already fails on the base branch is reported as pre-existing, not "
            "fixed by you. ")


def _ng_review_rule(ticket: str, wt: str, urls: list, report_dir: str) -> str:
    """Instructions for a pvs-ng PR: the team's Angular review (ng-pr-review) plus everything
    ng-code asks of the author, with EVERY finding and every open review comment fixed."""
    sk = Path(_cfg.PVSNG_PATH) / ".claude" / "skills"
    return (
        f"pvs-ng PR(s) {' '.join(urls)}: do NOT run diff-checker on them. Use the team's Angular skills:\n"
        f"  - Review: {sk}/ng-pr-review/SKILL.md, Mode 1 only (findings for you to fix, never Mode 2's "
        f"timed posting). Read {sk}/ng-pr-review/references/angular-rules.md and project-rules.md first "
        f"(project-rules wins; for pvs-ng apply only the rules it says hold in pvs-ng).\n"
        f"  - Author standards: {sk}/ng-code/SKILL.md and its references/ (angular-writing.md, "
        "html-css-scss.md, js-typescript.md, verify-before-merge.md), steps 3 to 7.\n"
        f"  Wherever these skills say ~/.claude/skills/<name>, read {sk}/<name> instead. Invoke the "
        "skills ng-code's 'Use the right skill for the step' table names, as it says (they are "
        "installed: superpowers:brainstorming, feature-dev:feature-dev, "
        "superpowers:test-driven-development, javascript-typescript:javascript-testing-patterns, "
        "superpowers:systematic-debugging, run, superpowers:verification-before-completion). This run "
        "is headless: when one of them asks the user a question or for approval, answer it yourself "
        "from the ticket, the PR and the code, and record the answer in the PR comment. The base "
        "branch is the PR's base, whatever ng-code says about release_* branches.\n"
        f"  Work in the git worktree {wt} on the PR branch. Then, in order:\n"
        "  a. Review the PR diff with ng-pr-review and list every finding (Critical, Major, Minor, and "
        "Suggestions that change code). Add any ng-code standard the diff breaks (strings from locale "
        "files, data-id / [uid] on interactive elements, SDK before hand-rolled, no invented APIs, "
        "subscription cleanup, comment hygiene, no console.log or commented-out code).\n"
        "  b. Read every existing comment on the PR: `gh api repos/{owner}/{repo}/pulls/<n>/comments`, "
        "`.../pulls/<n>/reviews` and `gh pr view <n> --comments` (reviewers, Codacy, other bots). Each "
        "one that asks for a code change is a finding too.\n"
        "  c. Fix ALL of them in the worktree, within this PR's scope (pre-existing debt the PR does not "
        "touch stays, with the reason). If two findings conflict, follow project-rules.md and say so.\n"
        "  d. Prove it against the ticket (ng-code step 5, verify-before-merge.md): write the numbered "
        "positive and negative scenario list first, give every scenario that can be one a spec, and "
        f"measure coverage of the lines the PR adds or changes (target 90%). " + _ng_spec_how(report_dir)
        + "Remove the symlink, coverage/ and any harness file "
        "(run-spec.sh, .chrome-ns.sh, src/test-global.polyfill.ts, angular.json / tsconfig.spec.json "
        "edits) before committing.\n"
        "  e. Re-run the ng-pr-review review on the new diff and fix what it finds; stop after 3 rounds "
        "or when it finds nothing.\n"
        "  f. Commit with `git commit --no-verify`, message '<KEY>: <short description>', NO "
        "Co-Authored-By or other AI trailer; `git push` (never force-push; on rejection `git pull "
        "--rebase --no-verify` and push again).\n"
        "  g. For each existing review thread you fixed: reply in that thread 'Fixed in <sha>: <what "
        "changed>' and resolve it (GraphQL resolveReviewThread). One you did not fix: reply with the "
        "reason and leave it open.\n"
        f"  h. Post ONE PR comment headed '{ticket} — Angular review (ng-pr-review)': each finding with "
        "severity, file:line and 'fixed in <sha>' or 'not fixed: <reason>'; the scenario list with "
        "PASS / FAIL / NOT RUN and the spec for each; new-code coverage with any uncovered lines named; "
        "the Impact analysis and Direction sections from ng-pr-review. Write it to "
        f"{report_dir}/ng_review_<PR number>.md first and post it from there.\n")


def _ticket_prs(head: str, repos: list | None = None, state: str = "all") -> list:
    """[(repo, url)] of the PRs whose head branch is `head` across the ticket repos."""
    P = _product.view(_product.for_ticket(head.rsplit('/', 1)[-1].split('-snyk')[0]))   # this ticket's product (PV Signal values for PVS keys)
    owner = P.GITHUB_REPO_OWNER
    repos = repos or ([r for r in (P.PVSIGNAL_REPO, P.PVSNG_REPO) if r]
                      + [s["repo"] for s in getattr(P, "PLUGIN_REPOS", [])])
    prs = []
    for rp in repos:
        r = subprocess.run(["gh", "pr", "list", "--repo", f"{owner}/{rp}", "--head",
                            head, "--state", state, "--json", "number,url"],
                           capture_output=True, text=True)
        try:
            for p in json.loads(r.stdout or "[]"):
                prs.append((rp, p["url"]))
        except Exception:  # noqa: BLE001
            pass
    return prs


def _audit(ticket: str, fix: bool = False, branch: str = "", repo: str = "") -> dict:
    """Run the pvsignal `diff-checker` skill on this ticket's PR(s), on demand. pvs-ng PRs get
    the Angular review instead (_ng_audit: ng-pr-review + ng-code), never diff-checker.
    fix=False → audit + post the Diff Checker comment only (no writes to code).
    fix=True  → also remediate the CODE-LEVEL findings: work in an isolated worktree of
                the PR branch, fix, compile-check, commit + push to update the PR.
    Runs from the real pvsignal checkout (the skill is local there, not in worktrees).
    branch/repo: audit the PR whose head is `branch` in `repo` (Snyk runs use
    bug/<KEY>-snyk-<release>, and may live in pvcc-api) instead of bug/<ticket>."""
    P = _product.view(_product.for_ticket(ticket))   # this ticket's product (PV Signal values for PVS keys)
    if not ticket:
        return {"ok": False, "error": "Enter a ticket key."}
    if not _product.features(P.PRODUCT_ID)["audit"]:
        return {"ok": False, "error": f"PR review is not available for {P.PRODUCT_NAME}: its review skills "
                                      "(diff-checker, ng-pr-review) are PV Signal specific."}
    head = branch or f"bug/{ticket}"
    prs = _ticket_prs(head, [repo] if repo else None)
    if not prs:
        return {"ok": False, "error": f"No pull request was found for {ticket}."}
    # pvs-ng PRs get the Angular review (ng-pr-review + ng-code), never diff-checker.
    ng_urls = [u for rp, u in prs if rp == P.PVSNG_REPO]
    prs = [(rp, u) for rp, u in prs if rp != P.PVSNG_REPO]
    ng_res = _ng_audit(ticket, head, ng_urls, fix) if ng_urls else None
    if not prs:
        return ng_res
    res = _diff_check(ticket, head, prs, fix)
    if ng_res:
        res["ng_review"] = ng_res
    return res


def _ng_audit(ticket: str, head: str, urls: list, fix: bool) -> dict:
    """Angular review of a ticket's pvs-ng PR(s), in a worktree of the PR branch.
    fix=True resolves every finding and open review comment and pushes; fix=False only posts."""
    P = _product.view(_product.for_ticket(ticket))   # this ticket's product (PV Signal values for PVS keys)
    err = _ensure_ng_skills()
    if err:
        return {"ok": False, "error": err}
    if not Path(P.PVSNG_PATH, ".git").exists():
        return {"ok": False, "error": f"No local copy of {P.PVSNG_REPO} was found at {P.PVSNG_PATH}."}
    _LOGS_DIR.mkdir(exist_ok=True)
    work = os.path.join(_plat.temp_root(), f"pvsbf_{ticket}_ngreview_{int(time.time())}")
    wt = f"{work}/pvs-ng"
    Path(work).mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "fetch", "origin", head], cwd=P.PVSNG_PATH, capture_output=True)
    w = subprocess.run(["git", "worktree", "add", wt, f"origin/{head}"],
                       cwd=P.PVSNG_PATH, capture_output=True, text=True)
    if w.returncode != 0:
        return {"ok": False, "error": "A working copy could not be created: " + w.stderr.strip()[:200]}
    _write_run_spec(work)
    if fix:
        prompt = (f"Resolve the Angular review of {ticket}'s pvs-ng pull request(s). Headless: nobody "
                  "can answer you, so anything that needs a person is reported, not done.\n"
                  + _ng_review_rule(ticket, wt, urls, work) + _observed_case_rule(ticket, True) +
                  f"Finally `git -C {P.PVSNG_PATH} worktree remove --force {wt}`. Never modify or "
                  "switch branches in the main checkout.")
        mode, tag = "audit-fix", f"ng-review-fix {ticket}"
    else:
        prompt = (f"Review {ticket}'s pvs-ng pull request(s) " + " ".join(urls) + " with "
                  f"{P.PVSNG_PATH}/.claude/skills/ng-pr-review/SKILL.md in Mode 1 (read its "
                  f"references/ first; the worktree {wt} has the PR branch for context). REVIEW ONLY: no "
                  f"edits, commits or pushes. Write the review to {work}/ng_review_<PR number>.md and post "
                  f"it as ONE PR comment headed '{ticket} — Angular review (ng-pr-review)'. "
                  + _observed_case_rule(ticket, False) +
                  f"Finally `git -C {P.PVSNG_PATH} worktree remove --force {wt}`.")
        mode, tag = "audit", f"ng-review {ticket}"
    c = _db()
    rid = c.execute("INSERT INTO runs(created,input,mode,status) VALUES(?,?,?, 'running')",
                    (time.time(), tag, mode)).lastrowid
    c.commit()
    logfile = str(_LOGS_DIR / f"webui_run_{rid}.log")
    lf = open(logfile, "w")
    p = subprocess.Popen(
        [P.CLAUDE_CLI, "-p", prompt, "--model", P.CLAUDE_MODEL,
         "--output-format", "stream-json", "--verbose", "--permission-mode", "bypassPermissions",
         "--add-dir", work, "--add-dir", str(_LOGS_DIR)],
        cwd=P.PVSNG_PATH, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
    c.execute("UPDATE runs SET pid=?, logfile=? WHERE id=?", (p.pid, logfile, rid))
    c.commit(); c.close()
    return {"ok": True, "run": rid, "prs": urls, "mode": mode}


def _diff_check(ticket: str, head: str, prs: list, fix: bool) -> dict:
    """diff-checker audit (+ fix) of the ticket's pvsignal / plugin / Snyk PRs."""
    P = _product.view(_product.for_ticket(ticket))   # this ticket's product (PV Signal values for PVS keys)
    urls = [u for _, u in prs]
    dc_name = P.BACKEND_REVIEW_SKILL or "diff-checker"
    err = _ensure_skill(dc_name, P.PVSIGNAL_PATH, P.PRODUCT_ID)
    if err:
        return {"ok": False, "error": err}

    _LOGS_DIR.mkdir(exist_ok=True)
    add_dirs = ["--add-dir", P.PVSIGNAL_PATH]
    if fix:
        # Fix in the PR's own repo: pvsignal when the ticket has a pvsignal PR, else the
        # (first) plugin / Snyk repo it has one in (pvs-ng PRs go to _ng_audit).
        paths = {P.PVSIGNAL_REPO: P.PVSIGNAL_PATH, P.PVSNG_REPO: P.PVSNG_PATH,
                 **{s["repo"]: s["path"] for s in getattr(P, "PLUGIN_REPOS", [])},
                 **{sp["repo"]: sp["path"] for sp in _snyk.PRODUCTS.values()}}
        fix_repo = next((rp for rp, _ in prs if rp == P.PVSIGNAL_REPO), prs[0][0])
        repo_path = paths.get(fix_repo, "")
        if not Path(repo_path, ".git").exists():
            return {"ok": False, "error": f"Remediation requires a local copy of {fix_repo}; none was found at {repo_path}."}
        branch = head
        wt = os.path.join(_plat.temp_root(), f"pvsbf_fix_{ticket}_{int(time.time())}")
        subprocess.run(["git", "fetch", "origin", branch], cwd=repo_path, capture_output=True)
        w = subprocess.run(["git", "worktree", "add", wt, f"origin/{branch}"],
                           cwd=repo_path, capture_output=True, text=True)
        if w.returncode != 0:
            return {"ok": False, "error": "A working copy could not be created: " + w.stderr.strip()[:200]}
        add_dirs += ["--add-dir", wt]
        prompt = (
            f"Use the {dc_name} skill to audit these pull request(s): " + " ".join(urls) + ". "
            + _SKILL_OUTPUT_RULE + _observed_case_rule(ticket, True) +
            "THEN fix every CODE-LEVEL finding (IGNORE i18n/.properties, CSS, GSP markup, and "
            f"manual-QA-only items) in the git worktree at {wt} (the {fix_repo} PR branch {branch}) — edit "
            f"source files ONLY under {wt}; keep each change minimal, match the surrounding style, "
            "and add NO narrative/explanatory comments. Compile-check what you change where feasible. "
            "NEVER stage or commit build files (build.gradle, settings.gradle, gradle.properties, "
            "gradle/**) or harness helpers (run-spec.sh, .chrome-ns.sh, src/test-global.polyfill.ts): "
            "if the branch does not compile for reasons unrelated to your change (e.g. an "
            "unresolvable dependency), you may adjust build files LOCALLY to compile-check, but "
            "revert them before `git add`, and say in the fixes comment that the branch's build is "
            "broken and why. Before committing, run `git diff --cached --name-only` and unstage any "
            "such file. "
            f"Then, from {wt}: `git add -A`; commit with `git commit --no-verify` and a concise "
            "message (do NOT add any Co-Authored-By trailer — PVS team convention). --no-verify is "
            "required: the repo's xlsx-diff pre-commit hook otherwise stages unrelated "
            "installer-artifacts/*.xlsx.txt files. After committing, run `git show --name-only "
            "--format= HEAD` and, if it lists any file you did not change, restore it with "
            "`git checkout HEAD^ -- <file>` and `git commit --amend --no-edit --no-verify`. "
            "If `git push` is rejected because the branch moved, `git pull --rebase --no-verify` "
            "and push again (NEVER force-push). `git push` to update branch "
            f"{branch}. Post a THIRD PR comment headed 'Diff Checker fixes — <commit sha>' listing "
            "each finding you fixed and any you skipped (with the reason/layer). Finally run "
            f"`git worktree remove --force {wt}`. Do NOT modify or switch branches in the main checkout.")
        mode, tag = "audit-fix", f"audit-fix {ticket}"
    else:
        prompt = (f"Use the {dc_name} skill to audit the following pull request(s): " + " ".join(urls) +
                  ". " + _SKILL_OUTPUT_RULE + _observed_case_rule(ticket, False) + "This is AUDIT ONLY — skip the skill's optional spec-test "
                  "step: do NOT add spec tests, do NOT commit, and do NOT push any code.")
        mode, tag = "audit", f"audit {ticket}"

    c = _db()
    rid = c.execute("INSERT INTO runs(created,input,mode,status) VALUES(?,?,?, 'running')",
                    (time.time(), tag, mode)).lastrowid
    c.commit()
    logfile = str(_LOGS_DIR / f"webui_run_{rid}.log")
    lf = open(logfile, "w")
    p = subprocess.Popen(
        [P.CLAUDE_CLI, "-p", prompt, "--model", P.CLAUDE_MODEL,
         "--output-format", "stream-json", "--verbose",
         "--permission-mode", "bypassPermissions", *add_dirs, *_iso_args(P)],
        cwd=P.PVSIGNAL_PATH, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True, env=_iso_env(P))
    c.execute("UPDATE runs SET pid=?, logfile=? WHERE id=?", (p.pid, logfile, rid))
    c.commit(); c.close()
    return {"ok": True, "run": rid, "prs": urls, "mode": mode}


def _finalise_prompt(ticket: str, work: str, prs: list, outcome: dict, retest_ctx: str = "") -> str:
    P = _product.view(_product.for_ticket(ticket))   # this ticket's product (PV Signal values for PVS keys)
    skill = Path(P.PVSIGNAL_PATH) / ".claude" / "skills" / "pvs-finalise-ticket"
    dc = Path(P.PVSIGNAL_PATH) / ".claude" / "skills" / "diff-checker" / "SKILL.md"
    lock = _LOGS_DIR / "gradle.lock"
    if prs:
        hint = ("Path A is likely: the Bug Factory opened " + " ".join(u for _, u in prs)
                + ". Validate, repair or rewrite it as the skill says.")
    else:
        hint = ("No Bug Factory PR exists. The factory ended at "
                f"{outcome.get('decision', '?')} / verdict {outcome.get('verdict', '?')} "
                f"({'; '.join(map(str, (outcome.get('reasons') or [])[:4]))[:600]}). Triage A/B/C/D "
                "yourself; its RCA is a hint, not the truth.")
    if retest_ctx:
        hint = (
            "The fix FAILED a developer retest on an environment (Test tab):\n" + retest_ctx + "\n"
            "Treat the fix as incomplete or wrong, not the test: read the retest evidence first (its events and "
            "screenshots show exactly what happened), reproduce the failure from it, and find what the fix missed "
            "(a sibling path, another entry point, legacy data on existing environments, configuration, the "
            "observed values). If the evidence shows the test itself was wrong (wrong data, wrong screen, the "
            "fix not deployed), say so in your report and change no code. PR target: if this ticket's PR is still "
            "OPEN, push a follow-up commit to it; if it is MERGED, create branch bug/" + ticket + "_2 from the "
            "latest PR base branch and open a new PR whose description links the original PR and summarises the "
            "retest evidence. In the Jira comment, state what the retest showed and what the follow-up changes. "
            "Open PRs now: " + (" ".join(u for _, u in prs) or "none") + ".")
    ng_urls = [u for rp, u in prs if rp == P.PVSNG_REPO]
    rev = ", ".join(P.PR_REVIEWERS) or "none"
    rev_ng = ", ".join(P.PR_REVIEWERS_PVSNG) or "none"
    return (
        f"Finalise {ticket}. Read and follow {skill}/SKILL.md in single-ticket mode (read its "
        f"reference/ files when it says to). {hint}\n\n"
        "This is a HEADLESS run of the Bug Factory finalise stage. These overrides replace the "
        "matching parts of the skill:\n"
        f"1. Repos: pvsignal at {P.PVSIGNAL_PATH}, pvs-ng at {P.PVSNG_PATH}. Create worktrees only "
        f"under {work} (e.g. {work}/pvsignal, {work}/pvs-ng) and remove them at the end. Never edit, "
        "stash or switch branches in the main checkouts.\n"
        f"2. Gradle (macOS has no flock): `lockf -k {lock} ./gradlew test --offline -x "
        "generateGitProperties --tests '<pkg.Spec.feature*>'`. Run in the foreground.\n"
        "3. pvs-ng specs: " + _ng_spec_how(work) + "Remove the symlink and any harness file (run-spec.sh, .chrome-ns.sh, "
        "src/test-global.polyfill.ts, angular.json / tsconfig.spec.json edits) before committing.\n"
        f"4. Diff-checker, for pvsignal and plugin-repo PRs ONLY (never for {P.PVSNG_REPO}): the "
        f"procedure is {dc}. " + _SKILL_OUTPUT_RULE.replace(
            "/tmp/review_<PR number>.md", f"{work}/review_<PR number>.md") +
        _observed_case_rule(ticket, True) + "\n"
        f"4b. Any {P.PVSNG_REPO} PR (the factory's, or one you open in path B) replaces the skill's "
        "diff-checker steps with this: " + _ng_review_rule(
            ticket, f"{work}/pvs-ng", ng_urls or ["(the pvs-ng PR, once opened)"], work) + "\n"
        "5. Commits: `git commit --no-verify` (the repo's xlsx pre-commit hook stages unrelated files) "
        "with NO Co-Authored-By trailer (PVS team convention; this overrides the skill). Never "
        "force-push a branch that has non-factory commits; if a push is rejected, `git pull --rebase "
        "--no-verify` and push again.\n"
        f"6. PR metadata: labels {', '.join(P.PR_LABELS)} (pvs-ng: {', '.join(P.PR_LABELS_PVSNG)}); "
        f"reviewers pvsignal: {rev}; pvs-ng: {rev_ng}; assignee {P.PR_ASSIGNEE or 'none'}. Take the "
        "PR out of draft only when nothing is flagged for security review and: pvsignal / plugin PR, the "
        "final diff-checker verdict is APPROVE or APPROVE WITH FOLLOW-UPS; pvs-ng PR, no Critical or "
        "Major finding or code-change review comment is left unfixed and no scenario FAILS.\n"
        "7. Nobody can answer you. Anything the skill says needs the user's OK (closing a PR, deleting a "
        "branch, force-pushing non-factory commits, anything production) is NOT done: list it under "
        "blockers. Never transition or reassign the Jira ticket and never add worklogs. Jira tools: "
        "the mcp__jira__* tools (Rovo is not available here, so use plain Markdown comments; name the "
        "person in text when an @mention would be needed).\n"
        f"8. Factory record of this ticket: {_LOGS_DIR}/outcome_{ticket}.json (gate decision and "
        f"reasons), {_LOGS_DIR}/transcript_{ticket}.jsonl (the fixer's session), and the audit "
        "dossier named above.\n"
        "8b. Jira analysis fields: RCA, Corrective Action, Preventive Actions, Impact Analysis, Application "
        "Design Impact, DB Impact and Impact on Legacy Data are NOT written with the skill's Markdown format and "
        "NOT with mcp__jira tools. Write their content as a `jira_fields` JSON object exactly as the Bug "
        f"Factory's fixer contract describes it (read the 'jira_fields' rules in {P.PROMPT_FILE}; "
        "reference tickets PVS-106743 and PVS-105762) to "
        f"{work}/jira_fields.json, then run `PYTHONPATH={os.environ.get('PYTHONPATH') or _PROJECTS_DIR} {sys.executable} -m "
        f"pvs_bug_factory.integrations.jira_fields --ticket {ticket} --file {work}/jira_fields.json`. It lays them "
        "out in the team's format and never overwrites what a person wrote (it reports those as kept_existing; "
        "list them in your report). The other mandatory fields (IRB, Introduced by, Injected Phase, Dev Root "
        "Cause, Earliest Detection) stay as the skill says.\n"
        f"9. When done, write the step 9 report to {_LOGS_DIR}/finalise_{ticket}.md and this JSON to "
        f"{_LOGS_DIR}/finalise_{ticket}.json: "
        '{"ticket","path":"A|B|C|D|invalid","pr_urls":[],"head_sha","tests_fix","tests_control",'
        '"diff_checker_verdict","ng_review":{"findings_fixed":N,"findings_open":N,"threads_resolved":N,'
        '"new_code_coverage":"","scenarios_failed":N},"jira_done":bool,"ready_to_move":bool,"security_review":bool,'
        '"blockers":[],"next_action"}. Then print the report.'
    )


def _finalise_prompt_generic(P, ticket: str, work: str, prs: list, outcome: dict, retest_ctx: str = "") -> str:
    """Finalise prompt for a product with its own finalise skill (PVR: pvr-finalise-ticket): the factory's
    Jira CLI instead of a Jira MCP, a Linux/macOS Gradle lock, the product's PR metadata."""
    from pvs_bug_factory.integrations import github_client as _gh
    skill = Path(P.PVSIGNAL_PATH) / ".claude" / "skills" / P.FINALISE_SKILL
    dc = Path(P.PVSIGNAL_PATH) / ".claude" / "skills" / (P.BACKEND_REVIEW_SKILL or "diff-checker") / "SKILL.md"
    lock = _LOGS_DIR / "gradle.lock"
    if prs:
        hint = ("Path A is likely: the Bug Factory opened " + " ".join(u for _, u in prs)
                + ". Validate, repair or rewrite it as the skill says.")
    else:
        hint = ("No Bug Factory PR exists. The factory ended at "
                f"{outcome.get('decision', '?')} / verdict {outcome.get('verdict', '?')} "
                f"({'; '.join(map(str, (outcome.get('reasons') or [])[:4]))[:600]}). Triage A/B/C/D "
                "yourself; its analysis is a hint, not the truth"
                + (" — it was marked UNCONFIRMED: " + outcome["unconfirmed"] if outcome.get("unconfirmed") else "")
                + ".")
    if retest_ctx:
        hint += "\nThe fix FAILED a developer retest:\n" + retest_ctx
    gradle = "flock" if sys.platform != "darwin" else "lockf -k"
    return (
        f"Finalise {ticket}. Read and follow {skill}/SKILL.md in single-ticket mode (read its "
        f"reference/ files when it says to). {hint}\n\n"
        f"This is a HEADLESS run of the Bug Factory finalise stage for {P.PRODUCT_NAME}. Values for the skill:\n"
        f"1. $PVR = {P.PVSIGNAL_PATH} (the {P.PVSIGNAL_REPO} clone; never edit, stash or switch it). "
        f"$WORK = {work} (create worktrees only here; remove them at the end).\n"
        f"2. $BF X means: `{_bf_cmd()}.X` — e.g. `{_bf_cmd()}.jira_cli get --ticket {ticket}` and "
        f"`{_bf_cmd()}.jira_fields --ticket {ticket} --file {work}/jira_fields.json`. There is no Jira MCP "
        "in this session; use only these commands for Jira.\n"
        f"3. Gradle lock: `{gradle} {lock} ./gradlew test --tests '<fqcn.feature*>' -Duser.timezone=GMT`, "
        "in the foreground.\n"
        f"4. Diff checker: {dc}. " + _SKILL_OUTPUT_RULE.replace(
            "/tmp/review_<PR number>.md", f"{work}/review_<PR number>.md") +
        _observed_case_rule(ticket, True) + "\n"
        f"5. PR metadata: labels {', '.join(P.PR_LABELS) or 'none'}; reviewers "
        f"{', '.join(P.PR_REVIEWERS) or 'none'}; assignee "
        f"{_gh.resolve_assignee(P.PR_ASSIGNEE, P.PVSIGNAL_PATH) or 'none'}.\n"
        "6. Nobody can answer you. Anything the skill says needs the user's OK (closing a PR, deleting a "
        "branch, force-pushing commits you did not make, anything production) is NOT done: list it under "
        "blockers. Never reassign the Jira ticket; never add worklogs. " + _move_rule(P, ticket) + "\n"
        f"7. Factory record: {_LOGS_DIR}/outcome_{ticket}.json and {_LOGS_DIR}/transcript_{ticket}.jsonl.\n"
        f"8. When done, write the step 9 report to {_LOGS_DIR}/finalise_{ticket}.md and this JSON to "
        f"{_LOGS_DIR}/finalise_{ticket}.json: "
        '{"ticket","path":"A|B|C|D|invalid","pr_urls":[],"head_sha","tests_fix","tests_control",'
        '"diff_checker_verdict","audit_checks":{"ai_review":bool,"tests_written":bool,"unit_test_report":bool},'
        '"jira_done":bool,"bug_classification":"","ready_to_move":bool,"moved_to":"","security_review":bool,'
        '"blockers":[],"next_action"}. '
        "Then print the report."
    )


def _move_rule(P, ticket: str) -> str:
    """Item 6's Jira-status rule: the pack's finalise.move_path, or no transition at all."""
    path = list(getattr(P, "FINALISE_MOVE_PATH", None) or [])
    if not path:
        return "Never transition the Jira ticket."
    return (
        f"Bug Classification and status (the ONLY transition allowed): on path A or B, once step 9's gate "
        "passes (root cause proven, new specs fail without the fix, diff-checker APPROVE or APPROVE WITH "
        "FOLLOW-UPS, PR complete and out of draft, Jira comment and fields done, no security/authz/crypto/"
        "PII flag), (a) set Bug Classification `customfield_11786` with `$BF jira_cli set-fields` to the "
        "option that fits the proven root cause — `Product Bug` for a defect in pvreports code; "
        "`Broken Functionality` when a previously working flow regressed; `Performance Issue`; "
        "`Requirement Bug`; `Legacy Bug` (present since before the reported line); exact option names "
        "only — and (b) run `$BF jira_cli transition --ticket "
        f"{ticket} --to-review --pr <the PR URL>`, which moves it to {path[-1]!r} (via "
        f"{' → '.join(path[:-1]) or 'one hop'}). Run it once with --dry-run first. If it refuses or "
        "fails, do not try another way: list the reason under blockers. Never transition on path C, D "
        "or Invalid, or when the gate did not pass (D / Invalid still set Bug Classification per the "
        "skill). Report the classification and the final status (`bug_classification`, `moved_to`).")


def _finalise(ticket: str, retest_ctx: str = "") -> dict:
    """Run the team's pvs-finalise-ticket skill on one ticket, headless, from the pvsignal
    checkout. Returns {ok, run, proc} or {ok: False, error}."""
    P = _product.view(_product.for_ticket(ticket))   # this ticket's product (PV Signal values for PVS keys)
    if not P.FINALISE_SKILL:
        return {"ok": False, "error": f"Finalization is not yet available for {P.PRODUCT_NAME}."}
    if not _TICKET_RE.match(ticket or ""):
        return {"ok": False, "error": "Enter a ticket key."}
    if not P.OPEN_PRS:
        return {"ok": False, "error": f"Finalise creates and pushes PRs; it is off while {P.PRODUCT_NAME} runs "
                                      "with safety.open_prs: false (analysis comment only)."}
    for name in (P.FINALISE_SKILL, P.BACKEND_REVIEW_SKILL or "diff-checker"):
        err = _ensure_skill(name, P.PVSIGNAL_PATH, P.PRODUCT_ID)
        if err:
            return {"ok": False, "error": err}
    err = _ensure_ng_skills()
    if err:
        return {"ok": False, "error": err}
    busy = _ticket_busy(ticket)
    if busy:
        return {"ok": False, "error": busy}
    prs = _ticket_prs(f"bug/{ticket}", state="open")
    try:
        outcome = json.loads((_LOGS_DIR / f"outcome_{ticket}.json").read_text())
    except (OSError, ValueError):
        outcome = {}
    # /tmp/pvsbf_<KEY>_* so the kill switch scrubs it with the ticket's other worktrees.
    work = os.path.join(_plat.temp_root(), f"pvsbf_{ticket}_finalise_{int(time.time())}")
    Path(work).mkdir(parents=True, exist_ok=True)
    _write_run_spec(work)
    prompt = (_finalise_prompt(ticket, work, prs, outcome, retest_ctx) if P.IS_PVS
              else _finalise_prompt_generic(P, ticket, work, prs, outcome, retest_ctx))
    c = _db()
    rid = c.execute("INSERT INTO runs(created,input,mode,status) VALUES(?,?,?, 'running')",
                    (time.time(), f"{'fix-retest' if retest_ctx else 'finalise'} {ticket}", "finalise")).lastrowid
    c.commit()
    logfile = str(_LOGS_DIR / f"webui_run_{rid}.log")
    lf = open(logfile, "w")
    add = ["--add-dir", work, "--add-dir", str(_LOGS_DIR)]
    if Path(P.PVSNG_PATH).is_dir():
        add += ["--add-dir", P.PVSNG_PATH]
    p = subprocess.Popen(
        [P.CLAUDE_CLI, "-p", prompt, "--model", P.CLAUDE_MODEL,
         "--output-format", "stream-json", "--verbose",
         "--permission-mode", "bypassPermissions", *add, *_iso_args(P)],
        cwd=P.PVSIGNAL_PATH, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True, env=_iso_env(P))
    c.execute("UPDATE runs SET pid=?, logfile=? WHERE id=?", (p.pid, logfile, rid))
    c.commit(); c.close()
    return {"ok": True, "run": rid, "proc": p, "prs": [u for _, u in prs], "mode": "finalise"}


# The server's shared state and helpers. Imported LAST so this module loads in either order
# (the server imports this module at its own end); the names are used only when functions run.
from pvs_bug_factory.webui.server import (  # noqa: E402
    _LOGS_DIR,
    _PRODUCTS_DIR,
    _PROJECTS_DIR,
    _TICKET_RE,
    _db,
    _ticket_busy,
)
