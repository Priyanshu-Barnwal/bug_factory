"""
PVS Bug Factory — central configuration.

Autonomous bug-resolution agent for the PVS product line (pvsignal backend +
pvs-ng frontend). Everything here is read from the environment (see .env.example)
so no secret, path, or host is hard-coded. `validate_config()` fails fast on the
values that must be present before a run.

Design crux (why this agent exists — see README.md):
  - ONE coherent Claude Code agent loop per ticket (not a 15-stage relay).
  - Route A: reproduce/observe the real failure from the configured env
             (logs / DB / UI) and localize against that ground truth.
  - Route B: if the env can't answer it, debug from code across BOTH repos.
  - HITL only at PR review & merge. Everything upstream is machine-decided;
    a fix becomes a PR only when the agent proved it (else RCA-only comment).
"""

import os
from pathlib import Path


def _load_dotenv() -> None:
    """Minimal, dependency-free .env loader. Populates os.environ from a .env in
    this package dir for any key not already set in the real environment."""
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    try:
        return int(raw) if raw not in (None, "") else default
    except ValueError:
        return default


# ─── Default product: PV Signal ───────────────────────────────────────────────
# PV Signal's own settings (repos and plugins, Jira project, pack identity, PR labels and reviewers,
# BQA tester, environments) live in products/pvs/settings.py. core/product.py replaces them for another
# product from products/<id>/product.yml. The engine reads config.* only.
GITHUB_REPO_OWNER = _env("GITHUB_REPO_OWNER", "RxLogix")
from pvs_bug_factory.products.pvs.settings import *  # noqa: E402,F401,F403

# ─── Jira / Atlassian ─────────────────────────────────────────────────────────
JIRA_CLOUD_ID = _env("JIRA_CLOUD_ID", "23b26e19-adf2-4b8b-b929-4bc372a9f44c")
JIRA_BASE_URL = _env("JIRA_BASE_URL", "https://rxlogixdev.atlassian.net")
JIRA_USER_EMAIL = _env("JIRA_USER_EMAIL", "")
JIRA_API_TOKEN = _env("JIRA_API_TOKEN", "")
JIRA_API_V3_URL = f"https://api.atlassian.com/ex/jira/{JIRA_CLOUD_ID}/rest/api/3"

# Optional: also write RCA / Corrective Action / Preventive Actions into the dedicated
# Jira custom fields (in ADDITION to the default RCA comment). Off by default — the
# comment behaviour is unchanged; enable per-run with --jira-fields. Field IDs are the
# PVS Jira's textarea fields; override via env if a different instance differs.
JIRA_WRITE_RCA_FIELDS = _env_bool("PVS_JIRA_RCA_FIELDS", False)
# External-dependency tickets also get a SHORT comment for the owning team (summary, checks, evidence).
JIRA_EXTERNAL_SUMMARY = _env_bool("PVS_JIRA_EXTERNAL_SUMMARY", True)
JIRA_FIELD_RCA = _env("PVS_JIRA_FIELD_RCA", "customfield_11906")   # "RCA"
JIRA_FIELD_CA = _env("PVS_JIRA_FIELD_CA", "customfield_11850")     # "Corrective Action"
JIRA_FIELD_PA = _env("PVS_JIRA_FIELD_PA", "customfield_11898")     # "Preventive Actions"

# Label stamped on every ticket the factory analyses (PR or RCA-only), product-neutral. Find them with
# JQL `labels = Bug_Factory`; a removal still shows in the ticket's History. Tickets labelled before
# 30-Nov-2026 carry the old label PVS_BUG_FACTORY.
JIRA_BUG_FACTORY_LABEL = _env("PVS_JIRA_LABEL", "Bug_Factory")

