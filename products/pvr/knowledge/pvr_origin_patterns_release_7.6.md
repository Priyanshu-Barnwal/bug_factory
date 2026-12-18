<!-- extends: pvr_origin_patterns.md -->
# From developer memory — release_7.6 line (loaded for 7.6.x bases)

Rules: each entry is a LEAD, not evidence. Before an RCA or fix rests on it, open the cited code on the ticket's own branch and run its **Verify** step. Line numbers drift: re-grep the method or string. "Branches" = where the code was checked on 2026-11-30 (fixed / faulty / n/a).

## — Origin patterns —

## Report shows "no data" on screen but the export has data → output cached from a still-running ReportResult   <!-- seed:in-progress-report-cached-empty-output -->
**Symptom:** The on-screen report is empty forever, while XLSX/PDF downloads contain data.
**Origin:** `ReportController.show` rendered, and cached an empty file, from a ReportResult that was still SCHEDULED or GENERATING (reached through a calendar link mid-run). Fix: `ReportResult.hasPendingExecution()` guard plus a calendar status filter. 7.6 `ReportController.groovy:228`, `ReportResult.groovy:126`. 7.1.3: guard absent.
**Applies when:** The report was opened while it was still running, and the cached file is empty but non-zero.
**Evidence:** PVR-107273 PR #15702 (88fce562b1, release_7.1.4).
**Verify:** On branches without the guard, existing stale cache files must be cleared by hand. Cache freshness checks were deliberately rejected.
**Branches:** VERIFIED-7.6 (fixed); 7.1.3 n/a (fix not present).

## Interactive CLL headers show the English "(J)" label while XLSX/PDF show Japanese → label logic duplicated   <!-- seed:interactive-cll-j-label -->
**Symptom:** In the interactive viewer, CLL column headers show an English "... (J)" label.
**Origin:** The export label logic was inline in `SpecificReportTypeBuilder.createColumn`. It is now shared as `src/main/groovy/com/rxlogix/util/ReportFieldColumnLabel.groovy:11` and used by `TemplateService.getInteractiveColumnLabel` (7.6 `:1627`).
**Applies when:** The interactive view and the export disagree on labels or locale.
**Evidence:** PVR-108308 PR #15705 (66648f6e3a).
**Verify:** DTAB grouping headers in the interactive view may still be unswitched (open item in the note).
**Branches:** VERIFIED-7.6 (fixed); 7.1.3 n/a (class absent).

## VAPT "Java deserialization" (POST application/x-java-serialized-object → 500) → data-binding failure, not deserialization   <!-- seed:serialized-content-type-500 -->
**Symptom:** A scanner posts a serialized-object content type to `/api/...` and gets a 500.
**Origin:** No `ObjectInputStream` on the request path. `RestfulController` binding fails on an unknown MIME type. Fix: `src/main/groovy/com/rxlogix/security/JavaSerializedContentFilter.groovy:22` (denylist → 415), registered in `grails-app/conf/spring/resources.groovy:627` (7.6).
**Applies when:** Content-type based findings that claim RCE.
**Evidence:** PVR-108765, c50b1a89e8.
**Verify:** Confirm the filter is registered on the deployed branch. It is absent on release_7.1.3.
**Branches:** VERIFIED-7.6 (fixed); 7.1.3 n/a (filter absent).

## 7.6 upgrade startup hangs in GC during Liquibase → GORM migration loads every executed ICSR profile config   <!-- seed:migration-oom-gorm-list-all -->
**Symptom:** The app never finishes starting during a 7.6 upgrade. The heap is full inside `GORM.groovy` changesets.
**Origin:** `grails-app/migrations/GORM.groovy`. The old changeset `202605211200-1` did `list()` of all ExecutedIcsrProfileConfiguration, and `-3/-4` ran a full scan per country. They were replaced by chunked SQL (`forEachExRconfigChunk` `:56`, used `:152`) and index changelogs.
**Applies when:** Upgrade or migration hangs or OOMs on large customer schemas.
**Evidence:** PVR-109136 PR #15976 (changesets 202611031300-1/-3/-4).
**Verify:** Check the DATABASECHANGELOG for which ids ran. `grailsChange` checksums are constant, so body edits do not invalidate them.
**Branches:** VERIFIED-7.6 (fixed); 7.1.3 n/a.

