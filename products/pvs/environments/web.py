"""Environments page backend: envs.yml CRUD (passwords write-only), onboarding jobs, connection test.

Moved out of webui/server.py; the server re-exports these names for its request handlers."""
from __future__ import annotations

import copy
import logging
import os
import re
import socket
import subprocess
import threading
import time

from pathlib import Path
from pvs_bug_factory import config as _cfg
from pvs_bug_factory.products.pvs.environments import envs_resolver as _envs
from pvs_bug_factory.products.pvs.environments import evidence as _evidence


# ─────────────────────────── environments (envs.yml) ──────────────────────────
# SAFETY: passwords are WRITE-ONLY from the UI — never returned by a read endpoint
# (masked to '••••'). The file is written chmod 600. secret_id is a reference, not a
# secret, so it is shown. The server binds 127.0.0.1, so creds never leave the machine.

_MASK = "••••"


def _mask_env(e: dict) -> dict:
    m = copy.deepcopy(e)
    if (m.get("postgres") or {}).get("password"):
        m["postgres"]["password"] = _MASK
    for blk in (m.get("oracle_sources") or {}).values():
        if isinstance(blk, dict) and blk.get("password"):
            blk["password"] = _MASK
    return m


def _list_envs_masked() -> list:
    return [_mask_env(e) for e in _envs.load_envs()]


def _build_block(p: dict) -> dict:
    b = {"name": (p.get("name") or "").strip()}
    if p.get("env_type"):
        b["env_type"] = p["env_type"]
    for flag in ("is_mt", "is_siab"):
        if p.get(flag) is True:
            b[flag] = True
    dns = []
    su = (p.get("signal_url") or "").strip()
    if su and "/reports" in su and "/signal" not in su:
        # Another product's app URL (PVR: https://pvr-x.dv.rxlogix.com/reports/): tickets are
        # matched by host, so keep the bare origin plus the URL as given.
        from urllib.parse import urlparse
        u = urlparse(su if "://" in su else "https://" + su)
        base = f"{u.scheme}://{u.netloc}"
        dns = [base] + ([su.rstrip("/") + "/"] if u.path.strip("/") else [])
    elif su:
        base = su.split("/signal")[0].rstrip("/")
        dns = [base, base + "/signal/"]
    au = (p.get("angular_url") or "").strip()
    if au:
        dns.append(au.rstrip("/"))
    if dns:
        b["dns_urls"] = dns
    ssh = p.get("ssh") or {}
    # One host, or several comma/space-separated hosts for a multi-node env (stored as `hosts:`).
    hosts = [h for h in re.split(r"[,\s]+", ssh.get("host") or "") if h]
    if hosts:
        b["ssh"] = {**({"hosts": hosts} if len(hosts) > 1 else {"host": hosts[0]}),
                    "user": (ssh.get("user") or "ec2-user").strip(),
                    "key_path": (ssh.get("key_path") or "").strip()}
        conts = [c.strip() for c in (ssh.get("containers") or "").split(",") if c.strip()]
        if conts:
            b["ssh"]["containers"] = conts
        if ssh.get("shared_logs") is True and len(hosts) > 1:
            b["ssh"]["shared_logs"] = True
        # Dated log files on the host (PVR: /home/ec2-user/Logs + pvreports-*-{date}.*.log). Same charset
        # the reader enforces: these reach a remote shell.
        ld = (ssh.get("log_dir") or "").strip()
        if ld:
            if not re.fullmatch(r"[A-Za-z0-9._/-]+", ld):
                raise ValueError(f"log folder has unsupported characters: {ld!r}")
            b["ssh"]["log_dir"] = ld
        globs = [g.strip() for g in str(ssh.get("log_file_globs") or "").split(",") if g.strip()]
        for g in globs:
            if "/" in g or not re.fullmatch(r"[A-Za-z0-9._*{}-]+", g):
                raise ValueError(f"log file pattern has unsupported characters: {g!r}")
        if globs:
            b["ssh"]["log_file_globs"] = globs
    pg = p.get("postgres") or {}
    if pg.get("host"):
        blk = {"host": pg["host"].strip(), "port": int(pg.get("port") or 5432),
               "dbname": (pg.get("dbname") or "").strip(), "schema": (pg.get("schema") or "").strip()}
        if pg.get("auth") == "secret" and pg.get("secret_id"):
            blk["secret_id"] = pg["secret_id"].strip()
        else:
            blk["user"] = (pg.get("user") or "").strip()
            blk["password"] = pg.get("password") or ""
        b["postgres"] = blk
    osrc = {}
    for s in (p.get("oracle_sources") or []):
        if not s.get("name") or not s.get("dsn"):
            continue
        blk = {"dsn": s["dsn"].strip()}
        if s.get("auth") == "secret" and s.get("secret_id"):
            blk["secret_id"] = s["secret_id"].strip()
        else:
            blk["user"] = (s.get("user") or "").strip()
            blk["password"] = s.get("password") or ""
        tls = (s.get("tls_ca") or "").strip()
        if tls:
            blk["tls_ca"] = tls
        osrc[s["name"].strip()] = blk
    if osrc:
        b["oracle_sources"] = osrc
    return b