# ─── Engine controls from the PVR build (Nov-2026) ────────────────────────────
# Defaults keep PV Signal's behaviour exactly as before. core/product.py sets them for another product
# from products/<id>/product.yml (jira.*, safety.*, prompt.*, base_from, state_dir). A BF_* environment
# variable, set deliberately by the operator, wins over the pack.
PRODUCT = PRODUCT_ID                # alias used by code ported from the PVR build
IS_PVS = True
CHAT_PROMPT_FILE = ""               # the product's ticket-chat doctrine (prompt.chat); "" = prompts/
SKILLS_DIR = str(Path(__file__).resolve().parent / "products" / "pvs" / "skills")
KB_BRANCH_NEAREST = False           # seed KB for the nearest release line at or below the base
ROUTE_A_PVS_EXTRAS = True           # Postgres / integrated-alert legs / Quartz blocks in the Route A prompt
NG_RULES_ENABLED = True             # Angular (ng-code / ng-pr-review) rules for frontend changes
# The headless agent reasons from the ticket, code and environment — never from the operator's personal
# Claude memory / user plugins / hooks (CLAUDE_CODE_DISABLE_AUTO_MEMORY=1, --setting-sources project,local).
AGENT_ISOLATE_USER_CONTEXT = _env_bool("BF_AGENT_ISOLATE", False)
# False: LIVE runs post the analysis only — no branch, push or PR (agent denied git push/commit, gh pr/api).
OPEN_PRS = _env_bool("BF_OPEN_PRS", True)
# A below-bar RCA-only result is posted as an UNCONFIRMED hypothesis: banner, no RCA fields, no learning.
UNCONFIRMED_BELOW_BAR = _env_bool("BF_UNCONFIRMED_BELOW_BAR", False)
# Base branch from the Jira fix version ("fix"), or the Reported Version first ("reported_then_fix").
BASE_FROM = "fix"
JIRA_FIELD_REPORTED_VERSION = ""
# Log-window anchor: latest history change INTO one of these statuses (QA re-test failed).
INCIDENT_FROM_STATUSES: list = []
STATE_DIR = str(Path.home() / ".pvsignal")   # per-product local state (envs.yml)
# Ticket with an empty Environment field: not analysed; assigned back to its reporter with this
# comment (live runs only). Off by default — a product turns it on (jira.missing_environment).
MISSING_ENV_TO_REPORTER = False
MISSING_ENV_COMMENT = "Please assign back to reporter as environment field is not populated."
# Finalise → Jira status move (product packs: finalise.move_path). Off by default: the factory never
# transitions a ticket unless the pack names the path. FINALISE_MOVE_PATH = statuses to pass through
# in order (each hop = the transition whose target is the next status), the last one is the target.
# FINALISE_TRANSITION_FIELDS = fields sent with a hop when that transition's screen has them.
FINALISE_MOVE_PATH: list = []
FINALISE_TRANSITION_FIELDS: dict = {}
# Bug Classification values that are workflow placeholders, not a person's choice: set-fields may
# replace them (every new PVR bug starts as "Being Reviewed").
BUG_CLASS_PLACEHOLDERS: list = ["Being Reviewed"]

# ─── Claude Code agent (the coherent-loop engine) ─────────────────────────────
# Wraps the `claude` CLI headless — reuses the existing Claude Code license, no
# API credits (same mechanism AIBF uses, but ONE agentic session per ticket).
CLAUDE_CLI = _env("CLAUDE_CLI", "claude")
if os.name == "nt":   # Windows cannot start "claude" by bare name when it is installed as claude.cmd (npm)
    import shutil as _shutil
    CLAUDE_CLI = _shutil.which(CLAUDE_CLI) or CLAUDE_CLI
