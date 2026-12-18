"""Test tab backend: batches on the BQA tester, sign-in, approvals, evidence posting.

Moved out of webui/server.py; the server re-exports these names for its request handlers."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

from pathlib import Path
from pvs_bug_factory import config as _cfg
from pvs_bug_factory.core import platform_util as _plat



# ─────────────────────────────── Test tab (developer retest) ───────────────────────────────
from pvs_bug_factory.products.pvs.tester import retest as _retest   # noqa: E402

_CDP = "http://127.0.0.1:9222"


def _cdp_alive() -> bool:
    try:
        with urllib.request.urlopen(_CDP + "/json/version", timeout=2) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def _test_running() -> dict:
    c = _db()
    rows = c.execute("SELECT id, pid FROM runs WHERE mode='test' AND status='running'").fetchall()
    c.close()
    for rid, pid in rows:
        if pid and _pid_alive(pid):
            return {"run": rid, "pid": pid}
    return {}


def _test_start(b: dict) -> dict:
    inp = (b.get("input") or "").strip()
    if not inp:
        return {"ok": False, "error": "Enter ticket keys or a JQL query."}
    prob = _retest.tester_problem()
    if prob:
        return {"ok": False, "error": prob}
    try:
        info = _retest.resolve_env(b.get("env") or "")
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    if not _cdp_alive():
        return {"ok": False, "error": "The verification browser is not running. Select Sign in, sign in to the "
                                      "environment, and then start verification."}
    busy = _test_running()
    if busy:
        return {"ok": False, "error": f"Verification batch #{busy['run']} is still in progress. Batches run one at a "
                                      "time because they share the signed-in verification browser."}
    hard = bool(b.get("hard"))
    c = _db()
    rid = c.execute("INSERT INTO runs(created,input,mode,env_url,status) VALUES(?,?, 'test', ?, 'running')",
                    (time.time(), f"test {info['name']}{' HARD' if hard else ''}: {inp[:300]}", info["url"])).lastrowid
    c.commit()
    _retest.save_meta(rid, {"run": rid, "input": inp, "env_input": b.get("env"), "hard": hard,
                            "model": (b.get("model") or "").strip() or _cfg.TEST_MODEL,
                            "max_usd": _cfg.TEST_MAX_USD_PER_BUG,
                            "include_not_deployed": bool(b.get("include_not_deployed")), "created": time.time()})
    logfile = str(_LOGS_DIR / f"webui_run_{rid}.log")
    lf = open(logfile, "w")
    env = dict(os.environ, PYTHONPATH=str(_PROJECTS_DIR) + os.pathsep + os.environ.get("PYTHONPATH", ""),
               PYTHONUNBUFFERED="1")
    p = subprocess.Popen([sys.executable, "-m", "pvs_bug_factory.products.pvs.tester.batch", str(rid)],
                         cwd=str(_PROJECTS_DIR), stdout=lf, stderr=subprocess.STDOUT, env=env, start_new_session=True)
    c.execute("UPDATE runs SET pid=?, logfile=? WHERE id=?", (p.pid, logfile, rid))
    c.commit(); c.close()
    return {"ok": True, "run": rid, "env": info["name"], "url": info["url"], "hard": hard}


def _test_batches(limit: int = 20) -> list:
    c = _db()
    rows = c.execute("SELECT id, created, status, pid FROM runs WHERE mode='test' ORDER BY id DESC LIMIT ?",
                     (limit,)).fetchall()
    c.close()
    out = []
    for rid, created, status, pid in rows:
        m = _retest.batch_meta(rid)
        if not m:            # not a Test-tab batch (an older 'test' row)
            continue
        running = status == "running" and pid and _pid_alive(pid)
        since = m.get("started") or created
        res = []
        for k in m.get("keys", []):
            fx = (m.get("fix_on_env") or {}).get(k, {})
            tri = m.get("triage") or {}
            if k not in (m.get("runnable") or []) and m.get("runnable") is not None:
                why = ("fix not on this build" if fx.get("state") == "not_deployed" else
                       "needs a test plan" if k in tri.get("needs_plan", []) else
                       "not testable from the ticket" if k in tri.get("not_testable", []) else "not run")
                res.append({"key": k, "verdict": "NOT RUN", "reason": why, "fix_on_env": fx})
                continue
            r = _retest.result(k, since)
            r["fix_on_env"] = fx
            res.append(r)
        out.append({"run": rid, "created": created, "running": bool(running), "error": m.get("error"),
                    "env": m.get("env_name") or m.get("env_input"),
                    "url": m.get("url"), "hard": m.get("hard"), "input": m.get("input"), "deployed": m.get("deployed"),
                    "results": res})
    return out


def _test_find(ticket: str, run: int | None) -> tuple:
    """(meta, result) for the ticket in `run`, else in the newest batch that tested it."""
    c = _db()
    ids = [x[0] for x in c.execute("SELECT id FROM runs WHERE mode='test' ORDER BY id DESC LIMIT 50")]
    c.close()
    for rid in ([int(run)] if run else []) + ids:
        m = _retest.batch_meta(rid)
        if ticket in m.get("keys", []):
            return m, _retest.result(ticket, m.get("started") or m.get("created") or 0)
    return {}, {}


def _test_post(ticket: str, run) -> dict:
    m, r = _test_find(ticket, run)
    if not r.get("run_dir") or r.get("verdict") not in ("VERIFIED", "NOT VERIFIED"):
        return {"ok": False, "error": f"{ticket} has no result that can be posted. Only Passed and Failed results are posted to Jira."}
    return _retest.post(ticket, r["run_dir"], f"Developer approved posting in the Bug Factory Test tab "
                                              f"({time.strftime('%d-%b-%Y %H:%M')})", _retest.build_label(m))


def _test_open(ticket: str, run, what: str) -> dict:
    if _srv._BIND_HOST not in _LOOPBACK:
        return {"ok": False, "error": "This action is available only when Bug Factory is accessed on this computer."}
    _, r = _test_find(ticket, run)
    path = r.get("evidence") if what == "doc" else r.get("run_dir")
    if not path or not Path(path).exists():
        return {"ok": False, "error": "No evidence is available yet."}
    _plat.open_path(path)
    return {"ok": True, "path": path}


def _test_signin(env_value: str) -> dict:
    prob = _retest.tester_problem()
    if prob:
        return {"ok": False, "error": prob}
    try:
        info = _retest.resolve_env(env_value)
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    if _cdp_alive():
        try:
            req = urllib.request.Request(_CDP + "/json/new?" + urllib.parse.quote(info["url"], safe=":/?=&"), method="PUT")
            urllib.request.urlopen(req, timeout=5).read()
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": f"The verification browser is running, but a tab could not be opened: {e}"}
        return {"ok": True, "message": f"Opened {info['url']} in the verification browser. Sign in if prompted."}
    tenv = _retest.tester_env(info)
    t = _retest.tester()
    log = open(_LOGS_DIR / "tester_chrome.log", "a")
    subprocess.Popen([str(t / ".venv" / "bin" / "python"), "run_bulk_mac.py", "host", "--env", tenv], cwd=t,
                     stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    return {"ok": True, "message": f"Opened the verification browser on {info['url']}. Sign in once and keep it open."}


def _approvals(pending_only: bool = True) -> list:
    out = []
    for p in sorted(_retest.APPROVALS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:50]:
        try:
            a = json.loads(p.read_text())
        except (OSError, ValueError):
            continue
        if a.get("status") == "pending" and time.time() - a.get("created", 0) > _cfg.TEST_APPROVAL_TIMEOUT_MIN * 60 + 60:
            a["status"] = "expired"
        if not pending_only or a.get("status") == "pending":
            out.append(a)
    return out


def _approve(aid: str, decision: str) -> dict:
    if _srv._BIND_HOST not in _LOOPBACK:
        return {"ok": False, "error": "Approvals can be given only on this computer."}
    if not re.fullmatch(r"[0-9a-f]{12}", aid or "") or decision not in ("approved", "denied"):
        return {"ok": False, "error": "The request is invalid."}
    p = _retest.APPROVALS_DIR / f"{aid}.json"
    try:
        a = json.loads(p.read_text())
    except (OSError, ValueError):
        return {"ok": False, "error": "The approval request was not found."}
    if a.get("status") != "pending":
        return {"ok": False, "error": f"This request has already been {a.get('status')}."}
    a.update(status=decision, decided=time.time(), decided_by="web UI (localhost)")
    p.write_text(json.dumps(a, indent=1))
    return {"ok": True, "status": decision}


def _test_restore(run) -> dict:
    """Put back the configuration a hard-testing batch changed (also done automatically at the batch's end)."""
    if not run:
        return {"ok": False, "error": "Select a verification batch."}
    env = dict(os.environ, BF_TEST_RUN=str(int(run)))
    r = subprocess.run([str(_retest.HARDTEST_SH), "config-restore", "--all"], capture_output=True, text=True,
                       env=env, timeout=600)
    try:
        return {"ok": r.returncode == 0, **json.loads(r.stdout)}
    except ValueError:
        return {"ok": False, "error": (r.stdout + r.stderr).strip()[-400:]}


# The server's shared state and helpers. Imported LAST so this module loads in either order
# (the server imports this module at its own end); the names are used only when functions run.
from pvs_bug_factory.webui.server import (  # noqa: E402
    _LOGS_DIR,
    _LOOPBACK,
    _PROJECTS_DIR,
    _db,
    _pid_alive,
)
from pvs_bug_factory.webui import server as _srv  # noqa: E402 — _BIND_HOST is set by main() at start-up: read it live
