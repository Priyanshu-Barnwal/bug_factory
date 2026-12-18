# Bug Factory — release notes

## Build of 1 Dec 2026 (since the 30 Nov build)

### Updating from the previous build
The code now lives in `RxLogix/Engineering-Utilities` (folder `BugFactory/`); the folder can have any name.
```
git -C <Engineering-Utilities clone> pull          # or unzip the new team bundle
python3 bugfactory.py setup --from <your current pvs_bug_factory folder>   # Windows: py bugfactory.py setup --from …
python3 bugfactory.py ui                            # Windows: run-ui.cmd  → http://127.0.0.1:8765
```
`--from` keeps your `.env`, logs, run history and learned patterns. `requirements.txt` is unchanged.
If the macOS launch agent runs your UI, restart it (`launchctl kickstart -k gui/$(id -u)/local.pvs-bug-factory.webui`)
or run `python3 bugfactory.py autostart install` again (on macOS this needs the folder to be named
`pvs_bug_factory`; from the Engineering-Utilities clone, link it: `ln -s <clone>/BugFactory ~/projects/pvs_bug_factory`).
One-time steps are at the end of this section.

---

### 1. One Bug Factory for several products
- A **product switch** in the top bar: **PV Signal** (live), **PV Reports** (pilot, pvreports) and
  **PV Case Management** (planned until the pvintake / pvcm-ng repos are reachable). Each product has its
  own prompt, knowledge, repos, Jira project and PR settings; PV Signal behaves exactly as before.
- **Settings → Run defaults → Default product** picks the product the UI opens with.
- Features a product does not have are switched off for it with a message (Test tab, Environments,
  Snyk, Review PR and finalisation are PV Signal only today).
- The Jira label is now **`Bug_Factory`** (tickets labelled before 30 Nov keep `PVS_BUG_FACTORY`; both are
  recognised).

### 2. Run from the web UI only — on macOS, Linux and Windows
- One launcher for all three systems: `bugfactory.py setup | ui | doctor | autostart install`. On Windows:
  `setup.cmd`, `run-ui.cmd`.
- **Setup** asks which products you work on and only asks for those products' repos. It signs you in to
  Claude Code, GitHub and Jira (your own token), installs each product's skills into its repo, and unpacks
  the shared environment pack if the bundle has one.
- **Start at login:** macOS launch agent, Linux systemd user service, Windows Task Scheduler.
- Removed: `run.sh`, `run.cmd`, `setup.sh`, `onboard.sh`, `overnight_orchestrator.sh`, `replay_pr.py`
  (runs are started from the UI; `run-ui.sh` still works and forwards to the launcher).
- Windows-safe process handling: Stop run, run status, keep-awake for the Scheduler, file locks, temp
  folders and PEM permissions all have Windows and Linux versions. **Windows and Linux are not tested on a
  real machine yet** — tell us if setup or the UI misbehaves there.

### 3. Team knowledge base
- Every laptop now **shares its knowledge base** through the `bugfactory-kb` branch of Engineering-Utilities:
  before every run it pulls what the team learned, and every newly learned pattern is pushed at once (one
  file per pattern, so teammates never conflict). Seeded with the 387 PV Signal patterns, the functional KB,
  origin patterns and the 22 screen maps.
- To correct or remove a pattern for everyone, edit or delete its file on that branch.
- Knowledge Base page → **Team knowledge base**: last sync, result, **Sync now**, link to GitHub.
  Environment runbooks are never shared. Turn off in Settings → Knowledge Base.

### 4. Environments — onboard from IP, user and PEM
- **Environments → Onboard with Claude:** enter the host IP(s), SSH user and the PEM file (path or upload).
  The factory reads the host read-only (containers, `config.groovy`, build, log folder, database
  certificates), with every secret masked **on the host**; Claude reviews the masked facts. The form is
  pre-filled: URLs, multi-tenant/SIAB flags, containers, PostgreSQL, every Oracle source with its secret ID
  and TLS certificate, plus a **Check before saving** list. Passwords are never filled in.
- Editing an environment no longer drops its multi-tenant/SIAB flags, TLS certificates, shared-logs setting
  or log folder.

### 5. Scheduler (was "Nightly run")
- Renamed **Scheduler** everywhere. Its settings are driven by Jira: products, fix versions and statuses
  are multi-selects, the time window is a time range, the assignee is searchable.

