<!-- extends: pvr_origin_patterns.md -->
# From developer memory — release_7.1.3 line (loaded for 7.1.3.x bases)

Rules: each entry is a LEAD, not evidence. Before an RCA or fix rests on it, open the cited code on the ticket's own branch and run its **Verify** step. Line numbers drift: re-grep the method or string. "Branches" = where the code was checked on 2026-11-30 (fixed / faulty / n/a).

## — Origin patterns —

## ROD drill-down bulk case-number filter plus search returns 0 rows → unqualified CASE_NUM is ambiguous and the error is swallowed   <!-- seed:rod-bulk-casenum-ambiguous-column -->
**Symptom:** Reason-of-Delay drill-down with several `;`-separated case numbers returns no rows. No error is shown.
**Origin:** `grails-app/services/com/rxlogix/TemplateService.groovy`. The generated `UPPER(CASE_NUM) in (...)` matches columns in both DRILLDOWN_DATA and VW_PVR_LATE_CASE_PROCESSING. The fix qualifies it as `DD.CASE_NUM`. 7.6 `:2144` (fixed). 7.1.3 `:1778` (faulty).
**Applies when:** A ROD grid filter returns empty only for multi-value case-number input.
**Evidence:** PVR-106867 PR #15704 (port of PVR-105150 97c67fb90d).
**Verify:** Check the SQL log for ORA-00918. Case numbers are still concatenated into the SQL, so check injection-safety separately.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## Heap blow-up / OOM on ROD export of large reports → whole VW_PVR_LATE_CASE_PROCESSING loaded when rows > 5000   <!-- seed:rod-export-full-view-load -->
**Symptom:** A Reason-of-Delay export on a large report drives the heap to OOM (tens of GB). Double-clicking export makes it worse.
**Origin:** `grails-app/services/com/rxlogix/ReportExecutorService.groovy` `appendReasonOfDelayDataFromMart`. Above 5000 rows it runs `select * from VW_PVR_LATE_CASE_PROCESSING where FLAG_PRIMARY = 1`. 7.1.3 `:3954`, faulty line `:4002`. 7.6 `:4190` uses a batched key lookup (`:4242`, `collate` `:4249`).
**Applies when:** Memory or time scales with view size rather than report size on ROD exports.
**Evidence:** PVR-107683 PR #15746 (7.1.4). 7.6 was fixed separately by PVR-99900 b0e14994e1.
**Verify:** Grep the ticket branch for the `select * from VW_PVR_LATE_CASE_PROCESSING` fallback.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## Auto ROD run uses the wrong date window ("Yesterday" = next run's yesterday) → nextRunDate advanced before the window is computed   <!-- seed:autorod-window-next-run-date -->
**Symptom:** A scheduled Auto ROD processes the wrong date range.
**Origin:** `ReportExecutorService.insertAutoRODIntoGttValues`. `scheduleAutoROD()` moves `nextRunDate` forward, and then `getReportStartAndEndDate()` is evaluated. Fix: capture `scheduledRunDate` first and use `getReportStartAndEndDateForDate(scheduledRunDate)`. 7.6 `:4556`, `:4567`, `:4595/4599`. 7.1.3 `:4280`, `:4289`, `:4317/4321` (faulty).
**Applies when:** A relative date window on a scheduled job is off by one period.
**Evidence:** PVR-108033 PR #15701 (port of PVR-107293 114259f915).
**Verify:** Check the order of `scheduleAutoROD` versus the window calculation on the ticket branch.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## Auto ROD fails "ORA-06550 / ORA-00917 missing comma" for RCA SQL containing NULL → literal rewrite closed the string   <!-- seed:autorod-null-literal-ora00917 -->
**Symptom:** The Auto ROD job fails with ORA-00917 for any Query RCA custom SQL that contains `IS NULL` / `IS NOT NULL`, or for free text with an apostrophe.
**Origin:** `ReportExecutorService.insertAutoRODIntoGttValues`. `fixCustomSql` rewrote `null`→`'null'` inside an already-quoted literal. Fix: bind-parameter inserts through `insertGttReportInputParams`. 7.6 `:4649`, `:4687`. 7.1.3 `fixCustomSql` calls `:4329-4335` (faulty).
**Applies when:** ORA-00917 or ORA-06550 comes from a GTT_REPORT_INPUT_PARAMS insert that is built by string concatenation.
**Evidence:** PVR-108040 PR #15700.
**Verify:** Grep `fixCustomSql` on the ticket branch.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## Report Request list shows raw key "app.priority.CRITICAL" → JS i18n lookup without a name fallback   <!-- seed:report-request-priority-raw-i18n-key -->
**Symptom:** Custom priorities show as an i18n key in the Report Request list.
**Origin:** `grails-app/assets/javascripts/app/reportRequestList.js:127` (7.1.3) builds `'app.priority.' + data.toUpperCase()` with no fallback, and `$.i18n._` returns the key when it is missing. 7.6 renders the raw name (n/a).
**Applies when:** Any `'app.priority.' +` or similar dynamic key built for user-defined values.
**Evidence:** PVR-108063, commit 54cdf0e159 (bug branch). The fix is **not** on release_7.1.3.
**Verify:** Grep the ticket branch for dynamic i18n key builders without a fallback.
**Branches:** VERIFIED-7.1.3 (faulty); 7.6 n/a.

