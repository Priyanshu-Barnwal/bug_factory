# Jira reference for finalisation (PVS project, rxlogixdev.atlassian.net)

User: Gaurav Sharma, accountId `624304defd5e45007042e71c`.
Rovo cloudId: `rxlogixdev.atlassian.net`.

## Tools

| Need | Tool |
|---|---|
| Read issue / search | `mcp__jira__jira_get_issue`, `mcp__jira__jira_search`. Large outputs get saved to a file; parse it with `python3 -I`. |
| See available transitions | Rovo `getTransitionsForJiraIssue` (`includeUnavailableTransitions:true`). `jira_get_transitions` returns `[]` for this workflow. |
| Transition | `mcp__jira__jira_transition_issue` |
| CAPA text fields | `mcp__jira__jira_update_issue` `additional_fields`, written in MARKDOWN (the tool converts it to wiki). Never use Rovo for these; it mangles them. |
| Select / user fields, parent, assignee | `jira_update_issue` or Rovo `editJiraIssue` |
| Comment | `mcp__jira__jira_add_comment` (Markdown). For a real @mention use Rovo `addCommentToJiraIssue` with `contentFormat:"adf"` and a mention node. |
| Link | `mcp__jira__jira_create_issue_link` |

## Fields

| Field | Id | Value |
|---|---|---|
| Internal Release Bug (IRB) | `customfield_11750` | `{"value":"Yes"}`. Required before any Development Started transition. |
| Introduced by Developer | `customfield_11874` | `{"accountId":...}` of the author of the faulty line (`git log -S`/`blame`; skip merges and reverts). Look up with `lookupJiraAccountId`. Fallback: Arvind Agarwal `712020:0c225b60-90b8-4684-8a64-4942d158d94f`. |
| Injected Phase | `customfield_11896` | `{"value":"Development"}` |
| Dev Root Cause | `customfield_11935` | One of: Impact Analysis, Overlooked Edge Cases, Product Integration errors, Technical Debt, Custom Data Dependency, Inadequate Requirement Analysis, Design clarity, Migrated Data Dependency, Incomplete Design Specifications, Unit Testing, Incomplete Unit Tests, Miscommunication with Stakeholders |
| Earliest Detection Phase | `customfield_11897` | `{"value":"BQA Testing"}` (copy from a peer ticket if the value is rejected) |
| RCA | `customfield_11906` | 5-Why, Markdown |
| Corrective Action | `customfield_11850` | PR link, branch, tests |
| Preventive Action | `customfield_11898` | Markdown |
| Impact Analysis | `customfield_11851` | Markdown |
| Application Design Impact / DB Impact / Impact on Legacy Data | `customfield_11977` / `11978` / `12199` | Usually "No" plus one plain-text line. No `{{`. |
| Bug Classification | `customfield_11786` | `Duplicate Issue`, `Invalid/Non-Issue`, Product Bug, … |
| Client Bug ID | `customfield_11887` | `NA` when required (always on Teva tickets) |
| SDLC Phase (transition 141 screen) | `customfield_10613` | `{"value":"Development"}` |

In text fields: a literal `[...]` becomes a wiki link, so write `"..."`
instead. Verify with Rovo `getJiraIssue` expand=renderedFields.

## Transitions to Ready for Code Review (USER ONLY)

The skill NEVER performs these transitions and never reassigns tickets. This
section is kept only so the report can tell the user what the move will need
(for example, a missing parent epic). The user does the move.

1. Set IRB = Yes.
2. List the transitions.
3. Take whichever "Development Started" transition is available: `421` (03),
   `401` (04), `481`, `471` or `451`.
4. Then `141` "Development Completed" with `customfield_10613 = Development`.

From specific statuses:
- From Code Rejected: `231`, then `141`.
- From Development in Progress: `141`.

If a Development Started transition fails with "mandatory fields 'Epic Link,
Parent'", set a parent epic by feature area with Rovo `editJiraIssue`
`{"parent":{"key":...}}`, then retry:

| Feature area | Epic |
|---|---|
| ICR / case series | PVS-2113 |
| MT / SSO / data isolation | PVS-89960 |
| Dashboards | PVS-525 |
| Startup / config | PVS-961 |

When the area is unclear, copy the parent from a linked or peer ticket.

When the true IRB value is No: IRB=Yes → move → back to No, only with the
user's OK.

After the move, set the assignee to `624304defd5e45007042e71c` and re-read
the issue to verify the status and assignee. The workflow does not always
reassign.

## Duplicate / already fixed

1. Identify the original ticket and its fix: PR number plus SHA, verified
   with `git branch -r --contains` on the fix branch.
2. Comment (Markdown, zero `*`), with these sections:
   - Analysis: same root cause, cite the code path.
   - Original: `PVS-xxxx`.
   - Fix: PR and commit on `release_7.6`.
   - Verification steps on a build containing that SHA.
3. Fields:
   - `customfield_11786` = Duplicate Issue.
   - `customfield_11887` = NA.
   - CAPA fields: RCA as on the original, CA "Fixed by <PR> under
     <original key>; no separate code change", PA, Impact.
   - The four mandatory fields: copy them from the original when filled,
     otherwise derive them from the fix's blame, with the fallback above.
4. Link: `jira_create_issue_link`, type `Duplicate`, with
   `inward_issue_key` = this ticket (the duplicate) and
   `outward_issue_key` = the original.
5. Do not transition or reassign.

## Invalid / works as designed

- Set `customfield_11786` = `Invalid/Non-Issue`.
- In the CAPA fields, write "No code change required" with the evidence.
- Close any factory PR without merging, with a comment. It needs the user's
  OK if the PR is not factory-only.
- Do not transition or reassign.
- Leave the four developer-attribution fields blank. Mention this in the
  report.

## Comment formatting recipe (stored body breaks otherwise)

- Use ZERO `*` characters: no bold, no italics. Use `###`/`####` headings
  for lead-ins and CAPS for emphasis.
- Use `1.` numbered lists for labelled items, not `- **Label:**`.
- Backtick every identifier that contains an underscore.
- Never put `{`, `}`, `<`, `>` or `${...}` in code spans. Avoid `+`, `~` and
  `&` in prose; write "plus".
- After posting, re-fetch with `jira_get_issue` (comments) and grep for `\*`.
  The add/edit echo is lossy, so do not trust it.
- Order: RCA (5-Why) → Impact → Corrective Action → Preventive Action →
  Verification. PA means Preventive Action.

## Worklogs (only when the user asks)

- Log 2h per ticket, on weekdays only, max 10h per day.
- Use sequential slots starting at the next free slot. Check
  `jira_get_worklog` and the user's existing logs for that day first.
