---
name: ng-pr-review
description: >-
  Review a GitHub pull request as a senior Angular architect and produce
  ready-to-paste review comments organized file by file. Use this whenever the
  user asks to review a PR, review a pull request, look over PR changes, give
  feedback on a diff, or asks "what do you think of PR #NNN" for an Angular /
  TypeScript / NgRx / RxJS codebase, even if they don't say the word "review".
  Also use when the user says "go for PR comments", "post the comments", or
  "add these to the PR" so the comments land on the live PR under their own
  account. Applies the checklist in ~/.claude/skills/ng-pr-review/references/angular-rules.md. Do NOT use for
  reviewing your own uncommitted working diff (that is /code-review) or for
  non-code reviews.
---

# Angular PR Review

Review a GitHub pull request the way a careful senior teammate would: read the
actual diff, judge it against the team's Angular standards, and hand back
comments the user can drop straight onto the PR without editing them.

The whole point of this skill is that the output is *usable as-is*. If a comment
reads like a bot wrote it, or the user has to reword it before pasting, the skill
failed at its job.

## Before anything else: load the rules

Read `~/.claude/skills/ng-pr-review/references/angular-rules.md` first, every time. That file is the source of
truth for what counts as Critical / Major / Minor / Suggestion and for the full
Angular checklist (subscription safety, RxJS, class order, access modifiers,
immutability, state management, performance, bug prevention, i18n, and so on).
Do not review from memory. If the file has changed since you last saw it, the
new version wins.

Then read `~/.claude/skills/ng-pr-review/references/project-rules.md`. It holds the repo-specific rules for pvcm-ng, pv-admin, pvs-ng
and ui-sdk, measured against those codebases rather than assumed, and it **wins
wherever it disagrees with the Angular checklist**. It is the layer that knows
things like which SDK copy is frozen and which debt is too widespread to flag.

Evaluate findings in the priority order the rules file defines:
subscription/memory safety and bug prevention first, then RxJS, then TypeScript,
class order, access modifiers, Angular best practices, performance, and code
quality last.

## Decide what is worth a comment

A review is judged by its worst comment, not its best. One shaky or nitpicky
comment makes the author trust the rest less. So the bar to raise something is
high, and most of the work is deciding what NOT to say.

**Confidence gate.** Only raise a finding you are highly confident is real,
introduced by this PR, and worth the author's time. If you would score your own
certainty below roughly 80 out of 100, leave it out rather than hedge it in
words like "might", "could potentially", or "consider maybe". A review full of
maybes is worse than a short review of certainties.

**Weigh blast radius before flagging, every time.** For each candidate finding,
ask how far the problem actually reaches and how far your suggested fix reaches:

- A bug on a hot path, shared service, or exported API is high blast radius.
  Flag it even if the code looks small.
- A style nit inside one isolated test helper is near-zero blast radius. Usually
  not worth a comment on its own.
- A fix can have a bigger blast radius than the bug. If your suggestion touches a
  shared signature, a base class, or something many callers depend on, say so and
  scope it down. Never recommend a wide refactor to solve a local problem.

Let blast radius set severity and order: high blast radius and high confidence
first, low blast radius last or dropped. When a fix's blast radius is larger than
the issue it solves, that itself is the note.

**Do not flag (false positives to avoid):**

- Anything not introduced by this PR. Review the diff, not the surrounding legacy.
  Pre-existing debt is out of scope unless the change makes it materially worse.
- Code that resembles a bug but works correctly once you trace it.
- Pedantic nitpicks and anything a linter or formatter already handles.
- General quality opinions that are not in the rules files. The standards files are
  the source of truth; personal preference is not.
- Lines carrying an explicit lint-ignore or an intentional-choice comment.

**Skip the review entirely** for a closed or draft PR, or a purely mechanical one
(version bumps, generated files, formatting-only). Say why in one line instead of
manufacturing findings.

## Getting the PR

The user names a PR by number (or pastes a URL). Fetch it with `gh`:

```bash
gh pr view <number> --json title,body,files,baseRefName,headRefName,author,url
gh pr diff <number>
```

Read the full diff, not just the file list. If `gh` cannot resolve the repo
(wrong directory, not authenticated), say so plainly and ask the user to point
you at the right repo or paste the diff. Never invent file contents or pretend
you saw a change you did not.

Note the order the files appear in the PR. Your output must follow that same
order so the user can scroll the PR top to bottom and match your comments to
each file as they go.

## Two modes

### Mode 1 (default): review comments for manual pasting

This is what you do unless the user explicitly asks you to post to the PR.

Produce a review, in the CLI, organized **file by file in PR order**. For each
file, give the comments that belong on that file.

**Number every comment sequentially** as "Comment 1", "Comment 2", and so on.
Use one running counter that keeps climbing across all files, so the numbers are
never reused and the user can say "fix comment 7" without ambiguity. Do not
restart at 1 for each file. Put the number first, then the severity and the
file/line, for example: `Comment 3 (Major, preview.component.spec.ts:87)`.

Keep each comment short and skimmable. The shape is a one-line TLDR, then the
detail, in this order:

