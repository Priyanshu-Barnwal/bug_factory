"""PV Signal settings: the default product's repos, Jira project, pack identity, PR routing, BQA tester
and environments. Loaded by config.py (after it has read .env), so config.<NAME> keeps working everywhere.
Every value can still be overridden from .env or the Settings page under the same variable name.
Other products describe the same things in products/<id>/product.yml (core/product.py)."""
import os
from pathlib import Path

_PKG = Path(__file__).resolve().parents[2]          # the Bug Factory folder


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    return default if raw is None else raw.strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    try:
        raw = os.environ.get(name)
        return int(raw) if raw not in (None, "") else default
    except ValueError:
        return default


# ─── Codebases (read-only context; the agent branches off these in live mode) ──
# A PVS bug frequently spans repos (symptom in pvs-ng, origin in pvsignal, or in the
# pv-dictionary plugin). The agent needs read access to all in-scope repos.
PVSIGNAL_PATH = _env("PVSIGNAL_PATH", str(Path.home() / "projects" / "pvsignal"))
PVSNG_PATH = _env("PVSNG_PATH", str(Path.home() / "projects" / "pvs-ng"))

PVSIGNAL_REPO = _env("PVSIGNAL_REPO", "pvsignal")
PVSNG_REPO = _env("PVSNG_REPO", "pvs-ng")

# Extra RxLogix PLUGIN repos a PVS bug can originate in. The agent branches, fixes,
# verifies, and opens PRs in these too — each on its OWN base branch (decoupled from
# the pvsignal/pvs-ng --base). Add an entry to include another repo.
#   - pv-dictionary : product-dictionary plugin (LmProdDic*, ProductDictionaryController,
#                     the searchViews path). Local subproject of pvsignal. base=release_7.5-PVS
#                     for BOTH fixVersion 7.5 and 7.6.
#   - Rxlogix-Audit-Logging : the audit-trail plugin (AuditTrail domain + AuditLogListener +
#                     audit.custom.module.names). Consumed by pvsignal as a JAR. base=7.x-upgrade-PVR_PVS-Common.
PVDICT_PATH = _env("PVDICT_PATH", str(Path.home() / "projects" / "pv-dictionary"))
PVDICT_REPO = _env("PVDICT_REPO", "pv-dictionary")
PVDICT_BASE_BRANCH = _env("PVDICT_BASE_BRANCH", "release_7.5-PVS")
AUDIT_PATH = _env("AUDIT_PATH", str(Path.home() / "projects" / "Rxlogix-Audit-Logging"))
AUDIT_REPO = _env("AUDIT_REPO", "Rxlogix-Audit-Logging")
AUDIT_BASE_BRANCH = _env("AUDIT_BASE_BRANCH", "7.x-upgrade-PVR_PVS-Common")

# Master toggle. Off → behaves exactly as before (pvsignal + pvs-ng only).
INCLUDE_PLUGIN_REPOS = _env_bool("PVS_INCLUDE_PLUGIN_REPOS", True)
PLUGIN_REPOS = ([
    {"key": "pv-dictionary", "repo": PVDICT_REPO, "path": PVDICT_PATH, "path_env": "PVDICT_PATH", "base": PVDICT_BASE_BRANCH,
     "label": "product dictionary — LmProdDic*, ProductDictionaryController, searchViews"},
    {"key": "audit-logging", "repo": AUDIT_REPO, "path": AUDIT_PATH, "path_env": "AUDIT_PATH", "base": AUDIT_BASE_BRANCH,
     "label": "audit trail — AuditTrail domain, AuditLogListener, audit module names",
     # Consumed by pvsignal as a published JAR, so a fix here can't be headlessly
     # test-proven against pvsignal. Skip the verification gate for changes confined to
     # this repo: a real code_bug on the failing path earns a DRAFT PR for human review.
     "verify_exempt": True},
] if INCLUDE_PLUGIN_REPOS else [])
# Base branch is DYNAMIC — release cuts move (7.0 → 7.1.2 → 7.1.3 → …). This is
# only the fallback default; a run may override per-ticket (e.g. from fixVersion).
# Always branch off origin/<base>, never the local copy (local branches drift).
DEFAULT_BASE_BRANCH = _env("PVS_BASE_BRANCH", "release_7.1.3")

# ─── Jira project ─────────────────────────────────────────────────────────────
JIRA_PROJECT = _env("JIRA_PROJECT", "PVS")
JIRA_FILTER_ID = _env("JIRA_FILTER_ID", "25127")

