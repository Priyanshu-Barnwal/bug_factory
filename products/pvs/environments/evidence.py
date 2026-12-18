"""
Route A evidence tools — read-only DB / log access, exposed to the agent as a CLI.

The debugging agent (running headless in a worktree) calls this via Bash to gather
ground truth from the ticket's environment, e.g.:

    python -m pvs_bug_factory.products.pvs.environments.evidence pg   --env "<Environment field>" --sql "SELECT ..."
    python -m pvs_bug_factory.products.pvs.environments.evidence check --env "<Environment field>"

All access is READ-ONLY and never echoes credentials. If the env doesn't resolve,
a connector dependency is missing, or creds are absent, it prints a clear
"unavailable" so the agent falls back to Route B instead of guessing.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import shlex
import ssl
import subprocess
import sys
from pathlib import Path

from pvs_bug_factory.products.pvs.environments import envs_resolver

# Read-only guard: only single SELECT / WITH…SELECT statements are permitted.
_READONLY_OK = re.compile(r"^\s*(with|select)\b", re.I)
_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|truncate|create|grant|merge|call)\b", re.I)


def _readonly(sql: str) -> bool:
    return bool(_READONLY_OK.match(sql)) and not _FORBIDDEN.search(sql) and ";" not in sql.rstrip(";")


def _out(obj: dict) -> None:
    print(json.dumps(obj, default=str, indent=2))


# In-process cache of resolved secrets, so we SSH to Secrets Manager once per run,
# never persist a password to disk, and never echo it.
_secret_cache: dict = {}

# A node host lands in `user@host` as one argv element (never a shell string). Still restricted to a
# hostname/IP charset so a bad envs.yml value cannot turn into an ssh option such as `-oProxyCommand`.
_HOST_OK = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def _ssh_hosts(env: dict) -> list:
    """Every node of the env, in envs.yml order: `ssh.hosts` (list, or a comma-separated string) and
    the single-node `ssh.host`. Duplicates and values that are not a plain hostname/IP are dropped."""
    ssh = env.get("ssh") or {}
    raw = ssh.get("hosts") or []
    if isinstance(raw, str):
        raw = re.split(r"[,\s]+", raw)
    if ssh.get("host"):
        raw = [ssh["host"], *raw]
    hosts = []
    for h in raw:
        h = str(h or "").strip()
        if h and _HOST_OK.fullmatch(h) and h not in hosts:
            hosts.append(h)
    return hosts


def _node_envs(env: dict) -> list:
    """[(host, env)] with one entry per node. Each env copy carries a single `ssh.host`, so the
    single-host readers below work unchanged on every node."""
    ssh = {k: v for k, v in (env.get("ssh") or {}).items() if k != "hosts"}
    return [(h, {**env, "ssh": {**ssh, "host": h}}) for h in _ssh_hosts(env)]


def _one_node(env: dict) -> "dict | None":
    """The env as a single-node env when it has at most one node, else None (multi-node).
    With no usable host the env is returned as-is, so the reader reports the missing host."""
    nodes = _node_envs(env)
    if len(nodes) > 1:
        return None
    return nodes[0][1] if nodes else env


def _resolve_secret(env: dict, secret_id: str) -> tuple:
    """Fetch {username,password} from AWS Secrets Manager over the env's SSH box
    (whose instance role can read it) and return (user, password). Cached per run.
    The password is NEVER printed or logged."""
    ck = (env.get("name"), secret_id)
    if ck in _secret_cache:
        return _secret_cache[ck]
    ssh = env.get("ssh") or {}
    # Any node can read the secret (same instance role), so the first one is used.
    host, user, key = (_ssh_hosts(env) or [None])[0], ssh.get("user"), ssh.get("key_path")
    if not (host and user and key):
        raise RuntimeError("secret_id set but env has no ssh block to resolve it")
    remote = ("aws secretsmanager get-secret-value --secret-id "
              f"{shlex.quote(secret_id)} --query SecretString --output text")
    cmd = ["ssh", "-i", key, "-o", "StrictHostKeyChecking=no",
           "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=12",
           f"{user}@{host}", remote]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError(f"secret fetch failed: {(r.stderr or '').strip()[:120]}")
    d = json.loads(r.stdout.strip())
    creds = (d["username"], d["password"])
    _secret_cache[ck] = creds
    return creds


def _creds(env: dict, block: dict) -> tuple:
    """Return (user, password) for a pg/oracle block — resolving `secret_id` from
    Secrets Manager when present, else using the block's own user/password."""
    if block.get("secret_id"):
        return _resolve_secret(env, block["secret_id"])
    return block.get("user"), block.get("password")


_RLS_EMPTY_NOTE = ("0 rows. On 7.6 Postgres, row-level security returns NO rows and NO error when no "
                   "tenant is set — re-run with --tenant -99999 (all tenants) or --tenant <id> before "
                   "concluding the data is absent.")


def _pg(env: dict, sql: str, tenant: int | None = None) -> dict:
    pg = env.get("postgres")
    if not pg:
        return {"available": False, "reason": "no postgres block for this env"}
    if not _readonly(sql):
        return {"available": True, "error": "rejected: only a single read-only SELECT is allowed"}
    try:
        import psycopg2  # optional dep
    except ImportError:
        return {"available": False, "reason": "psycopg2 not installed"}
    schema = pg.get("schema")
    opts = "-c default_transaction_read_only=on" + (f" -c search_path={schema}" if schema else "")
    try:
        pg_user, pg_pass = _creds(env, pg)
        conn = psycopg2.connect(
            host=pg["host"], port=pg.get("port", 5432), dbname=pg["dbname"],
            user=pg_user, password=pg_pass, connect_timeout=10,
            options=opts,
        )
        with conn, conn.cursor() as cur:
            if tenant is not None:
                # Transaction-local (is_local=true) and allowed in a read-only transaction.
                cur.execute("SELECT set_config('pvs.tenant_id', %s, true)", (str(int(tenant)),))
            cur.execute(sql)
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = cur.fetchmany(200)
            rls = False
            if not rows and tenant is None:
                cur.execute("SELECT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = "
                            "c.relnamespace WHERE c.relrowsecurity AND n.nspname = ANY(current_schemas(false)))")
                rls = bool(cur.fetchone()[0])
        conn.close()
        res = {"available": True, "columns": cols, "rows": rows, "rowcount": len(rows)}
        if tenant is not None:
            res["tenant"] = int(tenant)
        elif rls:
            res["note"] = _RLS_EMPTY_NOTE
        return res
    except Exception as e:  # connection/query errors → let the agent degrade
        return {"available": True, "error": f"{type(e).__name__}: {e}"}


#  ── TLS for Oracle sources ────────────────────────────────────────────────────
#  SECURITY-SENSITIVE — reviewed changes only.
#
#  Some PVS databases (the PVA/EudraVigilance data hub) listen on TCPS with a
#  certificate they signed themselves, so the default trust store rejects them
#  ("[SSL: CERTIFICATE_VERIFY_FAILED] self-signed certificate") and Route A loses
#  those sources entirely.
#
#  The answer is to PIN that one certificate, not to switch verification off. A
#  source opts in by adding `tls_ca:` to its envs.yml block; every other source is
#  untouched and keeps the default system trust store.
#
#  Hostname checking is delegated to Oracle rather than dropped: these certs carry
#  no subjectAltName, and Python's ssl matches hostnames via SAN only, so
#  check_hostname can never succeed against them. Oracle instead matches the
#  server's DN against SSL_SERVER_CERT_DN from the DSN — which is why a pinned
#  source is REFUSED below if its DSN omits that DN. Verification is moved, never
#  removed.
_SSL_SERVER_CERT_DN = re.compile(r"SSL_SERVER_CERT_DN\s*=", re.I)


