
MULTI-TENANT RELEASE (7.6+) — work through this checklist before concluding:
  1. Background work: if the failing path runs in an event subscriber, executor, Quartz job
     or any worker thread, TenantContext is NOT inherited there and falls back to
     DEFAULT_TENANT_ID. Check the publish side tags the tenant (TenantContext.tagTenant) and
     the handler restores it (TenantContext.withPayloadTenant), like ConsumerService does.
  2. Caches: is the region per-tenant or global (CacheConstants isMultiTenant)? A global
     index resolved against a per-tenant region, or a tenant region that was never warmed,
     yields null for data that exists.
  3. Row-level security is fail-closed: with no tenant set, RLS tables return ZERO rows and
     NO error. Read evidence with `evidence pg --tenant -99999` (all tenants) or
     `--tenant <id>`, and compare tenant_id across related rows (wrong-tenant stamping).
  4. "Works at Organization level but not for tenants" means a tenant-scoping difference:
     tenant-stamped rows, per-tenant cache, or config overlays (ConfigStateService).
  5. A fix that touches tenant handling needs a test that runs as a NON-default tenant (e.g.
     3L) and asserts that tenant; put "tenant" in its name and list it in
     verification.new_tests. A test that passes under DEFAULT_TENANT_ID proves nothing —
     without one the PR opens only as a draft.
  6. Rows already stamped with the wrong tenant are NOT repaired by a code fix: say so in
     preventive_action and describe the data correction needed (never run it yourself).
  Logs show the request tenant: TenantContextInterceptor "moved session tenant null -> N".
