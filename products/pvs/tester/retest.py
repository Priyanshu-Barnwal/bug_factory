"""Test tab: developer retests of PVS tickets on an environment, run by the BQA team's bug tester.

The factory does not test anything itself. It prepares a batch for the tester (bqa-bug-tester-mac), runs it,
reads the tester's own result files, posts the evidence to Jira and, for a ticket that is not working as
expected, hands the evidence to the Fix + PR stage.

Batch folder: logs/tests/<run id>/ holds meta.json, the hints the tester reads (BQA_HINTS_DIR) and, in hard
mode, the console scripts, config changes and approvals of products/pvs/tester/hardtest.py.
"""
from __future__ import annotations

import calendar
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import urlparse

from pvs_bug_factory import config
from pvs_bug_factory.products.pvs.environments import envs_resolver

PKG = Path(config.__file__).resolve().parent            # the Bug Factory folder
TESTS_DIR = PKG / "logs" / "tests"
APPROVALS_DIR = PKG / "logs" / "approvals"
TESTER_DIR = Path(__file__).resolve().parent            # hardtest.sh, console_exec.mjs, signin_check.mjs, patch
HARDTEST_SH = TESTER_DIR / "hardtest.sh"
KEY_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
_HOST_RE = re.compile(r"^[A-Za-z0-9.-]+$")
VERDICT_OF = {"pass": "VERIFIED", "fail": "NOT VERIFIED", "skipped": "INCOMPLETE"}
GIT_PROPS = "/usr/local/tomcat/webapps/signal/WEB-INF/classes/git.properties"


def tester() -> Path:
    return Path(config.BQA_TESTER_PATH)


def tester_problem() -> str:
    """Why the tester cannot run here ("" when it can)."""
    t = tester()
    if not (t / "run_bulk_mac.py").is_file():
        return f"BQA bug tester not found at {t} (set PVS_BQA_TESTER_PATH)"
    if not (t / ".venv" / "bin" / "python").is_file():
        return f"the tester has no .venv at {t}"
    if "BQA_HINTS_DIR" not in (t / "run_bulk_mac.py").read_text(errors="ignore"):
        return (f"this tester copy lacks the Bug Factory overrides: run `git -C {t} apply "
                f"{TESTER_DIR / 'bqa-tester-bug-factory.patch'}`")
    return ""


# ─── environments ──────────────────────────────────────────────────────────────
def _signal_url(env: dict) -> str:
    urls = env.get("dns_urls") or []
    for u in urls:
        if "/signal" in u:
            return u.rstrip("/")
    return (urls[0].rstrip("/") + "/signal") if urls else ""


def env_options() -> list:
    """[{name, url}] of the configured environments, for the Test tab's dropdown."""
    out = []
    for e in envs_resolver.load_envs():
        url = _signal_url(e)
        if url and not urlparse(url).netloc.startswith("pvsng-"):
            out.append({"name": e["name"], "url": url, "hard_ok": bool((e.get("ssh") or {}).get("key_path"))})
    return out


def resolve_env(value: str) -> dict:
    """A configured env name, any of its URLs, or a typed PV Signal URL → {name, url, env, manual}.
    Raises ValueError for anything that is neither."""
    v = (value or "").strip()
    if not v:
        raise ValueError("choose or type an environment")
    envs = envs_resolver.load_envs()
    for e in envs:
        if e.get("name", "").lower() == v.lower():
            return {"name": e["name"], "url": _signal_url(e), "env": e, "manual": False}
    p = urlparse(v if "://" in v else "https://" + v)
    host = (p.hostname or "").lower()
    if not host or not _HOST_RE.match(host) or "." not in host:
        raise ValueError(f"not an environment name or URL: {v!r}")
    if p.scheme not in ("http", "https"):
        raise ValueError("the URL must be http(s)")
    for e in envs:
        if any((urlparse(u).hostname or "").lower() == host for u in e.get("dns_urls") or []):
            return {"name": e["name"], "url": _signal_url(e), "env": e, "manual": False}
    path = p.path.rstrip("/") or "/signal"
    return {"name": host.split(".")[0], "url": f"{p.scheme}://{host}{path}", "env": None, "manual": True}


