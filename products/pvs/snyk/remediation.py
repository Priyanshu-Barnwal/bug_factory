"""
Snyk remediation for a release branch: scan → fix → validate → PR → before/after report.

The web UI (Snyk view) launches one agent run per (product, release). The agent follows
SNYK_PROMPT and calls this module's CLI for every step that must be deterministic:

  python -m pvs_bug_factory.products.pvs.snyk.remediation scan    --product pvs --repo <wt> --out <dir>/before
  python -m pvs_bug_factory.products.pvs.snyk.remediation compare --product pvs --before <dir>/before --after <dir>/after --out <dir>/comparison.md
  python -m pvs_bug_factory.products.pvs.snyk.remediation ticket  --product pvs --release 7.6 [--key PVS-1] --findings <dir>/before/helper.txt
  python -m pvs_bug_factory.products.pvs.snyk.remediation testdiff --base <junit dir> --branch <junit dir>

`scan` runs `snyk test` on the Gradle build, filters it through snyk-helper (the json
branch: findings already fixed by an RxLogix fork are "handled"), and runs
`snyk container test` on every Dockerfile's base image. `compare` turns two scans into
the before/after report, attributing every remaining finding to an owner (PVS, an
RxLogix fork/library team, or upstream with no fix).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

_PKG_DIR = Path(__file__).resolve().parents[3]          # products/pvs/snyk/ → the Bug Factory folder
TOOLS_DIR = Path(__file__).resolve().parent             # BinCompat.java, cp.init.gradle
_HOME = Path.home()

RELEASE_RE = re.compile(r"^\d+(\.\d+){1,3}$")
SNYK_EPIC = os.environ.get("PVS_SNYK_EPIC", "PVS-88825")
SNYK_LABELS = ["SNYK_Run", "security", "snyk"]
SNYK_HELPER_PATH = Path(os.environ.get("SNYK_HELPER_PATH", str(_HOME / "projects" / "snyk-helper")))
SNYK_HELPER_BRANCH = os.environ.get("SNYK_HELPER_BRANCH", "json")

PRODUCTS = {
    "pvs": {
        "label": "PV Signal (pvsignal)",
        "repo": os.environ.get("PVSIGNAL_REPO", "pvsignal"),
        "path": os.environ.get("PVSIGNAL_PATH", str(_HOME / "projects" / "pvsignal")),
        "jira_project": "PVS",
        "dockerfiles": ["installer-artifacts/Dockerfile", "installer-artifacts/Dockerfile_PVCC"],
        "compile_tasks": "compileGroovy war",
        "pin_hint": ("Spring Boot BOM properties live in gradle.properties (tomcat.version, jetty.version, "
                     "logback.version, spring-framework.version, spring-security.version, jacksonVersion, ...); "
                     "explicit pins live in build.gradle `dependencyManagement { dependency / dependencySet }`."),
    },
    "pvcc-api": {
        "label": "PVCC-API (pvcc-api)",
        "repo": os.environ.get("PVCC_API_REPO", "pvcc-api"),
        "path": os.environ.get("PVCC_API_PATH", str(_HOME / "projects" / "pvcc-api")),
        "jira_project": "PVS",
        "dockerfiles": ["Dockerfile", "installer-artifacts/Dockerfile_PVCC"],
        "compile_tasks": "compileJava bootWar",
        "pin_hint": ("Spring Boot BOM overrides live in build.gradle as `ext['<property>'] = '<version>'` "
                     "(tomcat.version, jackson-bom.version, logback.version, ...); other pins go in a "
                     "dependencyManagement / constraints block in build.gradle."),
    },
}

# RxLogix libraries consumed as binaries: a finding that only arrives through one of these is
# owned by that library's team, not by the application.
_RXLOGIX_GROUP = re.compile(r"^com\.rxlogix[.:]")
_FORK_VERSION = re.compile(r"(rxlogix|[.-]rx\d*$)", re.I)


def java21_home() -> str:
    env = os.environ.get("SNYK_JAVA21_HOME")
    if env:
        return env
    cands = sorted((_HOME / ".sdkman" / "candidates" / "java").glob("21*"))
    return str(cands[-1]) if cands else os.environ.get("JAVA_HOME", "")


def _java17_or_21() -> str:
    cands = sorted((_HOME / ".sdkman" / "candidates" / "java").glob("17*")) + \
        sorted((_HOME / ".sdkman" / "candidates" / "java").glob("21*"))
    return str(cands[0]) if cands else os.environ.get("JAVA_HOME", "")


# ───────────────────────────── prechecks ─────────────────────────────
def precheck(product: str, release: str) -> list:
    """Return a list of blocking problems (empty → OK to launch)."""
    errs = []
    p = PRODUCTS.get(product)
    if not p:
        return [f"unknown product {product!r} (expected one of {', '.join(PRODUCTS)})"]
    if not RELEASE_RE.match(release or ""):
        return [f"release must look like 7.6 or 7.1.3, got {release!r}"]
    if not Path(p["path"], ".git").exists():
        errs.append(f"no local clone of {p['repo']} at {p['path']}")
    else:
        r = subprocess.run(["git", "ls-remote", "--exit-code", "--heads", "origin", f"release_{release}"],
                           cwd=p["path"], capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            errs.append(f"origin has no branch release_{release} in {p['repo']}")
    if not shutil.which("snyk"):
        errs.append("snyk CLI not on PATH (brew install snyk-cli; snyk auth)")
    else:
        r = subprocess.run(["snyk", "whoami", "--experimental"], capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            errs.append("snyk CLI is not authenticated (run `snyk auth`)")
    if not Path(SNYK_HELPER_PATH, ".git").exists():
        errs.append(f"snyk-helper clone missing at {SNYK_HELPER_PATH}")
    if not java21_home():
        errs.append("no JDK 21 found (set SNYK_JAVA21_HOME)")
    for tool in ("gh", "git", "javac"):
        if not shutil.which(tool) and not (tool == "javac" and _java17_or_21()):
            errs.append(f"{tool} not on PATH")
    return errs


# ───────────────────────────── snyk-helper ─────────────────────────────
def _commons_io_jar() -> str:
    for base in (_HOME / ".m2" / "repository" / "commons-io" / "commons-io",
                 _HOME / ".gradle" / "caches" / "modules-2" / "files-2.1" / "commons-io" / "commons-io"):
        jars = sorted(j for j in base.rglob("commons-io-2.*.jar") if "sources" not in j.name)
        if jars:
            return str(jars[-1])
    raise RuntimeError("commons-io jar not found in ~/.m2 or the Gradle cache")


def build_helper(dest: Path) -> tuple:
    """Compile snyk-helper's SNYK_HELPER_BRANCH (fetched fresh) into dest. Returns (classpath, sha)."""
    subprocess.run(["git", "fetch", "-q", "origin", SNYK_HELPER_BRANCH], cwd=SNYK_HELPER_PATH, timeout=120)
    sha = subprocess.run(["git", "rev-parse", "--short", f"origin/{SNYK_HELPER_BRANCH}"], cwd=SNYK_HELPER_PATH,
                         capture_output=True, text=True).stdout.strip()
    src = dest / "src"
    classes = dest / "classes"
    shutil.rmtree(dest, ignore_errors=True)
    src.mkdir(parents=True)
    classes.mkdir()
    arch = subprocess.run(["git", "archive", f"origin/{SNYK_HELPER_BRANCH}", "src/main/java"],
                          cwd=SNYK_HELPER_PATH, capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(src)], input=arch.stdout, check=True)
    cio = _commons_io_jar()
    jdk = _java17_or_21()
    javac = str(Path(jdk, "bin", "javac")) if jdk else "javac"
    files = [str(f) for f in src.rglob("*.java")]
    subprocess.run([javac, "--release", "17", "-nowarn", "-encoding", "UTF-8", "-d", str(classes),
                    "-cp", cio, *files], check=True, capture_output=True)
    return f"{classes}{os.pathsep}{cio}", sha


