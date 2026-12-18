# Project review rules

Repo-specific rules for the RxLogix Angular repos, layered on top of
`references/angular-rules.md`. Where the two disagree, this file wins, because it was
measured against the actual code rather than an ideal.

Everything below was counted on 2026-08-11 across pvcm-ng, pv-admin, pvs-ng and
ui-sdk. The counts matter: they say what the house convention actually is, so a
review does not demand a standard the codebase has never followed.

## 0. PRs that are never reviewed

A PR carrying **`MERGER`** or **`DO NOT MERGE`** is not reviewed at all, and its
labels are left untouched. A merger PR is a branch promotion, sprint to dev to
release, so its diff is other people's already-reviewed commits; reviewing it would
comment on work that was signed off elsewhere. This is enforced in
`config.skipLabels` before anything runs, so it costs nothing and nothing lands on
the PR. The label is matched case-insensitively, which covers both `MERGER` in
pvcm-ng and pv-admin and `Merger` in pvs-ng and ui-sdk.

---

## 1. PVCM: ui-sdk-old is frozen (Major)

pvcm-ng carries two SDKs at once:

| | What it is | Status |
|---|---|---|
| `projects/rxlogix/ui-sdk-old/**` | in-house SDK vendored into the workspace | frozen, being migrated away from |
| `@rxlogix/ui-sdk` | the published nexus package, pinned in `package.json` (7.5.0-beta8 on release_7.6) | the one to use |

pvs-ng and pv-admin are already on the nexus package and have no `ui-sdk-old`.

**Flag, as Major:**

- New components, controls, templates or services added under
  `projects/rxlogix/ui-sdk-old/**`. New work belongs in the nexus SDK, or in the
  app, not in the copy that is being retired.
- New feature code that imports from `ui-sdk-old`, or deep-imports the workspace
  library instead of the package entry point:
  ```typescript
  // flag these
  import { PvDatatable } from 'projects/rxlogix/ui-sdk/pv-datatable';
  import { TreeNodeModule } from '../../../../projects/rxlogix/ui-sdk/components/tree-node/tree-node.module';

  // expected
  import { PvDatatable } from '@rxlogix/ui-sdk';
  ```

**Do not flag:** bug fixes to existing `ui-sdk-old` code. The migration is not done,
production runs on it, and a fix landing there is correct for now. Say so in one
line if a fix is being duplicated into both SDKs, since that is worth knowing, but
do not ask anyone to migrate a file as the price of fixing it.

When new code does land in `ui-sdk-old`, the comment should ask whether it can go in
the nexus SDK instead, and name the migration. It should not block a release.

## 2. Hardcoded user-facing text (Major)

Any user-facing string written directly into a template or a component instead of
coming from the locale files gets flagged. That covers labels, buttons, headings,
placeholders, tooltips, table headers, empty-state text, toast and alert messages,
and validation messages.

The comment is one line, exactly this and nothing else:

```
GET this text from locale.
```

No explanation, no snippet, no translation-key suggestion. The author knows how the
locale files work; they just missed one. This is the single exception to the house
style's "vary the shape" rule, because the same short message every time is the
point: it is instantly recognisable and costs the author no reading.

Do not flag: strings that never reach a user. Console messages, log text, `data-id`
and `uid` values, test descriptions and fixtures, CSS class names, API field names,
route paths, enum values, and anything already inside a translation call.

Severity is Major when the string is visible in the product. It is not worth a
comment on a string in a spec file.

## 3. data-id on every interactive element (Major, always checked)

**This rule is checked on every PR that changes a template. It is not optional and
it is not subject to rule 8.**

Automation targets `data-id`. A control without one cannot be driven by a test, and
the gap is only ever found later, by QA, as a broken suite.

Flag, as Major, any element in the changed lines that a user can interact with and
that carries no `data-id`:

- `<button>`, `<a>`, `<input>`, `<select>`, `<textarea>`, checkbox, radio, toggle
- anything with a `(click)`, `(change)`, `(keydown)` or other event binding
- anything with `ngbDropdownItem`, `ngbDropdownToggle`, or a comparable directive
  that makes it a control
- any element an automated test would assert on: value cells, labels, chips, empty
  states, not only the container

RxLogix SDK components use their own `[uid]` input instead of `data-id`.

### Moved code counts as changed code

This is the exception that was being missed. If a line appears in the diff with a
`+`, it is in scope, **even when the same markup existed elsewhere in the file
before**. Hoisting a block out of an `@else`, extracting a template, reindenting a
control, or reordering markup all put those lines back under review.