CLAUDE_MODEL = _env("CLAUDE_MODEL", "opus")  # CLI alias — resolves to current Opus
CLAUDE_TIMEOUT_SECONDS = _env_int("CLAUDE_TIMEOUT_SECONDS", 7200)  # a real debug loop takes time (2 h)
# Model tiers (a product's `models:` block; empty = CLAUDE_MODEL does everything, as before).
# MODEL_EXISTING_RCA: a ticket that already carries a human RCA + Corrective Action + Preventive
#   Actions is first checked by this (cheaper) model; if they answer the ticket, that is the result
#   and no environment evidence is collected and no deep run starts.
# MODEL_EVIDENCE: Route A server-log reading and DB extraction go to a subagent on this model,
#   which hands the deep (CLAUDE_MODEL) session a short digest instead of raw output.
MODEL_EXISTING_RCA = _env("BF_MODEL_EXISTING_RCA", "")
MODEL_EVIDENCE = _env("BF_MODEL_EVIDENCE", "")
# Total attempts for a single agent session. A run that dies on a TRANSIENT API/
# network drop (connection lost mid-response, overloaded, 5xx) — not a real timeout
# or a clean no-verdict exit — is retried, re-using whatever it already wrote to the
# worktree so work isn't lost. 2 → one retry. Set 1 to disable.
CLAUDE_MAX_ATTEMPTS = _env_int("CLAUDE_MAX_ATTEMPTS", 2)
CLAUDE_RETRY_BACKOFF_SECONDS = _env_int("CLAUDE_RETRY_BACKOFF_SECONDS", 15)