def run_helper(snyk_json: Path, cp: str) -> str:
    jdk = _java17_or_21()
    java = str(Path(jdk, "bin", "java")) if jdk else "java"
    r = subprocess.run([java, "-Dfile.encoding=UTF-8", "-cp", cp, "com.rxlogix.snyk.Application", str(snyk_json)],
                       capture_output=True, text=True, timeout=300)
    return re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr)


def parse_helper(text: str) -> dict:
    """snyk-helper text → {'scanned', 'handled', 'unfixed': [finding...]}."""
    out = {"scanned": None, "handled": None, "unfixed": []}
    m = re.search(r"Scanned (\d+) unique finding\(s\); (\d+) already fixed", text)
    if m:
        out["scanned"], out["handled"] = int(m.group(1)), int(m.group(2))
    lib = None
    cur = None
    for line in text.splitlines():
        lm = re.match(r"^=+ (\S+)@(\S+) \(\d+ finding", line)
        if lm:
            lib = (lm.group(1), lm.group(2))
            continue
        if line.startswith("----- SCAN ISSUE"):
            cur = {"package": lib[0] if lib else "?", "version": lib[1] if lib else "?", "via": [],
                   "title": "", "severity": "", "cve": "", "fixed_in": "", "snyk_id": "", "custom_fix": ""}
            out["unfixed"].append(cur)
            continue
        if cur is None:
            continue
        fm = re.match(r"^\s+(Title|Severity|CVE|Fixed In|Snyk|Via|Custom Fix)\s*:\s*(.*)$", line)
        if not fm:
            continue
        k, v = fm.group(1), fm.group(2).strip()
        if k == "Via":
            cur["via"].append(v)
        elif k == "Snyk":
            cur["snyk_id"] = v.rsplit("/", 1)[-1]
        else:
            cur[{"Title": "title", "Severity": "severity", "CVE": "cve", "Fixed In": "fixed_in",
                 "Custom Fix": "custom_fix"}[k]] = v
    return out