def tester_env(info: dict) -> str:
    """Write the tester's envs/bf-<name>.env (PVS_URL only) and return its env name."""
    name = "bf-" + re.sub(r"[^a-z0-9-]+", "-", info["name"].lower()).strip("-")
    (tester() / "envs" / f"{name}.env").write_text(
        f"# Written by the Bug Factory Test tab. Only the address; you sign in yourself.\nPVS_URL={info['url']}\n",
        encoding="utf-8")
    return name


def signin_check(url: str) -> dict:
    """Is the tester's hosted Chrome (CDP 9222) signed in to this PV Signal? {signed_in, landed} or {error}."""
    found = sorted(Path.home().glob(".npm/_npx/*/node_modules/playwright-core/package.json"))
    if not found:
        return {"signed_in": False, "error": "playwright-core not in the npx cache"}
    r = subprocess.run(["node", str(TESTER_DIR / "signin_check.mjs"), str(found[0].parent), url],
                       capture_output=True, text=True, timeout=120)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"signed_in": False, "error": (r.stdout + r.stderr).strip()[-300:]}


# ─── tickets ──────────────────────────────────────────────────────────────────
def keys_from_input(text: str, limit: int = 200) -> list:
    """Ticket keys from 'PVS-1, PVS-2 …' or from a JQL query."""
    t = (text or "").strip()
    toks = [x.upper() for x in re.split(r"[,\s]+", t) if x]
    if toks and all(KEY_RE.match(x) for x in toks):
        return list(dict.fromkeys(toks))
    from pvs_bug_factory.integrations import jira_client
    return list(dict.fromkeys(tk["key"] for tk in jira_client.search_jql(t, max_results=limit) if tk.get("key")))


def _tester_run(args: list, extra_env: dict | None = None, timeout: int = 900) -> subprocess.CompletedProcess:
    t = tester()
    env = dict(os.environ, PATH=f"{t / '.venv' / 'bin'}:{os.environ.get('PATH', '')}", PYTHONUTF8="1",
               **(extra_env or {}))
    return subprocess.run([str(t / ".venv" / "bin" / "python"), *args], cwd=t, capture_output=True, text=True,
                          env=env, timeout=timeout)


def triage(keys: list, workdir: Path) -> dict:
    """The tester's triage (reads STR / Expected Result from Jira, writes its packs) for these keys. triage
    replaces runs/_bulk/bugs.json, so the tester's earlier records are merged back in afterwards."""
    bugs = tester() / "runs" / "_bulk" / "bugs.json"
    old = json.loads(bugs.read_text()) if bugs.is_file() else []
    jql = workdir / "filter.jql"
    jql.write_text(f"key in ({', '.join(keys)})", encoding="utf-8")
    r = _tester_run(["tools/bulk.py", "triage", "--jql-file", str(jql)])
    if r.returncode != 0:
        if old:
            bugs.write_text(json.dumps(old, indent=1), encoding="utf-8")
        raise RuntimeError("tester triage failed: " + (r.stderr or r.stdout).strip()[-400:])
    new = json.loads(bugs.read_text()) if bugs.is_file() else []
    have = {b["key"] for b in new}
    bugs.write_text(json.dumps(new + [b for b in old if b.get("key") not in have], indent=1), encoding="utf-8")
    out = {"buckets": {b["key"]: b.get("bucket") for b in new}}
    # A = has STR + Expected Result; B = needs an approved test plan (runs/_bulk/drafts/<KEY>.md); C = not testable.
    drafts = tester() / "runs" / "_bulk" / "drafts"
    out["needs_plan"] = [b["key"] for b in new if b.get("bucket") == "B" and not (drafts / f"{b['key']}.md").is_file()]
    out["not_testable"] = [b["key"] for b in new if b.get("bucket") == "C"]
    out["missing"] = [k for k in keys if k not in have]
    return out


# ─── is the fix on the environment? ────────────────────────────────────────────
def _ssh(env: dict, remote: str, timeout: int = 60, host: str = "") -> subprocess.CompletedProcess:
    from pvs_bug_factory.products.pvs.environments import evidence
    ssh = env.get("ssh") or {}
    hosts = evidence._ssh_hosts(env)
    h = host or (hosts[0] if hosts else "")
    if not (h and ssh.get("user") and ssh.get("key_path")):
        raise RuntimeError(f"{env.get('name')} has no ssh access in envs.yml")
    return subprocess.run(["ssh", "-i", os.path.expanduser(ssh["key_path"]), "-o", "StrictHostKeyChecking=no",
                           "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=12", "-o", "BatchMode=yes",
                           f"{ssh['user']}@{h}", remote], capture_output=True, text=True, timeout=timeout)