- **TLDR first.** Open with a single bold line that states the point and the fix
  in plain terms. The author should get the gist from that line alone. Example:
  `TLDR: this subscribe never unsubscribes, pipe it through takeUntilDestroyed.`
- **What**, tied to the changed line or block, in one or two sentences.
- **Why** it matters, including the blast radius when that is what makes it
  serious. One sentence is usually enough.
- **The fix**, with a short corrected snippet when a code change is the point.

Length ceiling: aim for four sentences or fewer of prose plus the snippet. If a
comment runs longer, the finding is probably two findings or is over-explained.
Cut it down. Bold only the TLDR line, so the main point stands out and the rest
stays quiet.

Start the review with an overall **TLDR** line of its own: the count of findings
by severity and the one thing that most needs attention, so the user can triage
before reading. For example: `TLDR: 2 Major, 1 Minor. The main one is the
first-run test workaround at line 46.`

Report only what needs action. Do not add "done well" or praise notes; they are
noise the user has asked to leave out.

Then add two short sections at the end:

- **Impact analysis (blast radius)**: state how far this PR reaches. Name the
  callers of changed methods, the shared state or services touched, the
  subscriptions and change-detection paths affected, and anything downstream that
  could break. Be explicit about whether the blast radius is contained (one
  component, test-only) or wide (shared service, exported API, hot path), because
  that is what tells the reviewer how hard to look. Flag anything touching auth,
  authorization, crypto, payments, or PII for human review, per company policy.
- **Direction**: whether the change is moving with the existing patterns and
  architecture or fighting them. Is it consistent with how the rest of the code
  is written? Say so honestly, briefly.

Group each file's comments under a clear heading with the file path so the user
knows exactly where each comment goes.

### Mode 2: post to the PR ("go for PR comments")

Trigger this only when the user clearly asks for it: "go for PR comments",
"post them", "add these to the PR", or similar.

Even then, **render every comment in the CLI first and wait for the go-ahead.**
Number them sequentially the same way ("Comment 1", "Comment 2", ...) with the
severity and file/line in the header, so the user can green-light or drop
specific ones by number ("post all but comment 4"). Show the exact text you
intend to post. Do not post until the user confirms. Once confirmed, post the
comments to the live PR under the user's own account using `gh`.

The running number is for the CLI render only. Do not put "Comment N" inside the
body text you post to GitHub, since the number is just a local reference handle.

The comments you post in this mode follow a stricter style:

- **Layman language.** Plain, direct, the way you would say it to a teammate in
  a hallway. No jargon dumps, no lecture.
- **No "done well" notes.** Only things that need action.
- **Only Major, Minor, Critical, and Suggestions where a code fix is required.**
  If there is nothing to change, there is no comment.

#### Consolidate before posting: post few, substantial comments

Mode 1 can be granular, because a numbered list in the CLI is a working
document for the user. What lands on GitHub is different. A real reviewer does
not leave a separate comment for every observation. They leave a handful of
comments, each covering one problem completely, and they fold the small stuff
into the nearest real one. Twelve comments on a thirteen-line diff is the
clearest possible signal that a machine wrote the review.

So the posted set is a deliberate reduction of the Mode 1 findings, not a
one-to-one copy:

- **Merge findings that share a fix.** If one corrected snippet resolves three
  findings, that is one comment with one snippet, not three comments. Say all
  three consequences inside it.
- **Merge findings that live in the same block.** Several issues inside the same
  hunk or the same short method belong in a single comment anchored to that
  block. The author reads it once and fixes it once.
- **Fold nitpicks into their neighbour.** A dead property, a naming slip, a
  missing `readonly` next to a real bug becomes a closing sentence of the comment
  about that bug. It does not earn its own thread.
- **Drop what does not change the code.** If a finding would not alter a single
  character, it is not a posted comment.
- **Scale to the diff.** Rough ceiling, not a quota: under about 50 changed
  lines, aim for 3 to 5 posted comments; a few hundred lines, 5 to 8; a large
  refactor, still rarely past 10. If you have more real problems than that, post
  the most serious ones and put the rest in one summary comment on the PR.
- **Never drop a Critical.** Consolidation changes how findings are packaged,
  never whether a bug gets reported. Every Critical and Major from Mode 1 must
  appear somewhere in the posted set. If one gets folded into another comment,
  it is still stated in full.

After you consolidate, tell the user in the CLI which numbered findings went
into which posted comment, so nothing looks like it vanished.

Post with the user's account, for example a general PR comment:

```bash
gh pr comment <number> --body "<comment text>"
```

or a review with line-anchored comments:

```bash
gh api repos/{owner}/{repo}/pulls/<number>/comments \
  -f body='<comment text>' -f commit_id='<sha>' -f path='<file>' -F line=<n> -f side=RIGHT
```

Prefer line-anchored review comments when you know the exact line, so the
comment lands where the user would have clicked. Confirm the account `gh` is
authenticated as before posting so comments go out under the right user.

#### Post one at a time, at a human pace

Never fire all the comments at once and never bundle them into a single review
submission. A burst of comments landing on the same second is obviously
machine-generated, and it floods the author's notifications. Post them the way a
person working down the diff would: one comment, then a pause while they read the
next chunk of code, then the next comment.

