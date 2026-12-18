# Bug Factory

Autonomous, evidence-grounded bug resolution for RxLogix products. One engine, one **product pack** per
product (`products/<id>/product.yml`): **PV Signal** (pvsignal + pvs-ng, live), **PV Reports** (pvreports,
pilot), **PV Case Management** (pvintake + pvcm-ng, planned). Pick the product in the web UI's top bar.

> **Everything is driven from the web UI.** Install once with `bugfactory.py setup`, start it with
> `bugfactory.py ui` (see *Install and start* below). The folder can have any name, including
> `Engineering-Utilities/BugFactory`. The product packs live in `products/`.

The original scope, below, is the PV Signal product line
(**pvsignal** backend + **pvs-ng** frontend). You hand it tickets (JQL, a filter,
or `--issue`); it debugs and fixes them unattended and opens PRs. **A human enters
only at PR review & merge** — same operating model as AI Bug Factory (AIBF), with
the accuracy problem fixed.

## Install and start (macOS, Linux, Windows)

One launcher works on all three systems (Python 3.10+ standard library only; it creates the
`.venv` itself). On Windows use `py bugfactory.py …` or double-click / run the `.cmd` wrappers.

| Task | macOS / Linux | Windows |
|---|---|---|
| One-time setup (Claude, GitHub, Jira, repos, environment pack) | `python3 bugfactory.py setup` | `setup.cmd` |
| Web UI → http://127.0.0.1:8765 | `python3 bugfactory.py ui` | `run-ui.cmd` |
| Check config, logins, SSH access | `python3 bugfactory.py doctor` | `py bugfactory.py doctor` |
| Start the UI at login | `python3 bugfactory.py autostart install` (macOS launch agent / Linux systemd user service) | `py bugfactory.py autostart install` (Task Scheduler) |

The folder can have any name (e.g. `Engineering-Utilities/BugFactory`): the launcher links it as
`pvs_bug_factory` under `~/.bug-factory/pkgroot` itself, so the manual symlink is no longer needed.
Windows needs Git for Windows (Git Bash is what Claude Code runs commands in, and it provides
`openssl`), the OpenSSH client (built into Windows 10/11), `gh` and Claude Code. `./run-ui.sh` is a
shortcut for `bugfactory.py ui` on macOS/Linux. The Test tab's BQA tester is macOS-only.

## Why this exists (and how it differs from AIBF)

AIBF runs a fixed **15-stage pipeline**, calling `claude -p` separately at each
stage. That fragments the reasoning (the agent that writes the fix never saw how
the root cause was found) and feeds each stage a symptom-matched snippet bag — so
fixes compile and run but land in the **wrong layer** or treat a symptom.

This agent runs **one coherent Claude Code agent loop per ticket** — the same
thing that already out-debugs AIBF when you type *"fix this ticket and raise a
PR"* into the CLI — wrapped in AIBF's autonomy harness and gated so it only opens
a PR for fixes it can **prove**.

## Two debugging routes (one brain)

| Route | When | How it grounds the fix |
|-------|------|------------------------|
| **A — environment-grounded** (primary) | the ticket's env is reachable | reads the real failure: read-only Postgres/Oracle queries, SSH log tail, UI reproduction — via `~/.pvsignal/envs.yml` |
| **B — code-only** (fallback) | env unreachable / no error found / can't reproduce | the same agent debugs from code across **both** repos |

If a route can't reach the confidence bar, the ticket **degrades to an RCA-only
comment** — still no human, just a safe default instead of a wrong PR.

## Accuracy gates (deterministic, outside the prompt — a prompt instructs, it can't enforce)

1. **evidence-flag** — a real failure was observed (or degrade to RCA-only).
2. **reachability-oracle** — the cited root-cause line sits on the observed failing path (kills wrong-place fixes).
3. **re-repro / compile+test** — the failure is gone after the patch and the build is green (hard, not advisory).
4. **confidence-bar** — evidence-backed confidence ≥ threshold → auto-PR, else RCA-only.

## PVS specifics baked in

