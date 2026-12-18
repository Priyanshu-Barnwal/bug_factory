"""
Per-ticket orchestration: isolate → run the coherent agent → gate.

Isolation is non-negotiable: the user's real pvsignal/pvs-ng working copies carry
uncommitted work, so the autonomous agent runs against throwaway **git worktrees**
checked out from `origin/<base>` — never the live tree. Route A (env-grounded) vs
Route B (code-only) is a property of the SAME agent run: if env tools are wired the
agent prefers A and falls back to B itself. This module decides workspace, runs the
agent, captures the diff, and hands the exit JSON to the gates.
"""

from __future__ import annotations

import logging
import shutil
import os
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from pvs_bug_factory import config
from pvs_bug_factory.core import agent_runner, gates

logger = logging.getLogger("pvs_bug_factory.routes")


@dataclass
class TicketOutcome:
    ticket: str
    decision: str = "RCA_ONLY"          # OPEN_PR | RCA_ONLY | FAILED
    verdict: str = ""
    confidence: float = 0.0
    reasons: list = field(default_factory=list)
    diff: str = ""                       # captured from the worktrees (dry-run visibility)
    pr_urls: list = field(default_factory=list)   # populated only in live OPEN_PR
    draft: bool = False                  # any PR it opened is a DRAFT
    exit_json: dict | None = None
    raw_text: str = ""
    usage: dict = field(default_factory=dict)
    error: str | None = None
    kb_note: str | None = None            # learned-KB outcome (id / would:/dup:), if any
    unaddressed_claims: list = field(default_factory=list)   # human comments the RCA skipped
    unconfirmed: str = ""                 # why the analysis is only a hypothesis (gates.unconfirmed_reason)


# Isolated single-spec runner dropped into the pvs-ng worktree (extra args, e.g.
# --code-coverage, go to ng test; Chrome found on macOS or Linux). The wider ng-test
# suite does NOT compile on release_7.1.3 (a committed merge-conflict marker in
# signal.component.spec.ts + other broken specs), so a frontend fix verifies only
# its OWN changed spec — compiling just that file with node types, a `global`
# polyfill (sockjs), and headless Chrome with --no-sandbox.
RUN_SPEC_SH = r"""#!/bin/bash
set -e
SPEC="$1"
[ -z "$SPEC" ] && { echo "usage: ./run-spec.sh <spec-path>"; exit 2; }
echo "(window as any).global = window;" > src/test-global.polyfill.ts
python3 - "$SPEC" <<'PY'
import json, re, sys
spec = sys.argv[1]
raw = re.sub(r'/\*.*?\*/', '', open("tsconfig.spec.json").read(), flags=re.S)
d = json.loads(raw)
d.setdefault("compilerOptions", {})["types"] = ["jasmine", "@angular/localize", "node"]
d["include"] = [spec, "src/test-global.polyfill.ts", "src/**/*.d.ts"]
json.dump(d, open("tsconfig.spec.json", "w"), indent=2)
aj = json.load(open("angular.json"))
opts = list(aj["projects"].values())[0]["architect"]["test"]["options"]
if "src/test-global.polyfill.ts" not in opts.get("polyfills", []):
    opts["polyfills"] = ["src/test-global.polyfill.ts"] + opts.get("polyfills", [])
json.dump(aj, open("angular.json", "w"), indent=2)
PY
cat > .chrome-ns.sh <<'SH'
#!/bin/bash
for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" /usr/bin/google-chrome-stable \
         /usr/bin/google-chrome; do [ -x "$c" ] && exec "$c" --no-sandbox --disable-gpu \
         --disable-dev-shm-usage --headless=new "$@"; done
echo "no Chrome found" >&2; exit 1
SH
chmod +x .chrome-ns.sh
shift
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*)   # Windows (Git Bash): Karma cannot launch a .sh wrapper
  for c in "/c/Program Files/Google/Chrome/Application/chrome.exe" \
           "/c/Program Files (x86)/Google/Chrome/Application/chrome.exe" \
           "$(cygpath -u "${LOCALAPPDATA:-C:/}" 2>/dev/null)/Google/Chrome/Application/chrome.exe"; do
    [ -f "$c" ] && { export CHROME_BIN="$(cygpath -w "$c")"; break; }; done
  exec node_modules/.bin/ng test --browsers=ChromeHeadless --include="$SPEC" --watch=false --progress=false "$@" ;;
esac
CHROME_BIN="$PWD/.chrome-ns.sh" node_modules/.bin/ng test --browsers=ChromeHeadless \
  --include="$SPEC" --watch=false --progress=false "$@"
"""


