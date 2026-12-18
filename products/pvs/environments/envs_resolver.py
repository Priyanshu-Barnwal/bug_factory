"""
Resolve a ticket's environment to credentials from ~/.pvsignal/envs.yml (Route A).

Matches the DNS URL(s) in a ticket's Environment field against the `dns_urls` list
of each entry, and exposes the matched env's Postgres / Oracle / SSH / UI blocks to
the read-only evidence tools. If the file is absent or nothing matches, callers
degrade to Route B — nothing here raises on a missing file.

SAFETY: this module only *reads and returns* credential structures; it never logs
or prints passwords, and the connectors it feeds are read-only.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from pvs_bug_factory import config

logger = logging.getLogger("pvs_bug_factory.envs")


def load_envs() -> list:
    """Load environment entries from the envs.yml file. Returns [] if missing/invalid."""
    path = Path(config.ENVS_YML_PATH)
    if not path.is_file():
        logger.info("no envs.yml at %s — Route A unavailable, using Route B", path)
        return []
    try:
        import yaml  # optional dep; only needed for Route A
    except ImportError:
        logger.warning("pyyaml not installed — Route A disabled")
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        logger.error("envs.yml parse error: %s", e)
        return []
    return data.get("environments", []) or []


def _hosts_in(text: str) -> set:
    """Extract hostnames from a ticket Environment field (URLs or bare hosts)."""
    if not text:
        return set()
    hosts = set(re.findall(r"https?://([^/\s]+)", text))
    hosts |= set(re.findall(r"\b([a-z0-9][a-z0-9.-]+\.rxlogix\.com)\b", text, re.I))
    return {h.lower() for h in hosts}


def match_env(environment_field: str) -> dict | None:
    """Return the env entry whose dns_urls match the ticket's environment, or None."""
    ticket_hosts = _hosts_in(environment_field)
    if not ticket_hosts:
        return None
    for env in load_envs():
        for url in env.get("dns_urls", []) or []:
            for h in _hosts_in(url) or {url.lower()}:
                if h in ticket_hosts:
                    logger.info("ticket env matched envs.yml entry '%s'", env.get("name"))
                    return env
    return None


def route_a_available_for(environment_field: str) -> bool:
    """True only if a real env entry with at least one usable evidence block matches."""
    env = match_env(environment_field)
    if not env:
        return False
    return any(k in env for k in ("postgres", "oracle_sources", "ssh", "ui_credentials"))