def _preserve_secrets(old: dict, new: dict) -> None:
    """On edit, a blank/masked password field means 'keep the existing secret'."""
    op, np = old.get("postgres") or {}, new.get("postgres") or {}
    if np and (not np.get("password") or np.get("password") == _MASK) and op.get("password"):
        np["password"] = op["password"]
    oo, no = old.get("oracle_sources") or {}, new.get("oracle_sources") or {}
    for name, blk in no.items():
        cur = oo.get(name) or {}
        if (not blk.get("password") or blk.get("password") == _MASK) and cur.get("password"):
            blk["password"] = cur["password"]


def _write_env(payload: dict) -> dict:
    import yaml
    try:
        block = _build_block(payload)
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    if not block["name"]:
        return {"ok": False, "error": "Enter an environment name."}
    path = Path(_cfg.ENVS_YML_PATH)
    data = {"environments": []}
    if path.exists():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {"environments": []}
    envs = data.setdefault("environments", [])
    existing = next((e for e in envs if e.get("name") == block["name"]), None)
    if existing:
        _preserve_secrets(existing, block)
        # PV Reports: keep per-source settings the form does not show (tls_ca has its own field now).
        for sname, blk in ((block.get("oracle_sources") or {}).items() if _is_pvr_env(existing) else ()):
            for k, v in ((existing.get("oracle_sources") or {}).get(sname) or {}).items():
                if k not in ("dsn", "user", "password", "secret_id", "tls_ca"):
                    blk.setdefault(k, v)
        # Keep ssh settings the form does not show (shared_logs, log_dir, log_tz_offset_minutes).
        if block.get("ssh"):
            form_keys = {"host", "hosts", "user", "key_path", "containers", "shared_logs", "log_dir", "log_file_globs"}
            for k, v in (existing.get("ssh") or {}).items():
                if k not in form_keys:
                    block["ssh"].setdefault(k, v)
        # Keep top-level keys the form does not show.
        for k, v in existing.items():
            if k not in {"name", "env_type", "is_mt", "is_siab", "dns_urls", "ssh", "postgres", "oracle_sources"}:
                block.setdefault(k, v)
        envs[envs.index(existing)] = block
    else:
        envs.append(block)
    if path.exists() and not Path(str(path) + ".bak").exists():
        Path(str(path) + ".bak").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, default_flow_style=False, width=4096)
    os.chmod(path, 0o600)
    return {"ok": True, "name": block["name"], "updated": existing is not None}


# ── Onboarding (IP + user + PEM → proposed entry), run as background jobs ──
_DISCOVER_JOBS: dict = {}
_DISCOVER_LOCK = threading.Lock()


