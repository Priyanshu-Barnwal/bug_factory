# PVS origin patterns (seed KB)

Symptom → **where the defect actually originates**. Each entry pre-empts a
wrong-layer fix. Verified against current `pvsignal` / `pvs-ng` code except where
marked `[memory]` (backend runtime facts). The agent reads this before triage and
**must still verify the cited file/line against current code** — do not fix from a
pattern alone.

## Cross-repo boundary — how to jump from a frontend symptom to the backend origin
The pvs-ng frontend calls the Grails backend at **string endpoint paths**. To
cross the boundary, grep the controller name in `pvsignal`:
- `aggregateCaseAlertRest/fetchFieldsSpecification` → grid column spec
- `queryRest/getAllQueryOperators`, `queryRest/getColumnOperators` → filter operators
- `api/fetchApplicationConfig` → app config blob
- `exportJob/status`, `exportJob/*` → export/polling
Base URL is injected at runtime via `pvs-ng/src/env.js` (`window.__env`), default
`http://localhost:7171/signal/` — **not** `environment.ts`. Response envelope is
`ApiResponse<T> = { resultCode, resultStatus, resultMsg, data }`; services
`map(res => res.data)`. `error.interceptor.ts`: 401→login, 302→logout.

## Config shape-drift: "frontend can't read config X / wrong shape"
`origin →` the backend getter's return type, NOT the Angular component.
Grails `render ... as JSON` serializes a Groovy `List`/array/`Set` as a JSON
**array**. If the frontend types the field as `string` and calls `.split()`/
`.match()` on it, it breaks on a real value.
- Highest-risk homes in pvs-ng: `core/services/app-config.service.ts`
  (`BehaviorSubject<any>` from `api/fetchApplicationConfig` — no interface, so any
  scalar→array change is silently untyped) and
  `shared/modules/alert-details/interfaces/column-config.interface.ts`
  (`ColumnConfig.data: string | null`, string-`.match()`ed in `mapColumnsFromAPI`).
- **Rule:** check the backend getter's actual return type in the Grails controller
  before trusting an RCA that says "space-separated string." A `List`/`split()`
  return == JSON array on the wire == the Angular model must be typed as array.

## Grid "processing bar keeps showing" after an error
`origin →` the grid ajax error handler in
`pvs-ng/src/app/shared/modules/alert-details/models/alert-details-handler-service.model.ts`.
Its `catchError` shows a toast and returns `EMPTY`, so the DataTables `callback`
(fired only in `onTableApiResponse`) never runs → the DataTables **processing
spinner spins forever** on any backend 500. Useful when a ticket reports
"processing bar keeps on showing" alongside an error toast. Also check that error
branches reset any `LoaderService.hideLoader()` / local `loading` flag.
NOTE: this is SPECIFIC to that grid handler — many other `catchError→EMPTY` sites
DO reset their busy flag + toast, so don't assume every EMPTY hangs; check the
actual handler on the failing path.

## Grid shows wrong columns / types / operators
`origin →` server-driven config from the backend (the primary alert-details grid
gets columns/`filterType`/operators from `fetchFieldsSpecification` /
`getAllQueryOperators`), consumed in
`pvs-ng/src/app/shared/modules/alert-details/alert-details.component.ts`
(`mapColumnsFromAPI` → `patchDtConfigWithColumns`). Fix the server spec, not the
component — UNLESS it's an auxiliary table, whose columns ARE hardcoded in
`pvs-ng/src/app/columns-configs/*.constant.ts`. Check which grid first.

## Signal feature bugs may be backend-only right now
The `signal` route is **commented out** in `pvs-ng/src/app/app.routes.ts` — the
frontend signal feature is scaffolded but not wired. A "signal" ticket is likely a
backend (`pvsignal`) issue; don't hunt a live Angular signal screen that isn't routed.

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
is the separate **Oracle** datasource. Query the right one before concluding an RCA.

## Alert visible/editable to the wrong users  [memory]
`origin →` two sharing layers (config vs exec-config). `listConfig` uses
`user_exconfiguration_sql`; `IsShareWithAccess` is a role flag, not per-alert
access. Often a config-layer bug, not a code bug.
