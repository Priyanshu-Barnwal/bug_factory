"""BQA's functional knowledge of PV Signal, given to the fixing agent.

`products/pvs/knowledge/pvs_functional_kb.md` is BQA's "PV Signal — Functional Knowledge Base" (compiled from Jira
stories and resolved bugs; see products/pvs/knowledge/FUNCTIONAL_KB_SOURCE.md). It says how PVS is MEANT to behave,
which the code-level KBs (origin patterns, learned patterns) do not.

The whole file is ~690KB, so it is never put in a prompt whole:
  - rules_block():    the KB's reading guide + section 4 "Key Business Logic Rules" (~15KB, the same for
                      every ticket, so it goes in the system prompt).
  - ticket_block():   the module(s) the ticket is about, trimmed to the parts relevant to the ticket's
                      wording, plus the list of BQA screen maps (products/pvs/knowledge/objects/*.md). Goes in the task
                      prompt.
The agent can read or grep the full file for anything else (its directory is passed with --add-dir).

Never raises: knowledge is a lead, so a missing or reshaped file just yields "" (logged).

  python -m pvs_bug_factory.products.pvs.functional_kb --selftest
  python -m pvs_bug_factory.products.pvs.functional_kb --preview "summary text" [--base release_7.1.3.3]
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

logger = logging.getLogger("pvs_bug_factory.functional_kb")

KB_DIR = Path(__file__).resolve().parent / "knowledge"
KB_FILE = KB_DIR / "pvs_functional_kb.md"
OBJ_DIR = KB_DIR / "objects"

MODULE_CAP = 24000          # chars of one module slice
SECOND_MODULE_RATIO = 0.6   # a 2nd module is added when it scores at least this share of the top one
MAX_LINES = 20              # relevant bullets / bug-fix rows kept per filtered subsection

# Module heading (without its emoji) -> terms that point a ticket at it. Matched as whole words,
# case-insensitive; the summary counts 3x the description.
MODULE_TERMS = {
    "Alert Configuration & Execution": [
        "alert configuration", "configuration", "schedule", "scheduled", "scheduler", "execution",
        "executed", "execute", "run", "rerun", "save & run", "update & run", "admc", "data mining",
        "adhoc data mining", "adhoc dm", "dm", "alert criteria", "view alerts", "date range", "master", "child alert",
        "copy alert", "import configuration", "product selection", "event selection"],
    "ICR / Qualitative Review": [
        "icr", "qualitative", "individual case", "single case", "case review", "case detail",
        "case details", "case series", "singlecasealert", "case form", "narrative"],
    "Aggregate / Quantitative Review": [
        "aggregate", "quantitative", "pec", "pecs", "secondary view", "horizontal", "new count",
        "cumulative", "aggregatecasealert", "drill down", "drilldown", "counts"],
    "Signal Management": [
        "signal", "signals", "validated signal", "signal summary", "safety observation",
        "safety observations", "topic", "safety topic", "rmm", "assessment", "meeting", "validatedsignal",
        "signal details", "adhoc observation", "observation"],
    "Business Rules": [
        "business rule", "business rules", "business configuration", "rule", "auto disposition",
        "auto-disposition", "sub-rule", "threshold"],
    "Disposition & Workflow": [
        "disposition", "dispositions", "workflow", "workflow state", "priority", "justification",
        "review completed", "assigned to", "assignee", "requires review"],
    "Dashboard": ["dashboard", "widget", "widgets", "inbox", "chart", "charts"],
    "Trend Analysis": ["trend", "trend chart", "trend analysis"],
    "AI & GenAI": ["pvone.ai", "pvoneai", "genai", "ai", "llm", "proposed disposition", "chatbot",
                   "ai fields"],
    "User, Security & Multi-tenancy": [
        "user", "users", "group", "groups", "role", "roles", "permission", "permissions", "sso", "saml",
        "login", "logout", "tenant", "tenants", "multi-tenant", "multitenant", "security", "access",
        "ldap", "user group", "csrf", "xss"],
    "Localization & Internationalization": ["japanese", "localization", "localisation", "i18n",
                                            "translation", "locale", "language"],
    "Data Sources & ETL": [
        "etl", "faers", "vaers", "vigibase", "evdas", "jader", "mart", "data source", "data sources",
        "safety db", "data load", "argus", "arisg", "literature", "pubmed"],
    "Scoring & Statistical Algorithms": [
        "ebgm", "prr", "ror", "eb05", "eb95", "dss", "ic", "ic025", "statistic", "statistics",
        "statistical", "score", "scores", "mgps", "chi-square", "chi square", "lambda", "emr"],
    "Export & Reporting": [
        "export", "exports", "report", "reports", "excel", "xlsx", "pdf", "docx", "word", "download",
        "spotfire", "pvr", "pva", "detailed report"],
    "Notifications & Email": ["email", "emails", "e-mail", "notification", "notifications", "mail"],
    "System Configuration & Codelist": [
        "control panel", "app config", "appconfig", "application config", "codelist", "codelists",
        "setting", "settings", "pv admin", "pvadmin", "system configuration", "config key",
        "configuration key", "oob", "out of the box", "fresh install", "fresh build"],
    "Audit & Activity Log": ["audit", "audit log", "audit trail", "activity", "activities", "history",
                             "activity log"],
    "Performance & Technical Infra": [
        "performance", "slow", "timeout", "time out", "memory", "heap", "spinning", "loading",
        "not loading", "hangs", "outofmemory", "cpu", "latency"],
}

_STOP = set("""
the and for with that this from into when then than have has had not but are was were will shall
should would could can able also only same other more most some such each every which what where
while there their they them been being after before over under between about above below through
alert alerts screen page user value values field fields data issue issues error errors expected
actual result steps step click clicked open opened displayed display showing shown shows show
getting get gets working work works able unable please check checked new existing records record
""".split())

_KEEP_WHOLE = ("how it works today", "regression hotspots", "data, db")
_FILTERED = ("capabilities and business rules", "behaviour changed or clarified by bug fixes")
_IN_PROGRESS = "7.6 — in progress"


def _read() -> str:
    try:
        return KB_FILE.read_text(encoding="utf-8")
    except OSError as e:
        logger.warning("functional KB not available: %s", e)
        return ""


def _release_at_least(base: str, floor: tuple) -> bool:
    m = re.match(r"release_(\d+)\.(\d+)", base or "")
    return bool(m) and (int(m.group(1)), int(m.group(2))) >= floor


def _section(text: str, heading_re: str) -> str:
    """Text of the first `## ` section whose heading matches heading_re, up to the next `## `."""
    m = re.search(rf"^## {heading_re}.*$", text, re.M)
    if not m:
        return ""
    nxt = re.search(r"^## ", text[m.end():], re.M)
    return text[m.start(): m.end() + nxt.start()] if nxt else text[m.start():]


def _modules(text: str) -> dict:
    """Module name (emoji stripped) -> its `### ` block, from section 3."""
    sec = _section(text, r"3\. Module Knowledge Base")
    out = {}
    parts = re.split(r"^### ", sec, flags=re.M)[1:]
    for p in parts:
        title = p.split("\n", 1)[0]
        name = re.sub(r"^[^A-Za-z]+", "", title).strip()
        out[name] = "### " + p
    return out


def rules_block() -> str:
    """Reading guide + Key Business Logic Rules, for the system prompt. "" when unavailable."""
    text = _read()
    if not text:
        return ""
    guide = ""
    m = re.search(r"\*\*How to read this KB\*\*(.*?)^---", text, re.S | re.M)
    if m:
        guide = "**How to read this KB**" + m.group(1).rstrip()
    rules = _section(text, r"4\. Key Business Logic Rules").strip()
    if not rules:
        logger.warning("functional KB: section 4 not found; rules block skipped")
        return ""
    return (
        "# PVS functional knowledge — intended behaviour (BQA KB, compiled from Jira)\n\n"
        f"Full KB: {KB_FILE} (read-only reference; grep it for a module, screen, config key or PVS key). "
        "It describes what the product is MEANT to do, story by story. It is NOT verified against code: "
        "the code decides what actually happens, and the KB is a lead for intent and for the stories/bugs "
        "behind a rule.\n\n"
        f"{guide}\n\n{rules}\n"
    )


def _terms(ticket: dict) -> tuple:
    summary = (ticket.get("summary") or "").lower()
    desc = (ticket.get("description") or "")[:6000].lower()
    words = lambda s: {w for w in re.findall(r"[a-z][a-z0-9.\-]{3,}", s) if w not in _STOP}
    return summary, desc, words(summary), words(desc) - words(summary)


def score_modules(ticket: dict, names: list) -> list:
    """[(score, name)] best first, for module names present in the KB."""
    summary, desc, _, _ = _terms(ticket)
    scored = []
    for name in names:
        terms = MODULE_TERMS.get(name, [])
        s = 0
        for t in terms:
            pat = rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])"
            s += 3 * len(re.findall(pat, summary)) + min(len(re.findall(pat, desc)), 5)
        scored.append((s, name))
    return sorted(scored, key=lambda x: -x[0])


def _relevant(lines: list, sum_terms: set, desc_terms: set) -> list:
    """Bullets / table rows that share the ticket's wording, best MAX_LINES, original order kept.

    Words are weighted by rarity across the subsection (idf): "signal" in Signal Management is
    everywhere and weighs ~0, "spinning" or "observation" weighs a lot. Summary words count double.
    A line needs two distinct matching words, or one rare summary word, to be kept."""
    import math
    lows = [ln.lower() for ln in lines]
    n = len(lows) or 1
    def idf(t):
        df = sum(bool(re.search(rf"(?<![a-z]){re.escape(t)}", low)) for low in lows)
        return math.log((n + 1) / (df + 1)) if df else 0.0
    weights = {t: 2 * idf(t) for t in sum_terms}
    weights.update({t: idf(t) for t in desc_terms if t not in weights})
    weights = {t: w for t, w in weights.items() if w > 0.7}       # drop words in about half the lines
    ranked = []
    for i, low in enumerate(lows):
        hits = [t for t in weights if re.search(rf"(?<![a-z]){re.escape(t)}", low)]
        s = sum(weights[t] for t in hits)
        if len(hits) >= 2 or (hits and hits[0] in sum_terms and s >= 4):
            ranked.append((s, i))
    keep = sorted(i for _, i in sorted(ranked, key=lambda x: -x[0])[:MAX_LINES])
    return [lines[i] for i in keep]


def _slice_module(block: str, ticket: dict, base_branch: str) -> str:
    _, _, sum_terms, desc_terms = _terms(ticket)
    head, *subs = re.split(r"^(?=#### )", block, flags=re.M)
    out = [head.rstrip()]
    for sub in subs:
        title = sub.split("\n", 1)[0][5:].strip()
        low = title.lower()
        if low.startswith(_IN_PROGRESS.lower()):
            if base_branch and not _release_at_least(base_branch, (7, 6)):
                out.append(f"#### {title}\n_(omitted: base branch {base_branch} predates 7.6; "
                           "this is 7.6 scope)_")
                continue
            out.append(sub.rstrip())
        elif any(low.startswith(k) for k in _KEEP_WHOLE):
            out.append(sub.rstrip())
        elif any(low.startswith(k) for k in _FILTERED):
            body = sub.split("\n")[1:]
            items = [ln for ln in body if ln.startswith(("- ", "| ")) and not ln.startswith(("|---", "| Current"))]
            hdr = [ln for ln in body if ln.startswith(("| Current", "|---"))]
            rel = _relevant(items, sum_terms, desc_terms)
            note = (f"_({len(rel)} of {len(items)} entries kept: those sharing the ticket's wording; "
                    "grep the full KB for the rest)_")
            out.append("\n".join([f"#### {title}", note] + (hdr if rel and hdr else []) + rel))
        else:
            out.append(sub.rstrip())
    text = "\n\n".join(p for p in out if p)
    if len(text) > MODULE_CAP:
        text = text[:MODULE_CAP].rsplit("\n", 1)[0] + "\n\n_(module slice cut to fit; see the full KB)_"
    return text


def screen_maps() -> str:
    """One line per BQA screen map: file, screen, URL."""
    rows = []
    for f in sorted(OBJ_DIR.glob("*.md")):
        try:
            t = f.read_text(encoding="utf-8")
        except OSError:
            continue
        title = t.split("\n", 1)[0].lstrip("# ").strip()
        m = re.search(r"^\| URL \| (.*?) \|\s*$", t, re.M)
        url = re.sub(r"\s+", " ", m.group(1))[:110] if m else ""
        rows.append(f"- `{f.name}`: {title} — {url}")
    if not rows:
        return ""
    return (f"## BQA screen maps ({OBJ_DIR})\n"
            "Each map gives a screen's URL, element ids and labels, and its \"Source files used\" "
            "(GSP/JS/controller/Angular paths). When the ticket names a screen, read its map to go "
            "straight to the right files. Built from release_7.6 @3b7c034a3a: on other branches "
            "confirm each path exists.\n" + "\n".join(rows))


def ticket_block(ticket: dict, base_branch: str = "") -> str:
    """Task-prompt block: the relevant module slice(s) + screen maps. "" when the KB is unavailable."""
    text = _read()
    if not text:
        return ""
    mods = _modules(text)
    if not mods:
        logger.warning("functional KB: no modules parsed; ticket block skipped")
        return ""
    scored = score_modules(ticket, list(mods))
    top = scored[0][0]
    picked = [n for s, n in scored[:2] if s > 0 and s >= (top * SECOND_MODULE_RATIO if n != scored[0][1] else 0)]
    parts = ["\n\n## Intended behaviour for this ticket (BQA functional KB — a lead, verify in code)\n"
             "Use this to check what the product is meant to do before changing a rule: which story set "
             "the behaviour, and whether a later bug fix changed it (later bug fix > later story > earlier "
             "story). If the ticket's Expected Result CONTRADICTS the KB (or a CSD), do not silently pick "
             "one: implement what the evidence supports and state the conflict, with the KB's PVS keys, "
             "in your RCA and exit block."]
    if picked:
        logger.info("functional KB modules for %s: %s", ticket.get("key"),
                    ", ".join(f"{n} ({s})" for s, n in scored[:2] if n in picked))
        parts += [_slice_module(mods[n], ticket, base_branch) for n in picked]
    else:
        parts.append("_No module matched the ticket's wording. Module list: "
                     + "; ".join(mods) + f". Grep {KB_FILE} for the screen or feature._")
    maps = screen_maps()
    if maps:
        parts.append(maps)
    return "\n\n".join(parts) + "\n"


def _selftest() -> int:
    text = _read()
    assert text, f"missing {KB_FILE}"
    mods = _modules(text)
    missing = set(MODULE_TERMS) - set(mods)
    assert not missing, f"module headings changed; not found: {sorted(missing)}"
    assert "Key Business Logic Rules" in rules_block(), "section 4 not found"
    for mod in mods.values():
        assert "#### Behaviour changed or clarified by bug fixes" in mod or "Localization" in mod, \
            "sub-headings changed"
    cases = {
        "AdHoc DM Advance Filter not loading": "Alert Configuration & Execution",
        "Signal Summary - Opening safety observations within a safety topic is very slow": "Signal Management",
        "DSS Score and Rationale should be disabled on fresh install": "Scoring & Statistical Algorithms",
        "Disposition change does not update the workflow log": "Disposition & Workflow",
        "Export to Excel misses the PRR column in aggregate review": "Export & Reporting",
    }
    for summary, want in cases.items():
        got = [n for s, n in score_modules({"summary": summary}, list(mods)) if s > 0][:2]
        assert want in got, f"{summary!r}: expected {want}, got {got}"
    b = ticket_block({"key": "T-1", "summary": "AdHoc DM Advance Filter not loading"}, "release_7.1.3.3")
    assert "omitted: base branch release_7.1.3.3" in b and len(b) < 60000, len(b)
    print(f"ok: {len(mods)} modules, rules {len(rules_block())} chars, sample block {len(b)} chars, "
          f"{len(list(OBJ_DIR.glob('*.md')))} screen maps")
    return 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--preview", metavar="SUMMARY")
    ap.add_argument("--description", default="")
    ap.add_argument("--base", default="")
    a = ap.parse_args()
    if a.selftest:
        raise SystemExit(_selftest())
    if a.preview:
        print(ticket_block({"key": "PREVIEW", "summary": a.preview, "description": a.description}, a.base))