# ───────────────────────────── scans ─────────────────────────────
def _from_images(repo: Path, dockerfiles: list) -> dict:
    imgs = {}
    for d in dockerfiles:
        f = repo / d
        if not f.is_file():
            continue
        for line in f.read_text(errors="replace").splitlines():
            m = re.match(r"^\s*FROM\s+(\S+)", line, re.I)
            if m:
                imgs[d] = m.group(1)
                break
    return imgs


def _container_summary(js: dict) -> dict:
    vulns = js.get("vulnerabilities", []) if isinstance(js, dict) else []
    uniq = {}
    for v in vulns:
        uniq[(v.get("id"), v.get("packageName"))] = v
    sev = {}
    fixable = 0
    for v in uniq.values():
        sev[v.get("severity", "?")] = sev.get(v.get("severity", "?"), 0) + 1
        if v.get("nearestFixedInVersion") or v.get("fixedIn"):
            fixable += 1
    return {"unique": len(uniq), "by_severity": sev, "with_fix": fixable,
            "ids": sorted(f"{k[0]}|{k[1]}" for k in uniq)}


def scan(product: str, repo: Path, out: Path, skip_container: bool = False) -> dict:
    p = PRODUCTS[product]
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    oss = out / "snyk-oss.json"
    for attempt in range(3):   # the Snyk API drops connections now and then (socket hang up / ECONNRESET)
        with open(oss, "w") as fo, open(out / "snyk-oss.err", "w") as fe:
            subprocess.run(["snyk", "test", "--file=build.gradle", "--json"], cwd=repo, stdout=fo, stderr=fe,
                           timeout=3600, env={**os.environ, "JAVA_HOME": java21_home()})
        try:
            js = json.loads(oss.read_text())
        except ValueError:
            raise RuntimeError(f"snyk test produced no JSON; see {out/'snyk-oss.err'}")
        err = js.get("error") if isinstance(js, dict) else None
        if not err:
            break
        if attempt == 2 or not re.search(r"hang up|ECONNRESET|ETIMEDOUT|timed out|502|503|504", str(err), re.I):
            raise RuntimeError(f"snyk test failed: {err}")
        import time
        time.sleep(20 * (attempt + 1))
    cp, helper_sha = build_helper(out / "helper")
    text = run_helper(oss, cp)
    (out / "helper.txt").write_text(text)
    parsed = parse_helper(text)
    paths = {}
    for proj in (js if isinstance(js, list) else [js]):
        for v in proj.get("vulnerabilities", []):
            key = f"{v.get('id')}|{v.get('packageName')}"
            paths.setdefault(key, set()).add(" > ".join(v.get("from", [])))
    containers = {}
    if not skip_container:
        for dfile, image in _from_images(repo, p["dockerfiles"]).items():
            cj = out / f"container-{re.sub(r'[^A-Za-z0-9_.-]', '_', image)}.json"
            if not cj.exists():
                with open(cj, "w") as fo:
                    subprocess.run(["snyk", "container", "test", image, "--platform=linux/amd64", "--app-vulns",
                                    "--json"], stdout=fo, stderr=subprocess.DEVNULL, timeout=1800)
            try:
                containers[dfile] = {"image": image, **_container_summary(json.loads(cj.read_text()))}
            except ValueError:
                containers[dfile] = {"image": image, "error": "container scan produced no JSON"}
    summary = {"product": product, "head": head, "when": _dt.datetime.now().isoformat(timespec="seconds"),
               "snyk_helper": f"{SNYK_HELPER_BRANCH}@{helper_sha}", "scanned": parsed["scanned"],
               "handled": parsed["handled"], "unfixed": parsed["unfixed"],
               "paths": {k: sorted(v) for k, v in paths.items()}, "containers": containers}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


