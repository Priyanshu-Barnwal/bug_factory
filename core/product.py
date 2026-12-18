"""Products: one engine, one pack per product (products/<id>/product.yml).

PV Signal is the default product: config.py's own values ARE the PVS pack, so activating "pvs" changes
nothing. Any other product overrides the same config names from its pack, so the engine code keeps
reading config.* and works for every product:

    PVSIGNAL_PATH / PVSIGNAL_REPO / BACKEND_KEY      the product's backend repo
    PVSNG_PATH / PVSNG_REPO / FRONTEND_KEY           its frontend repo (FRONTEND_ENABLED false when none)
    PLUGIN_REPOS, DEFAULT_BASE_BRANCH, JIRA_PROJECT, PR_*, PROMPT_FILE, KB_DIR, …

A run process activates its product once (main.py --product). The web UI serves several products at
once, so it never activates one: it asks for a view (product.view(id)) per request or per ticket.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from pvs_bug_factory import config

PKG = Path(__file__).resolve().parent.parent
PRODUCTS_DIR = PKG / "products"
DEFAULT = "pvs"
_ID_RE = re.compile(r"^[a-z][a-z0-9-]{1,30}$")


def _yaml(path: Path) -> dict:
    import yaml
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


_CACHE: dict = {}


_STAMP = {"at": 0.0, "value": ()}


def _stamp() -> tuple:
    """Changes whenever a pack is added, removed or edited (so the caches below stay correct).
    The folder is looked at no more than every 2 seconds."""
    import time
    now = time.monotonic()
    if now - _STAMP["at"] > 2:
        try:
            _STAMP["value"] = tuple(sorted((f.parent.name, f.stat().st_mtime_ns)
                                           for f in PRODUCTS_DIR.glob("*/product.yml")))
        except OSError:
            _STAMP["value"] = ()
        _STAMP["at"] = now
    return _STAMP["value"]


def _cached(key, build):
    st = _stamp()
    hit = _CACHE.get(key)
    if hit and hit[0] == st:
        return hit[1]
    val = build()
    _CACHE[key] = (st, val)
    return val


def load(pid: str) -> dict:
    """The raw pack of product `pid` ({} for an unknown id)."""
    if not _ID_RE.match(pid or ""):
        return {}

    def build():
        f = PRODUCTS_DIR / pid / "product.yml"
        try:
            return _yaml(f) if f.is_file() else {}
        except Exception:  # noqa: BLE001
            return {}
    return _cached(("load", pid), build)


def list_products() -> list:
    """[{id, name, short, project, color, status, features}] — PV Signal first."""
    return [dict(p) for p in _cached(("list",), _list_products)]


def _list_products() -> list:
    out = []
    ids = [DEFAULT] + sorted(p.name for p in PRODUCTS_DIR.glob("*/") if (p / "product.yml").is_file()
                             and p.name != DEFAULT) if PRODUCTS_DIR.is_dir() else [DEFAULT]
    for pid in ids:
        pk = load(pid)
        if not pk and pid != DEFAULT:
            continue
        jira = pk.get("jira") or {}
        out.append({"id": pid, "name": pk.get("name") or "PV Signal", "short": pk.get("short") or pid.upper(),
                    "project": jira.get("project") or ("PVS" if pid == DEFAULT else pid.upper()),
                    "color": pk.get("color") or "#0d6e74", "status": pk.get("status") or "live",
                    "features": features(pid)})
    return out


def _path(spec: dict, default: str) -> str:
    env = spec.get("path_env")
    v = os.environ.get(env, "") if env else ""
    return str(Path(os.path.expanduser(v or spec.get("path") or default)))


def overrides(pid: str) -> dict:
    """config names → values for product `pid`. {} for PV Signal (config already holds it)."""
    if not pid or pid == DEFAULT:
        return {}
    pk = load(pid)
    if not pk:
        raise ValueError(f"unknown product {pid!r} (no products/{pid}/product.yml)")
    here = PRODUCTS_DIR / pid
    jira, repos, pr, prompt = (pk.get("jira") or {}), (pk.get("repos") or {}), (pk.get("pr") or {}), (pk.get("prompt") or {})
    be = repos.get("backend") or {}
    fe = repos.get("frontend") or {}
    o = {
        "PRODUCT_ID": pid, "PRODUCT_NAME": pk.get("name", pid.upper()), "PRODUCT_SHORT": pk.get("short", pid.upper()),
        "JIRA_PROJECT": jira.get("project", pid.upper()), "JIRA_FILTER_ID": str(jira.get("filter_id") or ""),
        "JIRA_FIELD_FORMAT": jira.get("field_format", "pvs_team"),
        "PVSIGNAL_PATH": _path(be, f"~/projects/{be.get('repo', pid)}"), "PVSIGNAL_REPO": be.get("repo", pid),
        "BACKEND_KEY": be.get("key") or be.get("repo", pid),
        "FRONTEND_ENABLED": bool(fe),
        "PVSNG_PATH": _path(fe, f"~/projects/{fe.get('repo')}") if fe else "",
        "PVSNG_REPO": fe.get("repo", "") if fe else "", "FRONTEND_KEY": (fe.get("key") or fe.get("repo", "")) if fe else "",
        "PLUGIN_REPOS": [dict(p, path=_path(p, f"~/projects/{p.get('repo')}")) for p in (repos.get("plugins") or [])],
        "DEFAULT_BASE_BRANCH": os.environ.get(pk.get("base_branch_env") or "", "") or pk.get("base_branch", "master"),
        "PR_LABELS": list(pr.get("labels") or []), "PR_LABELS_PVSNG": list(pr.get("labels_frontend") or pr.get("labels") or []),
        "PR_REVIEWERS": list(pr.get("reviewers") or []),
        "PR_REVIEWERS_PVSNG": list(pr.get("reviewers_frontend") or pr.get("reviewers") or []),
        "PR_ASSIGNEE": pr.get("assignee", ""),
        "PROMPT_FILE": str(here / prompt.get("system", "prompts/system_prompt.md")),
        "KB_DIR": str(here / prompt.get("knowledge", "knowledge")),
        "KB_SEED_PREFIX": prompt.get("seed_prefix", f"{pid}_origin_patterns"),
        "KB_LEARNED_FILE": prompt.get("learned_file", f"{pid}_learned_patterns.md"),
        "FUNCTIONAL_KB": bool(prompt.get("functional_kb", False)),
        "MT_CHECKLIST": bool(prompt.get("mt_checklist", False)),
        "FINALISE_SKILL": (pk.get("finalise") or {}).get("skill") or "",
        "TESTER": (pk.get("tester") or ""),
        "BACKEND_REVIEW_SKILL": be.get("review_skill") or "",   # PR review skill in products/<id>/skills/
        "PR_CHECKLIST_FILE": str(here / pr["checklist"]) if pr.get("checklist") else "",
    }
    o.update(_pvr_build_overrides(pk, here, jira, prompt))
    return o


def _envb(name: str, default: bool) -> bool:
    v = os.environ.get(name)
    return default if v is None or v == "" else v.strip().lower() in ("1", "true", "yes", "on")


def _pvr_build_overrides(pk: dict, here: Path, jira: dict, prompt: dict) -> dict:
    """Engine controls added with the PVR build (config.py documents each). Every key is optional:
    a pack that sets none of them runs like before. A BF_* environment variable wins over the pack."""
    safety = pk.get("safety") or {}
    o = {"PRODUCT": pk.get("id") or here.name, "IS_PVS": False,
         "SKILLS_DIR": str(here / "skills") if (here / "skills").is_dir() else str(PKG / "skills"),
         "KB_BRANCH_NEAREST": prompt.get("branch_kb") == "nearest",
         "ROUTE_A_PVS_EXTRAS": bool(prompt.get("route_a_pvs_extras", False)),
         "NG_RULES_ENABLED": bool(prompt.get("ng_rules", False)),
         "BASE_FROM": pk.get("base_from") or "fix",
         "JIRA_FIELD_REPORTED_VERSION": jira.get("reported_version_field") or "",
         "INCIDENT_FROM_STATUSES": [str(s) for s in (jira.get("incident_from_statuses") or [])],
         "AGENT_ISOLATE_USER_CONTEXT": _envb("BF_AGENT_ISOLATE", bool(safety.get("isolate_agent", False))),
         "OPEN_PRS": _envb("BF_OPEN_PRS", bool(safety.get("open_prs", True))),
         "UNCONFIRMED_BELOW_BAR": _envb("BF_UNCONFIRMED_BELOW_BAR", bool(safety.get("unconfirmed_below_bar", False)))}
    if prompt.get("chat") and (here / prompt["chat"]).is_file():
        o["CHAT_PROMPT_FILE"] = str(here / prompt["chat"])
    if jira.get("label"):
        o["JIRA_BUG_FACTORY_LABEL"] = str(jira["label"])
    models = pk.get("models") or {}
    # A CLAUDE_MODEL / BF_MODEL_* environment variable wins over the pack (one operator's override).
    if models.get("rca") and not os.environ.get("CLAUDE_MODEL"):
        o["CLAUDE_MODEL"] = str(models["rca"])
    if models.get("existing_rca") and not os.environ.get("BF_MODEL_EXISTING_RCA"):
        o["MODEL_EXISTING_RCA"] = str(models["existing_rca"])
    if models.get("evidence") and not os.environ.get("BF_MODEL_EVIDENCE"):
        o["MODEL_EVIDENCE"] = str(models["evidence"])
    menv = jira.get("missing_environment") or {}
    if menv.get("action") == "assign_reporter":
        o["MISSING_ENV_TO_REPORTER"] = True
        if menv.get("comment"):
            o["MISSING_ENV_COMMENT"] = str(menv["comment"])
    fin = pk.get("finalise") or {}
    if fin.get("move_path"):
        o["FINALISE_MOVE_PATH"] = [str(s) for s in fin["move_path"]]
        o["FINALISE_TRANSITION_FIELDS"] = dict(fin.get("transition_fields") or {})
    if fin.get("bug_class_placeholders") is not None:
        o["BUG_CLASS_PLACEHOLDERS"] = [str(s) for s in fin["bug_class_placeholders"]]
    if "confidence_bar" in safety:
        o["CONFIDENCE_BAR"] = float(safety["confidence_bar"])
    if "kb_learning" in safety:
        o["KB_LEARNING_ENABLED"] = bool(safety["kb_learning"])
    if "rca_fields" in safety:
        o["JIRA_WRITE_RCA_FIELDS"] = bool(safety["rca_fields"])
    if "post_origin_str" in safety:
        o["POST_BUG_ORIGIN_STR"] = bool(safety["post_origin_str"])
    if pk.get("state_dir"):
        sd = os.path.expanduser(str(pk["state_dir"]))
        o["STATE_DIR"] = sd
        o["ENVS_YML_PATH"] = os.environ.get("PVS_ENVS_YML") or str(Path(sd) / "envs.yml")
    return o


def activate(pid: str) -> None:
    """Make product `pid` the one this process works on (run processes only, never the web UI)."""
    for k, v in overrides(pid).items():
        setattr(config, k, v)
    os.environ["BF_PRODUCT"] = pid or DEFAULT


class _View:
    """config with one product's overrides on top, for the web UI (no global state changed)."""

    def __init__(self, pid: str):
        self.__dict__["_o"] = overrides(pid)
        self.__dict__["id"] = pid or DEFAULT

    def __getattr__(self, name):
        o = self.__dict__["_o"]
        return o[name] if name in o else getattr(config, name)