- **Split datasource:** operational/config = Postgres; report/mart = Oracle.
- **Quartz log blind spot:** job errors are invisible in prod logs — log silence ≠ no bug.
- **Cross-repo:** a symptom in pvs-ng often originates in pvsignal (server-driven config contract), or in a shared **plugin repo**. The agent branches, verifies, and raises PRs across all in-scope repos:
  - `pvsignal` / `pvs-ng` — on the `--base` you pass.
  - **plugin repos, each on its OWN base** (decoupled from `--base`), listed in `config.PLUGIN_REPOS`:
    - **`pv-dictionary`** (product dictionary — `LmProdDic*`, `ProductDictionaryController`, `searchViews`) on **`release_7.5-PVS`** (both fixVersion 7.5 and 7.6).
    - **`Rxlogix-Audit-Logging`** (audit trail — `AuditTrail` domain, `AuditLogListener`, `audit.custom.module.names`) on **`7.x-upgrade-PVR_PVS-Common`**. Consumed as a JAR, so it's **verification-exempt** (`verify_exempt`): a real `code_bug` on the failing path here earns a **draft PR** without headless test-proof (banner-marked "build & verify before merge").
  - Add another plugin repo with one entry in `PLUGIN_REPOS`; disable all with `PVS_INCLUDE_PLUGIN_REPOS=false`.
- **Dynamic base branch** (default `release_7.1.3`), always branched off `origin/<base>`.

## Layout

The engine is shared by every product; everything that belongs to one product lives in its pack,
`products/<product>/`. A feature only one product has (PV Signal's BQA tester, environments, Snyk,
PR review and finalisation) lives entirely in that pack: its code, scripts, prompts and settings.

```
bugfactory.py  setup.cmd  run-ui.cmd  run-ui.sh   install and start (macOS, Linux, Windows)
config.py      engine settings (gates, AI engine, Jira instance, knowledge base); loads the
               default product's settings from products/pvs/settings.py
main.py        one run started by the web UI

core/          engine: agent runner, routes, gates, exit schema, product loader, KB sync, platform helpers
integrations/  Jira (comments, analysis fields in the PVS team layout), GitHub PRs
webui/         operator console (server + page); PV Signal features are served from products/pvs/
tools/         maintainers: make-zip.sh, make-team-bundle.sh, bootstrap_product.py, install-launch-agent.sh

products/
  pvs/   PV Signal (default product)
    product.yml  settings.py       identity; repos, Jira project, PR routing, tester and env settings
    prompts/      system_prompt.md, ticket_chat.md, mt_checklist.md (7.6 multi-tenant)
    knowledge/    origin patterns per release, learned patterns, BQA functional KB, screen maps,
                  environment runbooks (never shared)
    skills/       diff-checker, pvs-finalise-ticket, ng-code, ng-pr-review
    functional_kb.py               slices the BQA functional KB into each run's prompt
    review.py                      Review PR and finalisation with the skills above
    environments/ envs.yml, Route A evidence (evidence.py), onboarding from IP + user + PEM
                  (discover.py), the fixer's environment brief, Environments page backend
    tester/       BQA tester integration for the Test tab (batches, hard testing, sign-in, scripts)
    snyk/         Snyk remediation (scan, compare, PR) and its Java/Gradle helpers
    tests/        golden.py — proves an engine change didn't alter PV Signal's output
  pvr/   PV Reports            product.yml, prompts/, knowledge/
  pvcm/  PV Case Management    product.yml, prompts/, knowledge/, pr_checklist.md,
                               jira_fields.py (the PVCM team's Jira field layout)
```

A product without its own `prompts/ticket_chat.md` uses PV Signal's. Skills are looked up only in
the ticket's own product. A feature a product does not have (no tester, no review skill, no
environments) is switched off for it in the UI.

## Quick start (new machine)

```
python3 bugfactory.py setup     # Windows: setup.cmd
python3 bugfactory.py ui        # Windows: run-ui.cmd   → http://127.0.0.1:8765
```
Setup creates the venv, installs dependencies, signs **you** in to Claude Code, GitHub and Jira
(your own token, validated), checks or clones the repos, installs the shared environment pack if
the bundle has one, and writes your `.env`. It contains **nobody's credentials** and is safe to re-run.

