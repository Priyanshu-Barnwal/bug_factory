# PV Reports — product knowledge (seed)

Source: pvreports `CLAUDE.md` on release_7.6 (read on 30-Nov-2026). Reference only: verify every
point against the current code before relying on it. The PVR team owns and extends this file.

## Stack
- Grails 7.0.15 (`org.apache.grails`), Groovy 4.0.33, Java 17, Spring Boot 3.5, Spring 6.2,
  **Hibernate 5.6** (`hibernate-core-jakarta`) + GORM. Jakarta EE 10 throughout. Deployed as
  `reports.war` (`bootJar`/`bootWar` disabled).
- `org.hibernate.criterion`, the `Integrator` SPI and `Oracle12cDialect` are still correct here.

## Where things live
- Controllers `grails-app/controllers/com/rxlogix/` (~65, plus `api`, `rest_v2`, `public_api`,
  `central`, `publisher`, `quality`, `config`, `user`); routes in `UrlMappings.groovy`.
- Services `grails-app/services/com/rxlogix/` (~75 + `publisher`, `signal`, `pvcm`, `spotfire`, `s3`,
  `workflow`, `tenantonboarding`, `jasperserver`, `gotenberg`): the business logic.
- Domains `grails-app/domain/com/rxlogix/` (~300). Quartz jobs `grails-app/jobs/com/rxlogix/jobs/`
  (report execution, ICSR transmission, ETL monitoring, notifications, S3), scheduling in
  `grails-app/conf/QuartzConfig.groovy`.
- Infrastructure in `src/main/groovy/com/rxlogix/` (`security`, `crypto`, `csrf`, `multitenancy`,
  `hibernate`, `dynamicReports`, `e2b`, `icsr`, `odata`, `scim`, `oauth`, `aws`, `redis`).
- UI: GSP views `grails-app/views/`, assets `grails-app/assets/`, tag libs `grails-app/taglib/com/reports/`.
- Config: `grails-app/conf/application.groovy` (~1500 lines; `application.yml` is empty);
  external overrides from `~/.reports/config.groovy`; beans in `grails-app/conf/spring/resources.groovy`.

## Data and tenancy
- Three datasources: default (PVR app schema), `pva` (the safety data mart, Oracle, set up with
  `pkg_mart_set_context.set_context`), `spotfire` (read-only analytics).
- Report SQL is generated at run time: `SqlGenerationService`, `SqlService`, `QueryService`.
- Multi-tenancy: GORM discriminator (`RxTenantResolver`) plus Oracle VPD-style isolation
  (`TenantAwareDataSource`, `TenantAwareConnectionProvider`, `TenantConnectionProviderIntegrator`,
  `TenantVpdContextUtil`, `TenantAwareDatabaseService`). Cross-tenant code uses `@WithoutTenant` /
  `Tenants.withId {}`.
- Schema changes: Liquibase changelogs `grails-app/migrations/YYYY-MM-DD-<ticket>-description.groovy`,
  aggregated by `changelog.groovy`; never edit an applied changelog.

## Report engines
- JasperReports 6.21.3 + DynamicReports 6.20.1 (upstream). Templates in `grails-app/conf/jrxml/`,
  `xslt/`, `xsd/`, `export/`.
- `src/main/groovy/net/sf/jasperreports/engine/export/ooxml/XlsxSheetHelper.java` is a patched copy
  of a Jasper class (change marked `//RxLogix`): an XLSX export defect may be there.

## Build and test traps
- `./gradlew compileGroovy` ≈ 7 min; full test suite ≈ 35–45 min (never run it in a fix run).
- Never two Gradle builds at once. After an interrupted compile: `./gradlew cleanCompileGroovy`
  (+ `cleanCompileTestGroovy`); the error otherwise names an innocent class. `exit 137` = SIGKILL.
- Dependency resolution failing → check the corporate VPN (nexus) first.
- Spock: `ControllerUnitTest` is a Javassist proxy (private methods via `invokeMethod`); Groovy 4
  `invokedynamic` bypasses `metaClass.static` stubs for intra-class calls; confine stubs with
  `@ConfineMetaClassChanges`; `metaClass.… = null` throws; some specs are `@Stepwise`.

## Conventions
- Branch `bug/PVR-<number>`, commit `PVR-<number>: <summary>`; the PR carries
  `.github/PULL_REQUEST_TEMPLATE.md`. Concrete types over `def`; domain naming (`caseObject`,
  `reportObject`, `signalObject`).


---

# PVR origin patterns — earlier PVR factory seed + developer knowledge (Nov-2026)

Verified pvreports architecture facts. Read this before triage — verified against
`CLAUDE.md` and the live codebase as of 2026-08-21, but the agent must still
verify any cited file/line against current code before fixing from a pattern alone.

## Multi-tenancy is not optional context — it's the default risk
See the "Multi-tenancy" discipline in the core prompt. The most common way a
syntactically correct fix becomes a security incident here is a new raw query
that forgets tenant scoping. Grep for how the surrounding class already scopes
its queries before writing a new one.

## Which of the three datasources actually holds the answer
`default` and `pva` are both Oracle (pvreports' own schema + its own reporting
mart); `spotfire` is external read-only analytics; the upstream safety system
(Argus/PVCM/ARTEMIS, via `dataSource_safetySource`) is a separate, externally
owned database. A "data looks wrong" ticket is frequently a wrong-datasource bug
(querying `pva` when the real answer is in the upstream safety source, or vice
versa), not an application-logic bug.

## Config that only takes effect at boot
`safety.source` (`application.groovy`, default `'argus'`) selects which upstream
system is wired in, and the `fileAttachmentLocator` Spring bean tied to it
(`resources.groovy`) is created **once at startup**. The config value itself is
read fresh on every call, but the bean is not — a ticket where "the config says X
but the app behaves like Y" is a restart/staleness bug, not a config-reading bug.
Before patching the reader, check whether the actual runtime value differs from
what was live at the last boot, and whether the app was restarted since.

