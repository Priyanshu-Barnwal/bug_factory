"""The seven analysis fields of a PVS bug, written in the team's format (reference: PVS-106743, PVS-105762).

    RCA                         numbered "Why …?" (bold) + answer; a rule; bold "Val RCA"; numbered validation whys
    Corrective Action           the code fix (intro + points); a rule; bold "Val CA"; standard sentence
    Preventive Actions          one line per action; a rule; bold "Val PA"; standard sentence
    Impact Analysis             "<Level>:" + scope; "User-visible change: …"; "Areas to regress: …"
    Application Design Impact   "<Level>:"; what changed in the design; performance line
    DB Impact                   DB change (or none, and why); performance line
    Impact on Legacy Data       one sentence

The content comes from the fixer's (or finalise's) `jira_fields` object; this module only renders and writes.
A field is written when it is empty, or when it still holds exactly what the factory wrote last time
(logs/jira_fields_<KEY>.json). Anything a person wrote is left alone.

CLI (used by the finalise stage):  python -m pvs_bug_factory.integrations.jira_fields --ticket PVS-1 --file f.json [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from pathlib import Path

import requests

from pvs_bug_factory import config

logger = logging.getLogger(__name__)

FIELDS = {
    "rca": config.JIRA_FIELD_RCA,                       # customfield_11906
    "corrective_action": config.JIRA_FIELD_CA,          # customfield_11850
    "preventive_actions": config.JIRA_FIELD_PA,         # customfield_11898
    "impact_analysis": "customfield_11851",
    "application_design_impact": "customfield_11977",
    "db_impact": "customfield_11978",
    "legacy_data_impact": "customfield_12199",
}
VAL_CA = "Scenarios have been thoroughly tested in the ongoing release."
VAL_PA = "Multiple scenarios will be added to the regression suite in the upcoming feature release."
LEVELS = ("Low", "Medium", "High")
_STATE_DIR = Path(__file__).resolve().parent.parent / "logs"


# ─── ADF building blocks ───────────────────────────────────────────────────────
def _t(text: str, bold: bool = False) -> dict:
    n = {"type": "text", "text": text}
    if bold:
        n["marks"] = [{"type": "strong"}]
    return n


def _p(*parts) -> dict:
    content = []
    for x in parts:
        if x is None or x == "":
            continue
        content.append({"type": "hardBreak"} if x == "<br>" else (_t(x) if isinstance(x, str) else x))
    return {"type": "paragraph", "content": content}


def _doc(*blocks) -> dict:
    return {"type": "doc", "version": 1, "content": [b for b in blocks if b]}


def _rule() -> dict:
    return {"type": "rule"}


def _whys(items: list) -> dict | None:
    rows = [i for i in items or [] if isinstance(i, dict) and (i.get("q") or "").strip()]
    if not rows:
        return None
    return {"type": "orderedList", "attrs": {"order": 1}, "content": [
        {"type": "listItem", "content": [_p(_t(r["q"].strip(), True), "<br>", (r.get("a") or "").strip())]}
        for r in rows]}


def _bullets(items: list) -> dict | None:
    rows = [str(i).strip() for i in items or [] if str(i).strip()]
    if not rows:
        return None
    return {"type": "bulletList", "content": [{"type": "listItem", "content": [_p(r)]} for r in rows]}


def _level(v: str) -> str:
    v = (v or "").strip().capitalize()
    return v if v in LEVELS else "Low"


def _clean(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()


# ─── renderers, one per field ──────────────────────────────────────────────────
def render(jf: dict) -> dict:
    """{field id: ADF doc} for every field the jira_fields object fills, in the active product's format
    (config.JIRA_FIELD_FORMAT: "pvs_team" = PVS-106743 layout, "pvcm" = PVCM team layout)."""
    if getattr(config, "JIRA_FIELD_FORMAT", "pvs_team") == "pvcm":   # the PVCM team's layout lives in its pack
        from pvs_bug_factory.products.pvcm.jira_fields import render_pvcm
        return render_pvcm(jf)
    out = {}
    rca = _whys(jf.get("rca"))
    if rca:   # val_rca: validation whys, or one statement (e.g. "NA since it is an enhancement bug.")
        val = _p(_clean(jf["val_rca"])) if isinstance(jf.get("val_rca"), str) and _clean(jf["val_rca"]) \
            else _whys(jf.get("val_rca"))
        out[FIELDS["rca"]] = _doc(rca, *( [_rule(), _p(_t("Val RCA", True)), val] if val else []))
    ca = jf.get("corrective_action") or {}
    if isinstance(ca, str):
        ca = {"summary": ca}
    if _clean(ca.get("summary")) or ca.get("points"):
        out[FIELDS["corrective_action"]] = _doc(
            _p(_clean(ca.get("summary")) or "Code fix has been done to implement following points:"),
            _bullets(ca.get("points")), _rule(), _p(_t("Val CA", True)), _p(_clean(jf.get("val_ca")) or VAL_CA))
    pa = [x for x in (jf.get("preventive_actions") or []) if _clean(x)]
    if isinstance(jf.get("preventive_actions"), str):
        pa = [jf["preventive_actions"]]
    if pa:
        out[FIELDS["preventive_actions"]] = _doc(*[_p(_clean(x)) for x in pa], _rule(), _p(_t("Val PA", True)),
                                                 _p(_clean(jf.get("val_pa")) or VAL_PA))
    ia = jf.get("impact_analysis") or {}
    if _clean(ia.get("scope")):
        out[FIELDS["impact_analysis"]] = _doc(
            _p(f"{_level(ia.get('level'))}:", "<br>", f"Scope: {_clean(ia['scope'])}"),
            _p(f"User-visible change: {_clean(ia.get('user_visible_change'))}") if _clean(ia.get("user_visible_change")) else None,
            _p(f"Areas to regress: {_clean(ia.get('areas_to_regress'))}") if _clean(ia.get("areas_to_regress")) else None,
            _p(_clean(ia.get("notes"))) if _clean(ia.get("notes")) else None)
    ad = jf.get("application_design_impact") or {}
    if _clean(ad.get("text")):
        out[FIELDS["application_design_impact"]] = _doc(
            _p(f"{_level(ad.get('level'))}:"), _p(_clean(ad["text"])),
            _p(_clean(ad.get("performance")) or "There is no impact on performance as part of fix of this issue."))
    db = jf.get("db_impact") or {}
    if isinstance(db, str):
        db = {"text": db}
    if _clean(db.get("text")):
        out[FIELDS["db_impact"]] = _doc(
            _p(_clean(db["text"])),
            _p(_clean(db.get("performance")) or "Performance Impact: There is no impact on performance as part of fix of this issue."))
    lg = jf.get("legacy_data_impact")
    if _clean(lg):
        out[FIELDS["legacy_data_impact"]] = _doc(_p(_clean(lg)))
    return out


# ─── write ─────────────────────────────────────────────────────────────────────
def _flat(doc) -> str:
    from pvs_bug_factory.integrations.jira_client import _field_text
    return re.sub(r"\s+", " ", _field_text(doc) or "").strip()


def write(key: str, jf: dict, dry_run: bool = False, force: bool = False) -> dict:
    """Render and write. → {written: [...], kept_existing: [...], missing_in_analysis: [...], error?}
    force=True (a developer asked for this ticket) replaces what is there, after saving it to
    logs/jira_fields_backup_<KEY>_<time>.json."""
    from pvs_bug_factory.integrations.jira_client import _auth, _headers
    docs = render(jf or {})
    names = {v: k for k, v in FIELDS.items()}
    res = {"written": [], "kept_existing": [], "missing_in_analysis": [k for k, v in FIELDS.items() if v not in docs]}
    if not docs:
        return res
    url = f"{config.JIRA_API_V3_URL}/issue/{key.strip()}"
    try:
        cur = requests.get(url, params={"fields": ",".join(docs)}, auth=_auth(), headers=_headers(), timeout=30)
        cur.raise_for_status()
        current = (cur.json() or {}).get("fields", {}) or {}
    except (requests.RequestException, ValueError) as e:
        return {**res, "error": f"could not read the current values ({e}); nothing written"}
    state_f = _STATE_DIR / f"jira_fields_{key}.json"
    try:
        last = json.loads(state_f.read_text())
    except (OSError, ValueError):
        last = {}
    put = {}
    for fid, doc in docs.items():
        now = _flat(current.get(fid))
        if force or not now or now == last.get(fid) or now == _flat(doc):
            put[fid] = doc
        else:
            res["kept_existing"].append(names[fid])
    if dry_run:
        res["written"] = [names[f] for f in put]
        res["dry_run"] = True
        return res
    if put and force:
        import time as _time
        bk = _STATE_DIR / f"jira_fields_backup_{key}_{_time.strftime('%Y%m%d_%H%M%S')}.json"
        bk.write_text(json.dumps({fid: current.get(fid) for fid in put}, indent=1), encoding="utf-8")
        res["backup"] = str(bk)
    if put:
        try:
            r = requests.put(url, json={"fields": put}, auth=_auth(), headers=_headers(), timeout=30)
            r.raise_for_status()
        except requests.RequestException as e:
            body = getattr(getattr(e, "response", None), "text", "")[:300]
            return {**res, "error": f"write failed: {e} {body}"}
        last.update({fid: _flat(doc) for fid, doc in put.items()})
        state_f.write_text(json.dumps(last, indent=1), encoding="utf-8")
        res["written"] = [names[f] for f in put]
    logger.info("[%s] Jira analysis fields written: %s; kept (a person wrote them): %s",
                key, res["written"], res["kept_existing"])
    return res


def main() -> int:
    ap = argparse.ArgumentParser(prog="jira_fields")
    ap.add_argument("--ticket", required=True)
    ap.add_argument("--file", required=True, help="JSON: the jira_fields object")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="replace existing values (a backup is saved first)")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Z][A-Z0-9]+-\d+", a.ticket):
        print(json.dumps({"error": "bad ticket key"}))
        return 2
    jf = json.loads(Path(a.file).read_text())
    jf = jf.get("jira_fields", jf)
    print(json.dumps(write(a.ticket, jf, a.dry_run, a.force), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