From the UI: **Run tickets** (key or JQL, Live or Preview), watch **live status**, browse
**History**, onboard **Environments** (IP + user + PEM), tune **Settings** (applied to the next
run, no restart), the **Scheduler**, **Test**, **Snyk remediation** and the **Knowledge base**.
Port: `bugfactory.py ui --port 8899`. Start at login: `bugfactory.py autostart install`.

**Prerequisites:** `claude` CLI (v2.x, logged in — the engine, no API key), `gh`
(authenticated), `git`, Python 3.10+, and local clones of both repos. Java+Gradle
for backend verification; Node + `pvs-ng/node_modules` + headless Chrome for the
optional frontend spec check.

Route A (live logs/DB/UI evidence) is optional — everything works on Route B
(code-only) without `~/.pvsignal/envs.yml`; add it later to boost accuracy.

**Post-deploy smoke check** (read-only, needs the env's `ssh` block in envs.yml): run after
every deploy to catch runtime-linkage breaks that compile and unit specs miss, e.g. a
`MissingMethodException` on a `@Transactional` service's `$tt__` method (PVS-105866).
```
python -m pvs_bug_factory.products.pvs.environments.evidence smoke --env https://pvs-devmt.eng.rxlogix.com --since 2h
python -m pvs_bug_factory.products.pvs.environments.evidence smoke --all --since 2h   # every env with ssh
```
`status` is `FAIL` if any non-noise linkage exception appeared in the window; pre-existing
lines listed in `_SMOKE_KNOWN_NOISE` are reported under `known_noise` instead.

**Scheduler health** (read-only, needs `postgres`; `ssh` adds the JVM/OOM part): can alerts
start on this env right now? Reads Quartz's own `qrtz_triggers` / `qrtz_scheduler_state`,
because log lines can't prove the executors are alive (PVS-106440).
```
python -m pvs_bug_factory.products.pvs.environments.evidence scheduler --env https://pvs-75freshsiab-bqa.dv.rxlogix.com --since 1h
```
`status`: `STALLED` (an alert-executor trigger is >10 min past its fire time, or the heartbeat
is stale, so no alert of any type or tenant starts), `PAUSED`, `DEGRADED` (firing, but
OutOfMemoryError in the log) or `OK`. Agents are told to run it for any "never ran / stuck in
Scheduled" ticket.

## Web UI (local operator console)

A standalone dashboard for driving runs without the CLI. **Standard-library only**
(no new dependencies) and **zero engine changes** — it launches runs via
`python -m pvs_bug_factory.main` and reads the transcripts/logs/KB the engine
already writes.

```
./run-ui.sh                       # → http://127.0.0.1:8765   (or: --port 8899)
```

- **Submit** a JQL or a ticket key; pick **dry-run / live** (live default, with a confirm).
- **Ticket history** — verdict / decision / confidence / tokens per ticket, from the transcripts.
- **Live status** — server-sent-events stream of the running batch's log.
- **Resume** a held/failed ticket (wraps `--resume`).
- **Auto Audit+Fix** — once a live run exits, the diff-checker audit + fix runs on every PR
  it opened (tick **skip Audit+Fix on PRs** to opt out for that run).
- **Jira label** — every ticket a live run analyses (PR or RCA-only) gets the label
  `Bug_Factory` (JQL `labels = Bug_Factory`; tickets labelled before 30-Nov-2026 carry the old label
  `PVS_BUG_FACTORY`). Tickets analysed before that are
  labelled once, in the background, the first time the UI starts: those whose RCA comment
  this install's logs record, or that carry a Bug Factory RCA comment from your Jira account
  (log: `logs/label_backfill.log`; marker: `~/.pvsignal/label_backfill.done`). Preview or
  re-run by hand: `python -m pvs_bug_factory.integrations.label_backfill --plan | --force`.
- **Ticket chat** (**Chat** on any ticket row → `#ticket/<KEY>`) — talk to an agent that already
  has the ticket's dossier: the decision and gate reasons, the RCA exit JSON, the PR diff and its
  review comments, the server errors around the reported time, the commands the pipeline ran, the
  screenshots, and the transcript path (`core/ticket_dossier.py`). Ask whether the fix is complete,
  have the code explained, paste screenshots, pull live evidence. It stays on that ticket:
  - **It debugs the way the pipeline does.** Each turn runs with the pipeline agent's shell
    (`bypassPermissions`, no MCP): pipes, Python scripts, grep/sed, git/gh reads and the
    `evidence` CLI (check, logs `--date … --context 60`, incident, pg/oracle, scheduler, smoke). It
    gets the same live-evidence instructions (`agent_runner.route_a_block`) plus the 7.6 tenant
    checklist. What it must not do is blocked by `--disallowedTools` deny rules
    (`ticket_chat.denied_tools`), which hold in bypass mode and inside compound commands:
    `git push`, `git -C`, `gh` writes and `gh api`, `rm -rf`, `sudo`.
  - **Ask mode (default) changes no code.** It runs in your checkout, with the edit tools and every
    command that moves its branch, index or files denied (checkout, reset, stash, commit, Gradle…).
  - **Act mode** (switch next to Send): the agent may edit, run the affected spec(s) and commit in
    its worktree at `~/.pvsignal/chat/<KEY>/<repo>`. The worktree starts from `origin/bug/<KEY>`, or
    from the fix-version base when the ticket has no branch yet. Edits to your checkouts and to the
    Bug Factory itself are denied, and the agent can rebuild the fix on another base there (checkout, cherry-pick, rebase).
    **Apply proposal** is a one-click Act turn for the agent's latest ```` ```proposal ````.
  - **Actions** — the agent never pushes or touches a PR itself. It ends a reply with
    ```` ```action ```` cards, which the harness runs when you click and confirm: `push`
    (fast-forward), `force_push` (replace the branch, shown in red), `open_pr`, `close_pr`
    (keeps the branch), `reopen_pr`, `retarget_pr`, `ready_pr`, `draft_pr`. Each one is limited
    to `bug/<KEY>` and the PRs whose head is that branch (`ticket_chat.run_action`). The
    worktree panel also has Push / Replace branch / Raise PR buttons.
  - **Drafts** — the agent offers ```` ```draft:jira ````, ```` ```draft:pr ```` and
    ```` ```draft:kb ```` blocks; each opens as an editable card and is posted only when you click
    (KB lessons go through `kb_writer.record_entry`, deduped like learned patterns).
  - One turn at a time per ticket, and none while a pipeline or audit run is working on it.
    History: `logs/chat_<KEY>/` (session, turns, uploads, what was published). **New chat**
    archives the session and removes the worktree.
- **Issues** (`#issues`) — report a problem that has **no Jira ticket**: title, what happens,
  environment URL, version (picks the base, 7.6 → `release_7.6`), repo, when it was seen, and
  screenshots. It gets a key `ISSUE-<n>` and opens in the same chat, which starts investigating at once
  the way the pipeline does (live evidence for the seen-at day, origin on the failing path). Ask, Act,
  actions and drafts work as for a ticket: code goes on `bug/ISSUE-<n>`. Jira drafts can't be posted
  (there is no ticket) and show **Copy text** instead. Stored in `logs/chat_ISSUE-<n>/issue.json`
  (`core/issues.py`).
- **Runs** (`#runs`, `#runs/<id>`) — every run, live or finished, with its log. The link survives a
  refresh or a new tab; **Full log** opens the whole file (`/api/log?run=<id>`), and chat/audit logs are
  shown as readable lines (tick **raw** for everything).
  - Chat writes are disabled when the UI is bound off localhost. Every POST (not only chat) from
    another origin is refused.
- **Self-heal** — retry a ticket; or, on a *pipeline* crash, diagnose and **propose a
  harness patch for review** (read-only — never auto-applied).
- **Tokens** — *consumed* is real (input+output+cache-creation summed from transcript
  usage); *left* is shown only against a **budget you set** (the CLI reuses your Claude
  Code subscription — there is no token balance to read). Cache-read (context replay) is
  shown separately, not counted as consumed.
- **Knowledge base** — learned-pattern count, month timeline, and per-ticket provenance.
  **Team knowledge base** (`core/kb_sync.py`): before every run, after every newly learned pattern,
  and on **Sync now**, each laptop syncs its KB with the `bugfactory-kb` branch of
  `RxLogix/Engineering-Utilities` (`kb/<product>/learned/<id>.md` = one pattern per file, so teammates
  never conflict; `kb/<product>/files/` = seed patterns, functional KB, screen maps). Learnings are
  pushed straight to the branch (no review). To correct or remove a pattern for everyone, edit or delete
  its file on that branch. A curated file changed on both sides keeps the team copy; yours is saved
  under `~/.pvsignal/kb-conflicts/`. Environment runbooks and backups are never shared. Needs `gh`
  signed in with push access; a failed sync never blocks a run (it uses the local KB). Turn off with
  `PVS_KB_SHARED=false` (Settings → Knowledge Base); repo/branch: `PVS_KB_SHARED_REPO`, `PVS_KB_SHARED_BRANCH`.
- **Start a run → Include tickets already processed**: tickets carrying the `Bug_Factory` label (or the
  old `PVS_BUG_FACTORY`) are skipped by default; tick this to run them again.
  Scheduler, Resume and ticket-chat runs are not filtered.
- **External dependency hand-off**: when the verdict is `external_dependency`, a second, short Jira
  comment "Summary for <owner>" follows the full analysis: 2-3 sentence summary, what the owning team
  must check, key evidence (`external_handoff` in the exit JSON; falls back to the root-cause chain).
  Setting: `PVS_JIRA_EXTERNAL_SUMMARY`.
- **Environments** — add/edit a Route-A env (web URLs, SSH, Postgres, Oracle sources; plaintext or
  Secrets-Manager auth) with a **Test connection** button (SSH + `SELECT 1` on PG/Oracle). Passwords
  are write-only (masked on read) and stored `chmod 600` in `~/.pvsignal/envs.yml`.
  **Onboard with Claude**: give only the host IP(s), the SSH user and the PEM key (path, or upload →
  stored `chmod 600` in `~/.pvsignal/keys/`). A fixed read-only script reads the host (containers,
  `config.groovy` with every secret-looking key masked *on the host*, build, log folder type) and the
  Oracle TCPS certificates (saved to `~/.pvsignal/certs/`, reused when identical). Hosts, DSNs, users and
  Secrets-Manager IDs come from the parsed config; Claude (`PVS_ENV_DISCOVER_MODEL`, default sonnet, no
  tools, masked facts only) sets name/type/MT/SIAB/URLs and writes review notes. The proposal prefills
  the form for review; passwords are never filled in (`{cipher}` values are flagged). Code:
  `products/pvs/environments/discover.py`.

Runtime state lives in `webui/webui_state.db` (gitignored). The `--product` selector in
the launch form is wired for when the multi-product selector lands (see below).

## Retargeting to another product (multi-product profiles)

The engine (agent loop, gates, KB-learning, Jira/GitHub/git integration) is
**product-agnostic**. What's PVS-specific is a *profile*: a product-context system
prompt + a seed knowledge base + a little config. Other RxLogix products (PVR, PV
Intake, …) reuse the same pipeline by swapping the profile — you don't touch the engine.

**Add a profile from repo access** — `tools/bootstrap_product.py` reads the target repo(s)
and writes `products/<name>/`. It is **standalone and write-only**: it imports nothing
from the engine and modifies no existing file, so running it has **zero effect on the
PVS pipeline**.

```
cd ~/projects
python3 pvs_bug_factory/tools/bootstrap_product.py \
    --name pvr --repo ~/projects/pvreports --jira-project PVR
```

| Flag | Purpose |
|------|---------|
| `--repo <path>` (repeatable) | repo(s) — e.g. a backend then a frontend: `--repo api --repo ui` |
| `--jira-project <KEY>` | the product's Jira project key |
| `--dry-run` | preview what it would write — creates nothing |
| `--deep` | one headless `claude` pass to mine the repo for richer context + seed KB |
| `--out <dir>` | write somewhere other than `products/<name>/` |

It produces `products/<name>/`: `system_prompt.md` (generated product-context **+** the
reused agnostic doctrine, incl. the **exact exit contract** the harness parses),
`product_context.md`, `origin_patterns.md` (seed KB the agent grows), `profile.yml`
(detected repos + build/test + Jira project), and a `README.md` review checklist.

**Before a live run:** clear the `TODO(reviewer)` items in `product_context.md` (real
test flags, known pre-existing test breakages, the product's external-dependency
boundaries).

**To run a profile**, pick the product in the web UI's top bar (or set a default product in
Settings) and start the run as usual.
Route B (code-only) works with just the profile above; Route A (env grounding) also
needs a `~/.pvsignal/envs.yml` entry for that product's DB/logs. Verify the selector
with a before/after PVS dry-run (identical verdict/decision proves PVS is unaffected).

