"""
Ticket chat — a Claude conversation scoped to ONE ticket the Bug Factory analysed.

The developer asks whether the fix is right, attaches screenshots, gets the code
explained; when more code is needed, an Apply turn edits and commits in a worktree of
the PR branch and the developer pushes it with a click. Drafts (Jira comment, PR
comment, KB lesson) are published only by the developer, never by the agent.

Each turn is one `claude -p` subprocess (the web UI tracks it like any run). The first
turn opens session <uuid> with the ticket dossier; later turns `--resume` it.

Scope is enforced by the tool allowlist, not only by the prompt: the session never
runs with bypassPermissions, has no MCP servers, and in -p mode every tool outside
the allowlist is denied. Bash rules are prefix matches that reject compound commands,
`cd … &&` and `git -C`, so `git push` / `gh pr comment` cannot run. Edit/Write are
granted only inside the chat worktree, and only in an Apply turn.

On disk:
  logs/chat_<KEY>/session.json   session id, worktree, archived sessions
  logs/chat_<KEY>/turns.jsonl    one line per turn: run id, mode, text, images, log
  logs/chat_<KEY>/uploads/       screenshots the developer attached
  logs/chat_<KEY>/published.jsonl  drafts the developer published
  logs/chat_<KEY>/sysprompt.txt  the chat system prompt (+ KB), rebuilt every turn
  ~/.pvsignal/chat/<KEY>/<repo>  the Apply worktree (kept until the chat is reset)
"""

from __future__ import annotations

import base64
import datetime
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pvs_bug_factory.core.product import cfg as config   # per-request product in the web UI
from pvs_bug_factory.core import agent_runner, base_branch, issues, kb_writer, ticket_dossier
from pvs_bug_factory.integrations import github_client, jira_client

logger = logging.getLogger("pvs_bug_factory.ticket_chat")

LOGS = Path(config.RUN_DIR)
CHAT_HOME = Path(config.ENVS_YML_PATH).expanduser().parent / "chat"
_PROJECTS_DIR = Path(__file__).resolve().parent.parent.parent
_TICKET_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
_BLOCK_RE = re.compile(r"```(proposal|action|draft:jira|draft:pr|draft:kb)[ \t]*\n(.*?)\n```", re.S)
_PR_REPO_RE = re.compile(r"github\.com/[^/]+/([^/]+)/pull/\d+")

MAX_IMAGE_BYTES = 8_000_000
_IMAGE_MAGIC = ((b"\x89PNG\r\n\x1a\n", ".png"), (b"\xff\xd8\xff", ".jpg"),
                (b"GIF87a", ".gif"), (b"GIF89a", ".gif"))


def _check_key(key: str) -> str:
    key = (key or "").strip()
    if not _TICKET_RE.match(key):
        raise ValueError(f"not a ticket key: {key!r}")
    return key


def rec_dir(key: str) -> Path:
    return LOGS / f"chat_{_check_key(key)}"


def _session_file(key: str) -> Path:
    return rec_dir(key) / "session.json"


def load_session(key: str) -> dict:
    try:
        return json.loads(_session_file(key).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_session(key: str, s: dict) -> None:
    rec_dir(key).mkdir(parents=True, exist_ok=True)
    _session_file(key).write_text(json.dumps(s, indent=1), encoding="utf-8")


def turns(key: str) -> list:
    f = rec_dir(key) / "turns.jsonl"
    out = []
    try:
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def _append_jsonl(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj) + "\n")


# ───────────────────────────── repo / worktree ─────────────────────────────────

def _repo_paths() -> dict:
    return {config.PVSIGNAL_REPO: config.PVSIGNAL_PATH,
            **({config.PVSNG_REPO: config.PVSNG_PATH} if config.FRONTEND_ENABLED else {}),
            **{s["repo"]: s["path"] for s in getattr(config, "PLUGIN_REPOS", [])}}