## PBRER/appendix generation fails "No such property: log" or a DB/lazy error → AppendixBuilder lacked @Slf4j and read lazy values after session close   <!-- seed:appendix-missing-log-lazy-load -->
**Symptom:** Report generation fails in the appendix (additional where clause) with `No such property: log`. The real error is a lazy-load or closed-session failure that gets hidden.
**Origin:** `src/main/groovy/com/rxlogix/dynamicReports/AppendixBuilder.groovy` `renderAdditionalQuery`. 7.1.3 `:127-129` reads `executedTemplate.queryExpressionValues` (lazy) and has no `@Slf4j`. 7.6 `:37` `@Slf4j`, `:157` uses `executedTemplateValueLists`.
**Applies when:** A template has an Additional Where Clause and the failure happens in the appendix or criteria rendering.
**Evidence:** PVR-108099 PR #15696 (b430e7bed1).
**Verify:** In specs, never stub `log` through metaClass. That is how the missing logger was hidden.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## Scheduled/emailed (Quartz) output NPEs on currentUser → user-dependent code reached from a job thread   <!-- seed:job-thread-null-current-user -->
**Symptom:** A non-case chart email or another job-driven output fails with an NPE. The same report works when run interactively.
**Origin:** `grails-app/services/com/rxlogix/TemplateService.groovy` `getDataFromReportResultData` (7.6 `:1735`, fallback `:1740` `currentUser?.preference?.locale ?: LocaleContextHolder.getLocale()`; 7.1.3 `:1387`, unguarded `:1396`).
**Applies when:** A failure happens only in scheduled or email delivery, and the stack touches `userService.currentUser`.
**Evidence:** PVR-108136 PR #15685 (port of PVR-93077).
**Verify:** Grep the stack's methods for unguarded `currentUser.` dereferences.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## Section "Save As" fails with a misleading "not yet executed" message → stale hidden id in #saveAsModal   <!-- seed:saveas-stale-hidden-id -->
**Symptom:** After a header "Save Report As", a later section Save As shows `dashboard.widget.report.not.yet.executed.message`.
**Origin:** `grails-app/views/report/_show.gsp`. The section button had no `data-id`, so the modal kept the configId from the previous use (`form.reset()` does not restore hidden inputs). 7.6 `:377` has `data-id="${params.long('id')}"`. 7.1.3 `:326` lacks it.
**Applies when:** A modal is reused across actions and a hidden id is set via `.val()`.
**Evidence:** PVR-108375 PR #15769 (9ead4ab4e6, ca5e9aee17).
**Verify:** Also check that the modal selectors are scoped to its own form. A page-wide `input[name='id']` clobbered other forms.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## List-page headers left-aligned while values are centred after a 7.x upgrade → global CSS `text-align: inherit` wins on specificity   <!-- seed:header-misaligned-global-css-inherit -->
**Symptom:** Library/list table headers are misaligned only on 7.x. The same page was fine on 6.x.
**Origin:** `grails-app/assets/stylesheets/application.css`: `.pv-caselist .pv-list-table thead tr th{text-align:inherit}` (7.6 `:1536`, 7.1.3 `:1459`) outranks the page's centring rule. The fix is a page selector that matches the global one, including `th.dt-ordering-asc/desc`. 7.6 `inboundCompliance/list.gsp:6`, `job/jobExecutionHistory.gsp:7`. 7.1.3: page fixes absent.
**Applies when:** Any "header alignment changed after upgrade" ticket.
**Evidence:** PVR-108467 PR #15741 (431a13caef, e51641ffe9). Verified in a static repro only.
**Verify:** Inspect the computed style in the browser.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## Re-running a case series overwrites the Spotfire analysis file (bookmarks lost) → unique-name check ignored the B_/U_ prefixes   <!-- seed:spotfire-file-overwrite-prefixed-titles -->
**Symptom:** A regenerated PVA/Spotfire file keeps the same name and replaces the earlier one.
**Origin:** `grails-app/services/com/rxlogix/spotfire/SpotfireService.groovy` `getUniqueName` compared plain names, but Spotfire stores `B_<name>`/`U_<name>`. 7.6 `:194`, `resolveUniqueName` `:212`. 7.1.3 `:150` (faulty). Callers: `ReportExecutorService` 7.6 `:715,762`, 7.1.3 `:628,674`.
**Applies when:** A Spotfire file collision or overwrite after a re-run.
**Evidence:** PVR-108477 PR #15888 (d678a2338d).
**Verify:** When backporting, port the method together with SpotfireServiceUniqueNameSpec.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## XLSX download / email of a multi-section report fails with ClassCastException String→Date → crosstab sets `isGranularity` on the shared params map   <!-- seed:shared-params-granularity-leak -->
**Symptom:** A report with a data-tab section that uses granularity, followed by a CLL section with a date column, fails in XLSX and email. Email may show "Can't overwrite cause".
**Origin:** `src/main/groovy/com/rxlogix/dynamicReports/reportTypes/CrosstabReportBuilder.groovy`. 7.1.3 `:305` writes `params.isGranularity` on the map that `createMultiTemplateReport` shares across sections. `SpecificReportTypeBuilder` (7.1.3 `:70`) then builds the next section's dates as strings, while the XLSX date formatter expects Date. 7.6 `:433` writes into `groupingColumnParams` instead.
**Applies when:** A section type breaks only in multi-section reports. Look for writes to shared params or shared statics.
**Evidence:** PVR-109252. Confirmed by a production trace and an offline repro (regression from PVR-99269 e8b1125f2e).
**Verify:** Grep `params.isGranularity =` on the ticket branch.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).
**Status:** fixed on release_7.6; open (no fix) on release_7.1.3.

