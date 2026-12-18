"""Environment onboarding: from host IP(s), an SSH user and a PEM key, work out the rest of an
envs.yml entry (URLs, containers, PostgreSQL, Oracle sources, TLS certificates, flags).

Safety rules:
  * Every remote command is a fixed, read-only script (PROBE below). Nothing is written on the host.
  * Secrets are masked ON THE HOST before anything leaves it: any config key whose name looks like a
    password / secret / token / key is printed as <masked> (or <masked:cipher> for {cipher} values).
  * Claude only sees those masked facts plus the draft entry, has no tools, and may change only the
    judgement fields (name, type, MT/SIAB flags, URLs, containers) and add review notes. Hosts, DSNs,
    users and secret IDs always come from the parsed config, never from the model.
  * Passwords are never filled in. Sources that use a password are flagged for the user to enter it.
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess
import time
from pathlib import Path

from pvs_bug_factory import config

KEYS_DIR = Path.home() / ".pvsignal" / "keys"
CERTS_DIR = Path.home() / ".pvsignal" / "certs"
GIT_PROPS = "/usr/local/tomcat/webapps/signal/WEB-INF/classes/git.properties"

_HOST_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")
_USER_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")

# awk filter run on the host: masks secret-looking keys, keeps connection-related keys only.
_MASK_AWK = r"""
/^[ \t]*\/\// {next}
match($0, /^[ \t]*[A-Za-z0-9_.]+[ \t]*=/) {
  k=substr($0,RSTART,RLENGTH-1); gsub(/[ \t]/,"",k); v=substr($0,RSTART+RLENGTH)
  lk=tolower(k)
  if (lk ~ /(password|passwd|pwd|secret|token|apikey|api_key|privatekey|credential|accesskey|allowcredentials)/ && lk !~ /username/) {
    print k " = <masked" (v ~ /\{cipher\}/ ? ":cipher" : "") ">"; next }
  if (lk ~ /(datasource|serverurl|multitenan|tenant|siab|\.url$|redis\.host|rabbitmq\.host|pvreports|pvcc|pvsng|angular)/ && lk !~ /properties/ && lk !~ /driverclassname|dialect|jmxexport|pooled/) {
    gsub(/(password|pwd)=[^;&'"]*/, "password=<masked>", v); print k " =" substr(v,1,400) }
}
"""

# One fixed read-only script, fed to `bash -s` on the host. Sections are marked with ##NAME.
PROBE = r"""
set +e
echo "##HOSTNAME"; hostname
echo "##DOCKER"; docker ps --format '{{.Names}}|{{.Image}}|{{.Status}}' 2>/dev/null || sudo -n docker ps --format '{{.Names}}|{{.Image}}|{{.Status}}' 2>/dev/null
CONF=""
for f in "$HOME/apps/.signal/config.groovy" /opt/prod/conf/.signal/config.groovy; do [ -f "$f" ] && CONF="$f" && break; done
echo "##CONF"; echo "$CONF"
echo "##CONFIG"; [ -n "$CONF" ] && awk '__AWK__' "$CONF"
echo "##LOGDIR"; d=$(dirname "${CONF:-$HOME/apps/.signal/x}"); echo "$d"; ls "$d" 2>/dev/null | grep -c '^pvsignal-.*\.log$'
echo "##FSTYPE"; df -PT "$d" 2>/dev/null | tail -1 | awk '{print $2}'
echo "##GITPROPS"; docker exec pvs cat __GIT__ 2>/dev/null | grep -E '^git\.(branch|build\.time|commit\.id\.abbrev|build\.version)=' | head -5
echo "##END"
"""


class DiscoveryError(Exception):
    pass


# ───────────────────────────── input validation ─────────────────────────────

def parse_hosts(raw: str) -> list:
    hosts = [h for h in re.split(r"[,\s]+", raw or "") if h]
    if not hosts:
        raise DiscoveryError("Enter at least one host IP or name.")
    if len(hosts) > 6:
        raise DiscoveryError("At most 6 hosts can be onboarded at once.")
    for h in hosts:
        try:
            ipaddress.ip_address(h)
        except ValueError:
            if not _HOST_RE.match(h):
                raise DiscoveryError(f"'{h[:60]}' is not a valid IP address or host name.")
    return hosts


def check_user(user: str) -> str:
    user = (user or "ec2-user").strip()
    if not _USER_RE.match(user):
        raise DiscoveryError("The SSH user name is not valid.")
    return user


def check_key_path(p: str) -> str:
    path = Path(os.path.expanduser((p or "").strip()))
    if not path.is_absolute():
        raise DiscoveryError("Give the full path of the PEM file, or upload it.")
    if not path.is_file():
        raise DiscoveryError("The PEM file was not found at that path.")
    if path.stat().st_size > 16384:
        raise DiscoveryError("That file is too large to be an SSH private key.")
    head = path.read_text(encoding="utf-8", errors="ignore")[:200]
    if "PRIVATE KEY-----" not in head:
        raise DiscoveryError("That file does not look like a PEM private key.")
    return str(path)


def save_uploaded_key(filename: str, content: str) -> str:
    """Store an uploaded PEM under ~/.pvsignal/keys (0600). The content is never echoed back."""
    if not content or len(content) > 16384 or "PRIVATE KEY-----" not in content[:200]:
        raise DiscoveryError("The uploaded file is not a PEM private key.")
    base = re.sub(r"[^A-Za-z0-9._-]", "_", Path(filename or "key.pem").name)[:60] or "key.pem"
    if not base.endswith(".pem"):
        base += ".pem"
    KEYS_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(KEYS_DIR, 0o700)
    dest = KEYS_DIR / base
    if dest.exists() and dest.read_text(encoding="utf-8", errors="ignore") != content:
        dest = KEYS_DIR / f"{dest.stem}-{time.strftime('%Y%m%d%H%M%S')}.pem"
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(content if content.endswith("\n") else content + "\n")
    from pvs_bug_factory.core.platform_util import restrict_to_owner
    restrict_to_owner(str(dest))
    return str(dest)


# ───────────────────────────── remote probing ───────────────────────────────

def _ssh(host: str, user: str, key: str, script: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["ssh", "-i", key, "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
         "-o", "ConnectTimeout=12", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR",
         f"{user}@{host}", "bash -s"],
        input=script, capture_output=True, text=True, timeout=timeout)


def _sections(out: str) -> dict:
    sec, cur = {}, None
    for line in out.splitlines():
        m = re.match(r"^##([A-Z]+)$", line.strip())
        if m:
            cur = m.group(1)
            sec[cur] = []
        elif cur:
            sec[cur].append(line.rstrip())
    return sec


def probe(host: str, user: str, key: str) -> dict:
    script = PROBE.replace("__AWK__", _MASK_AWK.replace("'", "'\\''")).replace("__GIT__", GIT_PROPS)
    try:
        r = _ssh(host, user, key, script)
    except subprocess.TimeoutExpired:
        return {"host": host, "ok": False, "error": "SSH timed out"}
    if "##END" not in r.stdout:
        err = (r.stderr or "").strip().splitlines()
        return {"host": host, "ok": False,
                "error": (err[-1] if err else f"ssh exit {r.returncode}")[:200]}
    s = _sections(r.stdout)
    cfg = {}
    for line in s.get("CONFIG", []):
        if " =" in line:
            k, v = line.split(" =", 1)
            cfg[k.strip()] = v.strip()
    docker = []
    for line in s.get("DOCKER", []):
        parts = line.split("|")
        if len(parts) >= 2 and parts[0]:
            docker.append({"name": parts[0], "image": parts[1], "status": parts[2] if len(parts) > 2 else ""})
    logdir = s.get("LOGDIR", [])
    git = dict(l.split("=", 1) for l in s.get("GITPROPS", []) if "=" in l)
    return {"host": host, "ok": True, "hostname": (s.get("HOSTNAME") or [""])[0],
            "containers": docker, "config_path": (s.get("CONF") or [""])[0], "config": cfg,
            "log_dir": logdir[0] if logdir else "", "log_files": int(logdir[1]) if len(logdir) > 1 and logdir[1].isdigit() else 0,
            "fs_type": (s.get("FSTYPE") or [""])[0], "git": git}


def fetch_cert(host: str, user: str, key: str, db_host: str, port: int) -> str:
    """Public TLS certificate of an Oracle TCPS listener, read from the app host (which can reach it)."""
    if not _HOST_RE.match(db_host) or not (0 < int(port) < 65536):
        return ""
    script = (f"echo | timeout 15 openssl s_client -connect {db_host}:{int(port)} -servername {db_host} "
              f"2>/dev/null | openssl x509 2>/dev/null\n")
    try:
        r = _ssh(host, user, key, script, timeout=40)
    except subprocess.TimeoutExpired:
        return ""
    m = re.search(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", r.stdout, re.S)
    return m.group(0) + "\n" if m else ""


# ───────────────────────────── config → entry ───────────────────────────────

def _unq(v: str) -> str:
    v = (v or "").strip()
    for q in ("'''", '"""', "'", '"'):
        if v.startswith(q) and v.endswith(q) and len(v) >= 2 * len(q):
            return v[len(q):-len(q)]
    return v


def _resolve(cfg: dict, v: str, depth: int = 0) -> str:
    v = _unq(v)
    m = re.fullmatch(r"\$\{([A-Za-z0-9_.]+)\}", v)
    if m and depth < 5 and m.group(1) in cfg:
        return _resolve(cfg, cfg[m.group(1)], depth + 1)
    return v


def _pg_from(cfg: dict) -> tuple:
    url = _resolve(cfg, cfg.get("dataSource.url", ""))
    user = _resolve(cfg, cfg.get("dataSource.username", ""))
    notes = []
    m = re.match(r"jdbc(-secretsmanager)?:postgresql://([^:/?]+)(?::(\d+))?/([^?]+)(?:\?(.*))?$", url)
    if not m:
        if user:
            notes.append("PostgreSQL: config.groovy has no dataSource.url (the URL is probably set elsewhere, "
                         "e.g. an environment variable). Fill in the host, database and schema.")
        blk = {"host": "", "port": 5432, "dbname": "pvs_web_app_db", "schema": "pvs_web_app"}
        if cfg.get("dataSource.driverClassName", "").find("SecretsManager") >= 0 or "/" in user:
            blk["secret_id"] = user
        elif user:
            blk["user"] = user
        return (blk if user else None), notes
    sm, host, port, db, q = m.groups()
    schema = (re.search(r"currentSchema=([^&;]+)", q or "") or [None, "pvs_web_app"])[1]
    blk = {"host": host, "port": int(port or 5432), "dbname": db, "schema": schema}
    if sm:
        blk["secret_id"] = user
    else:
        blk["user"] = user
        notes.append("PostgreSQL uses a password (" + ("encrypted in config.groovy" if "cipher" in
                     cfg.get("dataSource.password", "") else "not read") + "): enter it before saving.")
    return blk, notes


def _oracle_from(cfg: dict) -> tuple:
    names = sorted({k.split(".")[1] for k in cfg if k.startswith("dataSources.") and k.count(".") >= 2})
    out, notes = {}, []
    for n in names:
        url = _resolve(cfg, cfg.get(f"dataSources.{n}.url", ""))
        user = _resolve(cfg, cfg.get(f"dataSources.{n}.username", ""))
        m = re.match(r"jdbc(-secretsmanager)?:oracle:thin:@(.+)$", url, re.S)
        if not m:
            if url:
                notes.append(f"Oracle source '{n}': URL not recognised, skipped.")
            continue
        sm, dsn = m.group(1), m.group(2).strip()
        if dsn.startswith("//"):
            dsn = dsn[2:]
        blk = {"dsn": dsn}
        if sm:
            blk["secret_id"] = user
        else:
            blk["user"] = user
            notes.append(f"Oracle source '{n}' uses a password "
                         + ("(encrypted in config.groovy, cannot be read here)" if "cipher" in
                            cfg.get(f"dataSources.{n}.password", "") else "") + ": enter it or remove the source.")
        out[n] = blk
    return out, notes


def _tcps_target(dsn: str):
    if "PROTOCOL=TCPS" not in dsn.upper():
        return None
    h = re.search(r"HOST=([^)]+)\)", dsn, re.I)
    p = re.search(r"PORT=(\d+)\)", dsn, re.I)
    return (h.group(1).strip(), int(p.group(1))) if h and p else None


def _resolves(host: str) -> bool:
    try:
        socket.getaddrinfo(host, 443)
        return True
    except OSError:
        return False


def draft(facts: list, hosts: list, user: str, key: str) -> tuple:
    """Deterministic entry from the probe facts. Returns (entry, notes)."""
    ok = [f for f in facts if f.get("ok")]
    main = next((f for f in ok if f.get("config")), ok[0])
    cfg = main["config"]
    notes = []
    server = _resolve(cfg, cfg.get("grails.serverURL", "")) or _resolve(cfg, cfg.get("signal.serverURL", ""))
    entry = {"name": "", "env_type": ""}
    m = re.match(r"https?://([^/]+)", server)
    if m:
        fqdn = m.group(1)
        label, domain = fqdn.split(".", 1) if "." in fqdn else (fqdn, "")
        entry["name"] = re.sub(r"^pvs-", "", label)
        entry["env_type"] = {"dv": "dev", "eng": "dev"}.get(domain.split(".")[0], domain.split(".")[0])
        base = f"https://{fqdn}"
        dns = [base, base + "/signal/"]
        ng = f"pvsng-{entry['name']}.{domain}" if domain else ""
        if ng and _resolves(ng):
            dns.append(f"https://{ng}")
        elif ng:
            notes.append(f"The Angular URL https://{ng} did not resolve from this Mac; add it if it exists.")
        entry["dns_urls"] = dns
    else:
        notes.append("grails.serverURL was not found; enter the application URLs.")
    if "DEFAULT_TENANT_ID" in cfg or any(_unq(cfg.get(k, "")) for k in
                                         ("grails.aws.tenantOnboardingRequestQueueUrl",)):
        entry["is_mt"] = True
    if "siab" in (entry["name"] + " " + main.get("hostname", "")).lower():
        entry["is_siab"] = True
    conts = [c["name"] for c in main.get("containers", []) if c["name"] == "pvs" or c["name"].startswith("pvs-")]
    ssh = {**({"hosts": hosts} if len(hosts) > 1 else {"host": hosts[0]}), "user": user, "key_path": key,
           "containers": conts or ["pvs"]}
    if len(hosts) > 1 and main.get("fs_type", "").startswith("nfs"):
        ssh["shared_logs"] = True
    entry["ssh"] = ssh
    pg, n1 = _pg_from(cfg)
    if pg:
        entry["postgres"] = pg
    orc, n2 = _oracle_from(cfg)
    if orc:
        entry["oracle_sources"] = orc
    notes += n1 + n2
    for f in facts:
        if not f.get("ok"):
            notes.append(f"Host {f['host']}: {f.get('error')}")
    return entry, notes


def _der(pem_text: str) -> bytes:
    try:
        return ssl.PEM_cert_to_DER_cert(pem_text.strip())
    except Exception:  # noqa: BLE001
        return b""


def _store_cert(db_host: str, pem: str) -> str:
    """Reuse a stored file holding the same certificate; otherwise write <short host>.pem."""
    CERTS_DIR.mkdir(parents=True, exist_ok=True)
    der = _der(pem)
    for f in sorted(CERTS_DIR.glob("*.pem")):
        if der and _der(f.read_text(encoding="utf-8", errors="ignore")) == der:
            return str(f)
    safe = lambda x: re.sub(r"[^A-Za-z0-9._-]", "_", x)  # noqa: E731
    p = CERTS_DIR / (safe(db_host.split(".")[0]) + ".pem")
    if p.exists():
        p = CERTS_DIR / (safe(db_host) + ".pem")
    p.write_text(pem, encoding="utf-8")
    return str(p)


def attach_certs(entry: dict, user: str, key: str, log=print) -> list:
    """Fetch the server certificate of every TCPS Oracle listener and set tls_ca."""
    notes, done = [], {}
    host = (entry.get("ssh") or {}).get("host") or ((entry.get("ssh") or {}).get("hosts") or [""])[0]
    for name, blk in (entry.get("oracle_sources") or {}).items():
        t = _tcps_target(blk.get("dsn", ""))
        if not t:
            continue
        if t not in done:
            log(f"reading the TLS certificate of {t[0]}:{t[1]}")
            pem = fetch_cert(host, user, key, *t)
            path = ""
            if pem:
                path = _store_cert(t[0], pem)
            else:
                notes.append(f"Could not read the TLS certificate of {t[0]}:{t[1]}; set tls_ca by hand.")
            done[t] = path
        if done[t]:
            blk["tls_ca"] = done[t]
    return notes


# ───────────────────────────── Claude review ────────────────────────────────

_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"}, "env_type": {"type": "string"},
        "is_mt": {"type": "boolean"}, "is_siab": {"type": "boolean"},
        "dns_urls": {"type": "array", "items": {"type": "string"}},
        "containers": {"type": "array", "items": {"type": "string"}},
        "notes": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["name", "env_type", "is_mt", "is_siab", "notes"],
}

_PROMPT = """You are onboarding a PV Signal (PVS) test environment into the Bug Factory's envs.yml.
Below are read-only facts gathered over SSH from the environment's host(s) (secrets already masked as
<masked>) and a draft entry built from them. Judge ONLY these fields and return them as JSON:
  name      short environment name used by the team (e.g. sales7, 75freshsiab-bqa, custom-formal)
  env_type  one of dev, bqa, sales, formal, siab-formal, perf, demo or another short word that fits
  is_mt     true when this is a 7.6+ multi-tenant build (DEFAULT_TENANT_ID / tenant onboarding queues /
            a 7.6+ git branch are signs). Say in a note when you are unsure.
  is_siab   true for a "safety in a box" environment (siab in the name/host is the usual sign)
  dns_urls  [base URL, base URL + "/signal/", Angular (pvsng-) URL if it exists]
  containers the PVS app containers to read logs from (normally pvs and pvs-angular)
  notes     short review notes (one sentence each) for the developer: anything that looks wrong, missing or unusual
Do not invent hosts, users, DSNs or secret IDs. Answer with the JSON object only.

FACTS:
{facts}

DRAFT:
{draft}
"""


def claude_review(facts: list, entry: dict, log=print) -> dict:
    slim = [{k: v for k, v in f.items() if k != "config"} | {"config": f.get("config", {})} for f in facts]
    prompt = _PROMPT.format(facts=json.dumps(slim, indent=1)[:30000], draft=json.dumps(entry, indent=1))
    cmd = [config.CLAUDE_CLI, "-p", prompt, "--model", getattr(config, "ENV_DISCOVER_MODEL", "sonnet"),
           "--output-format", "json", "--tools", "", "--no-session-persistence",
           "--json-schema", json.dumps(_SCHEMA)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240, cwd=str(Path.home()))
    except subprocess.TimeoutExpired:
        log("Claude review timed out; using the parsed draft as is")
        return {}
    try:
        res = json.loads(r.stdout)
    except ValueError:
        log("Claude review returned no result; using the parsed draft as is")
        return {}
    out = res.get("structured_output")
    if not isinstance(out, dict):
        txt = res.get("result") or ""
        m = re.search(r"\{.*\}", txt, re.S)
        try:
            out = json.loads(m.group(0)) if m else {}
        except ValueError:
            out = {}
    if res.get("total_cost_usd") is not None:
        log(f"Claude review cost ${res['total_cost_usd']:.2f}")
    return out if isinstance(out, dict) else {}


def merge_review(entry: dict, rv: dict) -> list:
    """Apply only the judgement fields Claude may set, validated."""
    notes = [str(n)[:500] for n in (rv.get("notes") or []) if str(n).strip()][:12]
    if isinstance(rv.get("name"), str) and _NAME_RE.match(rv["name"].strip()):
        entry["name"] = rv["name"].strip()
    if isinstance(rv.get("env_type"), str) and _NAME_RE.match(rv["env_type"].strip()):
        entry["env_type"] = rv["env_type"].strip()
    for flag in ("is_mt", "is_siab"):
        if isinstance(rv.get(flag), bool):
            if rv[flag]:
                entry[flag] = True
            else:
                entry.pop(flag, None)
    urls = [u.strip() for u in (rv.get("dns_urls") or []) if isinstance(u, str)
            and re.match(r"^https://[A-Za-z0-9.-]+(/[A-Za-z0-9/_-]*)?$", u.strip())]
    if urls:
        entry["dns_urls"] = urls[:5]
    conts = [c for c in (rv.get("containers") or []) if isinstance(c, str) and _NAME_RE.match(c)]
    if conts and entry.get("ssh"):
        known = set(entry["ssh"].get("_seen", [])) or set(entry["ssh"].get("containers", []))  # only names seen on the host
        ok = [c for c in conts if c in known]
        if ok:
            entry["ssh"]["containers"] = ok
    return notes


# ───────────────────────────── orchestration ────────────────────────────────

def discover(hosts_raw: str, user: str, key_path: str, use_claude: bool = True, log=print) -> dict:
    hosts = parse_hosts(hosts_raw)
    user = check_user(user)
    key = check_key_path(key_path)
    facts = []
    for h in hosts:
        log(f"connecting to {user}@{h}")
        f = probe(h, user, key)
        if f.get("ok"):
            log(f"  {f.get('hostname') or h}: {len(f['containers'])} container(s), "
                f"config {'found at ' + f['config_path'] if f['config_path'] else 'NOT found'}, "
                f"{len(f['config'])} connection setting(s) read (secrets masked on the host)")
        else:
            log(f"  failed: {f.get('error')}")
        facts.append(f)
    if not any(f.get("ok") for f in facts):
        raise DiscoveryError("Could not connect to any host. Check the VPN, the IP, the user and the PEM file.")
    if not any(f.get("config") for f in facts if f.get("ok")):
        raise DiscoveryError("Connected, but no PV Signal config.groovy was found on the host(s).")
    entry, notes = draft(facts, hosts, user, key)
    all_conts = sorted({c["name"] for f in facts if f.get("ok") for c in f["containers"]})
    entry["ssh"]["_seen"] = all_conts
    notes += attach_certs(entry, user, key, log)
    if use_claude:
        log("asking Claude to review the draft (masked facts only, no tools)")
        notes += merge_review(entry, claude_review(facts, entry, log))
    entry["ssh"].pop("_seen", None)
    return {"entry": entry, "notes": notes,
            "build": next((f["git"] for f in facts if f.get("git")), {}),
            "hosts": [{"host": f["host"], "ok": f.get("ok"), "hostname": f.get("hostname", ""),
                       "error": f.get("error", "")} for f in facts]}