def ticket_prs(key: str) -> list:
    """Every PR whose head is bug/<KEY>, in any repo and any state, newest first:
    [{url, repo, number, state, base, draft, title}]. Actions may only touch these."""
    def one(repo):
        r = subprocess.run(["gh", "pr", "list", "--repo", f"{config.GITHUB_REPO_OWNER}/{repo}",
                            "--head", f"bug/{key}", "--state", "all", "--json",
                            "url,number,state,baseRefName,isDraft,title"],
                           capture_output=True, text=True, timeout=60)
        try:
            return [{"url": x["url"], "repo": repo, "number": x["number"], "state": x["state"],
                     "base": x["baseRefName"], "draft": x["isDraft"], "title": x["title"]}
                    for x in json.loads(r.stdout or "[]")]
        except (ValueError, KeyError):
            return []
    with ThreadPoolExecutor(max_workers=4) as pool:
        out = [pr for prs in pool.map(one, list(_repo_paths())) for pr in prs]
    return sorted(out, key=lambda x: (x["state"] != "OPEN", -x["number"]))


def pr_target(meta: dict) -> tuple:
    """(pr_url, repo, local repo path) of the PR the chat works on: the pvsignal PR when
    the ticket has one, else its first PR. ("", "", "") when there is no PR."""
    urls = meta.get("pr_urls") or []
    pick = next((u for u in urls if f"/{config.PVSIGNAL_REPO}/pull/" in u), urls[0] if urls else "")
    m = _PR_REPO_RE.search(pick or "")
    if not m:
        return "", "", ""
    return pick, m.group(1), _repo_paths().get(m.group(1), "")


def _git(args: list, cwd: str, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=timeout)


def _remote_has(repo_path: str, branch: str) -> bool:
    r = _git(["ls-remote", "--heads", "origin", branch], repo_path, timeout=60)
    return bool(r.stdout.strip())


def ensure_worktree(key: str, meta: dict) -> str:
    """The chat's worktree (created on the first Act turn, then reused). It starts at
    origin/bug/<KEY> when that branch exists, else at origin/<base> picked from the
    ticket's fix version, so a ticket with no PR yet can get one. Returns its path;
    raises RuntimeError when it cannot be made."""
    s = load_session(key)
    wt = s.get("worktree")
    if wt and Path(wt, ".git").exists():
        return wt
    _, repo, repo_path = pr_target(meta)
    if not repo_path:
        repo = meta.get("repo") if meta.get("repo") in _repo_paths() else config.PVSIGNAL_REPO
        repo_path = _repo_paths()[repo]
    if not Path(repo_path, ".git").exists():
        raise RuntimeError(f"no local clone for {repo} at {repo_path}")
    branch = f"bug/{key}"
    base, why = (issues.base_for(key) if issues.is_issue(key)
                 else base_branch.for_ticket(jira_client.fetch_issue(key) or {"key": key}))
    start = branch if _remote_has(repo_path, branch) else base
    wt = str(CHAT_HOME / key / repo)
    Path(wt).parent.mkdir(parents=True, exist_ok=True)
    _git(["fetch", "origin", start], repo_path, timeout=300)
    _git(["worktree", "prune"], repo_path)
    w = _git(["worktree", "add", "--detach", wt, f"origin/{start}"], repo_path)
    if w.returncode != 0:
        raise RuntimeError("worktree add failed: " + w.stderr.strip()[:300])
    s.update(worktree=wt, repo_path=repo_path, repo=repo, base=base, base_note=why, started_from=start)
    _save_session(key, s)
    return wt