## Quartz jobs
Report execution, ICSR transmission, ETL monitoring, and notification jobs live
under `grails-app/jobs/com/rxlogix/jobs/` (Quartz, config in `QuartzConfig.groovy`).
A "job never ran" ticket with no error in the log is not automatically
"non-reproducible" — confirm the job's own error handling and scheduling wiring
rather than trusting log silence as proof of no bug (this is a documented failure
mode on the sibling PVS platform's identical Quartz setup; apply the same
skepticism here until proven otherwise for this codebase).

## JasperReports / DynamicReports patched file
`src/main/groovy/net/sf/jasperreports/engine/export/ooxml/XlsxSheetHelper.java`
carries a marked local patch (`//RxLogix`) on top of an upstream Jasper 6.21.3
class, living in Jasper's own package to shadow the jar. Never diff it two-way
against a new Jasper version; re-base as a three-way merge (upstream-old →
upstream-new + the marked block).

## Build-classpath gotcha unrelated to any single ticket, but easy to misdiagnose
`grails-shell-cli` must never re-enter the WAR (excluded globally, added back only
for `bootRun`). If you touch dependency/config blocks and see a WAR that fails to
start with an NPE on `Spring-Application-Source-Classes`, that's this regression,
not your ticket's bug — check `unzip -l build/libs/reports.war | grep shell-cli`
(expect zero results) before concluding your change caused a startup failure.

---
<!-- memory-kb:start -->
# From developer memory — all branches (reviewed 2026-11-30)

Rules: each entry is a LEAD, not evidence. Before an RCA or fix rests on it, open the cited code on the ticket's own branch and run its **Verify** step. Line numbers drift: re-grep the method or string. "Branches" = where the code was checked on 2026-11-30 (fixed / faulty / n/a).

## — Origin patterns —