Rule 8 says do not flag pre-existing debt. That applies to code the PR did not
touch. It does **not** apply to a line the author just rewrote, moved or
reindented, because the author is already editing that line and adding the
attribute costs them nothing.

```html
<!-- in the diff as +, no data-id: FLAG, even if this markup existed before -->
<button ngbDropdownToggle (click)="$event.stopPropagation()" type="button">
<li ngbDropdownItem (click)="onActionClick($event, action)">

<!-- expected -->
<button [attr.data-id]="'fuq-actions-toggle-' + rowData().id" ngbDropdownToggle ...>
<li [attr.data-id]="'fuq-action-' + action.name" ngbDropdownItem ...>
```

### The comment

One comment per file, not one per element. List the elements that need one:

```
These three need a data-id for automation: the dropdown toggle on line 3, the
li on line 8, and the action link on line 9. Prefix them per the feature, and
derive the repeated ones from the row identity.
```

Do not flag an element that already has a `data-id` or an SDK `[uid]`, and do not
ask for one on a purely presentational wrapper that no test would touch.

## 4. Unit tests for the change (Major)

Check every PR for tests. Coverage today is partial and uneven, so calibrate rather
than demanding a suite everywhere:

| Repo | spec files vs source files |
|---|---|
| pvcm-ng | 70 / 288 (24%) |
| pv-admin | 164 / 278 (59%) |
| pvs-ng | 75 / 227 (33%) |

- **The changed file already has a spec, and the spec was not touched.** Major. The
  tests next to this code were not updated for a behaviour change, so they now pass
  while describing the old behaviour. Name the spec file and the case that is
  missing, not "please add tests".
- **The PR adds a new service, component, guard, pipe or helper with no spec at
  all.** Major. New code arrives with its tests.
- **A bug fix with no test.** Major, and say what the test should assert: the exact
  case that used to break. A fix without a test is a fix that can come back.
- **An edit to a legacy file that never had a spec.** Ask once, in one sentence, and
  do not block on it. Nobody is writing a suite for a 2000-line legacy service as
  the price of a three-line change. Say it is worth adding a spec for the branch
  being touched, and move on.

Do not count a spec file that only changed imports or formatting as "tests updated".

## 5. JSDoc: correct, or updated (Minor, Major when it is now wrong)

JSDoc is sparse in these repos (19% of files in pvcm-ng, 14% in pv-admin, 6% in
pvs-ng), so do not demand a doc comment on every method. Two cases matter:

- **A doc comment that the change made wrong.** Major. This is the important one. If
  the JSDoc says what the code no longer does, it is worse than no comment, because
  the next reader trusts it. Quote the line that is now false.
- **New public surface with no JSDoc.** Minor. An exported service method, a new SDK
  component input or output, a new utility others will call. Say what the doc should
  cover: the parameters that are not obvious, and what it returns or throws.

Do not flag: missing JSDoc on private methods, on component lifecycle hooks, on
obvious getters, or anywhere in a spec file. A comment restating the method name adds
nothing, so do not ask for one.

## 6. Hold new files to the modern standard, not old ones (Major)

Adoption of modern Angular is partial, and it differs per repo:

| Signal | pvcm-ng | pv-admin | pvs-ng |
|---|---|---|---|
| files using `inject()` | 12 / 287 | 4 / 277 | 36 / 227 |
| `standalone: true` | 10 | 2 | 6 |
| `ChangeDetectionStrategy.OnPush` | 17 | 5 | 8 |
| `takeUntilDestroyed` | 3 | 1 | **31** |
| files holding a `Subscription` | 50 | 49 | 8 |

So:

- A **new** component or service gets held to the standard: `inject()`,
  `standalone: true`, `OnPush`, signals for local state, `takeUntilDestroyed`.
- An **existing** file that the PR merely touches does not. Do not ask for a
  constructor-DI-to-`inject()` conversion, an OnPush migration, or a signals
  rewrite because someone changed three lines in it. That is a refactor with a
  bigger blast radius than the change under review.
- pvs-ng is the reference for subscription handling. In pvcm-ng and pv-admin the
  manual `Subscription` pattern is still the norm, so flag a **new** unmanaged
  subscription, and leave the existing arrays alone.

## 7. Endpoint conventions are per repo (Minor)

There is no single convention, so do not import one repo's into another:

| Repo | How endpoints are built |
|---|---|
| pvcm-ng | `API.URL.*` (132 uses) |
| pv-admin | `apiUrl` (115) and `environment.endPoint` (60) |
| pvs-ng | `baseUrl` (223), some `apiUrl` (20) |

