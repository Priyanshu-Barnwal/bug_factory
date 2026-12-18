# PVR learned patterns (machine-authored — review & prune)

Appended automatically by PVR Bug Factory when a run finds a reusable
symptom→origin pattern. Each entry names its source ticket and date. These are
AGENT-PROPOSED leads: strong, but still verify against current code before
fixing from them. Delete anything that proves wrong.

The three entries below are not machine-authored — they are migrated from the
old `ai_bug_factory` pipeline's `knowledge_base/WORKFLOW_RULES.md` (real incident
learnings from 2026-07-27), preserved here in this engine's format so that
institutional memory survives the pipeline rewrite. New entries append below them.

## Case-count click → 500 error: origin was the crosstab renderer, not a missing null-guard   <!-- learned:pvr-105596-crosstab-server-error -->
_Migrated from PVR-105596 · originally logged 2026-07-27_

**Applies when:** a ticket reports a generic "Server Error" on clicking a case
count / drill-down link, especially anywhere a crosstab or data-tabulation view
is involved.

The correct root cause was `AdvancedReportViewerController` plus the
crosstab/data-tabulation GSP/JS rendering logic — **not** whatever controller
first appears in a quick grep for "case count." The failure mode that made this
hard to fix the first time was purely mechanical (a pipeline stage never fetched
the actual controller/rendering files before writing the fix). Running with full
file access in one coherent session removes that specific failure mode, but the
underlying lesson still applies: when an RCA (yours or a human's) names a
specific controller/template, open and read that exact file before writing the
patch — don't fix from the name alone or from a similarly-named neighbor.

---

## Email/report-template i18n bug spans five files across service + message bundle + GSP layers   <!-- learned:pvr-30641-email-template-i18n -->
_Migrated from PVR-30641 · originally logged 2026-07-27_ ("[JNJ-1040] Update default Email template")

**Applies when:** a ticket is about report/email template text, default content,
or a translated (`messages_ja.properties`-style) string being wrong.

The real fix surface spanned `EmailService.groovy`, `ReportExecutorService.groovy`,
`IcsrProfileAckService.groovy`, both the base and locale-specific message-bundle
files, and three GSP partials (`_report.gsp`, `_deliveryReport.gsp`,
`_reportRequest.gsp`). A message-bundle key rarely has just one caller — before
changing or removing one, grep for every reference to it across service and GSP
layers, not just the one call site the ticket happens to describe.

---

## A centralizing refactor is not automatically "the root cause is fixed"   <!-- learned:pvr-106190-refactor-vs-fix -->
_Migrated from PVR-106190 · originally logged 2026-07-27_

**Applies when:** an RCA's corrective action calls for **broadening/aligning**
some rule (e.g. an editability/sharing/authorization rule) with a described
intended behavior, and the fix instead **centralizes** the existing rule into one
place without actually changing what it allows.

That distinction matters: centralizing an existing rule into a single location is
a `refactor_only` or `partial_root_cause_fix`, not a `root_cause_fixed`, even
though it's safe, well-tested, and shipped (as PR #15404 in the original
incident). State explicitly, in the exit JSON's `fix.classification` /
`fix.deferred_explanation` and in the PR, exactly what changed vs. what the
corrective action asked for — never describe a scope-narrower refactor as *the*
fix when it isn't one. This is exactly the case the `fix.classification` field
in the exit schema exists to catch.

---


## Group-inherited roles silently dropped on public APIs: the interceptor authorizes before any tenant context exists   <!-- learned:public-api-interceptor-authorization-outside-tenant-context -->
_Learned from PVR-107192 · 2026-08-21 · confidence 0.70 · route B_