# ───────────────────────────── ownership ─────────────────────────────
def owner_of(f: dict, product: str, paths: list) -> tuple:
    """(owner, can the application fix it by itself?, why)."""
    pkg, ver = f.get("package", ""), f.get("version", "")
    app = "PVS" if product == "pvs" else "PVCC-API"
    if _FORK_VERSION.search(ver):
        return ("RxLogix fork team", False,
                f"{pkg}@{ver} is an RxLogix fork; snyk-helper's CveHandled has no entry for this CVE on it, so "
                "the fork team must patch it or register the fix")
    if f.get("custom_fix"):
        return (f"{app} (move to RxLogix fork)", True, f"an RxLogix-patched build exists: {f['custom_fix']}")
    if _RXLOGIX_GROUP.match(pkg):
        return ("RxLogix library team", False, f"{pkg} is an RxLogix library")
    vias = [v.split(" > ") for v in (paths or f.get("via", [])) if " > " in v]
    if vias:
        rx_only = all(any(_RXLOGIX_GROUP.match(n.rsplit("@", 1)[0]) for n in path[1:-1]) for path in vias)
        if rx_only:
            libs = sorted({n.rsplit("@", 1)[0] for path in vias for n in path[1:-1] if _RXLOGIX_GROUP.match(n)})
            return ("RxLogix library team", False,
                    "only reaches the build through " + ", ".join(libs) + "; that library must move")
    if not f.get("fixed_in"):
        return ("Upstream (no fix released)", False, f"no fixed version of {pkg} has been published")
    return (app, True, f"pin {pkg} to {_nearest_fix(ver, f['fixed_in'])}")


def _vtuple(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:4])


def _nearest_fix(current: str, fixed_in: str) -> str:
    """The fixed version on the current major.minor line, else the lowest fixed version above current."""
    cur = _vtuple(current)
    fixes = sorted((f.strip() for f in fixed_in.split(",") if f.strip()), key=_vtuple)
    same = [f for f in fixes if _vtuple(f)[:2] == cur[:2] and _vtuple(f) > cur]
    above = [f for f in fixes if _vtuple(f) > cur]
    return (same or above or fixes or ["?"])[0]


# ───────────────────────────── compare ─────────────────────────────
_SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def _key(f: dict) -> str:
    return f"{f.get('snyk_id')}|{f.get('package')}"


def _sev_counts(items: list) -> str:
    c = {}
    for f in items:
        c[f.get("severity", "?")] = c.get(f.get("severity", "?"), 0) + 1
    return ", ".join(f"{c[s]} {s}" for s in sorted(c, key=lambda s: _SEV_ORDER.get(s, 9))) or "none"