## Report run fails "Non supported SQL92 token" or "ORA-00917 missing comma" for names containing `'` or `{X}` → unescaped template/destination name in the GTT insert   <!-- seed:unescaped-name-gtt-insert -->
**Symptom:** Report or NUPR generation fails within a second. The error is either the JDBC "Non supported SQL92 token" or `ORA-06550 … ORA-00917`. The template name or primary destination contains an apostrophe (for example "Women's") or `{INV}`.
**Origin:** `grails-app/services/com/rxlogix/SqlGenerationService.groovy` GTT_REPORT_INPUT_PARAMS inserts. 7.1.3 has them unescaped: `TEMPLATE_NAME` `:4176`, `PRIMARY_DESTINATION_NAME` `:3438/4160`. 7.6 escapes them with `replaceAll("'", "''")`: `:4234`, `:3460/4218`. `IcsrScheduleService` TEMPLATE_NAME/SECTION_TITLE got the same fix.
**Applies when:** An ORA-00917 or SQL92 error is tied to particular names or text values.
**Evidence:** PVR-108627 PR #15757 (release_7.1.3.2, also 7.1.3.3). PVR-109850 has the same root cause on a 7.1.3 environment.
**Verify:** Compute the error column offset against the insert text. Check whether the environment build includes #15757.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (faulty).

## — Engineering / test traps —

## Gradle build dies "Conflicting module versions … groovy-xml" or "Could not find groovy:<ver>-sources" → stray groovy jars in lib/   <!-- seed:trap-lib-filetree-stray-groovy-jars -->
**Symptom:** Every `./gradlew` compile or test fails before any test runs.
**Origin:** `build.gradle` `implementation fileTree(dir: 'lib', include: '*.jar')` (7.1.3 `:253`) puts every jar in `lib/` on the classpath, including untracked `groovy-*-<other-ver>.jar`.
**Applies when:** Local or agent builds of 7.1.x branches. 7.6 has no `lib` fileTree.
**Evidence:** Seen with groovy 5.0.0 and 3.0.25 jars that kept being restored by folder sync.
**Verify:** `git status --ignored lib/` / `ls lib/groovy-*`. Remove the jars at the sync source.
**Branches:** VERIFIED-7.1.3; 7.6 n/a.

## Hikari pool settings (incl. connectionInitSql) silently ignored on 7.1.2+ → HikariCP not on the classpath, GORM falls back to tomcat-jdbc   <!-- seed:trap-hikari-silently-absent -->
**Symptom:** Silent. Pool tuning and `connectionInitSql` (pva/pvcm set_context) have no effect. Stack traces show tomcat-jdbc `PooledConnection` instead of Hikari.
**Origin:** `grails-app/conf/application.groovy` sets `type = 'com.zaxxer.hikari.HikariDataSource'` (7.1.3 `:1011`, 7.6 `:1075`). `build.gradle` has no HikariCP dependency on either branch, and 7.1.3 pins `quartz:2.5.0` (`:93`), which declares HikariCP as `provided`, so the transitive copy is gone.
**Applies when:** Datasource behaviour does not match the configured Hikari keys.
**Evidence:** Commit 963a9f80f5 (PVR-106633 quartz pin). Confirmed on one environment: pools became Hikari only after the jar was added. Not the cause of the email "connection closed" bug.
**Verify:** `unzip -l reports.war | grep -i hikari`. On 7.6, check the resolved runtime classpath (not checked here).
**Branches:** VERIFIED-7.1.3; 7.6 not determined.