# ─── Gates & routing ──────────────────────────────────────────────────────────
# A fix becomes a PR only at/above this evidence-backed confidence; below → RCA-only.
CONFIDENCE_BAR = float(_env("PVS_CONFIDENCE_BAR", "0.80"))
# When true, the reachability oracle (cited line must sit on the observed failing
# path) is a HARD gate; a fix off the path is rejected, never auto-PR'd.
ENFORCE_REACHABILITY = _env_bool("PVS_ENFORCE_REACHABILITY", True)
# When true, OPEN_PR also requires behavioral re-reproduction (re_reproduced_gone).
# Relaxed to False by default: UI/data bugs can't be re-reproduced headlessly
# without Playwright, so OPEN_PR needs only compile+tests+confidence. Set True to
# restore the strict "prove the symptom is gone" bar.
REQUIRE_REPRO_VERIFICATION = _env_bool("PVS_REQUIRE_REPRO_VERIFICATION", False)
# A migration-only change (Liquibase/SQL changelog; touches NO compiled source) has
# no unit-test seam and can't be test-proven headlessly. When true, such a change
# needs only compile_pass to earn a PR — opened as a DRAFT so a human applies the
# migration and verifies before merge — instead of being buried as RCA-only.
ALLOW_MIGRATION_ONLY_DRAFT_PR = _env_bool("PVS_ALLOW_MIGRATION_ONLY_DRAFT_PR", True)
# A fix can be fully proven (compiles + the failure no longer re-reproduces + direct
# method execution) yet still report tests_pass=false because the relevant spec FILE
# is broken at HEAD by unrelated code and won't compile — a limitation of the branch,
# not the fix. When true, such a change earns a DRAFT PR on compile + behavioral
# re-reproduction, instead of being buried as RCA-only. The agent must have CONFIRMED
# the breakage is pre-existing (verification.tests_blocked_preexisting=true).
ALLOW_PREEXISTING_TEST_BREAK_DRAFT_PR = _env_bool("PVS_ALLOW_TEST_BREAK_DRAFT_PR", True)
# Front-end assets (JS / GSP / Handlebars / CSS) have NO unit-test seam in pvsignal:
# there is no package.json or karma setup, so a spec cannot be written without
# introducing new dependencies. A fix there can still be proven behaviorally (the
# agent drives the real shipped assets in headless Chrome and shows the failure is
# gone), but tests_pass can never legitimately be true. Same shape as the migration
# relaxation above: when true, such a change earns a DRAFT PR on compile +
# behavioral re-reproduction instead of being buried as RCA-only. Detected from the
# REAL git-changed paths, so a compiled-source edit can never claim it.
ALLOW_NO_TEST_SEAM_DRAFT_PR = _env_bool("PVS_ALLOW_NO_TEST_SEAM_DRAFT_PR", True)
# Old, unrelated failing tests must not decide the outcome. Release branches carry
# hundreds of pre-existing spec failures (7.6 baseline: ~750), so "every test in the
# spec passes" is almost never true even for a correct fix. When true, tests count
# as passed if every failure WITH the fix also fails WITHOUT it (baseline_failures)
# and none of the tests the fix added fail. Any new failure still blocks the PR.
IGNORE_PREEXISTING_TEST_FAILURES = _env_bool("PVS_IGNORE_PREEXISTING_TEST_FAILURES", True)
# Run ONLY the test features the fix itself adds/changes — one Gradle run with the
# fix, filtered by `--tests 'Spec.feature*'` — instead of the whole spec file with the
# fix AND again at baseline. Whole-spec runs on 7.6 drag in dozens of unrelated
# pre-existing failures, which then force a second (baseline) run to excuse them,
# roughly doubling verification time. When true, a targeted run (verification.
# targeted_only) counts as tested iff it actually ran the fix's tests and all passed;
# wider regressions are left to the PR's CI. The baseline accounting above remains
# the fallback for runs that couldn't be narrowed to individual features.
TARGETED_TESTS_ONLY = _env_bool("PVS_TARGETED_TESTS_ONLY", True)
# 7.6 multi-tenancy: a fix whose PRODUCTION diff touches tenant code (TenantContext,
# tenant propagation, tenant ids, RLS, multi-tenant cache flags) must add at least one
# test that runs under a NON-default tenant (its name contains "tenant"). A test that
# passes under DEFAULT_TENANT_ID proves nothing about tenant handling. Missing → the PR
# still opens, but as a DRAFT. Applied only to live runs (needs the real diff).
REQUIRE_TENANT_TEST = _env_bool("PVS_REQUIRE_TENANT_TEST", True)
# The fix must clear the failure AS OBSERVED on the environment. Route-A fixes must name a
# test that replays the env's own failing values (the tenant, its labels/config, the data)
# and list any premise the fix relies on that was never confirmed on the env. No such test,
# or an unconfirmed premise → the PR still opens, but as a DRAFT (PVS-106329: the fix read
# the tenant's override, its tests ran as tenant 3, and tenant 4's relabelled field — the
# failure actually logged — still failed; it took a second PR).
REQUIRE_OBSERVED_CASE_TEST = _env_bool("PVS_REQUIRE_OBSERVED_CASE_TEST", True)
# Revert-and-rerun control: the fix's new tests must FAIL with only the production change
# reverted (verification.control_failures). A test that passes without the fix proves
# nothing. Missing or partial control → the PR still opens, but as a DRAFT.
REQUIRE_CONTROL_RUN = _env_bool("PVS_REQUIRE_CONTROL_RUN", True)
# A code_bug fix that compiles, passes its tests AND is shown by the control run to be what
# makes those tests pass, but which was held only by the reachability or confidence gate
# (typically Route B: no env to confirm the failing path), opens as a DRAFT PR instead of
# being thrown away. The finalise stage then re-verifies it. Before this, the finalise skill
# rebuilt the same fix from scratch (PVS-94599, PVS-93599, PVS-101598, PVS-63949).
ALLOW_CODE_PROOF_DRAFT_PR = _env_bool("PVS_ALLOW_CODE_PROOF_DRAFT_PR", True)
CODE_PROOF_MIN_CONFIDENCE = float(_env("PVS_CODE_PROOF_MIN_CONFIDENCE", "0.50"))

# ─── Finalise stage (built from the team's pvs-finalise-ticket skill) ────────
# After a live run, every ticket that got a PR is finalised: diff-checker audit, its
# follow-ups applied (up to two rounds), control-run specs, sibling/impact check, Codacy
# hygiene, PR completed (labels, reviewers, assignee, ready) and the Jira RCA comment plus
# mandatory fields. Never transitions or reassigns the Jira ticket.
AUTO_FINALISE = _env_bool("PVS_AUTO_FINALISE", True)
FINALISE_CONCURRENCY = _env_int("PVS_FINALISE_CONCURRENCY", 3)