## Criteria page shows blank or duplicated query parameter values → QVL matching in QueryService.convertJsonQueryToList   <!-- seed:criteria-param-qvl-matching -->
**Symptom:** The Report Criteria / Global Query Parameter section (UI, Excel criteria sheet or appendix) shows only the "Query" heading with no values for drill-down / on-demand sections. Or, for an INTERSECT/UNION QuerySet whose sub-queries share the same field and operator, it shows the first value for every criterion. The generated SQL is correct; only the display is wrong.
**Origin:** `grails-app/services/com/rxlogix/QueryService.groovy` `convertJsonQueryToList`. Executed queries are copies of copies, so `originalQueryId` does not match the value list's query id. The fix walks the id chain (`collectQueryIdChain`), falls back to field+operator matching, pairs value lists by position and consumes each value only once (`consumedParameterValues`). 7.6: `:1198`, `:1218`, `:1250/1262`. 7.1.3: `:1112`, `:1132`, `:1165/1181`.
**Applies when:** The parameter display is wrong but `viewBasicSQL` / execution is right, especially for drill-down sections or QuerySets that repeat the same field+operator.
**Evidence:** PVR-106444 (PR #15371, PR #15453), PVR-107320 (QueryServiceSpec PVR-107320 features), master equivalent PVR-103820 d8b5b5eefb.
**Verify:** Check that the ticket's branch has all three tiers (id-chain, positional pairing, consume-once). Branches without PR #15453 only have the chain walk, which did not fix this on its own.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## CSV/XLSX/PDF download fails "IllegalArgumentException: java.lang.ClassCastException" in collectQueryIdChain → Hibernate proxy of a QuerySet member   <!-- seed:queryset-proxy-cce-collectqueryidchain -->
**Symptom:** Download in any format fails with "Something unexpected happened at server". The stack runs `CriteriaSheetBuilder.formatParameters` → `QueryService.convertJsonQueryToList` → `collectQueryIdChain` → `IllegalArgumentException: java.lang.ClassCastException`. The global query is a QuerySet.
**Origin:** `QueryService.convertJsonQueryToList`, QuerySet loop. Members of `QuerySet.queries` are `SuperQuery` Hibernate proxies whose target is `ExecutedQuery`. `ExecutedQuery` re-declares `originalQueryId`, so the getter fails on the proxy. Fix: `q = GrailsHibernateUtil.unwrapIfProxy(q)`. 7.6 `QueryService.groovy:1312`. 7.1.3 `:1214`.
**Applies when:** The download fails only for reports whose global query is a QuerySet, on 7.1.1.x builds.
**Evidence:** PVR-104888 fcc1631d9c (on 7.1.2+, 7.6). Backport for 7.1.1.5: PVR-109453, PR #16303.
**Verify:** On the reported branch, grep `unwrapIfProxy(q)` in `QueryService`. If it is missing, this is the cause.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## Pasting PVCM case numbers into the query builder flags every value invalid → validator only knew Argus case-number fields   <!-- seed:pvcm-casenum-validate-all-invalid -->
**Symptom:** On the New Query page, copy/paste plus validate of PVCM case numbers reports every value as invalid.
**Origin:** `grails-app/services/com/rxlogix/ImportService.groovy` `getValidInvalidValues`. Only Argus `masterCaseNum*` was looked up via `CaseInfo`. PVCM's `masterCaseNumPvi` lives in `{schema}.DV_C_IDENTIFICATION`. Fix branch: 7.6 `:736-737` plus `fetchValidPvcmCaseNumbers` `:834`. 7.1.3 `:631-632`, `:695`.
**Applies when:** The safety source is PVCM, the case-number field is `masterCaseNumPvi`, and the value list is all-invalid.
**Evidence:** PVR-107727, PR #15595, c1cdf7d472 (ImportServiceSpec).
**Verify:** Check whether the failing field name is in `CaseLineListingTemplate.CLL_TEMPLATE_PVI_REPORT_FIELD_NAME`. Other per-source case-number fields are still not covered.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## CIOMS I drops the "continued on Additional Information" overflow (narrative, box 23 history, …) when reports fill in parallel → shared text-measurer state   <!-- seed:cioms-parallel-fill-overflow-lost -->
**Symptom:** An emailed or scheduled CIOMS I is missing overflow text. Example: medical history shows 2 of 7 records, and the continuation page prints its header with 0 rows. The same case renders correctly when generated alone.
**Origin:** `src/main/groovy/com/rxlogix/dynamicReports/util/KeyFieldTextMeasurer.java`. The `KEY_FIELD_TEXT_MEASURER_DATA` map sat on the JVM-wide Jasper context, so concurrent fills reset each other's offsets. Fix: a per-fill context (`OutputBuilder.exportPdfIsolated`, opted in through `isolateFillContext`), a ConcurrentHashMap, and an in-place reset. 7.6 `OutputBuilder.groovy:56,116`, `KeyFieldTextMeasurer.java:103`. 7.1.3 `OutputBuilder.groovy:55,115`, `KeyFieldTextMeasurer.java:88`.
**Applies when:** Any CIOMS key field (boxes 13–25b) is truncated only in batch/parallel output.
**Evidence:** PVR-104992 PR #15541 (ee70f0a11c / merge e83a2e70c8). PVR-108051 was confirmed as a duplicate by comparing pre-fix and post-fix PDFs.
**Verify:** Confirm the build has `exportPdfIsolated` and that `createCIOMSReport` passes `isolateFillContext:true`. On older branches the PR depends on `ReportDTO.writeToFile`.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## ICSR E.i.1.1b shows a country variant ("fra (French (Canada))") instead of the base language → duplicate ISO-639-2 key, last row wins   <!-- seed:icsr-language-variant-dup-key -->
**Symptom:** ICSR HTML/PDF shows the language with a regional variant, and the choice is not deterministic.
**Origin:** `grails-app/services/com/rxlogix/DynamicReportService.groovy` `getSummarylangMap`. `VW_LLN_LANGUAGE` has one ISO-639-2 code per locale variant, and `collectEntries` keeps the last one. Fix: SQL filter `upper(ISO_CODE_639_1) = upper(LOCAL_ISO_CODE)`. 7.6 `:1452/1459`. 7.1.3 `:1343/1350`.
**Applies when:** A code→label map is built from a view where the key is not unique.
**Evidence:** PVR-106741, PR #15454, 59f351930e.
**Verify:** The fix assumes the view fills `ISO_CODE_639_1` / `LOCAL_ISO_CODE`. Query the view for the code in question.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## Background (async) export file downloads corrupt / unopenable → temp file written plaintext but read through decryption   <!-- seed:encrypted-temp-plaintext-write -->
**Symptom:** A PVQ (or other) background export finishes, but the downloaded file is corrupt. It happens only where `temp.file.encryption=true`.
**Origin:** The writer used `FileUtil.saveToFile` (plaintext) while the download path decrypts (`MultipartFileSender` → `ReportDTO.readFile`). Fix: write through `ReportDTO.writeToFile`. 7.6 `QualityController.groovy:491`. 7.1.3 `:485`.
**Applies when:** Any new async or temp-file writer whose file is later served by the decrypting download path.
**Evidence:** PVR-106868, PR #15458.
**Verify:** Grep the writer for `saveToFile` versus `writeToFile`. `exportActionPlanToExcel` was noted as still plaintext on 7.1.3, so check it. The async thread does not re-bind the tenant on 7.1.3 (a separate gap).
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## Crosstab case-count link missing, or a phantom link that 500s → per-measure token substring match and a wrong gate   <!-- seed:crosstab-drilldown-link-substring-match -->
**Symptom:** (a) The "Drill Down to Case List" link is missing for templates that use only the checkbox. (b) In the interactive viewer, data-tab reports with 10 or more measure sets show links on columns with no template, and clicking one gives a server error.
**Origin:** `grails-app/views/advancedReportViewer/_tabContent.gsp` `hasDrillDown()`. Substring matching let `CC11` match `CC110`; it is now an exact token match on `parts[2]`. Also `CrosstabReportBuilder`: the `measureHasDrillDownTemplate` gate was removed. `grails-app/controllers/com/rxlogix/config/AdvancedReportViewerController.groovy` now null-guards and renders `app.label.widget.noData`. 7.6 `_tabContent.gsp:266`, controller `:84/113/123`. 7.1.3 `:253`, `:67/85/95`.
**Applies when:** A drill-down link problem depends on how many measure columns there are. Note: this corrects the root cause recorded in learned `pvr-105596-crosstab-server-error`.
**Evidence:** PVR-106907 PR #15463, which reverts the gate from PVR-105596 131aec3eed.
**Verify:** Keep the two drill mechanisms apart: the generic `drillDownToCaseList` (`CL_` data) and the per-measure `drillDownTemplate`.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## Workflow Rule "Basic" makes Assigned To mandatory → dropdown refactor lost the "neither selected" state   <!-- seed:workflow-rule-basic-neither-state -->
**Symptom:** Create Workflow Rule with the Basic type always requires Assigned To, and the field can never be disabled.
**Origin:** `grails-app/assets/javascripts/app/WorkflowRuleEdit.js`. `#basicRuleOption` had no blank option, so one boolean was always true and the `WorkflowRule` validator fired. Fix: a blank placeholder option and enabling only on a non-blank value. 7.6 `:36`. 7.1.3 `:29`.
**Applies when:** Checkboxes were replaced by a select and server validation now always fires.
**Evidence:** PVR-106947 (regression from PVR-12795 be44eda315).
**Verify:** Check `_form.gsp` for the blank `select.one` option on the ticket branch.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## Report Output page buttons dead (Add Section Delete/Run do nothing) only for some reports → user free text broke the inline `<script>`   <!-- seed:raw-free-text-in-inline-js -->
**Symptom:** On `report/show` some buttons do nothing and show no alert, and only for certain reports. The browser console shows a SyntaxError in the page script, and later globals are undefined.
**Origin:** `grails-app/views/report/_show.gsp`, `var latestComment = '${...raw(latestComment)}'`. A quote, newline or `</script>` in a chart annotation ends the JS string. Fix: `raw(latestComment.encodeAsJavaScript())`. 7.6 `:144`. 7.1.3 `:95`.
**Applies when:** A UI failure depends on the data, and a GSP puts user text into a JS literal through `raw()`.
**Evidence:** PVR-106985 (regression from PVR-91730 89b6a242c7).
**Verify:** Grep the failing GSP for `raw(` inside `'...'` JS strings.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## Report Request Excel export loses the destination, and re-import of aggregate requests fails → primary destination is kept out of the collection   <!-- seed:report-request-destination-roundtrip -->
**Symptom:** The exported "Report Destinations" column is empty. Re-uploading the file fails the aggregate validator because the primary destination is mandatory.
**Origin:** `ReportRequest` stores `primaryReportingDestination` separately from the `reportingDestinations` collection. The export now uses `getAllReportingDestinations()`, and the import defaults the primary. 7.6 `ReportRequestController.groovy:1005`. 7.1.3 `:993`. The import side is in `ReportRequestService.importFromExcel`.
**Applies when:** Any read or write of report-request destinations that does not go through the union getter.
**Evidence:** PVR-107086 (ReportRequestServiceSpec).
**Verify:** Grep new code for raw `reportingDestinations` reads.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## "Internal error" editing a periodic report config from report output → MissingPropertyException eventGroupSelection   <!-- seed:editconfig-periodic-missing-property -->
**Symptom:** Opening the edit config from the report output screen fails for periodic/aggregate reports only. Adhoc works. Log: `MissingPropertyException: No such property: eventGroupSelection`.
**Origin:** `grails-app/controllers/com/rxlogix/ReportController.groovy` `editConfig` read a field that exists only on `Configuration`, through a variable typed as `ReportConfiguration`. Fix: polymorphic `getUsedEventGroupSelection()`. 7.6 `:2050`. 7.1.3 `:1879`.
**Applies when:** A report-type-specific crash in code that handles `ReportConfiguration` generically.
**Evidence:** PVR-107208 PR #15523 (EditConfigEventGroupSelectionSpec).
**Verify:** Check whether the property is declared on `BaseConfiguration` or only on one subclass.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## Case Number hyperlink appears in XLSX/PDF even when the field is not a URL field → hyperlink gated on column name only   <!-- seed:casenumber-hyperlink-export-gate -->
**Symptom:** Downloaded CLL XLSX/PDF has a clickable CIOMS link on Case Number even though IS_URL_FIELD is not set.
**Origin:** `src/main/groovy/com/rxlogix/dynamicReports/reportTypes/CaseLineListingReportBuilder.groovy` `isCaseNumberHyperlinkAllowed` (`:405`, used at `:295/308/356`). XLSX/PDF honour `isUrlField`. HTML always links, which is intended.
**Applies when:** Export link behaviour differs from what the field configuration says.
**Evidence:** PVR-107211 PR #15522.
**Verify:** Same lines on both branches. Check any new export branch for a direct call to `createCaseNumberHyperlinkForCioms`.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## "Individual Case PDFs" zip OOMs or runs away on large case-form / CIOMS reports → in-memory split with no case cap   <!-- seed:split-case-pdf-oom-and-cap -->
**Symptom:** OOM or a very slow Save As with Individual Case PDFs on thousands of cases.
**Origin:** `src/main/groovy/com/rxlogix/util/FileConverterUtil.groovy` `splitPdfByBookmarksAndZip`. The fix streams through a temp file instead of a ByteArrayOutputStream, plus a case-count guard in `ReportController` (`countBookmarkCases` > `pvreports.show.max.jasper.cioms.cases`, default 5000 → `app.report.splitPdf.tooManyCases`). 7.6 `FileConverterUtil.groovy:285` (temp-file stream cache), `ReportController.groovy:1339`. 7.1.3 `FileConverterUtil.groovy:339` (`setupTempFileOnly`), `ReportController.groovy:1204`.
**Applies when:** A memory failure on the split/zip download path.
**Evidence:** PVR-107215 (FileConverterUtilSpec, ReportControllerSpec).
**Verify:** Confirm the deployed build has the guard and check the configured max.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## "Email domain is not allowed" when adding an address, despite allow-wins group membership → raw restricted-domain lookup skips the role check   <!-- seed:email-allow-wins-raw-domain-lookup -->
**Symptom:** A user in both a restricted and an unrestricted group still gets `email.domain.restricted.response` when adding a new email in delivery options.
**Origin:** `grails-app/controllers/com/rxlogix/EmailController.groovy`. It called `EmailDomainUtil.getAllRestrictedDomains` unconditionally. The fix gates it on `hasRestrictEmailDeliveryRole`. 7.6 `:89,126`. 7.1.3 `:89,127`. `UserService.getAllEmails()` needed the same fix.
**Applies when:** An email restriction does not respect the allow-wins rule on one path only.
**Evidence:** PVR-107473 (original e5a2a3a31f).
**Verify:** Grep all `getAllRestrictedDomains(` callers for the role gate.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## ICSR template-set section (e.g. Lab Tests) silently missing from XML/HTML/R3 until the template is re-saved → non-deterministic field order   <!-- seed:cll-field-order-nondeterministic-section-dropped -->
**Symptom:** A section has backend data but is missing from all three ICSR outputs. Editing and saving the CLL template, then regenerating, makes it come back. The stored grouping.json for that section is keyed by a non-case value.
**Origin:** `grails-app/domain/com/rxlogix/config/ReportFieldInfoList.groovy`: the joinTable `RF_INFO_LISTS_RF_INFO` has no indexColumn, so it loads as an unordered bag (7.6 `:22`, 7.1.3 `:18`). `CaseLineListingTemplate.getAllSelectedFieldsInfo` / `...ForXML` only `sort{it.setId}` (all 0), which is not a stable order (`:91-97`, `:100-105` on both branches). The GTT write order and the positional grouping read can disagree.
**Applies when:** A section is dropped intermittently and a template re-save "fixes" it.
**Evidence:** PVR-107587. Proven on environment data (grouping folders). A Fix B (sort each sublist by id) was verified by TDD but **not merged** on either branch.
**Verify:** Grep `orderedFields` in `CaseLineListingTemplate`. If it is absent, the bug is live. Dump grouping.json of the CaseResultData to confirm.
**Branches:** VERIFIED-7.6 (faulty), VERIFIED-7.1.3 (faulty).
**Status:** open — root cause confirmed on data; no fix merged on release_7.6 or release_7.1.3.

## Report output never opens for reports with an untitled chart → NPE "Chart title must not be null"   <!-- seed:chart-null-title-npe -->
**Symptom:** Generation fails for some reports. There is an NPE / `Validate.notNull` in chart building during the Jasper fill.
**Origin:** `src/main/groovy/com/rxlogix/dynamicReports/charts/ChartBuilder.groovy:48` `if (chartTitle != null)` guard in `addChart`, plus a null-safe evaluate in `ChartElementBuilder.groovy:125`. Both are needed.
**Applies when:** The chart has no title or Y-axis title.
**Evidence:** PVR-107588 PR #15575 (7.6 origin 541fcc8 fixed only the scriptlet; the addChart guard was a separate prerequisite).
**Verify:** When porting, check both guards and run ChartBuilderSpec on the target branch.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## False "Another user has updated" on adhoc Update/Run after adding a template → stale version echoed (manual guard, not Hibernate)   <!-- seed:adhoc-version-echo-desync -->
**Symptom:** The same user gets an optimistic-lock style message on the next Update/Run after using "+" to add a template to an adhoc report.
**Origin:** `grails-app/controllers/com/rxlogix/ConfigurationController.groovy` `updateAdhocAjaxCall`. It has a manual guard (`version > params.long('version')`) and echoes the version back to the form. Without a flush, the echoed version lags behind the database. Fix: `CRUDService.update(configurationInstance, [flush: true])` before the echo. 7.6 `:2538` guard `:2549` flush `:2570`. 7.1.3 `:1842` guard `:1853` flush `:1874`.
**Applies when:** "Another user" appears with one user and only after a collection change (`templateQueries` is a versioned indexed list).
**Evidence:** PVR-107769 (regression from PVR-102545 1823b85 `@NotTransactional`).
**Verify:** Keep `removeRemovedTemplateQueries` `@NotTransactional`, or PVR-102545 comes back. Periodic has no version guard at all.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## VAPT header findings (TRACE in Allow-Methods, PUT/DELETE advertised, CSP lacks form-action) → static header map and resources mapping, not per-endpoint code   <!-- seed:vapt-security-header-origin -->
**Symptom:** A pentest reports unnecessary HTTP methods in `Access-Control-Allow-Methods` / `Allow`, or a CSP without `form-action`.
**Origin:** The CORS headers come from `grails-app/conf/application.groovy` `pv.app.headers.additional` (7.6 `:1727/1729`, 7.1.3 `:1532/1534`; TRACE is already removed on both). `Allow` comes from `UrlMappings.groovy` `"/configurations"(resources: "configurationRest")` (7.6 `:66`, 7.1.3 `:65`), which maps every verb. The CSP is one hardcoded string in `src/main/groovy/com/rxlogix/security/SecurityHeadersFilter.groovy` (7.6 `:147`, 7.1.3 `:131`) with no `form-action`.
**Applies when:** A header-level VAPT finding. Overriding the CSP through `pv.app.headers.additional` loses the per-request nonce.
**Evidence:** PVR-108768 PR #16004 (CORS part = f61b9c8ce6), PVR-108784 PR #16245 (both on release_7.1.1.5 only).
**Verify:** Adding `form-action` can break SAML POST-binding logout/login. Include the IdP origins and test SSO. **Security change: human review required.**
**Branches:** VERIFIED-7.6 (faulty for Allow/CSP), VERIFIED-7.1.3 (faulty for Allow/CSP).

## VAPT TinyMCE / DOMPurify CVEs → libraries ship inside the `com.rxlogix:ui` jar, not this repo   <!-- seed:tinymce-dompurify-from-ui-jar -->
**Symptom:** A scanner flags TinyMCE or DOMPurify versions under `/assets/vendorUi/tinymce*`.
**Origin:** `vendorUi/tinymce*` is not in the repo (the repo's `grails-app/assets/javascripts/vendorUi` has no tinymce on either branch). It comes from the ui jar: 7.6 `build.gradle:591` (`com.rxlogix:ui:7.6.0-M4`, GSPs use `tinymce793`, e.g. `_emailConfiguration.gsp:506`), 7.1.3 `build.gradle:262` (`6.0-JDK11-M27`, `tinymce771`, `_emailConfiguration.gsp:495`).
**Applies when:** Any vendor-JS CVE under `vendorUi/`. The fix is a new ui jar from the UI team plus repointed GSP paths.
**Evidence:** PVR-108774 PR #16243 (ui 7.1.1.5-JDK11-M1), which closes PVR-108771.
**Verify:** Check the bundled DOMPurify version inside the jar. TinyMCE 7.9.3 upstream still bundles a vulnerable DOMPurify unless it is rebuilt.
**Branches:** VERIFIED-7.6, VERIFIED-7.1.3.

## Rerun-and-compare or copy of an old config fails ("Errors occurred on execution", no COMPARISON_QUEUE row) → legacy text fails the newer content validator   <!-- seed:legacy-text-fails-content-validator-on-copy -->
**Symptom:** Bulk "Rerun and Compare" shows `app.comparison.params.error4` and no queue row is created. The same mechanism can surface as a 500 on Copy.
**Origin:** `grails-app/services/com/rxlogix/ComparisonService.groovy` copies `description` verbatim (7.6 `:574`, 7.1.3 `:572`). `Configuration.groovy` validators call `MiscUtil.validateContent` (reportName `:49`, description `:71` on both branches). `DISALLOWED_PATTERN` starts with `<.*?>` (`MiscUtil.groovy` 7.6 `:80`, 7.1.3 `:63`). Text saved before the validator existed, such as `Owner: Name <email>`, now fails. The catch is in `ComparisonController.bulkCompare` (7.1.3 `:82`, flash `:161`).
**Applies when:** An operation that copies an existing record fails, but creating a new record works.
**Evidence:** PVR-109219. Confirmed by querying production data (descriptions match the pattern). No code fix is merged; the direction is to sanitize in the copy methods.
**Verify:** Run the pattern against the actual source row's text. Do not assume.
**Branches:** VERIFIED-7.6 (faulty), VERIFIED-7.1.3 (faulty).
**Status:** open — root cause confirmed on production data; no fix merged on release_7.6 or release_7.1.3.

## PVQ "Push to QA Final" says success but nothing changes and no audit is written → silent rollback with HTTP 200   <!-- seed:pvq-workflow-silent-rollback-200 -->
**Symptom:** The UI shows "Successfully Updated". The rows stay in the old state and there is no justification or audit row.
**Origin:** `grails-app/controllers/com/rxlogix/api/WorkflowJustificationRestController.groovy`. A failed sibling with no message makes `errorMessage = results.find{!it.success}?.message` null, overwriting the warning. Then `setRollbackOnly()` runs, but the response is still success (7.6 `:601-605`, 7.1.3 `:328-332`). The trigger is a mixed-state case group, where a backend update moved only some rows. `QualityController` 7.6 `:1273` already uses the fallback `find{!it.success && it.message}?.message ?: warn`.
**Applies when:** A workflow push "succeeds" silently. Check that every row in the caseNumber+version group has the same `WORKFLOW_STATE_ID`.
**Evidence:** PVR-109709. Confirmed with data. The code fix is on a customer-extension 7.6 branch (77ba8c73ac, PVR-72858) and **not** on release_7.6 or release_7.1.3.
**Verify:** Query the state ids of the group's rows. The data fix is to align the siblings, then re-push.
**Branches:** VERIFIED-7.6 (faulty), VERIFIED-7.1.3 (faulty).
**Status:** open on product branches — fix exists only on a customer-extension 7.6 branch; release_7.6 and release_7.1.3 still faulty.

## Total Case Count / criteria case count computed from a customised (non-case-number) column → bare name match on the case-number field   <!-- seed:case-number-column-rule -->
**Symptom:** The report summary shows a Total Case Count that does not match, or the criteria page shows a count where it should show NA, for templates whose case-number field has a foreign custom expression.
**Origin:** The rule is that a field is the case-number column only if its `customExpression` is null **or** contains its own `argusName` (e.g. a privacy redaction). The bare name-match fallback was removed. `grails-app/services/com/rxlogix/ReportService.groovy:117` (both branches). The same rule applies in `CaseLineListingReportBuilder.createField` and `ReportResultService.executeSingleReportSQLCSV` / `executeTemplateSetReportSQLCSV`.
**Applies when:** Any new "which column is the case number" logic.
**Evidence:** PVR-20635 PR #15139; final 1de789832f (PVR-106428).
**Verify:** Grep for `findIndexOf` on the case-number name without the expression check.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## All reports, or one class of reports, fail with NPE "Cannot get property 'dataType' on null object" / "Cannot invoke method getSourceColumn() on null object" → a required RPT_FIELD row is soft-deleted   <!-- seed:soft-deleted-report-field-npe -->
**Symptom:** After an upgrade or migration, reports fail with one of these NPEs in `SqlGenerationService`. 'dataType' comes from `convertExpressionToWhereClause`, e.g. the "Exclude non-valid cases" super-query. `getSourceColumn` comes from `buildFromClauseFromReportFields` for product/event selection or the case-number field.
**Origin:** `ReportField.findByNameAndIsDeleted(name, false)` returns null and there is no guard. Criteria path: 7.6 `:2237` → deref `:2279`; 7.1.3 `:2215` → `:2257`. From-clause path: 7.6 `:3007/3012/3018` → `:3027`; 7.1.3 `:2985/2990/2996` → `:3005`. The cause in the two confirmed cases was **DB data** (rows with `IS_DELETED=1`), not app code.
**Applies when:** The exact stack matches **and** the DB shows the named field soft-deleted. In a bug-factory trial, an agent applied this pattern to a ticket without RPT_FIELD evidence and got it wrong.
**Evidence:** Two cases confirmed from DB (fields `cfclassInvalidFlag*` and `productProductName` soft-deleted); PVR-109706. Fix = restore the rows in the DB (DB team).
**Verify:** Required. Get the query JSON field names and `SELECT NAME, IS_DELETED FROM RPT_FIELD WHERE NAME IN (...)` from the affected environment before you conclude. Without that evidence, output RCA-insufficient.
**Branches:** VERIFIED-7.6 (unguarded lookups), VERIFIED-7.1.3 (unguarded lookups).

## eMDR R3 G6 (type of report + follow-up number) missing only for E2B-imported follow-up cases → template SQL matches by product record number   <!-- seed:emdr-g6-missing-e2b-import-prodrecnum -->
**Symptom:** The eMDR XML has no G6 block (and so no follow-up number) for a downgrade or follow-up of a case imported via E2B. UI-created cases are fine.
**Origin:** `grails-app/conf/xslt/E2B_R3_ICSR_EMDR.xsl:2347` emits G6 only if `gtypeofreport` is non-empty (follow-up `:2352`, both branches). `gtypeofreport` comes from a DB-stored Custom SQL template ("Report Timeframe and Followup Type information…") that matched `prod_rec_num = gtt_main.prod_rec_num_of_int`. E2B follow-up import renumbers product record numbers, so there is no match. Fix: look up by `PROCESSED_REPORT_ID` in the template SQL (a data change).
**Applies when:** An eMDR/ICSR tag is missing only for E2B-imported cases. Compare the submission's `prod_rec_num_of_int` with the case version's product record numbers.
**Evidence:** Confirmed fixed by the user after the template SQL was updated in the environment. No app commit.
**Verify:** Read the template SQL actually deployed in the environment. Seed versions differ by release.
**Branches:** VERIFIED-7.6 (xsl gate), VERIFIED-7.1.3 (xsl gate).

## PDF orientation flips portrait/landscape depending on what ran before → shared static Templates.reportTemplate was mutated   <!-- seed:shared-static-report-template-orientation -->
**Symptom:** Adhoc / case-series / CAPA PDFs come out portrait or landscape non-deterministically within one JVM. A fresh restart gives landscape, and after any template-set export later reports are portrait. Mixed orientation within one export is also possible.
**Origin:** `src/main/groovy/com/rxlogix/dynamicReports/Templates.groovy:60` is a single static builder created LANDSCAPE (7.6 `:248`, 7.1.3 `:241`). Template-set code used to set it to PORTRAIT in place. The fix sets the format at report level: `ReportBuilder` `report.setPageFormat` (7.6 `:823/837`, 7.1.3 `:770/784`), `TemplateSetReportBuilder` subreport (7.6 `:84`, 7.1.3 `:80`), plus `params.pageOrientation` injection in `DynamicReportService` (7.6 `:471/595/726`, 7.1.3 `:466/591/723`), because `FooterBuilder:139` only re-applies orientation when the parameter is present.
**Applies when:** Rendering differs between runs in one JVM. Look for writes to shared statics or shared params.
**Evidence:** PVR-107691 (ReportBuilderSpec leak-regression tests). It supersedes the narrower PVR-106758 / PVR-106974 CAPA pins; `Capa8dCriteriaSheetBuilder` `ISSUE_LIBRARY_PAGE_ORIENTATION` is now LANDSCAPE (7.6 `:63`, 7.1.3 `:58`).
**Verify:** Grep for `reportTemplate.setPageFormat` / `reportTemplateBuilder.setPageFormat`. There should be none. Clear the report cache before testing by hand.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## Query value dropdown returns 0 matches when the search term has a leading or trailing space → client-side select2 matcher on cached lists   <!-- seed:dropdown-search-trailing-space-cached-list -->
**Symptom:** Typing "serious " (with a trailing space) finds nothing in a query value dropdown. Without the space it works.
**Origin:** Cached SelectableList values are filtered in the browser by select2's default matcher. Server-side trims do not reach it. Fix: `trimmedTermMatcher` in `grails-app/assets/javascripts/app/query/queryBuilder.js` (7.6 `:796/1597/1606`, 7.1.3 `:790/1549/1558`).
**Applies when:** A search mismatch on a cached (non-autocomplete) list. The New Query builder is covered. Other pages' select2 inits (caseSeries, periodicReport, icsr*, templateQueries, queriesRCA/Compliance, customExpression) were deliberately left uncovered.
**Evidence:** PVR-106704, 0fb00453ba (the earlier PR #15479 was rejected because it trimmed only the ajax paths).
**Verify:** Identify which page and which select2 init the ticket uses.
**Branches:** VERIFIED-7.6 (fixed), VERIFIED-7.1.3 (fixed).

## ROD modal shows an extra blank primary root-cause row after saving → duplicate ROOT_CAUSE_ID in the lookup view   <!-- seed:rod-blank-rca-row-dup-lookup-id -->
**Symptom:** After Edit ROD with a particular root cause, reopening shows an extra blank primary row.
**Origin:** The `RootCause` domain maps the view `VW_PVC_ROOT_CAUSE_DSP` (`grails-app/domain/com/rxlogix/config/RootCause.groovy`, 7.6 `:19`, 7.1.3 `:16`). One id had two names, so `VW_PVR_LATE_CASE_PROCESSING`'s join fanned out and Hibernate collapsed the id. This is DB data, not an app save bug.
**Applies when:** Blank or duplicated rows appear in grids backed by DB lookup views.
**Evidence:** Confirmed by DB queries on one customer environment (7.6-based). No code change.
**Verify:** `SELECT ROOT_CAUSE_ID, COUNT(*) FROM VW_PVC_ROOT_CAUSE_DSP GROUP BY ROOT_CAUSE_ID HAVING COUNT(*)>1`. Do the same for the other lookup views.
**Branches:** VERIFIED-7.6 (mapping), VERIFIED-7.1.3 (mapping).

## SAML SSO loops back to the login page → session lost between requests (spring-session / Hazelcast cluster)   <!-- seed:sso-loop-session-store -->
**Symptom:** SSO through the IdP keeps redirecting to the login page, or InResponseTo lookups fail. It used to work.
**Origin:** With `springsession.enabled`, HttpSession lives in Hazelcast (`grails-app/conf/spring/resources.groovy` `SessionRepositoryFilter`, 7.6 `:380`, 7.1.3 `:232`). A broken or split cluster loses the saved AuthnRequest or SecurityContext between requests. In the confirmed case, fixing the Hazelcast configuration resolved it.
**Applies when:** An SSO loop with no certificate or metadata change.
**Evidence:** One customer environment, resolved by correcting the Hazelcast config (no code change).
**Verify:** Check cluster members, cluster name and LB stickiness first. `-Dsaml.debug` does not cover the `org.springframework.security.saml2.provider.service.authentication` logger.
**Branches:** VERIFIED-7.6 (config path), VERIFIED-7.1.3 (config path).

## — Engineering / test traps —

## Save on an entity loaded with GORM `read()` → HHH000346 flush failure (500), not a ValidationException   <!-- seed:trap-gorm-read-then-save -->
**Symptom:** Usually silent in review. At runtime a 500 with `ConcurrentModificationException` / HHH000346 during flush, and the record becomes permanently uneditable.
**Origin:** Code that loads with `X.read(id)` and later calls `save`/`CRUDService.*`. The PVR-104592 fix changed the edit actions to `get()`. `ConfigurationController.edit` uses `Configuration.get(id)` (7.6 `:254`, 7.1.3 `:180`). `read()` is still common elsewhere in that controller for display-only use.
**Applies when:** Any save/update path. Trace back to how the entity was loaded.
**Evidence:** PVR-104592 (ConfigurationController, PeriodicReportController, IcsrReportController).
**Verify:** For the entity in the stack, grep its load site for `.read(`.
**Branches:** VERIFIED-7.6, VERIFIED-7.1.3.

## Spec passes alone but NPEs in the full suite → unconfined `metaClass.static` override leaked from another spec in the shared test JVM   <!-- seed:trap-metaclass-static-leak-shared-jvm -->
**Symptom:** Silent and order-dependent. A victim spec NPEs on a value it never set, and only in a full `gradle test`.
**Origin:** `build.gradle` sets no `forkEvery` (both branches), so all specs share one JVM per worker. `SomeClass.metaClass.static.x = {...}` without `@ConfineMetaClassChanges` persists, and it bypasses setters. Known fixed leaker: `src/test/groovy/com/rxlogix/LogoutControllerSpec.groovy:12` `@ConfineMetaClassChanges([SpringSecurityUtils])` (both branches).
**Applies when:** A spec fails only in the full suite.
**Evidence:** The 6.2.1.3 CI break (LogoutControllerSpec leak of `SpringSecurityUtils.getSecurityConfig`). Several specs still leak `ifAnyGranted` the same way.
**Verify:** `grep -rn "metaClass.static" src/test` for overrides without a confine annotation. Fix the leaker, and in the victim's setup call `GroovySystem.metaClassRegistry.removeMetaClass(...)` to defend it.
**Branches:** VERIFIED-7.6, VERIFIED-7.1.3.

## Unit-testing a controller action that runs in `Promises.task { X.withNewSession {…} }` silently observes nothing   <!-- seed:trap-spock-async-promises-task -->
**Symptom:** Silent. The test passes or fails with an empty capture and no error.
**Origin:** The action pattern, e.g. `QualityController` export (7.6 `:482/484`, 7.1.3 `:478/479`). `SynchronousPromiseFactory` and `Promises.metaClass.static.task` did not run it inline. An instance metaClass `save` does not intercept GORM's trait `save`.
**Applies when:** You are writing specs for async controller paths.
**Evidence:** PVR-106868 spec work.
**Verify:** Use `GroovyMock(Promises, global: true)` with `1 * Promises.task(_) >> { args -> (args[0] as Closure).call(); Stub(Promise) }`. Stub `Domain.metaClass.static.withNewSession`. Capture at the next collaborator call. Confine metaClass changes.
**Branches:** VERIFIED-7.6, VERIFIED-7.1.3.

## "Works in one environment, fails in another" AJAX → local `beforeSend` sets the CSRF header with no guard when CSRF metas are absent   <!-- seed:trap-csrf-beforesend-unguarded -->
**Symptom:** Advanced viewer "Error in fetching CLL information" with the table stuck on "Loading…". The console shows `TypeError … reading 'toLowerCase'` in jQuery `setRequestHeader`.
**Origin:** `grails-app/views/layouts/main.gsp` renders the `_csrf*` metas only inside `<rx:isCsrfProtectionEnabled>` (7.6 `:132`, 7.1.3 `:72`). The global handler guards with `if (header && token)` (`application.js` 7.6 `:301`, 7.1.3 `:294`). `grails-app/assets/javascripts/app/report/advancedViewer.js:312-316` (both branches) calls `request.setRequestHeader(header, token)` with **no guard**.
**Applies when:** The failing environment has `csrfProtection.enabled=false`.
**Evidence:** Fixed on bug/PVR-108111 only. The faulty code is still on both target branches.
**Verify:** Grep for `setRequestHeader(header` in local `beforeSend` handlers.
**Branches:** VERIFIED-7.6 (faulty), VERIFIED-7.1.3 (faulty).

## Changed message text does not show after a restart → i18n is served from the LOCALIZATION table, and load() only inserts missing keys   <!-- seed:trap-i18n-served-from-db -->
**Symptom:** Silent. An edited `messages*.properties` value still shows the old text.
**Origin:** `grails-app/domain/com/rxlogix/localization/Localization.groovy` `loadPropertyFile` inserts when `!rec` and updates only when `updateFromLocalizationPropertyFile` (7.6 `:270/286/294`, 7.1.3 `:229/245/253`). Reload with `ControlPanelController.reloadLocalization` → `Localization.reload(true)` (7.6 `:664`, 7.1.3 `:594`).
**Applies when:** Verifying any change to the text of an existing message key.
**Evidence:** Seen on PVR-109568.
**Verify:** As admin, hit `/reports/controlPanel/reloadLocalization`, or use a new key name for text already deployed elsewhere. JS i18n lives in `assets/javascripts/i18n/*.json`, not here.
**Branches:** VERIFIED-7.6, VERIFIED-7.1.3.

## `float[].clone()` in dynamic Groovy throws IllegalAccessException on JDK 17 → swallowed by a per-item try/catch, looks like "did nothing"   <!-- seed:trap-jdk17-groovy-array-clone -->
**Symptom:** Silent. The case-form split PDF restamp left the old global page number. It worked under a JDK 8 groovy CLI and failed under Gradle or production on JDK 17.
**Origin:** Under JDK 17 module access, Groovy's dynamic dispatch of `Object.clone()` on arrays is denied. `src/main/groovy/com/rxlogix/util/FileConverterUtil.groovy` uses `Arrays.copyOf(arr, 6)` instead (7.6 `:634/667/673`, 7.1.3 `:621/628/632`).
**Applies when:** Groovy code on JDK 17 that clones arrays or reflectively touches protected JDK members. The same family as the GPars boot race.
**Evidence:** Case-form split page-number restamp work (FileConverterUtilSpec on JDK 17).
**Verify:** Run the spec under the production JDK. Grep for `.clone()` on arrays in `@CompileDynamic` code.
**Branches:** VERIFIED-7.6, VERIFIED-7.1.3.
