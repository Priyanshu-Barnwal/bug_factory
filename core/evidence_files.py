"""
Performance evidence files — HAR (browser network capture) and Oracle AWR (HTML report).

Users attach them in ticket chat, on the Run form, or on the Jira ticket. Each file is reduced
to a short Markdown summary the agent can read; the agent never sees the raw file.

SAFETY
- A HAR holds the user's session: cookies, Authorization / CSRF headers, query strings and
  request/response bodies. The summary keeps only method, path, status, timings and sizes, and the
  raw HAR is DELETED as soon as the summary is written (it is never stored past this call).
- An AWR report is kept (owner-only permissions) next to its summary; SQL text in the summary is
  cut to 200 characters with number and quoted literals masked (case numbers, names).
- Everything lives under RUN_DIR/evidence_<KEY>/ (chmod 700 / 600) and is never posted anywhere.
- Parsing is stdlib only (json, html.parser) and never executes anything from the file.
"""
from __future__ import annotations

import datetime as _dt
import json
import logging
import os
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from pvs_bug_factory import config

logger = logging.getLogger("pvs_bug_factory.evidence_files")

MAX_HAR_BYTES = 100 * 1024 * 1024
MAX_AWR_BYTES = 20 * 1024 * 1024
MAX_LOG_BYTES = 1024 * 1024 * 1024      # application / catalina logs, plain or .gz
_KEY_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


# ───────────────────────────── storage ─────────────────────────────

def evidence_dir(key: str) -> Path:
    if not _KEY_RE.match(key or ""):
        raise ValueError(f"not a ticket key: {key!r}")
    d = Path(config.RUN_DIR) / f"evidence_{key}"
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    return d


def kind_of(name: str, head: bytes) -> str:
    """'har' | 'awr' | 'log' | '' from the file name and its first bytes (never from the client's claim)."""
    n = (name or "").lower()
    if n.endswith((".log", ".txt", ".out", ".log.gz", ".txt.gz", ".gz")) and "\x00" not in head[:4096].decode("latin-1") \
            or n.endswith(".gz") and head[:2] == b"\x1f\x8b":
        return "log"
    h = head[:4096].decode("utf-8", errors="ignore").lower()
    if n.endswith(".har") or ('"log"' in h and '"entries"' in h and h.lstrip().startswith("{")):
        return "har"
    if (n.endswith(".html") or n.endswith(".htm")) and ("workload repository" in h or "awr" in h):
        return "awr"
    if "workload repository report" in h:
        return "awr"
    return ""


def store(key: str, name: str, raw: bytes, source: str = "upload") -> dict:
    """Summarise one evidence file for ticket `key`. Returns {kind, summary, meta} or raises ValueError."""
    d = evidence_dir(key)
    kind = kind_of(name, raw[:65536])
    if kind == "har":
        if len(raw) > MAX_HAR_BYTES:
            raise ValueError(f"HAR is larger than {MAX_HAR_BYTES // 2**20} MB")
        md, meta = summarise_har(raw)
    elif kind == "awr":
        if len(raw) > MAX_AWR_BYTES:
            raise ValueError(f"AWR report is larger than {MAX_AWR_BYTES // 2**20} MB")
        md, meta = summarise_awr(raw.decode("utf-8", errors="replace"))
        keep = d / ("awr_" + _SAFE_NAME.sub("_", Path(name).name)[:80])
        keep.write_bytes(raw)
        os.chmod(keep, 0o600)
        meta["kept_raw"] = str(keep)
    else:
        raise ValueError("not a HAR (.har) or an Oracle AWR HTML report")
    stem = f"{kind}_{_SAFE_NAME.sub('_', Path(name).stem)[:60]}"
    out = d / f"{stem}.md"
    meta.update({"kind": kind, "file": Path(name).name, "source": source,
                 "summarised_at": _dt.datetime.now().isoformat(timespec="seconds")})
    out.write_text(f"<!-- {json.dumps(meta)} -->\n" + md, encoding="utf-8")
    os.chmod(out, 0o600)
    logger.info("[%s] %s summary written: %s (%s)", key, kind, out.name, source)
    return {"kind": kind, "summary": str(out), "meta": meta}