def compare(product: str, before: dict, after: dict) -> str:
    b = {_key(f): f for f in before["unfixed"]}
    a = {_key(f): f for f in after["unfixed"]}
    fixed = [b[k] for k in b if k not in a]
    new = [a[k] for k in a if k not in b]
    remaining = [a[k] for k in a if k in b]
    label = PRODUCTS[product]["label"]
    L = [f"# Snyk before vs after — {label}", "",
         f"- **Before:** `{before['head']}`, scanned {before['when']} (snyk-helper `{before['snyk_helper']}`)",
         f"- **After:** `{after['head']}`, scanned {after['when']} (snyk-helper `{after['snyk_helper']}`)", "",
         "## Open-source dependencies (`snyk test` + snyk-helper)", "",
         "| | Before | After |", "|---|---|---|",
         f"| Unique findings reported by Snyk | {before['scanned']} | {after['scanned']} |",
         f"| Handled by RxLogix forks (CveHandled) | {before['handled']} | {after['handled']} |",
         f"| **Unfixed** | **{len(b)}** ({_sev_counts(list(b.values()))}) | **{len(a)}** ({_sev_counts(list(a.values()))}) |",
         "", f"**Fixed by this change: {len(fixed)}** · still open: {len(remaining)} · newly reported: {len(new)}", ""]

    def rows(items, with_owner):
        items = sorted(items, key=lambda f: (_SEV_ORDER.get(f.get("severity"), 9), f.get("package", "")))
        hdr = "| Severity | Package | CVE / Snyk ID | Fixed in |" + (" Owner | Why |" if with_owner else "")
        out = [hdr, "|---|---|---|---|" + ("---|---|" if with_owner else "")]
        for f in items:
            ident = f.get("cve") if f.get("cve") and f.get("cve") != "N/A" else f.get("snyk_id")
            row = f"| {f.get('severity')} | `{f.get('package')}@{f.get('version')}` | {ident} | {f.get('fixed_in') or '—'} |"
            if with_owner:
                own, _fixable, why = owner_of(f, product, after.get("paths", {}).get(_key(f)))
                row += f" {own} | {why} |"
            out.append(row)
        return out

    if fixed:
        L += ["### Fixed", "", *rows(fixed, False), ""]
    pending = remaining + new
    if pending:
        L += ["### Still unfixed after this change", "", *rows(pending, True), ""]
        ext = [f for f in pending if not owner_of(f, product, after.get("paths", {}).get(_key(f)))[1]]
        own = [f for f in pending if owner_of(f, product, after.get("paths", {}).get(_key(f)))[1]]
        L += [f"- **Not owned by {'PVS' if product == 'pvs' else 'PVCC-API'}:** {len(ext)} "
              "(RxLogix forks/libraries or upstream without a fix; listed for the owning team).",
              f"- **Fixable in this application:** {len(own)}"
              + (" — the run explains below why each was not changed." if own else "."), ""]
    if new:
        L += ["_Newly reported_ = present only in the after scan (a bumped version brought its own advisory, "
              "or Snyk published a new one between the scans).", ""]
    if before.get("containers") or after.get("containers"):
        L += ["## Docker base images (`snyk container test`)", "",
              "| Dockerfile | Before | After |", "|---|---|---|"]
        for d in sorted(set(before.get("containers", {})) | set(after.get("containers", {}))):
            def cell(c):
                if not c:
                    return "—"
                if c.get("error"):
                    return f"`{c['image']}`: {c['error']}"
                sev = c.get("by_severity", {})
                s = ", ".join(f"{sev[k]} {k}" for k in sorted(sev, key=lambda s: _SEV_ORDER.get(s, 9)))
                return f"`{c['image']}`: {c['unique']} ({s or 'none'}); {c['with_fix']} with a fix"
            L.append(f"| `{d}` | {cell(before.get('containers', {}).get(d))} | {cell(after.get('containers', {}).get(d))} |")
        L += ["", "Container OS findings are owned by the base image (Docker Official `tomcat` / Ubuntu); the "
              "application can only move to a newer tag.", ""]
    return "\n".join(L)


# ───────────────────────────── test results ─────────────────────────────
def junit_failures(d: Path) -> tuple:
    total, failed = 0, set()
    for x in Path(d).rglob("TEST-*.xml"):
        try:
            root = ET.parse(x).getroot()
        except ET.ParseError:
            continue
        for tc in root.iter("testcase"):
            total += 1
            if tc.find("failure") is not None or tc.find("error") is not None:
                failed.add(f"{tc.get('classname')}#{tc.get('name')}")
    return total, failed


