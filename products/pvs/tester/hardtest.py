"""Hard testing for a Test-tab batch: the one command a tester session may use to prepare the environment.

    products/pvs/tester/hardtest.sh console --ticket K --file runs/_console/x.groovy [--write]
    products/pvs/tester/hardtest.sh config-get --key K [--tenant ID]
    products/pvs/tester/hardtest.sh config-set --ticket K --key K --value V [--tenant ID]
    products/pvs/tester/hardtest.sh config-restore [--key K | --all]
    products/pvs/tester/hardtest.sh restart --ticket K --reason "..."
    products/pvs/tester/hardtest.sh status

The environment comes from the batch (BF_TEST_RUN → logs/tests/<run>/meta.json), never from the caller.
Rules from the 21-Nov-2026 incident on 75freshsiab-bqa (a Holders.config.refresh() wiped the PV Admin
configuration and broke SSO for every user for ~6 hours): config is only changed through
UtilService.setPropertyForTenant, every original value is recorded and put back, and a restart waits for the
developer's Approve click in the web UI.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from pvs_bug_factory import config
from pvs_bug_factory.products.pvs.tester import retest

# Refused in any console script. Config changes go through config-set; DB writes, shell and deletes are out.
_DENY = [
    (r"\.refresh\s*\(", "refresh() rebuilds the configuration and drops the PV Admin values"),
    (r"propertySources|PropertySource\b", "property sources must not be changed on a live node"),
    (r"Holders\s*\.\s*config\s*\.\s*(put|merge|setAt|remove|clear|putAll)\b|\.setAt\s*\(", "use config-set"),
    (r"(?i)\b(insert\s+into|update\s+\w+\s+set|delete\s+from|drop\s+(table|index|view|user)|truncate\s+table|"
     r"alter\s+(table|system|session)|create\s+(table|or\s+replace))\b", "SQL statements are not allowed"),
    (r"(?i)\b(executeUpdate|executeInsert|sql\s*\.\s*execute|\.createSQLQuery|\.createNativeQuery)\b", "SQL execution is not allowed"),
    (r"\.delete\s*\(|\.deleteAll\s*\(|executeDelete|\.purge\s*\(", "deletes are not allowed"),
    (r"System\s*\.\s*exit|Runtime\s*\.\s*getRuntime|ProcessBuilder|\.execute\s*\(\s*\)|\"\s*\.execute\b|'\s*\.execute\b",
     "shell / process control is not allowed"),
    (r"(?i)\bdropDatabase|shutdown\s*\(|\.stop\s*\(\s*\)", "stopping services is not allowed"),
]
_WRITE_HINT = re.compile(r"\.save\s*\(|\.merge\s*\(|\.put\s*\(|=\s*new\s+\w|\.add\s*\(|set[A-Z]\w*\s*\(")
_KEY_RE = re.compile(r"^[A-Za-z0-9_.\-]{1,200}$")


def _die(msg: str, code: int = 2):
    print(json.dumps({"error": msg}))
    sys.exit(code)


def _batch() -> tuple:
    rid = os.environ.get("BF_TEST_RUN", "")
    meta = retest.batch_meta(int(rid)) if rid.isdigit() else {}
    if not meta:
        _die("no Test-tab batch (BF_TEST_RUN) — this command only runs inside a factory test batch")
    if not meta.get("hard"):
        _die("hard testing is off for this batch")
    return int(rid), meta


def _env(meta: dict) -> dict:
    from pvs_bug_factory.products.pvs.environments import envs_resolver
    for e in envs_resolver.load_envs():
        if e.get("name") == meta.get("env_name"):
            return e
    return {}


def _log(rid: int, rec: dict) -> None:
    d = retest.TESTS_DIR / str(rid)
    with (d / "hardtest.log.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), **rec}) + "\n")


def _key_file(meta: dict) -> Path:
    """The console access key is the same on every PVS environment, so one shared file serves all of them;
    <env name>.key next to it overrides it for an environment that ever differs."""
    d = Path(config.CONSOLE_KEY_DIR)
    for p in (d / f"{meta.get('env_name')}.key", d / f"{meta.get('host', '')}.key", d / "console.key"):
        if p.is_file():
            return p
    _die(f"no Groovy console key: save it (first line only) in {d / 'console.key'} with chmod 600")


def _pw_core() -> str:
    for f in sorted(Path.home().glob(".npm/_npx/*/node_modules/playwright-core/package.json")):
        return str(f.parent)
    _die("playwright-core not found in the npx cache (run one tester bug first)")


def _run_console(rid: int, meta: dict, code: str, write: bool, tag: str) -> dict:
    d = retest.TESTS_DIR / str(rid) / "console"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{time.strftime('%H%M%S')}_{tag}.groovy"
    f.write_text(code, encoding="utf-8")
    cmd = ["node", str(retest.TESTER_DIR / "console_exec.mjs"), _pw_core(), meta["url"], str(f),
           str(_key_file(meta))] + (["privileged"] if write else [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    try:
        out = json.loads(r.stdout)
    except ValueError:
        out = {"error": (r.stdout + r.stderr).strip()[-500:]}
    (f.with_suffix(".out.json")).write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def screen(code: str) -> str:
    """Why this script is refused ("" when allowed)."""
    for pat, why in _DENY:
        if re.search(pat, code):
            return why
    return ""


def cmd_console(a) -> None:
    rid, meta = _batch()
    p = Path(a.file)
    if not p.is_absolute():
        p = retest.tester() / p
    try:
        code = p.read_text(encoding="utf-8")
    except OSError as e:
        _die(f"cannot read {a.file}: {e}")
    why = screen(code)
    if why:
        _log(rid, {"cmd": "console", "ticket": a.ticket, "file": str(p), "refused": why})
        _die(f"refused: {why}")
    if not a.write and _WRITE_HINT.search(code):
        print(json.dumps({"note": "this looks like it changes data; it runs read-only unless you pass --write"}))
    out = _run_console(rid, meta, code, a.write, f"{a.ticket or 'x'}_{'w' if a.write else 'r'}")
    _log(rid, {"cmd": "console", "ticket": a.ticket, "file": str(p), "write": a.write,
               "ok": "error" not in out and not out.get("exception")})
    print(json.dumps(out, indent=1))


def _groovy_literal(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return f"{v}L" if abs(v) > 2**31 - 1 else str(v)
    if isinstance(v, float):
        return f"{v}G"
    if v is None:
        return "null"
    return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n") + "'"


def _parse_value(s: str):
    t = s.strip()
    if t.lower() in ("true", "false"):
        return t.lower() == "true"
    if re.fullmatch(r"-?\d{1,18}", t):
        return int(t)
    if re.fullmatch(r"-?\d+\.\d+", t):
        return float(t)
    return s


def _read_cfg(rid: int, meta: dict, key: str, tenant) -> dict:
    t = "null" if tenant is None else f"{int(tenant)}L"
    code = (
        "import grails.util.Holders\nimport groovy.json.JsonOutput\n"
        f"def k = {_groovy_literal(key)}; Long t = {t}\n"
        "Long dflt = null\n"
        "try { dflt = Class.forName('com.rxlogix.multitenancy.TenantContext', true, "
        "Holders.grailsApplication.classLoader).defaultTenantId() } catch (Throwable ignored) { }\n"
        "def eff = (t != null && t != dflt) ? ('tenant_' + t + '.' + k) : k\n"
        "def raw = Holders.config.getProperty(eff, Object)\n"
        "def org = Holders.config.getProperty(k, Object)\n"
        "def res = com.rxlogix.UtilService.getPropertyForTenant(k, t)\n"
        "println JsonOutput.toJson([effective_key: eff, raw: raw, raw_type: raw?.getClass()?.simpleName, "
        "org: org, org_type: org?.getClass()?.simpleName, resolved: res?.toString()])\n")
    out = _run_console(rid, meta, code, False, "cfgget")
    if out.get("error") or out.get("exception"):
        return {"error": out.get("error") or str(out.get("exception"))[:400]}
    m = re.search(r"\{.*\}", out.get("output") or "", re.S)
    return json.loads(m.group(0)) if m else {"error": "no output", "raw_output": out}


def cmd_config_get(a) -> None:
    rid, meta = _batch()
    if not _KEY_RE.match(a.key):
        _die("bad key")
    print(json.dumps(_read_cfg(rid, meta, a.key, a.tenant), indent=1))


def _changes_file(rid: int) -> Path:
    return retest.TESTS_DIR / str(rid) / "config_changes.json"


def _load_changes(rid: int) -> list:
    try:
        return json.loads(_changes_file(rid).read_text())
    except (OSError, ValueError):
        return []


def _set_cfg(rid: int, meta: dict, key: str, value, tenant) -> dict:
    t = "null" if tenant is None else f"{int(tenant)}L"
    code = (f"com.rxlogix.UtilService.setPropertyForTenant({_groovy_literal(key)}, {_groovy_literal(value)}, {t})\n"
            f"println 'now=' + com.rxlogix.UtilService.getPropertyForTenant({_groovy_literal(key)}, {t})\n")
    return _run_console(rid, meta, code, True, "cfgset")


def _health(meta: dict) -> dict:
    """The PV Signal login page answers (200/302) — the check after any config change or restart."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    try:
        r = urllib.request.build_opener(NoRedirect).open(meta["url"].rstrip("/") + "/login/auth", timeout=20)
        return {"ok": True, "status": r.status}
    except urllib.error.HTTPError as e:
        return {"ok": e.code in (301, 302, 303), "status": e.code}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:200]}