# ─── per-request product (web UI) ─────────────────────────────────────────────
# The web UI serves several products from one process, so it never activates one. Code that reads
# settings while handling ONE ticket (ticket chat, Issue Intake) reads them through `cfg`: inside
# `scoped(pid)` that is the product's view, everywhere else (run processes, PV Signal) exactly config.
import threading as _threading
from contextlib import contextmanager as _contextmanager

_TL = _threading.local()


class _Cfg:
    def __getattr__(self, name):
        v = getattr(_TL, "view", None)
        return getattr(v, name) if v is not None else getattr(config, name)

    def __setattr__(self, name, value):
        setattr(config, name, value)


cfg = _Cfg()


@_contextmanager
def scoped(pid: str):
    """Within the block, `cfg` (this thread only) is product `pid`'s view; PV Signal = config itself."""
    prev = getattr(_TL, "view", None)
    _TL.view = view(pid) if pid and pid != DEFAULT else None
    try:
        yield
    finally:
        _TL.view = prev


def view(pid: str) -> _View:
    return _View(pid if pid in {p["id"] for p in list_products()} else DEFAULT)


def for_ticket(key: str) -> str:
    """The product whose Jira project prefixes this ticket key (PV Signal when none matches)."""
    prefix = (key or "").split("-", 1)[0].upper()
    by_project = _cached(("by_project",), lambda: {p["project"].upper(): p["id"] for p in _list_products()})
    return by_project.get(prefix, DEFAULT)