def app_container(env: dict) -> str:
    cs = (env.get("ssh") or {}).get("containers") or ["pvs"]
    return next((c for c in cs if c == "pvs"), cs[0])


def deployed_commit(info: dict) -> dict:
    """{sha, branch, built} of pvsignal as deployed (git.properties in the container), or {error}."""
    env = info.get("env")
    if not env:
        return {"error": "typed URL: no ssh access configured, deployed build unknown"}
    try:
        r = _ssh(env, f"docker exec {app_container(env)} cat {GIT_PROPS}")
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:200]}
    if r.returncode != 0:
        return {"error": (r.stderr or "git.properties not readable").strip()[:200]}
    props = dict(ln.split("=", 1) for ln in r.stdout.splitlines() if "=" in ln and not ln.startswith("#"))
    sha = props.get("git.commit.id") or props.get("git.commit.id.full") or props.get("git.commit.id.abbrev", "")
    return {"sha": sha.strip(), "branch": props.get("git.branch", "").strip(),
            "built": (props.get("git.build.time") or props.get("git.commit.time") or "").replace("\\", "").strip()}


def _merged_prs(key: str) -> list:
    owner, repo = config.GITHUB_REPO_OWNER, config.PVSIGNAL_REPO
    r = subprocess.run(["gh", "pr", "list", "--repo", f"{owner}/{repo}", "--state", "merged", "--search",
                        f"{key} in:title,body", "--json", "number,url,mergeCommit,headRefName,baseRefName,title",
                        "--limit", "20"], capture_output=True, text=True, timeout=60)
    try:
        prs = json.loads(r.stdout or "[]")
    except ValueError:
        return []
    pat = re.compile(rf"\b{re.escape(key)}\b")
    return [p for p in prs if pat.search(p.get("title", "") + " " + p.get("headRefName", ""))]


def fix_on_env(keys: list, deployed: dict) -> dict:
    """key → {state: deployed | not_deployed | unknown, detail}. Only pvsignal PRs are checked; a pvs-ng
    change is built separately and is reported as unknown."""
    sha = deployed.get("sha")
    out = {}
    if not sha:
        return {k: {"state": "unknown", "detail": deployed.get("error", "deployed build unknown")} for k in keys}
    subprocess.run(["git", "fetch", "-q", "origin"], cwd=config.PVSIGNAL_PATH, capture_output=True, timeout=300)
    have = subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], cwd=config.PVSIGNAL_PATH,
                          capture_output=True).returncode == 0
    for k in keys:
        prs = _merged_prs(k)
        if not prs:
            out[k] = {"state": "unknown", "detail": "no merged pvsignal PR found for this ticket"}
            continue
        if not have:
            out[k] = {"state": "unknown", "detail": f"deployed commit {sha[:10]} is not in the local pvsignal clone"}
            continue
        missing = []
        for p in prs:
            mc = (p.get("mergeCommit") or {}).get("oid")
            if mc and subprocess.run(["git", "merge-base", "--is-ancestor", mc, sha], cwd=config.PVSIGNAL_PATH,
                                     capture_output=True).returncode == 1:
                missing.append(f"#{p['number']} ({p.get('baseRefName')})")
        out[k] = ({"state": "not_deployed", "detail": f"merged PR {', '.join(missing)} is not in the deployed build {sha[:10]}"}
                  if missing else {"state": "deployed", "detail": f"PR {', '.join('#' + str(p['number']) for p in prs)} in build {sha[:10]}"})
    return out