### 6. Jira comments
- **External-dependency tickets** get a second, short comment, **"Summary for <owning team>"**: what is wrong,
  what that team must check, the key evidence, and "no change needed at our end". The full analysis stays in
  the first comment. Setting: *Post a short summary for the owning team on external-dependency tickets*.

### 7. Run page and Dashboard
- **Include tickets already processed** (Start a run): tickets with the `Bug_Factory` label are skipped by
  default; tick it to run them again. Scheduler, Resume and ticket-chat runs are not filtered.
- Dashboard **Recent tickets** has column headers.

### 8. Web UI redesign
- Formal product wording and the "Bug Factory" brand; a narrower, collapsible sidebar; content uses the full
  window width.
- **Settings** grouped into collapsible cards (Quality gates, AI engine, Knowledge Base, Repositories and
  analysis, Run defaults, Scheduler) with an index, search and a save bar.
- Row actions in a **More** menu; Live/Preview as a segmented control; **command palette** (⌘K / Ctrl+K).

### 9. Product-based folder layout
Everything that belongs to one product now lives in `products/<product>/`; the engine (`core/`,
`integrations/`, `webui/`) is product-neutral. See README → *Layout*.
```
products/pvs/   product.yml  settings.py  prompts/  knowledge/  skills/  functional_kb.py  review.py
                environments/  tester/  snyk/  tests/golden.py
products/pvr/   product.yml  prompts/  knowledge/
products/pvcm/  product.yml  prompts/  knowledge/  pr_checklist.md  jira_fields.py
```
Paths that moved (if you have them in notes or scripts):
- evidence tool: `python -m pvs_bug_factory.products.pvs.environments.evidence …` (was `env_tools.evidence`)
- BQA tester patch and scripts: `products/pvs/tester/` (was `tools/`)
- skills: `products/pvs/skills/` (diff-checker is PV Signal only)
- environments template: `products/pvs/environments/envs.yml.template`
- maintainer scripts: `tools/make-zip.sh`, `tools/make-team-bundle.sh`, `tools/bootstrap_product.py`

### 10. Other changes
- Default **session time limit** is 7200 s (was 1800). A value saved in Settings still wins.
- The PV Signal regression baseline is `products/pvs/tests/golden.py` (each developer records their own).

### One-time setup on your laptop
1. **GitHub access to Engineering-Utilities** with push rights (the code and the team knowledge base):
   `gh auth status`; ask for access if `gh api repos/RxLogix/Engineering-Utilities --jq .permissions.push`
   is not `true`.
2. **Test tab users:** the BQA tester patch moved — re-apply it if you set up the tester before:
   `git -C ~/projects/bqa-bug-tester-mac apply <BugFactory folder>/products/pvs/tester/bqa-tester-bug-factory.patch`
   (skip if it reports it is already applied).
3. **Windows:** install Git for Windows (Git Bash), Python 3.10+, `gh` and Claude Code; the OpenSSH client is
   built in. Then run `setup.cmd`.

---

## Team build of 30 Nov 2026 (since the 2 Nov build)

### Updating from the previous build
```
unzip pvs_bug_factory_team.zip -d ~/bf-new && cd ~/bf-new/pvs_bug_factory
./onboard.sh --from <your current pvs_bug_factory folder>   # keeps your .env, logs, chats, history, learned KB
tools/install-launch-agent.sh                                # stop the old UI first; the UI then runs at login
```
`requirements.txt` is unchanged. The new features below need a few one-time steps on your laptop; they are
listed in **One-time setup** at the end of this section.

---

### 1. Finalise is part of the pipeline (replaces the manual finalise skill)
- After a live run, every ticket it settled is **finalised automatically** with the team's
  `pvs-finalise-ticket` skill (3 at a time): validate or rebuild the fix, prove it, run the review, complete
  the PR (labels, reviewers, assignee), write the Jira RCA comment and fields. It never moves or reassigns
  the ticket. A **Finalise** button on each History row does the same on demand.
- Reports: `logs/finalise_<KEY>.md` and `.json` (path A/B/C/D, PRs, tests, blockers, next action).
- Tick **skip auto-finalise** on the Run page to get the old Audit+Fix behaviour.

### 2. Fixes are proven, not only tested
- The fixer now runs **three test runs**: its new tests with the fix; the same tests with the fix reverted
  (they must fail — a test that passes without the fix proves nothing); the existing spec of every changed
  class.