def pending_commits(key: str) -> dict:
    """Commits in the chat worktree that are not on origin/bug/<KEY> yet. `diverged` is
    True when HEAD no longer builds on the remote branch (e.g. the fix was redone on
    another base): pushing then needs the force option."""
    s = load_session(key)
    wt = s.get("worktree")
    empty = {"commits": [], "diff": "", "dirty": "", "diverged": False, "branch_exists": False,
             "base": s.get("base", ""), "repo": s.get("repo", "")}
    if not wt or not Path(wt, ".git").exists():
        return empty
    remote = f"origin/bug/{key}"
    exists = _git(["rev-parse", "--verify", "--quiet", remote], wt).returncode == 0
    diverged = exists and _git(["merge-base", "--is-ancestor", remote, "HEAD"], wt).returncode != 0
    since = remote if exists and not diverged else f"origin/{s.get('base') or config.DEFAULT_BASE_BRANCH}"
    log = _git(["log", "--format=%h %s", f"{since}..HEAD"], wt)
    diff = _git(["diff", f"{since}...HEAD"], wt)
    dirty = _git(["status", "--porcelain"], wt)
    commits = [l for l in log.stdout.splitlines() if l.strip()]
    return {**empty, "commits": commits, "diff": diff.stdout[:200_000], "dirty": dirty.stdout.strip(),
            "diverged": bool(diverged and commits), "branch_exists": exists}


def push(key: str, force: bool = False) -> dict:
    """Push the chat worktree to bug/<KEY>. Fast-forward only unless `force`, which
    replaces the branch (--force-with-lease) and is offered only when it diverged."""
    wt = load_session(key).get("worktree")
    if not wt or not Path(wt, ".git").exists():
        return {"ok": False, "error": "no chat worktree: switch to Act and let the agent make a change first"}
    pend = pending_commits(key)
    if not pend["commits"]:
        return {"ok": False, "error": "nothing to push"}
    if pend["dirty"]:
        return {"ok": False, "error": "the worktree has uncommitted changes: ask the agent to commit or drop them"}
    if pend["diverged"] and not force:
        return {"ok": False, "error": "the branch was rebuilt on a different base: use Replace branch (force)"}
    args = ["push"] + (["--force-with-lease"] if force else []) + ["origin", f"HEAD:refs/heads/bug/{key}"]
    r = _git(args, wt, timeout=300)
    if r.returncode != 0:
        return {"ok": False, "error": (r.stderr or r.stdout).strip()[-600:]}
    _git(["fetch", "origin", f"bug/{key}"], wt)
    sha = _git(["rev-parse", "--short", "HEAD"], wt).stdout.strip()
    _append_jsonl(rec_dir(key) / "published.jsonl",
                  {"kind": "action", "action": "push", "force": force, "sha": sha, "at": _now()})
    return {"ok": True, "sha": sha}


def remove_worktree(key: str) -> None:
    s = load_session(key)
    wt, repo_path = s.get("worktree"), s.get("repo_path")
    if wt and repo_path:
        _git(["worktree", "remove", "--force", wt], repo_path)
        _git(["worktree", "prune"], repo_path)
    if wt:
        shutil.rmtree(wt, ignore_errors=True)


ACTIONS = ("push", "force_push", "open_pr", "close_pr", "reopen_pr", "retarget_pr", "ready_pr", "draft_pr")
_PR_FOOTER = ("\n\n---\n🤖 Raised from the Bug Factory ticket chat at the developer's request. "
              "**Requires human review + QA before merge.**")


def _gh(args: list, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], cwd=config.PVSIGNAL_PATH, capture_output=True, text=True,
                          timeout=timeout)


def _pick_pr(key: str, url: str, states: tuple) -> dict:
    """The ticket PR an action targets: `url` if it is one of bug/<KEY>'s PRs, else the
    only one in `states`. Raises ValueError otherwise, so no other PR can be touched."""
    prs = ticket_prs(key)
    if url:
        hit = next((p for p in prs if p["url"].rstrip("/") == url.rstrip("/")), None)
        if not hit:
            raise ValueError(f"{url} is not a bug/{key} PR")
        if hit["state"] not in states:
            raise ValueError(f"{url} is {hit['state'].lower()}")
        return hit
    cands = [p for p in prs if p["state"] in states]
    if len(cands) != 1:
        raise ValueError(f"say which PR: {len(cands)} {'/'.join(x.lower() for x in states)} PR(s) on bug/{key}")
    return cands[0]