def testdiff(base: Path, branch: Path) -> str:
    bt, bf = junit_failures(base)
    rt, rf = junit_failures(branch)
    reg = sorted(rf - bf)
    gone = sorted(bf - rf)
    L = [f"base: {bt} tests, {len(bf)} failed", f"branch: {rt} tests, {len(rf)} failed",
         f"regressions (fail on branch only): {len(reg)}", *[f"  {t}" for t in reg],
         f"fixed (fail on base only): {len(gone)}", *[f"  {t}" for t in gone[:50]]]
    return "\n".join(L)


# ───────────────────────────── Jira ─────────────────────────────
def _jira():
    sys.path.insert(0, str(_PKG_DIR.parent))
    from pvs_bug_factory.integrations import jira_client as j   # noqa: E402
    return j


def findings_text(product: str, release: str, summary: dict) -> str:
    L = [f"Snyk scan of {PRODUCTS[product]['repo']} release_{release} @ {summary['head']} on "
         f"{summary['when'][:10]} (snyk-helper {summary['snyk_helper']}): {len(summary['unfixed'])} unfixed "
         f"finding(s) ({_sev_counts(summary['unfixed'])}); {summary['handled']} of {summary['scanned']} "
         "handled by RxLogix forks.", ""]
    for f in sorted(summary["unfixed"], key=lambda f: (_SEV_ORDER.get(f.get("severity"), 9), f.get("package", ""))):
        ident = f.get("cve") if f.get("cve") and f.get("cve") != "N/A" else f.get("snyk_id")
        L.append(f"- [{f.get('severity')}] {f.get('package')}@{f.get('version')}: {ident} — {f.get('title')}"
                 f" (fixed in {f.get('fixed_in') or 'none'})")
    return "\n".join(L)


def ticket(product: str, release: str, key: str, summary: dict) -> str:
    """Return the ticket key to use. Existing key → comment the new findings on it.
    Blank → create a Bug under the Snyk epic (fields mirror PVS-105947)."""
    import requests
    j = _jira()
    text = findings_text(product, release, summary)
    if key:
        if not j.fetch_issue(key):
            raise RuntimeError(f"Jira ticket {key} not found")
        j.post_text(key, text)
        for lb in SNYK_LABELS:
            j.add_label(key, lb)
        return key
    p = PRODUCTS[product]
    name = "PVCC-API " if product == "pvcc-api" else ""
    fields = {
        "project": {"key": p["jira_project"]},
        "issuetype": {"name": "Bug"},
        "summary": f"{release} - {name}Snyk Vulnerability Fix: remediate dependency findings on release_{release}",
        "description": {"version": 1, "type": "doc", "content": [
            {"type": "paragraph", "content": [{"type": "text", "text": line}]}
            for line in text.splitlines() if line.strip()]},
        "parent": {"key": SNYK_EPIC},
        "labels": SNYK_LABELS,
        "fixVersions": [{"name": release}],
        "customfield_11895": [{"name": release}],
        "customfield_11899": {"value": "App"},
    }
    r = requests.post(f"{j.config.JIRA_API_V3_URL}/issue", json={"fields": fields}, auth=j._auth(),
                      headers=j._headers(), timeout=60)
    if r.status_code >= 300:
        raise RuntimeError(f"Jira create failed ({r.status_code}): {r.text[:400]}")
    return r.json()["key"]