## Share with the team (shared envs, personal identities)

```
./tools/make-team-bundle.sh   # owner: ../pvs_bug_factory_team.zip (+ prints/asks a passphrase)
```
Bundles the code **plus** your `~/.pvsignal/envs.yml`, the SSH keys and Oracle TLS certs it
references, and the non-personal `.env` settings (base branch, filter, gates). The env pack is
AES-256 encrypted (`team/envpack.enc`) — send the passphrase by a **separate** channel.
Jira token, `.env` personal values, logs and `.venv` are never included.

```
unzip pvs_bug_factory_team.zip && cd pvs_bug_factory && python3 bugfactory.py setup   # teammate (Windows: setup.cmd)
```
Setup installs deps, installs the shared envs (key paths rewritten to their `~/.pvsignal`),
then connects **their own** identities: `claude auth login`, `gh auth login` + repo write-access
check (+ optional clones), and a Jira API token validated against `/myself` and project PVS.
Re-runnable; healthy steps are skipped. Dry-run stays the default.

## Repackage for a teammate

```
./tools/make-zip.sh        # builds ../pvs_bug_factory_share.zip — excludes .env, logs, .venv, *.pem
```
Send the zip; the recipient runs `python3 bugfactory.py setup` (Windows: `setup.cmd`), then `bugfactory.py ui`.

