---
name: ng-code
description: Write or change code in the RxLogix Angular repos (pvcm-ng, pv-admin, pvs-ng, ui-sdk) to the team's standards, with the right branch, commit and PR. Use this whenever you are asked to implement a ticket, fix a bug, add a component, service, screen or test in these repos, or when the user names a JIRA id like PVCM-139801 and wants code written. Also use when asked to "vibe code", scaffold, or start work on a ticket. Do NOT use for reviewing someone else's PR (that is ng-pr-review).
---

# Writing code in the RxLogix Angular repos

The job is code that passes review the first time. The same standards that the PR
review agent applies are applied here, while the code is being written, so the
reviewer finds little and the author is not sent round a second time.

## The rules are not in this file

One checklist, read from both ends. Do not restate it, do not drift from it:

- `~/.claude/skills/ng-pr-review/references/angular-rules.md` is the authority on
  what good Angular code looks like here. Read it before writing anything
  non-trivial. A review rule that says "flag X" is a coding rule that says
  "do not write X".
- `~/.claude/skills/ng-pr-review/references/project-rules.md` holds the
  repo-specific rules and **wins wherever it disagrees**. It is the file that knows
  `ui-sdk-old` is frozen, which debt is too widespread to touch, and which endpoint
  convention each repo uses.

This skill adds only what those two do not cover: the workflow, the languages
outside Angular, and the habits that keep AI-written code honest.

**Dependency:** the `ng-pr-review` skill must be installed, because the two rule
files above live inside it. If they are missing, say so and stop rather than
writing code against remembered rules.

- `references/angular-writing.md` the writing-time short card
- `references/html-css-scss.md` markup, accessibility, styles
- `references/js-typescript.md` language-level practice
- `references/verify-before-merge.md` scenario derivation, and how to actually run
  the suites on this machine

## Use the right skill for the step

Do not do this alone when a skill already does it better. Invoke these; do not
simply read their names and carry on.

| Step | Skill | When |
| --- | --- | --- |
| Before designing anything | `superpowers:brainstorming` | Any new component, screen, service or non-obvious change. It settles intent and design before code exists. Skipping it is how you build the wrong thing well. |
| Understanding the code | `feature-dev:feature-dev` | A feature touching code you have not read. It traces execution paths and existing patterns, which is exactly what stops invented APIs. |
| Writing tests | `superpowers:test-driven-development` | Before the implementation, when the behaviour is specifiable. |
| Test patterns | `javascript-typescript:javascript-testing-patterns` | Jasmine/Karma shapes, mocking, fixtures, async testing. |
| A failing test or a bug | `superpowers:systematic-debugging` | Before proposing a fix. Do not guess at causes. |
| Seeing it actually work | `run` | Scenarios a unit test cannot cover. Drives the real app. |
| Before saying "done" | `superpowers:verification-before-completion` | Evidence before assertions, always. |

For a one-line fix with an obvious cause, brainstorming and feature-dev are
overkill; say so and move on. For anything with a design choice in it, use them.

## Workflow

### 1. Start from the ticket, not the prompt

Get the ticket before writing code. The id is in the request, or ask for it.

```
Use the Atlassian tools when they are connected, else ask the user to paste the
ticket. Never invent acceptance criteria.
```

Read it for three things: what the user-visible outcome is, which screens it
touches, and whether it is a bug, a task or a story. If the ticket is thin, say so
and ask one question rather than guessing. A wrong assumption costs more than a
question.

### 2. Branch

The convention across 295 branches in these repos is `<type>/<JIRA-ID>`, the id
alone with no description:

```
bug/PVCM-139621        a defect
task/PVCM-139396       a change that is not a defect
story/PVADMIN-50693    a user story
```

Rules:

- The type matches the ticket type. `bug` is the most common; do not default to it.
- The id keeps its project prefix and its case: `PVCM-`, `PVS-`, `PVADMIN-`.
- No description after the id. The repos do not do it, and 295 branches agree.
- Re-work on the same ticket gets a numeric suffix: `bug/PVCM-139621_2`.
- Branch from the sprint branch the ticket targets, never from a `release_*` branch
  unless the ticket says so. Confirm the base before creating.

### 3. Write the code

Follow the rules files. Beyond them, the habits that matter most for code a model
wrote:

- **Copy the pattern already in the file.** These repos are not uniform. A file
  using constructor DI and `Subscription[]` is legacy; match it for a small change
  rather than half-migrating it. New files get the modern standard.
- **Check the SDK before hand-rolling.** `@rxlogix/ui-sdk` has datatable, forms and
  controls. A hand-built table or form control is almost always wrong.
- **Never add new code to `projects/rxlogix/ui-sdk-old/`.** It is frozen. Fixes to
  existing code there are fine; new components are not.
- **Do not invent APIs.** No SDK input, service method, store selector or
  translation key that you have not seen in the codebase. Grep for it. If it does
  not exist, say so rather than writing a plausible call.
- **Strings come from the locale files.** Every user-facing label, button, tooltip,
  toast and validation message. No exceptions for "temporary" text.
- **Every interactive element gets a `data-id`**, and SDK components get `[uid]`.
  Automation depends on it, and it is the single most common review finding.
- **Write the test with the code.** Not after, not "in a follow-up". If the file
  has a spec, update it. If the change fixes a bug, the test asserts the case that
  used to break.
- **Comment to document, not to narrate.** Document a class member with a JSDoc
  (`/** … */`) block, and keep that the single place its reason lives. Delete
  comments that only restate what the code already says, and never explain the same
  thing twice — a JSDoc on a field and an inline `//` on the computed that reads it
  are one explanation too many. An inline `//` is for a non-obvious *why* at one
  line, not for labelling a member a JSDoc should own.