## Fixed-template report fails "Only a type can be imported. org.apache.commons.lang.StringEscapeUtils resolves to a package" on 7.6 → DB-stored JRXML imports the removed commons-lang 2   <!-- seed:jrxml-commons-lang2-import -->
**Symptom:** On 7.6, opening a report from an older imported or seeded fixed template (J-SADR, EPPV, ResD…) fails with JRException compiling the JRXML.
**Origin:** 7.6 excludes commons-lang 2 (`build.gradle:89`, removal note `:804`). An old JRXML stored in the DB that still has `<import ... org.apache.commons.lang.StringEscapeUtils>` cannot compile. 7.6 provides `src/main/groovy/com/rxlogix/util/LegacyStringEscapeUtils.java:24`. 7.1.3 still ships `commons-lang:2.6.rx1` (`build.gradle:128`) and its repo JRXMLs still import it (`grails-app/conf/jrxml/EPPV.jrxml:17`, `J-SADR Form 2_Non_Split.jrxml:22`), so this only bites after moving to 7.6.
**Applies when:** JRXML compile errors that name a `commons.lang.` class after a 7.1→7.6 move.
**Evidence:** PVR-109796 PR #16445 (customer-extension 7.6 branch). Removal came from PVR-107589 c6e7dfc022.
**Verify:** Inspect the stored `fixedTemplate` JRXML. The data fix is to re-upload the shipped JRXML.
**Branches:** VERIFIED-7.6; 7.1.3 n/a (lang2 still on classpath).

## 7.6 startup fails ORA-00942 in the VPD grant changeset → PVD_MT_OBJECT_LIST lists tables the app has dropped   <!-- seed:vpd-grant-dropped-table-objlist -->
**Symptom:** Liquibase fails at the VPD apply/grant changeset with ORA-00942.
**Origin:** `grails-app/migrations/2026-04-14-apply-vpd-policy-and-enable.groovy` loops `SELECT TABLE_NAME from PVD_MT_OBJECT_LIST WHERE MODULE_NAME='PVR'` and runs `GRANT SELECT` with no existence check (7.6 `:16-19`; the changeset id is now `202611271108-1`, the note's `202610261200-1` was renamed). The app dropped the AI tables (`2026-11-04-PVR-67376-drop-ai-conversation-tables.groovy`), but the PVD object list still had them.
**Applies when:** ORA-00942 in a grant loop after the app and PVCM/PVD builds drift apart.
**Evidence:** Resolved by deleting the stale PVD_MT_OBJECT_LIST rows (DB). Code hardening is not done.
**Verify:** Compare `PVD_MT_OBJECT_LIST` with `USER_OBJECTS`.
**Branches:** VERIFIED-7.6 (faulty loop); 7.1.3 n/a.

## Startup fails ORA-02296 on changeset 202605152-ai-conversation-tenantid-default-on-null → existing NULL TENANT_ID rows   <!-- seed:ai-conversation-default-on-null-ora02296 -->
**Symptom:** Liquibase fails with ORA-02296 at `2026-05-13-ai-conversation-tables.groovy::202605152-ai-conversation-tenantid-default-on-null`.
**Origin:** Oracle `DEFAULT ON NULL` adds an implicit NOT NULL, which fails if AI_CONVERSATION already has NULL TENANT_ID rows (for example, the column was made nullable outside the changelog). 7.6 `grails-app/migrations/2026-05-13-ai-conversation-tables.groovy:136`. 7.6 later drops the table (`2026-11-04-PVR-67376-drop-ai-conversation-tables.groovy`).
**Applies when:** ORA-02296 on any `DEFAULT ON NULL` changeset over existing data.
**Evidence:** Unblocked in an environment by backfilling TENANT_ID (from RPT_RESULT through REPORT_RESULT_ID, then single-tenant users). The precondition code fix was not committed.
**Verify:** `SELECT COUNT(*) FROM AI_CONVERSATION WHERE TENANT_ID IS NULL`. Do not filter on IS_DELETED, because that column is added later in the same changelog.
**Branches:** VERIFIED-7.6; 7.1.3 n/a.