def _start_discover(b: dict) -> dict:
    from pvs_bug_factory.products.pvs.environments import discover as _disc
    try:
        hosts = ", ".join(_disc.parse_hosts(b.get("hosts") or ""))
        user = _disc.check_user(b.get("user") or "ec2-user")
        saved = ""
        if b.get("key_content"):
            saved = key = _disc.save_uploaded_key(b.get("key_name") or "", str(b["key_content"]))
        else:
            key = _disc.check_key_path(b.get("key_path") or "")
    except _disc.DiscoveryError as e:
        return {"ok": False, "error": str(e)}
    with _DISCOVER_LOCK:
        if sum(1 for j in _DISCOVER_JOBS.values() if j["status"] == "running") >= 2:
            return {"ok": False, "error": "Two onboarding jobs are already running; wait for one to finish."}
        jid = f"{int(time.time() * 1000):x}"
        job = {"status": "running", "log": [], "started": time.time()}
        _DISCOVER_JOBS[jid] = job
        for old in [k for k, j in _DISCOVER_JOBS.items() if time.time() - j["started"] > 3600]:
            _DISCOVER_JOBS.pop(old, None)

    def log(msg: str) -> None:
        job["log"].append(time.strftime("%H:%M:%S ") + str(msg)[:400])

    def work() -> None:
        try:
            job["result"] = _disc.discover(hosts, user, key, bool(b.get("use_claude", True)), log)
            job["status"] = "done"
            log("done: review the proposed entry below and save it")
        except _disc.DiscoveryError as e:
            job["error"], job["status"] = str(e), "error"
        except Exception as e:  # noqa: BLE001
            logging.exception("environment discovery failed")
            job["error"], job["status"] = f"{type(e).__name__}: {str(e)[:200]}", "error"

    threading.Thread(target=work, daemon=True).start()
    return {"ok": True, "job": jid, "key_path": saved}


def _discover_status(jid: str) -> dict:
    job = _DISCOVER_JOBS.get(jid or "")
    if not job:
        return {"status": "error", "error": "Unknown onboarding job.", "log": []}
    return {k: job[k] for k in ("status", "log", "result", "error") if k in job}


def _tcp(host: str, port: int, timeout: float = 8.0) -> str:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return "ok"
    except Exception as e:  # noqa: BLE001
        return "fail: " + str(e)[:60]


def _mask_secretish(text: str) -> str:
    """Drop anything that looks like a credential from an error string before it reaches the page."""
    return re.sub(r"(?i)(password|passwd|pwd|secret|token)\s*[=:]\s*\S+", r"\1=***", text)


def _ssh_login_check(ssh: dict, host: str) -> tuple:
    """Real login (not just port 22) and a read-only listing of today's dated log files."""
    log_dir = ssh.get("log_dir") or _evidence._DEFAULT_APP_LOG_DIR
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", log_dir) or _evidence._log_layout_error(ssh):
        return "skipped", "fail: unsafe log_dir / log_file_globs"
    import datetime as _d
    globs = " ".join(_evidence._day_globs(log_dir, _d.datetime.utcnow().date(), ssh))
    remote = (f"echo __LOGIN_OK__; ( sudo -n sh -c 'ls -1 {globs}' 2>/dev/null || ls -1 {globs} 2>/dev/null )"
              " | wc -l")
    cmd = ["ssh", "-i", ssh["key_path"], "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
           "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=12", f"{ssh['user']}@{host}", remote]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
    except subprocess.TimeoutExpired:
        return "fail: timed out", "not checked"
    except Exception as e:  # noqa: BLE001
        return f"fail: {type(e).__name__}", "not checked"
    if "__LOGIN_OK__" not in (r.stdout or ""):
        return "fail: " + _evidence._ssh_err(r.stderr)[:160], "not checked"
    n = (r.stdout or "").split("__LOGIN_OK__", 1)[1].strip().splitlines()[-1:] or ["0"]
    n = int(n[0]) if n[0].isdigit() else 0
    return "ok", (f"ok ({n} file(s) for today in {log_dir})" if n
                  else f"fail: no dated log files for today in {log_dir} — check Log folder / patterns")