# ─── Knowledge base (institutional learning) ─────────────────────────────────
# When true, a run that discovers a reusable symptom→origin pattern appends it to
# the learned KB (products/<id>/knowledge/<id>_learned_patterns.md), which feeds into EVERY later
# run's system prompt — so the agent compounds accuracy over tickets. Writes happen
# in LIVE mode only; dry-run just logs what it would learn. Entries are separate
# from the seeded KB, carry source-ticket + date provenance, and are deduped by id.
KB_LEARNING_ENABLED = _env_bool("PVS_KB_LEARNING", True)
# A run below this confidence is too speculative to teach from.
KB_MIN_CONFIDENCE = float(_env("PVS_KB_MIN_CONFIDENCE", "0.6"))
# Team (shared) KB: every laptop pulls the team's knowledge before a run and pushes what it
# learned, via a dedicated branch of a GitHub repo (core/kb_sync.py). One file per learned
# pattern, so teammates never conflict. Environment runbooks stay local.
KB_SHARED_ENABLED = _env_bool("PVS_KB_SHARED", True)
KB_SHARED_REPO = _env("PVS_KB_SHARED_REPO", "RxLogix/Engineering-Utilities")
KB_SHARED_BRANCH = _env("PVS_KB_SHARED_BRANCH", "bugfactory-kb")
KB_SHARED_DIR = _env("PVS_KB_SHARED_DIR", str(Path.home() / ".pvsignal" / "kb-shared"))

# ─── Bug-origin + developer-STR PR comment (opt-in) ──────────────────────────
# When true, after opening a PR the harness posts an extra PR COMMENT with:
#   (a) where the bug was introduced — introducing commit, author, date, the
#       ticket it came in under, and which release/PR shipped it (deterministic
#       git archaeology on the fixed origin line), and
#   (b) a code-grounded Steps-To-Reproduce the agent drafts from the real code
#       path (more precise than the ticket's UI-only STR).
# OFF by default — enable per-run with --post-origin-str or PVS_POST_ORIGIN_STR=true.
POST_BUG_ORIGIN_STR = _env_bool("PVS_POST_ORIGIN_STR", False)

# Auto-post the bug-origin + STR PR comment (regardless of the flag/checkbox) when the
# ticket's Bug Classification is one of these — e.g. "Broken Functionality" bugs get the
# origin archaeology + technical STR mandatorily. Comma-separated to add more classes.
JIRA_FIELD_BUG_CLASS = _env("PVS_JIRA_FIELD_BUG_CLASS", "customfield_11786")   # "Bug Classification"
AUTO_ORIGIN_STR_CLASSIFICATIONS = [c.strip() for c in
    _env("PVS_AUTO_ORIGIN_STR_CLASSES", "Broken Functionality").split(",") if c.strip()]

# When true, open a DRAFT PR even when the gate held the fix to RCA-only (below the
# confidence bar, unverified, etc.) — so a partial/low-confidence fix can still be
# handed to a human. The PR body is clearly marked forced/unverified. Off by default;
# enable per-run with --force-pr.
FORCE_PR = _env_bool("PVS_FORCE_PR", False)

# ─── Run mode ─────────────────────────────────────────────────────────────────
# DRY_RUN default True: no Jira writes, no PRs. Live mode is opt-in (--run).
DRY_RUN = _env_bool("PVS_DRY_RUN", True)
MAX_TICKETS_PER_RUN = _env_int("PVS_MAX_TICKETS", 25)
RUN_DIR = str(Path(__file__).resolve().parent / "logs")


def validate_config() -> list:
    """Return a list of blocking config errors (empty == OK)."""
    errors = []
    if not Path(PVSIGNAL_PATH).is_dir():
        errors.append(f"{BACKEND_KEY} repo does not exist: {PVSIGNAL_PATH}")
    if FRONTEND_ENABLED and not Path(PVSNG_PATH).is_dir():
        errors.append(f"PVSNG_PATH does not exist: {PVSNG_PATH}")
    if not JIRA_CLOUD_ID:
        errors.append("JIRA_CLOUD_ID is not set")
    # Jira creds only strictly needed once we actually fetch/post; warn-level
    # handled by the caller so dry scaffolding stays runnable.
    return errors