Flag a hardcoded URL string, and flag a new endpoint that ignores the convention
**of the repo it is in**. `API.URL.*` does not exist in pv-admin or pvs-ng; asking
for it there is a false positive.

## 8. Endemic debt: flag the new, ignore the old (Major or nothing)

These are everywhere, so a blanket rule would bury every review:

| Pattern | pvcm-ng | pv-admin | pvs-ng |
|---|---|---|---|
| `: any` annotations | 1922 | 3852 | 1043 |
| `console.log` | 33 | 34 | 20 |
| `.subscribe(` calls | 451 | 446 | 241 |

Only flag these when the PR **adds** them, on a changed line. A new `any` on a new
public method signature is worth a comment; the 1900 that were already there are
not this PR's problem, and listing them makes the review unreadable.

**This rule does not exempt rule 3.** A missing `data-id` on a line inside the diff
is always flagged, including markup that was only moved or reindented. On
2026-10-24 that collision cost a real finding: PR 5674 hoisted a dropdown out of an
`@else` branch, three interactive elements landed in the diff with no `data-id`,
and the review treated them as pre-existing because the markup had existed
elsewhere in the file. A line in the diff is a line under review.

## 9. ui-sdk changes reach every app (Critical or Major)

The `RxLogix/ui-sdk` repo's default branch is `release_7.5` and it is an Angular
library workspace. Anything changed there ships to pvcm-ng, pv-admin and pvs-ng
through the package.

For a PR in ui-sdk, or in `projects/rxlogix/ui-sdk-old`, the blast radius **is** the
finding. Say which consumers are affected. A changed selector, input name, default
value, or host style in an SDK component is a breaking change for every screen using
it, and deserves Critical or Major even when the diff is small. The same change made
inside one app screen would often be a Minor.

## 10. Cross-repo consistency (Minor)

The same ticket often lands in more than one repo, for example PVS-102990 in both
pvcm-ng and pvs-ng. When a PR is one half of a pair, and the diff shows the two
halves disagreeing on the fix, that is worth one comment. Do not guess at the other
PR's contents from the ticket id alone.

## 11. The unit-test run reminder (every PR that touches tests)

When the PR adds or changes any spec file, the review carries one extra comment,
always, on top of whatever else was found. Post it as a general PR comment, not
anchored to a line, with exactly this text:

```
Please run the unit tests and make sure all the scenarios pass.
```

Severity Suggestion. It is not a finding about the code, it is a standing reminder,
so it never counts as the review's headline and it is never merged into another
comment. If the PR does not touch a spec file, this comment is not added at all.

## 12. Plain English in every comment

Every posted comment is read by people across several teams, and English is not
everyone's first language. Write so the message lands on the first read:

- Short sentences. One idea each. If a sentence needs a comma to hold two clauses
  together, it is usually two sentences.
- Everyday words over technical register: "runs twice" not "is invoked twice",
  "leaves the spinner on" not "the loading state persists", "this can crash" not
  "this may result in a runtime exception".
- Name the thing that goes wrong in the product, not the abstraction. "The user sees
  an empty list" beats "the observable emits before the store hydrates".
- No architecture vocabulary unless the finding is genuinely about architecture. Not
  every comment needs "blast radius", "invariant", "idempotent", "coupling",
  "lifecycle semantics", "source of truth".
- Expand a term the first time if it must appear at all.
- No long dash, no semicolons stacking clauses. Plain punctuation.

A good test: if a developer two years into their career, reading English as a second
language, would have to read it twice, rewrite it.

---

## Severity guidance for these rules

| Situation | Severity |
|---|---|
| Change to an SDK component's public surface, breaking consumers | Critical or Major |
| Hardcoded user-facing string, not from the locale | Major |
| Interactive element in the diff with no `data-id` (or SDK `[uid]`) | Major |
| Moved or reindented markup missing `data-id` | Major, rule 8 does not exempt it |
| Existing spec not updated for a behaviour change | Major |
| New service, component or bug fix with no test | Major |
| JSDoc that the change made wrong | Major |
| Edit to a legacy file that never had a spec | ask once, do not block |
| New public surface with no JSDoc | Minor |
| The unit-test run reminder | Suggestion |
| New code added to `ui-sdk-old` | Major |
| New unmanaged subscription | Major |
| New file ignoring the modern standard | Major |
| New `any`, new `console.log`, endpoint not following the repo convention | Minor |
| Existing debt in a file the PR touches | Do not flag |
