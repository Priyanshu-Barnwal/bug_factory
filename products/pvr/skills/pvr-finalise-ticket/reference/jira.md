# Jira reference for finalisation (PVR project, rxlogixdev.atlassian.net)

All Jira access goes through the Bug Factory's CLI (`$BF` = the command prefix the
harness gives you). It uses the operator's own Jira token. There is NO assignee or
worklog command, and the only transition is the fixed move to Ready for Code Review.

| Need | Command |
|---|---|
| Read the ticket (fields, comments, links) | `$BF jira_cli get --ticket <KEY>` |
| Post a comment (plain text / light Markdown) | `$BF jira_cli comment --ticket <KEY> --file <md>` |
| Seven analysis fields (RCA, CA, PA, impacts) | `$BF jira_fields --ticket <KEY> --file <json>` |
| Attribution / classification fields | `$BF jira_cli set-fields --ticket <KEY> --file <json>` |
| Duplicate link | `$BF jira_cli link --type Duplicate --inward <this> --outward <original>` |
| Move a finished fix to Ready for Code Review (A/B, gate passed) | `$BF jira_cli transition --ticket <KEY> --to-review --pr <URL> [--dry-run]` |
| Your account id | `$BF jira_cli whoami` |
| A developer's account id | `$BF jira_cli find-user --query "<name or email>"` |

Every write command takes `--dry-run`. `jira_fields` and `set-fields` never replace a
value a person already entered; they report it as `kept_existing` — list those in your
report.

## Analysis fields (`jira_fields` JSON)

```json
{
  "rca": [{ "q": "Why did <the reported symptom happen>?", "a": "plain-language answer" }],
  "val_rca": [{ "q": "Why was this not caught during validation?", "a": "..." }],
  "corrective_action": { "summary": "Code fix has been done to implement following points:", "points": ["...", "..."] },
  "preventive_actions": ["one action per line"],
  "impact_analysis": { "level": "Low | Medium | High", "scope": "...", "user_visible_change": "...", "areas_to_regress": "...", "notes": "" },
  "application_design_impact": { "level": "Low | Medium | High", "text": "...", "performance": "There is no impact on performance as part of fix of this issue." },
  "db_impact": { "text": "No DB Impact since changes are done at application end.", "performance": "Performance Impact: There is no impact on performance as part of fix of this issue." },
  "legacy_data_impact": "one sentence"
}
```

- Audience: reviewer, product owner, auditor. Plain language describing behaviour; class
  or method names only in the Corrective Action points.
- `rca`: 5 to 9 whys, each `q` a full question ending in "?", each `a` one to three
  sentences backed by what you found. Start at the symptom, go down to the origin, END with
  "Why was this not identified during development?".
- `val_rca`: 3 to 5 whys on why validation missed it. Start with "Why did this issue reach
  the client without being caught during validation?" for client-reported tickets, else
  "Why was this not caught during validation?".
- `corrective_action.points`: exactly what changed (classes / methods / queries), plus any
  data correction or db script. No PR links (the comment carries them).
- `preventive_actions`: 1 to 4 concrete engineering rules or the specs added.
- `impact_analysis.level`: High = shared service / every report type / data written;
  Medium = one module's flows; Low = one screen or message.
- `db_impact`: the default sentence unless DDL, a db script, a view, package or seed data
  changed — then say what and that existing environments need the script.
- The harness adds the team's Val CA / Val PA text.

## Attribution / classification fields (`set-fields` JSON)

| Field | Id | Value |
|---|---|---|
| Internal Release Bug (IRB) | `customfield_11750` | `{"value":"Yes"}` / `{"value":"No"}` |
| Introduced by Developer | `customfield_11874` | `{"accountId":"..."}` of the faulty line's author (`git log -S` / `blame`, skip merges and reverts; look up with `find-user`). Unknown → leave empty and say so. |
| Injected Phase | `customfield_11896` | `{"value":"Development"}` |
| Dev Root Cause | `customfield_11935` | `{"value": one of: Impact Analysis, Overlooked Edge Cases, Product Integration errors, Technical Debt, Custom Data Dependency, Inadequate Requirement Analysis, Design clarity, Migrated Data Dependency, Incomplete Design Specifications, Unit Testing, Incomplete Unit Tests, Miscommunication with Stakeholders}` |
| Earliest Detection Phase | `customfield_11897` | `{"value":"BQA Testing"}` (copy a peer PVR ticket's value if rejected) |
| Bug Classification | `customfield_11786` | `{"value": ...}`. Code fix: `Product Bug` (defect in pvreports code), `Broken Functionality` (a working flow regressed), `Performance Issue`, `Requirement Bug`, `Legacy Bug`, `Customization Bug`, `Data Migration Issue`. D: `Duplicate Issue`. Invalid: `Invalid/Non-Issue`. The placeholder `Being Reviewed` is replaced; any other value a person set is kept. |
| Client Bug ID | `customfield_11887` | `"NA"` when required |

If Jira rejects a value (field not on the PVR screen, option name differs), do not guess
repeatedly: report the field and the error.

## Status move (paths A/B only)

Workflow: Open --421 Development Started (03)--> Development in Progress --141 Development
Completed--> Ready for Code Review; Code Rejected --231--> Development in Progress --141-->.
`transition --to-review` finds each hop by its target status, sends SDLC Phase = Development
when the screen has it, never an assignee. Review Rejected and other states have no path:
the command refuses and lists the available transitions — report that, do not improvise.

## Duplicate / already fixed

1. Identify the original ticket and its fix: PR number plus SHA, verified with
   `git branch -r --contains <sha>` on the fix branch.
2. Comment (zero `*`): Analysis (same root cause, code path) / Original: `PVR-xxxx` / Fix:
   PR and commit on the branch / Verification steps on a build containing that SHA.
3. Fields: Bug Classification = Duplicate Issue; Client Bug ID = NA; analysis fields with
   CA "Fixed by <PR> under <original key>; no separate code change".
4. `jira_cli link --type Duplicate --inward <this ticket> --outward <original>`.
5. No transition, no reassignment.

## Invalid / works as designed

Bug Classification = Invalid/Non-Issue; analysis fields say "No code change required" with
the evidence; a factory PR is closed only with the user's OK; attribution fields stay
empty (say so in the report). No transition.

## Comment formatting recipe

- ZERO `*` characters (no bold/italics): use `###` headings and CAPS for emphasis.
- `1.` numbered lists for labelled items. Backtick identifiers containing `_`.
- No `{`, `}`, `<`, `>` or `${...}` in code spans; avoid `+`, `~`, `&` in prose.
- Order: RCA (5-Why) → Impact → Corrective Action → Preventive Action → Verification.
- After posting, `jira_cli get` and check the comment text for stray `*`.