def store_file(key: str, name: str, tmp: Path, source: str = "upload") -> dict:
    """Like store(), for an upload already streamed to `tmp` (large files never pass through memory).
    HAR / AWR: read and handed to store() (`tmp` is deleted — a raw HAR is never kept). Log: kept
    (owner-only) as log_<name> next to its summary, so the agent can grep it."""
    tmp = Path(tmp)
    try:
        with tmp.open("rb") as f:
            head = f.read(65536)
        kind = kind_of(name, head)
        if kind in ("har", "awr"):
            limit = MAX_HAR_BYTES if kind == "har" else MAX_AWR_BYTES
            if tmp.stat().st_size > limit:
                raise ValueError(f"{kind.upper()} is larger than {limit // 2**20} MB")
            return store(key, name, tmp.read_bytes(), source=source)
        if kind != "log":
            raise ValueError("not a log (.log / .txt / .gz), a HAR (.har) or an Oracle AWR HTML report")
        if tmp.stat().st_size > MAX_LOG_BYTES:
            raise ValueError(f"log is larger than {MAX_LOG_BYTES // 2**20} MB")
        d = evidence_dir(key)
        raw = d / ("log_" + _SAFE_NAME.sub("_", Path(name).name)[:120])
        tmp.replace(raw)
        os.chmod(raw, 0o600)
        md, meta = summarise_log(raw)
        meta.update({"kind": "log", "file": Path(name).name, "source": source, "raw": str(raw),
                     "summarised_at": _dt.datetime.now().isoformat(timespec="seconds")})
        out = d / f"log_{_SAFE_NAME.sub('_', Path(name).stem)[:80]}.md"
        out.write_text(f"<!-- {json.dumps(meta)} -->\n" + md, encoding="utf-8")
        os.chmod(out, 0o600)
        logger.info("[%s] log summary written: %s (%s)", key, out.name, source)
        return {"kind": "log", "summary": str(out), "meta": meta}
    finally:
        if tmp.exists():
            tmp.unlink()


def list_summaries(key: str) -> list:
    """[(path, meta)] of every summary for the ticket, oldest first."""
    try:
        d = Path(config.RUN_DIR) / f"evidence_{key}"
    except Exception:  # noqa: BLE001
        return []
    out = []
    for f in sorted(d.glob("*.md")) if d.is_dir() else []:
        meta = {}
        try:
            first = f.read_text(encoding="utf-8").split("\n", 1)[0]
            m = re.match(r"<!-- (\{.*\}) -->$", first)
            meta = json.loads(m.group(1)) if m else {}
        except (OSError, ValueError):
            pass
        out.append((f, meta))
    return out


def context_block(key: str) -> str:
    """Prompt section listing the uploaded evidence; '' when there is none (prompt unchanged)."""
    items = list_summaries(key)
    if not items:
        return ""
    lines = ["\n## Evidence files the developer attached (logs / HAR / AWR) — Read these summaries"]
    for f, meta in items:
        extra = ""
        if meta.get("kind") == "har" and meta.get("started"):
            extra = f", captured from {meta['started']}"
        elif meta.get("kind") == "log":
            extra = (f", {meta.get('first', '?')} → {meta.get('last', '?')}; raw file for grep: {meta.get('raw', '')}")
        elif meta.get("kind") == "awr" and meta.get("window"):
            extra = f", snapshots {meta['window']}"
        lines.append(f"- {meta.get('kind', '?').upper()} `{meta.get('file', f.name)}` "
                     f"({meta.get('source', 'upload')}{extra}) → Read: {f}")
    lines.append("Logs: the summary lists error signatures, resource signals and the busiest minutes; grep the "
                 "raw file (zgrep for .gz) for the stack traces and the time window you need. ")
    lines.append("Match the screen/action in the ticket to the HAR rows (which request is slow; server "
                 "wait vs download) and to the AWR top SQL / waits for that window. State which rows "
                 "you used. A HAR or AWR from another environment or time window proves nothing about this one.")
    return "\n".join(lines) + "\n"