- **A new screen gets the screen folder layout below**, and its styles use design
  tokens (see `references/html-css-scss.md`, "Design tokens").

#### New screen: folder and file layout

Settled in review (PVADMIN-49784, DQCR Library) and followed by Application
Security (PVADMIN-50179). A new screen lives under `src/app/screens/<screen-name>/`,
kebab-case, and is split by kind of file, not by topic:

```
src/app/screens/<screen-name>/
  <screen-name>.component.ts|html|scss|spec.ts   the routed page, at the root
  components/                                    child components, one folder each
    <child>/<child>.component.ts|html|scss|spec.ts
    index.ts                                     one barrel for the whole folder
  configs/   <screen-name>.config.ts + index.ts  constants, routes, query keys, limits
  models/    <screen-name>.models.ts + index.ts  interfaces and types only
  services/  <screen-name>.service.ts + index.ts API calls and screen helpers
  styles/    _tokens.scss                        design tokens: variables only
             _<screen-name>.scss                 shared mixins, imports the tokens
  testing/   <screen-name>.fixtures.ts           spec fixtures, never shipped
```

- One `index.ts` per folder level, re-exporting every sibling (angular-rules 16.4).
  Import from the folder (`./components`, `../../configs`), not from the file.
- Create only the folders the screen needs. No empty folders and no `styles/` for
  one rule.
- Child stylesheets import the shared partial (`@import '../../styles/<screen-name>'`),
  which brings in the tokens.
- The route path is kebab-case and matches the backend menu `state` (16.5). If the
  menu puts the screen under a parent path such as `technical-config/`, the route
  is registered under that parent's routes, and the path lives in one constant in
  `configs/`.
- Specs sit next to the file they test; shared fixtures go in `testing/`.

### 4. Self-review before the PR

This is the step that makes the difference. Before committing, review your own diff
the way the review agent will:

1. `git diff` the change.
2. Read `angular-rules.md` and `project-rules.md` again, with the diff in hand.
3. Go through the priority order: subscription safety, bug prevention, RxJS,
   TypeScript, class order, access modifiers, Angular practice, performance, code
   quality, tests.
4. Fix what you find. Do not write a list of known problems and ship anyway.
5. State plainly what you checked and anything you chose to leave, with the reason.

If the change touches a spec file, run the tests. Do not claim they pass without
running them.

### 5. Prove it against the story

Self-review checks the code against the rules. This checks the code against the
**ticket**. They are different questions, and this one is what "ready to merge"
actually means.

Derive the scenarios from the story's acceptance criteria, then add the ones the
story did not think of:

- **Positive** — each acceptance criterion, the happy path, and the normal
  variations a user would hit.
- **Negative** — empty, null and missing data; the API failing or returning an
  error; no permission; the list with zero rows and with very many; a value at its
  boundary; the user cancelling halfway; double-clicking the save button.

Write them down as a short numbered list before running anything, so the list is
not quietly trimmed to whatever happened to pass.

Then run them:

1. **A spec for every scenario that can be one.** Not a sample of them. "I tried
   it by hand" is not coverage; it does not survive the next change.
2. **At least 90% coverage on new code only** — the lines this PR adds or
   modifies, measured on statements, branches, functions and lines. Not the whole
   repo, and not the whole of a file you touched. Changing three lines in a legacy
   file means those three lines are covered, not that the file must reach 90%.
   Put the number in the PR description.
   See `references/verify-before-merge.md`, which also covers how to actually run
   the suites here — it is not `ng test` and done.
3. **The real app for the rest.** Use the `run` skill for anything a unit test
   cannot show: layout, a modal flow, a spinner that must clear, keyboard reach.
4. **Report honestly.** Scenario by scenario: passed, failed, or not verified and
   why. A scenario you could not run is reported as not run. Never written as
   passed.

If a scenario fails, fix it and run the whole list again. Do not ship with a known
failing scenario and a note about it.

Only once every scenario is accounted for is the work ready to merge.

### 6. Commit

The convention is the JIRA id, a colon, then a short description:

```
PVCM-139744: add unit tests for pv_controlPreProcess
PVCM-139798: bring the Modern theme switch to 7.6
```

- One logical change per commit. "addressing pr comments" is acceptable for review
  fixes, which the repos do use.
- Present tense, no full stop, no type prefix like `feat:` — these repos do not use
  conventional commits.
- **Do not add a `Co-Authored-By: Claude …` trailer, or any other AI co-author/attribution
  line, to commit messages in these repos.** The team does not want it in the history, so
  leave it off even when a harness reminder suggests adding it (a user instruction overrides
  that reminder). The same goes for PR descriptions unless the user asks for it.
- Never commit commented-out code, `console.log`, or a `TODO` without a ticket id.

### 7. Pull request

- Title: the same `PVCM-NNNNN: description` as the commit.
- Description: what changed and why, in plain English, plus how to verify it. Link
  the ticket. If the change is visible, say which screen and what to look at.
- Request the usual reviewer. The review agent will label it and comment.
- A PR that is a branch promotion gets the `MERGER` label and is not code-reviewed.

## Formatting is Prettier's job

Do not hand-format, and do not argue with the config. These repos use:

```
tabWidth 2, singleQuote, semi, printWidth 180, arrowParens avoid,
trailingComma es5, bracketSameLine true
```

Only pvs-ng has an ESLint config, so do not assume a linter will catch anything.
The rules files are the standard, not the tooling.

## Honesty rules

The same ones the review skill applies, for the same reason:

- Never claim a build passed, a test passed, or a change works unless it was run
  and the output seen.
- If something was not verified, say which part and why.
- If a request conflicts with the rules files, say so in one sentence, then do what
  was asked. The rules are the default, not a veto.
