"""
Bug-origin archaeology — where / when / by whom a fixed bug was introduced.

Given the agent's `root_cause.origin_location` ("repo:path:line"), this blames the
base branch to find the commit that owns that line, then pickaxes the line's content
across ALL history to find the TRUE first introduction, plus the merge/PR that
shipped it into the current release and the ticket it came in under.

Deterministic, read-only git, run in the ticket's worktree (which shares the repo's
full history). Blames the committed `origin/<base>` ref, NOT the working tree, so the
agent's own fix never confuses the result. Posted to the PR only behind a flag.
"""

from __future__ import annotations

import re
import subprocess

from pvs_bug_factory import config

_SEP = "\x1f"
def _key_re():
    """Ticket keys of the active product's Jira project (PVS-123, PVR-456, …)."""
    return re.compile(rf"{re.escape(config.JIRA_PROJECT)}-\d+", re.I)
_PR = re.compile(r"#(\d+)")


def _git(args: list, cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def _first_line_no(s: str):
    m = re.search(r"\d+", s or "")
    return int(m.group()) if m else None


def _commit_meta(h: str, cwd: str):
    r = _git(["show", "-s", "--date=short", f"--format=%H{_SEP}%an{_SEP}%ad{_SEP}%s", h], cwd)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    p = r.stdout.strip().split(_SEP)
    return {"hash": p[0][:12], "author": p[1], "date": p[2], "subject": p[3]} if len(p) >= 4 else None


def _ticket_of(h: str, cwd: str, subject: str):
    m = _key_re().search(subject or "")
    if m:
        return m.group().upper()
    nr = _git(["name-rev", f"--refs=*{config.JIRA_PROJECT}-*", "--name-only", h], cwd).stdout
    m = _key_re().search(nr or "")
    return m.group().upper() if m else None


def analyze(cwd: str, base_branch: str, origin_location: str) -> dict | None:
    """Return introduction facts for the origin line, or None if undeterminable."""
    if not origin_location or ":" not in origin_location:
        return None
    parts = origin_location.split(":")
    if len(parts) >= 3:          # repo:path:line
        path, line_s = parts[-2], parts[-1]
    elif len(parts) == 2:        # path:line
        path, line_s = parts[0], parts[1]
    else:
        return None
    line = _first_line_no(line_s)
    if not line or not path:
        return None
    ref = f"origin/{base_branch}"

    # 1. blame the line on the committed base ref (porcelain → owning hash + content)
    b = _git(["blame", "-L", f"{line},{line}", "--porcelain", ref, "--", path], cwd)
    if b.returncode != 0 or not b.stdout:
        return None
    rows = b.stdout.splitlines()
    blame_hash = rows[0].split(" ")[0] if rows else None
    if not blame_hash:
        return None
    content = next((r[1:].strip() for r in rows if r.startswith("\t")), "")

    # 2. pickaxe the line's content across ALL history → earliest = true origin
    introduced = blame_hash
    if len(content) >= 12:
        pk = _git(["log", "--all", "--reverse", "--format=%H", "-S", content, "--", path], cwd)
        hs = (pk.stdout or "").split()
        if hs:
            introduced = hs[0]

    meta = _commit_meta(introduced, cwd) or _commit_meta(blame_hash, cwd)
    if not meta:
        return None
    ticket = _ticket_of(meta["hash"], cwd, meta.get("subject", ""))

    # 3. the merge/PR that first carried it into this release (earliest on the path)
    shipped = None
    mg = _git(["log", "--merges", "--ancestry-path", "--date=short",
               f"--format=%h{_SEP}%ad{_SEP}%s", f"{introduced}..{ref}"], cwd)
    mlines = [ln for ln in (mg.stdout or "").splitlines() if ln.strip()]
    if mlines:
        f = mlines[-1].split(_SEP)
        if len(f) >= 3:
            prm, pvsm = _PR.search(f[2]), _key_re().search(f[2])
            shipped = {"merge": f[0], "date": f[1], "subject": f[2],
                       "pr": prm.group(1) if prm else None,
                       "ticket": pvsm.group().upper() if pvsm else None}

    return {
        "path": path, "line": line, "release": base_branch,
        "introduced": meta["hash"], "author": meta["author"], "date": meta["date"],
        "subject": meta["subject"], "ticket": ticket, "line_content": content,
        "last_touched": blame_hash[:12], "original_defect": meta["hash"] == blame_hash[:12],
        "shipped": shipped,
    }


def format_comment(origin: dict | None, exit_json: dict) -> str:
    """Render the PR comment: introduction facts + code-grounded STR."""
    ev = (exit_json or {}).get("evidence", {}) or {}
    steps = (exit_json or {}).get("developer_str") or ev.get("repro_steps") or []
    out = ["## 🔎 Bug origin & developer reproduction",
           "*Auto-analysis by Bug Factory — reviewer context, not part of the fix.*",
           "", "### Where this bug was introduced"]
    if origin and origin.get("introduced"):
        out.append(f"- **Introduced by:** {origin.get('author','?')} on "
                   f"**{origin.get('date','?')}** — commit `{origin['introduced']}` "
                   f"(\"{origin.get('subject','')}\")")
        if origin.get("ticket"):
            out.append(f"- **Introducing ticket:** {origin['ticket']}")
        sh = origin.get("shipped")
        if sh:
            pr = f"PR #{sh['pr']}" if sh.get("pr") else "a merge"
            tk = f" — {sh['ticket']}" if sh.get("ticket") else ""
            out.append(f"- **First merge carrying it:** {pr}{tk} (\"{sh.get('subject','')[:70]}\") "
                       f"on {sh.get('date','?')} — present in `{origin['release']}` (and any release cut after this).")
        out.append(f"- **Origin line:** `{origin['path']}:{origin['line']}` → "
                   f"`{(origin.get('line_content') or '')[:120]}`")
        out.append("- **Nature:** original defect in that change — present since it was "
                   "introduced, not a later regression." if origin.get("original_defect")
                   else f"- **Nature:** last modified at `{origin.get('last_touched')}`; "
                        f"first introduced at `{origin['introduced']}`.")
    else:
        out.append("- *Could not be determined automatically (shallow history or relocated code).*")
    out += ["", "### Steps to reproduce (code-grounded)",
            "*Derived from the actual code path — more precise than the UI-only ticket STR.*", ""]
    if steps:
        out += [f"{i}. {s}" for i, s in enumerate(steps, 1)]
    else:
        out.append("*No developer STR was produced for this run.*")
    return "\n".join(out)