def har_started(key: str) -> str:
    """Earliest HAR capture start for the ticket (ISO with offset), or ''."""
    starts = [m.get("started") for _, m in list_summaries(key) if m.get("kind") == "har" and m.get("started")]
    return min(starts) if starts else ""


# ───────────────────────────── HAR ─────────────────────────────

_ID_SEG = re.compile(r"(?<=/)(\d{3,}|[0-9a-f]{8}-[0-9a-f-]{27,})(?=/|$)", re.I)


def _path_only(url: str) -> str:
    """Scheme+host+path; query string and fragment dropped (they carry tokens/ids)."""
    try:
        u = urlsplit(url)
    except ValueError:
        return "(unparseable url)"
    return f"{u.netloc}{u.path}"[:160]


def summarise_har(raw: bytes) -> tuple:
    try:
        data = json.loads(raw.decode("utf-8", errors="replace"))
        entries = data["log"]["entries"]
    except (ValueError, KeyError, TypeError):
        raise ValueError("the HAR file is not valid HAR JSON")
    rows, starts = [], []
    for e in entries:
        req, resp, t = e.get("request") or {}, e.get("response") or {}, e.get("timings") or {}
        started = e.get("startedDateTime") or ""
        starts.append(started)
        mime = ((resp.get("content") or {}).get("mimeType") or "").split(";")[0]
        rows.append({
            "start": started, "method": req.get("method", ""), "url": _path_only(req.get("url", "")),
            "status": resp.get("status", ""), "total": float(e.get("time") or 0),
            "wait": float(t.get("wait") or 0), "receive": float(t.get("receive") or 0),
            "blocked": max(0.0, float(t.get("blocked") or 0)),
            "size": int((resp.get("content") or {}).get("size") or resp.get("bodySize") or 0),
            "mime": mime,
        })
    if not rows:
        raise ValueError("the HAR file has no requests")
    starts = sorted(s for s in starts if s)
    first, last = (starts[0], starts[-1]) if starts else ("", "")
    xhr = [r for r in rows if not re.search(r"\.(js|css|png|jpe?g|gif|svg|woff2?|ttf|ico|map)$", r["url"], re.I)]
    slow = sorted(xhr, key=lambda r: -r["total"])[:30]
    errors = [r for r in rows if isinstance(r["status"], int) and (r["status"] >= 400 or r["status"] == 0)]
    by_path: dict = {}
    for r in xhr:
        k = (r["method"], _ID_SEG.sub("{id}", r["url"]))
        a = by_path.setdefault(k, [0, 0.0, 0.0])
        a[0] += 1; a[1] += r["total"]; a[2] = max(a[2], r["total"])
    L = ["# HAR summary (redacted: no cookies, headers, query strings or bodies)", "",
         f"- Requests: {len(rows)} ({len(xhr)} non-static); captured {first} → {last}",
         f"- Slowest request: {slow[0]['total'] / 1000:.2f} s  {slow[0]['method']} {slow[0]['url']}" if slow else "",
         f"- HTTP errors (>=400 or failed): {len(errors)}", "",
         "## 30 slowest non-static requests",
         "| start | method | path | status | total s | server wait s | download s | queued s | bytes |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in slow:
        L.append(f"| {r['start'][11:23]} | {r['method']} | {r['url']} | {r['status']} | {r['total'] / 1000:.2f} | "
                 f"{r['wait'] / 1000:.2f} | {r['receive'] / 1000:.2f} | {r['blocked'] / 1000:.2f} | {r['size']} |")
    L += ["", "## Per endpoint (ids collapsed to {id})", "| method | path | calls | total s | max s |", "|---|---|---|---|---|"]
    for (m, pth), (n, tot, mx) in sorted(by_path.items(), key=lambda kv: -kv[1][1])[:25]:
        L.append(f"| {m} | {pth} | {n} | {tot / 1000:.2f} | {mx / 1000:.2f} |")
    if errors:
        L += ["", "## Failed requests", "| start | method | path | status |", "|---|---|---|---|"]
        L += [f"| {r['start'][11:23]} | {r['method']} | {r['url']} | {r['status']} |" for r in errors[:30]]
    L += ["", "server wait = time to first byte (the server working); download = response transfer; "
              "queued = browser connection queue."]
    meta = {"started": _iso(first), "ended": _iso(last), "requests": len(rows)}
    return "\n".join(l for l in L if l is not None) + "\n", meta


def _iso(ts: str) -> str:
    """HAR startedDateTime → ISO with offset ('' if unparseable)."""
    if not ts:
        return ""
    v = ts.replace("Z", "+00:00")
    try:
        return _dt.datetime.fromisoformat(v).isoformat(timespec="seconds")
    except ValueError:
        m = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})", ts)
        return m.group(1) + "+00:00" if m else ""