**Applies when:** A ticket reports that user-group / role inheritance, sharing, or any group-level configuration is ignored while the equivalent direct per-user assignment works; or any 'User not authorized' / empty-list / zero-rows symptom on a /public/api/** or other server-to-server endpoint that carries a token instead of a session. Also whenever adding or reviewing an authorization check inside a Grails interceptor that touches PVUSERGROUPS_*, or any table whose tenantId is mapped 'insertable: false, updateable: false'.

When a PVR ticket says 'roles assigned to a user GROUP are not inherited, but assigning the role directly to the user works', do not look for a bug in the role-merging code -- User.getAuthorities() (User.groovy:188-198) already merges UserRole with UserGroup.fetchAllAuthorityByUser. Look at TENANT SCOPING instead, because the two halves of that merge are scoped differently: UserRole -> PVUSERS_ROLES has NO tenantId column and is always visible, while UserGroup/UserGroupUser/UserGroupRole -> PVUSERGROUPS_* carry a DB-populated TENANT_ID enforced by the Oracle VPD context. Any code path that evaluates roles without a resolved tenant therefore sees direct roles and silently loses group roles -- which reads exactly like 'inheritance is broken'. The classic trigger is a public/server-to-server API: with no HTTP session, RxTenantResolver.resolveTenantIdentifier() swallows TenantNotFoundException and returns DUMMY_TENANT = -1, and TenantVpdContextUtil.resolveTenantId() only null-checks despite documenting 'Valid tenantId = non-null AND > 0', so -1 reaches PKG_MART_SET_CONTEXT.SET_CONTEXT and filters every tenant-scoped table to zero rows. Structural lesson that generalizes beyond ICSR: interceptors run BEFORE controller actions, so an interceptor that authorizes by reading tenant-scoped tables must establish the tenant itself (Tenants.withId(header) { withNewSession { ... } }) -- it cannot inherit the scope the action sets up later. In pvreports the request tenant is the X-TENANT-ID header, and TenantInterceptor validates it but does NOT set the GORM tenant. Also note two live doc/code mismatches in this area worth distrusting: TenantVpdContextUtil's '> 0' rule is unimplemented, and TenantAwareConnectionProvider's javadoc claims clear-on-release while only getConnection() is overridden.

**Evidence (PVR-107192):** PVR-107192. The screenshot string 'User not authorized to view this page' is messages.properties:5545 (icsr.public.api.user.unauthorized), whose only non-migration usage is PublicICSRAPIInterceptor.groovy:52 -- that single grep pinned the failing path to the public API and ruled out the in-app @Secured path (which renders the different messages.properties:1185). Scoping asymmetry: UserRole.groovy mapping :107 (PVUSERS_ROLES, no tenantId) vs UserGroupUser.groovy:15,117 and UserGroupRole.groovy:11,104 (PVUSERGROUPS_*, 'tenantId column: "TENANT_ID", insertable: false, updateable: false'). Dummy tenant: RxTenantResolver.groovy:25-28. Unenforced contract: TenantVpdContextUtil.groovy:106-107 doc vs :119-123 code. Intended pattern the interceptor omitted: PublicIcsrRestController.groovy:98,120 (Tenants.withId(request.getHeader('X-TENANT-ID')) { User.withNewSession { ... } }) and TenantInterceptor.groovy:26-39 (validates the header without setting the tenant). allTenant sentinel -99999 at application.groovy:1484. Caveat for future runs: User.getAuthorities():191-195 falls back to user.defaultTenantId, so this bug only manifests when the user's default tenant is null or differs from the request tenant -- check that DB column before declaring the diagnosis complete.

---

## PVCM ICSR screen latency: the pvreports endpoint is thin, the cost is in pva mart objects that are not in this repo   <!-- learned:icsr-screen-slowness-origin-is-pva-mart-not-pvr-groovy -->
_Learned from PVR-107191 · 2026-08-21 · confidence 0.72 · route B_

**Applies when:** A pvreports ticket reports slowness, timeouts, spinners, or intermittent automation/OQ failures (as opposed to a wrong value or an exception) on the ICSR tracking screen or any /public/api/icsr/** endpoint; or more generally whenever a ticket's symptom list spans multiple RxLogix applications, or a ticket is titled 'environment slowness'. Also applies to any perf ticket touching IcsrCaseTracking or IcsrCaseInfo, since neither maps to a table pvreports owns the DDL for.

When a ticket reports slowness (not a functional error) on the PVCM ICSR tracking screen, resist localizing it in pvreports Groovy. The screen is a PVCM page but every data/action call is a pvreports public API (UrlMappings.groovy:149-204 -> PublicIcsrRestController, guarded by interceptor/PublicICSRAPIInterceptor.groovy matching /public/api/icsr/*). Those actions are thin: loadIcsrSubmissionForm (PublicIcsrRestController.groovy:1293-1372) does two mart reads per case and everything else is in-memory enum work. The real cost sits in `pva` objects whose DDL/PL-SQL is NOT in this repo -- the wide Oracle view vw_e2b_case_tracking_details (IcsrCaseTracking.groovy:76-79, 73 columns, 4-column composite id, hit by every findByProcessedReportId) and PKG_E2B_PROCESSING.P_UPDATE_E2B_STATUS (ReportExecutorService.groovy:3567, also :3290). Two reusable techniques. First, a duration sanity check: both the default and pva Hikari pools set socketTimeout = 120000 with enableQueryTimeouts = false (application.groovy:1039-1041, 1065-1067), so ANY single JDBC call caps at ~120 s -- a reported wait longer than that cannot be one slow query and must be multiple sequential calls or a non-JDBC bottleneck. Second, a scope test that beats guessing: enumerate every slow step the ticket lists and ask which application serves each. If some steps are PVCM-only (login, Full Case Entry, Case List) and only some are pvreports-served, no pvreports defect can explain the set and the answer is shared infrastructure. Finally, always read the URL bar in attached screenshots -- a '-dev' hostname on a formal OQ/ValPack run is itself the finding, and beats any amount of code reading.

**Evidence (PVR-107191):** PVR-107191. Attachments pinned the environment before any code was read: image-20260818-111157.png / -111311.png show pvcmng-dev.safety-np.rxlogix.com/icsr with an empty Submit modal spinning 15:30->15:33, and image-20260819-073442.png shows a second tab to pvr-dev.safety-np.rxlogix.com -- both DEV-tier hosts serving a formal OQ run whose tenant is RSP Val1. Scope test: of five reported slow steps, three (PVCM login, Full Case Entry, Case List search/open) contain no pvreports code, and the reporter's own comment listed PVCM_SERVICE, PVCM_ADMIN, PVR_DB_APP and PVR_WEB_APP all on the single shared service pvdh01-val.safety-np.rxlogix.com:1521/PVDHVAL. Code reading confirmed the pvreports actions are thin (PublicIcsrRestController.groovy:1293-1372; in-memory helpers at IcsrCaseTrackingService.groovy:569-577 and ViewHelper.groovy:671-682) with no loop/sleep/retry/lock. Duration arithmetic: observed 180 s and ~540 s vs the ~120 s socketTimeout cap. Verified amplifiers worth a separate ticket, NOT this one: findIcsrCaseTrackingBy called inside caseData.each{} at :1331-1337 (2 mart queries per case, N+1); the full 73-column entity hydrated only for dueDate at :1336 then discarded when bulk is true at :1359; and the same view queried three times per single-case submit (:1512, :1543, :1595). Unrelated but verified in passing: build.gradle:744 has `test { enabled = false }` committed at HEAD, so ./gradlew test on this branch reports BUILD SUCCESSFUL with :test SKIPPED.

---

## 'Stuck' on a large list import: bulk DML built as one anonymous PL/SQL block with a literal INSERT per row   <!-- learned:bulk-dml-as-plsql-block-caps-list-size-and-hard-parses -->
_Learned from PVR-107185 · 2026-08-21 · confidence 0.82 · route A_

**Applies when:** A pvreports ticket reports slowness, hanging, a spinner or 'stuck' (not a wrong value and not an exception) while saving or importing a large list - case lists, table lists, ID lists, filter values - especially into GTT_FILTER_KEY_VALUES / GTT_REPORT_INPUT_PARAMS on the pva datasource. Also applies whenever reviewing any code that concatenates DML in a loop, and whenever a ticket asks 'how many X can we import', since that question usually means no product-level cap exists and some engine limit is acting as one.

When a pvreports ticket says a large list import is 'stuck' or 'hangs' with NO exception in the log, look for bulk DML assembled as concatenated SQL text rather than for a hang, a lock or a missing index. The tell is a StringBuilder accumulating one literal 'INSERT INTO ... VALUES(...)' per element, executed as a single `sql.execute("BEGIN " + sb + "END;")`. Cost is linear in element count because Oracle hard parses every statement in the block separately, and it silently caps the feature's capacity at Oracle's PL/SQL unit-size limit even when the product defines no limit at all (check for the absence of a cap: no maxPostSize override, no validator, no limit in the GSP - that absence means the ceiling is Oracle's, not the product's). Fix with one parameterized `Sql.withBatch(n, "INSERT ... VALUES (?, ?)")`. Two non-obvious safety points when the target is a session-scoped GTT: the batch MUST run on the same Sql instance/Connection, and Groovy's Sql.closeResources(Connection) (Sql.java:4512-4521) only closes when dataSource != null - so a Sql constructed from a Connection is NOT closed by withBatch and the GTT session survives for the stored-proc call that follows. Also: a method that logs only 'Started' and 'End' INFO markers around bulk work gives you a wall-clock gap but no row count - add both when you touch such code, so the next perf report arrives with a measurement. Finally, do not let a high-volume unrelated error dominate triage: in this ticket 2,403 ORA-00904 lines from a different service filled the log and had nothing to do with the reported symptom.

**Evidence (PVR-107185):** PVR-107185. Attached server log from host 404fe4f576bd pinned the method before any code was read: BalanceMinusQueryService.initializeGttTablesForBMQuery 'Started' (line 55) 14:04:34,044 -> 'End' (line 112) 14:07:09,706 = 2m35s with no exception, repeated 14:12:32 -> 14:14:53 on the user's retry. Origin code at BalanceMinusQueryService.groovy:86 (and :92, :97) appended one literal INSERT per case number into a StringBuilder, executed at old line 107 as `sql.execute("BEGIN " + insertGttFilterQuery + "END;")` - ~3 MB / 30,000 statements at 30K cases. No cap anywhere: no maxPostSize override in grails-app/conf, no size validator, none in _bmQuerySection.gsp:72. Connection safety confirmed in groovy-sql 4.0.33 sources: Sql.java:4512-4521 closeResources(Connection) closes only when dataSource != null, and this Sql wraps utilService.getReportConnection() (UtilService.groovy:63-88, which sets p_set_context and TenantVpdContextUtil.setVpdContext). Deferred second cost on the same request, verified by reading but not measured: BalanceMinusQueryController.groovy:266-296 per-child IncludeCase.get(id).delete() plus a 30K-element toString() into params whose oldIncludeCases/oldExcludeCases keys are never read anywhere in the codebase, then 30K re-inserts through an indexed List (all-delete-orphan, @CollectionSnapshotAudit) at hibernate.batch_size = 5 (application.groovy:423). Also re-confirmed at this HEAD: build.gradle:744 has `test { enabled = false }` committed, so ./gradlew test reports BUILD SUCCESSFUL with :test SKIPPED unless flipped.

---

## Bare '403 Forbidden' on save of SQL-bearing form -> WAF, not pvreports   <!-- learned:bare-403-on-save-is-waf-not-app -->
_Learned from PVR-109367 · 2026-11-27 · confidence 0.85 · route B_

**Applies when:** Ticket shows an unstyled 403/'Web page blocked' page after a save/update, especially when it works in DEV but not VAL/PROD and the payload contains SQL keywords.

pvreports never renders a bare 403 body: UrlMappings maps 403 to ErrorsController.forbidden(), which redirects to the Referer/dashboard with flash 'error.403.message'. A plain white '403 Forbidden' page after saving a template/query/config whose fields hold SQL or SQL-like text (custom expressions, 'not ...' values) means the perimeter WAF blocked the POST. Route to DevOps for a WAF exception; do not patch the app.

**Evidence (PVR-109367):** PVR-109367 screenshot image-20261110-155130.png (bare 403 on /reports/template/update) vs UrlMappings.groovy:19 + ErrorsController.groovy:9-17; DEV audit log shows the same update succeeding; same class as DITP-226277/PVR-109567.

---

## Role change with no audit trail -> join tables unaudited; SCIM/import write them directly   <!-- learned:role-change-no-audit-join-tables-unaudited-scim -->
_Learned from PVR-109787 · 2026-11-27 · confidence 0.62 · route B_

**Applies when:** Ticket says user roles/groups changed with no audit entry, especially when the user was created by 'PVR System User' (SCIM/automated provisioning).

pvreports role/membership audit is synthesized from HTTP form params in User/UserGroup.appendAuditLogCustomProperties; UserRole/UserGroupRole/UserGroupUser are not auditable. Any non-UI writer (SCIM repositories, Excel import, seed copy) changes effective roles with no audit. Group membership changes are logged under Entity=User Group, not User. AuditLogConfigUtil.logChanges bypasses appendAuditLogCustomProperties, so it is safe for explicit audit.

**Evidence (PVR-109787):** PVR-109787: User.groovy:265-290, UserGroup.groovy:188-223, UserGroupUser.groovy (no auditable), ScimGroupRepositoryImpl.patch add/remove UserGroupUser; screenshot shows only 'Record Created' by PVR System User; javap of RxAuditLogListener shows appendAuditLogCustomProperties only in onPostInsert/onPreUpdate.

---