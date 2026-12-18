---
name: diff-checker
description: Deep hunk-by-hunk audit of one or more GitHub PRs in RxLogix/pvsignal. Posts a "Diff Checker" comment per PR and consolidates verdicts into review.md. Invoke as /diff-checker <PR numbers or URLs>.
---

# Diff Checker

Produce a deep, hunk-by-hunk audit on one or more GitHub PRs. For each PR, post a "Diff Checker" comment on the PR itself; consolidate verdicts into `review.md` at the repo root.

Reference format: PR [#19572](https://github.com/RxLogix/pvsignal/pull/19572) (PVS-99368). Match its structure.

## Inputs

User invokes with one or more PR numbers or URLs (e.g., `/diff-checker 19590 19585` or full URLs). If the user does not specify a reference PR for the format, use #19572 by default. The default repo is `RxLogix/pvsignal`; honor `owner/repo` if the user passes URLs from elsewhere.

## Workflow

For each PR, run steps 1–4 in parallel where possible.

### 1. Fetch PR state

Use `gh` against the `RxLogix/pvsignal` repo (or whatever the URL indicates):

```sh
gh pr view <N> --repo RxLogix/pvsignal --json title,body,author,baseRefName,headRefName,state,files,commits
gh pr diff <N> --repo RxLogix/pvsignal
gh api repos/RxLogix/pvsignal/issues/<N>/comments --jq '.[] | {user: .user.login, body: .body}'
```

If unfamiliar with the Diff Checker format, fetch the reference once:

```sh
gh api repos/RxLogix/pvsignal/issues/19572/comments --jq '.[] | select(.user.login=="RxL-Gaurav-Sharma") | .body'
```

### 2. Investigate the code (read-only)

Do not skim. For each changed file/hunk:

- **Caller graph.** Grep the repo for every caller of every modified symbol. Confirm none are broken by signature or behavior changes.
- **Related sites.** Find peer code that does the same thing — sibling builder methods, parallel branches, the function the fix mirrors. Note any inconsistency the PR leaves behind.
- **Producers vs consumers.** For data-key fixes (Jasper bindings, JSON shapes, GORM maps), find the producer and confirm the consumer reads the actual emitted key.
- **Backward compatibility.** Check historical data shapes — DB blobs, persisted JSON, audit rows. State explicitly whether legacy rows survive the change.
- **Dead code left over.** If the PR removes the sole caller of a helper, flag the orphan.
- **Test coverage.** Check whether the spec file for the changed class touches the modified method. State plainly whether the PR adds, reuses, or leaves untested.
- **Constants and config.** Verify any referenced `Constants.X.Y` actually resolves.

The checks below are **mandatory**. Each one exists because a past Diff Checker approved a PR that then broke an environment (see "Lessons from past misses" at the end). Answer each one explicitly in the hunk checklist; "not applicable" needs a reason.

- **Execution path, not just effect.** For every changed line, state *on which requests or jobs it runs*, separately from *where its result matters*. A line whose effect only matters in export but that runs on every grid load has every-grid-load blast radius: if the call itself fails, the whole screen fails. Grep upward from the changed method to the controller actions and jobs that reach it.
- **Follow the value end to end, server side included.** When a PR changes what is produced, submitted, defaulted, saved or removed (dropdown data, form defaults, DTO fields, map keys, persisted columns, request params), trace the new value through **every** consumer until it is used or rejected, not just the first one or the UI. That includes:
  - domain `constraints` and `validator:` closures (`grails-app/domain/**`), and transient flags that switch validators on (e.g. `alertLevelRuleValidator`);
  - controller save, update, copy and run actions;
  - services that read the value at execution time, and scheduled jobs.
  Name the line that accepts or rejects the new value. If a "new" value (empty, null, missing key) reaches a validator, quote the validator condition and say whether it passes.
- **Whole user action.** For any change that alters what a page shows or submits, walk the full flows the change feeds: create, edit, copy, save, save-and-run, scheduled run, and archived/adhoc variants where they exist. One row per flow: does it still succeed, and which line proves it?
- **Runtime dispatch for service signature changes.** If a PR changes the signature of a public method on a `@Transactional` / `@ReadOnly` service (class-level or method-level), check how it is dispatched at runtime, not just whether callers compile:
  - The Grails transform generates a protected `$tt__<name>` copy; calls between transactional methods of the same service go `$tt__` to `$tt__` dynamically.
  - grails-melody (`MelodyInterceptorEnhancer`) intercepts every service call with `metaClass.getMetaMethod(name, args)`. That lookup reads a `Class` argument *value* as the type, and its fallback scan can't see protected `$tt__` methods. A `Class`-typed parameter given a class value therefore throws `MissingMethodException` at runtime. `@NotTransactional` and `static` methods are safe. (PVS-105866 / #21095, fixed in #21185.)
  - Require a spec that resolves the method the way melody does: `service.metaClass.getMetaMethod('$tt__<name>', args)` with real argument values. A direct `service.method(...)` call does not exercise this path.
- **Known runtime traps.** Check the diff against these before writing the verdict:
  - Tomcat JDBC `DataSourceProxy.isWrapperFor`/`unwrap` always return false/null; walk `DelegatingDataSource.getTargetDataSource()` instead. `getPool()`/`getSize()` create the pool.
  - Grails `notify` inside a manual `afterCommit` is silently dropped (it already defers until after commit).
  - `TenantContext` is not inherited by executor/worker threads; resolve tenant data on the caller thread.
  - RLS is fail-closed: a query with no `pvs.tenant_id` returns 0 rows and no error.
  - Quartz `def concurrent = false` is a no-op; it must be `static`.
  - `collate()` chunking does not keep Postgres under its 65535 bind-variable limit.

When a PR touches a large surface, use the Explore agent with a thorough breadth so coverage doesn't get capped by your own read window.

### 3. Draft the Diff Checker comment

One markdown file per PR at `/tmp/diff_checker_<N>.md`. Structure (mirror PR #19572):

```
# <JIRA-key or short title> — Diff Checker

<one-paragraph framing: commit SHAs reviewed, base ref, file count>

## File <i> of <N> — `<path>`

### Hunk A — <short label> (line range)

```diff
<the actual diff hunk>
```

**What it is / What changed**
<2–4 sentences. Why it's structured the way it is, what the net behavioral effect is.>

**Reviewer checklist for this hunk**

| Question | Answer |
|---|---|
| <specific question> | <specific answer> |
| ... | ... |

**Spec coverage map**

| Spec | Covers |
|---|---|
| <name or "(None)"> | <which hunk(s) and what assertion strength> |

---

(repeat per hunk)

## Cross-cutting sanity checks

### 1. <theme — byte-equivalence with sibling code / scope discipline / performance / etc.>
<short paragraph>

### 2. ...

---

## Final verdict
<2–4 sentences. State whether to merge, what to gate on, what follow-ups are worth a separate PR.>
```

Rules for the body:

- **Cite file paths and line numbers** for every claim a reviewer might want to verify.
- **Phrase checklist rows as questions with concrete answers**, not "✓ verified". The format trades brevity for auditability — a future reader should be able to confirm each row by reading the named line.
- **Spec coverage `(None)` is a valid and common answer.** Say so plainly and recommend the right test layer (unit / Spock / AAF / manual QA) given the change.
- **Cross-cutting concerns** belong at the end — items that span hunks: behavioral parity with sibling code, byte-equivalence of duplicated SQL/HQL strings, AI-assisted disclosure handling, dead-code cleanup, header/UI inconsistencies left behind, latent producer/consumer asymmetries.
- **Be specific about scope limits of the audit.** If you did not run tests, say so. If you did not reproduce on a lower environment, say so.
- **Every hunk checklist must contain these rows**, answered with file:line evidence:
  - "Where does this line run?" (requests, jobs, screens; from the execution-path check)
  - "Which consumers read the value it changes, including server-side validators and save paths?" (from the end-to-end check)
  - For service signature changes: "How is this dispatched at runtime (transactional `$tt__`, melody)?"
- **QA-dependent verdicts are blocking.** If correctness depends on behaviour this audit could not verify (a flow not covered by a spec, a validator/consumer whose outcome you inferred, an environment-only path), the verdict is **"Blocked until QA evidence is attached"**, not "correct" or "minor issues". List the exact QA steps under "Required verification before merge", each naming the flow, the data setup and the expected result. "Merge after manual QA" is not allowed as a recommendation on its own: past PRs were merged minutes after such a review without the QA being done.

### 4. Draft / update `review.md`

Write `review.md` at the repo root (overwrite any prior content — it's a working artifact, not a long-lived doc). One section per PR. For each PR, include:

- Title, author, base, head, files-changed, state.
- 2–4-paragraph "Summary of the change" in plain English.
- **Verdict** in bold (correct / minor issues / significant concerns / blocked until QA evidence is attached / block).
- "Concerns to flag" as a numbered list — non-blocking items first, then blockers if any.
- "Flows checked" — one line per user flow walked in the whole-user-action check (create / edit / copy / save / run / scheduled / archived / adhoc as applicable), each with the line that proves it still works or "not verified".
- "Risk assessment" — one paragraph. Base blast radius on where the changed lines *run*, not only where their result matters.
- "Required verification before merge" — exact QA steps (flow, data setup, expected result) for everything the audit could not prove. Omit only when nothing is left unverified.
- "Recommendation" — merge / blocked until the listed verification is attached to the PR / block.
- "Suggested follow-ups (separate PR)" bullet list.

Tone: terse, specific, cite line numbers. No emojis.

`review.md` is also posted as a **second PR comment** alongside the Diff Checker — see step 6.

### 5. Add unit tests to existing spec files (conditional)

If the audit found a testable coverage gap, add unit tests to the **existing** spec file for the changed class. This step is a code change, not part of the read-only audit — write directly without asking (invocation is durable authorization), then update the Diff Checker comment to reflect the new coverage (mirroring how PR #19572 was followed up by commit `a637d8eff9`).

**When to do this:**

- The change is a code-level modification (a service method, builder, controller, DTO mapping, HQL/SQL fragment, predicate, GORM query, etc.) where the new behavior is verifiable from a unit test.
- Either (a) an existing spec file lives next to the changed class (e.g. `src/test/groovy/unit/com/rxlogix/<ClassName>Spec.groovy`) and contains assertions on the same or sibling method, **or** (b) no such spec exists but a usable neighbour spec lives in the same test layer that you can mirror to create a new file (see "When no sibling spec exists" below).
- A clear pattern exists you can mirror — setup stubs, metaClass overrides, `Holders.config` shape, `DataTableSearchRequest` builders, etc. Use the surrounding tests (existing-file case) or the neighbour spec (new-file case) as the template.
- The hunks the new tests cover are isolated enough that a string-fragment / argument-capture assertion can meaningfully detect a regression.

**When to skip and document the gap in the Diff Checker instead:**

- Change is pure i18n / `.properties` / CSS / static-asset / GSP markup. Test layer is AAF/BPT or manual QA, not unit. Note this explicitly in the cross-cutting section.
- The existing spec is structurally hostile: heavy on integration-style fixtures, no metaClass pattern, or relies on absent test data, **and** no nearby sibling spec offers a usable template either.
- Change spans many classes and would require coordinated spec changes across files.
- The branch's `:compileTestGroovy` is broken by pre-existing unrelated specs (see "Pre-existing test compile failures" in §6 below). Add the test anyway if the pattern is clean, but state in the Diff Checker that compile state was not validated by this audit.

**When no sibling spec exists for the changed class — create a new spec file:**

Previously this skill prohibited creating new spec files. That gate is lifted. If the changed class has no spec but the pattern is clean enough to mirror from a nearby file, write a new spec. Caveats:

1. **Find a neighbour to mirror.** Look in the same test-source directory for the closest peer — same package, same layer (controller / service / domain / util), similar mixin needs. For a new `<Foo>ControllerSpec`, mirror an existing `<Bar>ControllerSpec` in `src/test/groovy/com/rxlogix/`; for a new `<Foo>ServiceSpec`, mirror an existing `<Bar>ServiceSpec` in `src/test/groovy/unit/com/rxlogix/` (or wherever the sibling specs live for that layer).
2. **Match the neighbour's harness exactly:**
   - `package` declaration (mirror the neighbour's package, not the production class's).
   - `Specification` import + the appropriate Grails unit-test mixin (`@TestFor`, `implements ServiceUnitTest<X>`, `implements ControllerUnitTest<X>`, etc.). Do **not** invent a mixin shape; copy from a working sibling.
   - Standard imports for `Holders`, the production class, any domain/service the test stubs, `@ConfineMetaClassChanges`.
   - The `setup()` / `setupSpec()` block from the neighbour, trimmed to what the new tests actually need.
3. **Keep scope minimal.** Only test the methods the PR touches. Do not try to cover the whole class — that's a larger, deliberate effort that belongs in its own PR. Aim for the same 2–5 specs you'd add to an existing file.
4. **Same content rules as appending.** Positive + negative specs per new branch, JIRA-key comment header at the top of the new specs, fragment-or-clause assertions strong enough to catch realistic regressions, focused spec execution only (see rule 6 below).
5. **File placement.** Mirror the directory of the neighbour you copied from, not the production class. `src/test/groovy/com/rxlogix/util/ViewHelperSpec.groovy` already exists for utility classes; new controller specs go in `src/test/groovy/com/rxlogix/`; new service specs go in `src/test/groovy/unit/com/rxlogix/` (verify against existing specs in that layer before deciding).
6. **Higher-risk confirmation.** Creating a new file is higher-risk than appending to an existing one because package / mixin / import choices are not pre-validated by other passing tests in the same file. The "confirm before writing" gate below applies with extra emphasis — the proposal must name the neighbour spec being mirrored, the chosen mixin, and the file path.

If no usable neighbour exists in the same test layer (e.g. the layer has no specs at all), fall back to skipping and document the gap.

**How to write the tests:**

1. Read the target spec file end-to-end first. Find the closest sibling test — usually a test for the same or a neighbouring method — and copy its structural shape: `@ConfineMetaClassChanges` annotations, `Holders.metaClass.getConfig`, `User.metaClass.static.findAllByEmail`, the `DataTableSearchRequest` builder, the `executeQuery` metaClass capture, etc. Match the existing assertion style (string-fragment `hql.contains(...)`, argument capture via mock, `0 * mockedService._`, whatever the file already uses).
2. Add **positive** and **negative** specs for each new branch. If the PR adds a feature-flag or default-arg gate (e.g. `boolean isWidgetRequest = false`), write one spec proving `true` triggers the new behavior and one proving `false` does not. Symmetry catches future regressions.
3. Place the new specs at the end of the class body, separated by a comment header that names the JIRA key so they're greppable. Example from `ValidatedSignalServiceSpec.groovy:1067-1073`:
   ```groovy
   // ─────────────────────────────────────────────────────────────────────────
   // Widget closed-signal filter — PVS-99368
   // ─────────────────────────────────────────────────────────────────────────
   ```
4. For private methods, the Groovy `private` modifier is not enforced at the call site — you can invoke them directly from a spec. If the method itself runs `executeQuery` against GORM, capture the HQL via a `metaClass.static.executeQuery = { String hql -> capturedHql = hql; [0L] }` override and assert against the captured string. Return a sentinel that coerces correctly (`[0L]` so `[0] as int` becomes `0`).
5. Make assertions **strong enough to catch realistic regressions**: prefer the full clause (e.g. `hql.contains(" and NOT EXISTS ( SELECT 1 FROM vs.signalStatusHistories ssh WHERE ssh.signalStatus = 'Date Closed' )")`) over scattered substring checks. A maintainer who drops the leading `and` should fail the test.
6. Do not run the full test suite. **Do** run the focused specs before pushing: the spec class(es) you added to or created, plus the existing spec(s) for the changed class, e.g. `./gradlew test -x generateGitProperties --tests <fqcn>Spec` in a worktree at the PR head (release_7.6 builds need a JDK 21 toolchain and no `--offline`). Read pass/fail from `build/test-results/test/TEST-*.xml`; Gradle can exit 0 with failing specs on this repo. Push only if the specs you added pass. If the branch's `:compileTestGroovy` is broken by unrelated specs, say so and push only if the new specs match an existing passing pattern exactly. State the exact counts (tests / failures) in the Diff Checker.
7. If a sibling spec file has pre-existing compile errors, **do not** attempt to fix them in this skill. State them in the Diff Checker as a CI-side prerequisite the test-source-set must clear before the new specs can run.

**Write directly, no approval gate:**

Invocation of this skill is durable authorization to add or create spec files when the audit finds a testable gap that fits the criteria above. Do not pause to ask. State the plan once in the end-of-turn report so the user can see what landed:

For appending to an existing spec, mention:

> "Added <N> Spock specs to `src/test/groovy/unit/com/rxlogix/<ClassName>Spec.groovy` matching the existing `<sibling-test-name>` pattern: <one-line description of each>."

For creating a new spec file, mention:

> "Created `<full path>` mirroring `<neighbour spec path>` (package `<pkg>`, mixin `<mixin>`), with <N> initial specs: <one-line description of each>."

The "higher-risk" caveat for new-file creation still applies to *care* — pick the neighbour spec deliberately, copy the mixin/imports exactly — but does not require a separate confirmation round-trip.

**After writing — commit and push automatically:**

Invocation of this skill is durable authorization to commit and push spec changes. Stage the modified/created spec file(s), commit, and push:

```sh
git add <spec-path(s)>
git commit -m "$(cat <<'EOF'
<JIRA-KEY>: spec coverage for <short description>

<1-2 sentences naming positive + negative specs and any non-obvious harness choice (e.g. why createCriteria was metaClass'd instead of using GORM).>

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
git push
```

Use the JIRA key from the PR title/branch name. Push assumes upstream tracking already exists (it will for any branch already on a PR). No `--force`, no `--no-verify`.

After committing, update `/tmp/diff_checker_<N>.md` to reflect the new coverage — replace the affected `Spec coverage map` rows for the now-covered hunks, and cite the spec commit SHA in the Final Verdict (paralleling how PR #19572's final comment cites commit `a637d8eff9`). Then proceed to step 6.

### 6. Post the comments

Invocation of this skill is durable authorization to post **two** PR comments. Do not pause to ask. Post the Diff Checker first so the audit lands before the consolidated review:

```sh
gh pr comment <N> --repo RxLogix/pvsignal --body-file /tmp/diff_checker_<N>.md
gh pr comment <N> --repo RxLogix/pvsignal --body-file review.md
```

Return both resulting comment URLs in the end-of-turn report so the user can see what landed.

### 7. Report

End-of-turn output: one or two sentences. Each PR's verdict in one phrase, plus the two comment URLs (Diff Checker and review.md) and the spec commit SHA if specs were added. No headers, no recap of the audit body.

## Notes

- **gh checkout caveats.** If `gh pr checkout` fails with `already used by worktree at ...`, that worktree already has the branch — read files from there instead. Don't fight the worktree.
- **Working tree dirty.** If the cwd has uncommitted changes, `gh pr checkout` will switch branches and may carry them along. Stash first (`git stash -u -m "pre-review"`) and pop afterwards.
- **Don't run the full test suite as part of the audit** unless the user asks; focused specs for the changed class and any specs you add are expected (step 5, rule 6). State remaining coverage gaps in the comment.

## Lessons from past misses

Each mandatory check in step 2 comes from a regression a Diff Checker approved. Re-read these before writing a verdict.

- **#20842 (PVS-105359) → PVS-106419.** The PR stopped offering a default "Standard Rule" in the Aggregate alert business-rule dropdown when a data source had no enabled global rule. The review traced the change to every JavaScript consumer (`common_alert_utils.js`) but not to the server. `Configuration.groovy:314-324` still rejects an empty `alertLevelBusinessRules` for non-adhoc Aggregate alerts, so Save and Run failed with "Business Rules are mandatory". The review even noted that an empty rule set would be saved, but never asked whether the save would succeed. Its "merge after manual QA" covered the exact failing scenario, and the PR merged 11 minutes after the review. → *Follow the value end to end; walk the whole user action; QA-dependent verdicts block.*
- **#21095 (PVS-105866) → ICR grid stuck on "Loading…".** The PR gave `AlertService.collectAdvancedFilterFields` a `Class domainClass` parameter. The review confirmed source-level compatibility and rated the risk "export only", but the call runs on every ICR grid load, and the grails-melody + `@Transactional` dispatch failed at runtime for every call. Direct-call unit specs could not see it. → *Execution path, not just effect; runtime dispatch for service signature changes.*
- **AI-assisted PRs** (PR body contains "Generated with AI assistance" or "Bug Factory") deserve an explicit verification line in the cross-cutting checks: confirm the producer/consumer alignment by direct file reads. Note that you have done so.
- **Reference PRs change over time.** If a fresher Diff Checker comment exists on a more recent PR with the same author/style, use that as the format model instead of #19572.
