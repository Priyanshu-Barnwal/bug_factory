# Proving the change against the story

Two different questions, asked in this order:

1. **Self-review** — does the code follow the rules? (`angular-rules.md`,
   `project-rules.md`)
2. **This file** — does the change actually do what the ticket asked, and does it
   survive the cases the ticket did not mention?

A change can pass every coding rule and still be wrong.

---

## Deriving the scenarios

Write the list before running anything. A list written afterwards is just a
description of what happened to pass.

### Positive, from the story

One scenario per acceptance criterion, in the user's words, not the code's.

```
1. A user with edit rights opens a case, changes the reporter country,
   and the save succeeds with a confirmation.
2. The new column appears in the listing, sorted by default descending.
```

If an acceptance criterion is too vague to turn into a scenario, that is a finding
about the ticket. Say so and ask, rather than inventing the detail.

### Negative, which the story usually omits

Work through these every time. Most are two minutes and catch real defects:

| Class | Ask |
| --- | --- |
| Empty | No rows, no results, empty string, empty array |
| Missing | Field absent from the API response; `null`; `undefined` |
| Failure | API returns 500, times out, or returns `resultCode != 1` |
| Permission | A user without the right; a read-only user |
| Boundary | Zero, one, the maximum; the longest string the field allows |
| Volume | A list with hundreds of rows; does the page still respond |
| Timing | Double-click submit; navigate away mid-save; two saves racing |
| State | Re-open the screen; switch tabs and come back; refresh mid-flow |
| i18n | A non-English locale, where a label or date format differs |

A failed load must never be presented as an empty result. "Nothing here" and "we
could not fetch it" look identical to a user and mean opposite things, and this is
one of the most common real bugs in these repos.

### Every scenario becomes a test

Each scenario on the list gets a spec, unless it genuinely cannot be one. "I ran it
by hand and it worked" is not coverage: it does not survive the next change.

Write them as the scenario reads, so the spec names stay traceable to the ticket:

```typescript
describe('CaseEntryComponent save', () => {
  it('saves a valid country change and shows the confirmation', ...);
  it('blocks the save when the country field is cleared', ...);
  it('clears the spinner and shows the error when the API returns 500', ...);
  it('sends one request when Save is double-clicked', ...);
});
```

A scenario that cannot be a spec (layout, focus order, a real modal flow) is
verified through the `run` skill and reported as such.

## Coverage target

**At least 90% on new code only.** New code means the lines this PR adds or
modifies, as they appear in the diff. It is not the whole repo, and it is not the
whole of any file you happened to open.

Three readings, only the last is the rule:

| Reading | Verdict |
| --- | --- |
| 90% across the repo | No. Unreachable, see the baselines below |
| 90% for every file the PR touches | No. Changing three lines in a 2,000-line legacy service would demand a backfill of the whole file |
| 90% of the lines the PR adds or modifies | **Yes. This is the rule** |

So a one-line fix in untested legacy code needs that one line covered, and nothing
more. A new service needs effectively all of itself covered, because all of it is
new code. That is deliberate: it is where the gap actually is.

That distinction is not a softening, it is the only version of the rule that can be
met. The measured baselines (Aug 2026) are:

| Repo | Statements | Branches |
| --- | --- | --- |
| pvs-ng | 67.1% | 53.8% |
| pvcm-ng | 62.7% | 52.4% |
| pv-admin | 26.5% | 14.6% |

Demanding 90% repo-wide would block every PR on debt the author did not create.
Demanding 90% on new code raises the average with every merge, and is the standard
most coverage gates use.

Coverage sits in the component layer, not the service layer: pvs-ng components are
83.4% against services at 15.8%. So a PR adding a **service** is exactly where the
target bites, and exactly where it matters most.

### Hitting the target

- Every branch gets a case. An `if/else` is two tests; a `switch` is one per arm
  plus the default.