## Snyk remediation (web UI → Snyk remediation)

Pick the application (PV Signal or PVCC-API), a release version (`7.6`, `7.1.3`, …) and optionally a Jira ticket. One agent run then does the following in throwaway worktrees of `origin/release_<version>`:

1. **Scan.** `snyk test`, filtered through snyk-helper (`json` branch: findings already fixed by RxLogix forks count as handled), plus `snyk container test` on each Dockerfile's base image.
2. **Ticket.** Posts the findings on the given ticket, or creates a Bug under PVS-88825.
3. **Fix.** Fixes what the application owns: patch-line pins, whole release trains together, RxLogix forks where one exists, and Docker `FROM` tags kept in step with `tomcat.version`.
4. **Validate.**
   - classpath diff;
   - ASM binary-compatibility scan (`products/pvs/snyk/BinCompat.java`), with a negative control;
   - runtime harness;
   - WAR build;
   - unit tests compared with base (full suite optional).
5. **Re-scan and PR.** Re-scans, opens the PR, and posts the **before vs after** report. The report lists every pending finding with its owner: the application, the RxLogix fork team, an RxLogix library team, or upstream with no fix.
6. **Audit+Fix.** Runs Audit+Fix (diff-checker) on the PR.

The method lives in `products/pvs/snyk/remediation.py`. Its CLI (`scan`, `compare`, `ticket`, `testdiff`, `helper`) can also be used by hand. Reports are saved under `logs/snyk/<run>/`.