# ─── Product (one engine, one pack per product) ──────────────────────────────
PRODUCT_ID = "pvs"
PRODUCT_NAME = "PV Signal"
PRODUCT_SHORT = "PVS"
BACKEND_KEY = "pvsignal"            # worktree folder and label of the backend repo
FRONTEND_KEY = "pvs-ng"
FRONTEND_ENABLED = True             # False for a product without a separate frontend repo
BACKEND_REVIEW_SKILL = "diff-checker"
PROMPT_FILE = str(_PKG / "products" / "pvs" / "prompts" / "system_prompt.md")
KB_DIR = str(_PKG / "products" / "pvs" / "knowledge")
KB_SEED_PREFIX = "pvs_origin_patterns"   # <KB_DIR>/<prefix>.md, or <prefix>_<base branch>.md
FUNCTIONAL_KB = True                # BQA functional KB (PV Signal only)
MT_CHECKLIST = True                 # 7.6 multi-tenant checklist (names PV Signal classes)
JIRA_FIELD_FORMAT = "pvs_team"      # integrations/jira_fields.py layout (PVS-106743)
FINALISE_SKILL = "pvs-finalise-ticket"
TESTER = "bqa"
KB_LEARNED_FILE = "pvs_learned_patterns.md"          # lives under the product's knowledge/

# ─── PR routing ───────────────────────────────────────────────────────────────
PR_LABELS = [s for s in _env("PVS_PR_LABELS", "7.6,release_7.6").split(",") if s.strip()]
PR_LABELS_PVSNG = [s for s in _env("PVS_PR_LABELS_PVSNG", "7.6").split(",") if s.strip()]
PR_REVIEWERS = [s for s in _env("PVS_PR_REVIEWERS", "Rxl-Rishabh-Goswami,RxL-Nitin-Nepalia").split(",") if s.strip()]
PR_REVIEWERS_PVSNG = [s for s in _env("PVS_PR_REVIEWERS_PVSNG",
                                       "RXL-Ayush-Nigam,RXL-GauravRathore,Rxl-Rishabh-Goswami").split(",") if s.strip()]
PR_ASSIGNEE = _env("PVS_PR_ASSIGNEE", "RxL-Gaurav-Sharma")

# ─── Test tab (developer retest on an environment with the BQA bug tester) ────
# The BQA team's tester (macOS port) drives the UI; the factory launches it, collects its results,
# posts the evidence and offers Fix + PR on failures.
BQA_TESTER_PATH = _env("PVS_BQA_TESTER_PATH", str(Path.home() / "projects" / "bqa-bug-tester-mac"))
TEST_MODEL = _env("PVS_TEST_MODEL", "sonnet")
ENV_DISCOVER_MODEL = _env("PVS_ENV_DISCOVER_MODEL", "sonnet")  # reviews onboarding drafts (masked facts only)
TEST_MAX_USD_PER_BUG = float(_env("PVS_TEST_MAX_USD_PER_BUG", "0") or 0)   # 0 = no spend cap per ticket
# Post "Working as expected" evidence automatically; "Not working" waits for the developer's Post click.
TEST_AUTO_POST_VERIFIED = _env_bool("PVS_TEST_AUTO_POST_VERIFIED", True)
# Hard testing: how long a restart request waits for the developer's Approve click.
TEST_APPROVAL_TIMEOUT_MIN = _env_int("PVS_TEST_APPROVAL_TIMEOUT_MIN", 30)
# Groovy console access key: <dir>/console.key, shared by every environment (the key is the same everywhere);
# <dir>/<env name>.key overrides it for one environment. First line = the key; it is never printed.
CONSOLE_KEY_DIR = _env("PVS_CONSOLE_KEY_DIR", str(Path.home() / ".config" / "pvs-bug-factory" / "console"))

# ─── Environment-evidence access (Route A) ────────────────────────────────────
# Per-user, gitignored file mapping a ticket's env DNS → DB/SSH/UI credentials.
# Same shape as PVCM's ~/.pvintake/envs.yml. Connectors are STUBBED until this
# file is populated; Route B works fully without it.
ENVS_YML_PATH = _env("PVS_ENVS_YML", str(Path.home() / ".pvsignal" / "envs.yml"))

# PVS has a SPLIT datasource — operational/web-app tables are Postgres-only;
# report/mart data is the separate Oracle datasource. Evidence-gathering must
# know which one holds the answer. (Local defaults; real envs come from envs.yml.)
PG_HOST = _env("PVS_PG_HOST", "127.0.0.1")
PG_PORT = _env_int("PVS_PG_PORT", 5432)
PG_NAME = _env("PVS_PG_NAME", "pvs")
PG_USER = _env("PVS_PG_USER", "postgres")
PG_PASSWORD = _env("PVS_PG_PASSWORD", "")  # never logged/echoed

ORACLE_DSN = _env("PVS_ORACLE_DSN", "")     # report/mart datasource
ORACLE_USER = _env("PVS_ORACLE_USER", "")
ORACLE_PASSWORD = _env("PVS_ORACLE_PASSWORD", "")  # never logged/echoed
