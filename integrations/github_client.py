"""
GitHub client — open a PR from a prepared worktree (live mode only).

Called by routes.py when the gates return OPEN_PR and the run is live. Uses the
`gh` CLI (already authenticated on the machine), same as the rest of the toolage.
Never invoked in dry-run — the caller guards on that.
"""

from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

from pvs_bug_factory import config

logger = logging.getLogger("pvs_bug_factory.github")


def _run(args: list, cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def _name_list(args: list, cwd: str) -> set:
    return {p for p in _run(args, cwd=cwd).stdout.splitlines() if p.strip()}


def _drop_hook_added_files(worktree_dir: str, ticket_key: str, intended: set) -> bool:
    """Take out of HEAD any file a commit hook added that the agent did not change.

    The repo's own git hooks run on our commit and can stage more files. For example,
    pvsignal's xlsx-diff pre-commit hook rewrites every installer-artifacts/*.xlsx.txt
    copy whenever the base branch has stale copies, which put unrelated config files
    into PVS-107022/107037. A hook-made copy of a file the agent DID change
    (X.xlsx -> X.xlsx.txt) is kept. Every other extra file is reset to the parent and
    the commit is amended with --no-verify, so the hook cannot add it back.
    Returns False if the clean-up failed (the caller must not push)."""
    committed = _name_list(["git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"],
                           worktree_dir)
    extra = sorted(p for p in committed - intended
                   if not (p.endswith(".txt") and p[:-len(".txt")] in intended))
    if not extra:
        return True
    logger.warning("[%s] commit hook added files the agent did not change; removing: %s",
                   ticket_key, ", ".join(extra))
    for path in extra:
        in_parent = _run(["git", "cat-file", "-e", f"HEAD^:{path}"], cwd=worktree_dir).returncode == 0
        args = (["git", "checkout", "HEAD^", "--", path] if in_parent
                else ["git", "rm", "-q", "--cached", "--", path])
        r = _run(args, cwd=worktree_dir)
        if r.returncode != 0:
            logger.error("[%s] could not reset %s: %s", ticket_key, path, r.stderr.strip()[:200])
            return False
    r = _run(["git", "commit", "-q", "--amend", "--no-edit", "--no-verify"], cwd=worktree_dir)
    if r.returncode != 0:
        logger.error("[%s] amend after hook clean-up failed: %s", ticket_key, r.stderr.strip()[:200])
        return False
    left = _name_list(["git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"],
                      worktree_dir) - intended
    if any(not (p.endswith(".txt") and p[:-len(".txt")] in intended) for p in left):
        logger.error("[%s] commit still has files the agent did not change: %s", ticket_key, sorted(left))
        return False
    return True


def find_related_prs(ticket_key: str, max_prs: int = 6) -> list:
    """Find PRs across both repos referencing the ticket (ANY state) with their
    reviewer feedback + files changed — so the agent can learn from prior attempts,
    especially a rejected/closed one. Returns a list of dicts."""
    cwd = config.PVSIGNAL_PATH
    candidates = []
    for repo in [r for r in (config.PVSIGNAL_REPO, config.PVSNG_REPO) if r]:
        r = _run(["gh", "pr", "list", "--repo", f"{config.GITHUB_REPO_OWNER}/{repo}",
                  "--search", ticket_key, "--state", "all", "--limit", "10",
                  "--json", "number,title,state,url,mergedAt"], cwd=cwd)
        if r.returncode != 0:
            continue
        try:
            for pr in json.loads(r.stdout or "[]"):
                candidates.append((repo, pr))
        except json.JSONDecodeError:
            pass

    out = []
    for idx, (repo, pr) in enumerate(candidates[:max_prs]):
        n = pr["number"]
        v = _run(["gh", "pr", "view", str(n), "--repo", f"{config.GITHUB_REPO_OWNER}/{repo}",
                  "--json", "state,mergedAt,reviews,comments,files"], cwd=cwd)
        detail = {}
        if v.returncode == 0:
            try:
                detail = json.loads(v.stdout or "{}")
            except json.JSONDecodeError:
                detail = {}
        feedback = []
        for rv in (detail.get("reviews") or []):
            body = (rv.get("body") or "").strip()
            if body or rv.get("state") == "CHANGES_REQUESTED":
                who = (rv.get("author") or {}).get("login", "")
                feedback.append(f"[review {rv.get('state')}] {who}: {body[:500]}")
        for cm in (detail.get("comments") or []):
            body = (cm.get("body") or "").strip()
            if body and "AI Bug Factory" not in body:   # skip our own bot notes
                feedback.append(f"[comment] {(cm.get('author') or {}).get('login','')}: {body[:500]}")
        merged = bool(detail.get("mergedAt") or pr.get("mergedAt"))
        # The prior fix's ACTUAL diff — so a re-attempt can see WHAT was changed and
        # improve on it, not just that some files were touched. Capped to keep context
        # bounded; only the first few PRs carry a diff (most tickets have 1-2).
        diff = ""
        if idx < 3:
            dr = _run(["gh", "pr", "diff", str(n), "--repo",
                       f"{config.GITHUB_REPO_OWNER}/{repo}"], cwd=cwd)
            if dr.returncode == 0:
                diff = (dr.stdout or "")[:6000]
        out.append({
            "repo": repo, "number": n, "url": pr.get("url"), "title": pr.get("title"),
            "state": "MERGED" if merged else (detail.get("state") or pr.get("state")),
            "merged": merged,
            "files": [fl.get("path") for fl in (detail.get("files") or [])][:25],
            "feedback": feedback[:8],
            "diff": diff,
        })
    return out


def post_pr_comment(pr_url: str, body: str, cwd: str | None = None) -> bool:
    """Post a comment on an existing PR. `gh pr comment <url>` infers the repo from
    the URL. Returns True on success. Live-mode only (caller guards)."""
    r = _run(["gh", "pr", "comment", pr_url, "--body", body], cwd or config.PVSIGNAL_PATH)
    if r.returncode != 0:
        logger.error("PR comment failed on %s: %s", pr_url, r.stderr.strip()[:200])
        return False
    logger.info("posted origin/STR comment on %s", pr_url)
    return True


def pr_info(pr_url: str) -> dict:
    """Title, state, base/head branch and comments of one PR ({} if gh fails)."""
    r = _run(["gh", "pr", "view", pr_url, "--json",
              "number,title,state,baseRefName,headRefName,headRefOid,url,comments"], config.PVSIGNAL_PATH)
    if r.returncode != 0:
        logger.warning("gh pr view %s failed: %s", pr_url, r.stderr.strip()[:200])
        return {}
    try:
        return json.loads(r.stdout or "{}")
    except ValueError:
        return {}


def pr_diff(pr_url: str) -> str:
    """Unified diff of one PR ("" if gh fails)."""
    r = _run(["gh", "pr", "diff", pr_url], config.PVSIGNAL_PATH)
    return r.stdout if r.returncode == 0 else ""


def _cell(x) -> str:
    return str(x if x is not None else "").replace("|", "\\|").replace("\n", " ").strip()


def _impact_section(exit_json: dict) -> str:
    """Impact on existing functionality and sibling paths, from the exit payload."""
    out = ""
    rows = [r for r in (exit_json.get("impact") or []) if isinstance(r, dict)]
    if rows:
        out += ("### Impact on existing functionality\n| Area / caller | Before | After | Intended? | Risk |\n"
                "|---|---|---|---|---|\n" +
                "".join(f"| {_cell(r.get('area'))} | {_cell(r.get('before'))} | {_cell(r.get('after'))} | "
                        f"{'yes' if r.get('intended', True) else '**NO**'} | {_cell(r.get('risk'))} |\n"
                        for r in rows[:30]) + "\n")
    sib = [r for r in (exit_json.get("sibling_paths") or []) if isinstance(r, dict)]
    if sib:
        out += ("### Sibling paths\n| Path | Status | Note |\n|---|---|---|\n" +
                "".join(f"| {_cell(r.get('path'))} | {_cell(r.get('status'))} | {_cell(r.get('note'))} |\n"
                        for r in sib[:30]) + "\n")
    return out


def _repo_template(worktree_dir: str) -> str:
    """The repo's own PR checklist (.github/PULL_REQUEST_TEMPLATE.md), appended verbatim to the PR body
    of products other than PV Signal (PV Signal's body is unchanged)."""
    if getattr(config, "PRODUCT_ID", "pvs") == "pvs":
        return ""
    pack = getattr(config, "PR_CHECKLIST_FILE", "")          # the product's own checklist wins (PVCM)
    if pack and Path(pack).is_file():
        return "\n\n" + Path(pack).read_text(encoding="utf-8")
    for name in (".github/PULL_REQUEST_TEMPLATE.md", ".github/pull_request_template.md"):
        f = Path(worktree_dir) / name
        if f.is_file():
            return "\n\n" + f.read_text(encoding="utf-8")
    return ""


def _pr_body(exit_json: dict, draft_reason: str = "", base_line: str = "") -> str:
    """Honest PR body from the agent's exit payload — includes the verification
    status verbatim, never a checklist claiming work that wasn't done."""
    rc = exit_json.get("root_cause", {}) or {}
    fix = exit_json.get("fix", {}) or {}
    v = exit_json.get("verification", {}) or {}
    why = "\n".join(f"{i}. {w}" for i, w in enumerate(rc.get("why_chain", []) or [], 1))
    from pvs_bug_factory.core.gates import preexisting_only, targeted_only
    tgt_applies, tgt_ok, _ = targeted_only(v)
    pre_ok, pre_ignored, _, _ = preexisting_only(v)
    pre_ok = (pre_ok and not tgt_applies and config.IGNORE_PREEXISTING_TEST_FAILURES
              and not v.get("tests_pass"))
    tests_ok = tgt_ok if tgt_applies else (bool(v.get("tests_pass")) or pre_ok)
    verified = bool(v.get("re_reproduced_gone")) and bool(v.get("compile_pass")) and tests_ok
    vstatus = ("Verified: reproduction gone + compile + tests pass."
               if verified else
               "⚠️ NOT fully verified by the agent — see notes. Requires QA/CI before merge.")
    if tgt_applies and tgt_ok:
        ran = v.get("tests_run") or []
        vstatus += ("\n\nTests: targeted run of this fix's own test(s) only — the rest of the "
                    "spec was not run here; CI covers wider regressions:\n" +
                    "\n".join(f"- `{t}`" for t in ran[:25]) +
                    (f"\n- …and {len(ran) - 25} more" if len(ran) > 25 else ""))
    if pre_ok:
        vstatus += ("\n\nTests: no new failures. These fail identically **without** this fix "
                    "(pre-existing, not caused by it):\n" +
                    "\n".join(f"- `{t}`" for t in pre_ignored[:25]) +
                    (f"\n- …and {len(pre_ignored) - 25} more" if len(pre_ignored) > 25 else ""))
    ctrl = v.get("control_failures") or []
    if v.get("control_run"):
        vstatus += (f"\n\nControl run (production change reverted, tests kept): "
                    f"{len(ctrl)} of {len(v.get('new_tests') or [])} new test(s) fail without the fix.")
    else:
        vstatus += "\n\nControl run: not done — nothing shows the new tests fail without the fix."
    if v.get("regression_specs"):
        rf = v.get("regression_failures") or []
        vstatus += ("\n\nExisting specs of the changed classes run with the fix: "
                    + ", ".join(f"`{t}`" for t in v["regression_specs"][:10])
                    + (f" — failing: {', '.join(f'`{t}`' for t in rf[:10])}" if rf else " — no failures"))
    banner = ""
    if exit_json.get("flag_for_human_review"):
        banner = ("> 🚨 **FLAGGED FOR HUMAN REVIEW — sensitive area.** Auto-flagged as touching "
                  "access / authorization / PII, or *what safety data is shown*. Opened as a "
                  "**DRAFT**: requires a careful security & functional review before it is marked "
                  "ready and merged.\n\n")
    elif draft_reason == "migration":
        banner = ("> 🗄️ **DB MIGRATION — DRAFT, needs human application.** This change is a "
                  "Liquibase/SQL migration only (no compiled source), so it has no unit-test "
                  "seam and could not be test-proven headlessly — it compiles clean. Before "
                  "marking ready/merging: **apply the migration on the target env and verify the "
                  "reported scenario is fixed.**\n\n")
    elif draft_reason == "forced":
        banner = ("> ⚠️ **FORCE-OPENED DRAFT — below the accuracy gate.** This fix did NOT clear "
                  "the automated gate (low confidence and/or not verified — it may not compile). "
                  "Opened on request as a starting point for a human — **review carefully, finish, "
                  "and verify before marking ready.**\n\n")
    elif draft_reason == "jar_plugin":
        be = config.BACKEND_KEY
        banner = ("> 📦 **DRAFT — plugin consumed as a JAR, headless verification skipped.** This fix is "
                  f"in a plugin repo (e.g. audit-logging) that {be} builds against as a *published "
                  f"JAR*, so it could not be compiled/tested against {be} in the harness. The fix is "
                  "on the observed failing path. Before marking ready/merging: **build & publish the "
                  f"plugin, point {be} at it, and verify the reported scenario.**\n\n")
    elif draft_reason == "no_test_seam":
        banner = ("> 🖥️ **DRAFT — front-end change, proven in a browser, not by a unit test.** Every "
                  f"changed file is a JS/GSP/Handlebars/CSS asset, and {config.BACKEND_KEY} has no JS unit-test "
                  "seam (no `package.json`/karma), so a spec could not be added without introducing "
                  "new dependencies. The fix compiles and the reported failure no longer reproduces "
                  "when the real shipped assets are driven headlessly. Before marking ready/merging: "
                  "**verify the scenario by hand in a real browser.**\n\n")
    elif draft_reason == "tenant_test":
        banner = ("> 🏢 **DRAFT — tenant handling changed without a tenant-scoped test.** This fix "
                  "touches multi-tenant code (tenant context, tenant ids, RLS or multi-tenant caches), "
                  "but no new test runs under a non-default tenant, so it is not proven for tenant "
                  "users. Before marking ready: **add a spec that runs as a real tenant (e.g. 3L) and "
                  "asserts that tenant**, and QA as a tenant user.\n\n")
    elif draft_reason == "test_infra":
        banner = ("> 🧪 **DRAFT — test suite blocked by a pre-existing break.** The fix compiles "
                  "and the failure no longer re-reproduces (verified), but its spec could not run "
                  "because the spec file is broken at HEAD by unrelated code. Before marking "
                  "ready/merging: **repair that pre-existing break and run the added spec.**\n\n")
    elif draft_reason == "code_proof":
        banner = ("> 🔬 **DRAFT — proven in code, not on the environment.** The failing path could not be "
                  "confirmed on an environment (or confidence was below the bar), but the fix compiles, its "
                  "tests pass, and they fail with the production change reverted. The finalise stage "
                  "re-checks the reported flow before this is marked ready.\n\n")
    elif draft_reason == "weak_tests":
        banner = ("> 🧪 **DRAFT — the tests do not yet prove the fix.** Either no revert-and-rerun control "
                  "was done, some new tests also pass without the fix, or an existing spec of a changed "
                  "class fails with it. Before marking ready: **strengthen the tests so they fail without "
                  "the fix, and clear the regression.**\n\n")
    elif draft_reason == "partial_fix":
        rest = [r for r in (exit_json.get("reported_symptoms") or [])
                if isinstance(r, dict) and not r.get("fixed_by_this_change")]
        banner = ("> 🧩 **DRAFT — this PR does not resolve everything the ticket reports.** It fixes a "
                  "real defect, but these reported symptoms have another cause or none was "
                  "established:\n" +
                  "".join(f"> - **{r.get('symptom', '').strip()}** — {r.get('cause')}"
                          + (f": {r['action_needed'].strip()}" if r.get("action_needed") else "") + "\n"
                          for r in rest) +
                  "> Before marking ready: **make sure the ticket's RCA names the real cause of these**, "
                  "so this merge is not taken as the ticket's fix.\n\n")
    return (
        banner +
        f"### Description\n{fix.get('corrective_action', '')}\n\n"
        f"### Root Cause\n{why}\n\nOrigin: `{rc.get('origin_location', '')}`\n\n"
        f"### Verification\n{vstatus}\n\n> {v.get('notes', '')}\n\n"
        + _impact_section(exit_json) +
        f"### Preventive\n{fix.get('preventive_action', '')}\n\n"
        + (f"### Base branch\n{base_line}\n\n" if base_line else "") +
        f"---\n🤖 Raised by Bug Factory. **Requires human review + QA before merge.**"
    )


def open_pr(worktree_dir: str, repo: str, ticket_key: str, exit_json: dict,
            base_branch: str, draft: bool = False, draft_reason: str = "",
            base_note: str = "") -> str | None:
    """Branch, commit, push, and open a PR from `worktree_dir`. Returns the PR URL
    or None on failure. MUST only be called in live mode (caller guards).

    draft: open the PR as a DRAFT. draft_reason ("migration" | "test_infra") selects
    the explanatory banner; a sensitive flag also forces draft (sensitive banner).
    base_note: why this base was chosen (e.g. "fix version 7.6"), shown in the body."""
    is_draft = bool(draft or exit_json.get("flag_for_human_review"))
    # The sensitive flag owns the banner; otherwise the gate's draft_reason does.
    body_reason = "" if exit_json.get("flag_for_human_review") else draft_reason
    branch = f"bug/{ticket_key}"
    summary = (exit_json.get("fix", {}) or {}).get("corrective_action", "")[:70].replace("\n", " ")
    title = f"{ticket_key}: {summary}" if summary else ticket_key

    remote = f"{config.GITHUB_REPO_OWNER}/{repo}"
    branch_exists = bool(_run(["git", "ls-remote", "--heads", "origin", branch],
                              cwd=worktree_dir).stdout.strip())

    # Commit the change onto the branch. -B creates it at HEAD in the fresh worktree.
    # No Co-Authored-By trailer — PVS/PVCM team convention (reviewers reject it).
    for args, label in [(["git", "checkout", "-B", branch], "branch"),
                        (["git", "add", "-A"], "stage")]:
        r = _run(args, cwd=worktree_dir)
        if r.returncode != 0:
            logger.error("[%s] git %s failed: %s", ticket_key, label, r.stderr.strip()[:200])
            return None
    # The files the agent changed, captured BEFORE commit hooks run.
    intended = _name_list(["git", "diff", "--cached", "--name-only"], worktree_dir)
    r = _run(["git", "commit", "-m", f"{ticket_key}: {summary}"], cwd=worktree_dir)
    if r.returncode != 0:
        logger.error("[%s] git commit failed: %s", ticket_key, r.stderr.strip()[:200])
        return None
    if not _drop_hook_added_files(worktree_dir, ticket_key, intended):
        return None

    # Push HEAD by explicit refspec rather than by the bare branch name. On a
    # case-insensitive filesystem (macOS/APFS) `refs/heads/bug/` and an existing
    # `refs/heads/BUG/` are the SAME directory, so `checkout -B bug/<key>` stores
    # the ref under whichever case the directory already had. Git then cannot
    # resolve the literal name we asked for and any push naming it dies with
    # "fatal: bug/<key> cannot be resolved to branch". HEAD:<full dest ref> needs
    # no local-name lookup, so it is correct on both macOS and Linux and always
    # creates the remote branch with the exact case we intend.
    refspec = f"HEAD:refs/heads/{branch}"

    if branch_exists:
        # Resume/update: force-update the existing branch; reuse its open PR if any.
        _run(["git", "fetch", "origin", branch], cwd=worktree_dir)
        push = _run(["git", "push", "--force-with-lease", "origin", refspec], cwd=worktree_dir)
        if push.returncode != 0:
            push = _run(["git", "push", "--force", "origin", refspec], cwd=worktree_dir)
        if push.returncode != 0:
            logger.error("[%s] force-update push failed: %s", ticket_key, push.stderr.strip()[:200])
            return None
        pl = _run(["gh", "pr", "list", "--repo", remote, "--head", branch, "--state", "open",
                   "--json", "url,baseRefName"], cwd=worktree_dir)
        try:
            existing = json.loads(pl.stdout or "[]")
        except json.JSONDecodeError:
            existing = []
        if existing:
            url = existing[0]["url"]
            old_base = existing[0].get("baseRefName")
            if old_base and old_base != base_branch:
                # The branch was just rebuilt on base_branch: a PR still aimed at the old
                # base would show every difference between the two release lines.
                ed = _run(["gh", "pr", "edit", url, "--base", base_branch], cwd=worktree_dir)
                if ed.returncode == 0:
                    logger.warning("[%s] retargeted %s from %s to %s", ticket_key, url, old_base, base_branch)
                else:
                    logger.error("[%s] could not retarget %s from %s to %s: %s", ticket_key, url,
                                 old_base, base_branch, ed.stderr.strip()[:200])
            logger.info("[%s] updated existing PR: %s", ticket_key, url)
            return url
        # branch existed but no open PR → fall through and create one
    else:
        push = _run(["git", "push", "origin", refspec], cwd=worktree_dir)
        if push.returncode != 0:
            logger.error("[%s] push failed: %s", ticket_key, push.stderr.strip()[:200])
            return None

    pr_cmd = ["gh", "pr", "create", "--repo", remote, "--base", base_branch, "--head", branch,
              "--title", title, "--body", _pr_body(exit_json, draft_reason=body_reason,
                                                     base_line=f"`{base_branch}` — {base_note}" if base_note else "")
              + _repo_template(worktree_dir)]
    if is_draft:     # sensitive area OR migration-only → open as a draft
        pr_cmd.append("--draft")
    pr = _run(pr_cmd, cwd=worktree_dir)
    if pr.returncode != 0:
        logger.error("[%s] gh pr create failed: %s", ticket_key, pr.stderr.strip()[:200])
        return None
    url = (pr.stdout or "").strip().splitlines()[-1] if pr.stdout.strip() else None
    logger.info("[%s] PR opened: %s", ticket_key, url)
    if url:
        tag_pr(url, repo, cwd=worktree_dir)
    return url


_ME: dict = {}


def resolve_assignee(value: str, cwd: str | None = None) -> str:
    """PR_ASSIGNEE as a GitHub login. "@me" / "currentUser" = the account `gh` is logged in
    as on this machine (whoever runs the UI raises the PR and owns it)."""
    v = (value or "").strip()
    if v.lower() not in ("@me", "currentuser", "currentuser()"):
        return v
    if "login" not in _ME:
        r = _run(["gh", "api", "user", "--jq", ".login"], cwd=cwd or ".")
        _ME["login"] = (r.stdout or "").strip() if r.returncode == 0 else ""
        if not _ME["login"]:
            logger.warning("could not resolve @me assignee: %s", (r.stderr or "").strip()[:200])
    return _ME["login"]


def tag_pr(pr_url: str, repo: str, cwd: str | None = None) -> None:
    """Labels and assignee the team expects on every bug PR (config PR_LABELS*, PR_ASSIGNEE).
    Reviewers are requested by the finalise stage, once the PR is ready. Never fails the PR."""
    n = pr_url.rstrip("/").rsplit("/", 1)[-1]
    if not n.isdigit():
        return
    api = f"repos/{config.GITHUB_REPO_OWNER}/{repo}/issues/{n}"
    labels = config.PR_LABELS_PVSNG if repo == config.PVSNG_REPO else config.PR_LABELS
    args = []
    for lb in labels:
        args += ["-f", f"labels[]={lb.strip()}"]
    if args:
        r = _run(["gh", "api", "-X", "POST", f"{api}/labels", *args], cwd=cwd or ".")
        if r.returncode != 0:
            logger.warning("labels on %s failed: %s", pr_url, r.stderr.strip()[:200])
    assignee = resolve_assignee(config.PR_ASSIGNEE, cwd)
    if assignee:
        r = _run(["gh", "api", "-X", "POST", f"{api}/assignees", "-f",
                  f"assignees[]={assignee}"], cwd=cwd or ".")
        if r.returncode != 0:
            logger.warning("assignee on %s failed: %s", pr_url, r.stderr.strip()[:200])
