---
name: pvr-diff-checker
description: Deep hunk-by-hunk audit of one or more GitHub PRs in RxLogix/pvreports (PVR). Posts a "Diff Checker" comment per PR and a review comment that also satisfies the PR audit's AI Review check. Invoke as /pvr-diff-checker <PR numbers or URLs>.
---

# PVR Diff Checker

Produce a deep, hunk-by-hunk audit of one or more pvreports PRs. For each PR post two
comments: the "Diff Checker" report, then the review summary (which doubles as the PR
audit's "AI Review": it carries the `# PR Review` heading and a `**Verdict:**` line).

Adapted from the PVS team's diff-checker (pvsignal). The method is the same; the
runtime traps and past misses are pvreports'.

## Inputs

One or more PR numbers or URLs. Default repo `RxLogix/pvreports`; honour `owner/repo`
from a URL.

## Workflow

### 1. Fetch PR state

```sh
gh pr view <N> --repo RxLogix/pvreports --json title,body,author,baseRefName,headRefName,state,files,commits
gh pr diff <N> --repo RxLogix/pvreports
gh api repos/RxLogix/pvreports/issues/<N>/comments --jq '.[] | {user: .user.login, body: .body}'
```

Read the code at the PR head in a worktree (never switch the main checkout):
`git -C <pvreports clone> worktree add <scratch>/pr-<N> origin/<headRefName>`.

### 2. Investigate the code (read-only)

For each changed file/hunk:

- **Caller graph.** Grep every caller of every modified symbol (services, controllers,
  GSP `g:` tags and taglibs, JS that posts to the action, Quartz jobs, REST `/api/*`).
- **Related sites.** Peer code doing the same thing: the other report types (Case
  Series, Aggregate/PBRER/PSUR, ICSR/eMDR, ROD, PVQ/quality, Template/Query/QuerySet),
  grid vs export vs scheduled delivery vs email, interactive vs Jasper output.
- **Producers vs consumers.** Jasper field bindings, JSON shapes, GORM maps, request
  params: confirm the consumer reads the key the producer actually emits.
- **Backward compatibility.** Persisted JSON (query/template JSON, report configs),
  executed copies (`ExecutedConfiguration`, `ExecutedQuery`, `ExecutedTemplate`), audit
  rows, i18n rows. Say whether legacy rows survive.
- **Dead code** left behind, **test coverage** of the changed method, **constants and
  config** keys actually resolving.

Mandatory checks (answer each explicitly in the hunk checklist; "N/A" needs a reason):

- **Execution path, not just effect.** On which requests/jobs does each changed line run?
  A line whose result matters only in export but that runs on every grid load has
  grid-load blast radius.
- **Follow the value end to end, server side included** — through domain `constraints`
  and custom validators, controller save/update/copy/run actions, the executed-copy
  (`Executed*`) creation, the report generation job, delivery (email/ROD/destinations).
  Name the line that accepts or rejects the new value.
- **Whole user action.** Create, edit, copy / Save As, save-and-run, scheduled run,
  bulk/import, the executed report view, and the API path where one exists. One row per
  flow with the line that proves it still works.
- **Runtime dispatch for service signature changes.** `@Transactional`/`@ReadOnly`
  services: the Grails transform's `$tt__` copies and interceptors resolve methods
  dynamically; a direct-call unit spec does not exercise that path.
- **Known pvreports runtime traps** — check the diff against each:
  - SQL built by string concatenation: bind parameters only, including Oracle `IN`
    lists (1000-item cap: chunk or temp table) and inserts (PVR-108040). `ORDER BY` /
    sort columns from the request must be whitelisted (PVR-108755). `LIKE` on user text
    needs an `ESCAPE` clause.
  - GORM: an entity loaded with `read()` is not dirty-checked — a later `save()` silently
    persists nothing; use `get()` for anything that is saved.
  - Lazy associations touched outside the session that loaded them (async jobs, email
    delivery, `Promises.task`) → closed-connection / `LazyInitializationException`.
  - GSP: user text inside inline `<script>` needs `encodeAsJavaScript()`; in HTML,
    `encodeAs="none"` / `raw()` on user data is stored XSS (PVR-106985, PVR-108762).
  - JS calling the server: the CSRF header in `beforeSend` must be guarded when CSRF is
    off (`if (header && token)`).
  - Shared mutable report state (e.g. a static/shared Jasper template object) leaks
    orientation/format between reports (PVR-106758).
  - i18n: message text is served from the database; changing an existing key's text in
    `.properties` does not reach existing environments (load only inserts missing keys) —
    the PR needs a reload/migration note.
  - Executed copies: copying a copy (`ExecutedQuery` of an `ExecutedQuery`) loses the
    original ids that lookups match on (PVR-106444).
  - Multi-tenant (7.6): queries and caches must stay tenant-scoped; SSO/SAML is per
    tenant (PVR-107181).
  - Tomcat `maxParameterCount` (3000): large multi-selects posted as separate params fail.
  - Tests: unconfined `metaClass` stubs leak across specs in the shared test JVM;
    Groovy 4 invokedynamic bypasses `metaClass.static` stubs for intra-class calls.

### 3. Draft the Diff Checker comment

One file per PR at `<scratch>/diff_checker_<N>.md` (never in a repo root):

```
# <PVR-key or short title> — Diff Checker

<one paragraph: commit SHAs reviewed, base ref, file count>

## File <i> of <N> — `<path>`

### Hunk A — <short label> (line range)

```diff
<the hunk>
```

**What it is / What changed**
<2–4 sentences>

**Reviewer checklist for this hunk**

| Question | Answer |
|---|---|
| Where does this line run? | <requests/jobs/screens, file:line> |
| Which consumers read the value it changes, including validators and save paths? | <file:line> |
| <specific question> | <specific answer> |

**Spec coverage map**

| Spec | Covers |
|---|---|
| <name or "(None)"> | <hunks and assertion strength> |

---

## Cross-cutting sanity checks
### 1. <theme>
...

## Final verdict
<2–4 sentences: APPROVE / APPROVE WITH FOLLOW-UPS / CHANGES REQUIRED / BLOCKED UNTIL QA EVIDENCE IS ATTACHED>
```

Rules: cite `file:line` for every claim; checklist rows are questions with concrete
answers, never "✓ verified"; "(None)" spec coverage is a valid answer — say which layer
should test it; state what you did NOT verify (tests not run, no environment).
**QA-dependent verdicts are blocking**: if correctness rests on behaviour you could not
verify, the verdict is "Blocked until QA evidence is attached", with exact QA steps
(flow, data setup, expected result).

### 4. Draft the review summary (AI Review)

`<scratch>/review_<N>.md`, in this shape (the markers satisfy the PR audit's AI Review
check; do NOT add a "Generated with Claude Code" footer — pvreports forbids it):

```
# PR Review

**Verdict:** **APPROVE** | **APPROVE WITH FOLLOW-UPS** | **REQUEST CHANGES**

## Summary of the change
## Concerns to flag          (non-blocking first, then blockers)
## Flows checked             (one line per flow, with the proving line or "not verified")
## Tests                     (specs run, exact counts, BUILD line)
## Unit Test Report          (JaCoCo class + changed-method coverage; see step 5)
## Risk assessment
## Required verification before merge   (omit only when nothing is unverified)
## Suggested follow-ups (separate PR)
```

If the diff touches authentication, authorization, crypto, PII/case-data visibility or
HTML/JS output encoding, the verdict is **REQUEST CHANGES** with a "Security review"
section and the words "needs human review" — never APPROVE.

### 5. Tests and Unit Test Report

Run only focused specs, in a worktree at the PR head, in the foreground:

```sh
./gradlew test --tests '<fqcn>' -Duser.timezone=GMT        # one --tests per spec/feature
```

- Check `build.gradle` `test { enabled = ... }` first; when false Gradle prints BUILD
  SUCCESSFUL with `:test SKIPPED` whatever the spec says.
- Read results from `build/test-results/test/TEST-<fqcn>.xml` (tests/failures/errors),
  never from a piped exit code.
- After any killed/OOM compile run `./gradlew cleanCompileGroovy cleanCompileTestGroovy`
  first. Untracked `lib/*groovy-5*` jars break the build — move them aside, never commit.
- Coverage: `build/reports/jacoco/test/jacocoTestReport.xml` (INSTRUCTION/LINE/BRANCH for
  the changed class; say that the class % is low for big classes and the changed method
  is what matters).

If the audit finds a testable gap, add specs to the existing spec of the changed class
(or a new spec mirroring a neighbour's package, mixin and imports exactly): positive +
negative case per new branch, the edge input that caused the bug, a header comment naming
the PVR key. Commit to the PR branch: message `PVR-XXXXX : <what>`, `--no-verify` not
needed, NO Co-Authored-By trailer and NO generated-with footer (pvreports convention).
Push without force. Update the coverage map and cite the SHA.

### 6. Post the comments

```sh
gh pr comment <N> --repo RxLogix/pvreports --body-file <scratch>/diff_checker_<N>.md
gh pr comment <N> --repo RxLogix/pvreports --body-file <scratch>/review_<N>.md
```

### 7. Report

One or two sentences: each PR's verdict, the two comment URLs, spec commit SHA if any.

## Lessons from past misses (pvreports)

Re-read before the verdict; each became a ticket after code that looked fine merged.

- **PVR-106907** — a gate for showing the drill-down link (`measureHasDrillDownTemplate`)
  regressed the link where it was expected → walk every screen that renders the link,
  not just the one in the ticket.
- **PVR-106758** — report orientation leaked between reports through a shared template
  object → look for shared/static state a change writes to.
- **PVR-107691** — PDF orientation had to be fixed at the report level, not per output
  → fix at the origin, check template sets vs single templates.
- **7.6 integration merge** — a merge doubled a service and an `allowedMethods` entry and
  broke compilation → for merge/port PRs, compile the merged result, don't trust the diff.
- **Test-suite breaks from metaClass leaks** (27 spec failures traced to an unconfined
  stub in one spec) → a new spec with `metaClass` changes must be confined; run its
  neighbours too.
- **AI-assisted PRs** (body says "Bug Factory" or AI assistance): verify producer/consumer
  alignment by direct file reads and say so in the cross-cutting checks.
