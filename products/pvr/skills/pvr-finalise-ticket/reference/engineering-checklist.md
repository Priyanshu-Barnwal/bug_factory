# Senior-engineer checklist — pvreports (apply while fixing, re-check in pvr-diff-checker)

Answer every row with evidence (`file:line`, a query, a spec name). The answers go into
the PR body sections Impacted areas, Performance, Security and Risks.

## 1. Correctness

- Fixes the reported symptom on the exact flow in the steps to reproduce (report type,
  screen, output format, delivery channel, data source)?
- Covers every QA rejection reason in the comments, not only the original description?
- Edge inputs: null, empty string, numeric 0 (Groovy/JS truthiness treats `0` and `''` as
  false), empty list, special characters (`%`, `_`, quotes, `\`, `<`, `>`), CJK and
  Japanese text, very long values, time zone / date boundaries (`-Duser.timezone=GMT`
  in specs).
- Legacy data: configurations, query/template JSON, executed reports and i18n rows written
  by older releases still load.
- Transactions and sessions: `@Transactional` / `readOnly`, flush timing, `read()` vs
  `get()` before save, lazy associations used outside their session (async jobs, email
  delivery), Quartz job concurrency.

## 2. Impact on existing functionality (mandatory table in the PR)

1. Every caller of every changed symbol (`grep -rn`): unchanged behaviour, or named as an
   intended change.
2. Sibling paths for parity:
   - report types: Case Series, Aggregate / PBRER / PSUR, ICSR / eMDR, ROD, PVQ / quality;
   - interactive output vs Jasper (PDF / XLSX / DOCX) vs scheduled delivery vs email;
   - configuration vs its executed copy; template set vs single template;
   - UI vs `/api/*` REST.
3. Persisted data: JSON blobs, executed copies, audit rows, i18n rows — backward compatible?
4. Config flags, roles and per-tenant settings (7.6): correct for each value?

| Area / caller | Before | After | Intended? | Risk |
|---|---|---|---|---|
| `X.groovy:123` (export) | … | … | yes/no | low/med/high + why |

Any unintended "After" change is a defect: fix it, or flag it in Risks and the report.

## 3. Performance

- Bounded queries (pagination / max rows)? No N+1 (query in a loop)? Indexed join and
  filter columns? No function on an indexed column defeating the index?
- Oracle `IN` lists over 1000 items: chunk, or use a temp table / join. Bulk DML as bind
  batches, not one PL/SQL block with a literal per row.
- Large reports (100k+ cases): no unbounded in-memory lists, no `findAll` without limit,
  stream exports; Jasper text measurement of huge fields is slow.
- No per-row config / `Holders.config` reads in hot loops; no `Thread.sleep` in request or
  service paths.
- Perf tickets: before/after timings measured read-only (`EXPLAIN PLAN`, timed SELECTs)
  with env and volume. Never estimate numbers.

## 4. Security (flag for human review when touched)

- SQL/HQL: bind parameters only; never concatenate user input, including sort columns
  (whitelist) and search text (`LIKE ... ESCAPE`).
- Authorization: must not widen what a user can see or do — owner / shared-with / group
  scoping, report-level blinding, role checks on new or changed actions and `/api/*`.
- Output encoding: `encodeAsHTML()` in GSP, `encodeAsJavaScript()` inside inline
  scripts, no `encodeAs="none"`/`raw()` on user data, no `innerHTML` with user data
  (DOMPurify where HTML is intended). CSV/XLSX export: guard formula injection
  (`=`, `+`, `-`, `@`).
- No `GroovyShell`/`Eval` on request data, no disabled TLS checks, no hardcoded
  credentials, CSRF kept on state-changing requests.
- File paths normalised and kept inside the expected directory (uploads, attachments,
  report output).
- PII / case data: no new logging of patient/case identifiers or user emails.

If any is touched, add a "Security review" section to the PR body and say "needs human
review" in the Jira comment and the final report.

## 5. Minimal and maintainable

- Only the failing path and its direct siblings change. No drive-by refactors, formatting
  churn or new dependencies. Few, short comments (why / hazard only). Specs follow the
  neighbouring spec's harness exactly.
