"""One Test-tab batch, as its own process (python -m pvs_bug_factory.products.pvs.tester.batch <run id>):
prepare → run the BQA tester → put back config changes → post the 'working as expected' evidence.
Its stdout is the run's log in the web UI. Settings come from logs/tests/<run id>/meta.json (written by the UI).
"""
from __future__ import annotations

import os
import subprocess
import sys
import time

from pvs_bug_factory import config
from pvs_bug_factory.products.pvs.tester import retest


def say(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def main(rid: int) -> int:
    meta = retest.batch_meta(rid)
    if not meta:
        say(f"no settings for batch {rid}")
        return 2
    work = retest.TESTS_DIR / str(rid)
    prob = retest.tester_problem()
    if prob:
        say("cannot start: " + prob)
        return 2
    info = retest.resolve_env(meta["env_input"])
    meta.update(env_name=info["name"], url=info["url"], manual=info["manual"],
                host=(info["url"].split("/")[2] if "://" in info["url"] else ""))
    say(f"environment {info['name']} → {info['url']}" + ("  (typed URL)" if info["manual"] else ""))
    if meta.get("hard") and not (info.get("env") or {}).get("ssh"):
        say("hard testing: this environment has no ssh access in envs.yml, so restarts are not possible "
            "(console and config changes still are, if a console key is saved)")

    chk = retest.signin_check(info["url"])
    if not chk.get("signed_in"):
        say("NOT SIGNED IN: " + (f"{info['url']} opened the login page ({chk.get('landed')})" if chk.get("landed")
                                 else f"could not reach the tester's Chrome ({chk.get('error')})")
            + ". Press Sign in on the Test tab, sign in in the tester's Chrome, then press Test again. Nothing was run.")
        meta["error"] = "not signed in"
        retest.save_meta(rid, meta)
        return 1
    say(f"signed in to {info['url']} in the tester's Chrome")

    keys = retest.keys_from_input(meta["input"])
    if not keys:
        say("no tickets match the input")
        return 1
    meta["keys"] = keys
    retest.save_meta(rid, meta)
    say(f"{len(keys)} ticket(s): {', '.join(keys)}")

    dep = retest.deployed_commit(info)
    meta["deployed"] = dep
    say("deployed build: " + (f"pvsignal {dep['sha'][:10]} ({dep.get('branch') or '?'}, {dep.get('built') or '?'})"
                              if dep.get("sha") else f"unknown ({dep.get('error')})"))
    fx = retest.fix_on_env(keys, dep)
    meta["fix_on_env"] = fx
    not_dep = [k for k, v in fx.items() if v["state"] == "not_deployed"]
    for k in keys:
        say(f"  {k}: fix {fx[k]['state']} — {fx[k]['detail']}")
    run_keys = [k for k in keys if k not in not_dep or meta.get("include_not_deployed")]
    if not_dep and not meta.get("include_not_deployed"):
        say(f"not tested, the fix is not on this build yet: {', '.join(not_dep)}")

    try:
        tri = retest.triage(run_keys, work) if run_keys else {"buckets": {}, "needs_plan": [], "not_testable": [], "missing": []}
    except Exception as e:  # noqa: BLE001
        say(f"triage failed: {e}")
        retest.save_meta(rid, meta)
        return 1
    meta["triage"] = tri
    if tri["needs_plan"]:
        say("needs a test plan first (no clear STR / Expected Result; tester draft not approved): "
            + ", ".join(tri["needs_plan"]))
    if tri["not_testable"]:
        say("not testable from the ticket (no STR, RCA or reproduction): " + ", ".join(tri["not_testable"]))
    if tri["missing"]:
        say("not found by the tester's Jira read: " + ", ".join(tri["missing"]))
    runnable = [k for k in run_keys if k not in tri["needs_plan"] + tri["not_testable"] + tri["missing"]]
    meta["runnable"] = runnable
    hints = retest.write_hints(work, keys, info, dep, bool(meta.get("hard")))
    tenv = retest.tester_env(info)
    meta["tester_env"] = tenv
    meta["started"] = time.time()
    retest.save_meta(rid, meta)
    if not runnable:
        say("nothing to run")
        return 0

    keys_file = work / "keys.txt"
    keys_file.write_text("\n".join(runnable) + "\n", encoding="utf-8")
    t = retest.tester()
    env = dict(os.environ, BQA_HINTS_DIR=str(hints), BF_TEST_RUN=str(rid), PYTHONUTF8="1")
    if meta.get("hard"):
        env["BQA_EXTRA_ALLOWED"] = f"Bash({retest.HARDTEST_SH}:*)"
    cmd = [str(t / ".venv" / "bin" / "python"), "-u", "run_bulk_mac.py", "run", "--env", tenv,
           "--keys-file", str(keys_file), "--retry-incomplete", "--model", meta.get("model") or config.TEST_MODEL]
    if meta.get("max_usd") or config.TEST_MAX_USD_PER_BUG:
        cmd += ["--max-usd-per-bug", str(meta.get("max_usd") or config.TEST_MAX_USD_PER_BUG)]
    say("tester: " + " ".join(cmd[2:]) + ("   [hard testing ON]" if meta.get("hard") else "   [UI only]"))
    rc = subprocess.call(cmd, cwd=t, env=env)
    say(f"tester finished (exit {rc})")

    if meta.get("hard"):
        from pvs_bug_factory.products.pvs.tester import hardtest
        left = [c for c in hardtest._load_changes(rid) if not c.get("restored")]
        if left:
            say(f"putting back {len(left)} configuration change(s) the sessions left")
            for d in hardtest.restore(rid, meta):
                say(f"  {d['key']} (tenant {d['tenant']}) → {d['restored_to']!r}: {'ok' if d['ok'] else 'FAILED, fix by hand'}")
            say("login page after restore: " + str(hardtest._health(meta)))

    posted = []
    for k in runnable:
        r = retest.result(k, meta["started"])
        say(f"  {k}: {r['verdict']}{(' / ' + r['reason']) if r.get('reason') else ''} — {(r.get('summary') or '')[:200]}")
        if config.TEST_AUTO_POST_VERIFIED and r["verdict"] == "VERIFIED" and not r.get("posted"):
            p = retest.post(k, r["run_dir"], "Developer's standing setting in the Bug Factory Test tab: post "
                                              "'working as expected' results automatically", retest.build_label(meta))
            say(f"    evidence posted to Jira (comment {p.get('comment_id')})" if p.get("ok")
                else f"    could not post: {p.get('error')}")
            if p.get("ok"):
                posted.append(k)
    meta["finished"] = time.time()
    meta["auto_posted"] = posted
    retest.save_meta(rid, meta)
    say("done. 'Not working as expected' results wait for you on the Test tab (Post / Fix + PR).")
    return 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1])))
