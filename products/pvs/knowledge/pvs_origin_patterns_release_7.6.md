<!-- extends: pvs_origin_patterns.md -->
# PVS 7.6 origin patterns — multi-tenancy (added to the default KB for release_7.6+ runs)

7.6 introduced multi-tenancy: tenant-stamped rows, Postgres row-level security (RLS),
per-tenant cache regions and tenant propagation for async work. These patterns were confirmed
on real 7.6 tickets. As with the default KB, **verify the cited code against the current branch**
before fixing from a pattern.

## Async work lands in the default tenant → "entry not created" / data invisible to tenants
**Symptom:** an action succeeds for a tenant user, but its side effect (history row, activity,
audit) never shows up for that tenant, or shows up only at Organization level.
**Origin:** the side effect is written by an event subscriber, executor or job. TenantContext is
NOT inherited by worker threads, so the write is stamped DEFAULT_TENANT_ID (9999999 on
75freshsiab-bqa) and RLS hides it from the tenant.
**Fix shape:** tag the tenant when publishing (`TenantContext.tagTenant(...)`) and restore it in
the subscriber (`TenantContext.withPayloadTenant(event)`), as the other ConsumerService
handlers do. If the handler re-reads rows the publisher is still writing, publish after commit.
**Evidence:** PVS-105390 (PR #20881): every `alert_level_status_history` row had tenant 9999999
while its alert was tenant 3/4.

## Per-tenant cache region not warmed → null for data that exists ("fails for every tenant, works at Org")
**Symptom:** a screen fails for every tenant user (often a 500 behind "Loading…") but works at
Organization level; the log shows `NullPointerException: Cannot get property '<x>' on null object`
after `CacheService … No user found for given name`.
**Origin:** a GLOBAL index (e.g. `pvUserNameToIdCache`) returns an id that is then looked up in a
PER-TENANT region (e.g. `pvUserIdCache`) that is cold for that tenant, so the lookup is null.
Check the region flags in `CacheConstants` (`isMultiTenant`). The failure stops by itself once
the tenant region is warmed, so "works now" does not mean fixed.
**Fix shape:** read-through on a tenant-region miss, plus null-safe dereferencing so one row
cannot fail a whole list.
**Evidence:** PVS-105163 (PR #20890), 28 Sept 2026 on 75freshsiab-bqa; the same NPE also broke
Aggregate alert details and the validated-signal page.

## RLS is fail-closed: zero rows and no error when no tenant is set
**Symptom while debugging:** a query against an RLS table returns 0 rows although the data exists.
**Origin:** `pvs_web_app.f_tenant_security(tenant_id)` returns FALSE when `pvs.tenant_id` is
unset; only the sentinel `-99999` sees every tenant.
**How to read evidence:** `evidence pg --tenant -99999` (all tenants) or `--tenant <id>`. Compare
`tenant_id` across related rows to spot wrong-tenant stamping. The same trap applies to app code
that queries on a thread with no tenant bound.

## Wrong-tenant data survives the code fix
A fix stops NEW rows from being stamped with the wrong tenant; existing rows stay wrong (PVS-105390:
6 history rows; PVS-104900: saved views with the wrong alert type). Say so in preventive_action and
describe the data correction. Never run it.

## Tests that pass under the default tenant prove nothing about tenant handling
Unit specs default to DEFAULT_TENANT_ID, so a tenant test can pass with no tenant logic at all
(caught in the #20881 audit). Run the test as a real tenant (e.g. 3L) and assert that tenant
reaches the write or the event.

## Shared bounded executors
`aggregateOnDemandTaskExecutor` (12 threads + 250 queue) is shared. A per-row fan-out over a large
result set is rejected (`TaskRejectedException` → HTTP 500), and worker threads also lack tenant
context. **Evidence:** PVS-104671 (PR #20885): ADMC export of 2,693 Event Group rows.

## Reading the request tenant from logs
`TenantContextInterceptor … moved session tenant null -> N from the client-asserted X-TENANT-ID`
shows the tenant behind a request; correlate it with the ERROR on the same exec thread.