def cmd_config_set(a) -> None:
    rid, meta = _batch()
    if not _KEY_RE.match(a.key):
        _die("bad key")
    if re.search(r"(?i)saml|security|password|secret|token|datasource|jdbc|hibernate|tenant\.list|grails\.", a.key):
        _die("refused: security, datasource and framework keys are not changed by tests; ask the developer")
    before = _read_cfg(rid, meta, a.key, a.tenant)
    if "error" in before:
        _die("could not read the current value: " + before["error"])
    if isinstance(before.get("raw"), (dict, list)):
        _die("refused: only scalar values can be set")
    value = _parse_value(a.value)
    changes = _load_changes(rid)
    if not any(c["key"] == a.key and c.get("tenant") == a.tenant and not c.get("restored") for c in changes):
        orig = before["raw"] if before.get("raw") is not None else before.get("org")
        changes.append({"key": a.key, "tenant": a.tenant, "ticket": a.ticket, "original": orig,
                        "original_type": before.get("raw_type") or before.get("org_type"),
                        "effective_key": before.get("effective_key"), "set_at": time.time()})
    out = _set_cfg(rid, meta, a.key, value, a.tenant)
    for c in changes:
        if c["key"] == a.key and c.get("tenant") == a.tenant and not c.get("restored"):
            c["value"] = value
    _changes_file(rid).write_text(json.dumps(changes, indent=1), encoding="utf-8")
    h = _health(meta)
    _log(rid, {"cmd": "config-set", "ticket": a.ticket, "key": a.key, "tenant": a.tenant, "value": value,
               "before": before.get("resolved"), "health": h})
    print(json.dumps({"key": a.key, "tenant": a.tenant, "before": before.get("resolved"), "result": out,
                      "login_page": h}, indent=1))
    if not h.get("ok"):
        restore(rid, meta, a.key)
        _die("the login page stopped answering after the change: the original value was put back")


