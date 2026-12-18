"""
Base branch per ticket, from its Jira fix version.

Rule: fix version X → origin/release_X (7.6 → release_7.6, 7.1.4 → release_7.1.4).
  - An explicit --base (CLI, or the Base field in the web UI) wins, with a warning
    when it disagrees with the fix version.
  - Several fix versions → the LOWEST one that has a release branch: the fix lands on
    the oldest line and is merged forward; the others are reported so they get it.
  - A version with no branch of its own falls back to its nearest parent line
    (7.6.1 → release_7.6) before giving up.
  - No usable fix version → config.DEFAULT_BASE_BRANCH (the Settings fallback).
  - config.BASE_FROM == "reported_then_fix" (PVR): the Reported Version field (where the
    bug was SEEN) is tried first, then the fix version, then the fallback.
Plugin repos keep their own bases (config.PLUGIN_REPOS); this is pvsignal/pvs-ng only.
"""

from __future__ import annotations

import logging
import re
import subprocess

from pvs_bug_factory.core.product import cfg as config   # per-request product in the web UI

logger = logging.getLogger("pvs_bug_factory.base_branch")

_VERSION_RE = re.compile(r"\d+(?:\.\d+)+")
_BRANCHES: set | None = None


def _remote_release_branches() -> set:
    """release_* heads on pvsignal's origin, read once per process (ls-remote, no fetch)."""
    global _BRANCHES
    if _BRANCHES is None:
        r = subprocess.run(["git", "ls-remote", "--heads", "origin", "release_*"],
                           cwd=config.PVSIGNAL_PATH, capture_output=True, text=True, timeout=60)
        _BRANCHES = {ln.split("refs/heads/", 1)[1] for ln in r.stdout.splitlines() if "refs/heads/" in ln}
        if r.returncode != 0 or not _BRANCHES:
            logger.warning("could not list release branches on origin (%s)", r.stderr.strip()[:200])
    return _BRANCHES


def _versions(names: list) -> list:
    """Numeric versions from fix-version names, lowest first ("7.6", "PVS 7.1.4" → 7.1.4, 7.6)."""
    found = {m.group(0) for n in names or [] for m in [_VERSION_RE.search(str(n))] if m}
    return sorted(found, key=lambda v: tuple(int(p) for p in v.split(".")))


def _branch_for(version: str, branches: set) -> str:
    parts = version.split(".")
    while len(parts) >= 2:
        cand = "release_" + ".".join(parts)
        if cand in branches:
            return cand
        parts = parts[:-1]
    return ""


def for_ticket(ticket: dict, explicit: str = "") -> tuple:
    """(base, note) for one ticket. `note` explains the choice for the run log; it also
    names any other fix versions, so they are not forgotten."""
    if config.BASE_FROM == "reported_then_fix" and not explicit:
        reported = _versions(ticket.get("reported_versions") or [])
        if reported:
            branches = _remote_release_branches()
            for v in reported:
                picked = _branch_for(v, branches)
                if picked:
                    note = f"reported version {v}"
                    if picked != f"release_{v}":
                        note += f" (no release_{v} on origin: nearest parent line)"
                    fixes = _versions(ticket.get("fix_versions") or [])
                    if fixes:
                        note += f"; fix version(s) {', '.join(fixes)}: merge forward / port there"
                    return picked, note
            logger.warning("[%s] reported version(s) %s have no release branch on origin; "
                           "trying fix version", ticket.get("key"), ", ".join(reported))
    names = ticket.get("fix_versions") or []
    versions = _versions(names)
    branches = _remote_release_branches() if names else set()
    picked, by_version, exact_name = "", "", ""
    # A client line with its own branch wins over its numeric version ("6.1 Medwatch" →
    # release_6.1_Medwatch, not release_6.1). Plain versions ("7.6") never match here.
    for name in names:
        cand = "release_" + re.sub(r"\s+", "_", str(name).strip())
        if not re.fullmatch(r"release_[\d.]+", cand) and cand in branches:
            picked, by_version = cand, str(name).strip()
            exact_name = by_version
            break
    for v in ([] if picked else versions):
        picked = _branch_for(v, branches)
        if picked:
            by_version = v
            break
    others = [v for v in versions if v != by_version and not (exact_name and v in _versions([exact_name]))]

    if explicit:
        note = f"--base {explicit} given"
        if picked and picked != explicit:
            note += f" (fix version {by_version} would choose {picked})"
            logger.warning("[%s] base %s overrides fix version %s → %s",
                           ticket.get("key"), explicit, by_version, picked)
        return explicit, note
    if picked:
        note = f"fix version {by_version}"
        if exact_name:
            note += " (its own branch)"
        elif picked != f"release_{by_version}":
            note += f" (no release_{by_version} on origin: nearest parent line)"
        if others:
            note += f"; also fix version(s) {', '.join(others)}: merge forward / port there"
        return picked, note
    if versions:
        note = f"fix version(s) {', '.join(versions)} have no release branch on origin; fallback"
        logger.warning("[%s] %s → %s", ticket.get("key"), note, config.DEFAULT_BASE_BRANCH)
    else:
        note = "no fix version on the ticket; fallback"
    return config.DEFAULT_BASE_BRANCH, note