def _prep_frontend_verification(pvsng_wt: str) -> None:
    """Enable single-spec verification in a pvs-ng worktree: symlink the canonical
    node_modules (installed once in the real checkout) and drop run-spec.sh."""
    nm = Path(config.PVSNG_PATH) / "node_modules"
    dest = Path(pvsng_wt) / "node_modules"
    if nm.is_dir() and not dest.exists():
        try:
            dest.symlink_to(nm, target_is_directory=True)
        except OSError as e:
            if os.name == "nt":   # symlinks need Developer Mode on Windows; a junction does not
                r = subprocess.run(["cmd", "/c", "mklink", "/J", str(dest), str(nm)], capture_output=True, text=True)
                if r.returncode != 0:
                    logger.warning("could not link node_modules into worktree: %s", (r.stderr or r.stdout).strip())
            else:
                logger.warning("could not symlink node_modules into worktree: %s", e)
    runner = Path(pvsng_wt) / "run-spec.sh"
    runner.write_text(RUN_SPEC_SH, encoding="utf-8")
    runner.chmod(0o755)


def _git(args: list, cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def _add_worktree(repo_path: str, base_branch: str, dest: str) -> bool:
    """Check out origin/<base> into a detached worktree at `dest`. Fetch first —
    local branches drift (a known-polluted local branch would poison the base)."""
    fetch = _git(["fetch", "origin", base_branch], cwd=repo_path)
    if fetch.returncode != 0:
        logger.warning("fetch origin/%s failed in %s: %s", base_branch, repo_path,
                       fetch.stderr.strip()[:200])
    wt = _git(["worktree", "add", "--detach", dest, f"origin/{base_branch}"], cwd=repo_path)
    if wt.returncode != 0:
        logger.error("worktree add failed for %s: %s", repo_path, wt.stderr.strip()[:200])
        return False
    return True


def _remove_worktree(repo_path: str, dest: str) -> None:
    _git(["worktree", "remove", "--force", dest], cwd=repo_path)
    shutil.rmtree(dest, ignore_errors=True)


def _capture_diff(dest: str) -> str:
    d = _git(["diff"], cwd=dest)
    return d.stdout or ""


# Files the harness itself drops into the pvs-ng worktree for single-spec
# verification — never part of the agent's fix, so they must not count as "changed".
_HARNESS_ARTIFACTS = {"run-spec.sh", ".chrome-ns.sh", "src/test-global.polyfill.ts"}


def _changed_files(dest: str) -> list:
    """Real repo-relative paths git sees as changed (modified AND new/untracked —
    a brand-new migration file is untracked, so `git diff` alone would miss it),
    minus the harness's own verification scaffolding."""
    r = _git(["status", "--porcelain"], cwd=dest)
    out = []
    for ln in (r.stdout or "").splitlines():
        if len(ln) < 4:
            continue
        p = ln[3:]
        if " -> " in p:                    # rename: keep the destination path
            p = p.split(" -> ", 1)[1]
        p = p.strip().strip('"')
        if p in _HARNESS_ARTIFACTS or p.startswith("node_modules"):
            continue
        out.append(p)
    return out


def resolve_ticket(ticket: dict, base_branch: str | None = None,
                   env_tools_available: bool = False,
                   dry_run: bool = True, resume: bool = False) -> TicketOutcome:
    """Run one ticket through isolate → agent → gate and return the outcome."""
    key = ticket.get("key", "UNKNOWN")
    base = base_branch or config.DEFAULT_BASE_BRANCH
    outcome = TicketOutcome(ticket=key)

    workroot = Path(tempfile.mkdtemp(prefix=f"pvsbf_{key}_"))
    # Folder names = the product's repo keys (PV Signal: pvsignal / pvs-ng); the agent sees them.
    pvsignal_wt = str(workroot / config.BACKEND_KEY)
    pvsng_wt = str(workroot / (config.FRONTEND_KEY or "frontend"))
    made_signal = made_ng = False
    plugin_wts = []      # [(spec, worktree_path)] — extra plugin repos on their own base
    try:
        # Clear records of worktrees whose folders vanished (killed run, crash, OS temp
        # cleanup) so they never block a branch checkout or pile up.
        for rp in [config.PVSIGNAL_PATH] + ([config.PVSNG_PATH] if config.FRONTEND_ENABLED else []) + [
                sp["path"] for sp in getattr(config, "PLUGIN_REPOS", [])]:
            if Path(rp).is_dir():
                _git(["worktree", "prune"], cwd=rp)
        made_signal = _add_worktree(config.PVSIGNAL_PATH, base, pvsignal_wt)
        made_ng = config.FRONTEND_ENABLED and _add_worktree(config.PVSNG_PATH, base, pvsng_wt)
        if made_ng:
            _prep_frontend_verification(pvsng_wt)
        # Extra plugin repos (pv-dictionary, audit-logging, …). Each gets a worktree off
        # its OWN base branch (decoupled from the pvsignal/pvs-ng --base).
        for spec in getattr(config, "PLUGIN_REPOS", []):
            if not Path(spec["path"]).is_dir():
                continue
            wt = str(workroot / spec["repo"])
            if _add_worktree(spec["path"], spec["base"], wt):
                plugin_wts.append((spec, wt))
        if not made_signal:
            outcome.decision = "FAILED"
            outcome.error = f"could not create {config.BACKEND_KEY} worktree off origin/{base}"
            return outcome

        # Resume: re-apply the prior run's edits into this fresh worktree and brief
        # the agent to continue. MUST read the transcript before run_agent truncates it.
        resume_block = ""
        if resume:
            from pvs_bug_factory.core import resume as resume_mod
            prior = resume_mod.load_prior(key)
            if prior:
                applied = resume_mod.apply_prior_edits(prior["ops"], str(workroot))
                resume_block = resume_mod.brief(prior, applied)
                logger.info("[%s] RESUME: re-applied %d/%d prior edits", key,
                            sum(1 for s, _ in applied if s == "ok"), len(applied))
            else:
                logger.info("[%s] --resume set but no usable prior transcript; fresh run", key)

        extra = ([pvsng_wt] if made_ng else []) + [wt for _, wt in plugin_wts]
        run = agent_runner.run_agent(
            ticket, working_dir=pvsignal_wt, extra_dirs=extra,
            env_tools_available=env_tools_available, resume_block=resume_block,
            base_branch=base,
        )
        outcome.raw_text = run.raw_text
        outcome.usage = run.usage

        if run.error and run.parsed is None:
            outcome.decision = "FAILED"
            outcome.error = run.error
            return outcome

        outcome.exit_json = run.parsed
        outcome.verdict = (run.parsed or {}).get("verdict", "")
        outcome.confidence = float((run.parsed or {}).get("confidence", 0.0))

        # Real changed files across both worktrees — feeds the migration-only gate.
        changed_paths = _changed_files(pvsignal_wt)
        if made_ng:
            changed_paths += _changed_files(pvsng_wt)
        for _, wt in plugin_wts:
            changed_paths += _changed_files(wt)

        diff_text = _capture_diff(pvsignal_wt) + (_capture_diff(pvsng_wt) if made_ng else "") + \
            "".join(_capture_diff(wt) for _, wt in plugin_wts)
        gate = gates.evaluate(run.parsed or {}, changed_paths=changed_paths, diff_text=diff_text,
                              required_claims=run.required_claims)
        outcome.decision = gate.decision
        outcome.unaddressed_claims = gate.unaddressed_claims
        outcome.unconfirmed = gates.unconfirmed_reason(run.parsed or {}, gate.decision)
        if outcome.unconfirmed:
            gate.reasons.insert(0, "UNCONFIRMED — " + outcome.unconfirmed)
        outcome.reasons = gate.reasons + (
            [f"schema: {p}" for p in gate.schema_problems] if gate.schema_problems else []
        )

        # Backstop: a REJECTED ticket returning "already_fixed" is almost certainly
        # wrong — the fix at HEAD is the very one the tester rejected. Do not accept
        # it or post a misleading "fixed" comment; force re-investigation.
        status = (ticket.get("status") or "").lower()
        if (run.parsed or {}).get("verdict") == "already_fixed" and "reject" in status:
            outcome.decision = "FAILED"
            outcome.error = ("declared already_fixed on a REJECTED ticket — the HEAD fix is "
                             "the one that was rejected; re-investigate the real remaining defect")
            logger.warning("[%s] %s", key, outcome.error)
            return outcome

        # Institutional learning: let this run teach the KB if it surfaced a reusable
        # pattern (live-only write; dry-run just logs). Never blocks the outcome.
        try:
            from pvs_bug_factory.core import kb_writer
            # Never learn from a hypothesis (27-Nov-2026 PVR trial: a wrong RCA became a KB lead).
            if outcome.unconfirmed:
                logger.info("[%s] KB learning skipped: analysis is unconfirmed", key)
            else:
                outcome.kb_note = kb_writer.record(key, run.parsed or {}, dry_run=dry_run)
        except Exception as e:  # noqa: BLE001
            logger.warning("[%s] KB learning step failed (non-fatal): %s", key, e)

        # Capture what the agent changed, per repo.
        repos = [(pvsignal_wt, config.PVSIGNAL_REPO, made_signal)]
        if made_ng:
            repos.append((pvsng_wt, config.PVSNG_REPO, True))
        for spec, wt in plugin_wts:
            repos.append((wt, spec["repo"], True))
        changed = {}
        for wt, repo, made in repos:
            if made:
                d = _capture_diff(wt)
                if d.strip():
                    changed[repo] = (wt, d)
        outcome.diff = "".join(d for _, d in changed.values())

        # Live mode + proven fix → open a PR for each repo that actually changed.
        # --force-pr (config.FORCE_PR) also opens a DRAFT PR when the gate held the
        # fix (RCA-only), so a below-bar/unverified fix can still be handed to a
        # human — clearly marked as forced/unverified in the body.
        forced = getattr(config, "FORCE_PR", False) and outcome.decision != "OPEN_PR"
        plugin_base = {spec["repo"]: spec["base"] for spec, _ in plugin_wts}
        # Verification-exempt repos (e.g. the audit-logging JAR) can't be test-proven
        # against pvsignal headlessly. A real code_bug on the failing path there earns a
        # DRAFT PR even when the overall gate held the result to RCA-only.
        exempt_repos = {spec["repo"] for spec, _ in plugin_wts if spec.get("verify_exempt")}
        rc = (run.parsed or {}).get("root_cause") or {}
        exempt_ok = ((run.parsed or {}).get("verdict") == "code_bug"
                     and rc.get("on_failing_path") is not False)
        open_all = outcome.decision == "OPEN_PR" or forced

        if not config.OPEN_PRS and changed and not dry_run:
            logger.info("[%s] OPEN_PRS=false — not opening a PR (analysis comment only)", key)
        if (not dry_run and config.OPEN_PRS and changed
                and (open_all or (exempt_repos & set(changed) and exempt_ok))):
            from pvs_bug_factory.integrations import github_client
            for repo, (wt, _d) in changed.items():
                exempt = (repo in exempt_repos) and exempt_ok and not open_all
                if not (open_all or exempt):
                    continue
                draft = gate.open_as_draft or forced or exempt
                reason = "jar_plugin" if exempt else ("forced" if forced else gate.draft_reason)
                # Each plugin repo rides its own base branch, not the pvsignal/pvs-ng base.
                repo_base = plugin_base.get(repo, base)
                url = github_client.open_pr(wt, repo, key, run.parsed, repo_base,
                                            draft=draft, draft_reason=reason,
                                            base_note="" if repo in plugin_base else ticket.get("base_note", ""))
                if url:
                    outcome.pr_urls.append(url)
                    outcome.draft = outcome.draft or draft
                    if exempt:
                        logger.warning("[%s] verification-exempt DRAFT PR in %s (gate=%s)",
                                       key, repo, outcome.decision)
            if forced:
                logger.warning("[%s] --force-pr: opened DRAFT PR despite gate=%s",
                                key, outcome.decision)
        # A PR was opened → the outcome IS OPEN_PR, whatever held the gate. A --force-pr
        # or verification-exempt PR is a DRAFT; the reason records what the gate said.
        if outcome.pr_urls and outcome.decision != "OPEN_PR":
            outcome.reasons.append(f"gate held the fix to {outcome.decision} — opened as DRAFT PR "
                                   f"({'forced' if forced else 'jar_plugin'})")
            outcome.decision = "OPEN_PR"

        # Bug-origin archaeology + code-grounded STR. Posted on the PR(s) when there are
        # any; for an RCA-only ticket (no PR) it's posted as a Jira comment — so a
        # "Broken Functionality" bug always carries the analysis. Driven by config:
        # POST_BUG_ORIGIN_STR (always) or the ticket's Bug Classification. Runs before
        # the worktree cleanup in `finally`.
        post_origin = config.POST_BUG_ORIGIN_STR or (
            ticket.get("bug_classification", "") in
            getattr(config, "AUTO_ORIGIN_STR_CLASSIFICATIONS", []))
        if post_origin and not dry_run and run.parsed:
            try:
                from pvs_bug_factory.core import bug_origin
                from pvs_bug_factory.integrations import github_client, jira_client
                origin_loc = ((run.parsed.get("root_cause") or {}).get("origin_location") or "")
                o_wt = pvsng_wt if (made_ng and origin_loc.startswith(config.FRONTEND_KEY)) else pvsignal_wt
                for spec, wt in plugin_wts:
                    if origin_loc.startswith(spec["key"]) or origin_loc.startswith(spec["repo"]):
                        o_wt = wt
                        break
                origin = bug_origin.analyze(o_wt, base, origin_loc)
                comment = bug_origin.format_comment(origin, run.parsed)
                if outcome.pr_urls:
                    for url in outcome.pr_urls:
                        github_client.post_pr_comment(url, comment, cwd=o_wt)
                else:                          # RCA-only → post the analysis to Jira
                    jira_client.post_note(key, comment, dry_run=False)
            except Exception as e:  # noqa: BLE001 — never fail a run over the comment
                logger.warning("[%s] origin/STR post failed (non-fatal): %s", key, e)
        return outcome
    finally:
        if made_signal:
            _remove_worktree(config.PVSIGNAL_PATH, pvsignal_wt)
        if made_ng:
            _remove_worktree(config.PVSNG_PATH, pvsng_wt)
        for spec, wt in plugin_wts:
            _remove_worktree(spec["path"], wt)
        shutil.rmtree(workroot, ignore_errors=True)
