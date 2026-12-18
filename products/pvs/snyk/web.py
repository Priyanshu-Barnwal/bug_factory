"""Snyk remediation runs started from the web UI.

Moved out of webui/server.py; the server re-exports these names for its request handlers."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time

from pathlib import Path
from pvs_bug_factory import config as _cfg
from pvs_bug_factory.core import platform_util as _plat
from pvs_bug_factory.products.pvs.snyk import remediation as _snyk



# ─────────────────────────────── Snyk remediation ───────────────────────────────
_SNYK_DIR = Path(_cfg.RUN_DIR) / "snyk"           # logs/snyk (same folder as the server's _LOGS_DIR)


def _snyk_launch(product: str, release: str, ticket: str, full_suite: bool = True,
                 auto_audit: bool = True) -> dict:
    """One agent run: scan release_<release> of the product, fix what the application owns, validate,
    open a PR, and report before vs after (core/snyk_remediation.py holds the method). When it opens a
    PR, Audit+Fix runs on it afterwards, like a live ticket run."""
    product, release, ticket = (product or "pvs").strip(), (release or "").strip(), (ticket or "").strip().upper()
    if ticket and not _TICKET_RE.match(ticket):
        return {"ok": False, "error": f"{ticket} is not a valid ticket key."}
    errs = _snyk.precheck(product, release)
    if errs:
        return {"ok": False, "error": "; ".join(errs)}
    c = _db()
    busy = [r for r in c.execute("SELECT id, input, pid FROM runs WHERE mode='snyk' AND status='running'")
            if f"snyk {product} {release}" in (r[1] or "") and r[2] and _pid_alive(r[2])]
    if busy:
        c.close()
        return {"ok": False, "error": f"A remediation run for {product} {release} is already in progress (run #{busy[0][0]})."}
    p = _snyk.PRODUCTS[product]
    rid = c.execute("INSERT INTO runs(created,input,mode,base,product,status,ticket) "
                    "VALUES(?,?, 'snyk', ?,?, 'running', ?)",
                    (time.time(), f"snyk {product} {release}" + (f" {ticket}" if ticket else ""),
                     f"release_{release}", product, ticket or None)).lastrowid
    c.commit()
    work = _SNYK_DIR / str(rid)
    work.mkdir(parents=True, exist_ok=True)
    stamp = int(time.time())
    wt = os.path.join(_plat.temp_root(), f"pvsbf_snyk_{product}_{release}_{stamp}")
    base_wt = wt + "_base"
    subprocess.run(["git", "fetch", "-q", "origin", f"release_{release}"], cwd=p["path"], capture_output=True)
    for w in (wt, base_wt):
        r = subprocess.run(["git", "worktree", "add", "--detach", w, f"origin/release_{release}"],
                           cwd=p["path"], capture_output=True, text=True)
        if r.returncode != 0:
            c.execute("UPDATE runs SET status='failed' WHERE id=?", (rid,)); c.commit(); c.close()
            _snyk_cleanup(p["path"], [wt, base_wt])
            return {"ok": False, "error": "A working copy could not be created: " + r.stderr.strip()[:200]}
    prompt = _snyk.build_prompt(product, release, ticket, wt, str(work), full_suite, base_wt)
    (work / "prompt.md").write_text(prompt)
    logfile = str(_LOGS_DIR / f"webui_run_{rid}.log")
    lf = open(logfile, "w")
    proc = subprocess.Popen(
        [_cfg.CLAUDE_CLI, "-p", prompt, "--model", _cfg.CLAUDE_MODEL,
         "--output-format", "stream-json", "--verbose", "--permission-mode", "bypassPermissions",
         "--add-dir", wt, "--add-dir", base_wt, "--add-dir", str(work), "--add-dir", str(_snyk.TOOLS_DIR)],
        cwd=wt, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True,
        env={**os.environ, **_cfg_env(), "PYTHONPATH": str(_PROJECTS_DIR)})
    c.execute("UPDATE runs SET pid=?, logfile=? WHERE id=?", (proc.pid, logfile, rid))
    c.commit(); c.close()
    threading.Thread(target=_snyk_after, args=(rid, proc, p["path"], [wt, base_wt], work, auto_audit),
                     daemon=True).start()
    return {"ok": True, "run": rid, "work": str(work)}


def _snyk_cleanup(repo_path: str, wts: list) -> None:
    for w in wts:
        subprocess.run(["git", "worktree", "remove", "--force", w], cwd=repo_path, capture_output=True)
        shutil.rmtree(w, ignore_errors=True)
    subprocess.run(["git", "worktree", "prune"], cwd=repo_path, capture_output=True)


def _snyk_result(rid) -> dict:
    try:
        return json.loads((_SNYK_DIR / str(int(rid)) / "result.json").read_text())
    except (OSError, ValueError):
        return {}


def _snyk_after(rid: int, proc: subprocess.Popen, repo_path: str, wts: list, work: Path,
                auto_audit: bool) -> None:
    """Wait for the agent, drop its worktrees (and the pushed local branch), then Audit+Fix the PR."""
    proc.wait()
    res = _snyk_result(rid)
    branch = res.get("branch", "")
    _snyk_cleanup(repo_path, wts)
    if branch and res.get("status") == "pr":
        pushed = subprocess.run(["git", "ls-remote", "--exit-code", "--heads", "origin", branch],
                                cwd=repo_path, capture_output=True).returncode == 0
        if pushed:
            subprocess.run(["git", "branch", "-D", branch], cwd=repo_path, capture_output=True)
    c = _db()
    status = "killed" if rid in _KILLED_RUNS else ("done" if res.get("status") in ("pr", "clean") else "failed")
    c.execute("UPDATE runs SET status=?, ticket=COALESCE(ticket, ?) WHERE id=?", (status, res.get("ticket"), rid))
    c.commit(); c.close()
    if rid in _KILLED_RUNS or not auto_audit or res.get("status") != "pr" or not res.get("ticket"):
        return
    r = _audit(res["ticket"], fix=True, branch=branch, repo=res.get("repo", ""))
    note = f"run #{r['run']}" if r.get("ok") else f"not started: {r.get('error')}"
    with open(_LOGS_DIR / f"webui_run_{rid}.log", "a") as lf:
        lf.write(f"\nAUTO AUDIT+FIX: {res['ticket']} → {note}\n")
    try:
        res["audit"] = note
        (work / "result.json").write_text(json.dumps(res, indent=2))
    except OSError:
        pass


def _snyk_runs() -> list:
    c = _db()
    rows = c.execute("SELECT id, created, input, product, base, status, ticket FROM runs WHERE mode='snyk' "
                     "ORDER BY id DESC LIMIT 50").fetchall()
    c.close()
    out = []
    for rid, created, inp, product, base, status, ticket in rows:
        res = _snyk_result(rid)
        out.append({"id": rid, "created": created, "input": inp, "product": product, "base": base,
                    "status": status, "ticket": res.get("ticket") or ticket, "result": res,
                    "has_report": (_SNYK_DIR / str(rid) / "report.md").is_file()})
    return out


# The server's shared state and helpers. Imported LAST so this module loads in either order
# (the server imports this module at its own end); the names are used only when functions run.
from pvs_bug_factory.webui.server import (  # noqa: E402
    _KILLED_RUNS,
    _LOGS_DIR,
    _PROJECTS_DIR,
    _TICKET_RE,
    _audit,
    _cfg_env,
    _db,
    _pid_alive,
)