# ───────────────────────────── agent prompt ─────────────────────────────
def build_prompt(product: str, release: str, ticket_key: str, wt: str, work: str,
                 full_suite: bool, base_wt: str) -> str:
    p = PRODUCTS[product]
    cli = f"cd {_PKG_DIR.parent} && {sys.executable} -m pvs_bug_factory.products.pvs.snyk.remediation"
    j21 = java21_home()
    ticket_rule = (f"Use the existing Jira ticket {ticket_key}: `{cli} ticket --product {product} --release {release} "
                   f"--key {ticket_key} --scan {work}/before` posts the findings on it."
                   if ticket_key else
                   f"No ticket was given: `{cli} ticket --product {product} --release {release} --scan {work}/before` "
                   f"creates a Bug under epic {SNYK_EPIC} and prints its key.")
    tests = (f"Run the FULL unit-test suite on the branch (JAVA_HOME={j21}; `./gradlew test --continue`), copy "
             f"build/test-results/test to {work}/tests-branch, then run ONLY the failing test classes on the base "
             f"worktree {base_wt} (same command with --tests filters), copy its results to {work}/tests-base, and run "
             f"`{cli} testdiff --base {work}/tests-base --branch {work}/tests-branch`. Any regression blocks the PR "
             "until fixed or proven unrelated (it fails identically on base when re-run alone)."
             if full_suite else
             f"Run the unit tests of the areas that use each changed library (grep the code), on the branch and on the "
             f"base worktree {base_wt}, and compare with `{cli} testdiff`. Say in the PR that the full suite was not run.")
    return f"""You are running the Bug Factory's SNYK REMEDIATION for {p['label']}, release {release}.
Work ONLY in the git worktree {wt} (a fresh checkout of origin/release_{release}, detached). A second detached
worktree of the untouched base is at {base_wt} for comparisons. Never modify, switch or stash the main checkout
{p['path']}. Put every scratch file under {work}. Use JAVA_HOME={j21} for Gradle.

STEP 1 — BEFORE SCAN. `{cli} scan --product {product} --repo {wt} --out {work}/before`. It runs `snyk test`,
filters it through snyk-helper (findings already fixed by RxLogix forks are "handled") and scans the Docker base
images. Read {work}/before/helper.txt and summary.json. If there are 0 unfixed findings AND no container finding
with a fix, write {work}/result.json as {{"status":"clean"}} plus a one-paragraph {work}/report.md and STOP (no
ticket, no branch, no PR).

STEP 2 — JIRA. {ticket_rule} Then `git -C {wt} switch -c bug/<KEY>-snyk-{release}` (if that branch already exists
on origin, append -r2, -r3, ...).

STEP 3 — PLAN each unfixed finding. For each one decide, with evidence:
- Which dependency path brings it in (`./gradlew dependencyInsight --configuration runtimeClasspath --dependency <name>`).
- Is it an RxLogix fork version (contains "rxlogix"/".rx")? Then the application can't fix it; it goes to the fork
  team. If helper.txt shows "Custom Fix: <version> (rxlogix)", move to that fork version instead of upstream.
- Is it only reachable through an RxLogix library or plugin (com.rxlogix:*, pv-dictionary, audit-logging) or a
  plugin that bundles/shades it? Then it belongs to that owner; do NOT patch around it.
- Otherwise pick the lowest FIXED version on the same minor line (no major/minor jumps unless that is the only
  fix; if so, explain the risk and stop for that finding rather than guessing). {p['pin_hint']}
- Move whole release trains together (all asm modules, all opentelemetry api/common/context, all tomcat modules,
  jackson core+databind via the property, netty, jaxb, parquet...). Check the target version's OWN advisories
  (security.snyk.io/package/maven/<group>%3A<artifact>) — a "fixed" version can carry a newer CVE (asm 9.11 did).
- Docker FROM tags in {', '.join(p['dockerfiles'])}: production runs the WAR in that image's Tomcat, so a
  tomcat.version bump MUST bump the FROM tag to the same Tomcat. Verify the new tag exists and its image config
  has the expected TOMCAT_VERSION (registry API: auth.docker.io token → registry-1.docker.io manifests/blobs)
  and note any JDK/OS change it brings.
Every change gets a one-line comment above it naming the CVE(s) and why that version.

STEP 4 — VALIDATE (all of it, record results in {work}/validation.md):
a) Resolved classpath diff: `./gradlew -I {TOOLS_DIR}/cp.init.gradle dumpRuntimeCp -DcpOut={work}/cp-<tag>.txt -q`
   on base and branch; list exactly which jars changed and confirm nothing else moved.
b) Binary compatibility: compile {TOOLS_DIR}/BinCompat.java against spring-core (any spring-core jar from the
   classpath) and run `java BinCompat {work}/cp-base.txt {work}/cp-branch.txt`. 0 regressions required. Run one
   negative control (swap in an older major of a changed jar) to show the check detects breaks.
c) Runtime harness: write a small Java program under {work}/smoke that exercises, on the branch classpath, the
   code path each changed library serves in this application (e.g. embedded Tomcat request + tomcat-jdbc pool,
   Jackson round trip, CXF proxy, Kryo, Kiota/OpenTelemetry). Run it on base and branch; both must pass.
d) Build: `./gradlew {p['compile_tasks']} -x generateGitProperties` (drop the -x if the task does not exist).
   Unzip -l the WAR and confirm the new jar versions are inside.
e) Tests: {tests}

STEP 5 — AFTER SCAN. `{cli} scan --product {product} --repo {wt} --out {work}/after`, then
`{cli} compare --product {product} --before {work}/before --after {work}/after --out {work}/comparison.md`.
If a fixed version introduced a new finding, fix it and repeat steps 4–5.

STEP 6 — COMMIT + PR. `git add` only the files you changed (check `git diff --cached --name-only`). Commit
message: `<KEY> : Snyk remediation on release_{release} - <short list>` with NO Co-Authored-By trailer (PVS
convention). Push with `git push origin HEAD:refs/heads/<branch>` only after checking `git rev-parse HEAD` is a
non-empty sha. Open the PR with `gh pr create --repo RxLogix/{p['repo']} --base release_{release}` and a body
that has: Description (Jira link, scan date, counts), Changes table (file | change | clears), Exposure of each
Critical/High in this application's shipped configuration, Validation (a–e with numbers), Risk and rollback,
the line "⚠️ Needs human security review before merge." and the repo's PR template checklist if
.github/PULL_REQUEST_TEMPLATE.md exists.

STEP 7 — REPORT. Write {work}/report.md: the comparison.md content, then a section "Pending findings not owned
by {'PVS' if product == 'pvs' else 'PVCC-API'}" grouped by owner (RxLogix fork team → which fork and CVE to ask
for; RxLogix library team → which library must move; upstream with no fix → watch item), then "Pending
findings this application could fix but did not" with the reason for each (or "none"). Post report.md as a PR
comment headed "<KEY> — Snyk before vs after", and post a SHORT Jira comment on <KEY>: the counts before/after
and the PR link (no tables, no internals).

Finally write {work}/result.json: {{"status":"pr","ticket":"<KEY>","branch":"<branch>","pr_url":"<url>",
"repo":"{p['repo']}","before_unfixed":N,"after_unfixed":M}}. If you stop early for any reason, write
{{"status":"stopped","reason":"..."}} and say why in report.md. Do not remove the worktrees; the harness does.
"""