def restore(rid: int, meta: dict, key: str = "") -> list:
    changes = _load_changes(rid)
    done = []
    for c in reversed(changes):
        if c.get("restored") or (key and c["key"] != key):
            continue
        orig = c.get("original")
        if c.get("original_type") in ("Boolean",) and isinstance(orig, str):
            orig = orig.lower() == "true"
        out = _set_cfg(rid, meta, c["key"], orig, c.get("tenant"))
        ok = "error" not in out and not out.get("exception")
        c["restored"] = time.time() if ok else None
        c["restore_result"] = out
        done.append({"key": c["key"], "tenant": c.get("tenant"), "restored_to": orig, "ok": ok})
    _changes_file(rid).write_text(json.dumps(changes, indent=1), encoding="utf-8")
    if done:
        _log(rid, {"cmd": "config-restore", "restored": done, "health": _health(meta)})
    return done


def cmd_config_restore(a) -> None:
    rid, meta = _batch()
    print(json.dumps({"restored": restore(rid, meta, "" if a.all else (a.key or ""))}, indent=1))


def request_approval(rid: int, meta: dict, action: str, detail: str, reason: str, ticket: str) -> str:
    """Write an approval card for the web UI and wait for the developer. → approved | denied | expired"""
    retest.APPROVALS_DIR.mkdir(parents=True, exist_ok=True)
    aid = uuid.uuid4().hex[:12]
    p = retest.APPROVALS_DIR / f"{aid}.json"
    rec = {"id": aid, "run": rid, "env": meta.get("env_name"), "url": meta.get("url"), "action": action,
           "detail": detail, "reason": reason, "ticket": ticket, "status": "pending", "created": time.time()}
    p.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps({"waiting_for_approval": action, "id": aid,
                      "timeout_minutes": config.TEST_APPROVAL_TIMEOUT_MIN}), flush=True)
    until = time.time() + config.TEST_APPROVAL_TIMEOUT_MIN * 60
    while time.time() < until:
        try:
            st = json.loads(p.read_text()).get("status")
        except (OSError, ValueError):
            st = "pending"
        if st in ("approved", "denied"):
            return st
        time.sleep(5)
    rec["status"] = "expired"
    p.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return "expired"