def run_action(key: str, spec: dict) -> dict:
    """Carry out one action the developer clicked. Every action is limited to this
    ticket: its bug/<KEY> branch and the PRs whose head is that branch."""
    key = _check_key(key)
    spec = spec if isinstance(spec, dict) else {}
    act = spec.get("action", "")
    if act not in ACTIONS:
        return {"ok": False, "error": f"unknown action {act!r}"}
    try:
        if act in ("push", "force_push"):
            res = push(key, force=(act == "force_push"))
            return res
        if act == "open_pr":
            return _open_pr(key, spec)
        if act == "close_pr":
            pr = _pick_pr(key, spec.get("pr", ""), ("OPEN",))
            args = ["pr", "close", pr["url"]]
            if (spec.get("comment") or "").strip():
                args += ["--comment", spec["comment"].strip()]
        elif act == "reopen_pr":
            pr = _pick_pr(key, spec.get("pr", ""), ("CLOSED",))
            args = ["pr", "reopen", pr["url"]]
        elif act == "retarget_pr":
            pr = _pick_pr(key, spec.get("pr", ""), ("OPEN",))
            base = (spec.get("base") or "").strip()
            repo_path = _repo_paths().get(pr["repo"], config.PVSIGNAL_PATH)
            if not base or not _remote_has(repo_path, base):
                return {"ok": False, "error": f"base branch {base or '(none)'} does not exist on origin"}
            args = ["pr", "edit", pr["url"], "--base", base]
        else:   # ready_pr / draft_pr
            pr = _pick_pr(key, spec.get("pr", ""), ("OPEN",))
            args = ["pr", "ready", pr["url"]] + (["--undo"] if act == "draft_pr" else [])
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    r = _gh(args)
    if r.returncode != 0:
        return {"ok": False, "error": (r.stderr or r.stdout).strip()[-500:]}
    _append_jsonl(rec_dir(key) / "published.jsonl",
                  {"kind": "action", "action": act, "pr": pr["url"], "base": spec.get("base"), "at": _now()})
    return {"ok": True, "pr": pr["url"]}


def _open_pr(key: str, spec: dict) -> dict:
    """Push the chat worktree (if it has new commits) and open a PR from bug/<KEY>."""
    s = load_session(key)
    if not s.get("worktree"):
        return {"ok": False, "error": "no chat worktree: switch to Act and let the agent make the change first"}
    repo = s.get("repo") or config.PVSIGNAL_REPO
    if any(p["state"] == "OPEN" and p["repo"] == repo for p in ticket_prs(key)):
        return {"ok": False, "error": f"bug/{key} already has an open PR in {repo}"}
    pend = pending_commits(key)
    if pend["commits"]:
        pushed = push(key, force=bool(spec.get("force")))
        if not pushed.get("ok"):
            return pushed
    elif not pend["branch_exists"]:
        return {"ok": False, "error": "nothing to raise: the worktree has no commits yet"}
    base = (spec.get("base") or s.get("base") or "").strip()
    repo_path = s.get("repo_path") or config.PVSIGNAL_PATH
    if not base or not _remote_has(repo_path, base):
        return {"ok": False, "error": f"base branch {base or '(none)'} does not exist on origin"}
    title = (spec.get("title") or "").strip() or key
    if not title.startswith(key):
        title = f"{key}: {title}"
    body = (spec.get("body") or "").strip()
    if s.get("base_note") and base == s.get("base"):
        body += f"\n\n### Base branch\n`{base}` — {s['base_note']}"
    args = ["pr", "create", "--repo", f"{config.GITHUB_REPO_OWNER}/{repo}", "--base", base,
            "--head", f"bug/{key}", "--title", title[:200], "--body", body + _PR_FOOTER]
    if spec.get("draft"):
        args.append("--draft")
    r = _gh(args)
    if r.returncode != 0:
        return {"ok": False, "error": (r.stderr or r.stdout).strip()[-500:]}
    url = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    _append_jsonl(rec_dir(key) / "published.jsonl",
                  {"kind": "action", "action": "open_pr", "pr": url, "base": base,
                   "draft": bool(spec.get("draft")), "at": _now()})
    return {"ok": True, "pr": url}