- Every error path gets a case, including the `catchError` that most specs skip.
- Boundaries: zero, one, many, maximum.
- Do not chase the number with tests that assert nothing. A spec that calls a
  method and asserts `toBeTruthy()` raises coverage and catches no defect. The
  review agent flags tests that lock in current behaviour without asserting intent.

### Measuring it

Run with coverage and read the numbers for the files you touched, not the summary:

```bash
CHROME_BIN=/usr/bin/google-chrome ng test --code-coverage --watch=false \
  --browsers=ChromeHeadlessNoSandbox --include='**/the-file-you-touched.spec.ts'
```

Then open `coverage/.../index.html`, or read `coverage-final.json`, and look at the
**line-level detail for the lines in your diff**, not the per-file summary. The HTML
report colours each line; cross-check it against `git diff` and confirm every added
or modified line is green, and that each new branch has a case.

Report it in the PR description as what it is, for example:

```
New-code coverage: 94% (47 of 50 added/modified lines).
Uncovered: the retry branch at case-entry.service.ts:212-214, which needs a
backend timeout to reach.
```

If the new code lands under 90%, name the uncovered lines and why. An honest 84%
with a named reason is worth more than a padded 91%.

### What to cover where

- Logic, branching, transformation, error handling → a unit test.
- Layout, modal flow, spinner clearing, keyboard reach, focus order → the real app,
  via the `run` skill.
- Anything you cannot do either way → say so explicitly in the report.

---

## Running the suites here

`ng test` does not just work on this machine. The setup is in the
`ng-test-run-environment` memory; the short version:

**Check the private registry first.** `@rxlogix:registry` points at an internal
host and needs VPN. Off VPN, `npm ci` hangs for minutes then fails with
`ECONNRESET`:

```bash
curl -s -o /dev/null -w '%{http_code}' http://10.100.21.16:8080/repository/ui-sdk-group/
```

**Offline fallback:** install from public npm and point `@rxlogix/ui-sdk` at a
locally built dist with `file:` and `--install-links`. Copy the dist somewhere
isolated first — if npm symlinks it in place, the SDK's sibling `node_modules`
leaks a second `@angular/core` and the build dies with a dozen
`TS2451 Cannot redeclare ngDevMode` errors.

**Undeclared deps the apps need anyway:**

- pvcm-ng: `@angular/material`, `@angular/cdk`, `@ng-select/ng-select`
- pvs-ng: `@ng-bootstrap/ng-bootstrap`, `ngx-toastr`, `@ngx-translate/core`,
  `select2`, `@popperjs/core`

**Per-repo quirks:**

- pvs-ng commits no `package-lock.json`, so `npm ci` refuses. Use `npm install`.
- `--include` does not narrow type-checking. One broken spec fails the whole
  program; to skip it, add it to `exclude` in `tsconfig.spec.json` *and* pass
  `--include` for the files you do want.
- Set `CHROME_BIN=/usr/bin/google-chrome`, run `ChromeHeadless` with `--no-sandbox`.
  Large suites hit karma's 180s no-activity timeout, so run them in per-folder
  chunks and merge the `coverage-final.json` files.

Given that cost, run the specs for the files you touched rather than the whole
suite, unless the change is broad enough to warrant it.

---

## Reporting

Scenario by scenario. Three states only:

```
1. Save with valid data                     PASS   unit: case-entry.spec.ts:142
2. Save with the country field cleared      PASS   unit: case-entry.spec.ts:168
3. API returns 500 on save                  PASS   unit, asserts the toast and that
                                                   the spinner clears
4. Read-only user cannot see the button     NOT RUN  no read-only account available
5. 500-row listing stays responsive         NOT RUN  needs a seeded environment
```

Rules for the report:

- "Not run" is an acceptable outcome. "Passed" when it was not run is not.
- Never say the suite is green without having seen it go green.
- If a scenario failed and you fixed it, re-run the whole list, not just that one.
- Say which specs you ran and which you did not, so the reviewer knows the gap.