def cmd_restart(a) -> None:
    rid, meta = _batch()
    env = _env(meta)
    if not env:
        _die("restart needs ssh access: this environment is not configured in envs.yml")
    from pvs_bug_factory.products.pvs.environments import evidence
    hosts = evidence._ssh_hosts(env)
    container = retest.app_container(env)
    detail = f"docker restart -t 60 {container} on {', '.join(hosts)} ({meta['env_name']})"
    st = request_approval(rid, meta, "restart", detail, a.reason, a.ticket)
    _log(rid, {"cmd": "restart", "ticket": a.ticket, "reason": a.reason, "decision": st})
    if st != "approved":
        print(f"NOT APPROVED ({st})")
        sys.exit(3)
    print("APPROVED: restarting", flush=True)
    for h in hosts:
        r = retest._ssh(env, f"docker restart -t 60 {container}", timeout=300, host=h)
        if r.returncode != 0:
            _log(rid, {"cmd": "restart", "host": h, "error": r.stderr.strip()[:300]})
            _die(f"restart failed on {h}: {r.stderr.strip()[:200]}")
    deadline = time.time() + 20 * 60
    time.sleep(60)
    while time.time() < deadline:
        h = _health(meta)
        if h.get("ok"):
            _log(rid, {"cmd": "restart", "ticket": a.ticket, "up_after_s": int(time.time() - deadline + 20 * 60)})
            print(json.dumps({"restarted": True, "login_page": h}))
            return
        time.sleep(20)
    _die("PV Signal did not come back within 20 minutes; tell the developer")


def cmd_status(a) -> None:
    rid, meta = _batch()
    print(json.dumps({"env": meta.get("env_name"), "url": meta.get("url"),
                      "open_config_changes": [c for c in _load_changes(rid) if not c.get("restored")],
                      "login_page": _health(meta)}, indent=1))


def main() -> None:
    p = argparse.ArgumentParser(prog="hardtest")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("console"); s.add_argument("--file", required=True); s.add_argument("--write", action="store_true")
    s.add_argument("--ticket", default="")
    s = sub.add_parser("config-get"); s.add_argument("--key", required=True); s.add_argument("--tenant", type=int)
    s = sub.add_parser("config-set"); s.add_argument("--key", required=True); s.add_argument("--value", required=True)
    s.add_argument("--tenant", type=int); s.add_argument("--ticket", default="")
    s = sub.add_parser("config-restore"); s.add_argument("--key"); s.add_argument("--all", action="store_true")
    s = sub.add_parser("restart"); s.add_argument("--reason", required=True); s.add_argument("--ticket", default="")
    sub.add_parser("status")
    a = p.parse_args()
    {"console": cmd_console, "config-get": cmd_config_get, "config-set": cmd_config_set,
     "config-restore": cmd_config_restore, "restart": cmd_restart, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