# ───────────────────────────────── turns ───────────────────────────────────────

def save_images(key: str, images: list) -> list:
    """Validate and store uploaded screenshots ([{name, b64}]). Returns saved paths.
    Type comes from the file's magic bytes; the name is generated, never the client's."""
    if not images:
        return []
    up = rec_dir(key) / "uploads"
    up.mkdir(parents=True, exist_ok=True)
    out = []
    for i, im in enumerate(images):
        try:
            raw = base64.b64decode((im or {}).get("b64", ""), validate=True)
        except (ValueError, TypeError):
            raise ValueError("image is not valid base64")
        if len(raw) > MAX_IMAGE_BYTES:
            raise ValueError(f"image larger than {MAX_IMAGE_BYTES // 1_000_000} MB")
        ext = next((e for magic, e in _IMAGE_MAGIC if raw.startswith(magic)), "")
        if not ext and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            ext = ".webp"
        if not ext:
            raise ValueError("only PNG, JPEG, GIF or WebP images are accepted")
        p = up / f"{time.strftime('%Y%m%d-%H%M%S')}-{i}{ext}"
        p.write_bytes(raw)
        out.append(str(p))
    return out


def _evidence_prefix() -> str:
    return f"{sys.executable} -m pvs_bug_factory.products.pvs.environments.evidence"


# Chat turns run like the pipeline agent (bypassPermissions: Python heredocs, grep/sed,
# pipes, the evidence CLI over SSH/SQL, Gradle) so they can debug the same way. What a
# turn must NOT do is enforced with deny rules, which hold even in bypass mode and are
# checked against every sub-command of a compound command (`cd x && git push` is denied).
# GitHub/Jira writes are actions the developer clicks (run_action / publish), never the agent.
_DENY_ALWAYS = [
    "git push", "git -C", "git remote", "git config", "git filter-branch", "git update-ref",
    "git branch -D", "git branch -d", "git tag", "git worktree",
    "gh pr create", "gh pr close", "gh pr reopen", "gh pr edit", "gh pr merge", "gh pr comment",
    "gh pr review", "gh pr ready", "gh api", "gh issue", "gh repo", "gh release", "gh workflow",
    "gh secret", "gh variable", "gh auth", "gh gist",
    "rm -rf", "sudo",
]
# Ask turns: no code changes, and the cwd is the developer's own checkout, so nothing that
# moves its branch, index or files.
_DENY_ASK = ["git add", "git commit", "git checkout", "git switch", "git restore", "git reset",
             "git stash", "git cherry-pick", "git rebase", "git merge", "git pull", "git clean",
             "git rm", "git mv", "git apply", "git am", "git revert",
             "./gradlew", "gradle", "./run-spec.sh"]


def _repo_dirs() -> list:
    return [d for d in {config.PVSIGNAL_PATH, config.PVSNG_PATH if config.FRONTEND_ENABLED else "",
                        *(r.get("path") for r in getattr(config, "PLUGIN_REPOS", []) or []),
                        str(_PROJECTS_DIR / "pvs_bug_factory")} if d]


def denied_tools(mode: str) -> list:
    """Deny rules for a turn. Act turns may edit only the chat worktree (under CHAT_HOME):
    the developer's checkouts and the Bug Factory itself are denied to the edit tools."""
    rules = [f"Bash({c}:*)" for c in _DENY_ALWAYS]
    if mode == "act":
        rules += [f"Edit(/{str(Path(d).expanduser()).rstrip('/')}/**)" for d in _repo_dirs()]
    else:
        rules += [f"Bash({c}:*)" for c in _DENY_ASK]
        rules += ["Edit", "Write", "MultiEdit", "NotebookEdit"]
    return rules