def _is_pvr_env(env: dict) -> bool:
    """A PV Reports environment: a …/reports/ application URL or a PVR log layout in its ssh block."""
    ssh = env.get("ssh") or {}
    return (any("/reports" in str(u) for u in (env.get("dns_urls") or []))
            or bool(ssh.get("log_file_globs") or ssh.get("log_dir")))


def _test_env_default(env: dict) -> dict:
    """PV Signal / PVCM environments: the standard checks, unchanged."""
    res = {}
    hosts = _evidence._ssh_hosts(env)
    for h in hosts:
        res["ssh:22" if len(hosts) == 1 else f"ssh:22 {h}"] = _tcp(h, 22)
    pg = env.get("postgres") or {}
    if pg.get("host"):
        try:
            r = _evidence._pg(env, "SELECT 1")
            res["postgres"] = "ok" if (isinstance(r, dict) and r.get("rows")) else \
                ("fail: " + str(r.get("error"))[:80] if isinstance(r, dict) else "fail")
        except Exception as e:  # noqa: BLE001
            res["postgres"] = "fail: " + str(e)[:80]
    for sname in (env.get("oracle_sources") or {}):
        try:
            r = _evidence._oracle(env, "SELECT 1 FROM DUAL", source=sname)
            res["oracle:" + sname] = "ok" if (isinstance(r, dict) and r.get("rows")) else "fail"
        except Exception as e:  # noqa: BLE001
            res["oracle:" + sname] = "fail: " + str(e)[:60]
        break   # one source is enough to prove Oracle reachability
    return {"ok": True, "results": res}


def _test_env(name: str) -> dict:
    env = next((e for e in _envs.load_envs() if e.get("name") == name), None)
    if not env:
        return {"ok": False, "error": "The environment was not found."}
    if not _is_pvr_env(env):
        return _test_env_default(env)
    # PV Reports: a real ssh login + today's dated log files per node, and every Oracle source with the reason.
    res = {}
    hosts = _evidence._ssh_hosts(env)
    ssh = env.get("ssh") or {}
    for h in hosts:
        sfx = "" if len(hosts) == 1 else f" {h}"
        res["ssh:22" + sfx] = _tcp(h, 22)
        if res["ssh:22" + sfx] == "ok" and ssh.get("user") and ssh.get("key_path"):
            res["ssh login" + sfx], res["log files" + sfx] = _ssh_login_check(ssh, h)
    pg = env.get("postgres") or {}
    if pg.get("host"):
        try:
            r = _evidence._pg(env, "SELECT 1")
            res["postgres"] = "ok" if (isinstance(r, dict) and r.get("rows")) else \
                ("fail: " + str(r.get("error"))[:80] if isinstance(r, dict) else "fail")
        except Exception as e:  # noqa: BLE001
            res["postgres"] = "fail: " + str(e)[:80]
    for sname in (env.get("oracle_sources") or {}):
        try:
            r = _evidence._oracle(env, "SELECT 1 FROM DUAL", source=sname)
            if isinstance(r, dict) and r.get("rows"):
                res["oracle:" + sname] = "ok"
            else:   # the reason, never the credentials (evidence errors carry none)
                why = (r.get("error") or r.get("reason") or "no rows") if isinstance(r, dict) else "fail"
                res["oracle:" + sname] = "fail: " + _mask_secretish(str(why))[:220]
        except Exception as e:  # noqa: BLE001
            res["oracle:" + sname] = "fail: " + str(e)[:60]
        # every source: each has its own secret / schema (PVR: default = app schema, pva = mart)
    return {"ok": True, "results": res}
