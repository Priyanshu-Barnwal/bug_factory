"""Team knowledge base: keep each laptop's KB in step with a shared GitHub branch.

Layout of the shared branch (config.KB_SHARED_REPO @ config.KB_SHARED_BRANCH):

    kb/<product>/learned/<id>.md   one learned pattern per file (the block from the learned KB)
    kb/<product>/files/<path>      curated knowledge: seed patterns, functional KB, screen maps

A sync (before every run, after every new learning, or "Sync now" in the UI):
  1. fetches the shared branch into a private clone (~/.pvsignal/kb-shared by default);
  2. learned patterns: union of shared and local. A local pattern the team has not seen is
     pushed; a pattern deleted from the shared branch is removed locally; for the same id the
     shared text wins (the team's edit/prune);
  3. curated files: three-way by content hash against the last sync. Changed only here →
     pushed; changed only on the team branch → taken; changed on both → the team copy wins and
     the local copy is kept under ~/.pvsignal/kb-conflicts/ for the developer to re-apply;
  4. commits and pushes straight to the branch (team decision: every learning is shared at
     once, no review). A rejected push is retried on top of the new team state.

Never shared: environment runbooks (*runbook*), backups (*.bak*), dotfiles, anything not .md.
Never raises into a run: a failed sync is logged and the run uses the local KB as is.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from pvs_bug_factory import config

logger = logging.getLogger("pvs_bug_factory.kb_sync")

_ID_RE = re.compile(r"<!--\s*learned:([a-z0-9][a-z0-9-]{0,80})\s*-->")
_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_SAFE_PID = re.compile(r"^[a-z][a-z0-9_-]{0,20}$")
_HEADER_FALLBACK = (
    "# {name} learned patterns (machine-authored — review & prune)\n\n"
    "Shared with the team through the Bug Factory knowledge base. Each entry names its source "
    "ticket and date. These are AGENT-PROPOSED leads: strong, but still verify against current "
    "code before fixing from them.\n"
)


class SyncError(Exception):
    pass


# ─────────────────────────────── paths & state ───────────────────────────────

def _clone_dir() -> Path:
    return Path(os.path.expanduser(config.KB_SHARED_DIR))


def _state_path() -> Path:
    return _clone_dir().parent / "kb-shared-state.json"


def _load_state() -> dict:
    try:
        return json.loads(_state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(st: dict) -> None:
    p = _state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1, sort_keys=True), encoding="utf-8")
    tmp.replace(p)


def _sha(b: bytes | None) -> str | None:
    return hashlib.sha256(b).hexdigest() if b is not None else None


def _shareable(rel: str, learned_file: str) -> bool:
    parts = rel.split("/")
    low = rel.lower()
    return (rel != learned_file and parts[-1].endswith(".md") and not any(p.startswith(".") for p in parts)
            and "runbook" not in low and ".bak" not in low)


# ─────────────────────────────────── git ────────────────────────────────────

def _git(*args, cwd: Path | None = None, timeout: int = 90, check: bool = True) -> subprocess.CompletedProcess:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    cmd = ["git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
           *args]
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True,
                       timeout=timeout, env=env)
    if check and r.returncode != 0:
        raise SyncError(f"git {args[0]} failed: {(r.stderr or r.stdout).strip()[-300:]}")
    return r


def _url() -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", config.KB_SHARED_REPO or ""):
        raise SyncError("PVS_KB_SHARED_REPO must look like owner/repo")
    return f"https://github.com/{config.KB_SHARED_REPO}.git"


def _branch() -> str:
    b = config.KB_SHARED_BRANCH or ""
    if not re.fullmatch(r"[A-Za-z0-9._/-]{1,100}", b) or ".." in b:
        raise SyncError("PVS_KB_SHARED_BRANCH is not a valid branch name")
    return b


def _ensure_clone() -> tuple[Path, bool]:
    """Return (clone dir, remote branch exists). The clone is a cache this module owns."""
    d, br = _clone_dir(), _branch()
    if not (d / ".git").is_dir():
        d.mkdir(parents=True, exist_ok=True)
        _git("init", "-q", cwd=d)
        _git("remote", "add", "origin", _url(), cwd=d)
    else:
        _git("remote", "set-url", "origin", _url(), cwd=d)
    r = _git("fetch", "-q", "--depth", "50", "origin", br, cwd=d, check=False, timeout=120)
    if r.returncode == 0:
        _git("checkout", "-q", "-B", br, "FETCH_HEAD", cwd=d)
        _git("reset", "-q", "--hard", "FETCH_HEAD", cwd=d)
        _git("clean", "-qfd", cwd=d)
        return d, True
    if "couldn't find remote ref" not in (r.stderr or "").lower():
        raise SyncError("cannot reach the team knowledge base: " + (r.stderr or "").strip()[-200:])
    # First laptop ever: start the branch (no shared history with the code branches).
    _git("checkout", "-q", "--orphan", br, cwd=d, check=False)
    _git("rm", "-rqf", "--cached", ".", cwd=d, check=False)
    for p in d.iterdir():
        if p.name != ".git":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    (d / "README.md").write_text(
        "# Bug Factory team knowledge base\n\nWritten by the Bug Factory on each developer's laptop "
        "(`core/kb_sync.py`). `kb/<product>/learned/<id>.md` holds one learned pattern per file; "
        "`kb/<product>/files/` holds curated knowledge. To correct or remove a pattern for everyone, "
        "edit or delete its file here; laptops pick the change up on their next sync.\n",
        encoding="utf-8")
    return d, False


# ───────────────────────────── learned patterns ──────────────────────────────

def parse_learned(text: str) -> tuple[str, dict]:
    """(header, {id: block}) from a learned-patterns file. Ids come from '## ' heading lines only."""
    parts = re.split(r"\n(?=## )", text or "")
    header = parts[0] if parts and not parts[0].lstrip().startswith("## ") else ""
    out: dict = {}
    for chunk in parts:
        if not chunk.lstrip().startswith("## "):
            continue
        m = _ID_RE.search(chunk.lstrip().split("\n", 1)[0])
        if not m:
            continue
        block = re.sub(r"\n+-{3,}\s*$", "", chunk.strip()).strip()
        out.setdefault(m.group(1), block)
    return header, out


def _date_of(block: str) -> str:
    second = block.split("\n", 2)[1] if block.count("\n") >= 1 else ""
    m = _DATE_RE.search(second) or _DATE_RE.search(block)
    return m.group(1) if m else "0000-00-00"


def render_learned(header: str, entries: dict, local_order: list) -> str:
    pos = {k: i for i, k in enumerate(local_order)}
    ids = sorted(entries, key=lambda k: (_date_of(entries[k]), pos.get(k, 10 ** 6), k))
    body = "".join(f"\n\n{entries[k]}\n\n---" for k in ids)
    return header.rstrip() + "\n" + body + "\n"


# ───────────────────────────────── one product ───────────────────────────────

def _product_paths(pid: str) -> tuple[Path, str, str]:
    from pvs_bug_factory.core import product
    P = product.view(pid)
    return Path(P.KB_DIR), P.KB_LEARNED_FILE, getattr(P, "PRODUCT_SHORT", pid.upper())


def _local_curated(kb_dir: Path, learned_file: str) -> dict:
    out = {}
    if kb_dir.is_dir():
        for f in kb_dir.rglob("*.md"):
            rel = f.relative_to(kb_dir).as_posix()
            if _shareable(rel, learned_file) and f.is_file():
                out[rel] = f.read_bytes()
    return out


def _team_curated(root: Path) -> dict:
    out = {}
    if root.is_dir():
        for f in root.rglob("*"):
            if f.is_file():
                out[f.relative_to(root).as_posix()] = f.read_bytes()
    return out


def _plan_product(pid: str, clone: Path, st: dict, log) -> dict:
    """Bring the local KB of one product in step with the clone, stage team-side changes.
    Returns counts and the state to save once the push succeeds."""
    kb_dir, learned_file, short = _product_paths(pid)
    pst = st.get(pid, {})
    team_root = clone / "kb" / pid
    # learned
    team_learned = {}
    ldir = team_root / "learned"
    if ldir.is_dir():
        for f in ldir.glob("*.md"):
            team_learned[f.stem] = f.read_text(encoding="utf-8").strip()
    lpath = kb_dir / learned_file
    header, local = parse_learned(lpath.read_text(encoding="utf-8") if lpath.is_file() else "")
    seen = set(pst.get("team_ids", []))
    removed = [k for k in local if k in seen and k not in team_learned]
    to_push = [k for k in local if k not in team_learned and k not in seen]
    merged = {**{k: v for k, v in local.items() if k not in removed}, **team_learned}
    ldir.mkdir(parents=True, exist_ok=True)
    for k in to_push:
        (ldir / f"{k}.md").write_text(local[k].strip() + "\n", encoding="utf-8")
    pulled = [k for k in team_learned if k not in local]
    changed_text = [k for k in team_learned if k in local and local[k].strip() != team_learned[k]]
    if pulled or removed or changed_text or (merged and not lpath.is_file()):
        lpath.parent.mkdir(parents=True, exist_ok=True)
        lpath.write_text(render_learned(header or _HEADER_FALLBACK.format(name=short), merged, list(local)),
                         encoding="utf-8")
    # curated
    froot = team_root / "files"
    base = dict(pst.get("files", {}))
    loc, team = _local_curated(kb_dir, learned_file), _team_curated(froot)
    new_base, c_push, c_pull, c_conf = {}, 0, 0, []
    for rel in sorted(set(loc) | set(team)):
        if not _shareable(rel, learned_file):
            continue
        l, t, b = _sha(loc.get(rel)), _sha(team.get(rel)), base.get(rel)
        if l == t:
            if l:
                new_base[rel] = l
            continue
        if t is None:                                   # only here
            if b and b == l:                            # the team deleted it
                (kb_dir / rel).unlink()
                c_pull += 1
            else:
                (froot / rel).parent.mkdir(parents=True, exist_ok=True)
                (froot / rel).write_bytes(loc[rel])
                new_base[rel] = l
                c_push += 1
            continue
        if l is None:                                   # only on the team branch
            if b and b == t:                            # deleted here on purpose
                (froot / rel).unlink()
                c_push += 1
            else:
                (kb_dir / rel).parent.mkdir(parents=True, exist_ok=True)
                (kb_dir / rel).write_bytes(team[rel])
                new_base[rel] = t
                c_pull += 1
            continue
        if b == t:                                      # changed here only
            (froot / rel).write_bytes(loc[rel])
            new_base[rel] = l
            c_push += 1
        else:                                           # changed on the team branch (or both)
            if b != l:
                keep = Path.home() / ".pvsignal" / "kb-conflicts" / pid / f"{rel}.{time.strftime('%Y%m%d-%H%M%S')}"
                keep.parent.mkdir(parents=True, exist_ok=True)
                keep.write_bytes(loc[rel])
                c_conf.append(rel)
                log(f"  {pid}: {rel} changed here and on the team branch; took the team copy, "
                    f"yours is in {keep}")
            (kb_dir / rel).write_bytes(team[rel])
            new_base[rel] = t
            c_pull += 1
    return {"pid": pid, "learned_pushed": to_push, "learned_pulled": len(pulled), "learned_removed": len(removed),
            "learned_updated": len(changed_text), "files_pushed": c_push, "files_pulled": c_pull,
            "conflicts": c_conf, "team_ids_before": sorted(team_learned),
            "team_ids_after": sorted(set(team_learned) | set(to_push)), "files_base": new_base,
            "total": len(merged)}


# ─────────────────────────────────── sync ────────────────────────────────────

def _products(pid: str | None) -> list:
    from pvs_bug_factory.core import product
    if pid:
        return [pid]
    return [p["id"] for p in product.list_products() if p.get("status") != "planned"]


def sync(pid: str | None = None, log=None) -> dict:
    """Sync one product's KB (or every active product's) with the team branch. Never raises."""
    log = log or (lambda m: logger.info("%s", m))
    if not config.KB_SHARED_ENABLED:
        return {"ok": True, "skipped": "team knowledge base is turned off (PVS_KB_SHARED=false)"}
    lock_path = _clone_dir().parent / "kb-shared.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    from pvs_bug_factory.core.platform_util import FileLock
    with FileLock(lock_path, timeout=120) as lk:
        if not lk.acquired:
            return {"ok": False, "error": "another sync is still running"}
        try:
            res = _sync_locked(pid, log)
        except (SyncError, subprocess.TimeoutExpired, OSError) as e:
            res = {"ok": False, "error": str(e)[:300]}
        except Exception as e:  # noqa: BLE001
            logger.exception("team KB sync failed")
            res = {"ok": False, "error": f"{type(e).__name__}: {str(e)[:200]}"}
        st = _load_state()
        st["_last"] = {"at": time.time(), "ok": res.get("ok"), "error": res.get("error", ""),
                       "summary": res.get("summary", "")}
        _save_state(st)
        return res


def _sync_locked(pid: str | None, log) -> dict:
    for p in _products(pid):
        if not _SAFE_PID.match(p):
            raise SyncError(f"bad product id {p!r}")
    for attempt in range(3):
        clone, exists = _ensure_clone()
        st = _load_state()
        plans = [_plan_product(p, clone, st, log) for p in _products(pid)]
        _git("add", "-A", cwd=clone)
        staged = _git("diff", "--cached", "--quiet", cwd=clone, check=False).returncode != 0
        pushed = False
        if staged:
            who = (_git("config", "user.name", cwd=clone, check=False).stdout.strip() or os.environ.get("USER", "someone"))
            parts = [f"{x['pid']}: +{len(x['learned_pushed'])} learned, {x['files_pushed']} file(s)" for x in plans]
            msg = f"Bug Factory KB from {who}: " + "; ".join(parts)
            _git("commit", "-q", "-m", msg, cwd=clone)
            r = _git("push", "-q", "origin", f"HEAD:refs/heads/{_branch()}", cwd=clone, check=False, timeout=120)
            if r.returncode != 0:
                err = (r.stderr or "").strip()
                if "rejected" in err or "fetch first" in err or "non-fast-forward" in err:
                    log(f"team branch moved while syncing; retrying ({attempt + 1}/3)")
                    continue
                raise SyncError("push to the team knowledge base failed: " + err[-250:])
            pushed = True
        for x in plans:
            ps = st.setdefault(x["pid"], {})
            ps["team_ids"] = x["team_ids_after"] if (pushed or not staged) else x["team_ids_before"]
            if pushed or not staged:
                ps["files"] = x["files_base"]
        _save_state(st)
        summary = "; ".join(
            f"{x['pid']}: {x['total']} patterns (pulled {x['learned_pulled']}, shared {len(x['learned_pushed'])}"
            + (f", removed {x['learned_removed']}" if x["learned_removed"] else "")
            + (f", updated {x['learned_updated']}" if x["learned_updated"] else "")
            + f"); files pulled {x['files_pulled']}, shared {x['files_pushed']}"
            + (f", {len(x['conflicts'])} conflict(s)" if x["conflicts"] else "")
            for x in plans)
        log("team knowledge base synced: " + summary)
        return {"ok": True, "summary": summary, "pushed": pushed, "products": [
            {k: v for k, v in x.items() if k not in ("team_ids_before", "team_ids_after", "files_base")} for x in plans]}
    raise SyncError("the team branch kept moving; try again")


def status() -> dict:
    st = _load_state()
    last = st.get("_last") or {}
    return {"enabled": config.KB_SHARED_ENABLED, "repo": config.KB_SHARED_REPO, "branch": config.KB_SHARED_BRANCH,
            "url": f"https://github.com/{config.KB_SHARED_REPO}/tree/{config.KB_SHARED_BRANCH}/kb",
            "last_at": last.get("at"), "last_ok": last.get("ok"), "last_error": last.get("error", ""),
            "last_summary": last.get("summary", ""),
            "team_counts": {p: len(v.get("team_ids", [])) for p, v in st.items() if not p.startswith("_")}}


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    r = sync(sys.argv[1] if len(sys.argv) > 1 else None, log=print)
    print(json.dumps(r, indent=1))
    sys.exit(0 if r.get("ok") else 1)