def _ssl_context_for(src: dict) -> tuple:
    """Build an SSLContext for a source that pins its own CA/certificate.

    Returns (context, error). (None, None) means "not configured" — connect with
    oracledb's default handling, exactly as before.
    """
    ca = (src.get("tls_ca") or "").strip()
    if not ca:
        return None, None

    path = Path(ca).expanduser()
    if not path.is_file():
        return None, f"tls_ca not found: {path}"

    # Pinning replaces Python's hostname check with Oracle's DN check, so the DN
    # has to actually be there. Without it nothing would verify the server's
    # identity, which would make this a downgrade rather than a fix.
    if not _SSL_SERVER_CERT_DN.search(src.get("dsn") or ""):
        return None, ("tls_ca is set but the DSN has no SSL_SERVER_CERT_DN; refusing to "
                      "pin without server-DN matching (identity would be unverified)")

    try:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.load_verify_locations(cafile=str(path))
    except Exception as e:  # noqa: BLE001 - a bad PEM must not crash the agent
        return None, f"could not load tls_ca {path}: {type(e).__name__}: {e}"

    ctx.verify_mode = ssl.CERT_REQUIRED          # chain is still verified, against the pin
    ctx.check_hostname = False                   # see note above: Oracle matches the DN
    return ctx, None


_SAFE_PROC = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?")


def _oracle(env: dict, sql: str, source: str | None = None, tenant: int | None = None) -> dict:
    """Read-only query against a named external Oracle source (pva/faers/eudra/
    spotfire/vaers/vigibase/jader). These sources are read-only by config; we also
    enforce SELECT-only. Use to VERIFY whether a bug's origin is external data."""
    sources = env.get("oracle_sources") or {}
    if not sources:
        return {"available": False, "reason": "no oracle_sources configured for this env"}
    if not source:
        return {"available": True, "error": f"specify --source; available: {sorted(sources)}"}
    src = sources.get(source)
    if not src:
        return {"available": True, "error": f"unknown source '{source}'; available: {sorted(sources)}"}
    if not _readonly(sql):
        return {"available": True, "error": "rejected: only a single read-only SELECT is allowed"}
    try:
        import oracledb  # optional dep (thin mode, no client libs)
    except ImportError:
        return {"available": False, "reason": "oracledb not installed"}
    try:
        ora_user, ora_pass = _creds(env, src)
        ssl_ctx, ssl_err = _ssl_context_for(src)
        if ssl_err:
            return {"available": True, "source": source, "error": f"TLS config: {ssl_err}"}
        kwargs = {"user": ora_user, "password": ora_pass, "dsn": src["dsn"]}
        if ssl_ctx is not None:
            # ssl_server_dn_match keeps Oracle's own identity check on; it is what
            # stands in for Python's (SAN-only, therefore unusable) hostname check.
            kwargs["ssl_context"] = ssl_ctx
            kwargs["ssl_server_dn_match"] = True
        conn = oracledb.connect(**kwargs)
        with conn.cursor() as cur:
            if tenant is not None:
                # VPD hides other tenants' rows (0 rows, no error). Set the session's tenant the way
                # the app does (TenantVpdContextUtil: PKG_MART_SET_CONTEXT.SET_CONTEXT(?)); session
                # state only, bind variable, procedure name fixed per source. -99999 = all tenants.
                proc = src.get("tenant_context_proc") or "PKG_MART_SET_CONTEXT.SET_CONTEXT"
                if not _SAFE_PROC.fullmatch(proc):
                    conn.close()
                    return {"available": True, "source": source, "error": f"unsafe tenant_context_proc {proc!r}"}
                cur.callproc(proc, [int(tenant)])
            cur.execute(sql)
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = cur.fetchmany(200)
        conn.close()
        out = {"available": True, "source": source, "columns": cols, "rows": rows, "rowcount": len(rows)}
        if tenant is not None:
            out["tenant_context"] = int(tenant)
        return out
    except Exception as e:  # noqa: BLE001 - degrade, never crash the agent
        return {"available": True, "source": source, "error": f"{type(e).__name__}: {e}"}


_THREAD_HEAD = re.compile(r'^"([^"]+)"')
_APP_FRAME = re.compile(r"^\s+at ((?:com\.rxlogix|grails\.plugins\.orm\.auditable|com\.rxlogix\.audit)[\w.$]*\.[\w$<>]+)\(")


def threads(env: dict, samples: int = 15, interval: int = 2, match: str = "exec-") -> dict:
    """Sampled thread dumps of the app JVM in the env's container ("poor man's profiler").
    Read-only: jcmd Thread.print / jstack only. For each sample, every thread whose name contains
    `match` (default: Tomcat request threads) is reduced to its top application frame; frames are
    counted across samples, so where a slow request spends its time shows as the largest count.
    Start it, then trigger the slow action in the app while it samples."""
    ssh = env.get("ssh") or {}
    host, user, key = (_ssh_hosts(env) or [None])[0], ssh.get("user"), ssh.get("key_path")
    if not (host and user and key):
        return {"available": False, "reason": "ssh block missing host/user/key_path"}
    cont = (ssh.get("containers") or [None])[0]
    if not cont:
        return {"available": False, "reason": "no container configured for this env's ssh block"}
    samples, interval = max(1, min(30, int(samples))), max(1, min(5, int(interval)))
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,40}", match or ""):
        return {"available": False, "reason": f"--match must be a plain thread-name fragment, got {match!r}"}
    inner = (f"P=$(pgrep -f 'java' | head -1); [ -n \"$P\" ] || {{ echo __NOJAVA__; exit 0; }}; "
             f"for i in $(seq {samples}); do echo __SAMPLE__; "
             "( jcmd $P Thread.print 2>/dev/null || jstack $P 2>/dev/null || echo __NOTOOL__ ); "
             f"sleep {interval}; done")
    qc = shlex.quote(cont)
    remote = (f"docker exec {qc} sh -c {shlex.quote(inner)} 2>/dev/null"
              f" || sudo -n docker exec {qc} sh -c {shlex.quote(inner)}")
    cmd = ["ssh", "-i", key, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
           "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=12", f"{user}@{host}", remote]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=samples * (interval + 8) + 30)
    except subprocess.TimeoutExpired:
        return {"available": False, "reason": "thread sampling timed out"}
    if r.returncode == 255 and not (r.stdout or "").strip():
        return {"available": False, "reason": "ssh failed: " + _ssh_err(r.stderr)}
    out = r.stdout or ""
    if "__NOJAVA__" in out:
        return {"available": False, "reason": f"no java process found in container {cont}"}
    if "__NOTOOL__" in out and "\tat " not in out and "   at " not in out:
        return {"available": False, "reason": f"neither jcmd nor jstack exists in container {cont} (JRE-only image)"}
    top: dict = {}
    busy, total, example = 0, 0, {}
    for sample in out.split("__SAMPLE__")[1:]:
        name, frames = None, []
        for line in sample.splitlines() + ['"__end__"']:
            h = _THREAD_HEAD.match(line)
            if h:
                if name and match in name:
                    total += 1
                    app = [f for f in frames if _APP_FRAME.match(f)]
                    if app:
                        busy += 1
                        k = _APP_FRAME.match(app[0]).group(1)
                        top[k] = top.get(k, 0) + 1
                        example.setdefault(k, "\n".join(app[:25]))
                name, frames = h.group(1), []
            elif name:
                frames.append(line)
    ranked = sorted(top.items(), key=lambda kv: -kv[1])
    return {"available": True, "container": cont, "samples": samples, "interval_s": interval,
            "matched_thread_samples": total, "in_app_code": busy,
            "top_app_frames": [f"x{n:<4} {k}" for k, n in ranked[:25]],
            "example_stacks": {k: example[k] for k, _ in ranked[:3]},
            "note": "count = thread-samples whose top application frame was this method; "
                    "a slow request shows as the dominant entry"}