def _reported(key: str) -> str:
    if issues.is_issue(key):
        return issues.reported_day(key)
    tp = LOGS / f"taskprompt_{key}.txt"
    try:
        for line in tp.read_text(encoding="utf-8", errors="ignore").splitlines()[:40]:
            if line.startswith("Reported:"):
                v = line.split(":", 1)[1].strip()
                return "" if v.startswith("(") else v[:10]
    except OSError:
        pass
    return ""


def _first_message(key: str, dossier: str, meta: dict) -> str:
    env = meta.get("env_url") or ""
    if env:
        ev = agent_runner.route_a_block(env, _reported(key)).replace(
            "Route B", "reading the code (Route B)")
        if agent_runner._is_multitenant({"environment": env}, meta.get("base") or ""):
            ev += agent_runner._mt_checklist()
    else:
        ev = ("\nNo environment URL is recorded for this ticket, so live evidence is unavailable "
              "unless the developer names the environment; then use "
              f"`{_evidence_prefix()} <check|logs|incident|pg|oracle|smoke|scheduler> --env '<url>' ...`.\n")
    return (f"{dossier}\n\n---\nDEBUGGING THIS TICKET — investigate the way the Bug Factory pipeline does:"
            f"{ev}\n"
            f"Your working directory is the developer's checkout {meta.get('_repo_path') or config.PVSIGNAL_PATH} "
            + (f"(other repos: {config.FRONTEND_KEY} {config.PVSNG_PATH}). " if config.FRONTEND_ENABLED else ". ")
            + "Read the code at the PR's version with "
            f"`git show origin/<branch>:<path>`; the checkout may be on another branch.\n\n"
            f"Read the dossier, then wait for the developer's question below. Answer only about {key}.\n\n---\n"
            f"Developer:\n")


def _image_note(paths: list) -> str:
    if not paths:
        return ""
    return ("\n\nThe developer attached screenshot(s). Read each before answering:\n"
            + "\n".join(f"- {p}" for p in paths))