# ─── hints the tester reads (BQA_HINTS_DIR) ───────────────────────────────────
def write_hints(workdir: Path, keys: list, info: dict, deployed: dict, hard: bool) -> Path:
    hints = workdir / "hints"
    hints.mkdir(parents=True, exist_ok=True)
    src = tester() / "runs" / "_bulk" / "hints"
    for k in keys:                       # the tester's own per-bug hints still apply
        if (src / f"{k}.md").is_file():
            shutil.copy2(src / f"{k}.md", hints / f"{k}.md")
    build = (f"pvsignal {deployed['sha'][:10]} ({deployed.get('branch') or '?'}, built {deployed.get('built') or '?'})"
             if deployed.get("sha") else "deployed build unknown")
    rules = [
        f"# Standing instructions for this batch (Bug Factory, developer retest, {time.strftime('%d-%b-%Y')})",
        "",
        f"- Purpose: developer verification of the fix on {info['name']} ({info['url']}, {build}). Record only "
        "whether the Expected Result is met, with evidence. Never write that a bug should be rejected, reopened "
        "or closed; that is not your call.",
        "- The environment is shared. Keep changes to the minimum the STR needs:",
        "  - data you create is named BQA-<KEY>-<MMDDHHMM>-... as the manual says;",
        "  - business rules, workflow rules or any automation you create must match ONLY records with that "
        "prefix, or be disabled again before you finish (note it);",
        "  - never delete or disable records you did not create.",
        "- If PV Admin sign-in fails, finish `skipped \"NEEDS_PVADMIN: <what>\" --reason OTHER`; LOGIN_REQUIRED is "
        "only for the PV Signal sign-in itself.",
    ]
    if not hard:
        rules += [
            "- UI-only batch: do not change PV Admin or application configuration and do not restart anything. If "
            "the STR needs a configuration value or a restart, finish skipped with the manual's NEEDS_RESTART / "
            "RESTART_CONFIG notes, or `skipped \"NEEDS_APPROVAL: <what>\" --reason OTHER`.",
        ]
    else:
        hs = str(HARDTEST_SH)
        rules += [
            "",
            "## Hard testing is ON for this batch",
            "",
            f"You may prepare the environment with the developer's command `{hs}` (run it with Bash; the batch's "
            "environment is fixed, you cannot point it elsewhere). Use it only when the STR cannot be reached from "
            "the UI. Everything it does is logged.",
            "",
            f"- `{hs} console --ticket <KEY> --file runs/_console/<KEY>_<n>.groovy` runs a READ-ONLY Groovy "
            "script (write the file with the Write tool first). Add `--write` for test setup that changes data. "
            "Scripts are screened: config refresh, property sources, SQL text, deletes, shell and System.exit are "
            "refused. The nginx WAF also returns 403 for SQL text: never split or disguise strings to get past it.",
            f"- `{hs} config-get --key <key> [--tenant <id>]` and `{hs} config-set --ticket <KEY> --key <key> "
            "--value <v> [--tenant <id>]` read and set one scalar configuration value through "
            "UtilService.setPropertyForTenant (the app's own path). The original is recorded. Put it back with "
            f"`{hs} config-restore --key <key>` before you finish; the batch also restores everything at its end. "
            "After any change, check that the PV Signal login and one unrelated page still work, and say so in a "
            "`bt note`.",
            f"- `{hs} restart --ticket <KEY> --reason \"<why, which config needs it>\"` asks the developer to approve "
            "a PV Signal restart and waits (up to "
            f"{config.TEST_APPROVAL_TIMEOUT_MIN} minutes). It prints APPROVED and restarts the server (about 10 "
            "minutes, the sign-in usually survives), or NOT APPROVED: then finish skipped NEEDS_RESTART with the "
            "manual's RESTART_CONFIG note.",
            "- Never: call refresh() on Holders.config, add or remove property sources, run DB scripts or patch "
            "classes. If the STR needs one of those, finish `skipped \"NEEDS_APPROVAL: <what>\" --reason OTHER`.",
            "- Your evidence must say which configuration you changed (old → new) and that it was put back.",
        ]
    (hints / "_all.md").write_text("\n".join(rules) + "\n", encoding="utf-8")
    return hints


# ─── results ──────────────────────────────────────────────────────────────────
def _events(run_dir: Path) -> list:
    p = run_dir / "events.jsonl"
    out = []
    if p.is_file():
        for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def _run_dirs(key: str, since: float = 0) -> list:
    d = tester() / "runs" / key
    if not d.is_dir():
        return []
    out = []
    for r in sorted(d.glob("2*_*"), reverse=True):
        try:   # the tester names run folders with the UTC time (run.json created_at is +00:00)
            started = calendar.timegm(time.strptime(r.name, "%Y%m%d_%H%M%S"))
        except ValueError:
            continue
        if started >= since - 60:
            out.append(r)
    return out