def features(pid: str) -> dict:
    """Which product-dependent features this product supports today."""
    if not pid or pid == DEFAULT:
        return {"fix": True, "finalise": True, "audit": True, "test": True, "nightly": True,
                "snyk": True, "route_a": True, "chat": True}
    pk = load(pid)
    if (pk.get("status") or "") == "planned":        # pack prepared, not runnable yet (repos unverified)
        return {"fix": False, "finalise": False, "audit": False, "test": False, "nightly": False,
                "snyk": False, "route_a": False, "chat": False}
    review = ((pk.get("repos") or {}).get("backend") or {}).get("review_skill")
    return {"fix": True, "finalise": bool((pk.get("finalise") or {}).get("skill")), "audit": bool(review),
            "test": bool(pk.get("tester")), "nightly": bool(pk.get("nightly", True)),
            "snyk": False, "route_a": bool(pk.get("route_a", False)), "chat": True}


def setup_repos(pid: str) -> list:
    """[{repo, env, default, role}] a developer clones for product `pid` (used by bugfactory.py setup).
    `env` is the .env variable that holds the clone's path."""
    from pvs_bug_factory import config
    home = os.path.expanduser("~/projects")
    if not pid or pid == DEFAULT:
        out = [{"repo": config.PVSIGNAL_REPO, "env": "PVSIGNAL_PATH", "default": config.PVSIGNAL_PATH, "role": "backend"},
               {"repo": config.PVSNG_REPO, "env": "PVSNG_PATH", "default": config.PVSNG_PATH, "role": "frontend"}]
        return out + [{"repo": p["repo"], "env": p.get("path_env", ""), "default": p["path"], "role": "plugin"}
                      for p in getattr(config, "PLUGIN_REPOS", []) or []]
    repos = load(pid).get("repos") or {}
    out = []
    for role in ("backend", "frontend"):
        spec = repos.get(role) or {}
        if spec.get("repo"):
            out.append({"repo": spec["repo"], "env": spec.get("path_env", ""), "role": role,
                        "default": _path(spec, os.path.join(home, spec["repo"]))})
    for spec in repos.get("plugins") or []:
        if spec.get("repo"):
            out.append({"repo": spec["repo"], "env": spec.get("path_env", ""), "role": "plugin",
                        "default": _path(spec, os.path.join(home, spec["repo"]))})
    return out
