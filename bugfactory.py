#!/usr/bin/env python3
"""Bug Factory launcher for macOS, Linux and Windows (standard library only).

    python bugfactory.py setup        one-time onboarding (safe to re-run)
    python bugfactory.py ui           start the web UI and open http://127.0.0.1:8765
    python bugfactory.py doctor       check config, logins and environment access
    python bugfactory.py autostart install|remove
                                      start the web UI at login (macOS launch agent,
                                      Linux systemd user service, Windows Task Scheduler)

Runs are started from the web UI. Windows: use `py bugfactory.py …` or setup.cmd / run-ui.cmd.
"""
from __future__ import annotations

import argparse
import getpass
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import base64
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"
PVS_DIR = Path.home() / ".pvsignal"
PORT = 8765
OWNER = "RxLogix"
sys.stdout.reconfigure(line_buffering=True)   # keep our lines in order with child process output
if IS_WIN:
    os.system("")   # enable ANSI colours in the Windows console
B, G, Y, R, Z = "\033[1m", "\033[32m", "\033[33m", "\033[31m", "\033[0m"


def say(m): print(f"\n{B}{m}{Z}")
def ok(m): print(f"  {G}✓{Z} {m}")
def warn(m): print(f"  {Y}!{Z} {m}")
def err(m): print(f"  {R}✗{Z} {m}")


def die(m):
    err(m)
    sys.exit(1)


def ask(prompt: str, default: str = "") -> str:
    try:
        a = input(f"  {prompt} ").strip()
    except EOFError:
        a = ""
    return a or default


def which(tool: str) -> str | None:
    p = shutil.which(tool)
    if not p and IS_WIN and tool == "openssl":          # Git for Windows ships one
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")):
            for sub in (r"Git\usr\bin\openssl.exe", r"Programs\Git\usr\bin\openssl.exe"):
                c = Path(base) / sub
                if c.is_file():
                    return str(c)
    return p