# ───────────────────────────── CLI ─────────────────────────────
def _load(d: str) -> dict:
    return json.loads(Path(d, "summary.json").read_text())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="snyk_remediation")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("--product", required=True); s.add_argument("--repo", required=True)
    s.add_argument("--out", required=True); s.add_argument("--skip-container", action="store_true")
    c = sub.add_parser("compare"); c.add_argument("--product", required=True); c.add_argument("--before", required=True)
    c.add_argument("--after", required=True); c.add_argument("--out")
    t = sub.add_parser("ticket"); t.add_argument("--product", required=True); t.add_argument("--release", required=True)
    t.add_argument("--key", default=""); t.add_argument("--scan", required=True)
    d = sub.add_parser("testdiff"); d.add_argument("--base", required=True); d.add_argument("--branch", required=True)
    h = sub.add_parser("helper"); h.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "scan":
        sm = scan(a.product, Path(a.repo), Path(a.out), a.skip_container)
        print(f"head {sm['head']}: scanned {sm['scanned']}, handled {sm['handled']}, unfixed {len(sm['unfixed'])} "
              f"({_sev_counts(sm['unfixed'])}); containers: "
              + "; ".join(f"{k}={v.get('unique', v.get('error'))}" for k, v in sm["containers"].items()))
    elif a.cmd == "compare":
        md = compare(a.product, _load(a.before), _load(a.after))
        if a.out:
            Path(a.out).write_text(md)
        print(md)
    elif a.cmd == "ticket":
        print(ticket(a.product, a.release, a.key.strip(), _load(a.scan)))
    elif a.cmd == "testdiff":
        print(testdiff(Path(a.base), Path(a.branch)))
    elif a.cmd == "helper":
        with tempfile.TemporaryDirectory() as td:
            cp, sha = build_helper(Path(td))
            print(f"snyk-helper {SNYK_HELPER_BRANCH}@{sha}")
            print(run_helper(Path(a.json), cp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
