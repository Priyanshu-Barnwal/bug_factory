# Senior-engineer checklist (apply while fixing, re-check in diff-checker)

Answer every row with evidence (`file:line`, a query, a test name). Put the
answers into the PR body sections Impacted areas, Performance, Security and
Risks.

## 1. Correctness

- Does the fix address the reported symptom on the exact flow in the steps to
  reproduce (alert type, screen, data source, action)?
- Does it address every QA rejection reason in the comments, and not only the
  original description?
- Edge inputs: null, empty string, numeric 0 (truthiness bugs in Groovy and JS
  treat `0` and `''` as false), blank list, special characters (`%`, `_`,
  quotes, `\`), CJK, very long values, time zone and date boundaries.
- Legacy data: rows written by older releases (null new columns, old JSON
  shapes, archived alerts) must still load.
- Concurrency: shared state, `@Synchronized` locks, thread-pool partial
  commits, transaction boundaries (`@Transactional`, `readOnly`, flush
  timing).

## 2. Impact on existing functionality (mandatory table in the PR)

1. List every caller of every changed symbol (`grep -rn`). Confirm each one
   still gets the old behaviour, or name the ones that intentionally change.
2. Check sibling paths for parity:
   - SCA/ICR, Aggregate, EVDAS, Literature, AdHoc, on-demand, archived.
   - Grid vs export vs dashboard widget vs API.
   - Oracle vs Postgres.
   - GSP vs pvs-ng.
3. Persisted data: JSON blobs, view instances, audit rows, config. Are they
   backward compatible?
4. Config flags and feature toggles: is the behaviour correct with each value?

| Area / caller | Before | After | Intended? | Risk |
|---|---|---|---|---|
| `X.groovy:123` (export) | … | … | yes/no | low/med/high + why |

Any unintended "After" change is a defect: fix it, or flag it in Risks and in
the report.

## 3. Performance

- Query shape:
  - Is it bounded (pagination, max rows)?
  - Is there an N+1 (a query inside a loop)?
  - Are the joined and filtered columns indexed?
  - Does any function on an indexed column defeat the index?
- Oracle `IN` lists over 1000 items: chunk them or use a temp table / join.
- Large alerts (100k+ PECs or cases): no unbounded in-memory lists, no
  `findAll` without a limit, stream exports.
- Avoid repeated work in hot paths (cache lookups, per-row config reads,
  per-row `Holders.config`).
- If the ticket is about performance: give before and after timings measured
  read-only (`EXPLAIN PLAN` / `EXPLAIN ANALYZE`, or timed SELECTs), together
  with the env and data volume. If you cannot measure, say so; never estimate
  numbers.
- No `Thread.sleep` in request or service paths.

## 4. Security (flag for human review when touched)

- SQL/HQL: bind parameters only. Never concatenate user input, including
  sort column names and search text. Whitelist identifiers.
- Authorization: the fix must not widen what a user can see or do. Check
  owner, share-with and group scoping, and role checks on new or changed
  endpoints.
- Output encoding: HTML/JS-escape user data in GSP and Angular. No
  `innerHTML`/`bypassSecurityTrust*` with user data. For CSV/XLSX export,
  guard against formula injection (`=`, `+`, `-`, `@` prefixes).
- Never use `GroovyShell`/`Eval` on request data, never disable TLS checks,
  never hardcode credentials, and never use `ilike` with unescaped user
  wildcards for identity lookups.
- File paths: normalise them and confirm they stay inside the expected
  directory.
- PII: no new logging of patient or case identifiers or user emails.

If any of these is touched, add a "Security review" section to the PR body
and say "needs human review" in the Jira comment and the final report.

## 5. Minimal and maintainable

- The diff touches only the failing path and its direct siblings.
- No drive-by refactors, formatting churn, or new dependencies.
- Few, short comments that keep only the why or a hazard.
- Specs follow the neighbouring spec's harness exactly.