- It also reports the **impact** on callers and **sibling paths** (the same bug in another alert type,
  export vs grid, GSP vs pvs-ng), checks legacy data (db-delta for existing environments), bound SQL and
  Codacy rules. The PR description shows the impact and sibling tables.
- A fix proven in code (reverted tests fail) but not confirmed on an environment now opens as a **draft PR**
  instead of being thrown away; weak or missing proof also gives a draft.

### 3. pvs-ng PRs get the Angular review instead of diff-checker
- Any pvs-ng PR (the factory's, or one finalise opens) is reviewed with the team's **ng-pr-review** skill and
  held to **ng-code**: every finding and every open review comment that asks for a code change is fixed,
  threads are answered and resolved, a scenario list with specs and new-code coverage (target 90%) is posted
  as one "Angular review (ng-pr-review)" comment. diff-checker is not run on pvs-ng PRs.
- pvs-ng specs now run on macOS (`run-spec.sh` used a Linux Chrome path).

### 4. Test tab — retest tickets on an environment (web UI → **Test**)
- Enter a JQL or ticket keys, pick an environment (the dropdown shows each one's PV Signal URL; you can also
  type any URL), press **Sign in** once, then **Test**. It runs the BQA bug tester (one session per ticket,
  Word evidence + screenshots).
- Before testing it checks that the fix is in the environment's deployed build; tickets whose fix is not
  deployed are listed, not failed.
- **Working as expected** evidence is posted to Jira automatically (developer wording, no label, no status
  change); **Not working** waits for your **Post**. Row buttons: Evidence, Folder, Post, Retest,
  **Fix + PR** (fixes the follow-up issue from the evidence: a commit on the open PR, or a new
  `bug/<KEY>_2` PR if the original is merged), Chat.
- **Hard testing** (checkbox): the tester may also run screened Groovy Console scripts and change one
  configuration value at a time through the app's own setter (always put back). A **restart waits for your
  Approve** on the Test tab. `refresh()` on the config, SQL through the console, DB scripts and class patches
  are refused — on 21-Nov a config refresh broke SSO on 75freshsiab-bqa for every user for ~6 hours.

### 5. Nightly run — your open bugs, overnight (web UI → Run tickets → **Nightly run**)
- Between **20:00 and 08:00** the factory picks bugs **assigned to you** in Open, Ready for Design
  Development, Ready for Development, Development in Progress, Code Rejected or Review Rejected, with fix
  version **7.6** (add more, e.g. `7.6, 7.1.1.3`), one at a time, max 10 a night, and runs them live like the
  Run page (then auto-finalise). It skips bugs it worked on in the last 7 days.
- **It is ON by default.** Turn it off or change it in **Settings → Nightly run**.
- It runs only while the web UI is running and the Mac is awake: install the launch agent
  (`tools/install-launch-agent.sh`); during the window the Mac is kept awake while on power.

### 6. Jira analysis fields in the team's format
- RCA, Corrective Action, Preventive Actions, Impact Analysis, Application Design Impact, DB Impact and Impact
  on Legacy Data are written like PVS-106743 / PVS-105762: bold "Why…?" chain + **Val RCA**, CA points +
  **Val CA**, PA lines + **Val PA**, impact fields starting with the level.
- Done by nightly runs (with **Write RCA / CA / PA to the Jira fields**, on by default) and by finalise. A
  field a person already filled is never overwritten.

### 7. Other changes
- The Jira label on analysed tickets is now **`Bug_Factory`** (product-neutral; already used on PVCM and
  PVR tickets). Tickets labelled earlier keep `PVS_BUG_FACTORY`. Override with `PVS_JIRA_LABEL` in `.env`.
- Dashboard: "PR raised" counts are fixed.
- The fixer reads the BQA team's functional knowledge base (what each module is meant to do) for the ticket's
  module.
- PR defaults: labels `7.6, release_7.6`, reviewers and assignee as in the finalise skill — change with
  `PVS_PR_LABELS`, `PVS_PR_REVIEWERS`, `PVS_PR_REVIEWERS_PVSNG`, `PVS_PR_ASSIGNEE` in `.env`.

### One-time setup on your laptop
1. **Launch agent** (needed for the nightly run): stop any web UI you started, then `tools/install-launch-agent.sh`.
2. **Claude plugins** the ng-code skill calls (pvs-ng reviews):
   ```
   claude plugin install superpowers@claude-plugins-official
   claude plugin install feature-dev@claude-plugins-official
   claude plugin marketplace add wshobson/agents
   claude plugin install javascript-typescript@claude-code-workflows
   ```
   Note: `superpowers` adds a start-of-session hook to every Claude Code session on your Mac.
3. **pvs-ng 7.6 packages** (on VPN; needed for pvs-ng specs): install `release_7.6`'s `package.json` /
   `package-lock.json` into a separate folder with `npm ci` and link it as `~/projects/pvs-ng/node_modules`
   (ask Rishabh for the exact commands; the private registry is slow, use `--fetch-timeout=900000
   --maxsockets=4`). Re-run when `package.json` on `release_7.6` changes.
4. **Test tab:** get the macOS port of the BQA tester (`~/projects/bqa-bug-tester-mac`) from Rishabh, apply
   `git -C ~/projects/bqa-bug-tester-mac apply <this folder>/tools/bqa-tester-bug-factory.patch`, and for hard
   testing save the Groovy Console key (first line only) in `~/.config/pvs-bug-factory/console/console.key`
   with `chmod 600`. Your PV Signal account needs `ROLE_DEV` for the console.

---

## Team build of 2 Nov 2026 (since the 24 Oct build)

### Updating from the previous build
```
unzip pvs_bug_factory_team.zip -d ~/bf-new && cd ~/bf-new/pvs_bug_factory
./onboard.sh --from <your current pvs_bug_factory folder>   # carries over your .env, logs, chats,
                                                             # web UI history and learned KB patterns
./run-ui.sh                                                  # stop the old UI first, then start this one
```
`requirements.txt` is unchanged. Snyk remediation needs extra tools (see its section).

---

### 1. Ticket chat — talk to the agent about one ticket (web UI → History → **Chat**)
Opens a conversation that already knows everything the Bug Factory produced for that ticket:
- **What the agent already has:**
  - the decision and gate reasons, the RCA, the PR diff and its review comments;
  - the server errors around the reported time, the commands the pipeline ran;
  - the ticket's screenshots.
- **It debugs the way the pipeline does.** It pulls live evidence itself: `check`, logs for the reported day, incident, Postgres/Oracle (read-only), scheduler, smoke. It traces the request through the code and checks whether a fix is actually deployed.
- **Screenshots:** attach as many as you like (PNG/JPEG/GIF/WebP, up to 8 MB each). **Paste with ⌘V / Ctrl+V anywhere on the page**, drag and drop, or choose files.
- **Ask mode** (default) investigates and explains; it never changes code.
- **Act mode** edits, runs the affected spec and commits in its own worktree (`~/.pvsignal/chat/<KEY>/<repo>`). **Apply proposal** turns the agent's proposed change into one Act turn.
- **Actions on GitHub, each run only after you click and confirm:**
  - Push, or Replace branch (force-push);
  - Raise PR, Close PR, Reopen PR, Retarget PR;
  - mark the PR Ready for review, or back to Draft.

  Actions only ever touch `bug/<KEY>` and that branch's PRs.
- **Drafts you publish with a click:** a Jira comment, a PR comment, or a KB lesson, so future runs learn from it.
- **Guard-rails:**
  - `git push`, `gh` write commands, `gh api`, `rm -rf` and `sudo` are blocked;
  - in Ask mode your checkout's branch, index and files can't be changed;
  - in Act mode only the chat worktree can be edited.

### 2. Issues without a Jira ticket (web UI → **Issues**)
Report a problem that has no ticket:
- what you fill in: a title, what happens, the environment URL, the version, the repo, when you saw it, and screenshots (paste them straight in);
- it gets a key `ISSUE-<n>` and opens in the same chat;
- the agent **starts investigating immediately**, from the live evidence for the day you saw it;
- after that, the full chat flow works as for a ticket (Ask, Act, PR actions), with code on `bug/ISSUE-<n>`;
- Jira drafts show **Copy text** instead of posting, since there is no ticket.

### 3. Runs page — no more lost logs (web UI → **Runs**)
- **Every run is listed, live or finished:** pipeline, audit, audit+fix, self-heal, chat and Snyk runs, with status, mode, ticket, start time, last output and log size. The sidebar shows how many runs are active.
- **Each run has its own link (`#runs/<id>`).** Refresh, a new tab or a link shared with a teammate reopens the same log. Launching a run, Audit, Resume and Self-heal open that link.
- **Log panel:**
  - **Full log ↗** opens the whole file;
  - chat and audit logs are shown as readable text (tick **raw** for everything);
  - **follow** keeps the newest lines in view;
  - **Kill** stops a running run.
- **Fixes:**
  - logs no longer replay from the start when the connection drops (runs over an hour);
  - lines are no longer split while being written;
  - Kill no longer throws an error in the page.

### 4. The base branch comes from the ticket's Fix Version
- **Fix Version 7.6 gives `release_7.6`.**
  - With several fix versions, the **lowest** wins.
  - If that release branch doesn't exist, it uses the nearest parent line.
  - Without a usable fix version, it uses the configured fallback (`release_7.1.3`).
- An explicit `--base` / Base field still wins, with a warning when it disagrees.
- The PR description gets a **Base branch** section that says why that base was chosen.
- Re-running a ticket whose PR targets another base **retargets the PR**. `replay_pr.py` uses the same rule.
- In Settings, the base field is now labelled **Fallback base branch**. On Run tickets, leave Base blank to use the fix version.

### 5. A fix must clear the failure *as it was observed* (new gate + audit check)
This came from PVS-106329. The first fix was tested under a different tenant than the one that failed, so it took a second PR.
- **New pipeline rule:**
  - the agent writes a test that replays the environment's actual failing values (the tenant, its labels and config, the data);
  - it checks every step of its reasoning against the fixed code;
  - a fix that only works once someone changes configuration is treated as partial.
- **Two new exit-JSON fields:** `verification.observed_case_test` and `verification.unverified_premises`.
- **The gate opens the PR as a DRAFT** when an environment-backed fix has no observed-case test, or relies on a premise never confirmed on the environment. The flag is `PVS_REQUIRE_OBSERVED_CASE_TEST`, on by default.
- **Audit / Audit+fix now posts a third comment, "<KEY> — Observed-failure check":** COVERED, NOT COVERED or CANNOT TELL. It traces the PR's code with the logged values, and QA steps must reproduce the observed conditions. In Audit+fix, NOT COVERED is fixed like any other code finding.

### 6. Snyk remediation for a release (web UI → **Snyk remediation**)
Pick the application (PV Signal or PVCC-API) and a release, optionally with a Jira ticket. One run then does all of the following:
1. scans with `snyk test` plus snyk-helper, and checks the Docker base images;
2. posts the findings on the ticket, or creates a Bug under PVS-88825;
3. fixes what the application owns;
4. validates: classpath diff, binary-compatibility scan, runtime harness, WAR build, and unit tests compared with base;
5. re-scans, opens a PR with a **before vs after** report, and lists every pending finding by owner;
6. runs Audit+Fix on the PR.

**Needs on your machine:**
- the `snyk` CLI, logged in;
- a snyk-helper clone at `~/projects/snyk-helper` (branch `json`), or set `SNYK_HELPER_PATH`;
- a JDK, for the binary-compatibility check.

See the README section "Snyk remediation".

### 7. Pipeline accuracy (since the 24 Oct build)
- **Incident triage per failing site:**
  - server errors near the reported time are read first;
  - errors are grouped by where they originate, with IDs masked;
  - every failing site is listed;
  - the deployed build is reported, so the agent can tell when a fix is merged but not deployed (a redeploy, not new code).
- **When several screens fail,** the agent looks for one defect per screen. A PR that fixes only one of them opens as a DRAFT.
- **A comment entry with no ID is ignored** instead of failing the whole run. PVS-106454 had been wrongly downgraded to RCA-only.
- **Every analysed ticket gets the Jira label `PVS_BUG_FACTORY`,** with a one-time backfill of older tickets.
- **The KB has new lessons** from recent runs. The PVS-106329 trend lesson was corrected, so future runs don't repeat its partial fix.

### Security notes (please read)
- **The web UI has no login, and the chat can now push, force-push and close PRs.** It refuses requests from other websites, and chat is disabled unless the UI is bound to localhost (the default). Keep it on `127.0.0.1`.
- **Run logs contain Jira attachment download links with tokens in them,** from debug logging of HTTP requests. Don't share raw logs outside the team.
