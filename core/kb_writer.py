"""
Institutional learning — append a reusable pattern to the KB after a run.

The agent reads the product's knowledge/*.md into its system prompt before every run. This module
closes the loop: when a run discovers a durable symptom→origin pattern (emitted as
`kb_update` in the exit JSON), we append it to the product's learned file (products/<id>/knowledge/) so
EVERY later run sees it and localizes faster. Writes are:

  - LIVE-mode only (dry-run just logs what it would learn),
  - deduped by a stable id (never the same pattern twice),
  - gated by a confidence floor (never learn from a guess),
  - stamped with provenance (source ticket + date + confidence + route),

and kept in a SEPARATE file from the seeded KB so a human can review and prune the
machine-authored half without touching the curated seed.
"""

from __future__ import annotations

import datetime
import logging
import re
from pathlib import Path

from pvs_bug_factory import config

logger = logging.getLogger("pvs_bug_factory.kb")


_HEADER = (
    "# {short} learned patterns (machine-authored — review & prune)\n\n"
    "Appended automatically by Bug Factory when a run finds a reusable "
    "symptom→origin pattern. Each entry names its source ticket and date. These are "
    "AGENT-PROPOSED leads: strong, but still verify against current code before "
    "fixing from them. Delete anything that proves wrong.\n"
)

_SLUG = re.compile(r"[^a-z0-9]+")


def _slug(s: str) -> str:
    return _SLUG.sub("-", (s or "").strip().lower()).strip("-")[:60]


def record(ticket_key: str, exit_json: dict, dry_run: bool = True) -> str | None:
    """If the run proposed a reusable KB entry, append it to the learned KB.

    Returns the id written; 'would:<id>' in dry-run; 'dup:<id>' if already known;
    None if there was nothing (valid) to learn. Never raises into the caller.
    """
    if not config.KB_LEARNING_ENABLED:
        return None
    kb = (exit_json or {}).get("kb_update") or {}
    if not isinstance(kb, dict) or not kb.get("should_update"):
        return None

    pattern = (kb.get("pattern") or "").strip()
    applies = (kb.get("applies_when") or "").strip()
    if not pattern or not applies:
        logger.info("[%s] kb_update present but missing pattern/applies_when — skipped", ticket_key)
        return None

    conf = float((exit_json or {}).get("confidence", 0) or 0)
    if conf < config.KB_MIN_CONFIDENCE:
        logger.info("[%s] kb_update below learn floor (conf %.2f < %.2f) — skipped",
                    ticket_key, conf, config.KB_MIN_CONFIDENCE)
        return None

    return _append(ticket_key, kb, pattern, applies, conf, exit_json.get("route_used") or "", dry_run)


def record_entry(ticket_key: str, entry: dict) -> str | None:
    """Append a KB entry a human approved from the ticket chat. Same format, dedupe and
    provenance as record(), but no confidence floor or learning switch: a person vouched
    for it. `entry` has the kb_update shape: id, title, applies_when, pattern, evidence."""
    entry = entry if isinstance(entry, dict) else {}
    pattern = (entry.get("pattern") or "").strip()
    applies = (entry.get("applies_when") or "").strip()
    if not pattern or not applies:
        return None
    return _append(ticket_key, entry, pattern, applies, 1.0, "chat", False)


def _append(ticket_key: str, kb: dict, pattern: str, applies: str, conf: float,
            route_used: str, dry_run: bool) -> str | None:
    kid = _slug(kb.get("id") or kb.get("title") or pattern[:40])
    if not kid:
        return None

    path = Path(config.KB_DIR) / config.KB_LEARNED_FILE   # the active product's learned KB
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    if f"learned:{kid}" in existing:
        logger.info("[%s] KB already knows '%s' — not duplicating", ticket_key, kid)
        return f"dup:{kid}"

    if dry_run:
        logger.info("[%s] would learn KB pattern '%s' (dry-run, not written)", ticket_key, kid)
        return f"would:{kid}"

    title = (kb.get("title") or kid).strip()
    evidence = (kb.get("evidence") or "").strip()
    route = "A" if route_used.startswith("A_") else ("human-approved in ticket chat" if route_used == "chat" else "B")
    today = datetime.date.today().isoformat()

    block = (
        f"\n\n## {title}   <!-- learned:{kid} -->\n"
        f"_Learned from {ticket_key} · {today} · confidence {conf:.2f} · route {route}_\n\n"
        f"**Applies when:** {applies}\n\n"
        f"{pattern}\n"
    )
    if evidence:
        block += f"\n**Evidence ({ticket_key}):** {evidence}\n"
    block += "\n---"

    try:
        if existing:
            with path.open("a", encoding="utf-8") as f:
                f.write(block)
        else:
            path.write_text(_HEADER.replace("{short}", config.PRODUCT_SHORT) + block, encoding="utf-8")
        logger.info("[%s] KB updated: learned '%s' → %s", ticket_key, kid, path.name)
        # Share it with the team straight away (never fails the run).
        from pvs_bug_factory.core import kb_sync
        kb_sync.sync(config.PRODUCT_ID)
        return kid
    except OSError as e:  # noqa: BLE001
        logger.warning("[%s] KB write failed: %s", ticket_key, e)
        return None

