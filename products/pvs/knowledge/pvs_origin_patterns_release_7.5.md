# PVS origin patterns — seed KB (verified against release_7.5)

Symptom → **where the defect actually originates**. Each entry pre-empts a
wrong-layer fix. Citations re-verified against `origin/release_7.5` for both
`pvsignal` and `pvs-ng` (deltas from the 7.1.3 seed are called out). The agent reads
this before triage and **must still verify the cited file/line against current code** —
do not fix from a pattern alone; Angular/Grails line numbers move between cuts.

## Cross-repo boundary — how to jump from a frontend symptom to the backend origin
The pvs-ng frontend calls the Grails backend at **string endpoint paths**. To
cross the boundary, grep the controller name in `pvsignal`:
- `aggregateCaseAlertRest/fetchFieldsSpecification` → grid column spec (main alert grid)
- `viewInstanceRest/viewColumnInfo` → the column PICKER/Manage-Columns data (separate
  from the grid spec; **both** read the saved `view_instance.columnSeq`)
- `queryRest/getAllQueryOperators`, `queryRest/getColumnOperators` → filter operators
- `fetchApplicationConfig` → app config blob. **7.5 change:** routed as
  `/fetchApplicationConfig` → controller **`appUiConfig`** (not `api/…`).
- `exportJob/status`, `exportJob/active`, `exportJob/download` → export/polling
Base URL is injected at runtime via `pvs-ng/src/env.js` (`window.__env.endPoint`) —
**not** `environment.ts`. Response envelope is
`ApiResponse<T> = { resultCode, resultStatus, resultMsg, data }`; services
`map(res => res.data)`. `core/interceptors/error.interceptor.ts`: 401→login, 302→logout.

## Config shape-drift: "frontend can't read config X / wrong shape"
`origin →` the backend getter's return type, NOT the Angular component.
Grails `render ... as JSON` serializes a Groovy `List`/array/`Set` as a JSON
**array**. If the frontend types the field as `string` and calls `.split()`/
`.match()` on it, it breaks on a real value.
- **7.5 change:** `core/services/app-config.service.ts` is now **typed** —
  `BehaviorSubject<AppConfig | null>` fed by `http.get<ApiResponse<AppConfig>>` from
  `fetchApplicationConfig`, with the `AppConfig` interface in
  `core/interfaces/app.model.ts`. So the old "silently untyped `<any>`" risk is gone
  there; the risk now shifts to **whether a field's type in `AppConfig` matches the
  backend getter's actual return type** (a scalar declared where the backend returns a
  `List` still breaks). Check `app.model.ts` against the Grails getter.
- Still string-typed and `.match()`-risky: `shared/modules/alert-details/interfaces/
  column-config.interface.ts` (`ColumnConfig.data: string | null`, string-`.match()`ed
  in `mapColumnsFromAPI`).
- **Rule:** check the backend getter's actual return type in the Grails controller
  before trusting an RCA that says "space-separated string." A `List`/`split()`
  return == JSON array on the wire == the Angular model must be typed as array.

## Grid "processing bar keeps showing" after an error
`origin →` the grid ajax error handler in
`pvs-ng/src/app/shared/modules/alert-details/models/alert-details-handler-service.model.ts`
(verified on 7.5: `catchError(_ => { …; return EMPTY })`). It shows a toast and returns
`EMPTY`, so the DataTables `callback` (fired only in `onTableApiResponse`) never runs →
the DataTables **processing spinner spins forever** on any backend 500. Useful when a
ticket reports "processing bar keeps on showing" alongside an error toast. Also check
that error branches reset any `LoaderService.hideLoader()` / local `loading` flag.
NOTE: SPECIFIC to that grid handler — many other `catchError→EMPTY` sites DO reset
their busy flag + toast, so don't assume every EMPTY hangs; check the failing path.

## Grid shows wrong columns / types / operators
`origin →` server-driven config from the backend (the primary alert-details grid
gets columns/`filterType`/operators from `fetchFieldsSpecification` /
`getAllQueryOperators`), consumed in
`pvs-ng/src/app/shared/modules/alert-details/alert-details.component.ts`
(`mapColumnsFromAPI` → `patchDtConfigWithColumns`; verified on 7.5). Fix the server
spec, not the component — UNLESS it's an auxiliary table, whose columns ARE hardcoded
in `pvs-ng/src/app/columns-configs/*.constant.ts`. Check which grid first.
NOTE: the main aggregate/ICR alert grids are pvs-ng + server-driven now; the grid
columns come from `fetchFieldsSpecification` (which reads only the `selected`/`secondary`
sections of `columnSeq` via `AlertService.extractColumnData`), and the picker from
`viewColumnInfo`. A column that "won't appear" is often not in the view's selected set,
or the field's `optional` metadata differs per datasource — trace both APIs, not just one.

## Signal feature bugs may be backend-only right now
The `signal` route is **still commented out** in `pvs-ng/src/app/app.routes.ts` on 7.5
(`// path: 'signal'`). The frontend signal feature is scaffolded but not wired. A
"signal" ticket is likely a backend (`pvsignal`) issue; don't hunt a live Angular
signal screen that isn't routed.

## Scheduled job "never ran" in production  [memory]
`origin →` Quartz job **errors are invisible in prod logs** (no root appender, no
`org.quartz` logger). A job that threw looks identical to one never scheduled.
**Log silence ≠ no bug** for job/batch tickets — inspect the code path and job
wiring, do not conclude "non-reproducible/env issue" from the absence of a log line.

## Job silently dies inside a pod  [memory]
`origin →` `"hostname".execute()` forks a process before the first log line,
outside try/catch, and kills the Quartz job in pods (root cause of PVA-28686).

## "Data is wrong" — which datasource?  [memory]
`origin →` operational/web-app + config tables are **Postgres**; report/mart data
is the separate **Oracle** datasource (e.g. `AGG_RPT_FIELD_MAPPING` field metadata,
per-datasource `OPTIONAL`/`ENABLED` flags). Query the right one before concluding an RCA.

## Alert visible/editable to the wrong users  [memory]
`origin →` two sharing layers (config vs exec-config). `listConfig` uses
`user_exconfiguration_sql`; `IsShareWithAccess` is a role flag, not per-alert
access. Often a config-layer bug, not a code bug.

## Migration changelog isn't named after the branch  [memory]
On the 7.5/7.6 line the active Liquibase changelog is **not** named after the current
branch (e.g. on `release_7.6` it is `changelog_release_7.5.groovy`). Find the changelog
actually registered/imported for the branch before adding a migration.
