# PV Case Management (PVCM) — product knowledge (seed)

Source: the PVCM Bug Factory's `product_profile.py` (STACK_SUMMARY, PROMPT_LORE, FEATURE_CODE_MAP),
copied unchanged on 30-Nov-2026. Owner: the PVCM factory team. Verify against current code.

## Stack
PVCM is RxLogix's pharmacovigilance case-intake product. Backend: the `pvintake` repo — Grails/Groovy multi-module gradle build; the module under fix is `intake-service` (controllers/services/domain under grails-app/, shared code in pvi-common). Frontend: a separate Angular repo (paths prefixed `angular:`). Database: Oracle with VPD row-level security. Bug tickets use the PVCM JIRA project.

## Domain notes
PVCM DOMAIN NOTES (treat as ground truth about this codebase):
- Multitenancy: per-tenant isolation via TenantContextHolder.setTenantId(...)
  plus Oracle VPD policies. Code that touches data across a tenant/async
  boundary MUST set tenant context first; a missing setTenantId typically
  surfaces as a null lookup (VPD silently hides rows), not as an error.
- Configuration layering: global defaults live in all_config_property
  (ConfigProperty domain); per-tenant overrides live in Tenant_app_config
  and TAKE PRECEDENCE. A behavior differing per tenant usually means a
  Tenant_app_config override, not a code path difference.
- Code lists / reference data are cached in Redis and loaded at boot; load
  ORDER matters (derived lists must load after their source list is in
  Redis). Stale or misordered loads look like missing reference data.
- Cross-product messaging uses the PVCM_APP_MESSAGE_QUEUE table
  (LMMessageQueue) with insert -> job -> consumer flow; cleanup jobs
  emptying the table is normal, not data loss.
- Environments differ by is_mt (multitenant) and is_siab flags — both
  change intake-service code paths; check them before assuming a repro.
- E2B intake: inbound ICSR XML flows through E2B queue consumers and
  E2BCaseService into case creation; failures often surface as generic
  "Case creation failed - unknown exception" wrapping the real cause.

## Feature → class map (curated seed)
- case save: CaseService, CaseDao
- case intake: CaseService, CaseDao
- e2b import: E2BCaseService, E2BQueueConsumerService
- e2b intake: E2BCaseService, E2BQueueConsumerService
- attachment: AttachmentService, FileStorageDao
- import data: ImportDataService
- mart: PVMartService
- localized data: LocalizedCaseData