def run(cmd: list, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def open_url(url: str) -> None:
    print(f"  → {url}")
    try:
        webbrowser.open(url)
    except Exception:  # noqa: BLE001
        pass


# ───────────────────────────── paths ─────────────────────────────

def venv_python() -> Path:
    return HERE / ".venv" / ("Scripts/python.exe" if IS_WIN else "bin/python")


def import_root() -> Path:
    """Folder to put on PYTHONPATH so `import pvs_bug_factory` works whatever this folder is called
    (e.g. Engineering-Utilities/BugFactory). Uses a symlink (macOS/Linux) or junction (Windows)."""
    if HERE.name == "pvs_bug_factory":
        return HERE.parent
    root = Path.home() / ".bug-factory" / "pkgroot"
    link = root / "pvs_bug_factory"
    root.mkdir(parents=True, exist_ok=True)
    try:
        if link.exists() and link.resolve() == HERE:
            return root
    except OSError:
        pass
    if link.exists() or link.is_symlink():
        if IS_WIN:
            run(["cmd", "/c", "rmdir", str(link)])
        else:
            link.unlink()
    if IS_WIN:
        r = run(["cmd", "/c", "mklink", "/J", str(link), str(HERE)])
        if r.returncode != 0:
            die("could not link the package folder: " + (r.stderr or r.stdout).strip())
    else:
        link.symlink_to(HERE, target_is_directory=True)
    return root


def py_env() -> dict:
    env = dict(os.environ)
    root = str(import_root())
    env["PYTHONPATH"] = root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env.setdefault("PYTHONUTF8", "1")
    return env


def env_get(key: str) -> str:
    f = HERE / ".env"
    if not f.is_file():
        return ""
    val = ""
    for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith(key + "="):
            val = line.split("=", 1)[1]
    return val


def restrict(path: Path) -> None:
    if IS_WIN:
        user = os.environ.get("USERNAME")
        if user:
            run(["icacls", str(path), "/inheritance:r", "/grant:r", f"{user}:F"])
    else:
        os.chmod(path, 0o600)


# ───────────────────────────── setup ─────────────────────────────

def step_from(src: str) -> None:
    say("0/7  Carrying your state across from " + src)
    old = Path(src).expanduser().resolve()
    if not old.is_dir():
        die("--from: no such folder")
    if old == HERE:
        die("--from must be the OLD install, not this folder")
    if (old / ".env").is_file():
        shutil.copy2(old / ".env", HERE / ".env")
        restrict(HERE / ".env")
        ok(".env (your Jira token, repo paths, settings)")
    if (old / "logs").is_dir():
        shutil.copytree(old / "logs", HERE / "logs", dirs_exist_ok=True)
        ok("logs/ (run history, transcripts)")
    for db in (old / "webui").glob("*.db"):
        shutil.copy2(db, HERE / "webui" / db.name)
        ok(f"web UI history ({db.name})")
    kb = Path("products") / "pvs" / "knowledge" / "pvs_learned_patterns.md"
    old_kb = next((old / k for k in (kb, Path("knowledge") / "pvs_learned_patterns.md") if (old / k).is_file()), None)
    if old_kb and (HERE / kb).is_file():   # older installs kept it in knowledge/
        sec = re.compile(r"(?m)^## .*?<!-- learned:([^\s>]+) -->")

        def sections(text):
            ms = list(sec.finditer(text))
            return {m.group(1): text[m.start():(ms[i + 1].start() if i + 1 < len(ms) else len(text))].rstrip() + "\n"
                    for i, m in enumerate(ms)}
        new = (HERE / kb).read_text(encoding="utf-8")
        have = set(sections(new))
        extra = [b for k, b in sections(old_kb.read_text(encoding="utf-8")).items() if k not in have]
        if extra:
            (HERE / kb).write_text(new.rstrip() + "\n\n" + "\n".join(extra), encoding="utf-8")
        ok(f"learned patterns: {len(have)} shipped + {len(extra)} of yours merged")


def step_prereqs() -> None:
    say("1/7  Prerequisites")
    if sys.version_info < (3, 10):
        die(f"Python 3.10+ is required (this is {sys.version.split()[0]})")
    ok(f"Python {sys.version.split()[0]} ({sys.executable})")
    hints = {
        "git": "https://git-scm.com/downloads (Windows: Git for Windows, which also provides Git Bash)",
        "ssh": "Windows: Settings › Apps › Optional features › OpenSSH Client; Linux: openssh-client",
        "claude": "https://docs.claude.com/en/docs/claude-code/setup",
        "gh": "https://cli.github.com",
    }
    missing = False
    for tool, hint in hints.items():
        if which(tool):
            ok(tool)
        else:
            err(f"{tool} missing — {hint}")
            missing = True
    if which("openssl"):
        ok("openssl")
    else:
        warn("openssl not found — needed only to unpack a shared environment pack")
    if IS_WIN and not (shutil.which("bash") or Path(os.environ.get("ProgramFiles", r"C:\Program Files"), r"Git\bin\bash.exe").is_file()):
        warn("Git Bash not found — Claude Code on Windows needs it (install Git for Windows)")
    if missing:
        die("install the missing tools, then run setup again")
    ok("java") if which("java") else warn("java not found — backend fixes can't be compile/test-verified")
    ok("node") if which("node") else warn("node not found — the optional pvs-ng spec check is unavailable")


def step_venv() -> Path:
    say("2/7  Python environment")
    py = venv_python()
    if not py.is_file() or run([str(py), "-m", "pip", "--version"]).returncode != 0:
        shutil.rmtree(HERE / ".venv", ignore_errors=True)
        r = run([sys.executable, "-m", "venv", str(HERE / ".venv")])
        if r.returncode != 0:
            die("could not create .venv" + (" — on Debian/Ubuntu: sudo apt install python3-venv" if not IS_WIN else "")
                + "\n" + (r.stderr or "")[-300:])
        ok("created .venv")
    for args in (["-m", "pip", "install", "-q", "--upgrade", "pip"],
                 ["-m", "pip", "install", "-q", "-r", str(HERE / "requirements.txt")]):
        r = subprocess.run([str(py), *args])
        if r.returncode != 0:
            die("dependency install failed")
    ok("dependencies installed")
    import_root()
    ok("package importable as pvs_bug_factory")
    return py


def step_claude() -> str:
    say("3/7  Claude Code")
    claude = which("claude")

    def status():
        r = run([claude, "auth", "status", "--json"])
        try:
            return json.loads(r.stdout or "{}")
        except ValueError:
            return {}
    st = status()
    if not st.get("loggedIn"):
        print("  Signing in to Claude Code (a browser window opens)…")
        subprocess.run([claude, "auth", "login"])
        st = status()
    if not st.get("loggedIn"):
        die("Claude Code is still not logged in — run 'claude auth login' and run setup again")
    ok("Claude Code logged in" + (f" as {st['email']}" if st.get("email") else ""))
    r = run([claude, "-p", "Reply with exactly: OK"], timeout=180)
    if (r.stdout or "").strip() == "OK":
        ok("headless 'claude -p' works (this is what the pipeline drives)")
    else:
        warn("headless 'claude -p' did not answer OK — runs may fail; try 'claude' once interactively")
    return st.get("email") or ""


def step_github(claude_email: str) -> dict:
    say("4/7  GitHub")
    gh = which("gh")
    if run([gh, "auth", "status", "-h", "github.com"]).returncode != 0:
        subprocess.run([gh, "auth", "login", "-h", "github.com", "-p", "https", "-w", "-s", "repo,read:org"])
    if run([gh, "auth", "status", "-h", "github.com"]).returncode != 0:
        die("gh login failed — run 'gh auth login' and run setup again")
    ok("gh logged in")
    if run([gh, "auth", "setup-git", "-h", "github.com"]).returncode == 0:
        ok("git uses your gh credentials for https pushes")
    git = which("git")
    if not run([git, "config", "--global", "user.email"]).stdout.strip() or \
            not run([git, "config", "--global", "user.name"]).stdout.strip():
        dn = run([gh, "api", "user", "--jq", ".name // .login"]).stdout.strip()
        name = ask(f"git author name [{dn}]:", dn)
        email = ask(f"git author email [{claude_email}]:", claude_email)
        run([git, "config", "--global", "user.name", name])
        run([git, "config", "--global", "user.email", email])
        ok(f"git identity set: {name} <{email}>")
    packs = _packs()
    names = ", ".join(f"{p['id']} ({p['name']})" for p in packs)
    current = env_get("BF_PRODUCTS") or "pvs"
    chosen = [x.strip().lower() for x in ask(f"Products you work on — {names} [{current}]:", current).split(",") if x.strip()]
    chosen = [p for p in packs if p["id"] in chosen] or [p for p in packs if p["id"] == "pvs"]
    ok("products: " + ", ".join(p["name"] for p in chosen))
    paths = {"BF_PRODUCTS": ",".join(p["id"] for p in chosen)}
    for repo, var, default in [(r["repo"], r["env"], r["default"]) for p in chosen for r in p["repos"]]:
        if not var:
            warn(f"{repo}: its product.yml has no path_env, so its path cannot be saved; skipped")
            continue
        default = env_get(var) or default
        path = os.path.expanduser(ask(f"local clone of {repo} [{default}]:", default))
        perm = run([gh, "api", f"repos/{OWNER}/{repo}", "--jq", ".permissions.push"]).stdout.strip()
        if perm == "true":
            ok(f"{OWNER}/{repo} — write access")
        elif perm == "false":
            warn(f"{OWNER}/{repo} — READ-ONLY: the pipeline can analyse but not open PRs here")
        else:
            err(f"{OWNER}/{repo} — no access (ask for access, or authorise SSO: gh auth refresh -s repo,read:org)")
        if not (Path(path) / ".git").is_dir():
            if ask(f"{repo} not found at {path} — clone it now? [Y/n]", "Y").lower() != "n":
                r = subprocess.run([gh, "repo", "clone", f"{OWNER}/{repo}", path])
                ok(f"cloned {repo}") if r.returncode == 0 else err(f"clone of {repo} failed")
            else:
                warn(f"skipped — set {var} in .env later")
        if (Path(path) / ".git").is_dir():
            r = run([git, "-C", path, "ls-remote", "--exit-code", "origin", "HEAD"], timeout=60)
            ok(f"{repo}: origin reachable") if r.returncode == 0 else err(f"{repo}: cannot reach origin")
        paths[var] = path
    # Each product's own skills (products/<id>/skills/) go into its backend clone's .claude/skills.
    for p in chosen:
        skills = sorted((HERE / "products" / p["id"] / "skills").glob("*/SKILL.md"))
        backend = next((r for r in p["repos"] if r["role"] == "backend"), None)
        if not skills or not backend:
            continue
        repo_dir = Path(paths.get(backend["env"], ""))
        if not (repo_dir / ".git").is_dir():
            warn(f"no {backend['repo']} clone — its skills are installed when you run setup again")
            continue
        for sk in skills:
            dst = repo_dir / ".claude" / "skills" / sk.parent.name / "SKILL.md"
            shutil.copytree(sk.parent, dst.parent, dirs_exist_ok=True)
            ok(f"installed skill {sk.parent.name} into {backend['repo']}/.claude/skills")
        excl = repo_dir / ".git" / "info" / "exclude"
        excl.parent.mkdir(parents=True, exist_ok=True)
        if "/.claude/" not in (excl.read_text(encoding="utf-8") if excl.exists() else "").splitlines():
            with excl.open("a", encoding="utf-8") as f:
                f.write("/.claude/\n")
    return paths


def _packs() -> list:
    """Products this install can run, with the repos each needs (read from the product packs)."""
    code = ("import json; from pvs_bug_factory.core import product as p; "
            "print(json.dumps([dict(id=x['id'], name=x['name'], repos=p.setup_repos(x['id'])) "
            "for x in p.list_products() if x.get('status') != 'planned']))")
    r = run([str(venv_python()), "-c", code], env=py_env(), cwd=str(import_root()))
    try:
        return json.loads(r.stdout)
    except ValueError:
        die("could not read the product packs: " + (r.stderr or "").strip()[-300:])


def _shared_env() -> str:
    f = HERE / "team" / "shared.env"
    return f.read_text(encoding="utf-8") if f.is_file() else ""


def _jira_check(api: str, email: str, token: str) -> tuple[bool, str]:
    auth = "Basic " + base64.b64encode(f"{email}:{token}".encode()).decode()

    def get(url):
        req = urllib.request.Request(url, headers={"Authorization": auth, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:  # noqa: S310 — fixed Atlassian URL
            return json.loads(r.read() or b"{}")
    try:
        me = get(f"{api}/myself")
        get(f"{api}/project/PVS")
        return True, me.get("displayName", "?")
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except (urllib.error.URLError, OSError) as e:
        return False, f"network error: {type(e).__name__}"


def step_jira(claude_email: str) -> tuple[str, str]:
    say("5/7  Jira")
    m = re.search(r"(?m)^JIRA_CLOUD_ID=(.+)$", _shared_env())
    cloud = (m.group(1).strip() if m else "") or "23b26e19-adf2-4b8b-b929-4bc372a9f44c"
    api = f"https://api.atlassian.com/ex/jira/{cloud}/rest/api/3"
    email, token = env_get("JIRA_USER_EMAIL"), env_get("JIRA_API_TOKEN")
    if email and token:
        good, who = _jira_check(api, email, token)
        if good:
            ok(f"existing Jira token valid — {who}")
            return email, token
    email = ask(f"Jira email [{email or claude_email}]:", email or claude_email)
    print("  Opening the Atlassian API-token page — create a token (label e.g. 'bug-factory') and copy it.")
    open_url("https://id.atlassian.com/manage-profile/security/api-tokens")
    for i in range(3):
        token = getpass.getpass("  Paste your Jira API token (hidden): ").strip()
        good, who = _jira_check(api, email, token)
        if good:
            ok(f"Jira authenticated — {who}")
            return email, token
        err(f"Jira check failed: {who} (attempt {i + 1}/3)")
    die("could not validate a Jira token — run setup again")


def step_envs(skip: bool) -> None:
    say("6/7  Shared environments (Route A)")
    pack = HERE / "team" / "envpack.enc"
    if skip:
        warn("skipped (--skip-envs)")
        return
    if not pack.is_file():
        warn("no team/envpack.enc in this bundle — add environments later on the Environments page "
             "(Onboard with Claude needs only IP, user and PEM)")
        return
    openssl = which("openssl")
    if not openssl:
        warn("openssl not found — cannot unpack the environment pack; add environments in the web UI instead")
        return
    data = None
    for i in range(3):
        pw = getpass.getpass("  Bundle passphrase (from the person who shared it): ")
        r = subprocess.run([openssl, "enc", "-d", "-aes-256-cbc", "-md", "sha256", "-pbkdf2", "-iter", "200000",
                            "-pass", "env:PVS_PASS", "-in", str(pack)], capture_output=True,
                           env=dict(os.environ, PVS_PASS=pw))
        pw = ""
        if r.returncode == 0 and r.stdout:
            data = r.stdout
            break
        err(f"wrong passphrase (attempt {i + 1}/3)")
    if data is None:
        die("could not decrypt the environment pack")
    PVS_DIR.mkdir(parents=True, exist_ok=True)
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        for m in tf.getmembers():
            name = m.name.lstrip("./")
            if not m.isfile() or ".." in Path(name).parts or Path(name).is_absolute():
                continue
            if name == "envs.yml" or re.fullmatch(r"(keys|certs)/[^/]+", name):
                files[name] = tf.extractfile(m).read()
    if "envs.yml" not in files:
        die("the environment pack has no envs.yml")
    target = PVS_DIR / "envs.yml"
    if target.exists():
        bak = PVS_DIR / f"envs.yml.bak-{time.strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(target, bak)
        warn(f"existing envs.yml backed up ({bak.name})")
    nk = nc = 0
    for name, blob in files.items():
        if name == "envs.yml":
            continue
        dst = PVS_DIR / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(blob)
        if name.startswith("keys/"):
            restrict(dst)
            nk += 1
        else:
            nc += 1
    pvs_dir = PVS_DIR.as_posix()
    target.write_text(files["envs.yml"].decode("utf-8").replace("__PVS_DIR__", pvs_dir), encoding="utf-8")
    restrict(target)
    ok(f"installed envs.yml + {nk} key(s), {nc} cert(s) into {PVS_DIR}")


def step_write_env(paths: dict, email: str, token: str) -> None:
    say("7/7  Writing .env and validating")
    env = HERE / ".env"
    if env.exists():
        shutil.copy2(env, HERE / f".env.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    lines = ["# Bug Factory — written by bugfactory.py setup. NEVER commit or share.",
             "# --- shared settings (from the bundle) ---", _shared_env().rstrip(), "# --- personal ---"]
    lines += [f"{var}={path}" for var, path in paths.items()]
    lines += [f"PVS_ENVS_YML={(PVS_DIR / 'envs.yml').as_posix()}", "PVS_DRY_RUN=true",
              f"JIRA_USER_EMAIL={email}", f"JIRA_API_TOKEN={token}"]
    tmp = HERE / ".env.new"
    tmp.write_text("\n".join(l for l in lines if l is not None) + "\n", encoding="utf-8")
    restrict(tmp)
    os.replace(tmp, env)
    ok("wrote .env (owner-only)")


def cmd_setup(a) -> None:
    say("Bug Factory — setup")
    if a.from_dir:
        step_from(a.from_dir)
    step_prereqs()
    step_venv()
    mail = step_claude()
    paths = step_github(mail)
    email, token = step_jira(mail)
    step_envs(a.skip_envs)
    step_write_env(paths, email, token)
    token = ""
    cmd_doctor(a)
    say("Setup complete.")
    me = "py bugfactory.py" if IS_WIN else "python3 bugfactory.py"
    print(f"\n  Web UI:     {me} ui            → http://127.0.0.1:{PORT}")
    print(f"  At login:   {me} autostart install")
    print()


# ───────────────────────────── doctor ─────────────────────────────

_DOCTOR = r'''
import os, socket, subprocess
from pvs_bug_factory import config
from pvs_bug_factory.products.pvs.environments import envs_resolver
from pvs_bug_factory.core import product as _product
OK, WARN, BAD = "\033[32m✓\033[0m", "\033[33m!\033[0m", "\033[31m✗\033[0m"
# Check the product this install is set up for (first of BF_PRODUCTS), not always PV Signal.
_pid = (os.environ.get("BF_PRODUCTS") or "pvs").split(",")[0].strip().lower() or "pvs"
_product.activate(_pid)
print(f"  {OK} product: {config.PRODUCT_NAME} ({_pid})")
errs = config.validate_config()
for e in errs: print(f"  {BAD} config:", e)
if not errs: print(f"  {OK} config valid")
print(f"  {OK} dry-run default: {config.DRY_RUN}")
for env in envs_resolver.load_envs():
    ssh = env.get("ssh") or {}
    host = ssh.get("host") or (ssh.get("hosts") or [None])[0]
    user, key = ssh.get("user"), os.path.expanduser(ssh.get("key_path") or "")
    if not host: continue
    name = env.get("name")
    if not (key and os.path.isfile(key)):
        print(f"  {BAD} {name}: ssh key missing ({key})"); continue
    try:
        socket.create_connection((host, 22), timeout=5).close()
    except OSError:
        print(f"  {WARN} {name}: ssh port NOT reachable (VPN/Zscaler on?)"); continue
    r = subprocess.run(["ssh", "-i", key, "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
                        "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=" + os.devnull,
                        "-o", "ConnectTimeout=12", "-o", "LogLevel=ERROR", f"{user}@{host}", "true"],
                       capture_output=True, text=True, timeout=30)
    if r.returncode == 0:
        print(f"  {OK} {name}: ssh login OK with {os.path.basename(key)}")
    elif any(s in r.stderr for s in ("kex_exchange", "Connection reset", "timed out", "Connection closed")):
        print(f"  {WARN} {name}: network dropped the ssh handshake — turn on VPN/Zscaler and re-run")
    elif "UNPROTECTED PRIVATE KEY" in r.stderr or "bad permissions" in r.stderr:
        print(f"  {BAD} {name}: the key file is readable by other users; fix its permissions")
    else:
        print(f"  {BAD} {name}: ssh login FAILED with {os.path.basename(key)}: {r.stderr.strip()[:100]}")
'''


def cmd_doctor(a) -> None:
    say("Checking configuration and environment access")
    py = venv_python()
    if not py.is_file():
        die("run setup first (no .venv)")
    subprocess.run([str(py), "-c", _DOCTOR], env=py_env(), cwd=str(import_root()))


# ───────────────────────────── ui / run ─────────────────────────────

def _python_or_die() -> str:
    py = venv_python()
    if py.is_file():
        return str(py)
    die("no .venv here — run setup first:  " + ("py" if IS_WIN else "python3") + " bugfactory.py setup")


def _port_busy(port: int) -> bool:
    import socket
    s = socket.socket()
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def cmd_ui(a) -> None:
    py = _python_or_die()
    url = f"http://127.0.0.1:{a.port}"
    if _port_busy(a.port):
        print(f"The web UI is already running at {url} (autostart, or another window).")
        if not a.no_browser:
            webbrowser.open(url)
        return
    proc = subprocess.Popen([py, "-m", "pvs_bug_factory.webui.server", "--port", str(a.port)],
                            env=py_env(), cwd=str(import_root()))
    if not a.no_browser:
        for _ in range(40):
            if _port_busy(a.port):
                webbrowser.open(url)
                break
            time.sleep(0.5)
    print(f"Bug Factory web UI: {url}   (Ctrl+C to stop)")
    try:
        sys.exit(proc.wait())
    except KeyboardInterrupt:
        proc.terminate()


# ───────────────────────────── autostart ─────────────────────────────

TASK = "Bug Factory web UI"
UNIT = "bug-factory-webui.service"


def cmd_autostart(a) -> None:
    py = _python_or_die()
    root = import_root()
    log = HERE / "logs" / "webui_server.out"
    log.parent.mkdir(exist_ok=True)
    if IS_MAC:
        script = HERE / "tools" / "install-launch-agent.sh"
        if HERE.name != "pvs_bug_factory":
            die("the macOS launch agent needs this folder to be named pvs_bug_factory")
        sys.exit(subprocess.call(["bash", str(script)] + (["--remove"] if a.action == "remove" else [])))
    if IS_WIN:
        if a.action == "remove":
            r = run(["schtasks", "/Delete", "/TN", TASK, "/F"])
            print("removed" if r.returncode == 0 else (r.stderr or r.stdout).strip())
            return
        cmd_file = HERE / "tools" / "webui-autostart.cmd"
        pyw = Path(py).with_name("pythonw.exe")
        cmd_file.write_text(
            "@echo off\r\n"
            f'set "PYTHONPATH={root}"\r\nset PYTHONUTF8=1\r\ncd /d "{root}"\r\n'
            f'"{pyw if pyw.is_file() else py}" -m pvs_bug_factory.webui.server --port {PORT} >> "{log}" 2>&1\r\n',
            encoding="utf-8")
        r = run(["schtasks", "/Create", "/TN", TASK, "/SC", "ONLOGON", "/RL", "LIMITED", "/F",
                 "/TR", f'"{cmd_file}"'])
        if r.returncode != 0:
            die("could not create the scheduled task: " + (r.stderr or r.stdout).strip())
        run(["schtasks", "/Run", "/TN", TASK])
        ok(f"the web UI now starts at login (Task Scheduler: '{TASK}') → http://127.0.0.1:{PORT}")
        return
    # Linux: systemd user service
    unit_dir = Path.home() / ".config" / "systemd" / "user"
    unit = unit_dir / UNIT
    if not shutil.which("systemctl"):
        die("systemd not found — start the UI with: python3 bugfactory.py ui --no-browser")
    if a.action == "remove":
        run(["systemctl", "--user", "disable", "--now", UNIT])
        unit.unlink(missing_ok=True)
        run(["systemctl", "--user", "daemon-reload"])
        print("removed")
        return
    unit_dir.mkdir(parents=True, exist_ok=True)
    path = os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")
    unit.write_text(f"""[Unit]
Description=Bug Factory web UI

[Service]
WorkingDirectory={root}
Environment=PYTHONPATH={root}
Environment=PYTHONUTF8=1
Environment="PATH={path}"
ExecStart={py} -m pvs_bug_factory.webui.server --port {PORT}
Restart=always
RestartSec=30
StandardOutput=append:{log}
StandardError=append:{log}

[Install]
WantedBy=default.target
""", encoding="utf-8")
    run(["systemctl", "--user", "daemon-reload"])
    r = run(["systemctl", "--user", "enable", "--now", UNIT])
    if r.returncode != 0:
        die("systemctl failed: " + (r.stderr or r.stdout).strip())
    ok(f"the web UI now starts at login (systemd user service {UNIT}) → http://127.0.0.1:{PORT}")
    print("  To keep it running when you are logged out: loginctl enable-linger $USER")


# ───────────────────────────── main ─────────────────────────────

def main() -> None:
    p = argparse.ArgumentParser(prog="bugfactory", description="Bug Factory launcher (macOS, Linux, Windows)")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("setup", help="one-time onboarding (safe to re-run)")
    s.add_argument("--skip-envs", action="store_true", help="don't install the shared environment pack")
    s.add_argument("--from", dest="from_dir", help="carry your state across from an older install")
    u = sub.add_parser("ui", help="start the web UI")
    u.add_argument("--port", type=int, default=PORT)
    u.add_argument("--no-browser", action="store_true")
    sub.add_parser("doctor", help="check config, logins and environment access")
    at = sub.add_parser("autostart", help="start the web UI at login")
    at.add_argument("action", choices=["install", "remove"])
    a = p.parse_args()
    {"setup": cmd_setup, "ui": cmd_ui, "doctor": cmd_doctor, "autostart": cmd_autostart}[a.cmd](a)


if __name__ == "__main__":
    main()