def build_turn(key: str, text: str, image_paths: list, mode: str) -> dict:
    """Prepare one turn: returns {cmd, cwd, env, session_id, first, worktree, meta}.
    Raises ValueError / RuntimeError with a message for the UI."""
    key = _check_key(key)
    if mode not in ("ask", "act", "apply"):
        raise ValueError("mode must be ask, act or apply")
    text = (text or "").strip()
    if not text and not image_paths and mode != "apply":
        raise ValueError("empty message")
    dossier, meta = ticket_dossier.build(key)
    s = load_session(key)
    first = not s.get("session_id")
    sid = s.get("session_id") or str(uuid.uuid4())
    pr_url, _, repo_path = pr_target(meta)
    if not repo_path and meta.get("repo") in _repo_paths():
        repo_path = _repo_paths()[meta["repo"]]          # an issue with no PR yet: its chosen repo

    wt = s.get("worktree") if s.get("worktree") and Path(s["worktree"], ".git").exists() else ""
    if mode in ("act", "apply"):
        wt = ensure_worktree(key, meta)
        s = load_session(key)
        head = _git(["rev-parse", "--short", "HEAD"], wt).stdout.strip()
        ctx = (f"ACT TURN. You may change code now. Your working directory is the chat worktree {wt} "
               f"(repo {s.get('repo')}, detached at {head}; it started from origin/{s.get('started_from')}; "
               f"the ticket's base is {s.get('base')} — {s.get('base_note')}). Edit only there, run only "
               f"the affected spec(s), `git add` what you changed and `git commit -m \"{key}: …\"`. You "
               f"cannot push or touch PRs yourself: end your reply with ```action blocks for what should "
               f"happen on GitHub, and the developer clicks them.")
        if mode == "apply":
            msg = ctx + "\n\nCarry out your most recent ```proposal``` now."
            if text:
                msg += f"\n\nDeveloper's note for this change:\n{text}"
        else:
            msg = ctx + f"\n\nDeveloper:\n{text or '(see the attached screenshot)'}"
        mode = "act"
    else:
        msg = text or "(see the attached screenshot)"
    msg += _image_note(image_paths)
    try:
        from pvs_bug_factory.core import evidence_files
        msg += evidence_files.context_block(key)
    except Exception:  # noqa: BLE001
        pass
    if first:
        msg = _first_message(key, dossier, {**meta, "_repo_path": repo_path}) + msg

    rd = rec_dir(key)
    rd.mkdir(parents=True, exist_ok=True)
    sysprompt = rd / "sysprompt.txt"
    sysprompt.write_text(agent_runner._build_system_prompt(meta.get("base") or "",
                                                           core_prompt="ticket_chat.md")
                         + f"\n\n---\nThis conversation is about {key} only"
                         + (f" (PR {pr_url})." if pr_url else " (no PR was opened).")
                         + (f"\n{key} is an issue the developer reported directly in the Bug Factory: there is "
                            "NO Jira ticket and NO pipeline run, so there is no RCA, gate result or reviewed PR to "
                            "lean on. You are the investigation: gather the live evidence first, localise the origin "
                            "on the failing path, establish the root cause, and in an Act turn fix it with a spec that "
                            "replays the observed failure, exactly as the pipeline would. The report may be vague: "
                            "ask for the environment, the exact screen/steps or the time only when you cannot find "
                            "them yourself. Jira comment drafts cannot be posted (there is no ticket) — offer one only "
                            "if the developer asks, for pasting into a new ticket." if issues.is_issue(key) else ""),
                         encoding="utf-8")

    cwd = wt or repo_path or config.PVSIGNAL_PATH
    add_dirs = [str(rd)]
    att = LOGS / f"attachments_{key}"
    if att.is_dir():
        add_dirs.append(str(att))
    evd = LOGS / f"evidence_{key}"
    if evd.is_dir():
        add_dirs.append(str(evd))
    cmd = [config.CLAUDE_CLI, "-p", "--model", config.CLAUDE_MODEL,
           "--append-system-prompt-file", str(sysprompt),
           "--output-format", "stream-json", "--verbose",
           "--permission-mode", "bypassPermissions", "--strict-mcp-config",
           "--disallowedTools", *denied_tools(mode)]
    cmd += ["--session-id", sid] if first else ["--resume", sid]
    if config.AGENT_ISOLATE_USER_CONTEXT:
        # The chat runs in the developer's real checkout: without this it would load their
        # personal auto-memory and user plugins/hooks (config.AGENT_ISOLATE_USER_CONTEXT).
        cmd += ["--setting-sources", "project,local"]
    for d in add_dirs:
        cmd += ["--add-dir", d]
    # Same environment as the pipeline agent: the harness's interpreter first on PATH (a
    # bare `python3` then still has pyyaml/oracledb) and the package parent on PYTHONPATH.
    env = {**os.environ,
           "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", ""),
           "PYTHONPATH": os.pathsep.join(p for p in (str(_PROJECTS_DIR), os.environ.get("PYTHONPATH", "")) if p)}
    if config.AGENT_ISOLATE_USER_CONTEXT:
        env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return {"cmd": cmd, "cwd": cwd, "env": env, "stdin": msg, "session_id": sid, "first": first,
            "worktree": wt, "meta": meta}