def _ssh_err(stderr: str) -> str:
    """ssh's error text without the known-hosts notice it prints on every connect
    (UserKnownHostsFile=/dev/null), which otherwise fills the 160-char reason and hides the cause."""
    lines = [l for l in (stderr or "").splitlines()
             if l.strip() and not l.startswith("Warning: Permanently added")]
    return " | ".join(lines).strip()[:300] or "(no error text)"


#  ── on-disk application logs (fallback behind `docker logs`) ─────────────────
#  `docker logs` is the richer source and stays PRIMARY: it carries the live
#  stdout stream. But it only reaches back to the last container start, so any
#  incident older than that is invisible there — which is how several tickets
#  ended up reasoning from no log evidence at all.
#
#  The Grails app also writes dated files on the box
#  (<log_dir>/pvsignal-<container>-DD-Mon-YYYY.log, months of history). We search
#  those ONLY when docker logs yields nothing, so behaviour is unchanged whenever
#  the container stream already covers the window.
_DEFAULT_APP_LOG_DIR = "/home/ec2-user/apps/.signal"
_MAX_LOG_DAYS = 14          # cap the glob so a wide --since can't fan out unboundedly


def _since_days(since: str) -> int:
    """Days of dated log files a `--since` window spans (docker-style: 3h / 7d)."""
    m = re.fullmatch(r"\s*(\d+)\s*([hdm])\s*", since or "", re.I)
    if not m:
        return 1
    n, unit = int(m.group(1)), m.group(2).lower()
    hours = n if unit == "h" else n * 24 if unit == "d" else max(1, n // 60)
    return max(1, min(_MAX_LOG_DAYS, -(-hours // 24)))   # ceil, clamped


# envs.yml `ssh.log_file_globs`: the dated file names of a product whose logs are not PVS's
# `pvsignal-<container>-DD-Mon-YYYY.log`, e.g. PVR: ["pvreports-*-{date}.*.log", "catalina.{date}.log"].
# `{date}` is filled with `ssh.log_date_format` (strftime, default %Y-%m-%d). Unset = PVS naming.
_SAFE_GLOB = re.compile(r"[A-Za-z0-9._*{}-]+")
_SAFE_DATE_FMT = re.compile(r"[%A-Za-z._-]+")
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _custom_globs(ssh: dict) -> list:
    g = ssh.get("log_file_globs") or []
    return [g] if isinstance(g, str) else list(g)


def _log_layout_error(ssh: dict) -> "str | None":
    """Reason the configured file layout is unsafe to interpolate into the remote shell, else None."""
    for g in _custom_globs(ssh):
        if not isinstance(g, str) or "/" in g or not _SAFE_GLOB.fullmatch(g):
            return f"unsafe ssh.log_file_globs entry in envs.yml: {g!r}"
    fmt = ssh.get("log_date_format") or "%Y-%m-%d"
    if not _SAFE_DATE_FMT.fullmatch(str(fmt)):
        return f"unsafe ssh.log_date_format in envs.yml: {fmt!r}"
    return None


def _day_globs(log_dir: str, day, ssh: "dict | None" = None) -> list:
    """The dated log file glob(s) for one calendar day."""
    base = log_dir.rstrip('/')
    custom = _custom_globs(ssh or {})
    if not custom:
        return [f"{base}/pvsignal-*-{day.strftime('%d-%b-%Y')}.log"]
    d = day.strftime((ssh or {}).get("log_date_format") or "%Y-%m-%d")
    return [f"{base}/{g.replace('{date}', d)}" for g in custom]


def _app_log_globs(log_dir: str, since: str, ssh: "dict | None" = None) -> list:
    """One glob per calendar day in the window (per configured file pattern), newest first."""
    today = _dt.date.today()
    out = []
    for back in range(_since_days(since)):
        out += _day_globs(log_dir, today - _dt.timedelta(days=back), ssh)
    return out


_MAX_DATE_SPAN = 3         # --date: that day ±1, so an incident near midnight / a UTC-vs-IST shift is still caught
_MAX_CONTEXT = 80          # --context lines after each hit, enough for a full app stack frame list


def _dated_log_globs(log_dir: str, on_date: str, ssh: "dict | None" = None) -> list:
    """Globs for the dated files around a specific calendar day (YYYY-MM-DD).

    The `--since` window is anchored at today and capped at 14 days, so a ticket
    raised weeks ago could never reach its own incident even though the box keeps
    months of dated files. `--date` targets the ticket's day directly."""
    day = _dt.date.fromisoformat(on_date)
    return [g for off in range(-(_MAX_DATE_SPAN // 2), _MAX_DATE_SPAN // 2 + 1)
            for g in _day_globs(log_dir, day + _dt.timedelta(days=off), ssh)]


def _logs_one(env: dict, pattern: str, since: str = "3h", container: str | None = None,
          on_date: str | None = None, context: int = 0) -> dict:
    """Read-only log search over SSH via `docker logs <c> | grep`. Never writes.

    The service log files on the box are root-owned, so we read through Docker's
    json logs (works as the ssh user). `pattern` is shell-quoted; the remote
    command is a fixed docker-logs|grep pipeline — no arbitrary execution."""
    ssh = env.get("ssh") or {}
    host, user, key = ssh.get("host"), ssh.get("user"), ssh.get("key_path")
    if not (host and user and key):
        return {"available": False, "reason": "ssh block missing host/user/key_path"}
    containers = [container] if container else (ssh.get("containers") or [])
    if not containers and not _custom_globs(ssh):
        return {"available": False, "reason": "no containers configured for this env's ssh block"}

    qpat, qsince = shlex.quote(pattern), shlex.quote(since)
    log_dir = ssh.get("log_dir") or _DEFAULT_APP_LOG_DIR
    # The globs must stay UNQUOTED so the remote shell expands `*`; shlex.quote
    # would turn them into literal filenames that match nothing. Since they are
    # therefore interpolated raw, the dir (trusted envs.yml config) is restricted
    # to a plain path charset so it cannot inject shell syntax.
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", log_dir or ""):
        return {"available": False, "reason": f"unsafe ssh.log_dir in envs.yml: {log_dir!r}"}
    bad = _log_layout_error(ssh)
    if bad:
        return {"available": False, "reason": bad}
    if on_date:
        try:
            globs = " ".join(_dated_log_globs(log_dir, on_date, ssh))
        except ValueError:
            return {"available": False, "reason": f"--date must be YYYY-MM-DD, got {on_date!r}"}
    else:
        globs = " ".join(_app_log_globs(log_dir, since, ssh))
    ctx = max(0, min(_MAX_CONTEXT, int(context or 0)))
    grep_ctx = f"-A {ctx} " if ctx else ""
    keep = 60 + 60 * ctx // 4      # keep whole stack traces when context is requested

    def _ssh(remote: str) -> tuple:
        cmd = ["ssh", "-i", key, "-o", "StrictHostKeyChecking=no",
               "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=12",
               f"{user}@{host}", remote]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if _custom_globs(ssh):   # PVR's log4j pattern colours the level: drop the escape codes
                r.stdout = _ANSI.sub("", r.stdout or "")
            # 255 is ssh's own failure (network/auth), not grep's "no match" (1). Surface it,
            # or an unreachable box reads as "no matching lines" and the agent concludes
            # the incident left no trace.
            if r.returncode == 255 and not (r.stdout or "").strip():
                return "", "error: ssh failed: " + _ssh_err(r.stderr)
            return (r.stdout or "").strip(), None
        except subprocess.TimeoutExpired:
            return "", "error: ssh/log query timed out"
        except Exception as e:  # noqa: BLE001 - degrade, never crash the agent
            return "", f"error: {type(e).__name__}: {e}"

    results, sources = {}, {}
    if on_date:
        # docker logs only reach back to the last container start, so a past day is
        # served by the dated files alone (they are shared by every container).
        f_out, f_err = _ssh(f"( sudo -n grep -ihE {grep_ctx}{qpat} {globs} 2>/dev/null"
                            f" || grep -ihE {grep_ctx}{qpat} {globs} 2>/dev/null ) | tail -{keep}")
        label = f"app log files ({log_dir}, {on_date} ±{_MAX_DATE_SPAN // 2}d)"
        results["app-logs"] = f_err or f_out[-20000:] or "(no matching lines on those days)"
        sources["app-logs"] = label
        return {"available": True, "date": on_date, "matches": results, "sources": sources}
    if not containers:
        # Custom file layout and no container: the dated files are the only source.
        f_out, f_err = _ssh(f"( sudo -n grep -ihE {grep_ctx}{qpat} {globs} 2>/dev/null"
                            f" || grep -ihE {grep_ctx}{qpat} {globs} 2>/dev/null ) | tail -{keep}")
        label = f"app log files ({log_dir}, {_since_days(since)}d)"
        results["app-logs"] = f_err or f_out[-6000:] or "(no matching lines in window)"
        sources["app-logs"] = label
        return {"available": True, "since": since, "matches": results, "sources": sources}
    for c in containers:
        qc = shlex.quote(c)
        # PRIMARY: docker logs (try docker, fall back to sudo docker); read-only.
        out, err = _ssh(f"( docker logs {qc} --since {qsince} 2>&1 || sudo -n docker logs {qc} --since {qsince} 2>&1 )"
                        f" | grep -iE {qpat} | tail -60")
        if err:
            results[c], sources[c] = err, "docker logs"
            continue

        # How far back does the container stream actually reach? `docker logs` is
        # bounded by the last container start, so a wider --since is only partly
        # served by it — having *some* hits does not mean the window was covered.
        start, _ = _ssh(f"( docker logs --timestamps {qc} 2>&1 | head -1"
                        f" || sudo -n docker logs --timestamps {qc} 2>&1 | head -1 ) | cut -c1-10")
        covered = True
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", start or "")
        if m:
            oldest = _dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            covered = oldest <= _dt.date.today() - _dt.timedelta(days=_since_days(since) - 1)

        if out and covered:
            results[c], sources[c] = out[-6000:], "docker logs"
            continue

        # FALLBACK: the dated on-disk app logs, which reach back months. Used when
        # docker found nothing, or when its stream starts after the requested
        # window — the case that previously left older incidents invisible.
        f_out, f_err = _ssh(f"( sudo -n grep -ihE {grep_ctx}{qpat} {globs} 2>/dev/null"
                            f" || grep -ihE {grep_ctx}{qpat} {globs} 2>/dev/null ) | tail -{keep}")
        label = f"app log files ({log_dir}, {_since_days(since)}d)"
        if f_err and not out:
            results[c], sources[c] = f_err, label
        elif f_out and out:
            results[c] = (f"--- docker logs (from {start or '?'}) ---\n{out}\n"
                          f"--- {label} ---\n{f_out}")[-9000:]
            sources[c] = f"docker logs + {label}"
        elif f_out:
            results[c], sources[c] = f_out[-6000:], label
        elif out:
            results[c], sources[c] = out[-6000:], "docker logs"
        else:
            results[c] = "(no matching lines in window — checked docker logs and on-disk app logs)"
            sources[c] = "both (empty)"
    return {"available": True, "since": since, "matches": results, "sources": sources}


#  ── reported-time incident errors (collected by the HARNESS, not left to the agent) ──
#  Every Route-A ticket is debugged against the server log of the time it was
#  REPORTED. Searching recent logs only is how tickets got "no stack trace" /
#  "already fixed" verdicts while the real exception sat in that day's file.
_INCIDENT_FRAME_NOISE = re.compile(
    r"^\s+at (org\.(apache|springframework|codehaus|hibernate|grails\.(web|core|plugins|orm))|"
    r"java\.base|jdk\.|sun\.|groovy\.lang|io\.micronaut|net\.bull|javax\.servlet)")
_INCIDENT_FRAME_NOISE_ERE = (   # same filter for grep -E on the box, applied before the byte cap
    r"^[[:space:]]+at (org\.(apache|springframework|codehaus|hibernate|grails\.(web|core|plugins|orm))|"
    r"java\.base|jdk\.|sun\.|groovy\.lang|io\.micronaut|net\.bull|javax\.servlet)")
_TS_LINE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")


def _parse_jira_ts(ts: str) -> "_dt.datetime | None":
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return _dt.datetime.strptime(ts.strip(), fmt)
        except (ValueError, AttributeError):
            continue
    return None


def _incident_errors_one(env: dict, reported_at: str, hours_before: int = 6, hours_after: int = 1,
                    max_blocks: int = 15, frames_per_block: int = 25) -> dict:
    """Unique ERROR blocks (message + trimmed stack) logged around the ticket's reported time.

    reported_at: Jira `created` (e.g. 2026-09-28T12:29:55.137+0530). The window is converted
    to the log's timezone (UTC unless envs.yml ssh.log_tz_offset_minutes says otherwise).
    Fails loud — never reports "nothing found" when the box or the day's files are unreadable."""
    ssh = env.get("ssh") or {}
    host, user, key = ssh.get("host"), ssh.get("user"), ssh.get("key_path")
    if not (host and user and key):
        return {"available": False, "reason": "ssh block missing host/user/key_path"}
    log_dir = ssh.get("log_dir") or _DEFAULT_APP_LOG_DIR
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", log_dir):
        return {"available": False, "reason": f"unsafe ssh.log_dir in envs.yml: {log_dir!r}"}
    bad = _log_layout_error(ssh)
    if bad:
        return {"available": False, "reason": bad}
    custom = bool(_custom_globs(ssh))
    when = _parse_jira_ts(reported_at or "")
    if when is None:
        return {"available": False, "reason": f"unparseable reported time {reported_at!r}"}
    log_tz = _dt.timezone(_dt.timedelta(minutes=int(ssh.get("log_tz_offset_minutes") or 0)))
    start = (when - _dt.timedelta(hours=hours_before)).astimezone(log_tz)
    end = (when + _dt.timedelta(hours=hours_after)).astimezone(log_tz)

    hours, files, t = [], [], start.replace(minute=0, second=0, microsecond=0)
    while t <= end:
        hours.append(t.strftime("%Y-%m-%d %H"))
        for f in _day_globs(log_dir, t.date(), ssh):
            if f not in files:
                files.append(f)
        t += _dt.timedelta(hours=1)
    # Fixed shape; the hour list and file globs are built from dates, never from user text.
    # Hours nearest the reported time are read FIRST, each with its own byte budget, and framework
    # frames are dropped server-side. A single chronological read capped at 4 MB used to stop at
    # 08:42 on a noisy box and lose PVS-106454's whole incident (09:38-10:59, reported 10:24 UTC).
    hours.sort(key=lambda h: abs(_dt.datetime.strptime(h, "%Y-%m-%d %H").replace(tzinfo=log_tz) - when))
    per_hour = 4000000 // max(1, len(hours))
    fl = " ".join(files)
    steps = []
    for h in hours:
        pat = "^" + h.replace(" ", "[ ]") + (r":[0-9:.,]+ .{0,80}ERROR" if custom else r":[0-9:.]+ +ERROR ")
        steps.append(f"( sudo -n grep -hE -A 60 {shlex.quote(pat)} {fl} 2>/dev/null"
                     f" || grep -hE -A 60 {shlex.quote(pat)} {fl} 2>/dev/null )"
                     f" | grep -vE {shlex.quote(_INCIDENT_FRAME_NOISE_ERE)} | head -c {per_hour}")
    remote = (f"ls {fl} >/dev/null 2>&1 || {{ echo __NOFILES__; exit 0; }}; " + "; ".join(steps))
    cmd = ["ssh", "-i", key, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
           "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=12", f"{user}@{host}", remote]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        return {"available": False, "reason": "ssh/log read timed out"}
    if r.returncode == 255:
        return {"available": False, "reason": "ssh failed (VPN/Zscaler?): " + _ssh_err(r.stderr)}
    out = r.stdout or ""
    if custom:
        out = _ANSI.sub("", out)
    window = f"{start:%Y-%m-%d %H:%M} → {end:%Y-%m-%d %H:%M} (log time)"
    if "__NOFILES__" in out:
        return {"available": True, "window": window, "blocks": [],
                "note": "the dated log files for that window are no longer on the server"}

    # Split into blocks: an ERROR line plus its continuation (stack) lines.
    blocks, cur = [], None
    for line in out.splitlines():
        if line == "--":
            continue
        if _TS_LINE.match(line):
            if cur:
                blocks.append(cur)
            cur = [line] if re.search(r"\sERROR\s", line) else None
            continue
        if cur is not None and len(cur) < frames_per_block and line.strip() \
                and not _INCIDENT_FRAME_NOISE.match(line):
            cur.append(line.rstrip())
    if cur:
        blocks.append(cur)
    # Per-hour reads overlap through `-A` context, so the same ERROR line can arrive twice.
    seen: set = set()
    blocks = [b for b in blocks if not (b[0] in seen or seen.add(b[0]))]
    near_from = (when - _dt.timedelta(minutes=90)).astimezone(log_tz).strftime("%Y-%m-%d %H:%M")
    near_to = (when + _dt.timedelta(minutes=30)).astimezone(log_tz).strftime("%Y-%m-%d %H:%M")

    # Group by WHERE it failed (logger + method) and WHAT was thrown, with ids/numbers masked.
    # Grouping on the raw message let one background error that varies only by id ("Rejected update
    # of SystemPreConfig id=… from tenant 3 / 4 / 283 …") fill every slot, and PVS-106454's agent
    # never saw the fetchAlertDetails NPE or the ICR listByExecutedConfig MissingMethodException.
    uniq: dict = {}
    for b in blocks:
        m = _ORIGIN.search(b[0])
        origin = f"{m.group(2)}.{m.group(3)}" if m else "?"
        if not m and custom:   # PVR: "<ts> - M: APPServer ERROR  <logger> ..." — group on the logger
            lm = re.search(r"\sERROR\s+([\w.$]+)", b[0])
            origin = lm.group(1) if lm else "?"
        request = bool(m and _REQUEST_THREAD.search(m.group(1)))
        exc = next((l.strip() for l in b[1:] if re.match(r"^[\w.$]+(Exception|Error)\b", l.strip())), "")
        exc_cls = exc.split(":", 1)[0]
        msg = _mask_ids(re.sub(r"^.*?(▶|>) ", "", b[0]))
        sig = (origin, _mask_ids(exc)[:100] or msg[:80])   # two different NPEs at one site stay apart
        near = near_from <= b[0][:16] <= near_to
        if sig in uniq:
            u = uniq[sig]
            u["count"] += 1
            u["first"], u["last"] = min(u["first"], b[0][:23]), max(u["last"], b[0][:23])
            u["near_report"] = u["near_report"] or near
        else:
            uniq[sig] = {"count": 1, "first": b[0][:23], "last": b[0][:23], "origin": origin,
                         "near_report": near,
                         "request_thread": request, "exception": exc_cls, "message": msg[:200],
                         "exception_text": _mask_ids(exc)[:130],
                         "text": "\n".join(b)[:2500]}
    # User-facing failures first, then those logged in the 90 min before the report, then frequency.
    ranked = sorted(uniq.values(), key=lambda x: (not x["request_thread"], not x["near_report"],
                                                 -x["count"], x["first"]))
    by_origin = [f"x{u['count']:<5} {'HTTP' if u['request_thread'] else 'bg  '}{'*' if u['near_report'] else ' '} {u['first'][11:19]}-"
                 f"{u['last'][11:19]}  {u['origin']}  {u['exception_text'] or u['message'][:90]}"
                 for u in ranked[:_MAX_ORIGINS]]
    return {"available": True, "window": window, "distinct_errors": len(uniq),
            "total_errors": len(blocks), "by_origin": by_origin,
            "deployed_build": deployed_build(env), "blocks": ranked[:max_blocks]}


# "… ERROR [host] --- [thread] logger .method:line ▶ message"
_ORIGIN = re.compile(r"--- \[([^\]]*)\] +([\w.$]+) +\.([\w$]+):-?\d+")
_REQUEST_THREAD = re.compile(r"exec-\d+")          # tomcat http-nio-8443-exec-N (truncated in the log)
_MAX_ORIGINS = 60


def _mask_ids(text: str) -> str:
    return re.sub(r"\b\d+\b", "N", text)


def _deployed_build_one(env: dict) -> dict:
    """Commit and build time of the WAR running in the pvs container (git.properties / grails.build.info).
    A fix merged after `build_time` is NOT on the env, however green its PR is (PVS-106454: ICR broke on
    a build cut 7h before the PVS-105866 fix merged)."""
    ssh = env.get("ssh") or {}
    host, user, key = ssh.get("host"), ssh.get("user"), ssh.get("key_path")
    if not (host and user and key):
        return {"available": False, "reason": "ssh block missing host/user/key_path"}
    inner = ("cd /usr/local/tomcat/webapps/signal/WEB-INF/classes 2>/dev/null || exit 3; "
             "grep -hE '^git\\.(commit\\.id|commit\\.message\\.short|branch)=' git.properties; "
             "grep -hE '^build\\.time=' META-INF/grails.build.info")
    remote = (f"docker exec pvs sh -c {shlex.quote(inner)} 2>/dev/null"
              f" || sudo -n docker exec pvs sh -c {shlex.quote(inner)}")
    cmd = ["ssh", "-i", key, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
           "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=12", f"{user}@{host}", remote]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return {"available": False, "reason": "ssh timed out"}
    kv = dict(l.split("=", 1) for l in (r.stdout or "").splitlines() if "=" in l)
    if not kv.get("git.commit.id"):
        return {"available": False, "reason": "build info not readable in the pvs container"}
    return {"available": True, "commit": kv["git.commit.id"], "branch": kv.get("git.branch", ""),
            "build_time": kv.get("build.time", "").replace("\\", ""),
            "last_merge": kv.get("git.commit.message.short", "").replace("\\", "")}


#  ── post-deploy smoke check ──
#  Runtime-linkage failures that compile fine and that unit specs miss: dispatch errors from the
#  Grails @Transactional `$tt__` copies under grails-melody (PVS-105866: a Class-typed service
#  param threw MissingMethodException on every ICR grid load), and classpath/linkage breaks.
_SMOKE_PATTERN = (r"(MissingMethodException|MissingPropertyException|NoSuchMethodError|NoSuchFieldError"
                  r"|NoClassDefFoundError|ClassNotFoundException|AbstractMethodError|IncompatibleClassChangeError)")
_SMOKE_LINE = re.compile(r"([\w.$]+(?:Exception|Error)): (.*)")
# Pre-existing, deploy-independent lines that would otherwise fail every run. Still reported
# under known_noise so they stay visible; add here only after confirming they predate a deploy.
_SMOKE_KNOWN_NOISE = (
    "CreditCard constraint only applies to a String property",   # GORM constraint warning, bursts on devmt + ah-bqa 2026-10-28
)


def _deploy_smoke_one(env: dict, since: str = "2h") -> dict:
    """Distinct runtime-linkage exceptions in the pvs container log since `since`, most frequent first.
    Run after every deploy; any `$tt__` hit is a transactional-service dispatch break.
    Counts server-side (grep|sort|uniq) so noisy lines cannot truncate real failures out of view."""
    ssh = env.get("ssh") or {}
    host, user, key = ssh.get("host"), ssh.get("user"), ssh.get("key_path")
    if not (host and user and key):
        return {"available": False, "env_name": env.get("name"), "reason": "ssh block missing host/user/key_path"}
    if not re.fullmatch(r"\d{1,3}[smh]", since or ""):
        return {"available": False, "env_name": env.get("name"), "reason": f"--since must look like 30m / 2h, got {since!r}"}
    # Fixed pipeline; the only interpolated values are the validated `since` and a constant pattern.
    pipeline = (f"docker logs --since {since} pvs 2>&1 | grep -oE {shlex.quote(_SMOKE_PATTERN + ': .*')}"
                " | sed -E 's/ values: \\[.*//' | cut -c1-300 | sort | uniq -c | sort -rn | head -50")
    remote = f"( {pipeline} ) 2>/dev/null || ( sudo -n sh -c {shlex.quote(pipeline)} )"
    cmd = ["ssh", "-i", key, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
           "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=12", f"{user}@{host}", remote]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        return {"available": False, "env_name": env.get("name"), "reason": "ssh/log read timed out"}
    if r.returncode == 255:
        return {"available": False, "env_name": env.get("name"),
                "reason": "ssh failed (VPN/Zscaler?): " + _ssh_err(r.stderr)}
    failures, noise = [], []
    for line in (r.stdout or "").splitlines():
        m = re.match(r"\s*(\d+) (.*)", line)
        if not m or not _SMOKE_LINE.match(m.group(2)):
            continue
        row = {"count": int(m.group(1)), "signature": m.group(2)}
        (noise if any(n in row["signature"] for n in _SMOKE_KNOWN_NOISE) else failures).append(row)
    return {"available": True, "env_name": env.get("name"), "since": since,
            "status": "FAIL" if failures else "PASS",
            "transactional_dispatch_failures": sum(f["count"] for f in failures if "$tt__" in f["signature"]),
            "failures": failures, "known_noise": noise}


#  ── scheduler / JVM health ──
#  Alerts that sit in "Scheduled" and never start are usually a stuck scheduler, not a code path:
#  PVS-106440 (75freshsiab-bqa): QuantitativeReportJob last fired 28-Oct 21:18 UTC and its next fire
#  (21:22) was 9h overdue, alongside heap OOMs from 21:2x, while the bot blamed a run-date defect that
#  cannot stop pickup (getNextConfigurationToExecute: nextRunDate <= now). The Quartz tables are the
#  proof; logs are not — the executor jobs log nothing when idle, and other threads keep logging.
_ALERT_EXECUTOR_JOBS = ("QuantitativeReportJob", "ScheduledReportJob", "MasterAlertExecutorJob",
                        "EVDASAlertJob", "LiteratureAlertJob", "FaersAlertExecutorJob", "VaersAlertExecutorJob",
                        "VigibaseAlertExecutorJob", "JaderAlertExecutorJob")
_OVERDUE_MIN = 10
_SCHED_FIELDS = ("NOW", "STARTED", "OOM", "LAST_OOM", "LAST_PICKUP")


def _quartz_state(env: dict) -> dict:
    """Alert-executor triggers whose next fire time has passed, plus the scheduler heartbeat."""
    names = ",".join(f"'com.rxlogix.jobs.{j}'" for j in _ALERT_EXECUTOR_JOBS)   # constants only
    trig = _pg(env, "select job_name, trigger_state,"
                    " to_char(to_timestamp(prev_fire_time/1000) at time zone 'utc','YYYY-MM-DD HH24:MI:SS'),"
                    " to_char(to_timestamp(next_fire_time/1000) at time zone 'utc','YYYY-MM-DD HH24:MI:SS'),"
                    " round(extract(epoch from now() - to_timestamp(next_fire_time/1000))/60)"
                    f" from qrtz_triggers where job_name in ({names}) order by job_name", tenant=-99999)
    beat = _pg(env, "select instance_name,"
                    " to_char(to_timestamp(last_checkin_time/1000) at time zone 'utc','YYYY-MM-DD HH24:MI:SS'),"
                    " round(extract(epoch from now() - to_timestamp(last_checkin_time/1000))/60), checkin_interval"
                    " from qrtz_scheduler_state", tenant=-99999)
    if trig.get("error") or not trig.get("available", True) or "rows" not in trig:
        return {"available": False, "reason": trig.get("error") or trig.get("reason") or "no qrtz_triggers"}
    triggers = [{"job": r[0].rsplit(".", 1)[-1], "state": r[1], "prev_fire_utc": r[2], "next_fire_utc": r[3],
                 "overdue_min": int(r[4] or 0)} for r in trig["rows"]]
    heartbeat = [{"instance": r[0], "last_checkin_utc": r[1], "minutes_ago": int(r[2] or 0), "interval_ms": r[3]}
                 for r in (beat.get("rows") or [])]
    return {"available": True, "triggers": triggers, "heartbeat": heartbeat,
            "overdue": [t for t in triggers if t["overdue_min"] > _OVERDUE_MIN and t["state"] != "PAUSED"],
            "paused": [t for t in triggers if t["state"] == "PAUSED"]}


def _jvm_log_state_one(env: dict, since: str) -> dict:
    """OutOfMemoryError count and the last alert pickup in the pvs container log. One ssh round trip."""
    ssh = env.get("ssh") or {}
    host, user, key = ssh.get("host"), ssh.get("user"), ssh.get("key_path")
    if not (host and user and key):
        return {"available": False, "reason": "ssh block missing host/user/key_path"}
    ts = "grep -oE '^[0-9]{4}-[0-9-]+ [0-9:.]+' | tail -1"
    # Fixed script; the only interpolated value is the validated `since`.
    script = (f"docker ps -q >/dev/null 2>&1 || exit 3; L=$(mktemp); docker logs --since {since} pvs > $L 2>&1; "
              "echo NOW=$(date -u '+%Y-%m-%d %H:%M:%S'); "
              "echo STARTED=$(docker inspect -f '{{.State.StartedAt}}' pvs); "
              "echo OOM=$(grep -c 'OutOfMemoryError' $L); "
              f"echo LAST_OOM=$(grep 'OutOfMemoryError' $L | {ts}); "
              "echo LAST_PICKUP=$(grep -E '\\[MT\\] selected [a-zA-Z ]*configuration' $L | tail -1 | cut -c1-260); "
              "rm -f $L")
    remote = f"( {script} ) 2>/dev/null || sudo -n sh -c {shlex.quote(script)}"
    cmd = ["ssh", "-i", key, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
           "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=12", f"{user}@{host}", remote]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        return {"available": False, "reason": "ssh/log read timed out"}
    vals = {}
    for line in (r.stdout or "").splitlines():
        k, _, v = line.partition("=")
        if k in _SCHED_FIELDS:
            vals[k] = v.strip()
    if not (vals.get("OOM") or "").isdigit():
        return {"available": False, "reason": "could not read the pvs container log: " + _ssh_err(r.stderr)}
    return {"available": True, "since": since, "server_now_utc": vals.get("NOW"),
            "container_started": vals.get("STARTED"), "out_of_memory_errors": int(vals["OOM"]),
            "last_out_of_memory": vals.get("LAST_OOM") or None, "last_alert_pickup": vals.get("LAST_PICKUP") or None}


def scheduler_health(env: dict, since: str = "1h") -> dict:
    """Can alerts start on this env right now? Read-only.
    status: STALLED (an alert-executor trigger is >10 min past its next fire time, or the scheduler
    heartbeat is >10 min old), PAUSED (an executor trigger is paused), DEGRADED (triggers fire but the
    JVM is throwing OutOfMemoryError), OK. Run it before calling 'alert never ran / stuck in Scheduled'
    a code bug."""
    if not re.fullmatch(r"\d{1,3}[smh]", since or ""):
        return {"available": False, "env_name": env.get("name"), "reason": f"--since must look like 30m / 2h, got {since!r}"}
    q = _quartz_state(env)
    jvm = _jvm_log_state(env, since)
    if not q.get("available") and not jvm.get("available"):
        return {"available": False, "env_name": env.get("name"),
                "reason": f"quartz: {q.get('reason')}; logs: {jvm.get('reason')}"}
    stale_beat = [h for h in q.get("heartbeat") or [] if h["minutes_ago"] > _OVERDUE_MIN]
    oom = jvm.get("out_of_memory_errors") or 0
    if q.get("overdue") or (q.get("heartbeat") and len(stale_beat) == len(q["heartbeat"])):
        status = "STALLED"
        note = ("Alert-executor triggers are past their fire time: the scheduler is not starting alerts of ANY "
                "type or tenant. 'Stuck in Scheduled / never ran' is an environment problem until the scheduler "
                "runs again (usually an app restart; check heap). Date/run-time defects cannot cause this.")
    elif q.get("paused"):
        status, note = "PAUSED", "An alert-executor trigger is PAUSED in Quartz; alerts of that type will not start."
    elif oom:
        status, note = "DEGRADED", "Triggers fire, but the JVM is throwing OutOfMemoryError; executions may fail or hang."
    else:
        status, note = "OK", ("Scheduler is firing" if q.get("available") else
                              "Quartz tables unreadable; no OOM in the log") + " — look at the alert itself."
    return {"available": True, "env_name": env.get("name"), "status": status, "note": note,
            "overdue_triggers": q.get("overdue"), "paused_triggers": q.get("paused"),
            "scheduler_heartbeat": q.get("heartbeat"), "jvm": jvm,
            "quartz_error": None if q.get("available") else q.get("reason")}


#  ── multi-node environments ──
#  An env behind a load balancer has several app nodes (envs.yml `ssh.hosts`), and a failing request
#  may have landed on any of them. Every log reader runs on EVERY node and tags what it found with the
#  node; a node that cannot be read is reported, never dropped, so "no error" is only ever said about
#  logs that were actually read. A single-node env returns exactly what the single-host reader returns.

def _shared_logs(env: dict) -> bool:
    """envs.yml `ssh.shared_logs: true`: the dated app log files sit on storage every node mounts (EFS),
    one file per node's container. Reading them on each node would return every error once per node,
    so file reads go through ONE reachable node; container (docker) reads stay per node."""
    return bool((env.get("ssh") or {}).get("shared_logs"))


def _first_readable(env: dict, read) -> tuple:
    """(host, result, reasons) from the first node whose `read(node_env)` is available."""
    reasons = {}
    for host, node_env in _node_envs(env):
        r = read(node_env)
        if r.get("available"):
            return host, r, reasons
        reasons[host] = r.get("reason")
    return None, None, reasons


def _unavailable(reasons: dict, **extra) -> dict:
    return {"available": False, **extra,
            "reason": "no node readable — " + "; ".join(f"{h}: {r}" for h, r in reasons.items())}


def _logs(env: dict, pattern: str, since: str = "3h", container: str | None = None,
          on_date: str | None = None, context: int = 0) -> dict:
    one = _one_node(env)
    if one is not None:
        return _logs_one(one, pattern, since=since, container=container, on_date=on_date, context=context)
    if on_date and _shared_logs(env):
        # --date reads only the dated files, which every node shares: one read covers all nodes.
        host, r, reasons = _first_readable(
            env, lambda e: _logs_one(e, pattern, since=since, container=container, on_date=on_date, context=context))
        if r is None:
            return _unavailable(reasons, nodes=list(reasons))
        return {**r, "nodes": _ssh_hosts(env), "logs_read_via": host,
                "sources": {k: f"{v} — shared by all nodes, read via {host}" for k, v in (r.get("sources") or {}).items()}}
    nodes = _node_envs(env)
    merged = {"available": False, "nodes": [h for h, _ in nodes], "matches": {}, "sources": {}}
    reasons = {}
    for host, node_env in nodes:
        r = _logs_one(node_env, pattern, since=since, container=container, on_date=on_date, context=context)
        if not r.get("available"):
            reasons[host] = r.get("reason")
            continue
        merged["available"] = True
        for k in ("since", "date"):
            if k in r:
                merged[k] = r[k]
        for src, text in (r.get("matches") or {}).items():
            label = (r.get("sources") or {}).get(src) or ""
            if _shared_logs(env) and label.startswith("app log files") and \
                    any(t == text and k.endswith(f" {src}") for k, t in merged["matches"].items()):
                continue   # the same shared files read again through another node
            merged["matches"][f"{host} {src}"] = text
            merged["sources"][f"{host} {src}"] = label
    if not merged["available"]:
        return _unavailable(reasons, nodes=merged["nodes"])
    if reasons:
        merged["unreadable_nodes"] = reasons
    return merged


def incident_errors(env: dict, reported_at: str, hours_before: int = 6, hours_after: int = 1,
                    max_blocks: int = 15, frames_per_block: int = 25) -> dict:
    one = _one_node(env)
    if one is not None:
        return _incident_errors_one(one, reported_at, hours_before=hours_before, hours_after=hours_after,
                                    max_blocks=max_blocks, frames_per_block=frames_per_block)
    if _shared_logs(env):
        # The incident reader only reads the dated files, which hold every node's errors: read them once.
        host, r, reasons = _first_readable(
            env, lambda e: _incident_errors_one(e, reported_at, hours_before=hours_before, hours_after=hours_after,
                                                max_blocks=max_blocks, frames_per_block=frames_per_block))
        if r is None:
            return _unavailable(reasons, nodes=list(reasons))
        # The build is per container, so it is still read on every node.
        builds = {h: (r.get("deployed_build") or {}) if h == host else _deployed_build_one(e)
                  for h, e in _node_envs(env)}
        commits = {b.get("commit") for b in builds.values() if b.get("available")}
        return {**r, "nodes": _ssh_hosts(env), "logs_read_via": host,
                "deployed_builds": builds, "builds_differ": len(commits) > 1}
    per_node, reasons = {}, {}
    for host, node_env in _node_envs(env):
        r = _incident_errors_one(node_env, reported_at, hours_before=hours_before, hours_after=hours_after,
                                 max_blocks=max_blocks, frames_per_block=frames_per_block)
        if r.get("available"):
            per_node[host] = r
        else:
            reasons[host] = r.get("reason")
    if not per_node:
        return _unavailable(reasons, nodes=list(reasons))
    blocks, by_origin, notes = [], [], []
    for host, r in per_node.items():
        blocks += [{**b, "node": host} for b in r.get("blocks") or []]
        by_origin += [f"[{host}] {line}" for line in r.get("by_origin") or []]
        if r.get("note"):
            notes.append(f"{host}: {r['note']}")
    # Same ranking as a single node: user-facing first, then near the report, then frequency.
    blocks.sort(key=lambda x: (not x["request_thread"], not x["near_report"], -x["count"], x["first"]))
    builds = {h: r.get("deployed_build") or {} for h, r in per_node.items()}
    commits = {b.get("commit") for b in builds.values() if b.get("available")}
    first = next(iter(per_node.values()))
    out = {"available": True, "nodes": list(per_node) + list(reasons), "window": first.get("window"),
           "distinct_errors": sum(r.get("distinct_errors", 0) for r in per_node.values()),
           "total_errors": sum(r.get("total_errors", 0) for r in per_node.values()),
           "by_origin": by_origin,
           "deployed_build": next((b for b in builds.values() if b.get("available")), {}),
           "deployed_builds": builds, "builds_differ": len(commits) > 1,
           "blocks": blocks[:max_blocks]}
    if notes:
        out["note"] = "; ".join(notes)
    if reasons:
        out["unreadable_nodes"] = reasons
    return out


def deployed_build(env: dict) -> dict:
    one = _one_node(env)
    if one is not None:
        return _deployed_build_one(one)
    builds = {h: _deployed_build_one(e) for h, e in _node_envs(env)}
    ok = [b for b in builds.values() if b.get("available")]
    if not ok:
        return {"available": False, "reason": "build info not readable on any node", "nodes": builds}
    return {**ok[0], "nodes": builds, "builds_differ": len({b["commit"] for b in ok}) > 1}


def deploy_smoke(env: dict, since: str = "2h") -> dict:
    one = _one_node(env)
    if one is not None:
        return _deploy_smoke_one(one, since=since)
    per_node, reasons = {}, {}
    for host, node_env in _node_envs(env):
        r = _deploy_smoke_one(node_env, since=since)
        if r.get("available"):
            per_node[host] = r
        else:
            reasons[host] = r.get("reason")
    if not per_node:
        return _unavailable(reasons, env_name=env.get("name"), nodes=list(reasons))
    failures = [{**f, "node": h} for h, r in per_node.items() for f in r.get("failures") or []]
    noise = [{**n, "node": h} for h, r in per_node.items() for n in r.get("known_noise") or []]
    # A node that could not be read must not let the env pass.
    status = "FAIL" if failures else ("INCOMPLETE" if reasons else "PASS")
    out = {"available": True, "env_name": env.get("name"), "since": since, "status": status,
           "nodes": list(per_node) + list(reasons),
           "transactional_dispatch_failures": sum(f["count"] for f in failures if "$tt__" in f["signature"]),
           "failures": failures, "known_noise": noise}
    if reasons:
        out["unreadable_nodes"] = reasons
    return out


def _jvm_log_state(env: dict, since: str) -> dict:
    one = _one_node(env)
    if one is not None:
        return _jvm_log_state_one(one, since)
    per_node, reasons = {}, {}
    for host, node_env in _node_envs(env):
        r = _jvm_log_state_one(node_env, since)
        if r.get("available"):
            per_node[host] = r
        else:
            reasons[host] = r.get("reason")
    if not per_node:
        return _unavailable(reasons)
    vals = list(per_node.values())
    # Lines start with the log timestamp, so the max string is the most recent one.
    latest = lambda k: max((v.get(k) for v in vals if v.get(k)), default=None)  # noqa: E731
    out = {"available": True, "since": since, "server_now_utc": vals[0].get("server_now_utc"),
           "out_of_memory_errors": sum(v.get("out_of_memory_errors") or 0 for v in vals),
           "last_out_of_memory": latest("last_out_of_memory"), "last_alert_pickup": latest("last_alert_pickup"),
           "nodes": per_node}
    if reasons:
        out["unreadable_nodes"] = reasons
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="pvs_bug_factory.products.pvs.environments.evidence")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("pg"); s.add_argument("--env", required=True); s.add_argument("--sql", required=True)
    s.add_argument("--tenant", type=int, default=None,
                   help="set pvs.tenant_id for this read (-99999 = all tenants); 7.6 RLS hides rows otherwise")
    s = sub.add_parser("oracle"); s.add_argument("--env", required=True); s.add_argument("--sql", required=True)
    s.add_argument("--source", default=None,
                   help="named source: pva|faers|eudra|spotfire|vaers|vigibase|jader (PVR: default|pva)")
    s.add_argument("--tenant", type=int, default=None,
                   help="set the Oracle VPD tenant context first (PKG_MART_SET_CONTEXT.SET_CONTEXT; "
                        "-99999 = all tenants). Without it VPD-protected tables return 0 rows, no error")
    s = sub.add_parser("logs"); s.add_argument("--env", required=True); s.add_argument("--pattern", required=True)
    s.add_argument("--since", default="3h"); s.add_argument("--container", default=None)
    s.add_argument("--date", default=None,
                   help="YYYY-MM-DD: search the dated app logs for that day ±1 (for incidents older than --since reaches)")
    s.add_argument("--context", type=int, default=0,
                   help=f"lines after each hit (max {_MAX_CONTEXT}) — use ~60 to get a full stack trace")
    s = sub.add_parser("incident"); s.add_argument("--env", required=True)
    s.add_argument("--at", required=True, help="Jira created timestamp, e.g. 2026-09-28T12:29:55.137+0530")
    s.add_argument("--before", type=int, default=6); s.add_argument("--after", type=int, default=1)
    s = sub.add_parser("check"); s.add_argument("--env", required=True)
    s = sub.add_parser("threads", help="sampled thread dumps of the app JVM: where a slow request spends its "
                                       "time. Start it, then trigger the slow action while it samples")
    s.add_argument("--env", required=True)
    s.add_argument("--samples", type=int, default=15, help="max 30")
    s.add_argument("--interval", type=int, default=2, help="seconds between samples, max 5")
    s.add_argument("--match", default="exec-", help="thread-name fragment (default Tomcat request threads)")
    s = sub.add_parser("smoke", help="post-deploy check: runtime-linkage exceptions (e.g. $tt__ MissingMethodException)")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--env"); g.add_argument("--all", action="store_true", help="every env in envs.yml with an ssh block")
    s.add_argument("--since", default="2h")
    s = sub.add_parser("scheduler", help="is the Quartz scheduler alive / is the JVM out of heap (alerts stuck in Scheduled)")
    s.add_argument("--env", required=True); s.add_argument("--since", default="1h")
    args = p.parse_args(argv)

    if args.cmd == "smoke" and args.all:
        results = [deploy_smoke(e, since=args.since) for e in envs_resolver.load_envs() if e.get("ssh")]
        _out({"status": "FAIL" if any(r.get("status") == "FAIL" for r in results) else "PASS", "envs": results})
        return 0

    env = envs_resolver.match_env(args.env)
    if not env:
        _out({"available": False, "reason": "ticket environment did not match any envs.yml entry — use Route B"})
        return 0
    if args.cmd == "check":
        blocks = [k for k in ("postgres", "ssh", "ui_credentials") if k in env]
        if env.get("oracle_sources"):
            blocks.append("oracle_sources:" + ",".join(sorted(env["oracle_sources"])))
        _out({"available": True, "env_name": env.get("name"), "blocks": blocks, "ssh_nodes": _ssh_hosts(env)})
    elif args.cmd == "pg":
        _out(_pg(env, args.sql, tenant=args.tenant))
    elif args.cmd == "oracle":
        _out(_oracle(env, args.sql, source=args.source, tenant=args.tenant))
    elif args.cmd == "smoke":
        _out(deploy_smoke(env, since=args.since))
    elif args.cmd == "threads":
        _out(threads(env, samples=args.samples, interval=args.interval, match=args.match))
    elif args.cmd == "scheduler":
        _out(scheduler_health(env, since=args.since))
    elif args.cmd == "incident":
        _out(incident_errors(env, args.at, hours_before=args.before, hours_after=args.after))
    elif args.cmd == "logs":
        _out(_logs(env, args.pattern, since=args.since, container=args.container,
                   on_date=args.date, context=args.context))
    return 0


if __name__ == "__main__":
    sys.exit(main())
