"""PV Case Management's layout for the seven Jira analysis fields (ported from the PVCM Bug Factory,
integrations/adf.py). Selected by `jira.field_format: pvcm` in products/pvcm/product.yml; the engine's
integrations/jira_fields.py builds the ADF and writes the fields."""
from __future__ import annotations

from pvs_bug_factory.integrations.jira_fields import FIELDS, _clean, _doc, _level, _p, _t

# Paragraphs only; an empty paragraph separates items; bold only on the 5-Whys questions; no lists,
# headings or Val sections. Design / DB use the PVCM team's fixed sentences when nothing changed.
_PVCM_APP_DESIGN = ("The implemented changes pertain solely to the application use cases "
                    "and do not encompass any alterations to the Application Design.")
_PVCM_DB = ("The implemented changes pertain solely to the application use cases "
            "and do not encompass any alterations to the DB.")


def _pvcm_paras(texts: list) -> dict:
    nodes = []
    for i, t in enumerate(x for x in texts if _clean(x)):
        if i:
            nodes.append({"type": "paragraph"})
        nodes.append(_p(_clean(t)))
    return _doc(*nodes)


def _no_change(text) -> bool:
    return not _clean(text) or _clean(text).lower().startswith(("no ", "none", "not "))


def render_pvcm(jf: dict) -> dict:
    out = {}
    whys = [r for r in jf.get("rca") or [] if isinstance(r, dict) and _clean(r.get("q"))]
    if whys:
        nodes = []
        for i, r in enumerate(whys):
            if i:
                nodes.append({"type": "paragraph"})
            nodes += [_p(_t(_clean(r["q"]), True)), _p(_clean(r.get("a")))]
        out[FIELDS["rca"]] = _doc(*nodes)
    ca = jf.get("corrective_action") or {}
    if isinstance(ca, str):
        ca = {"summary": ca}
    paras = ([ca.get("summary")] if _clean(ca.get("summary")) else []) + list(ca.get("points") or [])
    if paras:
        out[FIELDS["corrective_action"]] = _pvcm_paras(
            paras + ([f"Implemented via PR: {jf['pr_url']}"] if jf.get("pr_url") else []))
    pa = jf.get("preventive_actions") or []
    if isinstance(pa, str):
        pa = [pa]
    if any(_clean(x) for x in pa):
        out[FIELDS["preventive_actions"]] = _pvcm_paras(pa)
    ia = jf.get("impact_analysis") or {}
    if _clean(ia.get("scope")):
        assess = _clean(ia.get("user_visible_change")) or _clean(ia.get("scope"))
        out[FIELDS["impact_analysis"]] = _pvcm_paras([f"Impact: {_level(ia.get('level'))} - {assess.rstrip('.')}.",
                                                      f"The Impact is limited to {_clean(ia['scope']).rstrip('.')}."])
    ad = jf.get("application_design_impact") or {}
    out[FIELDS["application_design_impact"]] = _pvcm_paras(
        ["Impact: No Impact", _PVCM_APP_DESIGN] if _no_change(ad.get("text"))
        else [f"Impact: {_level(ad.get('level'))}", ad.get("text")])
    db = jf.get("db_impact") or {}
    if isinstance(db, str):
        db = {"text": db}
    out[FIELDS["db_impact"]] = _pvcm_paras(["Impact: No Impact", _PVCM_DB] if _no_change(db.get("text"))
                                           else ["Impact: Medium", db.get("text")])
    lg = jf.get("legacy_data_impact")
    if _clean(lg):
        out[FIELDS["legacy_data_impact"]] = _pvcm_paras(
            ["Impact: No Impact" if _no_change(lg) else "Impact: Existing data affected", lg])
    return out