def start_turn(key: str, text: str, image_paths: list, mode: str, logfile: str,
               run_id: int) -> subprocess.Popen:
    """Launch one turn; its stream-json goes to `logfile`. The prompt goes in on stdin
    (the dossier is far past the argv limit on a first turn)."""
    t = build_turn(key, text, image_paths, mode)
    s = load_session(key)
    if t["first"]:
        s.update(session_id=t["session_id"], created=_now())
    s["turns"] = int(s.get("turns", 0)) + 1
    _save_session(key, s)
    _append_jsonl(rec_dir(key) / "turns.jsonl",
                  {"run_id": run_id, "mode": mode, "text": (text or "").strip(),
                   "images": image_paths, "log": logfile, "at": _now()})
    lf = open(logfile, "w")
    p = subprocess.Popen(t["cmd"], cwd=t["cwd"], env=t["env"], stdin=subprocess.PIPE,
                         stdout=lf, stderr=subprocess.STDOUT, start_new_session=True, text=True)
    try:
        p.stdin.write(t["stdin"])
        p.stdin.close()
    except BrokenPipeError:
        pass
    return p


def turn_reply(logfile: str) -> dict:
    """Final text, proposal and drafts of a finished turn, parsed from its log."""
    path = Path(logfile or "")
    if not path.is_file():
        return {"reply": "", "blocks": [], "cost": None, "denied": []}
    text, usage = agent_runner._parse_stream(path)
    denied = []
    try:
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith('{"type":"result"'):
                ev = json.loads(line)
                denied = [{"tool": d.get("tool_name"),
                           "input": json.dumps(d.get("tool_input"))[:200]} for d in ev.get("permission_denials") or []]
    except (OSError, ValueError):
        pass
    blocks = [{"kind": k, "text": b.strip()} for k, b in _BLOCK_RE.findall(text or "")]
    return {"reply": text, "blocks": blocks, "cost": usage.get("total_cost_usd"), "denied": denied}


# ─────────────────────────────── publishing ────────────────────────────────────

def publish(key: str, kind: str, text: str) -> dict:
    """Publish a draft the developer approved: jira | pr | kb."""
    key = _check_key(key)
    text = (text or "").strip()
    if not text:
        return {"ok": False, "error": "empty draft"}
    if kind == "jira":
        if issues.is_issue(key):
            return {"ok": False, "error": f"{key} has no Jira ticket — copy the draft into a new ticket instead"}
        ok = jira_client.post_text(key, text)
        res = {"ok": ok} if ok else {"ok": False, "error": "Jira post failed (see server log)"}
    elif kind == "pr":
        _, meta = ticket_dossier.build(key)
        pr_url, _, _ = pr_target(meta)
        if not pr_url:
            return {"ok": False, "error": "this ticket has no PR"}
        ok = github_client.post_pr_comment(pr_url, text)
        res = {"ok": True, "pr": pr_url} if ok else {"ok": False, "error": "PR comment failed"}
    elif kind == "kb":
        try:
            entry = json.loads(text)
        except ValueError as e:
            return {"ok": False, "error": f"KB draft is not valid JSON: {e}"}
        kid = kb_writer.record_entry(key, entry)
        if not kid:
            return {"ok": False, "error": "KB entry needs pattern and applies_when"}
        res = {"ok": not kid.startswith("dup:"), "id": kid,
               **({"error": "the KB already has this entry"} if kid.startswith("dup:") else {})}
    else:
        return {"ok": False, "error": f"unknown draft kind {kind!r}"}
    if res.get("ok"):
        _append_jsonl(rec_dir(key) / "published.jsonl", {"kind": kind, "text": text, "at": _now()})
    return res


def reset(key: str) -> dict:
    """Start over: archive the session, drop the worktree. History stays on disk."""
    key = _check_key(key)
    s = load_session(key)
    remove_worktree(key)
    rd = rec_dir(key)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    if (rd / "turns.jsonl").exists():
        (rd / "turns.jsonl").rename(rd / f"turns_{stamp}.jsonl")
    archived = list(s.get("archived_sessions") or [])
    if s.get("session_id"):
        archived.append({"session_id": s["session_id"], "turns_file": f"turns_{stamp}.jsonl", "at": _now()})
    _save_session(key, {"archived_sessions": archived})
    return {"ok": True}


def _now() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