# ───────────────────────────── AWR ─────────────────────────────

class _Tables(HTMLParser):
    """Collect every <table summary="..."> as rows of cell text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self._stack, self._cell = [], [], None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._stack.append({"summary": dict(attrs).get("summary", "") or "", "rows": []})
        elif tag == "tr" and self._stack:
            self._stack[-1]["rows"].append([])
        elif tag in ("td", "th") and self._stack:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._stack and self._cell is not None:
            if self._stack[-1]["rows"]:
                self._stack[-1]["rows"][-1].append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "table" and self._stack:
            self.tables.append(self._stack.pop())

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def _mask_sql(sql: str) -> str:
    s = re.sub(r"'[^']*'", "'?'", sql)
    s = re.sub(r"\b\d{3,}\b", "N", s)
    return " ".join(s.split())[:200]


def summarise_awr(text: str) -> tuple:
    if "workload repository" not in text[:20000].lower():
        raise ValueError("not an Oracle AWR HTML report")
    p = _Tables()
    p.feed(text)

    def table(prefix: str):
        return next((t for t in p.tables if t["summary"].lower().startswith(prefix.lower())), None)

    def render(t, limit: int, title: str, cols: "list | None" = None) -> list:
        if not t or not t["rows"]:
            return [f"## {title}", "(not in this report)", ""]
        rows = [r for r in t["rows"] if r]
        head, body = rows[0], rows[1:limit + 1]
        idx = [head.index(c) for c in cols if c in head] if cols else list(range(len(head)))
        out = [f"## {title}", "| " + " | ".join(head[i] for i in idx) + " |", "|" + "---|" * len(idx)]
        out += ["| " + " | ".join((r[i] if i < len(r) else "") for i in idx) + " |" for r in body]
        return out + [""]

    db = table("This table displays database instance information")
    snap = table("This table displays snapshot information")
    window = ""
    if snap and len(snap["rows"]) >= 3:
        try:
            b = next(r for r in snap["rows"] if r and r[0].lower().startswith("begin snap"))
            e = next(r for r in snap["rows"] if r and r[0].lower().startswith("end snap"))
            window = f"{b[2]} → {e[2]}"
        except (StopIteration, IndexError):
            window = ""
    L = ["# AWR summary", ""]
    L += render(db, 2, "Database")
    L += render(snap, 6, "Snapshots / elapsed / DB time")
    L += render(table("This table displays load profile"), 12, "Load profile")
    L += render(table("This table displays top 10 wait events"), 10, "Top 10 wait events")
    L += render(table("This table displays foreground wait class"), 12, "Foreground wait class")
    L += render(table("This table displays top ADDM findings"), 8, "Top ADDM findings")

    sql_text = {}
    full = table("This table displays the text of the SQL statements")
    if full:
        for r in full["rows"][1:]:
            if len(r) >= 2:
                sql_text[r[0]] = _mask_sql(r[1])
    for prefix, title in (("This table displays top SQL by elapsed time", "SQL ordered by elapsed time (top 15)"),
                          ("This table displays top SQL by CPU time", "SQL ordered by CPU time (top 10)"),
                          ("This table displays top SQL by number of executions", "SQL ordered by executions (top 10)")):
        t = table(prefix)
        if not t or not t["rows"]:
            L += [f"## {title}", "(not in this report)", ""]
            continue
        head = t["rows"][0]
        n = 15 if "elapsed" in title else 10
        sid_i = next((i for i, h in enumerate(head) if h.lower().replace(" ", "") == "sqlid"), None)
        keep = [i for i, h in enumerate(head) if h.lower().replace(" ", "") not in ("sqltext",)]
        L += [f"## {title}", "| " + " | ".join(head[i] for i in keep) + " | SQL (masked, 200 chars) |",
              "|" + "---|" * (len(keep) + 1)]
        for r in t["rows"][1:n + 1]:
            sid = r[sid_i] if sid_i is not None and sid_i < len(r) else ""
            L.append("| " + " | ".join((r[i] if i < len(r) else "") for i in keep)
                     + f" | {sql_text.get(sid, '')} |")
        L.append("")
    L.append("Literals in SQL text are masked ('?' / N). Times are as AWR reports them for the snapshot window.")
    return "\n".join(L) + "\n", {"window": window}


# ───────────────────────────── application logs ─────────────────────────────

_TS = re.compile(r"^(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})")
_CAT_TS = re.compile(r"^(\d{2}-[A-Za-z]{3}-\d{4} \d{2}:\d{2}:\d{2})")        # catalina: 30-Nov-2026 14:02:01
_LEVEL = re.compile(r"\b(ERROR|WARN|WARNING|SEVERE|FATAL)\b")
_LOGGER_AFTER = re.compile(r"\b(?:ERROR|SEVERE|FATAL)\b\s+\[?([\w.$]+)")
_EXC = re.compile(r"^\s*(?:Caused by:\s*)?([\w.$]+(?:Exception|Error))\b")
_SIGNALS = {
    "OutOfMemoryError": re.compile(r"OutOfMemoryError"),
    "GC overhead / long GC pause": re.compile(r"GC overhead|Full GC|Pause Full|gc pause", re.I),
    "connection pool exhausted / timeout": re.compile(r"pool.*(exhaust|timeout|timed out)|Connection is not available|HikariPool.*timeout", re.I),
    "thread pool / request queue saturated": re.compile(r"RejectedExecution|Thread pool.*(full|exhausted)|maxThreads|maximum number of threads", re.I),
    "deadlock / lock wait": re.compile(r"deadlock|ORA-00060|lock wait|ORA-04021", re.I),
    "SQL / ORA errors": re.compile(r"ORA-\d{5}"),
    "slow query / long request": re.compile(r"took \d{4,}\s*ms|slow (query|request)|execution time.*\d{4,}", re.I),
    "Quartz job misfire": re.compile(r"misfire", re.I),
}


def _open_log(path: Path):
    import gzip
    with open(path, "rb") as f:
        gz = f.read(2) == b"\x1f\x8b"
    return gzip.open(path, "rt", encoding="utf-8", errors="replace") if gz else \
        open(path, "rt", encoding="utf-8", errors="replace")


def summarise_log(path: Path) -> tuple:
    """One streaming pass over an application log: time range, level counts, the top ERROR signatures
    (logger + first exception, numbers masked), resource signals (OOM, GC, pools, deadlocks, ORA-),
    and the busiest minutes by line count — enough to know where to grep."""
    first = last = ""
    levels: dict = {}
    sigs: dict = {}
    signals = {k: 0 for k in _SIGNALS}
    signal_first: dict = {}
    per_min: dict = {}
    total = 0
    cur = None          # (signature parts) of the ERROR block being read
    with _open_log(Path(path)) as fh:
        for raw in fh:
            total += 1
            line = _ANSI_RE.sub("", raw.rstrip("\n"))
            m = _TS.match(line) or _CAT_TS.match(line)
            if m:
                ts = m.group(1)
                first = first or ts
                last = ts
                per_min[ts[:16]] = per_min.get(ts[:16], 0) + 1
                if cur:
                    _add_sig(sigs, cur)
                    cur = None
                lv = _LEVEL.search(line[:160])
                if lv:
                    levels[lv.group(1)] = levels.get(lv.group(1), 0) + 1
                    if lv.group(1) in ("ERROR", "SEVERE", "FATAL"):
                        lg = _LOGGER_AFTER.search(line[:200])
                        rest = _DT_TAG.sub("", line[lv.end():lv.end() + 600])
                        if lg:
                            rest = rest.replace(lg.group(1), "", 1)
                        rest = re.sub(r"^[\s\-:\d\[\]]+", "", rest)
                        cur = {"logger": lg.group(1) if lg else "?", "exc": "", "ts": ts,
                               "msg": _mask(rest.strip()[:140])}
            elif cur is not None and not cur["exc"]:
                e = _EXC.match(line)
                if e:
                    cur["exc"] = e.group(1)
            for k, rx in _SIGNALS.items():
                if rx.search(line):
                    signals[k] += 1
                    signal_first.setdefault(k, (m.group(1) if m else last) or "?")
    if cur:
        _add_sig(sigs, cur)
    top = sorted(sigs.values(), key=lambda v: -v["count"])[:25]
    busiest = sorted(per_min.items(), key=lambda kv: -kv[1])[:10]
    L = ["# Log summary (numbers masked; the raw file stays on this computer)", "",
         f"- Lines: {total:,}; time range {first or '?'} → {last or '?'}",
         "- Levels: " + (", ".join(f"{k} {v:,}" for k, v in sorted(levels.items())) or "none found"), "",
         "## Resource signals", "| signal | lines | first seen |", "|---|---|---|"]
    L += [f"| {k} | {v:,} | {signal_first.get(k, '')} |" for k, v in signals.items() if v]
    if not any(signals.values()):
        L.append("| (none of OOM / GC / pool / thread / deadlock / ORA- / slow-query patterns found) | 0 | |")
    L += ["", "## Top ERROR signatures (logger, first exception)", "| count | first | last | logger | exception | message |",
          "|---|---|---|---|---|---|"]
    L += [f"| {v['count']:,} | {v['first']} | {v['last']} | {v['logger']} | {v['exc']} | {v['msg'][:110]} |" for v in top]
    L += ["", "## Busiest minutes (log lines per minute — load / retry storms show here)", "| minute | lines |", "|---|---|"]
    L += [f"| {k} | {v:,} |" for k, v in busiest]
    return "\n".join(L) + "\n", {"first": first, "last": last, "lines": total,
                                  "errors": sum(v for k, v in levels.items() if k in ("ERROR", "SEVERE", "FATAL"))}


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_DT_TAG = re.compile(r"\[!dt [^\]]*\]")          # Dynatrace trace tags: noise in a signature


def _mask(text: str) -> str:
    return re.sub(r"\b\d{3,}\b", "N", re.sub(r"'[^']*'", "'?'", text))


def _add_sig(sigs: dict, cur: dict) -> None:
    k = (cur["logger"], cur["exc"] or _mask(cur["msg"])[:60])
    v = sigs.setdefault(k, {"count": 0, "first": cur["ts"], "last": cur["ts"], "logger": cur["logger"],
                            "exc": cur["exc"], "msg": cur["msg"]})
    v["count"] += 1
    v["last"] = cur["ts"]