def result(key: str, since: float = 0) -> dict:
    """The tester's newest finished run of `key` started after `since` (epoch)."""
    for r in _run_dirs(key, since):
        ev = _events(r)
        fin = next((e for e in reversed(ev) if e.get("type") == "finish"), None)
        if not fin:
            continue
        posted = next((e for e in reversed(ev) if e.get("type") == "jira_comment"), None)
        docs = sorted(r.glob("*.docx"))
        return {"key": key, "verdict": VERDICT_OF.get(fin.get("outcome"), (fin.get("outcome") or "?").upper()),
                "reason": fin.get("reason", ""), "summary": fin.get("summary", ""),
                "actual_issue_seen": fin.get("actual_issue_seen"), "at": fin.get("at"),
                "run_dir": str(r), "evidence": str(docs[-1]) if docs else "",
                "shots": len(list((r / "shots").glob("*.png"))) if (r / "shots").is_dir() else 0,
                "posted": bool(posted), "comment_id": (posted or {}).get("comment_id")}
    running = _run_dirs(key, since)
    return {"key": key, "verdict": "RUNNING" if running else "PENDING", "run_dir": str(running[0]) if running else ""}


def post(key: str, run_dir: str, approval_note: str, build: str) -> dict:
    """Post the developer-verification comment (tester's own preview → approve → post; no label, no status change)."""
    run = Path(run_dir).resolve()
    if tester() / "runs" not in run.parents:
        return {"ok": False, "error": "not a tester run folder"}
    if any(e.get("type") == "jira_comment" for e in _events(run)):
        return {"ok": False, "error": "already posted"}
    env = {"BQA_BUILD_INFO": build} if build else {}

    def bt(*a):
        r = _tester_run(["tools/bugtool.py", *a], env, timeout=300)
        try:
            return json.loads(r.stdout)
        except ValueError:
            return {"error": (r.stdout + r.stderr).strip()[-400:]}
    prev = bt("comment", "preview", "--run", str(run))
    if "error" in prev:
        return {"ok": False, "error": "preview: " + str(prev["error"])}
    ap = bt("comment", "approve", prev["manifest"], "--note", approval_note, "--run", str(run))
    if "error" in ap:
        return {"ok": False, "error": "approve: " + str(ap["error"])}
    res = bt("comment", "post", prev["manifest"], "--run", str(run))
    if "error" in res:
        return {"ok": False, "error": "post: " + str(res["error"])}
    return {"ok": True, "comment_id": res.get("comment_id"), "images": res.get("images_rendered"),
            "check": res.get("check")}


def batch_meta(rid: int) -> dict:
    p = TESTS_DIR / str(rid) / "meta.json"
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def save_meta(rid: int, meta: dict) -> None:
    d = TESTS_DIR / str(rid)
    d.mkdir(parents=True, exist_ok=True)
    (d / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


def build_label(meta: dict) -> str:
    d = meta.get("deployed") or {}
    return (f"{meta.get('env_name')} pvsignal {d['sha'][:10]} ({d.get('branch') or '?'})" if d.get("sha")
            else f"{meta.get('env_name')} (build not read)")


def fix_context(key: str) -> str:
    """The failed retest, for the Fix + PR stage."""
    latest = None
    for d in sorted(TESTS_DIR.glob("*/meta.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            m = json.loads(d.read_text())
        except ValueError:
            continue
        if key in m.get("keys", []):
            latest = m
            break
    r = result(key, (latest or {}).get("started", 0)) if latest else result(key)
    if r.get("verdict") not in ("NOT VERIFIED", "INCOMPLETE", "VERIFIED"):
        return ""
    if latest:
        where = f"{latest.get('env_name', '?')} ({latest.get('url', '?')}, {build_label(latest)})"
    else:
        try:
            e = json.loads((Path(r["run_dir"]) / "run.json").read_text()).get("env") or {}
        except (OSError, ValueError):
            e = {}
        where = f"{e.get('name', '?')} ({e.get('url', '?')}, run outside the factory, build not read)"
    lines = [f"A developer retest of {key} on {where} ended {r['verdict']}"
             f"{(' / ' + r['reason']) if r.get('reason') else ''}.",
             f"Tester's summary: {r.get('summary', '')}"]
    if r.get("actual_issue_seen") is not None:
        lines.append(f"Original issue seen again: {r['actual_issue_seen']}")
    lines.append(f"Evidence: the tester's run folder {r['run_dir']} (events.jsonl has every step, shots/ the "
                 f"screenshots, plan.json the steps it ran) and the Word document {r.get('evidence') or '(none)'}.")
    fx = ((latest or {}).get("fix_on_env") or {}).get(key)
    if fx:
        lines.append(f"Fix on the environment: {fx['state']} ({fx['detail']}).")
    return "\n".join(lines)