Rules:

- **One API call per comment.** Each comment is its own request. No batched
  review payload with a `comments[]` array.
- **Wait between comments, and make the gaps uneven.** A person needs time to
  read a hunk, think, and type. Leave roughly 90 to 240 seconds between posts,
  drawn fresh each time rather than a fixed or slowly-incrementing value. No
  round numbers, no arithmetic pattern in the timestamps. A long comment with a
  code snippet should be preceded by a longer gap than a one-line nitpick,
  because that is how long it takes to write one.
- **Let the whole review take a realistic amount of time.** Four or five
  comments spread over ten to fifteen minutes reads like a review. The same
  comments inside ninety seconds does not. Do not compress the run just because
  the content is ready.
- **Never block the session on it.** Do not use a foreground `sleep`. Write the
  posting loop as a background script that sleeps between iterations, tell the
  user it is running and roughly how long it will take, then read its log when
  it finishes and report the results.
- **Keep PR order.** Post in the same top-to-bottom order the files appear in
  the diff, and in comment-number order within each file. Someone reading the
  PR timeline should see the review progress through the diff, not jump around.
- **Log every result.** Record success or failure per comment, with the URL of
  each posted comment. If one fails (line not in the diff, bad sha, rate limit),
  keep going with the rest and report exactly which ones did not land. Never
  claim a comment posted unless you saw the API return it.
- **Report honestly at the end.** Tell the user how many posted, how many
  failed, and which ones, with the comment numbers from the CLI render so they
  can match them up.

A line-anchored comment only works when the line is part of the diff. If a
finding refers to a line outside the changed hunks, anchor it to the nearest
line inside the hunk and say in the body which line you actually mean, or post
it as a general PR comment. Do not skip the finding.

## Writing style (both modes)

The user has to be able to paste these without anyone guessing a tool wrote them.

- **Do not use the long dash (—) anywhere.** Use a period, a comma, or two
  separate sentences instead.
- **No emoji, icons, decorative bullets, or symbol-based severity markers.**
  Write the severity as a plain word: "Critical:", "Major:", "Minor:",
  "Suggestion:". This overrides the emoji table in angular-rules.md, which is for
  a different report format; here the deliverable stays plain text.
- **Sound like a person.** Vary sentence length. Skip throat-clearing openers
  like "Great work overall" and "It's worth noting that". Get to the point.
  Reference the concrete line or symbol, not a generic principle.
- **Be actionable.** Every comment should leave the reader knowing what to change
  and why. When code is the fix, show the code.
- **Match the codebase.** Judge the change against the patterns already in the
  repo, not an idealized standard. Legacy constraints are real; note them.
- **Stay neutral, not frank.** Describe the effect, not a verdict on the code or
  the author. Drop value words like "good", "bad", "nice", "ugly", "sloppy",
  "great", "clever", "poor". "This throws when byteUrl is null" lands; "this is
  bad null handling" just stings. No praise and no scolding; the fix is the point.

Before you finalize, **read the whole set once as a group and remove
contradictions.** Two comments must not pull in opposite directions, and no
comment may contradict the Impact analysis or Direction sections. If comment 2
says to extract a helper and comment 6 says to inline it, one of them is wrong,
decide which and delete the other. If a later finding makes an earlier one moot,
drop the earlier one. The author should be able to apply every comment without
having to reconcile them.

Weak, bot-sounding comment to avoid:

> This subscription should be properly managed to prevent potential memory leaks.
> Consider utilizing the appropriate lifecycle management approach. 🔴

Better:

> Critical: this subscribe in ngOnInit never gets cleaned up, so it keeps firing
> after the component is gone. Pipe it through takeUntilDestroyed(this.destroyRef)
> like the other components in this folder do.
>
> ```typescript
> this.api.getData().pipe(takeUntilDestroyed(this.destroyRef)).subscribe(...)
> ```

## Output shape for Mode 1

```
Review of PR #<number>: <title>

TLDR: <count by severity>. <the one thing that most needs attention>.

<file path 1>
  Comment 1 (Critical, <file path 1>:<line>)
    TLDR: <one line: the point and the fix>
    <what / why / blast radius, four sentences or fewer>
    <fix snippet if a code change is the point>
  Comment 2 (Major, <file path 1>:<line>)
    TLDR: ...
  Comment 3 (Suggestion, <file path 1>:<line>)
    TLDR: ...

<file path 2>
  Comment 4 (Minor, <file path 2>:<line>)
    TLDR: ...

Impact analysis (blast radius)
  ...

Direction
  ...
```

Keep it in PR file order, with the comment number running unbroken across files
(file 2 above starts at Comment 4, not Comment 1). Skip a severity when that file
has nothing at that level. If a file has no comments, you can note it briefly or
leave it out.

## Guardrails

- Report findings faithfully. If you did not run or verify something, say so.
- Never echo secrets (keys, tokens, connection strings) found in the diff. Warn
  the user and stop processing that content.
- Posting to a PR is outward-facing and hard to undo, which is exactly why Mode 2
  always shows the comments and waits for an explicit go-ahead before posting.
