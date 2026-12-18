# PVS learned patterns (machine-authored — review & prune)

Appended automatically by PVS Bug Factory when a run finds a reusable symptom→origin pattern. Each entry names its source ticket and date. These are AGENT-PROPOSED leads: strong, but still verify against current code before fixing from them. Delete anything that proves wrong.


## "Sorting not working" on a text grid column -> missing case fold in AlertService.orderSql, not the grid JS   <!-- learned:postgres-c-collation-breaks-text-grid-sorting -->
_Learned from PVS-103548 · 2026-08-18 · confidence 0.93 · route A_

**Applies when:** A ticket says sorting is 'not working'/'wrong' for a specific TEXT column of an ICR, adhoc ICR, aggregate or data-mining grid, and the screenshot shows the data mostly ordered but with a few entries (typically lower-case free text) stranded at the top or bottom. Fastest confirmation, in order: grep the env log for 'ORDER BY *<column>' to get the SQL the app actually emitted, replay that exact ORDER BY against the config's rows in Postgres and compare to the screenshot, then check pg_database.datcollate. If the emitted ORDER BY has no UPPER()/LOWER(), that is the bug.

PVS Postgres databases are created with the 'C' collation (verify: SELECT datcollate FROM pg_database WHERE datname=current_database()), where ORDER BY on text is byte-wise, so EVERY upper-case initial (A-Z) sorts before EVERY lower-case one (a-z). Any grid column whose ORDER BY is emitted on the raw alias therefore clumps lower-case values at one end and users report the column as unsortable - even though sorting is 'working'. The origin is always AlertService.orderSql/handleListColumn (AlertService.groovy ~13790-13905), never the DataTables config: the ICR/adhoc grids are bServerSide:true, so the ORDER BY is built entirely server-side. orderSql dispatches by bucket, and only SOME buckets case-fold: clobFieldsOrderMap uses UPPER(), 'name' uses LOWER(), 'indication'/'rechallengeReactionRecurred' use UPPER(TRIM(...)) - but listColNameOrder falls through to the RAW ' <col> <dir> <nullsOrder>'. listColNameOrder is the high-risk bucket because it mixes numeric and free-text columns, which is why it was never blanket-folded: UPPER() on a numeric alias is a hard error in Postgres, so any fix must whitelist only verified character-typed columns.

**Evidence (PVS-103548):** PVS-103548: env log carried ' WHERE 1=1  ORDER BY  pt desc NULLS LAST ) as query) AS query LIMIT 50 OFFSET 0'; datcollate='C'; replaying that ORDER BY on single_on_demand_alert WHERE exec_config_id=220772 returned 'reacted badly','cold','Vulval disorder','Viral rash NOS','Viral rash'... matching the attached screenshot exactly. Origin AlertService.groovy:13895 handleListColumn fall-through, reached because 'pt' is in listColNameOrder (AlertService.groovy:547). Fixed with UPPER(pt::TEXT); the sibling columns 'allPt'/'masterPrefTermAll' on the SAME grid were already correct because clobFieldsOrderMap wraps them in UPPER().

---

## Signal count shows 0 for cases attached from a DMV/on-demand alert -> `adhoc_run = false` guard in the count SQL, not the attach path   <!-- learned:adhoc-run-flag-hides-drilled-case-series-from-signal-counts -->
_Learned from PVS-103284 · 2026-08-18 · confidence 0.78 · route B_

**Applies when:** A count/badge/grid-column number reads 0 (or is too low) for something the user just attached, and the item is still visible in the corresponding list/detail screen; especially for signal Case Count / PEC Count, or any ticket mentioning a DMV, data-mining, adhoc or on-demand alert and its case series.

In PVS, `adhoc_run` on an EX_RCONFIG row means 'my parent alert was an on-demand run', NOT 'this row is not a real alert'. A case series drilled from an on-demand alert inherits it: SingleCaseAlertService.saveCaseSeriesConfiguration copies aggConfig.adhocRun and saveCaseSeriesExecutedConfig copies it onto the executed config while hardcoding is_enabled = true. So any aggregate/count SQL that filters `erc.adhoc_run = false` silently drops user-attached cases from on-demand (DMV) alerts, while the corresponding LIST query over the same VALIDATED_* mapping table has no such filter — the user sees the row but the count says 0. When a ticket says 'count is 0 but the item is attached/listed', diff the count query's config-level predicates against the list query's for the same mapping table before suspecting the attach/insert path; a query already scoped through a VALIDATED_* join should filter only lifecycle flags (is_deleted), and the correct relaxation is `(erc.adhoc_run = false or erc.is_case_series = true)`. Related: DMV (Data Mining Variable) alerts are ALWAYS on-demand — SqlGenerationService injects DMV values only when `configType == AGGREGATE_CASE_ALERT && adhocRun` — so 'DMV alert' in a ticket means adhoc_run = true everywhere downstream.

**Evidence (PVS-103284):** PVS-103284: origin SignalQueryHelper.groovy:3690 `and erc.adhoc_run = false` in signal_case_count, reached from validatedSignal/index.gsp:184 via ValidatedSignalService.initCaseCounts:3909 (`?: 0` fallback). adhoc_run inheritance at SingleCaseAlertService.groovy:4171 -> 4316 with is_enabled hardcoded true at 4302; DMV<=>adhocRun at SqlGenerationService.groovy:705; the ICR-observations list query for the same validated_single_alerts mapping (SignalQueryHelper.groovy:104-118) has no EX_RCONFIG filter. Executing the query text offline: pre-fix returned no row for an adhoc_run=true/is_case_series=true exec config, patched returned 1.

---

## ICR export ignores or 500s on the grid's column filter -> the export path picked the aggregate GORM-criteria filter engine instead of the ICR dynamic-SQL one   <!-- learned:icr-grid-filters-use-sql-engine-not-gorm-criteria -->
_Learned from PVS-103158 · 2026-08-18 · confidence 0.86 · route A_

**Applies when:** An ICR / single-case-alert export, report or count does not reflect the grid's column-level filter, or the request starts failing (500) as soon as advancedColumnFilter is added to its payload. Fastest confirmation: (a) grep the controller action for getAlertFilterIdList vs getAlertFilterCountAndListICR/getExportedAlertData -- the former is the aggregate engine and is the bug; (b) confirm the filtered field is absent from the domain's persistent properties; (c) replay the offending form read-only against Postgres -- "SELECT count(*) FROM single_case_alert this_ WHERE this_.null ilike E'%x%'" reproduces the exact 500 as UndefinedColumn. Also applies in reverse: do not feed aggregate-grid filters into the ICR SQL engine.

PVS has TWO independent column-filter engines and picking the wrong one is a recurring wrong-layer trap. (1) The ICR/single-case grids are server-side dynamic SQL: AlertService.getAlertFilterCountAndListICR -> generateColumnAdvancedFilterMap -> buildAdvancedColumnFilterOutputForICR -> simplifyMap/processAdvancedFilterValue -> advancedFilterSql, where updateFieldName resolves grid view aliases via columnFilterAliasMap (caseNumberWithoutVersion->caseNumber, priority->pr.display_Name, disposition->disp.display_Name, signalsAndTopics, allSignalsByCaseNumber) and date columns go through generateDateColumnFilters/dateSql. (2) The aggregate/EVDAS grids are GORM criteria: getAlertFilterIdList -> generateColumnAdvancedFilter -> buildAdvancedColumnFilterOutput -> GroovyEvaluator -> the criteriaConditions closure, which resolves field names through domainColumnMap = fetchColumnMap(domainClass), i.e. ONLY Hibernate persistent properties. Engine 2 therefore cannot express any ICR view alias: columnMap[field] comes back null and buildEscapedSqlRestriction interpolates it literally as "{alias}.null ilike E'%v%'", a SQL grammar error that 500s the whole request -- so an ICR feature wired to engine 2 either silently drops the filter (param absent) or crashes (param present). When a ticket says an ICR export/report does not honour the grid filter, do NOT patch criteriaConditions or add the missing field name to a map; check which engine that path calls and route it to engine 1, which the grid itself and the ICR case-detail export already use. Corollary for triage: a grid column name is NOT necessarily a domain property -- check the toMap()/display block in the domain (e.g. SingleCaseAlert.groovy caseNumberWithoutVersion) and information_schema before assuming a DB column exists. Corollary for the criteria sheet: getSingleCaseAlertCriteriaData falls back to viewInstance.advancedColumnFilter, but the NG grid's transient filter is never persisted there (advanced_column_filter is NULL), so the param genuinely has to be sent from the frontend -- the fallback is not a substitute.

**Evidence (PVS-103158):** PVS-103158: SingleCaseAlertRestController.exportSignalSummaryReport:1027 called getAlertFilterIdList (engine 2) while the sibling exportReport goes through SingleCaseAlertService.fetchExportData:6968 -> getExportedAlertData -> getAlertFilterCountAndListICR (engine 1) with the identical params. Origin AlertService.groovy:4464; null column emitted at AlertService.groovy:2863 from the map built at AlertService.groovy:794; alias resolved correctly by engine 1 at AlertService.groovy:14952/14990. Attachment image-20260813-102716.png shows the failed export request carrying advancedColumnFilter={"caseNumberWithoutVersion":[...]}, filterList={}, recordsFiltered=1. On fdr-custom Postgres the engine-2 form returned 'UndefinedColumn: column this_.null does not exist' while the engine-1 form returned exactly 1 of 656 rows for exec config 226012; view_instance id=7595659 had advanced_column_filter=NULL, ruling out the viewInstance fallback. Note the earlier attempt (pvsignal PR #20314) hardcoded caseNumberWithoutVersion->caseNumber inside criteriaConditions -- it fixes one field on the wrong engine and the frontend half (pvs-ng #1316) had to be reverted (#1327) because the API still failed.

---

## ICR Category/tag filter counts 0 -> the GORM tag builder joined agg_* tables for a single-case alert (silent zero, no error)   <!-- learned:single-case-tag-filter-silently-joins-aggregate-tables -->
_Learned from PVS-99776 · 2026-08-18 · confidence 0.88 · route A_

**Applies when:** A count, badge or export reads 0 (or a negative/IS_EMPTY filter matches everything) for a tag / Category / Categories advanced filter, while the corresponding grid shows the filtered rows - especially ICR / single-case Detection Summary or Signal Summary exports, which resolve rows through getAlertFilterIdList (GORM criteria) rather than getAlertFilterCountAndListICR (dynamic SQL). Also whenever a shared SQL builder is refactored to extract one alert family's logic into helpers: check every remaining branch for that family's table names and correlation keys. Sibling pattern: icr-grid-filters-use-sql-engine-not-gorm-criteria (which engine an ICR path picked); this one is about the wrong TABLE FAMILY inside the GORM engine, which PVS-103158's routing fix does not cover because it only reroutes when advancedColumnFilterMap is present.

PVS builds the Category/tag predicate in TWO places, and each alert family has its OWN tag tables. Native ICR dynamic SQL: AlertService.tagSql -> generateSqlForTag (grid basic advanced filter) and handleAlertTags -> generateSqlForCategories (grid column filter), both correlating single_global_tags.GLOBAL_CASE_ID = <alert>.global_identity_id and SINGLE_CASE_ALERT_TAGS.single_alert_id = <alert>.id. GORM sqlRestriction: criteriaConditionsTags -> generateSqlRestrictionTagSql, used by getAlertFilterIdList and therefore by the Detection Summary export. In generateSqlRestrictionTagSql the aggregate operators return early (buildTagSqlForAggregate / buildLikeTagSqlForAggregate), so ONLY single-case domains reach the final branch - which means any helper named for the aggregate family there (e.g. resolveAggTagTable -> agg_case_alert_tags, or agg_global_tags.global_product_event_id) is wrong by construction. The failure mode is SILENT: a single_case_alert id is never an agg_alert_id, so the predicate is valid SQL that matches zero rows - the grid (native SQL) shows the filtered cases while the export counts 0, and nothing appears in the log. Correct move: take the tables from aliasPropertiesMap[fieldName] (columnName / subQueryGlobal / subQueryAlert), which advancedFilter.sqlRestrictionAliasTagMap, advancedFilter.onDemand.* and advancedFilter.archived.* already define per domain - never hardcode. Diagnostic shortcut: replay the emitted predicate read-only against Postgres; if it returns 0 while the equivalent single_*/agg_* form returns rows, the join family is the bug, not the filter parsing.

**Evidence (PVS-99776):** PVS-99776: origin AlertService.groovy:10503 (pre-fix the branch used resolveAggTagTable -> agg_case_alert_tags with acat.agg_alert_id = {alias}.id and agg_global_tags.global_product_event_id = {alias}.global_identity_id); symptom at SingleCaseAlertRestController.groovy:1027/1055. On fdr-custom, exec config 215558 (non-COMPANY-ICR-01, adhoc_run=false, is_latest=true) with the tester's own saved filter advanced_filter id=18072750 (criteria: criteriaConditionsTags('tags','CONTAINS','Adult',...) OR the same on 'subTags'), the HEAD predicate matched 0 of 7085 alerts - matching the exported PDF's 'Case Count 0' - while the single_* form matched the 2 alerts the grid listed (2155092/11US000663, 2155137/00US001054). The correct reference shape was already in the same class at generateSqlForTag / generateSqlForCategories. Two earlier fixes missed it: PR #20118 fixed only the MissingPropertyException, and PVS-102297 then re-declared the missing locals FROM resolveAggTagTable, which is what put the aggregate tables on the single-case path.

---

## Timestamp differs between a grid and its GSP detail page -> the detail render call site passes server.timezone where the grid passes the user's preference   <!-- learned:grid-vs-gsp-detail-timezone-split-at-call-site -->
_Learned from PVS-103619 · 2026-08-18 · confidence 0.93 · route A_

**Applies when:** A ticket reports the same date/time field showing different values (or a whole-offset difference) between a list/grid screen and a Grails GSP detail screen, or 'timestamp is in UTC instead of user timezone'. Fastest confirmation: the delta equals the user's UTC offset (check preference.time_zone in Postgres for the reporting user), then compare the timezone argument at the two render call sites for the same domain field.

PVS resolves the display timezone at the CALL SITE, not inside the formatter, so the same stored instant is routinely rendered twice with two different zones. Grid/list and export paths use 'user.preference?.timeZone ?: Holders.config.server.timezone' (AdHocAlertController.fetchAdhocList:726, createAdhocList:747, findMatchedAlerts:1306, AdHocAlertService:951) and hand it to the domain's briefs()/briefsWithCustomSignal()/getFormattedDates(). GSP detail pages built by AlertHelper.composeDetailRowsForDisplay instead pass grailsApplication.config.server.timezone, which defaults to UTC (grails-app/conf/APP_CONFIG_PVS.csv:1731). When a ticket says a timestamp is 'not as per user timezone' or 'inconsistent between grid and detail', do NOT hunt the formatter (DateUtil is correct) or the GSP — diff the timezone ARGUMENT at the two call sites; the delta will be exactly the user's UTC offset. CRITICAL corollary before you 'fix' it by swapping the argument: in the alerts table detected_date and due_date are persisted at 00:00:00 while disp_last_change is a true UTC instant, so re-zoning the whole row-builder shifts date-only fields back a calendar day for every negative-offset user (2026-08-18T00:00:00Z renders 17-Aug-2026 under America/New_York). Re-zone the genuine timestamps only, and leave midnight-stored date-only fields on the server timezone. Also note the detail page's visible values come from the 'rows' model key via _properties_panel.gsp, NOT from the 'attributes'/'statusAttributes' keys that the same action also passes — buildAttributes (AlertUtil.groovy:401) does no date formatting at all, so grepping for the label leads to the wrong model key.

**Evidence (PVS-103619):** PVS-103619: origin AdHocAlertController.groovy:1271 passed grailsApplication.config.server.timezone (UTC) into AlertHelper.composeDetailRowsForDisplay, whose dispLastChange branch at AlertHelper.groovy:78 formats with it, while the grid path at AdHocAlertController.groovy:726 -> AdHocAlert.getFormattedDates:452 used the user's preference. On SIAB Formal, alerts id=7213465 (ADH_92) with tester preference.time_zone='Asia/Kolkata' produced 11:20:13 AM on the detail page vs 04:50:13 PM in the grid — exactly +05:30. Same query showed detected_date='2026-08-18 00:00:00' and due_date='2026-09-02 00:00:00' (midnight), and preference rows include 196 America/New_York + 17 EST5EDT users, which is what ruled out a blanket timezone swap.

---

## Sorting a *Faers / json-backed grid column 500s with 'column "<col>" does not exist' -> the column is wrongly in AlertService listColName, which shadows the json branch   <!-- learned:faers-json-columns-shadowed-by-listcolname-in-orderquery -->
_Learned from PVS-103636 · 2026-08-18 · confidence 0.94 · route A_

**Applies when:** A grid sort (or any dynamic ORDER BY) returns HTTP 500 / a generic 'An error occurred' toast, and the backend log shows org.hibernate.exception.SQLGrammarException 'column "<something>" does not exist' where <something> is a camelCase UI column name lowercased - especially for FAERS/VAERS/VIGIBASE/JADER-suffixed statistic columns on aggregate alert grids, or when one of a paired column (EB05 vs EB95, new vs cum) sorts fine and the other does not.

AlertService.orderQuery is a long if/else-if chain and EARLIER branches shadow later, more correct ones. The listColName branch (and its 'name in optionalFields' sub-branch, which emits CAST(<value> AS INTEGER)) is evaluated BEFORE isFaersStratificationColumn(), which is the branch that knows FAERS EBGM values live in the faers_columns JSON on AGG_ALERT rather than in columns of their own. Any json-backed column name that leaks into the listColName / optionalFields literals therefore gets emitted as a bare SQL identifier and 500s the whole grid with SQLGrammarException 'column "<lowercased name>" does not exist'. Diagnostic shortcut: the error message is the column name lowercased by Postgres, so grep the order literals for that camelCase name; and check its SIBLING column (eb05 vs eb95, new vs cum) - if the sibling sorts fine, the difference is which order-chain branch each one lands in, not the data. Note the literals are DUPLICATED: orderClosure (used by the on-demand-runs path) and buildOrderClosure (used by generateAlertList / generateAlertListForRest, i.e. the GSP and NG grids) carry byte-identical listColName/optionalFields maps, plus a third near-copy in AdhocDataMiningService - fix every copy or the bug survives on a sibling screen. Corollary: getFaersColumnValue()/transient faersColumnMap in the domain is the tell that a field has no DB column of its own.

**Evidence (PVS-103636):** PVS-103636: prod log fdr-custom 2026-08-18 13:45:48 'ERROR: column "eb95faers" does not exist'. Origin AlertService.groovy:4459 (buildOrderClosure listColName contained "eb95Faers") + :4505 (optionalFields "eb95Faers":"eb95Faers"), duplicated at :2040/:2086 in orderClosure; emitted by the CAST(... AS INTEGER) line in orderQuery (AlertService.groovy:2313). The correct branch, isFaersStratificationColumn (AlertService.groovy:1869, used at :2402), emits ((FAERS_COLUMNS)::jsonb ->> 'eb95Faers')::numeric + 0. information_schema on fdr-custom: no eb95faers/eb05faers column in ANY table; faers_columns exists on agg_alert and archived_agg_alert. Replay on agg_alert exec_configuration_id=180581: HEAD form -> UndefinedColumn; fixed form -> rows ordered 37.319, 28.569, 24.7. eb05Faers was absent from listColName, which is exactly why only EB95 (F) failed.

---

## Column-filter suggestion offers a value that filters to zero rows -> the suggestion projection COALESCEs a missing JSON key to 0 while the filter predicate does not   <!-- learned:absent-json-count-key-coalesced-to-zero-in-suggestion-list -->
_Learned from PVS-103398 · 2026-08-19 · confidence 0.88 · route A_

**Applies when:** An ADMC / aggregate on-demand / data-mining grid column filter's suggestion list shows a value the grid does not display (typically a lone '0' where the cells show '-'), or applying a suggested value returns an empty grid; or an ADMC export prints the literal text 'null' for some count columns while others print 0. Fastest confirmation, read-only: SELECT count(*) FILTER (WHERE new_counts_json LIKE '%<field>%') on the alert_configuration_id -- if it is 0 the key was never written, so check AGG_RPT_FIELD_MAPPING.ENABLED for that NAME on the pva datasource, then replay the suggestion projection with and without its COALESCE and compare against the filter predicate criteriaConditionsForNewColumnsAdhoc emits.

PVS builds a grid column's suggestion list and the predicate that applies that filter in two different places, and they can disagree about a MISSING key. For the ADMC / aggregate-on-demand count columns the values live in the NEW_COUNTS_JSON clob on adhoc_data_mining_alert / aggregate_on_demand_alert, and NEW_COUNTS_JSON only contains a key for the count fields that were ENABLED in AGG_RPT_FIELD_MAPPING (PVA/Oracle) at the moment the alert executed -- AthenaDataFetchingService.processTemplate builds the mart SELECT with 'if (it.isNewColumn && it.keyId && it.enabled)', and AdhocDataMiningService.parallellyCreateAODMAlert / AggregateOnDemandAlertService.generateCountsJson only write the key when data.containsKey(dbKey). So 'key absent' means 'never collected' and must stay distinct from 'the value is 0'. AlertService.generateSuggestionForADMC projected DISTINCT COALESCE(CAST(SUBSTRING(new_counts_json FROM regex) AS NUMERIC), 0), turning absence into a real 0, while criteriaConditionsForNewColumnsAdhoc filters on (NEW_COUNTS_JSON::jsonb ->> field)::integer with no COALESCE -- so the list offered '0' for a column the grid renders '-' and selecting it emptied the grid. When a ticket says a filter dropdown shows a value the grid does not show, or that picking a suggested value returns nothing, diff the COALESCE/NULL handling of the suggestion projection against the filter predicate for the same field before touching anything else; also fix the sibling COUNT(DISTINCT ...) total-count projection, and keep the DISTINCT projection and the ORDER BY expression byte-identical because Postgres rejects a SELECT DISTINCT whose ORDER BY is not in the select list. Two corollaries for the same blob: an absent key concatenated into an export string ('    ' + row.name) prints the literal 'null', and a JSON null read via value.toString() hits Groovy NullObject.toString() and also prints 'null' -- the codebase's placeholder is Constants.Commons.DASH_STRING. And a cumulative mart column must be derived by rewriting only the leading NEW_ prefix: a global replace('NEW','CUMM') breaks any key whose body contains NEW.

**Evidence (PVS-103398):** PVS-103398 on fdr-custom: adhoc_data_mining_alert config 118491 has 21139 rows and 0 containing 'newLtCount' or 'newFatalAeCount' while every other new-column pair is present. Origin AlertService.groovy:6126 (suggestion projection) with its twin at :6361 (total_count); filter predicate AlertService.groovy:3253. HEAD projection returned [0] / COUNT 1, no-COALESCE returned [NULL] / COUNT 0, control newLitCount returned 0..6 / COUNT 7 unchanged under both; the offered value matched 0 of 21139 rows via (new_counts_json::jsonb ->> 'newLtCount')::integer = 0 while newLitCount = 0 matched 20667. Export 'null' at DataMiningResultRestController.groovy:870 and DataMiningResultController.groovy:308; toRestDto null at AdhocDataMiningAlert.groovy:709 (4084 rows carry "hlt":null) versus the existing guard at toDto:411. Cum-column derivation: AdhocDataMiningService.groovy:956 and AggregateOnDemandAlertService.groovy:490 -- REPORT_FATALNEW_FLG -> NEW_FATALNEW_COUNT -> global replace gave CUMM_FATALCUMM_COUNT, and PVA all_tab_columns shows CUMM_FATALNEW_COUNT on the PVS_APP_AGG_COUNTS_* tables with CUMM_FATALCUMM_COUNT in none.

---

## ICR grid shows a category the Categories modal does not -> local pvs_global_tag cache vs pvcc, desynced by pvcc's ""/0 NULL sentinels   <!-- learned:pvcc-null-sentinels-desync-local-category-cache -->
_Learned from PVS-103660 · 2026-08-19 · confidence 0.88 · route A_

**Applies when:** A category/tag appears on an ICR, adhoc-ICR or aggregate grid but the Categories modal for the same row says 'No data available in table' (or vice versa), or any ticket where a category count/badge/export disagrees with the grid. Fastest confirmation, all read-only: get case_id + case_version + global_identity_id from single_case_alert; query PVR_DB_APP.CAT_FACT_CASE_G for that CASE_ID and look at IS_DELETED plus UPDATED_BY/UPDATED_DATE; then replay the exact finder deleteGlobalTag uses against Postgres - 'tag_text=X AND sub_tag_text IS NULL AND global_id=Y' - and compare its row count to the same predicate without the sub_tag_text clause. A present row that the NULL-keyed form misses means sub_tag_text is '' and this pattern applies. Also apply it proactively whenever a pvcc sentinel is fixed for one column: check the sibling columns of the same row in the same change.

PVS categories live in TWO stores and the divergence is the bug, so decide which one is right before fixing. (a) Grid/list cells render rowData.alertTags from the local Postgres cache pvs_global_tag + single_global_tags (single_case_alert_tags / agg_global_tags for the other families). (b) The Categories MODAL and its save go straight to pvcc: commonTagRest/getQualAlertCategories|getQuanAlertCategories -> CommonTagService.getQualAlertCategories -> getTagData -> GET {pvcc.api.url}/pvcc/api/category with grpId + comma-joined grpParams. pvcc is the system of record and soft-deletes (IS_DELETED=1), so 'modal empty but grid shows a chip' almost always means the category WAS deleted and the local cache did not follow - the modal is right and the grid is stale. Locating pvcc data: it is on the pva/Oracle datasource in schema PVR_DB_APP (CAT_FACT_CASE_G global / CAT_FACT_CASE_A alert-level / CAT_FACT_PE_* / CAT_FACT_LIT_*, with CAT_FACT_GRP_REF[_DTLS] defining each grpId's param columns) - PVD_MART owns same-named near-empty decoy copies, so always qualify the owner or you will conclude 'no pvcc row' from the wrong schema. Its IS_DELETED / UPDATED_BY / UPDATED_DATE columns give you a dated audit trail of who removed a category. The recurring defect class: pvcc's REST layer reads Mart columns with ResultSet.getLong/getString, so SQL NULL comes back as 0 for numbers and "" for strings, and PvsGlobalTagService.fetchPvsGlobalTagObject - reached only from refreshGlobalTagsForCaseId (ETL sync / version propagation) - persists those sentinels verbatim. Any local row written that way is then unmatchable by the pvcc callback, because PvsAlertTagService.persistCategories -> PvsGlobalTagService.deleteGlobalTag / updateGlobalTag resolve the row with findBy...SubTagText(..., null, ...), which GORM renders as 'sub_tag_text is null'. The failure is SILENT (deleteGlobalTag just returns null; nothing logged), so it shows up only as a phantom chip. Fix at that one choke point and add a backfill migration - never patch the grid SQL or the Angular component, and never make the modal read the local cache (that resurrects a category a user deliberately deleted). Corollary for triage: a sub_tag_text='' / sub_tag_id=0 row also carries exec_config_id=0 + auto_tagged=true + created_by NULL, which is the fingerprint of the refresh path as opposed to buildTagList (which passes a real execConfigId); and the alert-level twin savePvsAlertTag is NOT exposed, because populateAlertTagsForVersions builds its CategoryDTOs inside PVS rather than from the pvcc payload.

**Evidence (PVS-103660):** PVS-103660 on fdr-custom: origin PvsGlobalTagService.groovy:415 (pvsGlobalTag.subTagText = subTagName), the string twin of the subCatId 0 -> NULL guard added on the next line by PVS-102150 (commit 1ea7af7b9c, which shipped migration 2026-07-17-pvs-global-tag-subtag-id-zero-to-null.groovy for the same reported symptom). Silent miss at PvsGlobalTagService.groovy:158/232 reached from PvsAlertTagService.groovy:732 via TagRestController. PVR_DB_APP.CAT_FACT_CASE_G ID=345715 (CAT_ID 662 BR_Added, CASE_ID 8451797, VERSION_NUM 2) had IS_DELETED=1, UPDATED 2026-07-02 09:18:50 by khushi.singhal, while Postgres pvs_global_tag id=9446739 still held tag_text='BR_Added' with sub_tag_text='' created 2026-06-11 08:08:02 - so the grid chip outlived the deletion. The NULL-keyed lookup returned 0 rows where the row-present count was 1. Column split: ''=589 (every one with exec_config_id=0 + auto_tagged=true + created_by NULL), whitespace-only=0, NULL=50746. Over 200 pvcc soft-deleted no-sub-category rows, 192 were correctly deleted locally and 7 of 7 no-subtag survivors were '' rows. PVD_MART.CAT_FACT_CASE_G held only 14 rows versus 23384 in PVR_DB_APP, which is what made the wrong schema look like 'pvcc has no data'.

---

## Case-detail export omits a field entirely (label and value) -> the section is IS_ROW_LEVEL=1 and the pivot filtered on value truthiness   <!-- learned:row-level-case-detail-sections-drop-empty-field-labels -->
_Learned from PVS-103672 · 2026-08-20 · confidence 0.93 · route A_

**Applies when:** A ticket says a case detail / case form export is missing fields, blank fields, or labels, especially when it names some sections as broken and others as fine, or contrasts one environment with another. Fastest confirmation, all read-only: (1) query CASE_DETAILS_SECTION on the pva Oracle source for IS_ROW_LEVEL — if the broken sections are the 1s and the working ones the 0s, this is it; (2) query VW_CASE_DETAILS_FIELD_MAPPING.IS_FIELD_HIDDEN_IF_NULL for those sections to establish which fields are SUPPOSED to print; (3) do not expect a log line — the omission is silent, nothing throws.

A case-detail/case-form export section renders in ONE of two layouts, chosen by CASE_DETAILS_SECTION.IS_ROW_LEVEL on the pva/Oracle datasource (NOT in Postgres — the config table is not there). IS_ROW_LEVEL=0 goes through CaseDetailReportBuilder.addCaseDetailsColumns: one COLUMN per key of sectionMap, so an empty value still prints under its heading. IS_ROW_LEVEL=1 goes through pivotSectionRows + applyRowLevelSubReport: one label/value ROW per field, where the label exists only as part of the emitted row — so any 'if (value)' guard in the pivot deletes the FIELD, not just its value. That asymmetry is the whole signature of this bug class: 'fields with no values are missing from sections A and B but fine everywhere else' means A and B are the row-level sections, and the fix belongs in the pivot, never in the grid/GSP/Angular or the section SQL. Three corollaries worth knowing before debugging any case-detail export: (1) suppressing an empty field is CONFIGURATION — VW_CASE_DETAILS_FIELD_MAPPING.IS_FIELD_HIDDEN_IF_NULL, consumed as fieldConfigMap.hideNull and applied upstream in CaseInfoService.putValueInSectionMap by REMOVING the field key from the row maps — so a field that still reaches the renderer is one the client asked to see, and a second value-based filter downstream is always wrong; (2) CaseInfoExportService scrubs the screen's '-' placeholder to null before the report is built, so the fields a screenshot shows as '-' are exactly the ones an emptiness filter drops, which is the fastest way to predict the symptom set from a screenshot; (3) Groovy truthiness makes a whitespace-only value ' ' survive such a filter, so one blank-looking field staying while its identical-looking siblings vanish is a tell for a truthiness guard rather than a data problem. The same row-level pivot with the same guard exists independently in CaseFormReportBuilder (RowLevelSubreportDataSource) and the streaming CaseFormOutputFilter — check which export the ticket is actually about, and fix only that one.

**Evidence (PVS-103672):** PVS-103672 on fdr-custom: origin CaseDetailReportBuilder.groovy:580 pivotSectionRows ('if (value)'), added by the 7.1.02 merge f53f9ec21c, reached from buildReport:265-268; hideNull applied at CaseInfoService.groovy:848 from the map built at :606; '-'->null scrub at CaseInfoExportService.groovy:78. CASE_DETAILS_SECTION returned IS_ROW_LEVEL=1 for exactly 'Case Information', 'Patient Information' and 'Dosage Regimen' and 0 for Pregnancy/Product/Event, matching the ticket's broken-vs-working split; IS_FIELD_HIDDEN_IF_NULL was NULL for all 13+5 fields of the two broken sections. Executing the HEAD-compiled method on case US20260565578 v1 returned 12 of 13 Case Information rows (Pregnancy dropped) and 3 of 5 Patient Information rows (Gender, Race dropped) with 'Age with Units' surviving as ' ', reproducing attachment image-20260819-114649.png exactly; after the fix, 13/13 and 5/5. The sibling pivot with the same guard is CaseFormReportBuilder.groovy:646-649.

---

## Saved view's column filter/sort lost when switching views and back -> the cached viewsList object was aliased into PVDataTableService, which deletes filter keys in place   <!-- learned:cached-view-instance-aliased-into-mutating-datatable-service -->
_Learned from PVS-103668 · 2026-08-20 · confidence 0.93 · route A_

**Applies when:** Any ticket saying a saved view's column-level filter, sorting or other grid state is 'not retained' / 'lost' / 'reset' after navigating away and back, or conversely that a filter appears on a view where it was never saved - especially when the reporter notes it looked fine right after saving. First move, read-only and decisive: SELECT advanced_column_filter, sorting FROM view_instance WHERE id = <viewId>. If the saved value is still there, the persistence layer is exonerated and the bug is client-side in-memory; go straight to the reference hand-off between the cached viewsList view instance and PVDataTableService rather than anywhere in pvsignal.

In pvs-ng, ViewsComponent fetches the view list ONCE (views.component.ts:94) and caches it in this.viewsList; every later tab click just emits the live cached object (updateCurrentViewInstance, views.component.ts:108-111). That cache is the only in-memory source of a view's saved state until a full page reload. Meanwhile PVDataTableService (@rxlogix/ui-sdk/datatable, node_modules - NOT in either PVS repo) takes OWNERSHIP of the models handed to it and mutates them in place: setFilterAndSortingModels starts with clearAllFilters(), which walks Object.keys(this.filterModel) and does 'delete this.filterModel[columnName]' on the object assigned by the PREVIOUS call; updateFilterModel writes this.filterModel[columnName] directly; multi-sort pushes into the sortingModel array it was given. So passing this.currentViewInstance.advancedColumnFilter (or .sorting) by reference means selecting view B silently strips view A's saved filter out of the cache, and re-selecting A restores nothing. The signature that pins this class of bug fast: the DB row is intact (query view_instance.advanced_column_filter), the backend log is silent, the state is correct immediately after saving and correct again after F5 - it only dies on in-app switching. So do NOT hunt the save path, the Grails controller, or ViewInstanceService; clone the model at the hand-off in populateViewSortingAndFiltering (alert-details-handler-service.model.ts). Generalise it: never hand a stateful ui-sdk service a reference into a cache that outlives the call. Fixing it in the base handler covers all five grids at once (ICR, aggregate, adhoc-aggregate, ADMC, alert-adhoc all extend BaseAlertDetailsHandlerService), and the aliasing leaks the other way too - a newly applied filter gets written back into the cached view instance, so a filter can also appear to 'stick' on a view that never saved it.

**Evidence (PVS-103668):** PVS-103668 on fdr-custom: origin pvs-ng alert-details-handler-service.model.ts:526 passed currentViewInstance.advancedColumnFilter by reference; the in-place delete is at rxlogix-ui-sdk-datatable.mjs:152/157 reached from setFilterAndSortingModels at :173-178, with the direct write at :120. Postgres showed view_instance id=19142576 ('prod f3') still holding {"productName":[{"include":true,"values":["ALL-LIC-PROD","Levicit"],"term":"","type":"TEXT","operator":"CONTAINS"}]} while the tester saw no filter, and id=7595659 ('System View') NULL; the 6h log tail for ViewInstance|advancedColumnFilter|updateView|saveView returned no lines, confirming the failure is silent. A spec replaying select(savedView)->select(systemView)->select(savedView) against the real PVDataTableService failed 3/3 at HEAD ('Expected object to have properties productName') and passed 3/3 after cloning both models with structuredClone; tsc -p tsconfig.app.json --noEmit exited 0.

---

## Bulk-save writes one value for every row (redundant alert name / wrong config) -> a batch-level scalar read from alertListObj[0], not the save or the display   <!-- learned:bulk-save-batch-scalar-from-row-zero-collapses-cross-alert-r -->
_Learned from PVS-103690 · 2026-08-20 · confidence 0.93 · route A_

**Applies when:** A count, label, name or link is identical/'redundant' for every row of something the user just bulk-saved ('All Selected', bulk disposition, bulk assign, bulk tag), or a saved attribute is attributed to the wrong alert — especially when the reporter came from the aggregate DASHBOARD and a sibling field on the same row is correct. Fastest confirmation, all read-only: (1) find the controller action's service method and grep it for `[0]` — any `alertListObj[0].x` / `list[0].x` assigned to a variable used inside the per-row loop is the bug; (2) run the `t.config_id <> erc.config_id` join above to count corrupted rows and get a dated batch (group by date_created to the second — one bulk save writes all its rows within ~1s under one modified_by); (3) confirm the frontend really sends the value per row (in pvs-ng the bulk builders map over selectedAlerts, e.g. comments-modal.component.ts bulkAdd()) before blaming the client. Expect NO log line — the failure is a silently wrong column, nothing throws.

PVS bulk-save endpoints that accept a JSON ARRAY of rows routinely hoist scalars out of element [0] and apply them to the whole batch. AlertCommentService.createAlertComment does exactly this: `configId = Long.valueOf(alertListObj[0].configId)` (:454) and then `commentObj.configId = it.getAt('isAlertBursting') ? it.getAt('configId') as Long : configId` (:502) — the per-row configId the client sends is DISCARDED for every non-bursting save, so all rows collapse onto the FIRST selected row's alert. isFaers/isVaers/isVigibase/alertType/executedConfigId are hoisted the same way at :454-460 and carry the same latent risk. This is invisible on any single-alert screen and only fires from the aggregate DASHBOARD grid (callingScreen=dashboard), which is the one aggregate grid whose rows span MULTIPLE alerts because AggregateCaseAlert.toRestDto emits per-row configId/exConfigId (AggregateCaseAlert.groovy:1128-1129) — so 'works on the alert review screen, broken from the dashboard' is the signature, and any repro must use the dashboard grid. The diagnostic tell that separates this from a display bug: one derived field is wrong for all rows while a SIBLING field derived from a different per-row column is right. Here alert_name is persisted at save time from Configuration.get(configId).name (AlertCommentService.saveCommentForTriggeredAlerts:665) so it inherits the collapsed configId, while the row's hyperlink is built from the row's own execConfigId (getOtherAlertsCommentHistory:1723) and stays correct — 'the label is wrong but the link opens the right thing' means the defect is in a PERSISTED column written by the save path, not in the renderer or the list query. Do NOT patch the Angular component, the DTO or the listing SQL. Two corollaries: (1) for aggregate alerts the config id is fully determined by the executed config — agg_alert.alert_configuration_id = ex_rconfig.config_id holds for every row (2,118,821/2,118,821 on fdr-custom) — so `SELECT count(*) FILTER (WHERE t.config_id <> erc.config_id) FROM <t> JOIN ex_rconfig erc ON erc.id = t.exec_config_id` is a one-query corruption detector AND makes a backfill provably exact; scope it by rconfig.type='Aggregate Case Alert' because EVDAS/single-case ex_config_id does not refer to ex_rconfig (10/10 EVDAS rows look 'mismatched' purely from id collision). (2) When fixing such a hoist, resolve the value into a local BEFORE any Grails criteria closure: an unqualified helper call inside `createCriteria{}` is intercepted by the criteria builder's methodMissing, and in createAlertComment the resulting exception would be swallowed by the method's own try/catch and only surface as isSuccess=false.

**Evidence (PVS-103690):** PVS-103690: origin AlertService... AlertCommentService.groovy:454 + :502; alert_name written from Configuration.get(commentObj.configId).name at :665; correct-by-contrast hyperlink from ach.execConfigId at :1723; rendered verbatim by AlertCommentHistory.toDto:60 into pvs-ng comment-table.config.ts:243 alertNameColumn. On fdr-custom (Postgres, pvs_web_app): 24/924 alert_comment_history and 24/561 aggregate alert_comment rows had config_id <> ex_rconfig.config_id; the batch at date_created 2026-04-27 12:48:46-47 by pvsauto188 wrote 10 rows across configs 23/46/48/51/66469 all stamped config_id=66469 alert_name='EV+Vigi+SAf Int test'. Replaying the All-Alerts display (max(id) per exec_config_id) for PEC PARACETAMOL/Rash returned 28 entries with only 12 distinct alert_name values — 10 sharing 'Aggregate Alert-Scheduled', 8 sharing 'RX713AGG' — versus 28 distinct names when resolved from each row's own exec_config_id, reproducing the ticket exactly including 'clicking the alert name opens the actual alert'. The agg_alert invariant checked out at 0 mismatches over 2,118,821 rows, and all 924 history rows resolve to rconfig.type='Aggregate Case Alert'. Fixed by resolveRowConfigId() hoisted out of the criteria closure (AlertCommentService.groovy:437-450, 507, 514, 525) plus a scoped Liquibase backfill whose predicates dry-ran to exactly 24+24 rows.

---

## "Works up to N characters, fails AT N" on a TinyMCE field -> the column is varchar(N) but the editor counts PLAIN text and posts HTML (+7 minimum)   <!-- learned:richtext-plain-char-cap-vs-varchar-column-width -->
_Learned from PVS-103686 · 2026-08-20 · confidence 0.95 · route A_

**Applies when:** A ticket says a save/send/export works for shorter input but fails, does nothing, or gives no error at a round character limit (8k, 4k, 255) on a rich-text/TinyMCE field -- especially 'mail is not being sent', 'comment not saved', or 'Working fine in <older release>' with no code diff on the path between the two releases (git diff <tag>..HEAD on the whole path came back nearly empty here, which is what redirected me from code to schema). Fastest confirmation, all read-only, in order: (1) information_schema.columns for the target column -- character varying(N) with the UI cap at N is the bug; (2) measure the real overhead on an existing row with length(col) vs length(regexp_replace(col,'<[^>]*>','','g')) plus left()/right() to see the <p> wrapper; (3) find the reporter's failed row -- it will have the timestamp/FK columns NULL with no child row, typically bracketed minutes later by their own shorter successful control attempts; (4) reproduce the 22001 with the json_populate_record trick above. Sibling but distinct: the seeded 'Config shape-drift' pattern is about a backend GETTER's return type on the wire; this one is about the COLUMN WIDTH underneath a field whose UI limit is expressed in a different unit than what is stored.

PVS rich-text mail/comment editors count PLAIN text and post HTML, so the persisted value is ALWAYS longer than the number the user sees. TinyMCE getContent() wraps a single paragraph as '<p>' + text + '</p>' = a constant +7 characters (more per extra paragraph), and the JS helper decodeFromHTML (application.js:630) only decodes entities -- it does NOT strip tags. So a field whose counter caps plain text at N and whose column is varchar(N) is broken at exactly N and fine at N-1: Postgres raises 22001 'value too long for type character varying(N)' on insert. Three things make this class of bug hard to see and are worth knowing before debugging any of them. (a) The domain mapping does NOT protect you: DbUtil.forDialect() (src/main/groovy/com/rxlogix/util/DbUtil.groovy) resolves sqlType per Hibernate dialect and had NO PostgreSQLDialect arm, so on the PVS operational datasource (dataSource.dialect = org.hibernate.dialect.PostgreSQLDialect, APP_CONFIG_PVS.csv:2041) every 'sqlType: DbUtil.longStringType / stringType / mediumStringType' resolved to null and the declared long-text intent was silently dropped -- only Liquibase governs the real width, so ALWAYS read information_schema rather than trusting the domain's static mapping block. (b) A databasechangelog row with exectype='EXECUTED' does NOT prove the DDL took effect -- I found a widening changeset recorded EXECUTED while the column was still varchar(8000). Verify the actual column state, and write widening changesets with a STATE-BASED sqlCheck precondition on information_schema.columns.data_type (onFail MARK_RAN) so they are idempotent AND self-healing, instead of columnExists, which only proves the column is there and gets permanently marked done. (c) The failure is usually invisible in PVS: the mail AJAX handlers define .done with no .fail (rmm_communication.js:787), so a 500 leaves the Send button disabled with no toast, and EmailService.sendEmailHtml/sendNotifyingEmails swallow send errors at log.debug / catch(Throwable) (EmailService.groovy:117, 154-157) -- so 'no log line' means nothing here. Diagnostic shortcut worth reusing for ANY suspected 22001 insert failure, fully read-only and side-effect free: SELECT length((json_populate_record(null::<schema>.<table>, json_build_object('<col>', repeat('x', N)))).<col>) -- varchar_in enforces the typmod, so this raises the identical StringDataRightTruncation the INSERT would, and the same query against a text column returns N, demonstrating the fix. Finally, when the ticket's Expected Result is 'N characters shall be supported', fix the COLUMN, never the counter -- making the counter count HTML would silently give the user fewer than N.

**Evidence (PVS-103686):** PVS-103686 on fdr-custom (Postgres pvs_web_app_db, schema pvs_web_app): signal_email_log.body = character varying(8000) while rmm_communication.js:492 caps contentDocument.body.textContent.length at 8000 and rmm_communication.js:757 posts decodeFromHTML(tinyMCE.getContent()). Overhead measured on the tester's own successful row signal_email_log id=19230678: length(body)=4152 vs tag-stripped 4145 (+7), head '<p>Test Additional Information/CommentsT', tail 'on/CommentsTest </p>' -- so 8000/8000 is persisted as 8007. Reproduced read-only: json_populate_record into pvs_web_app.signal_email_log with 8007 chars -> StringDataRightTruncation 'value too long for type character varying(8000)'; with 8000 -> 8000; the same 8007 into the TEXT column pvs_web_app.audit_child_log.new_value -> 8007. Thrown by signalRMMs.save(flush : true) at ValidatedSignalController.groovy:2534 (and by cascade from the rmmType branch at :2496), which precedes emailService.sendCommunicationEmail at :2555 -- so no mail is attempted. Tester's failed row signal_rmms id=19230535 (description length exactly 8000, 2026-08-20 04:58:30) has email_sent IS NULL and signal_email_log_id IS NULL with no log row, bracketed by their successful controls 19230585->19230586 (body 15) and 19230677->19230678 (body 4152) at 05:01 and 05:03; widest body ever stored on that env was 4152 across 62 rows. Domain intent vs reality: SignalEmailLog.groovy:18 declares 'body sqlType: DbUtil.longStringType' but DbUtilSpec fails at HEAD with DbUtil.stringType == null on PostgreSQLDialect (DbUtil.groovy:57 switch had only MySQL5InnoDB / Oracle10g / Oracle12c arms). Liquibase: changeset 1728377664312-001 of 2024-09-27-Signal-Memo-Report-Configuration.groovy:36 ('ALTER TABLE SIGNAL_EMAIL_LOG ALTER COLUMN BODY TYPE TEXT') is EXECUTED at orderexecuted 2658 / 2025-12-23 07:03:17 -- after every VARCHAR(8000) changeset (orderexecuted 1652-1859) -- yet the column is still character varying(8000), and its sibling 1732537123273-01 for signal_notification_memo.email_body is EXECUTED with that column also still varchar(8000). Fixed with a state-based sqlCheck changeset plus the missing PostgreSQLDialect arm; the env log tail returned '(no matching lines in window)' for every pattern including a bare 'ERROR', confirming logs prove nothing here.

---

## Comment bubble shows on the PEC but the modal is empty in BOTH textarea and history -> the grid's comment key omits configId while the modal's reads require it   <!-- learned:agg-grid-comment-bubble-keyless-vs-config-keyed-modal -->
_Learned from PVS-103694 · 2026-08-20 · confidence 0.93 · route A_

**Applies when:** An aggregate PEC shows a comment bubble (tooltip 'Current Period Comment' or 'Previous Period Comment') but the comment modal opens empty - textarea and/or history - or more generally whenever a count/badge/icon and its detail modal disagree about an aggregate alert comment. Strong additional signal: the comment was added in bulk from the aggregate DASHBOARD with 'All Alerts' scope + 'All Selected' radio, or the ticket mentions several PECs sharing one Product-Event across different alerts. Expect no log line - `evidence logs --pattern 'createAlertComment|alertComment' --since 24h` returns nothing, because the failure is a silently wrong column.

PVS resolves 'does this aggregate PEC have a comment?' in two places with DIFFERENT keys, and the gap between them is a whole bug class. (a) The review/dashboard GRID builds alertCommentMap from AlertCommentService.getAlertCommentByConfigIdList - a raw SQL SELECT filtered ONLY by EX_CONFIG_ID + ALERT_TYPE - and looks the row up by the composite key `${productId}_${pt}_${exConfigId}` (AlertAsyncUtil.groovy:96 and AggregateCaseAlertService.groovy:3661, with a ptCode fallback key from PVS-102929). There is NO config id in that key. The tooltip is then chosen purely from rowData.comment + rowData.isCommentPropagated (pvs-ng action-dropdown.component.ts:267-281). (b) The MODAL's two reads both filter BY config id: listAggregateCaseComments (eq productId, eq eventName, eq configId, eq/le exConfigId by ExecutedConfiguration.isLatest, eq isPropagated false) for the textarea, and listAggCommentsHistory (eq productId, eq configId, eq eventId) for the history section. So ANY writer that stores an alert_comment row whose config_id does not match the alert's own config produces a comment that is visible as a bubble tooltipped 'Current Period Comment' and simultaneously unreachable in the modal - textarea AND history both empty, with no error, no toast and no log line. When a ticket says a comment 'is not available in the modal' but the PEC visibly has a comment, do NOT debug the modal query or the Angular component: diff the stored alert_comment.config_id against ex_rconfig.config_id for that row. The one-query detector is `SELECT count(*) FROM alert_comment ac JOIN ex_rconfig erc ON erc.id=ac.ex_config_id JOIN rconfig rc ON rc.id=erc.config_id WHERE ac.alert_type='Aggregate Case Alert' AND rc.type='Aggregate Case Alert' AND ac.config_id <> erc.config_id`, and the same shape over alert_comment_history.exec_config_id; scope by rconfig.type because EVDAS/single-case exec ids collide with EX_RCONFIG ids. The write-side origin is the row-zero hoist in AlertCommentService.createAlertComment (see the sibling entry bulk-save-batch-scalar-from-row-zero-collapses-cross-alert-r) - this entry is the READ-side signature that tells you the collapse happened, and it is a strictly worse symptom than the redundant Alert Name that ticket reported: the comment is lost to the user, not merely mislabelled. Corollary for triage: the grid bubble matching while the modal misses is a positive fingerprint of a config_id defect specifically, because config id is the ONLY key component the grid does not use.

**Evidence (PVS-103694):** PVS-103694 on fdr-custom: agg_alert id=1093310 (PARACETAMOL/Rash, product_id=6363, pt_code=10037844) belongs to config 82225 'Aggregate Reg' / exec config 141063 (is_latest=true), but the bulk save wrote alert_comment id=16787 with config_id=138622 ('RX713AGG'). Replaying the three reads for config 82225: grid key (product_id, pt, ex_config_id) = 1 row; listAggregateCaseComments form (AlertCommentService.groovy:186, eq configId + eq exConfigId) = 0 rows; listAggCommentsHistory form (:1603) = 0 rows. Realigning config_id to ex_rconfig.config_id turns both 0s into 1s, the textarea form returning the tester's own text 'This comment is added for review to all the selected al...' and alert_comment_history id=15225's alert_name resolving RX713AGG -> 'Aggregate Reg'. The detector found 24 corrupted alert_comment rows and 24 alert_comment_history rows (16 from the reporter's 04:56 and 04:58 batches on 2026-08-20, 8 from a 2026-04-27 batch). Origin AlertCommentService.groovy:454 (configId = alertListObj[0].configId) applied at :502 and in the previousComment criteria at :491. Grid keys read at AlertAsyncUtil.groovy:96 and AggregateCaseAlertService.groovy:3661; tooltip at pvs-ng action-dropdown.component.ts:280. Backfill exactness: agg_alert.alert_configuration_id = ex_rconfig.config_id held for 2118821/2118821 rows with 0 violations.

---

## Config-enabled column missing from an aggregate grid -> the view's selected columns were built from the mart's OPTIONAL flag, and the row dto flattened the cell's map   <!-- learned:config-gated-grid-column-blocked-by-mart-optional-flag -->
_Learned from PVS-103735 · 2026-08-21 · confidence 0.90 · route A_

**Applies when:** A ticket says a column/field/icon does not appear on an alert-details grid after enabling its PV Admin configuration (with or without a restart), or that it appears on ICR but not on Aggregate (or vice versa). Fastest confirmation, all read-only: (1) SELECT jsonb_pretty(column_seq::jsonb) FROM view_instance WHERE name='System View' AND alert_type='<type>' - if the field's {"id":...} entry is outside the 'selected'/'secondary' sections, that is the bug; (2) compare against the sibling alert type's System View, which will have it inside selected.groups.pinnedColumns; (3) SELECT NAME, ENABLED, OPTIONAL, IS_ADHOC_VISIBLE FROM AGG_RPT_FIELD_MAPPING WHERE NAME='<field>' on the pva source and grep the matching *ColumnOrderList in grails-app/conf/application_4.groovy for the field name - OPTIONAL=1 plus no list entry means the field can never be selected; (4) expect NO log line - the omission is silent. Then, before closing, check the row dto's shape for that field (grid map vs export string).

When a PVS grid column is gated by an app config ('enable X') and does not appear even after the config is on and the env restarted, do NOT hunt the Angular component or the config read - the column has to be in the VIEW first. AggregateCaseAlertRestController.fetchFieldsSpecification / SingleCaseAlertRestController.fetchFieldsSpecification build the spec from AlertService.extractColumnData(viewInstance), which walks ONLY the 'selected' and 'secondary' sections of view_instance.columnSeq; anything sitting in the 'safety'/'faers'/'evdas' containers is the available-but-unselected pool and never renders. Those selected columns are (re)built by ViewInstanceService.prepareColumnViewData -> processSelectedContainer, and for a view named 'System View' (Constants.Commons.DEFAULT_VIEW) existingViewData is discarded so the branch runs on EVERY boot via BootStrap.createViewInstances -> updateAllViewInstances -> refreshViewInstanceJSON - meaning 'flip the config and restart' exercises the fresh-build branch, not the preserve-user-selection branch. That branch pins `alertFields.findAll { !it.optional }` and fills otherColumns from `Holders.config.configurations.<columnList>` entries with `optional != false`, so a field that is OPTIONAL in its source AND absent from that columnOrderList lands in neither list and is unreachable. Critically the two alert families get `optional` from different places: ICR/single-case from PVS's own config lists (application_4.groovy scaColumnOrderList, priority optional:false) and aggregate from the external pva mart table AGG_RPT_FIELD_MAPPING.OPTIONAL - which is inconsistent per datasource (priority is OPTIONAL=1 on pva but OPTIONAL=0 on the jader mart). So 'works on ICR, broken on Aggregate' for a fixed/action-style column is the signature; fix it in the PVS builder rather than by editing mart data, both because the mart is owned elsewhere and because it varies per customer. Second half worth checking in the same pass: the aggregate NG grid rows come from AggregateCaseAlert.toDtoWithVisibleColumns (not toRestDto - toRestDto is only used when visibleColumnList is empty), and that method takes an isExport flag; an 'export shows the raw map' ticket is routinely 'fixed' by flattening the value for ALL callers, which silently breaks the grid's customComponent (PriorityComponent reads rowData.priority.iconClass). Diff the live domain's dto against its Archived* twin - the twin usually still has the correct shape - and branch on isExport instead.

**Evidence (PVS-103735):** PVS-103735 on SIAB Formal: view_instance 6703182 ('System View'/'Aggregate Case Alert') had pinnedColumns=[productName,soc,pt] with {"id":"priority","label":"P"} only in the 'safety' container, while the ICR System View 6703173 had the identical entry in pinnedColumns; AGG_RPT_FIELD_MAPPING on pva returned priority ENABLED=1/OPTIONAL=1/IS_ADHOC_VISIBLE=0 versus OPTIONAL=0 on the jader mart, and agaColumnOrderList (application_4.groovy:115+) has no priority entry against scaColumnOrderList:16 optional:false. Replaying that layout through the shipped AlertService.extractColumnData (AlertService.groovy:16346, selected+secondary only at :16389) returned no 'priority' key; pinning it returned [label:P, isSecondary:false, groupName:pinnedColumns] first. Origin ViewInstanceService.groovy:3729 (processSelectedContainer pinnedFields), reached from BootStrap.groovy:2191. Second defect: AggregateCaseAlert.groovy:1997 emitted priority as a bare String since commit 88540f7b87 'pvs-95143: priority data updated in agg alert to show only value in export file', while toRestDto:735 and ArchivedAggregateCaseAlert.groovy:2145 keep the [value, iconClass] map that pvs-ng PriorityComponent (priority.component.html:3-12) requires; AggregateCaseAlertService.groovy:3703 shows the grid/export split via alertDataDTO.isFromExport (set true at export/AggregateCaseAlertExportService.groovy:207).

---

## Count/badge wrong only for ICR (never Aggregate) -> the single-case family maintains the counter by in-memory delta while aggregate recomputes from rows   <!-- learned:icr-counters-delta-maintained-aggregate-recomputed -->
_Learned from PVS-103302 · 2026-08-25 · confidence 0.80 · route A_

**Applies when:** A ticket reports a count, badge, 'Requires Review' number or widget membership that is wrong/stale for an alert whose observations are all review-completed, or a stored count that disagrees with the corresponding list screen. Especially when the same operation behaves correctly on one alert family and not the other, or when a re-reported/cloned ticket persists after a fix to the shared recompute SQL. Fastest confirmation, all read-only on the Postgres operational DB: run the drift query per family - SELECT er.type, count(*) FILTER (WHERE er.requires_review_count::numeric <> cnt.not_rc) FROM ex_rconfig er JOIN LATERAL (SELECT count(a.id) FILTER (WHERE d.review_completed = false) AS not_rc FROM <agg_alert|single_case_alert> a LEFT JOIN disposition d ON d.id = a.disposition_id WHERE a.<exec_configuration_id|exec_config_id> = er.id) cnt ON true WHERE er.is_latest AND er.is_enabled AND er.adhoc_run = false GROUP BY 1 - and look for a negative stored value. Expect no log line; the failure is a silently wrong column.

PVS keeps EX_RCONFIG.DISP_COUNTS and REQUIRES_REVIEW_COUNT for two alert families by two different mechanisms, and only one of them self-heals. Aggregate: AggregateCaseAlertRestController.changeDisposition, AggregateCaseAlertRestService.changeAlertLevelDisposition and AggregateCaseAlertRestController.revertDisposition all run an authoritative recompute from the alert rows (SignalQueryHelper.updateDispCountInExecutedConfiguration + updateRequireReviewCountForExecutedConfiguration) after the @Transactional service call commits. Single case / ICR (and EVDAS, and both legacy GSP controllers): no recompute at all - the counters are only ever adjusted by AlertService.updateDispCountsForExecutedConfiguration -> mergeDispReviewCountMaps, which computes 'stored - removed + added' from DashboardCountDTO maps built during the request. A single missed delta is therefore PERMANENT, and the drift is silent (no exception, no log line). Two consequences worth knowing before debugging any count/badge/widget ticket: (1) a negative stored count is definitive proof the delta path is at fault, not the data - it can only arise when prevDispStatusMap[d] - prevDispCountMap[d] goes negative, i.e. more rows were moved out of disposition d than the stored map recorded; (2) the fastest triage is the family contrast query - compare the stored value against a GROUP BY over the alert rows for BOTH families in one pass, because 'aggregate exact, single case drifted' immediately localises the bug to the missing recompute rather than to the widget SQL, the DTO or the Angular component. Do not chase the frontend: the dashboard Alerts widget's membership test is nothing but 'er.requires_review_count <> 0' in SignalQueryHelper.getReviewTypeQuery, gated by config.show.all.alerts.on.widget (default false). Table trap when reusing the aggregate recompute for ICR: agg_alert/archived_agg_alert key the executed configuration on EXEC_CONFIGURATION_ID, single_case_alert/archived_single_case_alert on EXEC_CONFIG_ID. Corollary for clone tickets: a fix that repairs one family's recompute predicate (PVS-101268 changed 'review_completed = FALSE OR closed = FALSE' to 'review_completed = FALSE') can be fully correct and still leave the ticket reproducible, because the other family never reaches that SQL at all - verify per family before concluding already_fixed.

**Evidence (PVS-103302):** PVS-103302 on fdr-custom: 0 of 4379 aggregate configs had drifted disp_counts and 0 of 6512 drifted requires_review_count, versus 234 of 2538 and 228 of 2538 for Single Case Alert, one at requires_review_count = '-50' (ex_rconfig 239155, 51 rows). ex_rconfig 58015/58223 held requires_review_count '15' and disp_counts {"22":15,"34":1} while all 16 single_case_alert rows were on disposition 34 'Non-Valid Observation' (review_completed=true); 15 of them showed disp_last_change NULL + is_disp_changed=true + 15 DispositionChange activities at 2026-03-02 13:03:27, the fingerprint of the bulk HQL update in AlertService.changeAlertLevelDisposition:8031 which sets dispPerformedBy/isDispChanged/reviewDate but not dispLastChange. Origin: SingleCaseAlertRestController.changeAlertLevelDisposition:743 / changeDisposition:783 / revertDisposition:1342 had no recompute, against the aggregate twins at AggregateCaseAlertRestController.groovy:693 and 1766 and AggregateCaseAlertRestService.groovy:409. Delta arithmetic at AlertService.groovy:8473 and mergeDispReviewCountMaps:12413. Widget filter at SignalQueryHelper.groovy:6220, flag default at APP_CONFIG_PVS.csv:2251 (confirmed false in the Rx debug console, attachment image-20260529-065419.png). The parent fix commit 54c5f0c5f6 (PVS-101268) touched only the shared SQL predicate, which the ICR path never executes. Replaying the patched single-case SQL read-only for 58015/58223 returned review_count = 0 and {"34": 16}.

---

## Legacy GSP action silently does nothing (stale cache, generic error toast) -> it calls a service method renamed away, left behind by a backport merge-forward   <!-- learned:gsp-controller-dangling-service-call-from-backport-merge -->
_Learned from PVS-103301 · 2026-08-25 · confidence 0.85 · route B_

**Applies when:** A count/badge/gate is stale after a user action on a legacy GSP screen while the NG/REST screen behaves; or a ticket is a CLONE that still reproduces after a fix landed and verified in the service/SQL layer; or the reported error is a generic 'app.label.*.error' toast while the underlying data change actually persisted. Also apply proactively when reviewing any commit whose message says 'backport' or 'merged <branch> and resolved conflict' and that touches a controller.

When a PVS ticket says a cached count/flag stays stale after a user action, and the modern REST/NG twin of that action works, do NOT re-fix the SQL or the service - check whether the LEGACY GSP controller action still resolves. Groovy dispatches service calls dynamically, so a controller that calls a renamed/removed service method compiles cleanly and only throws MissingMethodException at runtime, inside the action's own catch(Exception) - which downgrades it to a generic error toast (and here only e.printStackTrace(), so nothing reaches the app log). Backport merge-forwards are the usual source: the controller half of a backport lands on a line whose service API has already moved on. Three checks, all cheap: (1) for every `<x>Service.<method>(` in the suspect action, grep the service class for that exact method name - a zero-hit is the bug; (2) diff the GSP action against its REST twin, since PVS keeps both and they drift (AggregateCaseAlertController vs AggregateCaseAlertRestController/RestService, SingleCaseAlertController vs SingleCaseAlertRestController); (3) `git log -S'<oldMethodName>'` on both files to find the rename commit and the backport that reintroduced the old name. Beware two things that hide this: a Spock Mock(SomeService) absorbs undeclared calls, so a controller spec asserting the action's happy path passes anyway; and the stale specs that shipped with the backport fail with the identical MissingMethodException, so a red spec naming the missing method is a direct pointer to the live defect. PVS-specific corollary for disposition counts: GROUPED_ALERT_INFO.DISP_COUNTS (what AlertLevelReviewService.isWorkFlowUpdateAllowed reads for a grouped alert) is refreshed by exactly ONE path, AggregateCaseAlertService.updateDispCountsForExConfigAndGroupedConfig -> fetchAllGroupedInfoConfigsId -> updateDispCountOfGroupedAlertInfos -> getDispCountsForGroupedAlertInfo. The exec-config-only variant does not touch it, and neither does the delta path AlertService.updateDispCountsForExecutedConfiguration, so any disposition-mutating action that does not call the ...AndGroupedConfig method leaves a grouped alert permanently blocked.

**Evidence (PVS-103301):** PVS-103301: AggregateCaseAlertController.groovy:3892 and :3951 called aggregateCaseAlertService.notifyUpdateDispCountsForExConfig(...), removed when it was renamed to ...ForExConfigAndGroupedConfig in 8cb1209632 (Nov-2024) - `git show 9df34aba0b:...Service.groovy | grep -c 'void notifyUpdateDispCountsForExConfig('` = 1 versus 0 at HEAD, with the controller call sites arriving from the 6.2.3.1 backport 9df34aba0b (Mar-2026), whose third call site at :3738 in changeAlertLevelDisposition was dropped entirely. Reproduced by driving controller.changeDisposition through a stub that raises MissingMethodException for undeclared methods: fails on response.json.status at HEAD, passes after the fix. Independently, AggregateCaseAlertServiceSpec.groovy:2446/2461/2499 failed at HEAD with the identical exception. Stale-cache chain read at AlertLevelReviewService.groovy:565/573 (dispCountKeys.disjoint(restrictedList) on GroupedAlertInfo.dispCounts), AggregateCaseAlertService.groovy:8705-8804; correct reference implementations at AggregateCaseAlertRestController.groovy:694/1766 and AggregateCaseAlertRestService.groovy:409. Message string emitted at alert_level_review.js:158; screen wired at views/aggregateCaseAlert/details.gsp:112. Note PVS-101268's fix (54c5f0c5f6) corrected updateDispCountInExecutedConfiguration for archived alerts and was fully correct, yet this clone still reproduced because the GSP path never executes that SQL.

---

## Duplicated alert/PEC rows after a resume -> the resume path rebuilds ALL work items unconditionally and the idempotency flag is read once per batch, not per write   <!-- learned:resume-rebuilds-all-work-and-idempotency-flag-read-once-per- -->
_Learned from PVS-102939 · 2026-08-25 · confidence 0.78 · route B_

**Applies when:** A ticket reports the same row/PEC/entry appearing multiple times on an alert details or review grid (especially in an exact 2x multiple), or any 'duplicate records' report on something that was resumed, re-run or executed by a scheduled job. Also apply proactively when reviewing any resume/retry path, any Quartz job with a short repeatInterval, or any code that filters a work list by a 'done' flag. Fastest confirmation, in order: (1) grep the 'already executed' flag name repo-wide and compare where it is read to where it is written - far apart means the guard is stale by design; (2) check 'static concurrent' on the job class; (3) read the status-rebuild routine on the resume path and ask whether it is a reset or a reconciliation; (4) group by the natural key in the DB to confirm the multiplicity, e.g. SELECT exec_configuration_id, product_name, pt, count(*) FROM agg_alert ... HAVING count(*) > 1.

When a PVS ticket reports duplicated rows (PECs, alerts, history) that appear in exact multiples - check the grid footer, 'N entries (filtered from N/2 total entries)' is the tell - and a resume or re-run happened, do NOT look for a missing DISTINCT in the list query or a bad join. Look for an execution path where a resume rebuilds the whole work list and a write-side 'already done' flag is evaluated only when that list is built. The alert-bursting / hierarchy family is the canonical instance and its three parts are worth knowing in full. (a) The idempotency flag is EX_RCONFIG.IS_HIERARCHY_ALERT_EXECUTED. It is READ in exactly one place, the finder AggregateExecutorService.processAlertExecutionAndData -> findAllByIdInListAndIsHierarchyAlertExecuted(ids, false), which runs once before a loop over hundreds of children that takes hours; it is WRITTEN true in exactly one place, the raw SQL string in AlertService.updateOldExecutedConfigurationWithDispCounts, and only on its 'executedConfiguration && configuration.masterTemplateId' branch, i.e. at the very END of a child's execution. A filter inside a finder is not a guard - re-read the flag immediately before the write. Grep the flag name repo-wide: a flag with one read site and one write site far apart is the signature. (b) Resume re-enters ReportExecutorService.startAlertBurstingExecutionByLevels at executionLevel 2 with the SAME ExecutionStatus, so createHierarchyAlertStatus runs again; any status-rebuild routine written as an unconditional reset rather than a reconciliation over current state will hand completed and in-flight work back to the workers. When fixing one, keep the orphan case alive - key the 'leave it alone' decision on whether the owning node is still a cluster member (HIERARCHY_ALERT_STATUS has no timestamp columns, so membership is the only staleness signal available), or a dead node's work is never recovered. (c) Check 'static concurrent' on the Quartz job first - it is one line and it is the cheapest confirmation. In pvsignal only 4 of 42 jobs in grails-app/jobs declare 'static concurrent = false', and the Grails Quartz default is concurrent, so any job whose single pass can outlast its trigger interval (HierarchyAlertExecutorJob polls every 20s and runs for hours) silently stacks passes. Note this compounds the seeded 'Quartz log silence != no bug' rule: the second pass logs nothing unusual at all. Separate but co-located trap: the in-memory accumulators in DataObjectService (businessConfigPropertiesMap, activityMap, statsDataMap...) are keyed by executed configuration id and are cleared ONLY on the success path - AggregateCaseAlertService.batchPersistData drains and clears - so a failed execution leaves residue that the next pass over the same executed configuration replays into ProductEventHistory and persistAggregateAlerts. handleFailedExecution/dataCleanUpForFailedExecution clean the persisted rows but never these maps. Several of these maps also still use a plain ArrayList behind a @Synchronized writer while getXxxList() hands the live list to a reader, so a concurrent pass produces a ConcurrentModificationException mid-drain; the EVDAS twins in the same file already use CopyOnWriteArrayList and are the correct reference shape.

**Evidence (PVS-102939):** PVS-102939 (EMA PROD, Route B - env not in envs.yml): attachment image-20260803-132954.png shows DAROLUTAMIDE Monthly (configId=29180) with 'Showing 1 to 50 of 3698 entries (filtered from 1849 total entries)' - exactly 2x - every PEC row rendered twice with identical counts/rROR. Origin ReportExecutorService.groovy:879 (createHierarchyAlertStatus resetting isExecutionDone=false / progressStatus='executing' for every child of the master), reached on resume from ReportExecutorService.groovy:3640 -> :797. Guard read once at AggregateExecutorService.groovy:298; flag written true only at AlertService.groovy:12455 at the end of the child's execution; HierarchyAlertExecutorJob had no 'static concurrent' while ExecuteHierarchyAlertsCachingJob and 3 other jobs do. Accumulator at DataObjectService.groovy:414 used new ArrayList<Map>() while its EVDAS twin at :437 already used CopyOnWriteArrayList, and is cleared only at AggregateCaseAlertService.groovy:1560 on the success path. Proven by two specs that fail at HEAD - 'groovy.lang.MissingPropertyException: No such property: concurrent for class: com.rxlogix.jobs.HierarchyAlertExecutorJob' and 'Expected no exception to be thrown, but got java.util.ConcurrentModificationException' - and pass after the fix (11 tests, 0 failures). Hazelcast 5.3.5 Member.getUuid() returns java.util.UUID, not String, so any live-node comparison against HIERARCHY_ALERT_STATUS.NODE_UUID must coerce or it is silently always false.

---

## Screen hangs on 'Loading...' only on the biggest tenant -> a permission filter materialised every visible id into collate(1000) IN chunks, which does nothing for Postgres' 65535 bind-parameter cap   <!-- learned:collate-1000-is-oracle-only-postgres-caps-binds-per-statemen -->
_Learned from PVS-102824 · 2026-08-25 · confidence 0.88 · route B_

**Applies when:** A screen/grid/export works on every environment except the largest one, or a ticket says 'stuck on Loading' / 'not reproducible in VAL and PROD' / 'works in internal build'. Fastest confirmation, no env needed: grep the failing path for `.collate(` next to `'in'('id'` or `'in'('<pk>'`, then count what the criteria would bind at the tenant's real row count - if that exceeds 65,535 (or ~32,768 when the same list feeds both a data query and a count query), you are done. Do NOT conclude environment_issue from 'reproducible only on one env', and do NOT expect a log line: the swallow-and-printStackTrace idiom common in these controllers keeps it out of the app log entirely.

PVS is full of `idList.collate(1000).each { 'in'('id', it) }` inside GORM criteria. That is an ORACLE workaround for its 1000-element IN limit and it is useless on the PVS operational datasource, which is PostgreSQL: Postgres caps a prepared statement at 65,535 BIND PARAMETERS *in total*, so splitting one IN into 317 smaller INs binds exactly as many values and still blows the cap. The failure is client-side and FAST, not slow - pgjdbc's PGStream.sendInteger2 throws 'Tried to send an out-of-range integer as a 2-byte unsigned int value: N' before the statement reaches the DB - so a ~1s HTTP 500 is the signature, not a timeout. The shape to hunt is any permission/visibility filter that SELECTs every visible row id (UserService.getShareWithConfigurations / getUserAdhocConfigurations and friends) and re-injects it into the page query; it is a latent bomb that only detonates on a high-volume tenant, which is why such tickets read 'not reproducible in VAL/PROD/internal' and get misfiled as environment issues. Budget the cap per REQUEST, not per query: /adHocAlert/list bound the same id list twice (list query + recordsTotal query), so the practical ceiling was ~32k ids, not 65k. Fix with a correlated EXISTS via sqlRestriction(String, List) over the join table - e.g. "EXISTS (SELECT 1 FROM SHARE_WITH_USER_ADHOC swua WHERE swua.CONFIG_ID = {alias}.id AND swua.SHARE_WITH_USERID = ?)" - which is bounded by group membership instead of row count. Two facts that make this safe and are worth knowing before writing one: (a) AbstractHibernateCriteriaBuilder.sqlRestriction(String, List) routes through Restrictions.sqlRestriction -> addToCriteria, the SAME path as eq/in, so it attaches to the enclosing or{} junction and does NOT silently turn an OR into a root-level AND - critical when the predicate is an authorization filter; (b) unquoted UPPER_CASE table names in raw SQL fold correctly on both Postgres (lowercase) and HSQLDB (uppercase), so the same snippet works in prod and in DataTest. Related read-side trap in the same family: a criteria that hydrates full entities merely to read one association (alertList.collect { it.disposition }) should be a distinct projection - at 316k rows the hydration is as fatal as the bind count. Finally, when such a screen 'hangs': check whether the controller wraps one query call in try/catch but not its sibling. In AdHocAlertController.list, fetchAdhocList was guarded and fetchDispositionSet was not, so the failure escaped as a 500 - and legacy GSP DataTables grids have no ajax error branch, so a 500 renders as a permanent 'Loading...' rather than an error toast (the pvs-ng analogue of the seeded catchError->EMPTY spinner rule).

**Evidence (PVS-102824):** PVS-102824: origin AdHocAlertService.groovy:1684 (getAllowedAdHocAlerts else-branch, sharedOnlyConfigs.collate(1000).each { 'in'('id', it) }) with the same shape at :2069/:2079 (recordsTotal, via getUserAdhocConfigurations) and AdHocAlertController.groovy:770/:773 (fetchDispositionSet, which also hydrated every matching AdHocAlert to read one association). Symptom escapes at AdHocAlertController.groovy:706 - list() guards fetchAdhocList in try/catch(Throwable){printStackTrace} but calls fetchDispositionSet unguarded - matching attachment image-20260729-113651.png ('Loading...' on /signal/adHocAlert/index) against image-20260803-063255.png (a low-volume env rendering 2,553 rows fine). Driving the real criteria closure through a captor: HEAD emits 632,363 bind parameters at the RCA's 316,178 shared alerts (9.7x the 65,535 ceiling) and 140,009 at 70,000; fixed emits 9 at every volume, and 'few == many' fails at HEAD with '9 | 632363'. Driver check point confirmed by decompiling the shipped postgresql-42.7.12.jar (build.gradle:243): PGStream.sendInteger2 throws IllegalArgumentException for any value >65535. sqlRestriction junction behaviour confirmed in grails-datastore-gorm-hibernate5-8.1.1: sqlRestriction(String, List) -> Restrictions.sqlRestriction(sql, values, types) -> addToCriteria. Join tables from AdHocAlert.groovy:89-90 (SHARE_WITH_USER_ADHOC/CONFIG_ID/SHARE_WITH_USERID, SHARE_WITH_GROUP_ADHOC/CONFIG_ID/SHARE_WITH_GROUPID), createTable blocks at grails-app/migrations/2020-07-16-signal-release_4_7.groovy:5930 and :6014. Note the RCA's own line numbers (AdHocAlertService 1542/1913, Controller 684) are ~76 lines off HEAD - the code matches, the citations do not, so re-locate rather than trusting them.

---

## Aggregate grid footer reading 'N entries (filtered from N/2 total)' -> recordsTotal is the CACHED EX_RCONFIG.DISP_COUNTS, recordsFiltered is a live count, so live > cached means the rows were written more times than the execution recorded   <!-- learned:review-grid-footer-splits-cached-disp-counts-from-live-count -->
_Learned from PVS-102939 · 2026-08-25 · confidence 0.84 · route B_

**Applies when:** Any aggregate-alert ticket reporting duplicate rows, a doubled row count, or a grid count that disagrees with what the screen shows - especially when a screenshot includes the DataTables footer. Fastest confirmation, all read-only on Postgres: (1) per-child duplicate detector, SELECT exec_configuration_id, product_id, pt_code, count(*) FROM agg_alert WHERE exec_configuration_id = <childExecId> GROUP BY 1,2,3 HAVING count(*) > 1; (2) the direction invariant across the environment, comparing (SELECT sum(v::int) FROM jsonb_each_text(erc.disp_counts::jsonb) t(k,v)) against (SELECT count(*) FROM agg_alert a WHERE a.exec_configuration_id = erc.id) and looking for any row where the live count is GREATER. Use the same reasoning in reverse for a count that reads too LOW while the grid lists the rows: there the cached disp_counts is the stale side.

On an aggregate Alert Details grid opened with callingScreen=review, the two numbers in the DataTables footer come from completely different sources, and the gap between them is a free duplicate-write detector you can read straight off a screenshot. recordsTotal <- filterCountAndList.totalCount (AggregateCaseAlertRestController.groovy:1099) <- AlertService.getTotalCount, whose REVIEW branch does NOT count rows at all: it sums the CACHED EX_RCONFIG.DISP_COUNTS json (AlertService.groovy:4424), which each execution pass writes from its OWN in-memory resultData.countBy{it.dispositionId} (AggregateCaseAlertService.groovy:576) - so it records one pass's worth of alerts, never a re-count. recordsFiltered <- totalFilteredCount <- generateFilteredCountAlertList (AlertService.groovy:3557), a live SQL count over the alert rows. The invariant on a healthy environment is live_row_count <= disp_counts_sum, because disp_counts carries prior-period counts forward through mergeDispReviewCountMaps; the equal case is common and the less-than case is common, but GREATER never happens. So a footer where recordsFiltered exceeds recordsTotal - 'Showing 1 to 50 of 3698 entries (filtered from 1849 total entries)' - is a direct read-out of 'more alert rows exist than any single execution pass produced', i.e. a double write, and the ratio tells you how many passes. It is also why sibling alerts can present differently: a child whose disp_counts happened to be recomputed from the DB after the doubling shows equal numbers with no '(filtered from)' clause at all (FLUCONAZOLE 8198/8198) even though its rows are equally doubled - so the ABSENCE of the clause does not clear an alert. Corollary for any 'wrong count' ticket on these grids: before touching the list query, work out which of the two numbers is wrong, because one of them is a cached column written at execution time and the other is live - and the cached one is only ever as fresh as the last pass that wrote it.

**Evidence (PVS-102939):** PVS-102939: attachment image-20260803-132954.png (configId=29180, callingScreen=review) footer 'Showing 1 to 50 of 3698 entries (filtered from 1849 total entries)' - exactly 2x, with every PEC row rendered twice; image-20260803-132759.png (configId=27136) shows 8198 entries with no '(filtered from)' clause despite the same doubling. Provenance traced through AggregateCaseAlertRestController.groovy:1099-1100 -> AlertService.getTotalCount:4417 with the REVIEW branch at :4424 (JsonSlurper over executedConfiguration.dispCounts) versus generateFilteredCountAlertList at AlertService.groovy:3557, and the write side at AggregateCaseAlertService.groovy:576 -> AlertService.updateOldExecutedConfigurationWithDispCounts:12455 (the same raw UPDATE that sets IS_HIERARCHY_ALERT_EXECUTED = true). Baseline measured read-only on fdr-custom over hierarchy children (ex_master_template_id IS NOT NULL): 0 of 408 have a duplicate (exec_configuration_id, product_id, pt_code); of the 293 with is_hierarchy_alert_executed=true, 54 have live count == disp_counts sum, 239 have live count < disp_counts sum, and 0 have live count > disp_counts sum with max(row_cnt - disp_sum) = 0.

---

## Screen works on first load but breaks on any in-page navigation -> the re-POST dropped the param that selects the alert DOMAIN, and PVS alert families are separate tables so the miss is a silent null   <!-- learned:in-page-repost-drops-alert-family-discriminator -->
_Learned from PVS-103631 · 2026-08-25 · confidence 0.88 · route A_

**Applies when:** A Grails GSP screen (case details, alert details, compare screens) renders correctly when opened from a list/widget but loses data, empties a panel or 500s as soon as the user navigates within the screen (version/follow-up dropdown, prev/next, back button); or a ticket family keeps recurring for one alert type only (Early Detection / on-demand / archived) after each fix; or a stack trace shows 'Cannot get property X on null object' immediately after a DomainClass.get(alertId).

PVS alert families live in SEPARATE tables with SEPARATE sequences - EARLY_DETECTION_ALERT/eda_sequence, SINGLE_CASE_ALERT/sca_sequence, ARCHIVED_SINGLE_CASE_ALERT, SINGLE_ON_DEMAND_ALERT - and ids do not overlap in practice (verify: SELECT count(*) FROM early_detection_alert e JOIN single_case_alert s ON s.id=e.id). So when a screen picks the domain from a client-supplied discriminator (CaseInfoController.caseDetail/compareVersions read params.appType == Constants.AlertConfigType.EARLY_DETECTION_ALERT) and a caller omits it, DomainClass.get(id) returns null rather than erroring, and every downstream read either NPEs or silently yields nulls. The recurring trigger is that the legacy GSP case-details screen navigates to ITSELF by re-POSTing a hand-built parameter map from the rendered page - signal.utils.postUrl('/signal/caseInfo/caseDetail', {...}) - and there are FOUR such sites that must each remember the discriminator: the version dropdown (case_diff.js #followUpNumber change), previous/next case (case_detail.js .caseNumberRef), back from Compare Versions (compare_versions.js backScreen), and redirectComparingScreen. The first load works because the backend built that URL correctly (SingleCaseAlertService.createCaseDetailsUrl appends appType), which is exactly the 'opens fine, breaks the moment I click anything on the page' signature. Diagnostic order: (1) confirm the first load works and only in-page navigation fails; (2) diff the parameter map of the failing postUrl call site against the URL the backend built - the missing key is the bug; (3) confirm the id belongs to the other family in Postgres. Do NOT fix by adding null-guards in the consuming service: PVS-103635 did exactly that for the sibling path, which turned the 500 into a silently empty screen and left the ticket's own path unfixed. Fix by forwarding the param AND by making the server recover the family from the id, consulting the other domain only when the expected one has no row for that id (so a correct request can never be re-classified). Corollary for triage: the same lost flag also feeds authorization - alertTypeForAccess drives AlertUtil.hasReviewerAccess/checkAccessForCategorySave, and hasReviewerAccess has no EARLY_DETECTION_ALERT case so it falls through to false - meaning the broken navigation silently granted Single-Case reviewer buttons on an EDI case.

**Evidence (PVS-103631):** PVS-103631 on custom-formal: log pvsignal-ac703f1003d9-18-Aug-2026.log 13:07:34 'NullPointerException ... Cannot get property caseVersion on null object' at CaseInfoService.getGobalAndAlertSpecificCategoriesList:2252 <- buildCaseDetailModel:268 <- CaseInfoController.caseDetail:144, for [POST] /signal/caseInfo/caseDetail. Origin case_diff.js:52-74 (#followUpNumber change) omitted appType, while SingleCaseAlertService.createCaseDetailsUrl:6143-6148 adds it (commit 6e71350f39, PVS-103090, 2026-08-12) and case_diff.js redirectComparingScreen got it on 2026-08-21 (6af97d1b54, PVS-103635) - the same commit that added the sca?. null-guards which mask the 500 at HEAD while leaving the context lost. Same omission at case_detail.js:139 (.caseNumberRef) and compare_versions.js:340 (backScreen), and compareVersions.gsp had no caseAppType field at all. Postgres: alert 5962272 (US20180855085 v36) in early_detection_alert=1, single_case_alert=0, archived=0, on_demand=0; 0 collisions env-wide over 31 EDI rows. Fixed with CaseInfoService.isEarlyDetectionAlertId (expected-domain-first) plus forwarding appType at all three sites; a controller spec asserting the ctx handed to buildCaseDetailModel fails at HEAD on isEarlyDetection=false for the version-dropdown params and passes after.

---

## Recurring 'EDI case details breaks on <in-page action>' tickets -> FOUR independent caseDetail re-POST sites, each losing appType separately; and a null-guard 'fix' converts the 500 into a silent empty screen   <!-- learned:case-detail-repost-sites-are-a-family-of-tickets-not-one-bug -->
_Learned from PVS-103630 · 2026-08-25 · confidence 0.91 · route A_

**Applies when:** Any ticket saying a Grails GSP case-details / compare-versions screen throws a server error, loses data, or shows an empty panel after an in-page action (previous/next case, version or follow-up dropdown, back from Compare Versions) - especially for EDI / Early Detection Intelligence cases, or when the ticket is one of a cluster of near-identical tickets filed the same day. Also apply before ever answering already_fixed on such a ticket.

The legacy GSP case-details screen navigates to ITSELF by re-POSTing a hand-built parameter map, and there are FOUR such sites, each of which must independently remember every discriminator: case_detail.js '.caseNumberRef' (previous/next case), case_diff.js '#followUpNumber' change (version dropdown), case_diff.js redirectComparingScreen, compare_versions.js backScreen. Because appType is the ONLY thing telling CaseInfoController.caseDetail:88 / compareVersions:290 that the alert is an EarlyDetectionAlert - and EDA lives in its own table, so DomainClass.get(id) silently returns null rather than erroring - each site generates its own Jira ticket with the same symptom. This is why the family PVS-103090 -> PVS-103635 -> PVS-103631/103633 -> PVS-103630 keeps reopening. Two rules for the next one. (1) Do NOT close such a ticket as already_fixed because a sibling fix is at HEAD: check whether the SPECIFIC re-POST site named in the STR forwards the parameter, and fix at that site plus a server-side recovery (consult EarlyDetectionAlert only when the expected single-case domain has no row for the id, so a correct request can never be re-classified). (2) A pure null-guard fix is worse than it looks: PVS-103635 guarded CaseInfoService.getGobalAndAlertSpecificCategoriesList against sca==null, which removed the 500 but left the screen resolving an EDA as a null SingleCaseAlert - disposition, priority, assigned-to and the category list all render blank, AND alertTypeForAccess drops to SINGLE_CASE_ALERT while AlertUtil.hasReviewerAccess has no EARLY_DETECTION_ALERT case, so the broken navigation silently shows Single-Case reviewer controls on an EDI case. So a ticket in this family can be 'no longer 500' and still fully unfixed - never treat the disappearance of the exception as the fix. Diagnostic shortcuts: the screen opens fine and breaks only on in-page navigation (the backend built the first URL correctly via SingleCaseAlertService.createCaseDetailsUrl); in the log, a failing caseDetail POST whose 'version' equals the alert's own caseVersion and which follows a request for a DIFFERENT caseNumber+alertId is previous/next, whereas one that keeps the alertId and changes version is the version dropdown; and the hidden field carrying the flag is #caseAppType (renamed from #appType by commit 36d2d21fc7), so grepping for 'appType' in the GSP misses it.

**Evidence (PVS-103630):** PVS-103630 on custom-formal: origin case_detail.js:139 ('.caseNumberRef' postUrl map, no appType) against SingleCaseAlertService.createCaseDetailsUrl:6144 which does add it; symptom CaseInfoService.getGobalAndAlertSpecificCategoriesList:2252 <- buildCaseDetailModel:268 <- CaseInfoController.caseDetail:144. Log /home/ec2-user/apps/.signal/pvsignal-ac703f1003d9-18-Aug-2026.log carried SEVEN identical '[POST] /signal/caseInfo/caseDetail ... Cannot get property caseVersion on null object' NPEs (12:49:46, 12:50:24, 12:51:03, 13:07:34, 13:08:16, 13:16:06, 13:22:08); the 13:16:00 one (caseNumber=US20180855085, version=36, alertId=5962270) followed a request for UP20260465608/6073141 => previous/next, while the 13:22:02 one (version=27, SAME alertId 5962270) => version dropdown, i.e. two different tickets in one log. Postgres: alert 5962270 present only in early_detection_alert (US20180855085 v36, fu 35), all 31 EDA rows with exec_config_id/agg_execution_id NULL and is_case_series=false. PVS-103635 (commit 6af97d1b54, 21-Aug) fixed only redirectComparingScreen and added the sca?. guards; the container ac703f1003d9 has been up since 04-Aug so none of it was even deployed when the ticket was filed. hasReviewerAccess has no EARLY_DETECTION_ALERT case at AlertUtil.groovy:672. Fixed by forwarding #caseAppType at the previous/next site plus CaseInfoService.isEarlyDetectionAlertId (expected-domain-first); 6 specs, 5 of which fail at HEAD.

---

## "Due In / due date wrong or should be empty" for one alert family -> MiscUtil.calcDueDate, the single choke point, not the grid or the call site the ticket names   <!-- learned:due-in-populated-per-alert-family-belongs-in-calcduedate -->
_Learned from PVS-103621 · 2026-08-25 · confidence 0.92 · route A_

**Applies when:** A ticket says a Due In / due date / review clock value is populated when it should be empty, or is wrong for one alert family only (Early Detection Intel, EVDAS, ad-hoc, aggregate), especially when the reporter notes it appears 'whenever I change the disposition' or 'only for open dispositions'. Fastest confirmation, all read-only: (1) SELECT the family's table joined to disposition and priority and check whether every row with a non-null due_date is on an open disposition while the reviewCompleted/closed ones are NULL — that split alone points at calcDueDate's :95 branch; (2) compare due_date against review_date + priority.review_period, looking for both the exact match (first change) and the earlier-than case (the isChangeDueDate retain branch); (3) grep the family for calcDueDate call sites and check every 'dueDate = previousDueDate' and UndoableDisposition.prevDueDate restore near them; (4) do not expect any log line.

Every PVS alert family derives its due date through MiscUtil.calcDueDate (src/main/groovy/com/rxlogix/util/MiscUtil.groovy), so any 'Due In is wrong / should be empty for family X' ticket is a calcDueDate question, never a grid or component one. Three things about that method decide the whole triage. (1) With resetDate=true it sets dueDate = now + priority.reviewPeriod AND stamps alert.reviewDate; it nulls dueDate only when the target disposition is reviewCompleted or closed and no DispositionConfig reviewPeriod applies. That is why such tickets always read 'happens for any OPEN disposition' — the closed/reviewCompleted branch accidentally does the right thing, so the reporter only ever sees the open case. (2) Its isChangeDueDate=false branch (resetDate && alert.dueDate != null && no dispReviewPeriod) advances reviewDate while RETAINING the existing dueDate, which gives you a free read-only fingerprint from the database: on a FIRST change due_date == review_date + reviewPeriod to the millisecond, and after a SECOND change due_date sits EARLIER than review_date + reviewPeriod by an arbitrary amount. Seeing that asymmetry in a table pins the value to calcDueDate without needing a log line — and there will be no log line, because a wrong due date throws nothing. (3) The same column is written by THREE separate mechanisms per family, so fixing only calcDueDate is not enough: the 'dueDate = previousDueDate' carry-over branches after each calcDueDate call in SingleCaseAlertService.changeDisposition, and revertDisposition restoring UndoableDisposition.prevDueDate — a pre-existing undoable row will resurrect the value the fix and the backfill just cleared, so check undoable_disp (note the table is UNDOABLE_DISP, not undoable_disposition) for that objectType before declaring the fix complete. Corollary when a family legitimately has NO due date: nulling it turns latent NPEs live, because the priority-change path formats it unguarded — SimpleDateFormat.format(alert.dueDate) inside the dueInResponse map and dtFmt.parse(obj.dueDate) inside updatePriorityDueDate, the latter swallowed by a try/catch that would silently drop the priority write too. Testing gotcha for any calcDueDate change: MiscUtilSpec is unusable (12 of 13 tests fail at HEAD because MiscUtil's static initializer calls Holders.applicationContext.getBean('messageSource')), so put the test in a separate spec implementing GrailsUnitTest/DataTest, and keep the timezone out of the new branch — 'new DateTime(new Date(), zone).toDate()' is just 'new Date()', so a guard placed before the Holders.config read is unit-testable with no Grails config.

**Evidence (PVS-103621):** PVS-103621 on custom-formal: origin MiscUtil.groovy:48 reached for EDI from SingleCaseAlertService.changeDisposition:3424 and :3452 (resetDate=true, isEarlyDetection already in scope); symptom AlertService.groovy:17761 (getUpdatedRowDataForChangeDisposition emits alert.dueIn()) with the grid reload reading the persisted column via formatColumn at AlertService.groovy:5188. Postgres: 7 of 31 early_detection_alert rows had a due_date, ALL on 'Requires Review' (review_completed=false, closed=false) with priority Urgent/review_period=15, all written by the reporter on 2026-08-18; the one row on the reviewCompleted 'Safety Topic' disposition had due_date NULL, matching MiscUtil.groovy:95. Row 6119590 was due_date = review_date + 15 days to the millisecond (delta 0.000s); the other 6 were earlier by -19.657s, -3469.463s, -4821.974s, -5506.321s, -105985.889s and -107412.150s (the isChangeDueDate=false retain branch at MiscUtil.groovy:66-68/:78), and ids 5269897/6051090 shared a due_date-15d of 2026-08-18 10:46:46.86x, i.e. one bulk change. undoable_disp held 18 rows with object_type='Early Detection Alert', 10 with a non-null prev_due_date and 17 still enabled. The 6h log tail for 'calcDueDate|dueDate|Early Detection|changeDisposition' returned '(no matching lines in window)'. Requirement quoted verbatim from attachment image-20260818-121258.png: 'Due In shall be empty for all the cases for Early Detection Intel'. Fixed with an EarlyDetectionAlert early return in calcDueDate (MiscUtil.groovy:53-63) plus !isEarlyDetection guards at SingleCaseAlertService.groovy:3429/:3454/:3638 and null-safety at SingleCaseAlertRestService.groovy:666 and SingleCaseAlertService.groovy:4806; a new DataTest spec fails 3/4 at HEAD ('Wed Sep 09' = now+15d, 'Mon Aug 10' = detectedDate+15d) and passes 4/4 after, while SingleCaseAlertServiceSpec's 36 pre-existing failures are byte-identical before and after.

---

## EDI/Early-Detection action 500s or leaves no history -> a shared helper's primitive `long executedConfigId`, and any branch gated on executedConfigId, exclude EDI by construction   <!-- learned:primitive-long-param-kills-early-detection-no-execconfig-pat -->
_Learned from PVS-103620 · 2026-08-25 · confidence 0.82 · route A_

**Applies when:** Any EDI / Early Detection Intelligence ticket where an action reports an error or silently leaves no audit/activity/history entry while the underlying row IS saved, or where a feature works on ICR/aggregate but not EDI. Also apply proactively when adding an EARLY_DETECTION_ALERT branch inside an existing shared helper: check the parameter types on the way in and every `if (params.executedConfigId)` on the way out. Corollary for triage: on such tickets the AuditTrail rows and the case Activities rows are written by different mechanisms and can be fixed by different commits, so verify BOTH before answering already_fixed.

Early Detection (EDI/EDA) alerts are the one PVS single-alert family with NO executed configuration: early_detection_alert.exec_config_id and alert_configuration_id are NULL, and the NG payload therefore carries no configId/executedConfigId (the `if (alertListObj[0]?.configId)` guard never assigns them). Two consequences bite repeatedly and both are silent. (1) Any shared helper that declares executedConfigId as the PRIMITIVE `long` cannot be called on the EDI path at all - Groovy raises groovy.lang.MissingMethodException, not an NPE, so the message names the method and lists 'Possible solutions: ...(..., long, ...)'. Where the call sits inside a broad catch that only sets a success flag (AlertCommentService.createAlertComment's `catch (Exception exception) { isSuccess = false }`), the row is still written but the REST action renders HTTP 500 from the flag, so the user sees no confirmation while the data is saved - and the helper's own EARLY_DETECTION_ALERT branch is dead code that looks implemented. (2) Any activity/history/notification branch written `else if (params.executedConfigId && isSuccess)` skips EDI with no error at all. Fix by widening the parameter to `Long` and by branching on appType == 'Early Detection Alert' rather than on the presence of executedConfigId; publish the activity as [execConfigId: null, activity: ...], which is exactly what ActivityService.linkActivitiesToEda keys the EDA linkage on. Diagnostic that settles it in one read-only query, with no log line to look for: compare activity types for the case id - SELECT t.value, count(*) FROM activities a JOIN activity_type t ON t.id=a.type_id WHERE a.case_id=<caseId> GROUP BY 1. If Comment*/the suspect type is absent while CategoryAdded/DispositionChange/AssignedToChange are present, the EDI branch never ran. Testing trap worth knowing before you trust green specs: a unit test that calls such a helper with a literal 0L placeholder passes and hides the whole defect - always drive it with the null the production call site really passes.

**Evidence (PVS-103620):** PVS-103620 on pvs-custom-formal: origin AlertCommentService.groovy:1102 declared `long executedConfigId`, called with null from :604, producing 'MissingMethodException ... Possible solutions: createActivityForComment(com.rxlogix.signal.AlertComment, java.lang.Object, long, java.lang.String)' swallowed at :605-609 and surfaced as HTTP 500 by AlertCommentRestController.saveAlertComment:80; the update twin skipped silently on `else if (params.executedConfigId && isSuccess)`. Postgres: all 31 early_detection_alert rows have exec_config_id and alert_configuration_id NULL; the 5 alert_comment rows the tester created (4641/4693/4713/4765/4766, alert_type 'Single Case Alert - 2963632 - Dashboard') were saved, yet activities for case_ids 8475789/8486207/8486246/8486329 held CategoryAdded 30, DispositionChange 13, AssignedToChange 6, AttachmentAdded 2 and ZERO Comment* rows. audit_log 'Early Detection Alert: Comments' had 2 real UPDATE rows on 2026-08-25 but never an INSERT category, and log containers did not exist on the env at all. The masking test was AlertCommentServiceSpec's 'createActivityForComment resolves the EarlyDetectionAlert for an EDA comment', which passed while calling the helper with 0L. Widening to Long plus an appType-keyed branch in updateSignalComment took the spec from 76 tests/32 failures to 80/31 with all 11 EDI comment specs green. Deployment note: the EDA linkage target EDA_ACTIVITIES (migration 2026-08-19-create-eda-activities-join-table.groovy, changelog_release_7.5.groovy:48, from PVS-103542) was absent on that env, and grails-events `notify` is synchronous.

---

## Entity missing from the Audit Log Entity dropdown -> the hardcoded audit.custom.module.names list, which must mirror AUDIT_LOG.MODULE_NAME   <!-- learned:audit-log-entity-dropdown-is-a-hardcoded-config-list -->
_Learned from PVS-103617 · 2026-08-25 · confidence 0.90 · route A_

**Applies when:** A ticket says an entity/module/category is missing from an Audit Log dropdown, or that audit entries are visible in the grid but not filterable/searchable, or that audit entries for one alert family show an inconsistent or internal-looking Entity name. Also apply proactively whenever adding a new audited module or a new alert family: grep the new module name in grails-app/conf/application.groovy and add it in the same commit. Fastest confirmation, all read-only and no UI needed: extract the audit.custom.module.names literal from application.groovy and diff it against SELECT DISTINCT module_name FROM audit_log; then replay the reporter's typed search as a substring match over the extracted list to reproduce 'No results found' exactly.

The Audit Log Events screen is NOT a PVS controller - it comes from the external audit-logging plugin (build.gradle:202, org.grails.plugins:audit-logging:PVR_PVS_7.0-M42), and its Entity dropdown is not data-driven. AuditLogEventController.list reads Holders.config.audit.custom.module.names and renders it as the model key 'entityNames'; the list itself is a ~180-entry hardcoded literal at grails-app/conf/application.groovy:690. It must mirror AUDIT_LOG.MODULE_NAME exactly, because the grid's Entity column is mData 'moduleName' (plugin asset audit.js:183) and the filter keys on module_name, NOT entity_name - proof: dropdown entry 'Others' matches rows whose entity_name is 'Login success', and 'Aggregate Review: Categories' matches rows whose entity_name is 'AggregateCaseAlert'. So any audit writer that invents a module name without adding it to that list produces entries the user can SEE in the grid and cannot FILTER on, silently, with no log line. One read-only query finds every gap at once: SELECT DISTINCT module_name FROM audit_log, minus the config literal (27 gaps on custom-formal). Second half of the pattern, which is why one dropdown entry is rarely enough: an audit entity's label is written from up to three independent places - the plugin listener via auditLogConfig.json's <domainKey>.name (for `auditable` domains), Constants.AuditLog.* constants at service writers, and ad-hoc literals - and when Constants.AuditLog has no constant for a newer alert family, writers improvise Constants.AlertConfigType.<FAMILY> (an INTERNAL alert-type string) as the user-facing label. Early Detection is the worked example: one entity persisted under five labels ('Early Detection Intel' from auditLogConfig.json vs 'Early Detection Alert', ': Comments', ': Categories', ': Export' from Constants.AlertConfigType). Fix by giving the family one canonical label (Constants.Commons/AuditLog) at every writer AND adding it to audit.custom.module.names; do not rewrite existing AUDIT_LOG rows (Part 11). Triage corollary: to find audit rows filed under the WRONG entity, query WHERE entity_value LIKE '<family label>%' AND module_name NOT LIKE '<family>%' - that found a bulk-category branch auditing an EarlyDetectionAlert as 'Individual Case Review: Categories'.

**Evidence (PVS-103617):** PVS-103617 on custom-formal: origin grails-app/conf/application.groovy:690 (no Early Detection entry among 182); plugin AuditLogEventController.list bytecode reads 'audit.custom.module.names' as List into model key 'entityNames'; grid column mData 'moduleName' at plugin asset audit.js:183. audit_log held 5 distinct EDI labels ('Early Detection Intel' 18 with entity_name=earlyDetectionAlert, 'Early Detection Alert: Export' 17, 'Early Detection Alert' 7, ': Comments' 7, ': Categories' 2), 142 of 169 distinct module_name values were in the list, and 'Others' rows carried entity_name='Login success' which is what proved the filter is on module_name. Writers: SignalAuditLogService.groovy:474 (comments), CommonTagService.groovy:158 and :1239 (categories), SingleCaseAlertService.groovy:6843-6846 (export), SingleCaseAlertRestService.groovy:535-536 (assigned-to) - all improvising Constants.AlertConfigType.EARLY_DETECTION_ALERT because Constants.AuditLog (Constants.groovy:259) has no Early Detection constant; the display name 'Early Detection Intel' was already declared at auditLogConfig.json:1551 by PVS-99554 (commit d80cfa0bb0). The wrong-entity query returned 6 rows with entity_value LIKE 'Early Detection Intel%' under module_name='Individual Case Review: Categories', pinning CommonTagService.groovy:1239. Replaying the tester's 'Early D' search over the HEAD list returned no match (attachment image-20260818-115027.png) and 4 matches after the fix; AuditLogEntityDropdownSpec fails 5/6 at HEAD, passes 6/6 after.

---

## A per-alert-family discriminator string (UNDOABLE_DISP.objectType, alert-tag domain, attachment referenceClass) that a READER derives differently from the WRITER returns zero rows silently - the UI shows a disabled/absent feature, never an error   <!-- learned:per-family-discriminator-columns-silently-return-empty -->
_Learned from PVS-103613 · 2026-08-25 · confidence 0.93 · route A_

**Applies when:** A ticket says a per-row action is disabled/greyed out (not hidden), or a flag/tag/attachment/history is missing, for ONE alert family only - Early Detection (EDI), EVDAS, ad-hoc, literature - while the same screen works for ICR and aggregate. Also apply proactively when adding a family: grep the new family's writer string (e.g. Constants.AlertConfigType.EARLY_DETECTION_ALERT) and check every READER of that column resolves it too. The Angular tell for the disabled-vs-hidden distinction is a component that computes an 'applicable' predicate and a 'permitted' predicate separately (ActionDropdownComponent.isUndoApplicable / canUserUndoDisposition): disabled means applicable-but-not-permitted, which points at the server-supplied boolean, not at permissions.

PVS stores several cross-family tables keyed by a STRING discriminator rather than a foreign key per family: UNDOABLE_DISP.objectType, PVS alert-tag domain, AttachmentLink.referenceClass. The writer picks the string with an explicit `isEarlyDetection ? EARLY_DETECTION_ALERT : SINGLE_CASE_ALERT` branch, but readers scattered across services re-derive it by hand, and the idiom they use is a TWO-WAY ternary that predates the newer families - `domain == SingleCaseAlert ? 'Single Case Alert' : 'Aggregate'` - so any third family falls through to the aggregate discriminator, or the reader just hardcodes the string. The lookup then matches nothing and returns an EMPTY LIST, which every caller treats as a legitimate 'no' - a boolean like isUndoEnabled:'false' - so the feature is silently disabled with no exception, no log line, and correct-looking data in the table. Two consequences worth internalising. (a) For any 'button is disabled / feature missing for family X only' ticket, do not start in the Angular component: find the server-supplied boolean behind it, then find the discriminator string the query filters on, and compare it against the string the WRITER stored - one read-only query settles it, `SELECT count(*) ... WHERE object_type = <what the reader asks> AND object_id IN (SELECT id FROM <family table>)` returning 0 next to the writer's value returning N. (b) The writer being correct is exactly what makes these hard: the data is right, so a DB inspection that only checks 'was the row created?' passes and misleads. Also note the readers cluster - here four of them (two row-patch builders in AlertService, two grid-load builders in SingleCaseAlertService), so fixing the one the STR names leaves the grid-reload path broken and the ticket reopens. Fix by extracting ONE resolver keyed on the domain class (or callingScreen) and routing every reader through it; make it STATIC if the callers' existing specs stub the service as a coerced Map, because an instance method added to such a service breaks every `service.fooService = [bar: {...}]` stub with MissingMethodException.

**Evidence (PVS-103613):** PVS-103613 on custom-formal: origin AlertService.groovy:17746 and :18198 (`domain == SingleCaseAlert ? SINGLE_CASE_ALERT : AGGREGATE_NEW`, so EarlyDetectionAlert resolved to 'Aggregate') plus SingleCaseAlertService.groovy:2581 and :2674 (hardcoded SINGLE_CASE_ALERT on the two grid-load paths), all feeding UndoableDispositionService.getUndoableAlertList's eq('objectType', alertType); writers correct at SingleCaseAlertService.groovy:3405 (changeDisposition) and :3588 (revertDisposition). Symptom pvs-ng action-dropdown.component.ts:119 (disableUndoDisposition=true when isUndoApplicable() && !canUserUndoDisposition(), with isUndoAllowedByState() at :135-140 requiring isUndoEnabled==='true'). Postgres: undoable_disp holds 17 enabled rows under 'Early Detection Alert'; the replayed lookup over EDA ids returns 0 for 'Aggregate', 0 for 'Single Case Alert', 7 for 'Early Detection Alert' - the 7 being the reporter's own 2026-08-18 changes, all on open dispositions with validated_confirmed=false and disp_performed_by matching the reporter, so every other condition in the UI branch favoured enabling. Log tail over 12h for the lookup's own log lines returned '(no matching lines in window)' - the silent-failure signature. The static-vs-instance detail is real: AlertServiceInlineRowDataSpec stubs `service.undoableDispositionService = [getUndoableAlertList: {...}]`, which an instance resolver would have broken; making it static kept that spec at 53/53. A captor spec fails 4/9 at HEAD ([Aggregate] vs 'Early Detection Alert') and passes 9/9 after, while SingleCaseAlertServiceSpec's 36 failures are identical before and after.

---

## Audit/display value reading 'null: <id>: <thing>' -> a `domain?.getX() + ": ..."` concat in Groovy, reached because the alert family has no Configuration and the NG export payload dropped the discriminator   <!-- learned:groovy-null-plus-string-audit-label-and-split-export-payload -->
_Learned from PVS-103608 · 2026-08-25 · confidence 0.90 · route A_

**Applies when:** An audited/displayed string contains a literal 'null' prefix or segment; or an export, download or emailed artefact is mislabelled/empty for ONE alert family (EDI, EVDAS, ad-hoc) while the on-screen grid for that same family is correct. Fastest confirmation, all read-only: `SELECT module_name, entity_value FROM audit_log WHERE entity_value LIKE 'null%' ORDER BY date_created DESC` next to `SELECT case_id, alert_configuration_id, exec_config_id FROM early_detection_alert WHERE case_number = '<case>'`. Expect NO log line — the concat throws nothing.

Two mechanics that combine, and neither throws. (1) Groovy's NullObject.plus(String) returns "null" + s rather than raising, so `configuration?.getInstanceIdentifierForAuditLog() + ": ${caseNumber}: History"` renders the LITERAL 'null' when the domain is missing. Any audit entity_value, filename, email subject or toast built by concatenating an optional domain is therefore a silent-corruption site — grep for `?.` immediately followed by ` + "` or ` + ': '`. Confirm in one shot with the project's own groovy jar: `java -cp <gradle-dist>/lib/groovy-3.0.13.jar groovy.ui.GroovyMain -e 'def c=null; println(c?.foo() + ": X")'`. (2) The domain is missing because Early Detection Intel is the one single-alert family with NO Configuration and NO executed configuration (early_detection_alert.alert_configuration_id / exec_config_id are NULL), so alertConfigId arrives empty and Configuration.get(null) returns null. What makes it recur is the pvs-ng side: a modal that owns both a grid and an export builds TWO payloads in the same component — the DataTables ajax closure and setupPayload()/customPayload — and a discriminator added to the ajax one is routinely absent from the export one (history-modal.component.ts sent callingScreen on the list call and not on the export call). So for any 'works in the grid, wrong on export/download' ticket, diff the two payload literals in the same component before touching the backend. Fix at both ends: forward the discriminator from the export payload AND let the server recover the family from the entity id expected-domain-first (only consult EarlyDetectionAlert when no alert configuration was supplied, so a correct ICR request can never be re-classified). Do NOT also 'fix' the audit module_name to a new family-specific string: audit.custom.module.names in grails-app/conf/application.groovy is a hardcoded ~180-entry list and a module name absent from it yields rows that are visible in the grid but unfilterable in the Entity dropdown.

**Evidence (PVS-103608):** PVS-103608 on custom-formal: audit_log ids 6112601/6112169/6111847/6111806 ('null: UP20260465608: History'), 6111747, and the 12:39 US20260565578 row, all module_name 'Individual Case Review: Export'; every one of those cases is an early_detection_alert row with alert_configuration_id and exec_config_id NULL (UP20260465608 = id 6073141, case_id 8486362), while the healthy ICR row id 6112149 the same minute reads 'TestICR-10Aug: 01-Jan-1900 to 18-Aug-2026: IN20260765498: History'. Origin CaseHistoryRestController.groovy:147-148; the missing discriminator at pvs-ng history-modal.component.ts setupPayload() (:202-224) versus the ajax payload that does send callingScreen (:113). HEAD's expression reproduced byte-exact under gradle-7.6.4/lib/groovy-3.0.13.jar: 'null: UP20260465608: History', match true. audit.custom.module.names at application.groovy:682 contains zero 'Early Detection' entries at this HEAD, which is why module_name was left alone. Fixed with CaseHistoryService.isEarlyDetectionExport (expected-domain-first) + buildHistoryAuditEntityName returning Constants.Commons.EARLY_DETECTION_INTEL; 11 new specs fail at HEAD, 29/29 pass after.

---

## 'Comment history is empty for family X only' -> PVS has TWO comment stores (PVCC mart vs local ALERT_COMMENT) and the history writer/reader each follow only one of them   <!-- learned:pvs-keeps-two-comment-stores-history-only-follows-one -->
_Learned from PVS-103605 · 2026-08-25 · confidence 0.87 · route A_

**Applies when:** A ticket says comment history / comment audit / a comment export is missing or empty for ONE alert family - Early Detection Intel, EVDAS, ad-hoc, literature - while the same screen works for ICR or aggregate, and especially when the comment itself demonstrably saves. Also apply proactively whenever adding an alert family to a shared comment API: check which store the write lands in AND every reader of the views derived from it (getCommentHistory, fetchExportHistoryData, listAggCommentsHistory, CommentHistoryService). Expect no log line either way.

PVS stores case comments in two completely different places depending on the alert family, and the derived views follow only one of them. Individual Case Review comments are pushed to the PVCC mart (comment_case_g, keyed tenantId+caseId+versionNum with module/subModule both hardcoded 'PVS' in CommentDTO.getCommentDtoObject) via saveGlobalCommentInMart, and it is the MART that records the oldCommentTxt/newCommentTxt pairs. Aggregate comments get PVS-local ALERT_COMMENT_HISTORY snapshot rows. Early Detection Intel - the one single-alert family with no alert configuration (early_detection_alert.alert_configuration_id and exec_config_id are NULL) - gets a third arrangement: a PVS-local ALERT_COMMENT row with configId NULL, read back by listEarlyDetectionAlertComments and getComment's appType branch, and pushed to NEITHER history store. So for any 'comment history / audit / export is empty for family X but fine for ICR' ticket, do not start at the grid: work out which STORE that family's comment write lands in, then check whether the reader for the derived view looks in that same store. The failure is silent by construction - the comment itself saves correctly, so a DB check that only asks 'was the comment row created?' passes and misleads; there is no exception and no log line. Two-query confirmation, both read-only on Postgres: SELECT count(*) FROM alert_comment WHERE config_id IS NULL (the family's local comments exist) next to SELECT count(*) FROM alert_comment_history WHERE config_id IS NULL (zero => no local history writer for it). Corollaries. (a) Do NOT 'fix' this by routing the family's comment into the mart: module/subModule are hardcoded 'PVS' there, so a second family writing the same caseId+versionNum would overwrite the ICR comment, and the read path would still be local - keep the store split and give the family its own history writer plus a reader branch. (b) ALERT_COMMENT_HISTORY is shaped for aggregate alerts (aggAlertId/configId/productId/eventId) and its Grails constraints withhold configId/productId/productName/eventName even though all four columns are already nullable in the database - relaxing the domain is enough, no NOT NULL migration needed; but a row with no aggAlertId hits AlertCommentHistory.getInstanceIdentifierForAuditLog, which concatenates AggregateCaseAlert.get(null) and renders a literal 'null' prefix. (c) Key such history on the CASE id, not the alert id: several EARLY_DETECTION_ALERT rows share one case_id. (d) The discriminator is routinely missing on exactly one payload: comments-modal.component.ts sends appType on nine calls while the comment-history modal it opens sent none, so diff the payload literals inside one component before touching the backend, and pair the client fix with an expected-domain-first server recovery (ask the mart first, fall back to local only on an EMPTY answer) so a stale bundle degrades instead of failing.

**Evidence (PVS-103605):** PVS-103605 on custom-formal: origin AlertCommentService.groovy:562 (createAlertComment's appType == EARLY_DETECTION_ALERT branch returns via saveCommentForTriggeredAlerts before the SINGLE_CASE_ALERT branch that fills globalComments) and :1160 (updateSignalComment forces params.alertType to EARLY_DETECTION_ALERT, changed from SINGLE_CASE_ALERT by commit fce2f48b23, story/PVS-99554, 2026-06-11), against the reader at getCommentHistory which called only reportIntegrationService.get(pvcc.api.url, pvcc.api.path.comment, [isHistory:true]); symptom pvs-ng comment-history-modal.component.ts:45 whose ajax payload sent caseNumber/caseId/versionNum/isFaers and no appType, while comments-modal.component.ts sends appType at nine call sites. Postgres: alert_comment held 9 EDI rows with config_id NULL including the reporter's id=4785 case_id=8486331 US20260565577 'Test Comment-Updated for history' (created 2026-08-18 10:23:39.270, updated 10:23:46.772), while alert_comment_history had 492 rows with 0 config_id NULL and 0 matching that text; early_detection_alert had 3 rows sharing case_id 8486331 (case_version 1, follow_up 0, alert_configuration_id and exec_config_id NULL). A 24h log tail for 'listCommentsHistory|getCommentHistory|pvcc|comment' returned '(no matching lines in window)'. The mart itself was NOT queryable (Oracle pva: DPY-6005 / SSL CERTIFICATE_VERIFY_FAILED), so the mart link rests on the code path. Fixed with AlertCommentService.saveEarlyDetectionCommentHistory + getEarlyDetectionCommentHistory (snapshot pairing) plus nullable CASE_ID/VERSION_NUM/FOLLOW_UP_NUM on ALERT_COMMENT_HISTORY; a 10-test spec passes and does not even compile at HEAD.

---

## An export missing an ENTIRE titled section (header and all) while a sibling section has data -> the upstream list came back empty; createSubReports drops empty sub-reports, and the two sections resolve the alert family differently   <!-- learned:export-missing-whole-section-means-empty-list-not-template -->
_Learned from PVS-103604 · 2026-08-25 · confidence 0.92 · route A_

**Applies when:** A ticket says an exported/downloaded artefact 'does not contain data for <named section>' or is missing a table, especially for Early Detection Intel / EVDAS / ad-hoc, and especially when the on-screen modal shows that section populated and another section of the same export is correct. Also apply before concluding that a report template, column config or Jasper builder is at fault — check the section headers present in the artefact first. And apply proactively when adding a section to an existing export: check whether its backing query is keyed on a configuration id that the new family does not have.

PVS report builders skip a titled sub-report whose data list is empty rather than rendering an empty table: ReportBuilder.createSubReports guards each entry with 'if (it.data)'. So when a ticket says an export 'does not contain data for <section>' and the section HEADER is missing too, it is never a Jasper/template/column bug and never worth investigating in the report builder — the backing list was empty upstream, and the fastest fingerprint is that a SIBLING section in the SAME exported file still has data. That asymmetry is diagnostic because the two sections of one modal are served by two different queries with two different family-resolution rules: the current-product query is keyed on the alert configuration ('AND ch.configId = :configId' in CaseHistoryService.listCaseHistory) and so returns zero rows for any family with no configuration, while the other-alerts query (listSuspectCaseHistory) carries an explicit isNull('configId') branch and therefore keeps working with no discriminator at all. Early Detection Intel is the family that triggers it, being the one single-alert family whose alert_configuration_id and exec_config_id are NULL. Diagnostic order, no log line to look for because nothing throws: (1) note WHICH sections are present in the artefact and compare against the criteria sheet, which lists a filter row per requested section even for sections that got dropped — both listed but only one rendered means an empty list, not a missing request; (2) replay the two backing queries read-only for the same case id and expect an N-versus-0 split; (3) only then look at why the empty one resolved the wrong family. Corollary worth generalising beyond history: any backend contract that answers a whole alert family with zero rows instead of an error should not depend solely on a client-supplied discriminator string — resolve the family from the entity id expected-domain-first (consult the alternate domain ONLY when the expected one supplied no configuration) so one dropped parameter degrades instead of silently emptying a regulatory export.

**Evidence (PVS-103604):** PVS-103604 on custom-formal. Attachment Case+History2026-08-18-10-13-36.PDF: page 1 criteria sheet lists BOTH 'Review History for Current Product Filter' and 'Review History From Other Alerts Filter' (= N/A, so both were requested) while page 2 renders only 'Review History from Other Alerts' — the other section has no header at all, explained by ReportBuilder.groovy:517 'if (it.data)'. The UI screenshot for the same case shows both sections with 1 entry each. Postgres: case UP20260465608 = early_detection_alert 6073141, case_id 8486362, alert_configuration_id and exec_config_id NULL; all its case_history rows have config_id NULL. Replaying the code's own queries for case_id 8486362: the export's current-product path 'AND config_id = NULL' -> 0 rows (CaseHistoryService.groovy:138), the EDA path via the EDA_CASE_HISTORIES join -> 2 rows, and listSuspectCaseHistory's isNull('configId') branch (CaseHistoryService.groovy:181) -> the same 2 rows, which is precisely the one-empty-one-correct artefact. Origin was the split payload: history-modal.component.ts:113 sends callingScreen on the grid ajax call, setupPayload():188-226 omitted it on the export, so CaseHistoryRestController.exportReport:61 resolved isEarlyDetection=false. A 24h log tail for 'caseHistoryRest|exportReport|listCaseHistoryForEda|CaseHistory' returned '(no matching lines in window)'. Fixed by forwarding callingScreen plus CaseHistoryService.isEarlyDetectionCaseHistory (expected-domain-first); the standalone frontend probe went 3 FAILED at HEAD -> 3 SUCCESS, and CaseHistoryEarlyDetectionExportSpec is 7/7.

---

## 'Error when applying filter on <column> for family X' -> a shared AlertService switch(domainName) with no case for that family, which degrades to the literal '()' and makes Postgres reject the whole grid query   <!-- learned:domain-switch-empty-in-list-renders-unparseable-sql -->
_Learned from PVS-103597 · 2026-08-25 · confidence 0.95 · route A_

**Applies when:** A PVS ticket reports an error, 500, endless spinner or error toast when applying a column filter on (or sorting by) one column for ONE alert family - Early Detection Intel, EVDAS, ad-hoc, literature - while the same column works on the ICR or aggregate grid. Also apply proactively when adding an alert family: grep AlertService for 'switch (domainName)' and 'switch (delegate.targetClass)' and check every case list, and when adding a column whose filter needs a value list built in Groovy.

AlertService builds the grid's WHERE clause as a STRING, and several of its filter/sort helpers pick the predicate's value list with a switch on the alert domain class. Unlike the silent-empty-list failures already in this KB, an unhandled family here does NOT return zero rows - getInStringForFilters starts with inStr='(', matches no case, appends ')' and returns the literal '()', so the query carries 'IN ()' and Postgres kills the ENTIRE grid request with 'syntax error at or near ")"' -> HTTP 500 from the controller's catch -> error toast plus a spinner that never stops in pvs-ng. So for any 'error/500 when applying a filter or sorting on column C for family X' ticket, do NOT start in the Angular component or the report/grid builder: find the string-SQL helper for column C in AlertService and check whether its switch has a case for X. Diagnostic shortcuts. (1) The log gives you the whole generated SQL immediately before the exception ('AlertService : sql Query:' then 'total count query sql (full)'), so grep the log for 'IN ()' or 'syntax error at or near' rather than for the ticket's wording - the FROM clause of that SQL names the family's table and settles the domain in one read. (2) Confirm without the app: paste the offending predicate into a read-only 'WITH b AS (SELECT ... FROM <family_table>) SELECT count(*) FROM b WHERE <predicate>' and watch Postgres raise the identical SyntaxError; then re-run it with the corrected predicate to prove both the crash and the fix against real data (a correct fix should partition the family's rows, e.g. IN gives 9 and NOT IN gives 22 out of 31). (3) Before copying the existing family's predicate shape, check the arity is even reachable: the ICR branch keys comments on the (caseId, caseVersion) tuple, but Early Detection's ALERT_COMMENT rows have version_num NULL, so that tuple can never match and the EDA branch must be a single-column caseId list - i.e. the IN-list arity and the predicate's left-hand side must be chosen together (extract one helper returning the left-hand side so they cannot drift). (4) These helpers cluster, and only some call sites are domain-guarded: on this ticket handleCommentField (advanced filter) and handleCommentColumn (sort on the same column) were both unguarded and both crashed, while handleComments (column-level filter) was guarded to SingleCaseAlert and criteriaConditions' own switch silently emitted no restriction at all - so grep every call site of the helper and classify each as crashing / silently-ignoring before declaring the ticket fixed. Rule to carry forward: make such a helper TOTAL - always emit a valid always-false sentinel ('IN (-1)') for an empty or unhandled case, so a future missing family degrades to 'no rows' instead of taking down the screen.

**Evidence (PVS-103597):** PVS-103597 on custom-formal. Origin AlertService.groovy:1946 getInStringForFilters - switch on domainName covered SingleCaseAlert/Archived, AggregateCaseAlert/Archived and EvdasAlert/Archived but not EarlyDetectionAlert, which AlertService.generateDomainName:12275 returns whenever callingScreen='dashboardEarlyDetection'; the twin gap at alertCommentsAdvanceFilter:1987 made the list empty anyway because it reads ICR comments from the PVCC mart via maxSeqCommentList while EDA (no alert configuration) keeps comments in local ALERT_COMMENT with configId NULL. Log pvsignal-ac703f1003d9-18-Aug-2026.log at 09:43:00 (= 15:13 IST, matching attachment '...2026-08-18 15-15-20.mp4'): 'buildAdvancedColumnFilterOutputForICR :- [[expressions:[[field:cm-comments, op:IS_NOT_EMPTY]]...' then the full SQL 'FROM EARLY_DETECTION_ALERT sca ... AND( (caseId :: NUMERIC, caseVersion :: NUMERIC) IN () )' then 'PSQLException: ERROR: syntax error at or near ")" Position: 6394' at AlertService.groovy:5218, then SingleCaseAlertRestController:584 rendering 500. Postgres: all 10 alert_comment rows with config_id IS NULL have version_num NULL (which is why caseId-only is mandatory); the 3 case_ids with a non-blank latest comment (8486207/8486329/8486332) map to 9 of the 31 early_detection_alert rows. Replaying the predicates read-only: HEAD's shape -> the identical SyntaxError; 'caseId::NUMERIC IN (8486207,8486329,8486332)' -> 9 rows; NOT IN -> 22; 'IN (-1)' -> 0. AlertServiceEdiCommentFilterSpec is 11/11 with the fix and 8/11 FAILED with only the new case removed (asserting inStr == '()'); AlertServiceSpec's 79 and AlertCommentServiceSpec's 32 pre-existing failures are identical before and after.

---

## Feature present on the saved-alert screen but missing on the ADHOC twin -> the *OnDemandAlertRest* service's details map omits a key the saved-alert controller emits   <!-- learned:ondemand-rest-twin-omits-datasource-flags -->
_Learned from PVS-103766 · 2026-08-25 · confidence 0.90 · route A_

**Applies when:** A ticket says an option/button/column/export is missing, greyed out, or behaves differently on an Adhoc / On-Demand screen (adhoc ICR, adhoc aggregate, ADMC) while the equivalent saved-alert screen is fine; or a frontend dev reports 'flag X is not returned by the fetchAlertDetails API'. Also apply proactively when adding a capability to a shared alert-details component that reads a detailsConfig boolean, or when adding a key to SingleCaseAlertRestController/AggregateCaseAlertRestController.fetchAlertDetails — add it to the *OnDemand* twin in the same commit.

PVS serves the adhoc (on-demand) details screens from a SEPARATE, hand-extracted twin of the saved-alert bootstrap: singleOnDemandAlertRest/fetchAlertDetails -> SingleOnDemandAlertRestService.buildAlertDetails, versus singleCaseAlertRest/fetchAlertDetails -> SingleCaseAlertRestController.fetchAlertDetails (same split for aggregate: AggregateOnDemandAlertRestController vs AggregateCaseAlertRestController). The twin's class doc claims the maps are 'kept structurally in sync' but nothing enforces it, and the on-demand map is a plain Groovy literal — so any key the saved-alert map emits and the twin does not simply arrives as `undefined` in Angular. That is INDISTINGUISHABLE from a deliberate false: the menu entry is hidden, no exception is raised, and a log tail returns nothing. So for any ticket of the shape 'X works on the ICR/aggregate screen but is missing/greyed out on the Adhoc screen', do NOT start in the Angular component — diff the key sets of the two fetchAlertDetails maps first; the answer is usually one absent key. The datasource discriminator (isFaers/isVaers/isVigibase/isJader/isSafety, all derived from exConfig.selectedDatasource) is the cluster that bites most, because several UI capabilities gate on it (export-section.component.ts:62 hides the Case Form 'Generate' action unless isSafety||isVigibase; advanced-filter field lists key on isFaers/isVaers/isVigibase). Second half of the pattern, and the reason a 'just reveal the button' fix is incomplete: the adhoc alert rows live in SINGLE_ON_DEMAND_ALERT, not SINGLE_CASE_ALERT, and the downstream generators select the domain from a request flag — CaseFormService.fetchDataBackground branches on params.adhocRun to choose SingleOnDemandAlert. Several shared NG modals hardcode `adhocRun: false` (generate-modal.component.ts did), so a revealed action silently produces an EMPTY artefact against the wrong table. Whenever you unhide an adhoc capability, trace the domain-selection flag on the write/generate path too, and confirm it with one query: count rows for the exec config in BOTH tables. Emit the flags as explicit booleans (`?: false`), never leave them null — the Angular models type them as boolean and a null reads as false only by luck.

**Evidence (PVS-103766):** PVS-103766 on custom-formal: SingleOnDemandAlertRestService.groovy:99-139 (dataMap literal) emitted none of isSafety/isVigibase/isFaers/isVaers/isJader/isCaseSeries/adhocRun/defaultOrientation, all of which SingleCaseAlertRestController.groovy:310-325,354 emits from exConfig.selectedDatasource; the consumer gate is export-section.component.ts:62 `filter(o => o.label !== 'Generate' || this.detailsConfig?.isSafety || this.detailsConfig?.isVigibase)`. Postgres proved the flag should have been true: ex_rconfig id 60333 ('TestICR-Linked', the config in the ticket screenshot) has selected_data_source='pva', is_case_series=false. The domain half: single_on_demand_alert has 73 rows for exec_config_id=60333 (matching the screenshot's '73 entries') while single_case_alert has 0, and CaseFormService.groovy:528 / :553-558 pick SingleOnDemandAlert only when params.adhocRun is true — generate-modal.component.ts hardcoded adhocRun:false. A 24h log tail for 'fetchAlertDetails|exportCaseForm|singleOnDemandAlertRest' returned '(no matching lines in window)' — the silent signature. The legacy JSP twin got both right: _adhoc_details_tab.gsp:94-110 renders Case Form unconditionally with adhocRun:true.

---

## Grid renders every row blank but the row COUNT is right -> case_data_json was keyed by a different identifier when those alerts were generated   <!-- learned:case-data-json-key-scheme-churn-blanks-old-icr-alerts -->
_Learned from PVS-103758 · 2026-08-25 · confidence 0.62 · route B_

**Applies when:** Any ticket saying a grid/export/details screen shows no data for OLD records while new ones are fine, especially on a screen recently migrated from GSP to Angular, and especially when the pagination footer shows a correct non-zero entry count next to uniformly empty cells. Also apply proactively before merging any change to ReportFieldInfoDTO.javaVariable / realJavaVariable derivation, to TemplateService.fetchTemplateInfo, or to ReportExecutorService.fetchAlertDataFromReportSql's javaVariableConversionMap - each of those silently re-keys case_data_json for all FUTURE alerts and orphans every existing one.

ICR/adhoc-ICR case values are NOT columns - they live in the SINGLE_ON_DEMAND_ALERT / SINGLE_CASE_ALERT case_data_json JSONB blob, keyed by the ICR template's javaVariable, and the grid attaches a value ONLY on an exact key match: SingleOnDemandAlertService.composeAlert does `if (caseDataJsonObj.containsKey(col)) put(value) else put(Constants.Commons.DASH_STRING)`. So a key-scheme mismatch degrades to '-' on every row with no exception and no log line, while the row count stays correct because the count is a separate criteria count that never touches the JSON. That count-right/cells-blank split is the fingerprint: it rules out permissions, filters, and the WHERE clause, and points straight at the JSON keys. The keys are written at ALERT GENERATION time by ReportExecutorService.fetchAlertDataFromReportSql as `map[javaVariableConversionMap[key] ?: key] = value`, so they are frozen per execution - meaning any commit that changes how ReportFieldInfoDTO.javaVariable/realJavaVariable is derived silently invalidates every alert already on disk, and the blast radius is 'alerts executed between date X and date Y', which is exactly how such tickets get reported ('old alerts are blank, new ones are fine'). Triage order: (1) note whether the row COUNT is correct - if yes, stop looking at filters/SQL; (2) confirm the column spec is fine by opening the SAME viewId on a recent alert, which isolates the row data as the only variable; (3) diff jsonb_object_keys(case_data_json) between an old and a new exec_config_id - one query; (4) only then git-log the identifier's derivation. Two corollaries. (a) Do NOT patch this in composeAlert alone: the same keys back the advanced filter, the suggest/distinct-value lists, row grouping and export, so a grid-only shim leaves four other readers broken and the ticket reopens - re-key the persisted rows in a guarded idempotent migration instead. (b) A Grails-to-Angular screen migration is what EXPOSES this class of rot rather than causing it: the legacy SingleOnDemandAlertController.listByExecutedConfig called getAlertFilterCountAndListICR with visibleColumns defaulted to [], so the old screen never read case_data_json at all and rendered from the real scalar columns. When a migrated screen is blank for old data, always diff what the legacy path actually READ against what the new path reads before blaming the new screen.

**Evidence (PVS-103758):** PVS-103758 on custom-formal (Route A unreachable all run; conclusion is code+history based, key form unconfirmed against the DB). Write path: ReportExecutorService.groovy:2595 `javaVariableConversionMap[it.targetColumnText] = it.javaVariable` and :2608 `map[javaVariableConversionMap[key] ?: key] = value` -> SingleCaseAlertService.cleanDataForJsonb:549 -> SingleOnDemandAlertService.saveFieldsInSingleCaseAlert:419 `caseDataJson: cleanedAlertData`. Read path: pvs-ng adhoc-icr-alert-details-handler.service.ts:202-217 sends icrAlertType+templateId to singleOnDemandAlertRest/fetchFieldsSpecification -> SingleCaseAlertRestService.buildFieldsSpecification:704-742 -> AlertFieldService.fetchICRAlertFieldsNew:1375,1382,1445 (field name IS javaVariable) -> getCustomFields:810-812 (data = name) -> SingleOnDemandAlertRestService.fetchGridData:164-165 -> composeAlert:353-368 (:367 is the DASH_STRING fallback). Identifier churn: commit 80219cdd49 (2026-07-03) switched AlertFieldInfoService from `dto.realJavaVariable = dto.javaVariable` to `dto.realJavaVariable = columnInfo.realJavaVariable` and made TemplateService.fetchTemplateInfo store the raw PARTITIONED_CLOB_STRING keyed by COL_ID-1; commit 8e531b46d0 (2026-07-13) folded it back to javaVariable, restored the '|' split, and removed REAL_JAVA_VARIABLE from the domain and from migration 2026-06-26-fold-alert-field-info-into-rpt-field-info.groovy - so the recovery metadata no longer exists at HEAD. Screenshots: configId=34225 viewId=6949 shows 214 entries with every row '-(0)' / '-' / 'undefined'; configId=60333 viewId=6949 (same view, same headers) renders real values, and a prior run verified 60333 has exactly 73 single_on_demand_alert rows matching its footer. The legacy contrast is SingleOnDemandAlertController.groovy:87, which passes no visibleColumns at all.

---

## 'Saved successfully' but the grid cell stays stale for adhoc/on-demand only -> an alert-type ALLOW-LIST gates the inline row-data response, and the on-demand families were never added to it   <!-- learned:inline-row-data-allowlists-exclude-on-demand-families -->
_Learned from PVS-103085 · 2026-08-25 · confidence 0.78 · route B_

**Applies when:** A ticket says a per-row cell, badge, flag or count does not update after an action that reports success (category, disposition, assigned-to, comment, attachment paperclip) on an Adhoc / On-Demand / ADMC screen while the equivalent scheduled ICR or aggregate screen is fine; or an audit/history entry is reported 'not created' for one alert family. Also apply proactively when adding an alert family to a shared REST endpoint, or when adding a new inline action to the alert-details grid: add the type to the controller's row-data map AND to the AlertService resolver in the same commit, and add a spec that asserts the family is served rather than trusting the 200.

PVS-98748 replaced grid reloads with in-place cell patching, and the contract is opt-in on BOTH sides of one request: CommonTagRestController/TagRestController decide whether to attach `updatedRowData` from a hardcoded alert-type MAP, and AlertService.getUpdatedRowData*(...) decide whether to answer from AlertService.resolveInlineUpdateType, which REJECTS every on-demand prefix up front (they live in their own domains, and their type strings start with the scheduled prefixes, so normalizeAlertType would collapse an adhoc id onto an unrelated scheduled alert). Miss either side and the save still returns HTTP 200 with a success toast while pvs-ng AlertDetailsComponent.applyRowFieldUpdates bails at its `if (!updatedRowData?.length) return` guard -- the cell is stale, nothing is logged, and a manual grid reload shows the value, which is what makes testers report it as 'not saved'. So for any 'action succeeds but the cell/badge/count does not update for family X' ticket: do NOT start in Angular and do NOT chase the write path (the data is usually correct on disk). Diff the controller's row-data map against the families the screen serves, then check resolveInlineUpdateType admits the type. Two things to get right when extending it. (a) An on-demand family needs THREE values, not one: the owning domain (SingleOnDemandAlert / AggregateOnDemandAlert), the alert-specific PVS_ALERT_TAG discriminator ('... on Demand'), and the GLOBAL tag discriminator, which stays on the SCHEDULED value because global categories are shared across the family -- that asymmetric pair is exactly what the adhoc grid loaders read, and matching it is the only way a patched cell equals a reloaded one. (b) Both aggregate on-demand prefixes must be tested: the SMQ variants read 'Aggregate Case Alert - SMQ on Demand', which does NOT start with AGGREGATE_CASE_ALERT_DEMAND. Separate, reusable triage discriminator found in the same ticket, which refines the existing audit-dropdown pattern in this KB: the audit-logging plugin's AuditTrail.buildCriteria adds `AND moduleName = :moduleName` ONLY when a module is actually chosen, so an entry whose module_name is missing from audit.custom.module.names is INVISIBLE when the user picks the Entity from the dropdown but STILL LISTED under 'Select All'. Use that to tell the two failure modes apart before fixing: if the reporter's screenshot shows Select All plus an Entity Value filter and the row is absent, the row was never written (a save no-op) and a spelling fix will not help; if it appears under Select All but not under the named Entity, it is pure config/spelling drift.

**Evidence (PVS-103085):** PVS-103085 on custom-formal (Postgres unreachable all run: 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22'; 168h log tail returned '(no matching lines in window)' -- nothing throws). Origin CommonTagRestController.groovy:163, whose own comment read 'Only the two scheduled grids are covered; the on-demand types keep their current response unchanged', with the second gate at AlertService.resolveInlineUpdateType:17968-17977 ('if (isOnDemand) return null'); symptom pvs-ng alert-details.component.ts:1020. Attachment image-20260806-054445.png shows the 'Categories saved successfully' toast next to an empty Categories column. The three-value asymmetry is read straight off the adhoc grid loaders: SingleOnDemandAlertService.groovy:219-220 asks getAllAlertSpecificTags(ids, SINGLE_CASE_ALERT_DEMAND) and getAllGlobalTags(ids, SINGLE_CASE_ALERT, REVIEW); AggregateOnDemandAlertService.groovy:654-655 the aggregate equivalent. Plugin bytecode (audit-logging-PVR_PVS_7.0-M42-plain.jar): AuditTrail.buildCriteria = 'FROM AuditTrail WHERE sectionChildModule = false' + conditional 'AND moduleName = :moduleName' + 'AND LOWER(entityValue) LIKE :entityValue'; AuditLogEventController.list reads 'audit.custom.module.names' only into the model key 'entityNames'. Same ticket's audit half: CommonTagService.groovy:184 wrote 'AdHoc Individual Case Review: Categories' while the bulk writer at :1247 already used Constants.AuditLog.ADHOC_SINGLE_REVIEW + CATEGORY, and commit 664fa19bb4 (PVS-44939) had normalised the config list plus the aggregate twin and missed it. Fix verified fail-first: 6 targeted specs fail at HEAD (adhoc ICR row data, all four adhoc-aggregate variants, adhoc-ICR audit name) and 61/61 + 2/2 pass after; CommonTagServiceEdaSpec's 14 failures are identical before and after.

---

## Grid filtered fine but the export is EMPTY ('contains no data') only when a column filter is applied -> the export re-keys the filter map through a legacy rptMap alias the JSON blob no longer has   <!-- learned:export-rekeys-column-filter-through-legacy-alias -->
_Learned from PVS-103770 · 2026-08-25 · confidence 0.88 · route B_

**Applies when:** A ticket says an exported/downloaded artefact contains no data, or far fewer records than the grid, ONLY when a column-level filter (or a specific column's filter) is applied, on any alert grid — adhoc ICR, scheduled ICR, aggregate, EVDAS. Also apply proactively when adding a column or a datasource to a grid whose export path parses filterList, and when touching any of the icrFields.rptMap alias maps.

PVS has two ways into one SQL builder for every alert grid: the grid POSTs columns[].search.value (AlertService.prepareFilterMapForRest keys the map by the column name VERBATIM) and the export GETs the same filters as the filterList JSON. Several export actions still normalise those keys through the pre-template icrFields.rptMap aliases (assessListedness->listedness, assessSeriousness->serious, preferredTerm->pt, pregenency->pregnancy). That normalisation was correct when SINGLE_CASE_ALERT had scalar serious/listedness COLUMNS; those columns were dropped and the values now live in CASE_DATA_JSON keyed by the report-template javaVariable, so the alias is now a key that exists in NO row. AlertService.filterSql -> buildJsonFilterByJavaType happily emits LOWER(caseDataJson ->> 'serious') LIKE ..., which is NULL everywhere, and the export returns zero rows with no exception, no error toast and no log line — the report renderer then prints the header band plus 'This report contains no data'. Diagnostic order for any 'export is empty / has no data but the grid shows N records' ticket: (1) note whether the export is empty ONLY when a filter is applied — if the unfiltered export is fine, stop looking at the report template, the column spec, permissions or the criteria sheet, the WHERE clause is the whole story; (2) diff the key that the grid's filter map uses against the key the export's filter map uses, in the two controller actions, before touching anything else — a server-side key REWRITE is a different failure from the already-known 'client forgot to send the discriminator on the export payload', and it is invisible on the client because the frontend sends the right thing; (3) remember the criteria sheet reads params.filterList RAW, so page 1 of the PDF prints the filter correctly ('Case Seriousness: non-serious') while page 2 is empty — that mismatch is the fingerprint, not a contradiction. Two corollaries. (a) An adhoc/on-demand ICR export exists TWICE — the sync REST action the Angular screen calls (SingleOnDemandAlertRestController.exportReport) and a copy in the service used by the legacy GSP controller and by the async export worker (SingleOnDemandAlertService.doGenerateSingleOnDemandAlertDetailReport) — with the filter-map block duplicated verbatim; fix both or the async/queued export stays broken. (b) A column name only appears on a template-driven ICR grid if it IS one of the template's javaVariables (AlertFieldService.buildConfigFields filters on allTemplateFields; adhoc pvsSpecificFields is just ['alertTags']), so 'the column is on screen' is by itself proof that the name is a live case_data_json key — you can settle the key question from code when the DB is unreachable. Watch for specs that ENCODE the bug: two tests here asserted dto.filterMap.containsKey('serious'), so the fix looks like a regression until you read them.

**Evidence (PVS-103770):** PVS-103770 on custom-formal (configId 66685, viewId 6949): origin SingleOnDemandAlertRestController.groovy:503-517 rewrote assessListedness->listedness and assessSeriousness->serious, with an identical duplicate at SingleOnDemandAlertService.groovy:545-561; the grid's own map at AlertService.groovy:8976 does no such rewrite; both feed AlertService.filterSql:14501 -> buildJsonFilterByJavaType:14556 which emits LOWER(caseDataJson ->> '<key>') LIKE ... . 'serious' is only the legacy alias at application.groovy:2807 of a scalar column removed per AlertService.groovy:631-632; 'assessSeriousness' is the adhoc grid column at application_two.groovy:427 and survives buildConfigFields (AlertFieldService.groovy:1430-1442) only because it is a template javaVariable. Attachments: grid shows 'Showing 1 to 50 of 624 entries (filtered from 3200 total entries)' with all rows Non-Serious, and Single+On+Demand+Alert2026-08-21-08-30-14.PDF page 2 shows the header band + 'This report contains no data.' Postgres and the 168h log tail were both unreachable/empty all run, consistent with the silent-failure signature. A new spec driving the real exportReport action captures the AlertDataDTO at the getAlertFilterCountAndListICR call: filterMap=[serious:non-serious] at HEAD (3 of 11 tests fail), filterMap=[assessSeriousness:non-serious] after the fix (11/11). Two pre-existing tests in SingleOnDemandAlertServiceExportSpec asserted the rewrite and had to be inverted; its other 16 failures are identical before and after.

---

## Adhoc screen shows the SCHEDULED screen's label/identity -> the on-demand fetchAlertDetails twin copied the scheduled value; diff the two maps' VALUES, not just their key sets   <!-- learned:ondemand-rest-twin-copies-scheduled-screen-identity -->
_Learned from PVS-103753 · 2026-08-25 · confidence 0.90 · route B_

**Applies when:** A ticket says a label, title, breadcrumb, tab name or screen identity is wrong ONLY on an Adhoc / On-Demand / ADMC screen while the scheduled ICR or aggregate screen is right - especially after that screen was migrated from GSP to Angular. Fastest check, no environment needed: grep the wrong string in pvsignal, then compare SingleOnDemandAlertRestService.buildAlertDetails / AggregateOnDemandAlertRestController.fetchAlertDetails against the corresponding scheduled controller field by field, and grep the legacy GSP under grails-app/views/singleOnDemandAlert for the expected wording.

Extends the existing 'ondemand-rest-twin-omits-datasource-flags' entry: the adhoc (on-demand) fetchAlertDetails twin fails in two ways, not one. It can OMIT a key (arrives undefined in Angular, capability silently hidden) OR it can COPY the scheduled screen's value verbatim, which is worse to spot because the field is populated and looks deliberate. Screen-identity fields are the ones that get copied: breadCrumbsData.titleName, alertName, titleNameUrl, page titles. Fingerprint: within ONE breadCrumbsData map the link and the label disagree - titleNameUrl already points at the adhoc list (createHref('singleOnDemandAlert','adhocReview')) while titleName carries the scheduled label (cacheService.icrLongLabel). Nothing throws and no log line exists, so a log tail returns '(no matching lines in window)'. Two corollaries. (a) The correct wording usually already exists in the repo - check the LEGACY GSP the Angular screen replaced (grails-app/views/singleOnDemandAlert/adhocDetails.gsp), messages.properties, and the sibling adhoc aggregate controller - before writing a new literal; a GSP-to-Angular migration is what regresses these strings, and the pre-migration view is the spec. (b) Do NOT reuse cacheService.icrLongLabel for adhoc: it is per-UserProfile customisable, so a tenant that renames the scheduled screen silently renames the adhoc breadcrumb too. Resolve adhoc labels from their own i18n key (app.single.case.review.adhoc) with the literal as the getMessage default.

**Evidence (PVS-103753):** PVS-103753 on custom-formal: origin SingleOnDemandAlertRestService.groovy:89 'titleName: cacheService.icrLongLabel' inside a breadCrumbsData map whose titleNameUrl (SingleOnDemandAlertRestController.groovy:128) is createHref('singleOnDemandAlert','adhocReview'); symptom pvs-ng app.component.html:35 rendering {{ breadcrumbsData.titleName }} fed by alert-details.component.ts:1371 from adhoc-icr-alert-details-handler.service.ts:246. Attachment image-20260821-062842.png shows 'Individual Case Review >' at /adhoc/adhocIndividualCase/details?callingScreen=review&configId=66817. The correct wording already existed in three places at HEAD: messages.properties:3191 app.single.case.review.adhoc, adhocDetails.gsp:142 (the pre-migration GSP breadcrumb) and application.groovy:725; the aggregate twin already hardcodes 'Aggregate Adhoc Review' at AggregateOnDemandAlertRestController.groovy:228. Customisability confirmed at CacheService.groovy:952 (UserProfile.icrLongLabel ?: 'Individual Case Review'). A 24h log tail for 'fetchAlertDetails|singleOnDemandAlertRest' returned '(no matching lines in window)'. New SingleOnDemandAlertRestServiceBreadcrumbSpec: 5 of 6 fail at HEAD, 6/6 after.

---

## 'Error when sorting column C' on the ICR/adhoc-ICR grid -> orderSql routed C to the bare-alias date SQL via the legacy dateColumnOrder name list, for a scalar column the domain no longer has   <!-- learned:icr-grid-has-two-order-builders-legacy-scalar-name-list -->
_Learned from PVS-103561 · 2026-08-26 · confidence 0.82 · route B_

**Applies when:** A PVS ticket reports an error toast, a 500, or an endless processing bar when SORTING one column of an ICR / adhoc-ICR alert grid while the rest of the grid works and the same column filters fine; or when a scalar alert column is being dropped in favour of CASE_DATA_JSON (then grep every hardcoded name list in AlertService for it); or when a date/number sort intermittently fails only on alerts that contain blank, dash, blinded or partial values.

PVS builds a grid ORDER BY in TWO independent places and a fix in one never reaches the other: AlertService.orderQuery serves the criteria/GSP grids, while AlertService.orderSql serves the ICR / adhoc-ICR native-SQL grid (buildSqlQuery -> 'SELECT b.* FROM ( <inner> ) b <where> <order>'). Because the ORDER BY is appended OUTSIDE the sub-select, it can only reference aliases the inner SELECT projects - and that projection is exactly fetchColumnMap(domain), i.e. the domain's persistent properties plus caseDataJson. orderSql still decides 'is this a date column?' from the hardcoded legacy list dateColumnOrder (eventLockDate, eventReceiptDate, caseInitReceiptDate, lockedDate, caseCreationDate, dateOfBirth, eventOnsetDate, detectedDate, dispLastChange, dueDate), but seven of those scalar columns were dropped from the single-alert domains when their values moved into CASE_DATA_JSON keyed by the report-template javaVariable. A template field whose javaVariable COLLIDES with one of those legacy names therefore gets ordered by a bare alias that does not exist -> Postgres 'column "<name>" does not exist' -> HTTP 500 -> error toast plus a DataTables spinner that never stops, while every other column on the same grid sorts fine (they go through buildJsonOrderBy against caseDataJson). Diagnostic order for any 'error/500 when sorting column C on the ICR or adhoc ICR grid': (1) do NOT start in Angular and do NOT assume a data problem - the filter path is already dynamic (generateDateColumnFilters -> jsonbAliasFor), so an error on SORT with a working FILTER on the same column points straight at orderSql; (2) check whether C's name appears in a hardcoded list in AlertService; (3) check whether C is still a property of the alert domain (BaseSingleAlert/SingleCaseAlert/SingleOnDemandAlert) - if not, the bare alias is the bug. Two corollaries. (a) A ticket closed as 'duplicate, fixed in <other ticket>' is a red flag here: PVS-101298 fixed precisely this class in orderQuery (supportsDateOrderColumn/scaOnlyDateOrderColumns, which already record that SingleOnDemandAlert has no event_lock_date) and the duplicate-closure assumed that covered the Angular grid; it did not, and the tester rejected it. (b) The second landmine sits immediately behind the first: buildJsonOrderBy cast raw JSON text with a bare ::date/::numeric/::boolean, which aborts the same query with 'invalid input syntax for type date' on '', '-', a BLINDED/REDACTED marker or a partial date ('AUG-2026', '2026') - buildColumns re-renders only ISO-looking values as DD-MON-YYYY and passes everything else through verbatim. Make such helpers total: validate the text, cast in the THEN, ELSE NULL, raw text as tiebreak - the same guard handleDateColumn and icrGroupOrderBy already use.

**Evidence (PVS-103561):** PVS-103561 on custom-formal (Postgres and the log tail unreachable all run: 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22' and '(no matching lines in window)' even for 'API started'). Origin AlertService.groovy:14747 - 'else if (dateColumnOrder.contains(orderColumnMap.name))' (list at :486) sending eventLockDate to handleDateColumn:14842, whose output was captured verbatim from a HEAD test run: "ORDER BY CASE WHEN eventLockDate::TEXT ~ '^[0-9]{2}-[A-Za-z]{3}-[0-9]{4}$' THEN TO_DATE(eventLockDate::TEXT, 'DD-MON-YYYY') ...". That alias is unresolvable because SqlGenerationService.groovy:3486 wraps the projection as 'SELECT b.* FROM ( ... ) b' and AlertService.buildSqlQuery:4866 appends the ORDER BY outside it, while buildColumns:5042 projects only fetchColumnMap(SingleOnDemandAlert) + caseDataJson - and BaseSingleAlert.groovy:13-42 (base of SingleCaseAlert/SingleOnDemandAlert) declares detectedDate but no eventLockDate. The same fact was already encoded for the OTHER builder at AlertService.groovy:500-501 (scaOnlyDateOrderColumns) / :2358 (supportsDateOrderColumn), added by PVS-101298 - the fix this ticket was wrongly closed as a duplicate of. Attachments image-20260817-121611.png (configId=66817) and image-20260825-091517.png (configId=70521, the retest that rejected it) both show the 'Failed / An error occurred' toast next to a still-spinning processing bar. New AlertServiceIcrDateSortSpec: 17 of 19 fail at HEAD, 23/23 pass after; AlertServiceSpec 79 failures and SingleOnDemandAlertServiceExportSpec 16 failures are identical before and after.

---

## 'Field X shows by default / can't be configured' on the case details page -> the row is hardcoded AFTER the fieldConfigMap loop in caseDetail.gsp, not a missing config row   <!-- learned:casedetail-gsp-hardcoded-row-bypasses-field-mapping -->
_Learned from PVS-103929 · 2026-08-26 · confidence 0.75 · route A_

**Applies when:** A ticket says a field/row/section on the Grails case details page is 'displayed by default', 'shows for all cases', 'should only appear when enabled through configuration', or shows a stray '-' value; or any ticket about a newly added AI feature appearing where the AI feature is not licensed/enabled. Also apply proactively when adding anything to caseDetail.gsp, and when adding any UI element that consumes aiDispositionJson.

The Grails case-details screen (/signal/caseInfo/caseDetail, views/caseInfo/caseDetail.gsp) renders each section by iterating the server-built map inside '<g:each in="${v[0]}" var="paramKey, paramValue">'. EVERYTHING configurable flows through that loop: CaseInfoService.getCaseDetailsMapSafety builds fieldConfigMap from SignalQueryHelper.fetch_case_detail_field_labels -> 'vw_case_details_field_mapping WHERE FLAG_ENABLE = 1' (the pva/Oracle mart), carrying hideNull / hyperlink / width / groupingLevel per field. A row appended AFTER that g:each closes is therefore invisible to the whole configuration mechanism — no FLAG_ENABLE, no IS_FIELD_HIDDEN_IF_NULL — and no amount of config data can hide it. So for any ticket of the shape 'field X is displayed by default / should only show when enabled through configuration / cannot be turned off' on this screen, do NOT start by hunting a missing vw_case_details_field_mapping row and do NOT ask the DBA to disable it: open caseDetail.gsp, find the label, and check whether it sits INSIDE the '<g:each in="${v[0]}">' loop or after '</g:each>'. If it is after, the field is hardcoded and the fix is a model-supplied visibility flag computed in CaseInfoService.buildCaseDetailModel, not a config row. Note the section also has TWO render branches — a rx:containerCollapsible branch and a free-text 'g:else' branch used when CASE_DETAILS_SECTION.IS_FULL_TEXT = 1 (Narrative is one) — so grep for the label rather than assuming one site. Second, reusable half: PVS gates every AI-surface element on 'pvsignal.ai.enabled AND pvsignal.ai.disposition.enabled' (system, refreshable at runtime — RefreshConfigurationService watches both keys and rebuilds the ICR views) PLUS the alert's ExecutedConfiguration.generateAiProposedDisposition (per-alert, column GENERATE_AI_PROPOSED_DISP). That pair is re-typed inline at 8+ sites, so a NEW AI element is very likely to omit it and will then render for every tenant including ones that never bought the feature. Fastest audit for an ungated AI element: grep for the AI icon 'mdi-creation' and check each hit for the flags — and when hiding an AI artefact that may already be persisted, OR in 'a value already exists', because the value's existence proves the config was on at generation time and a pure config check would retroactively blank real data.

**Evidence (PVS-103929):** PVS-103929 on custom-formal. caseDetail.gsp:965 at HEAD was '<g:if test="${k == 'Narrative'}">' — outside the '<g:each in="${v[0]}">' loop that closes at :964 — with '${aiNarrativeCaseSummary ?: '-'}' at :971, so the AI Narrative Summary row rendered for every case with a literal '-'; introduced by 5feb7a3454 ('Fix regression issue while testing scenarios', 27-May-2026) and restyled by 233611f356, never gated. The configurable path it bypasses: CaseInfoService.groovy:804-812 builds fieldConfigMap from SignalQueryHelper.groovy:8598 'vw_case_details_field_mapping WHERE FLAG_ENABLE = 1'. The gate that every other AI element uses: AlertFieldService.groovy:1397 (strips the same aiCaseSummary column from ICR grids), singleCaseAlert/view.gsp:263, _alertConfiguration.gsp:29, _alertCriteria.gsp:330 and :401, disposition/list.gsp:29 and :49, dashboard/index.gsp:236, ReportExecutorService.groovy:285 and :3155; the canonical two-layer accessor is AiDispositionService.isFeatureEnabled():50 + isAiDispositionEnabledForConfig():60, whose own javadoc states the rule. Latent trap found in that method: 'executeQuery(...)?.first()' throws NoSuchElementException on an empty list (an id with no ExecutedConfiguration row), harmless while it was private and only called after a successful run, fatal once a render path calls it. Route A gave a corroborating negative: a 24h log tail for 'caseDetail|aiCaseSummary|buildCaseDetailModel|Narrative' returned '(no matching lines in window)' — nothing throws, the classic silent-render signature — while Postgres stayed unreachable ('ssh: connect to host 10.105.1.185 port 22'). Fix verified fail-first: CaseInfoNarrativeSummaryVisibilitySpec is 12/12 with the fix and 12/1-failure with only the GSP reverted to HEAD; AiDispositionServiceSpec 55/55; the 22/21/14 failures in CaseInfoServiceSpec, CaseInfoControllerSpec and CaseInfoControllerAdhocNarrativeSpec are identical at HEAD.

---

## 'The AI did not consider X' -> the AI case payload is a report-template projection of caseDataJson, so anything stored outside it (comments, tags) can never reach the model   <!-- learned:ai-payload-is-a-template-projection-of-casedatajson -->
_Learned from PVS-103699 · 2026-08-26 · confidence 0.85 · route B_

**Applies when:** Any ticket saying an AI-generated artefact (proposed disposition, narrative summary, confidence score) ignored, missed or contradicted some case attribute — a comment, a tag, a field the user can see on screen — or shows null/'-' where a configured disposition should have matched. Also apply proactively when adding an input to any AI flow, when adding a key to the disposition options or field descriptions, and whenever a change re-keys case_data_json (which pairs with the existing case-data-json-key-scheme-churn entry).

Every AI feature on the ICR/case-series line (proposed disposition, narrative summary) sends the model a JSONL case file built by caseSeriesService.prepareCaseSeriesData, which ends in remapKeysToLabel: it iterates the report template's javaVariable->label map and keeps ONLY keys present in it. So the AI's view of a case is exactly 'the report template's fields, relabelled' — nothing more. Any case attribute that lives outside SingleCaseAlert.caseDataJson (case comments in GlobalCaseCommentMapping/comment_case_g on the pva|faers datasource, alert tags, attachments, dispositions) is structurally invisible to the model: no exception, no log line, and the AI's rationale reads as a confident negative ('Field X is null -> NOT MET', 'no relevant information is found in the narrative'), which testers reasonably report as an AI quality problem rather than a missing-input bug. Triage order for any 'the AI ignored X' ticket: (1) read the aiDispositionRationale/summary text in the grid first — it enumerates what the model actually received, so it tells you immediately whether the field was absent versus present-and-misjudged; (2) if absent, do NOT tune prompts or descriptions — check whether X is in caseDataJson at all, and whether its key is one of the template's javaVariables; (3) inject it AFTER prepareCaseSeriesData (a key added before the transform is silently dropped) and add a matching entry to the field-description map, because a bare unexplained key is not reliably weighed. Three follow-through traps that make a payload-only fix incomplete. (a) The dedup cache (AiDispositionResultCacheService) keys on (tenant, case_id, version_num) with a disposition_options_hash that fingerprints ONLY the run-wide inputs (dispositionOptions + fieldDescriptions) — never a case's own content — so a newly added per-case input must either enter the fingerprint or force a cache miss, else the pre-change answer is served forever. (b) The re-trigger query in uploadAIDispositionDataToS3 selects only alerts with 'aiDispositionJson IS NULL OR status = FAILED', which excludes precisely the cases a user is re-generating (a case showing '-' already has a non-null JSON written by the 'no real disposition' branch of saveResultsForDomain, so it looks processed); widen it for whatever changed. (c) Adding an entry to fieldDescriptions changes the fingerprint at EVERY site that computes it, so route them all through one accessor — the hash stored by storeAiDispositionOptionsHash must equal the hash a later bulkLookup computes, or dedup silently stops working entirely.

**Evidence (PVS-103699):** PVS-103699 on custom-formal (configId 68333, viewId 5348037; Route A DB unreachable all run — 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22' — and a 168h tail for 'AI-DISP|aiDisposition|AI-CS' returned '(no matching lines in window)', the silent signature). The rationale in attachment image-20260820-092632.png names its own inputs: 'Patient Pregnant must be Yes: Field "Patient Pregnant?" is null -> NOT MET ... proposedDisposition must be null. The case narrative is: "This is for FCE screen." No relevant information for any disposition criteria is found in the narrative' — while image-20260820-092548.png shows the comment modal on the same row holding the pregnancy/rechallenge/fatal/US facts. Projection: CaseSeriesService.groovy:456-481 prepareCaseSeriesData -> :519-546 remapKeysToLabel ('fieldDisplayMap.each { if (caseRow.containsKey(key)) remappedRow.put(value, ...) }'), fed by icrFieldList:550-562. Comment store: AlertCommentService.groovy:155-167 listSingleCaseComments and :1487 getGlobalCommentByCaseList, both on GlobalCaseCommentMapping (domain maps table 'comment_case_g', datasources = pvsignal.supported.datasource, id column ROWID). The three traps, at HEAD: AiDispositionService.groovy:100-105 (candidate query limited to null/FAILED), AiDispositionResultCacheService.fingerprintOf:50-60 (options + fieldDescriptions only), and the three separate fingerprint sites AiDispositionService.groovy:91, :567, :1039. Fix verified fail-first: AiDispositionServiceCaseCommentSpec 13/13 fail at HEAD and 13/13 pass after; AiDispositionServiceSpec 55/55, AiDispositionResultCacheServiceSpec 14/14, AiDispositionCallbackControllerSpec 11/11, AIDispositionRequestDTOSpec 2/2; CaseSeriesServiceSpec's 11 failures identical before and after.

---

## AI proposed disposition contradicts its own rationale -> criteria evaluation lives entirely in the external aiAssistedDisposition service; PVS's only gate is confidenceScore > 0   <!-- learned:ai-disposition-criteria-evaluation-is-external-not-pvs -->
_Learned from PVS-103698 · 2026-08-26 · confidence 0.75 · route B_

**Applies when:** Any ticket saying the AI proposed disposition is wrong, contradicts its rationale, is shown when criteria are not met, is missing when they are met, or has a suspicious confidence score — especially when a criterion references a field that is blank for that case. Also apply before adding any PVS-side validation of an AI answer, and before assuming an 'AI ignored X' ticket is the payload-projection bug: use the other-row-has-a-value check to tell the two apart first.

PVS holds NO disposition-criteria logic. Disposition.description (free text, maxSize 8000, the criteria ARE prose — the domain has no structured criteria fields) is read for AI purposes at exactly one site, AiDispositionService.buildDispositionOptions, flattened to displayName->description and uploaded as dispositionOptions.json; AIDispositionRequestDTO.toAIPayload then posts only S3 file references + narrativeKey + caseIdentificationKey + callbackUrl. No prompt, no strictness contract, no structured criteria. So every 'the AI proposed/skipped/mis-scored a disposition' ticket is an external-service evaluation defect UNLESS the case payload is provably missing the field — and PVS writes the answer back behind a single gate, `if (result && (result.confidenceScore ?: 0) > 0)`, with no check that criteria were met and no cross-check against the returned rationale. Two things make this fast to triage and stop a wrong-layer fix. (a) THE DISCRIMINATOR against the sibling payload-projection bug (see ai-payload-is-a-template-projection-of-casedatajson): read the rationale text first — it names its own inputs — then decide whether the field REACHED the model. Nulls survive the entire write/transform chain (ReportExecutorService.fetchAlertDataFromReportSql keeps every projected column including NULLs; both cleanDataForJsonb impls map null->null; remapKeysToLabel gates on containsKey so a present-but-null key passes; and Grails' MapMarshaller has no null-value skip, so `caseData as JSON` emits "Field": null). Therefore a blank cell means 'key present, value null' whenever the column is projected — and the cheapest proof that it IS projected needs no DB at all: find ANY other row in the same grid with a non-blank value in that column. If yes, the model saw the field and the origin is external. If EVERY row is blank, suspect the projection instead (a template field whose targetColumnText is blank is dropped from the report SELECT at fetchAlertDataFromReportSql, so its key never exists, while the grid still shows the column as '-' via composeAlert's DASH fallback). (b) DO NOT 'fix' this in PVS by parsing the description or the rationale in Groovy: the expected behaviour is already reachable with zero PVS change, because if the service returns proposedDisposition null (or confidenceScore 0) saveResultsForDomain writes a blank disposition and composeAlert renders '-' while the rationale column still shows the reasoning. Tell the AI team that instead. Related input-quality gap worth checking on any AI-disposition ticket: pvsignal.ai.disposition.fieldDescriptions is a HARDCODED, LABEL-keyed config map, so on a tenant with custom ICR labels the AI receives descriptions for fields absent from the case rows and none for the fields actually in play. To hand the AI team their RCA inputs without a requestId, the three files are at s3://<pvs.ml.stats.S3.bucket>/ai-disposition-info/tenant_<tenantId>/config_<execConfigId>/<requestId>{.jsonl,-dispositionOptions.json,-fieldDescription.json}, and EXECUTED_CONFIGURATION.AI_DISPOSITION_S3_INPUT_KEY holds the jsonl key.

**Evidence (PVS-103698):** PVS-103698 on custom-formal (configId 68149, viewId 5348037; Route A dead all run — pg and oracle(pva) both 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22', and a 168h tail for 'AI-DISP|aiDisposition|proposedDisposition' returned '(no matching lines in window)'). Config screenshot image-20260820-090136.png: 'Case requires attention' (AI Proposed Disposition = Yes) description carries 5 criteria including 'Product Positive Rechallenge results can be No or Yes'. Grid screenshots image-20260820-090810/090817/090822.png: case US20220951666 has that column '-' yet is proposed 'Case requires attention', with the rationale enumerating only the three single-value criteria and concluding 'All criteria met'; the row above it, US20180851602, shows 'Yes' in the SAME column — the projection proof. Code, all line-verified at HEAD: AiDispositionService.groovy:916-930 (sole AI reader of Disposition.description), :617 (`if (result && (result.confidenceScore ?: 0) > 0)`), :620 (stores result.proposedDisposition verbatim), :628-632 (the blank-disposition branch that already yields '-'); AIDispositionRequestDTO.groovy:18-45 (payload is file refs only); application_4.groovy:1406 (pvsignal.ai.disposition.url, :9912/aiAssistedDisposition) and :1411-1462 (the hardcoded label-keyed fieldDescriptions, containing none of this tenant's ICR labels); Disposition.groovy:14,37 (description is free text, maxSize 8000 — no structured criteria, and no truncation); null survival at ReportExecutorService.groovy:2606-2608, SingleCaseAlertService.groovy:564-565, CaseSeriesService.groovy:541, plus `javap -c` on org/grails/web/converters/marshaller/json/MapMarshaller from converters-5.0.0.jar showing the value branch has no null check; grid DASH fallback at SingleCaseAlertService.groovy:6094-6106. `grep -rn 'criteriaMet|allCriteria|fullyMet'` over pvsignal + pvs-ng returns nothing.

---

## Imported/child alert differs from its template on ONE field -> the template->child copy is a hand-enumerated property map in ImportConfigurationService that omits it; the ExecutedConfiguration and the view are innocent   <!-- learned:template-child-copy-is-hand-enumerated-drops-new-fields -->
_Learned from PVS-103697 · 2026-08-26 · confidence 0.88 · route B_

**Applies when:** A ticket says an imported child alert, a master-template-generated alert, or a 'create alert from template' copy shows a different value from its template for one specific field - a checkbox, a flag, a dropdown - while the rest of the copied alert is correct; or a child alert 'does not pick up' a newly released configuration option. Also apply proactively whenever a property is added to BaseConfiguration / Configuration: add it to createAlertFromTemplate AND updateAlertFromTemplate in the same commit as the domain, the create/edit GSP and the ExecutedConfiguration map, because the two import copies are the ones every feature commit forgets.

PVS clones a configuration template into a child alert with TWO hand-written, field-by-field copies in ImportConfigurationService: createAlertFromTemplate (one giant 'new Configuration(...)' constructor map, ~70 keys) and updateAlertFromTemplate (~60 individual assignments for an already-existing child). Neither uses bindData, properties = , or any reflective copy, so ANY property added to BaseConfiguration after those methods were written is silently absent from the child and falls back to its domain default - no exception, no log line, and the value looks deliberate on screen. So for any ticket of the shape 'the imported / child / master-generated alert shows field X differently from its template', do NOT start at the view and do NOT start at ExecutedConfiguration: grep the property name in ImportConfigurationService.groovy first, and if it is missing from those two maps, that is the whole bug. Three things make this fast and keep the fix complete. (a) The downstream layers are almost always correct and must be exonerated, not patched: ReportExecutorService's ExecutedConfiguration constructor map copies the field verbatim, and SingleCaseAlertController.viewExecutedConfig passes the ExecutedConfiguration into views/singleCaseAlert/view.gsp AS 'configurationInstance' - so a Configuration-level wrong value reaches the alert-information page unchanged and untraceable. Confirm the field IS in ReportExecutorService's map before blaming the copy; if it is missing THERE instead, the child config is right and only the executed view is wrong, which is a different (and narrower) fix. (b) Fix BOTH methods or the bug half-persists: createAlertFromTemplate covers first import (updateConfigurationFromTemplate) plus the single-alert 'create from template' controller action plus the master-template path in ReportExecutorService, while updateAlertFromTemplate covers re-import of an existing name AND updateAlertFieldsFromTemplate (the master-refresh, isRefreshConfig = true). Patch only the create side and a re-import or refresh will never repair the already-broken children. In updateAlertFromTemplate, put criteria-style flags OUTSIDE the 'if (!isRefreshConfig)' block (that block is only for ownership/schedule/date/product resets), so refresh re-syncs them too. (c) Always add a negative test that a template with the flag OFF still produces a child with it OFF - a spec that only asserts the true case passes at HEAD by coincidence whenever the domain default happens to match.

**Evidence (PVS-103697):** PVS-103697 on custom-formal (Route A dead all run: 'evidence pg' -> 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out', and a 24h tail for 'importConfiguration|ImportConfig|generateAiProposedDisp|Exception' returned '(no matching lines in window)' for both pvs and pvs-angular - the silent-copy signature). Origin ImportConfigurationService.groovy:493-570, whose new Configuration(...) map lists includeWHODrugs, isMultiIngredient, studyCases, onlyPoi, pvrTemplateId and ~65 more but not generateAiProposedDisposition (a repo-wide grep for the name returned zero hits in that file at HEAD), with the identical omission in the sibling updateAlertFromTemplate:2811-2945; callers createAlertFromTemplate at :1766 (import) / ImportConfigurationController.groovy:80 / ReportExecutorService.groovy:5045 (master template), updateAlertFromTemplate at :1248 (re-import) / :3038 (updateAlertFieldsFromTemplate, whose own javadoc says 'child alerts ... master alert configuration'). Default that fills the gap: BaseConfiguration.groovy:121 'Boolean generateAiProposedDisposition = false', column GENERATE_AI_PROPOSED_DISP at :172. Exonerated layers, line-verified: ReportExecutorService.groovy:1658 'generateAiProposedDisposition: configuration.generateAiProposedDisposition' and SingleCaseAlertController.groovy:161-169 -> singleCaseAlert/view.gsp:266-268. Attachments: viewExecutedConfig?id=68149 ('icr ai disp temp') = Yes vs viewExecutedConfig?id=68222 ('icr ai disp c4') = No, with executionStatus showing c1..c4 as that template's imported children, all Completed. Fix verified fail-first: new ImportConfigurationServiceAiDispositionSpec is 5-of-8 failing at HEAD (the true create case plus all four update-sync cases; the false/null cases pass at HEAD only because the default coincides - exactly the trap in point (c)) and 8/8 after; the neighbouring ImportConfigurationServiceSpec + ImportConfigurationControllerSpec show the same 7 pre-existing failures before (67/7) and after (75/7).

---

## AI artefact visible on the ICR grid but '-' on the case series / another alert type -> the row's ai_disposition_json was never populated; AI_DISPOSITION_RESULT is the ONLY cross-alert carrier, and the column-spec half may already be shipped (which disguises it as a data bug)   <!-- learned:ai-artefact-crosses-alert-types-only-via-ai-disposition-resu -->
_Learned from PVS-103533 · 2026-08-26 · confidence 0.82 · route B_

**Applies when:** A ticket says an AI-generated field (narrative summary, proposed disposition, confidence score, rationale) is populated on one screen but blank/'-' on another for the SAME case, especially ICR grid vs the case series opened from an aggregate alert, or vs add-case rows; or a story requires an AI field to be available 'in all areas of the application'. Also apply proactively when adding any AI-artefact column to a grid (ship the field-spec half and the data half for every path that creates rows for that grid in the same commit), and when adding any new consumer of AI_DISPOSITION_RESULT.

Every AI artefact on the ICR line (aiProposedDisposition, aiConfidenceScore, aiDispositionRationale, aiCaseSummary) lives in one place per row - SingleCaseAlert.ai_disposition_json - and is written by exactly ONE pipeline: the ICR alert execution in ReportExecutorService, gated on Configuration.generateAiProposedDisposition. Every OTHER set of SingleCaseAlert rows is built from the mart and gets ai_disposition_json = NULL: the case series drilled from an aggregate alert (SingleCaseAlertController.caseSeriesDetails -> AggregateCaseAlertService.caseDrillDown -> SingleCaseAlertService.createAlertForCaseSeries -> persistCaseSeries -> saveFieldsInSingleCaseAlert, which sets caseDataJson and NOT aiDispositionJson), add-case, temp case series. composeAlert then emits Constants.Commons.DASH_STRING, so the cell is '-' with no exception, no error toast and no log line - the same silent signature as the other AI entries in this KB. The ONLY cross-alert carrier is the dedup table AI_DISPOSITION_RESULT, keyed (tenant_id, case_id, version_num) and written by AiDispositionService.saveResultsForDomain -> AiDispositionResultCacheService.bulkUpsert; if a flow does not read that table, the artefact cannot reach it. Diagnostic order for any 'AI field X shows on screen A but not screen B for the same case': (1) do NOT start in Angular and do NOT tune prompts or the payload - first confirm screen B renders the COLUMN (if the header is there and the value is '-', the field spec is fine and only the row data is missing); (2) ask which pipeline created screen B's rows - if it is a mart drill-down, ai_disposition_json is NULL by construction and that is the whole bug; (3) fix it by reading AI_DISPOSITION_RESULT where the rows are persisted, not by re-running AI. Four traps that make a naive fix wrong. (a) Do NOT reuse AiDispositionService.applyCachedDispositionsToExecConfig or gate on generateAiProposedDisposition: isAiDispositionEnabledForConfig reads ExecutedConfiguration.generateAiProposedDisposition, and saveCaseSeriesConfiguration/saveCaseSeriesExecutedConfig never set it, so every mart-built alert fails that gate. That flag governs GENERATING an artefact; surfacing an existing one must be gated on the pvsignal.ai.enabled + pvsignal.ai.disposition.enabled pair alone. (b) Carry over only the field the target screen is meant to show. The proposed disposition / score / rationale are produced against the ORIGINATING alert's disposition options and are deliberately hidden on drill-down views (AlertFieldService.DRILLDOWN_HIDDEN_FIELDS keeps aiCaseSummary and drops the other three) - copying them leaks one alert's disposition into another. (c) bulkLookup is filtered by disposition_options_hash, which is correct for a disposition and WRONG for a narrative summary: a summary restates the narrative and does not depend on the options, so an options edit would silently blank it. Add a summary-specific lookup that omits the fingerprint. (d) The identity is the SingleCaseAlert.caseId/caseVersion scalar columns, not the JSON: extractIdentity reads the PVA keys masterCaseId/masterVersionNum, but caseDrillDown REMAPS those to caseId/caseVersion for non-PVA datasources (caseDrillDown.javaVariableViewInstanceKeyMap), so JSON-key extraction silently finds nothing off-PVA while the scalar columns are correct on every datasource (set via icr.fixedFieldMap in saveFieldsInSingleCaseAlert). Corollary worth checking on any such ticket: the fix is ordering-sensitive. Populating at row-creation time only helps when the artefact was generated BEFORE the second screen's rows were built - a case series created first stays '-' until it is regenerated, because the ICR callback does not push newly generated artefacts out to other alerts' existing rows. Second corollary: when a story says 'shall be available in all areas of the application', expect the field-spec half to have landed and the data half to be missing - that asymmetry is what makes these tickets look like data problems and sends fixes to the wrong layer.

**Evidence (PVS-103533):** PVS-103533 on custom-formal. Route A dead all run: evidence check reported [postgres, ssh, oracle_sources] available but every pg query returned 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out', and a 24h tail for 'AI-DISP|aiCaseSummary|caseSeries|Case Drill down flow' returned '(no matching lines in window)' on both pvs and pvs-angular - the silent signature. Attachments settle it from the UI: image-20260817-060453.png shows a full Narrative Summary for US20190459731(4) on the ICR grid at configId=66365, image-20260817-060459.png shows the same case at configId=66469 ('Safety DB - Case Series (PARACETAMOL: Pyrexia)') with the Narrative Summary column PRESENT and '-' on every row (66469 > 66365 proves the series was created after the summary existed), and image-20260817-060512.png is the PVS-98943 requirement line. Code, all line-verified at HEAD: write side ReportExecutorService.groovy:289-296 and :3155-3158 (both gated on configuration.generateAiProposedDisposition) -> AiDispositionService.groovy:619-624 (aiCaseSummary stored) and :638-662 (bulkUpsert into the cache); cache AiDispositionResultCacheService.groovy:109-137 keyed (tenant_id, case_id, version_num) with bulkLookup:69 fingerprint-filtered on disposition_options_hash; case-series build SingleCaseAlertController.groovy:2631 -> AggregateCaseAlertService.groovy:2594 -> SingleCaseAlertService.groovy:1305 -> :1385 -> :488-527 (caseDataJson set, aiDispositionJson absent); read side SingleCaseAlertService.groovy:6086-6107 (DASH fallback at :6104, PENDING/PROCESSING overlay keyed off ec.aiDispositionStatus which is null for a case series); blocked carrier AiDispositionService.groovy:60-70 vs SingleCaseAlertService.groovy:3815 and :3966 (generateAiProposedDisposition never set on either the case-series Configuration or its ExecutedConfiguration); already-shipped spec half AlertFieldService.groovy:39-43 and :1397-1402 (DRILLDOWN_HIDDEN_FIELDS drops disposition/score/rationale, keeps aiCaseSummary); identity remap trap application.groovy:2776,2779 (icr.fixedFieldMap) vs :2786-2789 (caseDrillDown.javaVariableViewInstanceKeyMap masterCaseId->caseId). Fix verified fail-first: new SingleCaseAlertServiceCaseSeriesNarrativeSummarySpec is 4-of-11 failing with the method body reverted to HEAD behaviour and 11/11 after; new AiDispositionResultCacheServiceCaseSummarySpec 8/8; AiDispositionResultCacheServiceSpec 14/14, AiDispositionServiceSpec 55/55, SingleCaseAlertServiceCaseDetailsUrlSpec 27/27 all unchanged; SingleCaseAlertServiceSpec shows the same 36-of-109 pre-existing failures before and after (confirmed by reverting both modified files and re-running).

---

## 'Grid shows a value the config no longer allows' -> the value is a persisted AI/derived answer rendered verbatim; the column's own advanced-filter possible-values builder already encodes the restriction the renderer omits   <!-- learned:persisted-ai-answer-not-revalidated-filter-list-reveals-cont -->
_Learned from PVS-103006 · 2026-08-26 · confidence 0.80 · route B_

**Applies when:** A grid/export shows a stale or disallowed value for an AI-generated or otherwise config-derived column (AI proposed disposition, confidence score, rationale) after an admin toggled a flag or edited criteria; or a newly enabled option 'never appears for any case'; or before adding any new consumer/renderer of ai_disposition_json. Also apply proactively when adding a value-restricting rule to a server-driven grid column: implement it once and apply it to BOTH the rendered value and the filter possible-values builder.

When a ticket says a grid column displays something the configuration has since disallowed ('X is shown even though its option is disabled') AND a newly enabled sibling 'is not displayed for any case', do NOT start by hunting the generation payload — on the AI-disposition line that payload is already filtered (AiDispositionService.buildDispositionOptions uses Disposition.findAllByDisplayAndAiEligible(true,true)) and the dedup cache is fingerprint-scoped, so both are usually innocent. There are two separate defects behind that pair of symptoms, and fixing only one leaves the tester rejecting again. (a) DISPLAY: AI answers live in single_case_alert.ai_disposition_json, written once at generation time and never revisited, and SingleCaseAlertService renders them verbatim at TWO sites — composeAlert (grid) and the export twin — so any config flag flipped afterwards is ignored for every row already answered. The fastest way to discover the INTENDED contract without guessing is the same column's advanced-filter possible-values builder: SingleCaseAlertRestService.getPossibleValues already restricts aiProposedDisposition to cacheService.getAiEligibleDispositionNames(). A filter list narrower than the rendered values is the fingerprint of this whole bug class, and it is the reviewer-proof argument that a render-time filter is correct rather than a band-aid. Generalise it: whenever a rendered value and its filter list are built by different code, diff them. (b) REGENERATION: the re-trigger candidate query (uploadAIDispositionDataToS3, fromDb path) selected only 'aiDispositionJson IS NULL OR status = FAILED', i.e. it skips exactly the already-answered cases a user is regenerating — so no config change can ever propagate, which is why the newly enabled option appears nowhere. ExecutedConfiguration.aiDispositionOptionsHash is already recorded for precisely this comparison (its javadoc says so) but was consulted only by the dedup cache; compare it against the current fingerprint and re-evaluate the whole run when it differs. Two corollaries. Treat a null recorded fingerprint as 'predates tracking', NOT as changed, or the first re-trigger after an upgrade re-sends every historical run to a paid external service. And when suppressing an AI proposal, clear the score and rationale with it but KEEP aiCaseSummary — the narrative summary does not depend on the disposition option set (same reasoning as the case-series carry-over entry) — and never route the PENDING/PROCESSING placeholder map through the suppression, since its values are a progress message, not a disposition name.

**Evidence (PVS-103006):** PVS-103006 on custom-formal (Route A dead all run: evidence pg -> 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out', and a 168h tail for 'AI-DISP|aiEligible|dispositionOptions|proposedDisposition' returned '(no matching lines in window)' for both pvs and pvs-angular). Attachments mapped onto disposition/list.gsp:20-50 give 'Safety Topic' aiEligible=false and 'Review case on AI' aiEligible=true, while image-20260804-111924.png shows a 'Safety Topic' badge on the ICR grid at configId=61589&viewId=5348037. Exonerated at HEAD: AiDispositionService.buildDispositionOptions():929 findAllByDisplayAndAiEligible(true,true), and AiDispositionResultCacheService.bulkLookup():89-91 filtering on disposition_options_hash with fingerprintOf():50-60. Defect (a): SingleCaseAlertService.composeAlert():6098-6106 and the export twin :2931-2935 put ai_disposition_json values in verbatim; the contract proof is SingleCaseAlertRestService.groovy:368 using cacheService.getAiEligibleDispositionNames() (CacheService.groovy:451-455, kept fresh by DispositionController.groovy:165). Defect (b): uploadAIDispositionDataToS3():99-105 'isNull(aiDispositionJson) OR status = FAILED' versus the unused ExecutedConfiguration.aiDispositionOptionsHash written at callAIDispositionService():~440 (storeAiDispositionOptionsHash) whose javadoc at resolveOptionsHashForResults says 'lets a later lookup tell whether those inputs have since changed'. Manual re-trigger entry point: AiDispositionCallbackController.triggerAiDisposition():55-82. Fix verified fail-first: SingleCaseAlertServiceAiDispositionEligibilitySpec 13/13 and AiDispositionServiceStaleInputsSpec 7/7 pass with the fix and 20/20 FAIL with only the two production files reverted to HEAD; AiDispositionServiceSpec 55/55, AiDispositionResultCacheServiceSpec 14/14, AiDispositionCallbackControllerSpec 11/11, SingleCaseAlertServiceCaseDetailsUrlSpec 27/27 unchanged; SingleCaseAlertServiceSpec 36/109, SingleCaseAlertServiceExportSpec 44/62 and AiCaseSeriesCallbackControllerSpec 22/34 show identical pre-existing failure counts before and after.

---

## 'Generated for only N of M cases, and re-running does nothing' -> the write path stamped the never-answered rows as processed, which seals them out of the retry query AND the dedup cache; and run status SUCCESS is what DISABLES the re-generate button   <!-- learned:unanswered-rows-stamped-processed-seal-the-retry-and-the-cac -->
_Learned from PVS-102981 · 2026-08-26 · confidence 0.78 · route B_

**Applies when:** A ticket says an AI/external generation is 'partially failed', 'generated for only N cases', 'completed for some cases only', or that re-running the generation does nothing / instantly fails; or a status/flag toggled by a background run leaves a UI action greyed out. Also apply proactively when adding any per-row 'processed' marker for work driven by an external service, when adding a retry/candidate query that selects work by a status predicate (review the write path that produces those statuses in the same change), and before writing anything into a dedup cache keyed by an input fingerprint.

For any ticket of the shape 'the AI/external run only produced results for N of M cases' or 'partially failed', do NOT start on the generation payload or the external service — start on the WRITE path, and ask what it stores for a case the service returned NO result line for. On the AI-disposition line, AiDispositionService.saveResultsForDomain has one branch serving two very different outcomes: 'the AI answered and proposed nothing' (finished; blank is correct so the grid renders '-') and 'result == null, the AI never answered this case' (a partial run's normal shape — the callback even has a PARTIAL_SUCCESS branch for it). Stamping the second like the first writes status:'' which matches NEITHER arm of the re-trigger candidate query (isNull('aiDispositionJson') OR ai_disposition_json->>'status' = 'failed'), so those cases are excluded from every future trigger; and the same blank is pushed into the dedup cache under the current options fingerprint, so bulkLookup calls them HITS and splitCacheHitsAndMisses drops them from the AI request even on a fresh run. The partial state is self-sealing: the next trigger finds zero candidates, returns without an S3 key, and triggerAIDispositionAsync concludes FAILED and notifies 'generation failed' having called the AI zero times — which is why the tester sees an instant failure toast and a permanently half-populated column. Three things make this fast and keep the fix complete. (a) DIAGNOSE BY THE STORED STATE, not by the toast: 'ai_disposition_json->>'status' = '''' (blank, non-NULL) on the missing rows proves the blank-stamp origin, whereas 'ai_disposition_json IS NULL' on them points instead at a whole-job external failure with the visible rows served from cache — the two are indistinguishable from the UI. Match the notification text against messages.properties too: app.notification.ai.disposition.failed ('generation failed') vs .partialSuccess ('completed with partial failures') tells you which callback branch ran, and .failed means processAIDispositionCallback discarded the result file entirely and saved nothing. (b) FIX IT BY MARKING, NOT BLANKING: stamp never-answered rows with the status the retry query already looks for (AiDispositionStatus.FAILED, lowercase 'failed') — it is display-neutral because composeAlert renders blank and failed identically as DASH — and gate the cache write on 'the service actually answered', or a correct retry query still finds nothing to send. (c) THE RUN-STATUS CONTRACT IS INVERTED-LOOKING AND CROSS-REPO: SingleCaseAlertRestController sets aiDispositionEnabled = (aiDispositionStatus == SUCCESS), and pvs-ng alert-details-tools.component.ts feeds that value straight into setAiDispositionDisabled(...) — so SUCCESS DISABLES the 'Generate AI Proposed Disposition' action. Closing an incomplete run as SUCCESS therefore locks the user out of finishing it, so an incomplete run must be recorded as PARTIAL_SUCCESS. Generalise the last point: before changing any run/job status value, grep the frontend for the flag it feeds — the backend field name may read as the opposite of what the UI does with it. Related trap on the same path: an empty candidate set has two meanings, and reading 'no rows pending' as a failure produces a 'generation failed' notification for an alert that was simply already complete; count the exec config's rows to tell 'already done' (conclude SUCCESS) from 'no cases at all' (a real failure).

**Evidence (PVS-102981):** PVS-102981 on custom-formal (Route A advertised as available but dead all run: every pg/oracle query returned 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out', and log tails for 'AI-DISP|AI-CS|S3-READ|S3-UPLOAD' returned '(no matching lines in window)' at 6h, 168h AND 720h; the Jira MCP refused cloud id 38e28a84-0101-44a0-9e50-baa48e9e1597). Attachments settle the symptom: image-20260804-071003.png shows alert 'TestICR-5YEars' (configId=60493, viewId=6918, '2299 entries (filtered from 1256 total entries)') with the notification '"TestICR-5YEars" AI Proposed Disposition generation failed.' — verbatim messages.properties:4805, NOT :4804 partialSuccess — and image-20260804-071022.png shows the Proposed Disposition column filtered to 'Showing 1 to 50 of 103 entries (filtered from 1256 total entries)'. Code, all line-verified at HEAD: origin AiDispositionService.groovy:644-652 (the shared blank branch, reached when result == null) and :668-675 (the blank pushed into the cache via AiDispositionResultCacheService.bulkUpsert, whose bulkLookup:69-101 filters on disposition_options_hash); the query it evades at :101-107; the self-sealing conclusion at :704-712 (triggerAIDispositionAsync's no-S3-key branch -> FAILED + notify) with the sibling all-cache-hit branch at :127-140 showing the SUCCESS conclusion it should have matched; the PARTIAL_SUCCESS branch proving partial answers are anticipated at :587; display-neutrality of blank vs failed at SingleCaseAlertService.groovy:6094-6106 (DASH fallback); and the cross-repo inverted gate at SingleCaseAlertRestController.groovy:301 -> pvs-ng/src/app/shared/modules/alert-details/components/alert-details-tools/alert-details-tools.component.ts:565 setAiDispositionDisabled(!!detailsConfig?.aiDispositionEnabled) with the setter at :583-593. Fix verified fail-first: new AiDispositionServicePartialResultsSpec is 6-of-9 FAILING with only the production file reverted to HEAD and 9/9 after, the 3 HEAD-passing ones being deliberate negative controls (answered-with-confidenceScore-0 stays blank, an existing real disposition is untouched, an alert with no cases does NOT conclude SUCCESS); AiDispositionServiceSpec 55/55, AiDispositionCallbackControllerSpec 11/11, AiDispositionResultCacheServiceSpec 14/14 all green on a successful compile.

---

## Action fails with the generic 'request has been failed' toast only from a dashboard/My-Inbox widget drilldown -> that screen has NO ExecutedConfiguration and the frontend sends the -1 sentinel; the tool-visibility predicate hand-enumerates screens and missed it   <!-- learned:dashboard-drilldown-minus-one-execconfig-sentinel -->
_Learned from PVS-102980 · 2026-08-26 · confidence 0.82 · route B_

**Applies when:** Any ticket where a menu/toolbar action errors with a GENERIC server-error toast, but only when the screen was reached by drilling down from a dashboard widget (My Inbox, ICR widget, AI Prioritized, Early Detection) - especially if the breadcrumb shows an EMPTY alert name like 'Safety DB - Case Series ()', the URL has callingScreen=dashboard and no configId, and the grid mixes rows from several different alert names. Also apply proactively whenever adding a tool to individual-tools-config.constant.ts whose handler dereferences detailsConfig.executedConfigId, whenever adding a new calling screen, and before concluding from a silent log that a trigger endpoint was never called.

Cross-alert dashboard drilldowns (My Inbox / ICR widget) aggregate SingleCaseAlert rows from MANY alerts, so there is no single ExecutedConfiguration. pvs-ng encodes this in exactly one place - individual-alert-details-handler.service.ts getDetailsConfig(): 'executedConfigId: this.callingScreen === "dashboard" && !this.exConfigId ? -1 : this.exConfigId!' - and SingleCaseAlertRestController.fetchAlertDetails ECHOES that -1 straight back in dataMap.executedConfigId. So any exec-config-scoped action offered on that screen posts -1 and dies downstream. Three traps make this look like a backend bug when it is a frontend visibility bug. (a) -1 is Groovy-TRUTHY, so a backend '!execConfigId' guard does NOT catch it; execution falls through to ExecutedConfiguration.read(-1) -> null -> recordAbsentResponse(restApi.error.serverError) = 'Your request has been failed. Please connect to Administrator' (messages.properties:6320). Match that exact toast string against messages.properties FIRST - it identifies the branch instantly, and because the controller logs its '[AI-DISP] Manual trigger request' line only AFTER the guards, a failing call leaves NO log line (the same silence signature as the other AI entries here). (b) The enable gate is inverted and amplifies it: aiDispositionEnabled is computed as (exConfig.aiDispositionStatus == SUCCESS) and fed directly into setAiDispositionDisabled(), so a NULL exec config yields false yields ENABLED - 'no configuration' reads as 'ready to generate'. (c) The origin is getToolVisibilityConditions in individual-alert-details-handler.service.ts, where some tools hide via the canonical isFromDashboard() helper (which correctly lists all three screens: 'dashboard', 'dashboardAiPrioritized', 'dashboardEarlyDetection') while others RE-ENUMERATE screen names by hand and drop one. Diagnostic rule: if an action works from Alerts/Review but fails only from a dashboard widget, do NOT debug the backend service - check whether that tool is in the hidden set for the no-exec-config drilldown. Fix rule: gate on the PRECONDITION, not the screen name - 'Number(cfg.executedConfigId) > 0' covers the -1 sentinel, null and absent in one predicate, cannot over-hide a dashboard drilldown that does carry a real exec config, and does not rot when a fourth drilldown is added. Sanity check before choosing hide-vs-enable: on this screen Add Case, Report, Detailed View, Data Analysis, Alert Review and Alert Level Disposition are ALREADY hidden via fromDashboard, so hiding one more exec-config-scoped tool is the consistent behaviour - a tester's boilerplate 'Expected Result: system shall successfully <do X>' is not evidence that cross-alert X exists.

**Evidence (PVS-102980):** PVS-102980 on custom-formal. Route A dead all run: evidence pg -> 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out', and a 168h tail for 'AI-DISP|aiDisposition|triggerAiDisposition|Generate AI Proposed' returned '(no matching lines in window)' for both pvs and pvs-angular. Attachment 2026-08-04_12h20_57 shows the toast 'Your request has been failed. Please connect to Administrator' == pvsignal:grails-app/i18n/messages.properties:6320 restApi.error.serverError, at URL '/alerts/singleCaseAlert/details?callingScreen=dashboard&viewId=6921' (no configId) with breadcrumb 'Safety DB - Case Series ()' and 12285 rows mixing alerts TestDrug-SF and TestICR-5YEars. Code, all line-verified at HEAD: sentinel pvs-ng/src/app/alerts/services/individual-alert-details-handler.service.ts:248; backend echo pvsignal/grails-app/controllers/com/rxlogix/SingleCaseAlertRestController.groovy:386 with the null exConfig at :126, the blank name at :171 and the inverted flag computed at :301; inverted gate pvs-ng/src/app/shared/modules/alert-details/components/alert-details-tools/alert-details-tools.component.ts:565 (setAiDispositionDisabled) with the undefined-only guard and POST at :1013-1017; death branch pvsignal/grails-app/controllers/com/rxlogix/ai/AiDispositionCallbackController.groovy:62 (the !execConfigId guard -1 slips past) and :71-72 (ExecutedConfiguration.read -> recordAbsentResponse). Origin at individual-alert-details-handler.service.ts:371-373 versus the canonical isFromDashboard() helper at :355. Secondary symptom exonerated: SingleCaseAlertService.composeAlert:6090-6108 renders ai_disposition_json per row, so the all-empty column is a data condition, not a rendering defect. Fix verified fail-first by machine-extracting the predicate methods VERBATIM from the real source at HEAD and after the fix, bundling with the repo's esbuild against the real AlertDetailsTools constant and running 11 scenarios under node: HEAD '3 of 11 SCENARIOS FAIL' (exactly the -1 / null / absent drilldowns), fixed 'ALL 11 SCENARIOS PASS', 8 negative controls unchanged. The Karma suite could not run: the worktree's symlinked node_modules @rxlogix/ui-sdk predates the branch's bumped-sdk merge (missing @rxlogix/ui-sdk/pvoneai/* and IRowGroupingModel), confirmed pre-existing by the untouched alert-details-tools.component.spec.ts failing identically.

---

## 'No audit log entry for X' on the Case Series page -> check whether a SIBLING ticket's fix already covers it: PVS's AI trigger/result audit is one generic pair keyed off ExecutedConfiguration.isCaseSeries, and grep-by-ticket-key will miss it   <!-- learned:audit-gap-tickets-may-be-closed-by-a-sibling-generic-fix -->
_Learned from PVS-103458 · 2026-08-26 · confidence 0.78 · route B_

**Applies when:** Any ticket reporting a missing/incorrect audit-log entry for an AI-generated artefact (proposed disposition, narrative summary, confidence score, rationale) on the ICR grid or the Case Series page; any ticket where the same action exists in both an ICR and a case-series flavour; and before adding any new audit call to AiDispositionService. Also apply whenever triage says 'no commit mentions this ticket key' but the reported behaviour looks like it should already work, and whenever a screenshot shows both 'Generate Narrative Summary' and 'PVOne.AI Summary' in the same menu and you must decide which one the tester used.

For any 'audit log entry not generated for <AI action>' ticket on the ICR or Case Series page, do NOT start by writing a new audit call — first check whether the generic pair already exists, because the ICR and case-series variants of these tickets are the SAME code path and one commit closes both while naming only one ticket key. The whole AI disposition/narrative-summary audit is two private methods in AiDispositionService: logAiDispositionTriggerAudit (called from triggerAIDispositionAsync, the manual-trigger path) and logAiDispositionResultAudit (called from the three outcome branches of processAIDispositionCallback), and BOTH derive their wording from the single helper aiDispositionNotificationCopy(executedConfig.isCaseSeries) -> 'AI Narrative Summary' vs 'AI Proposed Disposition'. So the Case Series page's 'Generate Narrative Summary' is not a separate feature at all: pvs-ng relabels the SAME tool (type='generateAiProposedDisposition') when detailsConfig.isCaseSeries, and it posts to the same aiDispositionCallback/triggerAiDisposition endpoint. Four practical consequences. (a) `git log --all --grep=<TICKET>` is NOT sufficient triage for this class — it returns nothing while the fix sits in HEAD under the sibling's key; use `git log -L <lines>:<file>` on the suspected method instead, then `git merge-base --is-ancestor` to confirm it is really in your branch. (b) Identify WHICH summary action a screenshot shows by its notification text, not by the menu: only the AiDispositionService pipeline emits '<alert name> AI Narrative Summary generation completed'; the neighbouring 'PVOne.AI Summary' menu item is type='generateSummary' -> openCaseSummaryPanel(), a completely different pipeline (AiCaseSeriesCallbackController /aiCaseSeries/generate) that emits no notification and writes no audit row. (c) A generic isCaseSeries-parameterised fix is usually shipped with tests for the false branch ONLY, so the case-series variant is implemented-but-unproven; running that branch is the cheapest way to convert a suspicion into a verdict, and if it passes at HEAD no fail-first is possible and the honest verdict is already_fixed. (d) Before closing such a ticket, check the MODULE the entry is filed under, not just its existence: these entries use Constants.AuditLog.SINGLE_REVIEW ('Individual Case Review') even for a case series, whereas every other case-series audit row uses Constants.AuditLog.AGGREGATE_REVIEW + ': Case Series'. Both strings are in the audit.custom.module.names whitelist and the audit-log list's 'Entity' column renders moduleName, so a tester filtering that dropdown by 'Aggregate Review: Case Series' sees nothing and will re-report the bug as 'still not generated'. Related silent-failure trap on this path: SignalAuditLogService.createAuditLog calls auditTrail.save() with no failOnError and logAiDisposition*Audit wraps everything in try/catch, so a constraint violation produces no row, no exception and no user-visible signal — 'no audit row' can never be read as 'the code was not called'.

**Evidence (PVS-103458):** PVS-103458 on custom-formal (Route A dead all run: 3x 'evidence pg' -> 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out'; a 168h tail for 'AI-DISP|narrativeSummary|Manual trigger|AI-CS-CB' returned '(no matching lines in window)' for both pvs and pvs-angular; Atlassian MCP refused cloud id 38e28a84-0101-44a0-9e50-baa48e9e1597). `git log --all --grep=PVS-103458` = empty in both repos, but `git log -L 749,790:grails-app/services/com/rxlogix/ai/AiDispositionService.groovy` surfaced e4affdd6cf 'PVS-103462 Fix No audit log entry for AI Proposed Disposition' (19-Aug-2026), confirmed by `git merge-base --is-ancestor e4affdd6cf HEAD`; the ticket's attachments are dated 13-Aug-2026. All line-verified at HEAD: AiDispositionService.groovy:741-748 (aiDispositionNotificationCopy), :691 + :751-764 (trigger audit), :550/:566/:570 + :766-786 (result audit), :50 (isFeatureEnabled gates on pvsignal.ai.enabled AND pvsignal.ai.disposition.enabled); AiDispositionCallbackController.groovy:56-84 and :81 (the isCaseSeries message-key split from PVS-103018); pvs-ng alert-details-tools.component.ts:508, :570-576 (relabel), :1012-1021 (POST), :565 (setAiDispositionDisabled(aiDispositionEnabled)) with the backend computing that flag at SingleCaseAlertRestController.groovy:301; isCaseSeries propagation SingleCaseAlertService.groovy:3895 -> :3991. Module-name inconsistency: AiDispositionService.groovy:755-756/:775-776 use Constants.AuditLog.SINGLE_REVIEW ('Individual Case Review', Constants.groovy:273) vs SingleCaseAlertService.groovy:1834 using AGGREGATE_REVIEW + ': Case Series', both whitelisted at application.groovy:693. Silent-save trap at SignalAuditLogService.groovy:553-578 (bare auditTrail.save()). Proof of the (c) point: every pre-existing audit test in AiDispositionServiceSpec pinned getIsCaseSeries() >> false; two added tests at :877-928 driving isCaseSeries=true pass at HEAD in a 57/57 green run (tests="57" failures="0" errors="0"), so no fail-first was possible and the verdict was already_fixed.

---

## 'No tooltip / no hover behaviour on a grid header icon or renderer output' -> that markup is a template string handed to DataTables, so no Angular directive can ever run there; fix with a native attribute and take the copy from the i18n bundle   <!-- learned:grid-header-decoration-is-a-template-string-no-directives -->
_Learned from PVS-103457 · 2026-08-26 · confidence 0.88 · route B_

**Applies when:** Any pvs-ng ticket reporting a missing tooltip, popover, aria label or other hover/interactive behaviour on an alert-grid column HEADER or on a cell produced by a renderFunction; any ticket where a story specifies exact hover copy for a grid decoration; and proactively whenever adding to the `col.title = \`<span ...>\`` block or a render function in alert-details.component.ts, or adding a new headerIcon on the Grails side.

When a pvs-ng ticket says a tooltip, popover or other hover affordance is missing on a DataTables grid header or on renderer output, do NOT hunt for a broken ngbTooltip binding and do NOT assume the backend forgot to send the text. Anything assigned into col.title or returned from a render/createdCell function in alert-details.component.ts is a raw HTML STRING that DataTables injects into the <th>/<td>; Angular never compiles it, so a directive placed there is inert and a missing tooltip is almost always simply not implemented. Diagnose it in one grep: take the class name from the generated markup (e.g. 'col-header-icon') and grep the whole repo for it - if it appears exactly ONCE, in the template string itself, then there is no SCSS rule, no headerCallback and no setAttribute('title', ...) anywhere that could attach hover behaviour, and that single line IS the origin. Fix it with a native attribute emitted at the point of construction (the repo's own precedent for this is ellipsis-popover.component.ts, which does title="View All" in exactly the same situation). Two things keep such a fix reviewer-proof. (a) Get the copy from src/assets/i18n/en.json rather than writing a literal - the approved AI disclaimer already lives at key pvOneAi.disclaimer as 'AI-generated · Always verify with source data' (middot is U+00B7; verify the codepoint, an ASCII hyphen or bullet will fail a tester's exact-text check) - and escape it before interpolating into a double-quoted attribute, since the same builder also handles server-supplied strings. (b) Check the server-side half of the contract before deciding the layer: server-driven decorations arrive as a small map with no copy in it (SingleCaseAlertRestService stamps headerIcon: [iconClass, color] on the four AI_DISPOSITION_FIELDS, and AiTrendAnalysisRestController stamps the same map on its trend column), so the backend has nothing to fix - adding English UI copy there would also bypass pvs-ng's i18n. The frontend builder is the origin. Corollary: a symptom reported for only two columns is usually the whole class - the same builder serves every column with that decoration, and both the primary and secondary column sets, so fix and test all of them rather than the two the tester named.

**Evidence (PVS-103457):** PVS-103457 on custom-formal. Route A dead: evidence pg -> 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out', and a 24h tail for 'headerIcon|fetchFieldsSpecification|aiDispositionRationale' returned '(no matching lines in window)' for both pvs and pvs-angular - the silent signature of a client-side markup omission. Line-verified at HEAD: builder pvs-ng/src/app/shared/modules/alert-details/alert-details.component.ts:483-486, whose output string carries no title attribute; `grep -rn col-header-icon src/` returns that ONE line for the entire repo (no SCSS, no headerCallback, no setAttribute('title')). Server half with no copy field: pvsignal/grails-app/services/com/rxlogix/SingleCaseAlertRestService.groovy:847-849 (headerIcon on AI_DISPOSITION_FIELDS defined at :76) and grails-app/controllers/com/rxlogix/api/AiTrendAnalysisRestController.groovy:206. Failing path traced end to end: individual-case-details.component.html renders <alert-details>, individual-alert-details-handler.service.ts:68-71 calls singleCaseAlertRest/fetchFieldsSpecification. Approved copy already present at src/assets/i18n/en.json:178 pvOneAi.disclaimer, confirmed U+00B7 by hexdump and identical to the ticket's required string. Repo precedent for the native-attribute fix: src/app/shared/components/ellipsis-popover/ellipsis-popover.component.ts:31 title="View All". Fix verified fail-first by machine-extracting the headerIcon block VERBATIM from `git show HEAD:` and from the working tree and running both over the four AI columns: HEAD emits no tooltip on any of them, the fix emits title="AI-generated · Always verify with source data" on all four with icon/text/colour unchanged, plus 3 passing negative controls. tsc error count identical at 328 before and after; eslint clean on the changed component. Karma could not run: node_modules/@rxlogix/ui-sdk predates the branch's SDK bump (no pvoneai/, no IRowGroupingModel export), confirmed pre-existing by compiling the untouched spec at HEAD.

---

## 'Menu action enabled while the grid says <work> in progress' -> the gate and the cell text read the SAME status column in two files and disagree; and in pvs-ng a tab switch rebuilds toolsList, dropping any state derived from detailsConfig   <!-- learned:in-flight-state-missing-from-menu-gate-and-tab-switch-resets -->
_Learned from PVS-103033 · 2026-08-26 · confidence 0.88 · route B_

**Applies when:** A ticket says a menu/toolbar action is offered (not greyed) while the grid shows a progress placeholder such as 'Generation in progress', or asks for an action to be disabled 'throughout' a run; any ticket where an action's availability disagrees with what the same screen displays; any pvs-ng ticket where a tool's disabled state or label is correct on load but wrong after navigating between the ALERT DETAILS / ACTIVITIES / ARCHIVED ALERTS tabs. Apply proactively before narrowing any status predicate from `!=` to `==`, and before adding any detailsConfig-derived state to a tool in alert-details-tools.component.ts.

Two reusable lessons, both cheap to check first. (1) BACKEND: when a grid cell renders a progress/placeholder string AND a menu action is supposed to be gated by the same run, both are almost always derived from one status column in two different files — find the OTHER reader before theorising. On the AI-disposition line the pair is SingleCaseAlertService.composeAlert (`aiDispStatus in [PENDING, PROCESSING]` -> stamps 'Generation in progress' into every AI column) and SingleCaseAlertRestController.fetchAlertDetails (`aiDispositionEnabled`). Diff the two predicates: any status covered by one and not the other IS the bug, and it needs no environment to prove. Watch specifically for a predicate that was narrowed from a blacklist (`status != FAILED`) to a whitelist (`status == SUCCESS`) to fix one state — that silently flips every state in between, and `git log -L <line>,<line>:<file>` finds the commit and its stated intent in one command (here 5bfeef2a3c, 'Changed condition to enable GAID button incase of PARTIAL SUCCESS also', which re-opened PENDING/PROCESSING as collateral). Constants.AiDispositionStatus has FIVE values (pending, processing, failed, success, partialSuccess) — enumerate all five against the intended behaviour rather than patching the one the ticket names. (2) FRONTEND (pvs-ng alert grid): any per-tool state derived from detailsConfig is applied only in the `changes['detailsConfig']` branch of AlertDetailsToolsComponent.ngOnChanges (-> populateToolsData), but toolsList is ALSO re-emitted on every tab switch (AlertDetailsComponent.updateToolsForTab -> handler.getToolsConfig(tab) returns a fresh array), and the `changes['toolsList']` branch calls applyCallbacksAndTemplates(), which rebuilds toolsList from the static tools constant AND — when currentTab === 'alertDetails' — re-runs getPinnedTools() -> populatePinnedTools(), which rebuilds showMoreDropdownItems copying `disabled: tool.disabled || false`. So a disabled/label state set from detailsConfig is silently reset by an ALERT DETAILS -> ACTIVITIES -> ALERT DETAILS round trip, in BOTH the toolbar and the dropdown. On first load there is no bug (both inputs change in the same subscribe callback and the toolsList branch runs first), which is why this only reproduces if the tester navigates. Whenever you add state to a tool from detailsConfig, re-apply it after applyCallbacksAndTemplates() too. Third, smaller trap already half-recorded here: the wire field is named `aiDispositionEnabled` but pvs-ng feeds it straight into setAiDispositionDisabled() — it is the DISABLED state, so 'enabled = true' in the backend means 'greyed out' in the UI; read the consumer before editing the producer.

**Evidence (PVS-103033):** PVS-103033 on custom-formal. Route A dead: `evidence pg` -> 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out'; a 168h tail for 'AI-DISP|aiDispositionStatus|aiDispositionEnabled|triggerAiDisposition' returned '(no matching lines in window)' on both pvs and pvs-angular. Attachment image-20260805-065143.png shows configId=62373&viewId=5348037 with all four AI columns reading 'Generation in progress' and 'Generate AI Proposed Disposition' un-greyed in the dropdown while 'Clear Filters' in that same dropdown IS greyed. All line-verified at HEAD: the cell text at SingleCaseAlertService.groovy:6087-6090 (guard `aiDispStatus in [AiDispositionStatus.PENDING, AiDispositionStatus.PROCESSING]`, message key app.ai.disposition.generation.in.progress at messages.properties:4809); the disagreeing gate at SingleCaseAlertRestController.groovy:301 (`== Constants.AiDispositionStatus.SUCCESS`) shipped to the client at :386; the inverted consumer at pvs-ng alert-details-tools.component.ts:565 with the setter at :583-593; the enum's five values at Constants.groovy:186-192. Regression proven with `git log -L 301,301:...` -> 5bfeef2a3c (2026-06-29) changing `!= FAILED` to `== SUCCESS`, `git merge-base --is-ancestor 5bfeef2a3c HEAD` true. Tab-switch reset traced through alert-details.component.ts:1324-1326 (updateToolsForTab) -> alert-details-tools.component.ts:185-191 (ngOnChanges toolsList branch) -> :256 + :301-303 (applyCallbacksAndTemplates rebuilds toolsList and calls getPinnedTools when currentTab==='alertDetails') -> :415-438 (populatePinnedTools rebuilds showMoreDropdownItems with `disabled: tool.disabled || false`), versus :193-195 (populateToolsData runs only on a detailsConfig change). Fix verified fail-first: with only the controller predicate reverted to HEAD, SingleCaseAlertRestControllerSpec = 41 tests / 13 failed with exactly the 'pending' and 'processing' cases failing; with the fix, 41 / 11 (the 11 pre-existing, caused by the spec stubbing ExecutionStatus.findAllBy... while the controller calls countByConfigIdAndExecutionStatusAndType at :261). The frontend spec could not run — node_modules/@rxlogix/ui-sdk predates the branch's SDK bump (missing pvoneai/* modules, setRowGroupingModel, pvai-popover.scss), confirmed pre-existing by compiling the untouched spec at HEAD; tsc error count identical (497) before and after.

---

## 'Action succeeded but no audit entry' when an audit fix is already in HEAD -> the audit was added only to the external-callback branches; count notify sites vs audit sites, and check the dedup-cache short-circuit that concludes the run without ever calling the service   <!-- learned:audit-only-on-callback-branch-conclusions-notify-without-aud -->
_Learned from PVS-103003 · 2026-08-26 · confidence 0.70 · route B_

**Applies when:** A ticket reports a missing audit entry for an action that the user was told succeeded, especially on the AI disposition / narrative summary line; or triage finds a sibling-key commit that already added the audit and you are about to return already_fixed; or you are adding a new terminal status/notification to a service that also audits. Also apply proactively to any pipeline where an external service callback drives the 'done' bookkeeping and a local cache can short-circuit the call.

For any 'no audit log entry for <action>' ticket on an AI/external-service-backed flow, do NOT stop at 'the audit call exists in HEAD, therefore already_fixed'. These pipelines conclude a run in many places and only the happy callback path usually got the audit. The one-command diagnostic is a call-site count in the owning service: `grep -c 'notify<X>Result('` versus `grep -c 'log<X>ResultAudit('`. On AiDispositionService at release_7.5 that was 11 vs 3 — every conclusion notifies the user, only the three branches of processAIDispositionCallback audit. The eight unaudited ones are reachable from the ordinary UI click, and the single most likely one in practice is the DEDUP-CACHE SHORT-CIRCUIT: when splitCacheHitsAndMisses finds every case already cached under the same options fingerprint, the run sets SUCCESS, notifies 'generation completed' and returns without any S3 upload, AI call or callback — so a user is told the work completed while the callback-only audit never runs. A run concluding without the external service ever being called is the general trap; the others are lost-upload guards, task{} catch blocks and re-trigger failure branches. Fix it structurally, not per-branch: collapse status-update + user-notification + audit into ONE private conclude<X>Run(id, status, count) helper and route every terminal conclusion through it, so a future branch cannot notify without auditing; leave non-terminal status writes (PENDING/PROCESSING) as bare status updates. Two corollaries. When the audit needs a count that a short-circuit branch does not have, capture it before the branch (size of the input list before the cache split) or make the withTransaction closure return the applied count instead of a boolean, rather than auditing a fake 0. And the audit row itself is worth proving persistable before blaming the writer: the rxlogix audit-logging plugin's AuditTrail marks every field nullable:true in its constraints closure (readable by decompiling the jar with javap), and SignalAuditLogService.createAuditLog calls a bare auditTrail.save() inside a try/catch, so 'no row' can never be read as 'the code was not called'.

**Evidence (PVS-103003):** PVS-103003 on custom-formal (Route A dead all run: `evidence pg` -> 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out'; a 168h tail for 'AI-DISP|audit|AuditTrail|Manual trigger' -> '(no matching lines in window)' on both pvs and pvs-angular; Atlassian MCP refused cloud id 38e28a84-0101-44a0-9e50-baa48e9e1597). `git log --all --grep=PVS-103003` empty, but e4affdd6cf 'PVS-103462 Fix No audit log entry for AI Proposed Disposition' (19-Aug-2026) is an ancestor of HEAD (`git merge-base --is-ancestor` true) and its diff adds logAiDispositionResultAudit at only the three processAIDispositionCallback branches — while the attachments are dated 04-Aug-2026. Call-site count at HEAD in grails-app/services/com/rxlogix/ai/AiDispositionService.groovy: notifyAiDispositionResult at lines 87, 135, 250, 373, 381, 408, 549, 565, 569, 713, 720 versus logAiDispositionResultAudit at only 549, 565, 569. Cache short-circuit at :129-137 (splitCacheHitsAndMisses returns empty -> `if (fromDb) { SUCCESS + notify }` -> return, no S3, no AI call). Path verified end to end: pvs-ng alert-details-tools.component.ts:1013-1021 -> case-alert.service.ts:165 POST 'aiDisposition/trigger' -> UrlMappings.groovy:24 -> AiDispositionCallbackController.groovy:78 -> triggerAIDispositionAsync:691 -> uploadAIDispositionDataToS3. AuditTrail persistability confirmed by decompiling audit-logging-PVR_PVS_7.0-M42-plain.jar (AuditTrail$__clinit__closure7: every entry is `nullable: true`), with 'Individual Case Review' whitelisted at application.groovy:706 and the bare save() at SignalAuditLogService.groovy:568. Fix verified fail-first: with only the production file reverted to HEAD, AiDispositionServiceSpec = tests 61 / failures 3, the three being exactly the new positive tests; 61/61 with the fix; the 4th new test (no double-audit on an already-concluded run, 3 iterations) passes both ways as a negative control; AiDispositionCallbackControllerSpec 11/11, AiDispositionResultCacheServiceSpec 14/14, PvsAIIntegrationServiceSpec 13/13, UserAiCostingSpec 5/5 green; AiCaseSeriesCallbackControllerSpec 22/34 failures confirmed identical at HEAD by stash-and-rerun.

---

## 'Incorrect/unexpected entries under a General section on the audit log details page' -> 'General' is the audit-logging plugin's fallback bucket for any audited property missing from auditLogConfig.json, and these tickets arrive as per-alert-type siblings whose earlier fix pins a wrong assertion on the other type   <!-- learned:audit-log-general-section-is-the-plugin-unsectioned-fallback -->
_Learned from PVS-102995 · 2026-08-26 · confidence 0.86 · route B_

**Applies when:** Any ticket about wrong/missing/oddly-labelled entries on the audit log details page (auditLogEvent/show/<id>), any mention of a 'General' section or camelCase-looking audit labels, any 'audit shows fields not applicable to this alert type', and any 'worked fine in 713/7.1.3' audit regression. Also apply proactively whenever adding a property to Configuration/BaseConfiguration or any audited domain (register it in auditLogConfig.json in the same change, especially if it is a `boolean x = false`), and whenever editing getCustomIgnoreProperties() - check every alert-type branch, not just the one named in your ticket.

When a PVS ticket reports wrong, unexpected or machine-named entries on the auditLogEvent/show page - especially under a section called 'General', or with labels that read like humanised camelCase ('Generate Ai Proposed Disposition', 'Pvr Template Id', 'Three D Mining Runs') - do NOT hunt for a rendering bug and do NOT look for a GSP in pvsignal. There is no auditLogEvent view in either repo: the controller and show.gsp live in the audit-logging plugin jar (org.grails.plugins:audit-logging), and grails/plugins/orm/view/SectionChangeRule emits the LITERAL section name 'General' for every audited property that matches no entry in RULE_SECTION_PROPERTY, falling back to naturalName humanisation when RULE_CHANGE_PROPERTY has no label. The lowercase 'Ai' instead of 'AI' is the diagnostic tell that the naturalName fallback ran. Both rule tables live in pvsignal at grails-app/conf/auditLogConfig.json, keyed by entity ('configuration', 'executedConfiguration', ...), so the fix is always in pvsignal even though the symptom is produced by plugin code. There are exactly two correct remedies and choosing between them per-property is the whole job: if the property has NO control on that screen, stop auditing it via the domain's getCustomIgnoreProperties() (consumed by AuditLogListener at WRITE time - so the fix only affects newly created records and historical audit rows are intentionally left alone, which is correct for an audit trail and must be called out in the retest steps); if it IS user-visible, keep auditing it and instead give it a RULE_CHANGE_PROPERTY label plus a RULE_SECTION_PROPERTY entry. Never blanket-drop every row a tester highlighted - under-auditing a genuine config field is a 21 CFR Part 11 regression that is worse than the cosmetic bug. Decide per property by grepping the actual screen's GSP, and treat three specific states as NOT exposed even though a control is textually present: a checkbox commented out with %{-- --}%, one inside a `class="...hide"` div that no JS un-hides, and an internal FK like pvrTemplateId that is only copied between domains. Two force multipliers. FIRST, a property declared `boolean x = false` on the domain is non-null on every create, so it is audited on EVERY record and the bug reproduces 100% of the time - that is why these tickets say 'worked fine in 7.1.3' (the property simply did not exist then), and it also means the tester's screenshot enumerates the complete offending set, which you can reproduce offline by computing domain properties minus getCustomIgnoreProperties() minus RULE_SECTION_PROPERTY. SECOND and most valuable: these tickets are raised PER ALERT TYPE against one shared method, so before investigating run `git log --all --grep=` for the sibling keys and `git log -L <lines>:<file>` on getCustomIgnoreProperties. The earlier sibling typically fixed only its own branch (`if (this.type == SINGLE_CASE_ALERT)`) AND shipped a no-regression spec asserting the OTHER alert types keep auditing those properties - an assertion written without evidence about those screens, which your ticket is the evidence against. Expect to rewrite that test, not just add one, and say so explicitly in the PR.

**Evidence (PVS-102995):** PVS-102995 on custom-formal (Route A dead all run: `evidence pg` -> 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out'; a 168h tail for 'auditLogEvent|AuditLogConfigUtil|getCustomIgnoreProperties' returned '(no matching lines in window)' on both pvs and pvs-angular - the silent signature of a render-time bucketing defect). Attachment image-20260804-100821.png shows /signal/auditLogEvent/show/5518549, Entity 'Aggregate Alert Configuration', with a General section holding exactly five rows; image-20260804-103731.png from the 7.1.3 env (pvs-custom-fdr) shows the same page ending at 'Alert/Configuration Schedule' with no General section. Mechanism confirmed by decompiling audit-logging-PVR_PVS_7.0-M42-plain.jar: grails/plugins/orm/view/SectionChangeRule$_apply_closure3 contains the literals 'General' and 'generalOrder' (javap -c: `ldc #112 // String General`), and AuditLogListener is the getCustomIgnoreProperties consumer; `grep -ra General` over the whole extracted jar and over grails-app/src otherwise returns nothing audit-related, proving the string is not PVS-authored. All line-verified at HEAD: origin Configuration.groovy:554 (AGGREGATE_CASE_ALERT branch) vs the ICR-only :571; defaults BaseConfiguration.groovy:56,57,119,121; ICR-only checkbox singleCaseAlert/includes/_alertCriteria.gsp:333; commented-out '3D Mining Runs disabled from GSP' at aggregateCaseAlert/includes/_alertCriteria.gsp:576-586; `class="checkbox checkbox-primary hide"` at :588 with no JS reference anywhere; pvrTemplateId copied under 'Misc flags' at AggregateCaseAlertController.groovy:1470; aiTrendAnalysis genuinely bound at AggregateCaseAlertController.groovy:1871-1876 and rendered unconditionally at aggregateCaseAlert/view.gsp:256 (hence kept, not dropped). Sibling-ticket trap confirmed concretely: `git log --all --grep=PVS-102995` was EMPTY in both repos, but commit 5d384d2cc2 'PVS-103001: Fix incorrect entries in audit log details for ICR alert configuration' is an ancestor of HEAD and shipped ConfigurationSpec asserting `!ignoreList.contains(...)` for AGGREGATE_CASE_ALERT - the exact assertion this ticket disproves and which had to be rewritten. Fix verified fail-first: with only the two production files reverted to HEAD, ConfigurationSpec = '6 tests completed, 2 failed' and the General-section test printed [generateAiProposedDisposition, pvrTemplateId, threeDMiningRuns, aiTrendAnalysis, enableDistributionData] - matching the screenshot row for row; 6/6 green with the fix. AuditLogConfigUtilSpec 6/6 and AuditLogConfigUtilDateSpec 4/4 fail identically at HEAD (GroovyCastException in setup()), confirmed pre-existing by stash-and-rerun.

---

## 'Wrong notification for partial failure of X' -> the terminal status is mapped straight off the external service's job status, so the partial branch is structurally unreachable; and an 'external reported failure' guard silently discards the result file that carries the partial results   <!-- learned:terminal-status-from-external-job-status-not-persisted-cover -->
_Learned from PVS-102985 · 2026-08-26 · confidence 0.78 · route B_

**Applies when:** Any ticket reporting a wrong notification, status or audit outcome for a PARTIAL success/failure of an asynchronous, externally-driven run (AI disposition, narrative summary, AI trend, export, PVR, Spotfire), especially where a screenshot shows some data present but the notification claims total failure. Also apply proactively before adding a terminal branch to a callback handler, whenever a status enum gains a value, and whenever you see the shape `if (reported == FAILED) { valid = false }` followed by `} else if (valid) {` around a result read.

When a ticket says the notification/status for a PARTIAL failure is wrong, do NOT start by looking at the message text or i18n — grep messages.properties first and you will usually find all three approved strings (completed / partialSuccess / failed) already present and correctly wired. The bug is branch selection, and in these PVS AI/external-service pipelines it has one shape: the terminal status is derived solely from the status the external job reported, never reconciled against what was actually persisted. Two compounding traps. (a) The partial branch is written as a fall-through `else` (if reported == SUCCESS -> SUCCESS else -> PARTIAL_SUCCESS) guarded by an earlier `if (reported == FAILED) { valid = false; ... }`. A job that fails after completing part of the work reports FAILED, so it is caught by the first guard and PARTIAL_SUCCESS becomes unreachable for the exact case it was written for — every partial failure is recorded and notified as a complete one. Whenever you see a status-triple like this, enumerate ALL the enum's values (Constants.AiDispositionStatus has five: pending/processing/failed/success/partialSuccess) against the intended notification, and check specifically which values can actually reach each branch. (b) That same 'external reported failure' guard is usually also what suppresses reading the result file (`} else if (validCallback) {` around the S3 read), so the per-case results a partially-completed job DID hand back are thrown away — a silent data-loss bug riding along with the notification bug, and the reason the fix needs both halves. Diagnostic that needs no environment: the screenshot showing populated data alongside a 'failed' notification is not contradictory — verify it against the renderer (SingleCaseAlertService.composeAlert masks the AI columns only for PENDING/PROCESSING, so a 'failed' exec config still renders whatever rows already hold), which confirms the state is reachable and tells you the notification, not the data, is wrong. Fix rule: resolve the terminal status from persisted coverage (count of the exec config's rows carrying a non-blank result vs total) rather than from the reported status — FAILED only at zero coverage, SUCCESS only on reported-success AND full coverage, PARTIAL in between. This is robust to not knowing WHICH mechanism produced the partial state (results in the discarded file, rows applied earlier from the dedup cache, or an earlier batch's callback having already saved some), which matters because with Route A down you often cannot tell them apart. Always make the coverage lookup fall back to the previously-reported status on error, or a failed count silently recreates the blanket-FAILED bug. Corollary to the existing notify-site-count entry: counting notifyXResult call sites (11 here) versus the single place that decides the status is what tells you whether a fix is structural or per-branch.

**Evidence (PVS-102985):** PVS-102985 on custom-formal. Route A dead all run: `evidence pg` -> 'RuntimeError: secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out'; a 168h tail for 'AI-DISP|aiDisposition|PARTIAL|partialSuccess|generation failed' -> '(no matching lines in window)' on both pvs and pvs-angular (attachments dated 04-Aug-2026, outside retention). Attachment image-20260804-082040.png: notification '"TestICR-5YEars" AI Proposed Disposition generation failed.' at /alerts/singleCaseAlert/details?callingScreen=review&configId=60493&viewId=5416804 with the AI View showing 'Showing 1 to 50 of 103 entries (filtered from 1256 total entries)' and real Proposed Disposition + Rationale values; image-20260804-081615.png is the story row requiring '<Alert Name> AI Proposed Disposition generation completed with partial failures.' All line-verified at HEAD in pvsignal/grails-app/services/com/rxlogix/ai/AiDispositionService.groovy: the FAILED guard at :528-531, the suppressed S3 read at :537 (`} else if (validCallback){`), the unconditional FAILED triple at :547-552, and the unreachable partial branch at :563-571; message-key selection at :800-810 with all three approved strings present at grails-app/i18n/messages.properties:4803-4805 (so no copy/i18n cause); per-case 'has a real disposition' test at :618 (`result.confidenceScore > 0`); the blank-write-for-undispositioned-cases at :626-633 that makes a non-blank aiProposedDisposition the right coverage test; dedup-cache apply path at :130-139 and :180-208; renderer cross-check at grails-app/services/com/rxlogix/SingleCaseAlertService.groovy:6087 (masks AI columns only for PENDING/PROCESSING). 11 notifyAiDispositionResult call sites (lines 87,135,250,373,381,408,549,565,569,713,720) versus one status decision. Fix verified fail-first: with only the production file reverted to HEAD, AiDispositionServiceSpec = '61 tests completed, 3 failed' — exactly the three tests encoding the defect, including the 103-of-1256 case — and 61/61 green with the fix, 3 negative controls passing both ways; AiDispositionCallbackControllerSpec 11/11 and AiDispositionResultCacheServiceSpec 14/14 green.

---

## 'No audit log entry' on a PVS screen -> check the module-name spelling against audit.custom.module.names, but know the whitelist gates only the Entity DROPDOWN: buildCriteria never filters a Select-All search, so a rename alone cannot explain a missing row   <!-- learned:audit-module-name-whitelist-gates-the-entity-dropdown-not-th -->
_Learned from PVS-103085 · 2026-08-26 · confidence 0.72 · route B_

**Applies when:** Any ticket reporting a missing, unfindable or misclassified audit log entry, especially on an Adhoc/on-demand screen or where a scheduled sibling of the same feature works; before concluding that renaming an audit module name fixes a missing row; whenever a tester's audit-log screenshot needs interpreting (check which filters were set); before adding any inline module-name literal to a signalAuditLogService call; and whenever a pvs-ng alert grid cell fails to refresh in place after a save that returned HTTP 200.

For any 'audit log entry is not being created' ticket, the first check is cheap and usually decisive: grep the writer's module-name argument and compare it, character for character, against the audit.custom.module.names list in grails-app/conf/application.groovy (~line 682). PVS writers stamp this as an inline STRING LITERAL, so drift is invisible to the compiler - CommonTagService had 'AdHoc Individual Case Review: Categories' (capital H) against a registered 'Adhoc Individual Case Review: Categories', orphaning one screen's whole audit trail. Two force multipliers when you find one. (a) Features with both a SINGLE-alert and a BULK writer often disagree: the bulk writer (CommonTagService.saveCommonCategories) already used Constants.AuditLog.ADHOC_SINGLE_REVIEW + CATEGORY while the single-alert writer 60 lines up used a literal - so the correct string is usually already in the same file, and the sibling writer is your oracle. (b) Enumerate ALL flavours of the writer at once (scheduled / archived / adhoc ICR / adhoc aggregate / literature / EDA); the broken one is the outlier, and finding the outlier IS the localisation. BUT do not stop there and do not claim the rename fixes a missing row. Decompiling audit-logging-PVR_PVS_7.0-M42-plain.jar settles what the whitelist actually does: AuditLogEventController.list reads Holders.config 'audit.custom.module.names' into the model key entityNames - the Entity DROPDOWN - while the query, AuditTrail.buildCriteria, is 'FROM AuditTrail WHERE sectionChildModule = false' plus optional clauses of which only ' AND moduleName = :moduleName' touches the module, added ONLY when the dropdown is set. So an unregistered module name makes an entry unselectable and unclassified, NOT invisible: a tester searching with Entity='Select All' and only an Entity Value would still see the row. Read the tester's screenshot for which filters were set before concluding the rename is the fix - if they used Select All and saw nothing, the row is genuinely absent and something else is wrong. Two corollaries for that case: AuditTrail's constraints closure marks every field nullable and sectionChildModule is initialised in the constructor, so neither validation nor that flag can hide a row; and SignalAuditLogService's bare auditTrail.save() (no failOnError, no log) means 'no row' can never be read as 'the writer was not called' - fix that first so the next occurrence is falsifiable. Separately, on the row-data half: CommonTagRestController's rowDataAlertType map and AlertService.resolveInlineUpdateType deliberately EXCLUDE the on-demand types (PVS-98748), so every adhoc grid silently gets no updatedRowData and its cell never patches after a successful save; when adding them, resolve the domain from params.type and NOT from params.appType (an adhoc alert can carry a scheduled-looking appType, and since on-demand alerts live in their own domains an id collision patches the cell from an unrelated alert), and split the tag discriminators the way the adhoc list builders do - alert-specific on the '... on Demand' type, global on the SCHEDULED type.

**Evidence (PVS-103085):** PVS-103085 on custom-formal. Route A dead all run: 3x 'evidence pg' -> 'secret fetch failed: ssh: connect to host 10.105.1.185 port 22: Connection timed out'; a 168h tail for 'saveAlertCategories|CommonTag|Qualitative on demand|saveQualOnDemand' -> '(no matching lines in window)' on both pvs and pvs-angular. Line-verified at HEAD: the outlier literal at CommonTagService.groovy:184 vs the registered 'Adhoc Individual Case Review: Categories' at application.groovy:690 (siblings registered at :686 adhoc aggregate, :698 archived ICR, :708 scheduled ICR), the correct sibling usage at CommonTagService.groovy:1247, Constants.AuditLog.ADHOC_SINGLE_REVIEW='Adhoc Individual Case Review' at Constants.groovy:269 and CATEGORY=': Categories' at :282. Plugin mechanics from javap on audit-logging-PVR_PVS_7.0-M42-plain.jar: AuditTrail.buildCriteria string constants are exactly 'FROM AuditTrail WHERE sectionChildModule = false', ' AND (LOWER(username) LIKE :username OR LOWER(fullName) LIKE :username)', ' AND category = :category', ' AND LOWER(entityValue) LIKE :entityValue', ' AND moduleName = :moduleName', ' AND dateCreated >= :fromDate', ' AND dateCreated < :toDate'; AuditLogEventController.list loads 'audit.custom.module.names' at bytecode offset 154 and exposes model key 'entityNames'; AuditTrail$__clinit__closure7 lists every property with only 'nullable'; the default constructor putfields sectionChildModule. Row-data half line-verified: CommonTagRestController.groovy:163-165 (map covering only QUANTITATIVE/QUALITATIVE), categories-modal.component.ts:250 (updatedRowData ?? []), alert-tags.component.ts:66, alert-details.component.ts:1019-1020 (early return on empty), and the discriminator pair to mirror at SingleOnDemandAlertService.groovy:218-219 (getAllAlertSpecificTags on SINGLE_CASE_ALERT_DEMAND, getAllGlobalTags on SINGLE_CASE_ALERT) and AggregateOnDemandAlertService.groovy:654-655; PvsGlobalTagService.groovy:508 shows the third callingScreen param is declared but never used, so omitting it is safe. Attachment image-20260806-054749.png is what forced the 'whitelist gates the dropdown only' finding: the tester's filters were Category=Select All, Entity=Select All, Entity Value='Test_ADH New'. Fix verified fail-first: with only the five production files reverted to HEAD, '60 tests completed, 4 failed' - exactly the 4 new positive tests - and 57/57 + 3/3 green with the fix, 2 negative controls passing both ways; AlertServiceSpec 473/79 and CommonTagServiceEdaSpec 14/14 confirmed identical at HEAD by revert-and-rerun.

---

## 'Saved successfully' but nothing saved AND no audit row -> a dispatch-on-params.type if/else with no else, returning 200 with an empty result; date the flip from audit_log rather than trusting git dates   <!-- learned:silent-200-on-unrouted-discriminator-is-the-no-save-no-audit -->
_Learned from PVS-103085 · 2026-08-26 · confidence 0.82 · route A_

**Applies when:** Any ticket pairing a success message with a value that did not save and/or a missing audit entry; any 'audit log entry is not being created' ticket on a screen that has a working sibling (scheduled vs adhoc, single vs bulk); before concluding that an audit module-name rename fixes a missing row; before adding one more branch to a params.type/appType/domain dispatch chain in a REST controller; and whenever a pvs-ng feature is wired to a new ALERT_DETAILS_APIS_PREFIX - check the prefix exists in every map that consumes it on both sides.

When a PVS ticket reports a success toast alongside BOTH 'the value did not appear' AND 'no audit log entry', do not start from the audit writer - the writer is almost never the bug. That triple has one signature: a REST action that dispatches on a client-supplied discriminator (params.type, appType, domain) through an if/else chain with no terminal else, leaves its result map empty and still renders RestApiResponse.successResponseWithData at 200. Nothing is persisted, the audit writer downstream is never reached, and the caller is told it worked. Confirm the 200 from the CALLER before theorising: pvs-ng modals typically do updateX(payload).pipe(catchError(() => EMPTY)).subscribe(r => showSuccess(...)), so a toast proves 2xx and rules a 500 out - which is what makes 'no audit row' mean 'the writer was never called' rather than 'the writer failed'. The canonical instance is CommonTagRestController.saveAlertCategories, whose chain covered only Qualitative/Quantitative until 'Qualitative on demand' was added (93194be427); a matching gap is live today because pvs-ng data-mining-result.module.ts provides prefix 'dataMiningResultRest/', which categories.service.ts categoriesDomainsMap does not map, so getCategoriesDomain() returns null and that screen silently no-ops. Diagnostic that needs no environment: list every ALERT_DETAILS_APIS_PREFIX useValue across pvs-ng modules and diff that set against both the frontend map and the backend's branch chain - any prefix in neither is a live instance. Fix it structurally with an explicit else that logs and returns 400 (reuse RestApiResponse.invalidParametersResponse's default message so no new user-facing text is invented), not by adding one more branch. Second, decisive lesson for any audit-log ticket where the environment DB is reachable: audit_log is a precise event timeline, so query it to DATE the behaviour, do not reason from git dates alone. Two queries settle these tickets - the same user's rows in the incident window (a working sibling flow minutes away proves the writer, the session and the environment are fine and isolates the broken flow) and the earliest-ever row for the module name (if the first one in the entire database postdates the ticket, the ticket was fixed and retested; audit_child_log.new_value even shows WHICH values, e.g. a typed non-dropdown category name). A merged-to-release date does NOT prove what the environment was running: databasechangelog only records deploys that carry new changesets, so a redeploy is invisible there - the audit timeline is the better clock. Third, a smaller but durable trap confirmed here: audit module names are inline string literals, invisible to the compiler, and the whitelist in audit.custom.module.names gates only the Entity DROPDOWN (AuditTrail.buildCriteria adds 'AND moduleName = :moduleName' only when that dropdown is set), so drift makes an entry unclassified and unselectable, never invisible - a tester searching Entity='Select All' still sees it. So a module-name rename can NEVER be the explanation for a genuinely missing row; if the row is absent under Select All, keep digging for a path that never called the writer.

**Evidence (PVS-103085):** PVS-103085 on custom-formal, Route A live (Postgres reachable; SSH log tail over 720h for 'json content received is' returned '(no matching lines in window)' on both pvs and pvs-angular, and Oracle 'pva' failed with [SSL: CERTIFICATE_VERIFY_FAILED] self-signed certificate). Failure state confirmed: pvs_web_app.audit_log has exactly 3 rows for entity_value ILIKE '%Test_ADH New%' (5821447 Individual Case Alert Configuration, 5821511 ...: Execution, 5821527 Individual Case Review: Data Analysis), matching attachment image-20260806-054749.png row for row, whose filters were Category='Select All', Entity='Select All', Entity Value='Test_ADH New'. Working sibling in the same session isolates the flow: ids 5824949 (INSERT, 05:34:34) and 5825009 (UPDATE, 05:35:07), module 'Individual Case Review: Categories', entity SingleCaseAlert, same user Sumit.Sharma1@rxlogix.com, ten minutes before the failing adhoc save. Behaviour dated from the timeline: earliest-ever row under lower(module_name)='adhoc individual case review: categories' is id 5964277 at 2026-08-10 07:43:38, entity SingleOnDemandAlert, 84 s after that user's LOGIN_SUCCESS id 5964257 at 07:42:14, with id 5964279 at 07:44:13 carrying audit_child_log new_value '[Additional Drug Information, Test 7]' - a typed, non-dropdown category. Deploy clock caveat verified: pvs_web_app.databasechangelog's newest row is 2026-08-04 14:34 while the fixing commit 93194be427 (2026-07-10, 'Fix Save Categories api for ICR adhoc') reached release_7.5 on 2026-07-23 via PR #20000 (found with a first-parent scan plus git merge-base --is-ancestor), so the changelog could not date the flip and audit_log could. Line-verified at HEAD: the dispatch chain and its missing else at CommonTagRestController.groovy:145-160 with the unconditional successResponseWithData at :172 and render 200 at :180; the toast-only-on-2xx caller at pvs-ng categories-modal.component.ts:238-252; the unmapped prefix at data-mining-result.module.ts:36 ('dataMiningResultRest/') against categoriesDomainsMap at categories.service.ts:16-21; the drifted literal at CommonTagService.groovy:184 versus the registered 'Adhoc Individual Case Review: Categories' at application.groovy:690 and the correct sibling usage at CommonTagService.groovy:1247 (Constants.AuditLog.ADHOC_SINGLE_REVIEW at Constants.groovy:269 + CATEGORY at :282). Drift proven from data, not inference: audit_log holds 4 rows under 'AdHoc ...' and 4 under 'Adhoc ...'. Fix verified fail-first: with only the two production files reverted to HEAD, '11 tests completed, 5 failed' - the four unroutable-type cases all returning 200 and the module-name expectation failing 'Too few invocations' - and 11/11 with the fix, 6 negative controls stable both ways. CommonTagControllerSpec 12/12; CommonTagServiceEdaSpec 14/14 failures confirmed pre-existing by reverting the service file and re-running.

---

## 'Menu action errors only when reached from a dashboard/inbox widget' -> the tool-visibility predicate hand-rolled its own calling-screen list instead of reusing isFromDashboard(), dropping the base 'dashboard'; and -1 is the truthy 'no single exec config' sentinel that defeats !id guards in BOTH TS and Groovy   <!-- learned:tool-visibility-predicate-rehand-rolls-isfromdashboard-and-d -->
_Learned from PVS-102980 · 2026-08-26 · confidence 0.92 · route A_

**Applies when:** Any ticket where an action fails, errors with a generic 'Your request has been failed. Please connect to Administrator' toast, or is offered when it should not be, specifically on a screen reached from a Dashboard / My Inbox / widget drill-down while the same action works from Alerts > <alert> > details; any ticket whose attachment URL shows callingScreen=dashboard (or dashboardAiPrioritized / dashboardEarlyDetection) with NO configId parameter; before adding a branch to any *-alert-details-handler.service.ts tool-visibility map; before trusting a named private predicate like isXHidden() to have considered every calling screen; and whenever a payload field can legitimately be -1.

When a pvs-ng menu/toolbar action works from the alert's own details screen but errors when the SAME screen is reached from a Dashboard/My-Inbox widget drill-down, do not start at the backend endpoint. Go straight to the tool-visibility map in the relevant *-alert-details-handler.service.ts and diff each entry against the isFromDashboard() helper defined a few lines above it. That helper enumerates THREE calling screens ('dashboard', 'dashboardAiPrioritized', 'dashboardEarlyDetection') and every correct sibling predicate leads with the destructured `fromDashboard` variable. Any entry that instead re-compares `this.callingScreen === '...'` inline is a hand-rolled duplicate, and the case it forgot IS the bug — one grep, no environment needed: `grep -n "this.callingScreen ===" ` inside getToolVisibilityConditions should return ZERO hits. Two force multipliers. (a) These gaps are born in feature commits that touch both the helper and the inline copy in ONE hunk: `git log -L <lines>:<file>` finds it and the diff itself proves intent-vs-omission (here 42283361 extended fromDashboard to all three screens while adding an inline copy of only two), and a later Codacy complexity refactor typically extracts the flawed expression verbatim into a named private method, preserving the gap and making it look deliberate. So a named, commented predicate is NOT evidence the screen list was considered. (b) THE SENTINEL: alert-details-handler-service.model.ts computes `exConfigId = +queryParams['configId'] || -1`, so -1 is the codebase-wide marker for 'dashboard drill-down, no single ExecutedConfiguration'. It is TRUTHY in both TypeScript and Groovy, so it defeats `if (!id)` on both sides of the wire, and the Grails controller for the details payload deliberately TOLERATES it (`if (callingScreen != DASHBOARD && executedConfigId == -1)`) and echoes it back in dataMap — so the frontend receives detailsConfig.executedConfigId = -1 and a guard testing `=== undefined` sails through. Any action keyed to one ExecutedConfiguration must be gated on a POSITIVE id (`id <= 0`), never on presence, at both caller and endpoint. Third, a diagnostic worth internalising: absence of a log line proves nothing here, because these validation branches render RestApiResponse.invalidParametersResponse / recordAbsentResponse with NO log statement at all — a 720h tail is silent for a Critical, reproducible bug. Add the log.warn as part of the fix so the next occurrence is falsifiable. Fourth, cross-check before blaming the disabled state: `aiDispositionEnabled` from the backend is fed straight into setAiDispositionDisabled(), so it is really the DISABLED flag ('already generated, do not re-run'). A null exConfig therefore yields false, which the UI reads as 'not greyed' — the disabled gate can never rescue a visibility bug, which is why the fix must land in the hidden predicate.

**Evidence (PVS-102980):** PVS-102980 on custom-formal, Route A live ('available': true; postgres, ssh, oracle_sources) but deliberately inconclusive on logs: a 720h tail for 'AI-DISP|triggerAiDisposition|aiDisposition' returned '(no matching lines in window)' on both pvs and pvs-angular — explained by AiDispositionCallbackController.groovy:62 and :72 both rendering without any log statement at HEAD. Postgres has NO executed_configuration table (only master_executed_configuration with just id+name), confirming ExecutedConfiguration is Oracle-side. Attachment 2026-08-04_12h20_57 shows URL /alerts/singleCaseAlert/details?callingScreen=dashboard&viewId=6921 (no configId), 'Generate AI Proposed Disposition' un-greyed while 'Clear Filters' in the same dropdown IS greyed, and the toast matching messages.properties:6320 verbatim. All line-verified at HEAD: origin pvs-ng individual-alert-details-handler.service.ts:371 (inline two-screen list) versus the three-screen helper at :355 and the five sibling predicates at :359-369 that all lead with fromDashboard; sentinel mint at alert-details-handler-service.model.ts:544; backend tolerance at SingleCaseAlertRestController.groovy:98, null-exConfig aiDispositionEnabled=false at :301, sentinel echo at :302; inverted consumer at alert-details-tools.component.ts:565 with the setter at :583-593; weak `=== undefined` guard at :1014; truthy -1 slipping `if (!execConfigId)` at AiDispositionCallbackController.groovy:62 into read() at :71 and the error render at :72. Regression proven with `git log -L 371,373` -> 42283361 (2026-07-02) whose single hunk extends fromDashboard to all three screens AND adds the inline two-screen copy, then 0297579c (PVS-101659, Codacy complexity) extracting it verbatim; 0987d569 shows the condition originally had no dashboard guard. Fixed by giving isAiProposedDispositionHidden a fromDashboard parameter. Verified by EXECUTION both ways: the real extracted frontend source (esbuild type-strip, real AlertDetailsTools constant) gives 7/7 PASS with the fix and exactly 1 FAIL at HEAD ('dashboard' -> visible), with 'review' true both ways; AiDispositionCallbackControllerSpec 14/14 green with the fix and '14 tests completed, 2 failed' (-1 and -9999) with only the controller reverted, the 0 case passing both ways as a negative control. The frontend spec could not run: node_modules/@rxlogix/ui-sdk predates the branch's SDK bump (missing IRowGroupingModel, setRowGroupingModel, pvoneai/styles/pvai-popover.scss), confirmed pre-existing by an identical 28-error count with the fix and at HEAD — the third ticket blocked by this same stale SDK after PVS-103033 and PVS-102995.

---

## 'Search returns No matching records found on one grid mode but works on the other' -> the server-side branch's LIKE wildcard escaping maps '_' to more than one literal char; the client-side mode never reaches SQL, so the mode split IS the localisation   <!-- learned:serverside-search-finds-nothing-check-the-like-escape-mappin -->
_Learned from PVS-104089 · 2026-08-30 · confidence 0.95 · route A_

**Applies when:** Any ticket where a grid/modal search returns 'No matching records found' for a term that demonstrably exists, especially when the reporter notes the other scope/toggle works; any search bug whose failing term contains '_' or '%'; before concluding a search bug is a frontend or data problem; and proactively whenever touching a service that interpolates a LIKE pattern with an escape character, or adding a server-side search branch alongside an existing client-side one.

When a PVS grid search finds nothing under one toggle (All Alerts / all history / server-side) but works under another (Current Alert / client-side), do NOT hunt the Angular component or the endpoint wiring - both modes call the same component, and the difference is that only ONE of them reaches SQL. In pvs-ng the tell is a single config flag computed from the scope: comment-table.config.ts sets serverSide = (scope == All) and only the server-side ajax fn forwards dt.search.value; the client-side mode filters in DataTables with a plain substring and is therefore ALWAYS correct. So the working mode is not evidence the data is fine - it is evidence the bug is below the wire, and the failing term's characters tell you where. If the term contains '_' or '%', go straight to the backend's LIKE-escape block. PVS re-implements this idiom per service (AlertCommentService, ConfigurationService, EmergingIssueService, ProductAssignmentService, SignalMemoReportService, BatchRestService, ProductGroupStatusService) with no shared helper, so the mappings have drifted. The correct mapping is one-to-one: '_' -> '!_', '%' -> '!%', with escape '!'. Two failure modes to check by eye. (a) A mapping that produces MORE than the escaped char, e.g. '_' -> '!_%', silently appends a wildcard. (b) Chaining the two replacements unconditionally (.replace('_','!_%').replace('%','!%%')) makes the second one re-escape the '%' the first just introduced, turning it into a LITERAL percent - so the pattern now demands a '%' that real data never has and matches ZERO rows. That is why the canonical sites use if/else-if on '_' vs '%', not a chain. Also double the escape char FIRST ('!' -> '!!') or a term containing '!' consumes the next character. Diagnostics that need no environment: grep the escape block and read the mapping literally - a replacement string longer than escChar+wildcard is the bug, no dynamic analysis required. And when the environment IS reachable, LIKE semantics are directly falsifiable read-only with a two-column SELECT of string literals, e.g. SELECT ('a_b' LIKE 'a!_!%%b' ESCAPE '!'), SELECT ('a_b' LIKE 'a!_b' ESCAPE '!') - no table access, no repro data needed, and it settles the mechanism in one query. Note Postgres accepts ESCAPE '' as 'no escaping', so the wildcard-free path keeps working and the ticket looks narrower than it is: the SAME builder usually also feeds the recordsFiltered count and the Export action, so the exported file is mis-filtered too and must be named in the fix. Finally, expect the existing spec to assert only that "escape '!'" APPEARS in the predicate rather than pinning the generated pattern - that weak assertion is how these ship, so strengthen it to the literal fragment string instead of merely adding a case.

**Evidence (PVS-104089):** PVS-104089 on nonsiab-71formal (Route A live: postgres, ssh, oracle_sources). Origin line-verified at pvsignal/grails-app/services/com/rxlogix/AlertCommentService.groovy:1997 - searchString.replaceAll("_", "!_%").replaceAll("%", "!%%") - introduced by 1e5b57ec5c (PVS-101369) and never reworked; the canonical correct idiom sits in the same repo at ConfigurationService.groovy:508-511 and EmergingIssueService.groovy:52-57 as if/else-if with '_' -> '!_'. The mode split is line-verified in pvs-ng at comment-table.config.ts:430 (serverSide = scope==All), :370 (search forwarded only by buildOtherAlertAjaxFn) and :398 (buildAjaxFn picks the fn), consumed by AlertCommentService.getOtherAlertsCommentHistory:1698 for both the recordsFiltered count (:1710) and the page (:1716), and shared with the export at :1767. Live Postgres settled the mechanism with literal-only SELECTs: ('a_b' LIKE 'a!_!%%b' ESCAPE '!') -> false versus ('a_b' LIKE 'a!_b' ESCAPE '!') -> true, plus ('abc' LIKE ('%b' || chr(37)) ESCAPE '') -> true proving the no-wildcard path is unaffected and ('a!b' LIKE 'a!!b' ESCAPE '!') -> true for the doubling. The tester's real row was found read-only: alert_comment_history id 13266, config_id 85146, exec_config_id 104745, PARACETAMOL / 'Ocular motility disorders (SMQ)(Broad)', comments 'comment_update123', modified_by abhay.goel, 2026-08-27 16:51:56 - and the fixed predicate matches it (count=1) while HEAD's does not. Logs were useless as expected (a non-matching predicate throws nothing): a 24h tail on 'comment' returned only unrelated DraftCommentService lines. The weak-assertion trap was real: AlertCommentServiceSpec:593-598 asserted only .every { it.contains("escape '!'") }, which passes on the broken pattern. Fail-first proof: with only the production file reverted, '132 tests completed, 34 failed' with the HEAD spec output printing "lower(comments) like '%comment!_!%%update%' escape '!'"; 31 failed with the fix (the 3 delta being the new positive tests, plus a wildcard-free negative control passing both ways); the 31 are pre-existing (validateAndBuildParams, listAggregateCaseComments PVS-100933).

---

## 'Column X is blank in the <FAERS/JADER/VAERS> Case Series but correct in the Case Line Listing report' -> the non-PVA drill-down SELECT is a HARDCODED per-source GTT column list in AggregateCaseAlertService, which drifts from both the grid config and the DB procedure; PVA is template-driven and immune   <!-- learned:non-pva-case-series-columns-are-hardcoded-per-datasource -->
_Learned from PVS-103939 · 2026-09-01 · confidence 0.90 · route A_

**Applies when:** Any ticket saying a case series column is blank, missing, stale or 'out of sync with the Case Line Listing / analysis report' for a NON-PVA datasource (FAERS, JADER, VAERS, VigiBase, EudraVigilance); any ticket phrased as 'read <column> from gtt_cll_report_data.<slot>'; any 'works for PVA but not for FAERS' case-series discrepancy; before blaming a pvs-ng grid, a mart view, or the external source's data for a missing case-series field; and proactively whenever PKG_PVS_CASE_DRILL_DOWN gains a staged column or a scaXxxColumnOrderList gains an entry — add the matching alias to the hardcoded list in the same change.

PVS has TWO structurally different case-series data paths behind one method, AggregateCaseAlertService.caseDrillDown, and which one you are on decides the whole investigation. For selectedDataSource == 'pva' the GTT column list is DATA-DRIVEN: fetchSingleCaseAlertDataDB -> ReportExecutorService.fetchAlertDataFromReportSql builds 'SELECT <cols> FROM gtt_cll_report_data' from cacheService.getAlertFieldsForICR(pvrTemplateId), i.e. the CaseLineListingTemplate rows, so adding a mart column there is pure configuration and needs no code change. For EVERY other source (faers, jader, vaers, vigibase, eudra) the else-branch uses a HARDCODED List<String> of GTT slot aliases — a shared base of TEXT_1..TEXT_27 plus tiny per-source blocks. That list is invisible to the compiler and is coupled to two things it can drift from independently: (a) the per-source grid config (signal.scaFaersColumnList / configurations.scaFaersColumnOrderList and the jader/vaers/vigibase equivalents), which can advertise a column the SELECT never fetches, and (b) the INSERT column list inside the source schema's PKG_PVS_CASE_DRILL_DOWN body, which can stage a column nobody reads. So for ANY 'field is blank / out of sync in the case series for a non-PVA source' ticket, do NOT hunt the Angular grid or the mart view — diff those three lists. Concretely: grep the field's name in the scaXxxColumnOrderList config to prove it is rendered, then check whether ANY alias in the hardcoded list maps to that grid key through caseDrillDown.javaVariableViewInstanceKeyMap (application.groovy ~2788). That map is the join: aliases are MART JAVA VARIABLES, not grid keys, and the map renames them (e.g. 'cmadlflagEligibleLocalExpdtd' -> 'caseType', 'reportersReporterType' -> 'reporterQualification', 'masterCloseNotes' -> 'region'), so grepping the hardcoded list for the grid key finds nothing and looks like a dead end — always go through the map. If no alias maps to the key, the column can never be populated: caseDrillDown does map.put(martColumnLabelMap[it.key] ?: it.key, value), the key never enters the map, and it never reaches single_case_alert.case_data_json, which is what the grid reads. Two force multipliers. FIRST, the diagnostic that needs no UI and no repro: on Postgres, SELECT count(*) FROM pvs_web_app.single_case_alert WHERE case_data_json ? '<gridKey>' — a global zero across hundreds of thousands of rows proves the field was NEVER fetched by any run, which distinguishes 'wrong value' from 'never read' in one query, and (SELECT string_agg(k,',') FROM jsonb_object_keys(case_data_json) k) on one row tells you which path produced it (mart java-variable names like masterCaseId/assessListedness = PVA template path; remapped grid keys like caseId/caseNumber/serious = non-PVA hardcoded path; presence of riskCategory+reporterQualification = jader specifically). SECOND, the DB side is directly checkable read-only and often lags the app ticket: SELECT line, text FROM all_source WHERE name='PKG_PVS_CASE_DRILL_DOWN' AND type='PACKAGE BODY' AND INSTR(LOWER(text),'<column>')>0 shows the exact INSERT column list, and all_arguments on P_CASE_DRILL_DOWN tells you the arity (the non-PVA branch passes 19 args, the PVA branch 22) so you can confirm you are reading the right procedure. Adding an unpopulated GTT slot is SAFE — the TEXT_n/CLOB_n/NUMBER_n columns all pre-exist on GTT_CLL_REPORT_DATA, so an app change can ship before the DB change and simply reads NULL, which is why these tickets are legitimately split into a DB half and an app half. Finally, this branch is untestable in place because it needs a live Oracle Sql; extract the list into a plain method (e.g. buildDrillDownReportColumns(String)) and the whole thing becomes a fast unit test that can also assert against the REAL Holders.config map, catching a future rename of the alias->grid-key entry.

**Evidence (PVS-103939):** PVS-103939 on custom-formal, Route A live (postgres, ssh, oracle_sources; the 'pva' Oracle source failed with [SSL: CERTIFICATE_VERIFY_FAILED] but 'faers' was reachable). Line-verified at HEAD: the two paths split at AggregateCaseAlertService.groovy:2666 (pva -> fetchSingleCaseAlertDataDB:2801 -> ReportExecutorService.fetchAlertDataFromReportSql:2626, whose columns come from cacheService.getAlertFieldsForICR at CacheService.groovy:2443) versus the hardcoded else-branch at :2675; the alias->grid-key map at application.groovy:2788 with 'cmadlflagEligibleLocalExpdtd':'caseType' at :2820; the FAERS grid column at application_4.groovy:871, application_3.groovy:1050 and application.groovy:1977; the ONLY_FDA gate at AlertFieldService.groovy:1733 and AlertService.groovy:13924. getReportSqlforPVA() at :2834 is dead code (its only call site is commented out at :2803) and is a trap — it contains a DIFFERENT alias, 'ciFlagEligibleLocalExpdtd', which is NOT in the map at all. Live Postgres proved the symptom without any repro: FAERS case-series row single_case_alert.id=557090 (exec_config_id 69713, case 'US-LEO PHARMA-336737') has 45 case_data_json keys and no 'caseType'; count(*) WHERE case_data_json ? 'caseType' = 0 of 496825; and view_instance rows for alert_type='Single Case Alert - Faers' (1596794, 1599602, 2060301, 2183209, 2396405, 3004467) all have column_seq LIKE '%caseType%', proving the grid renders a column the payload never carries. Live FAERS Oracle (FAERS_71_CUSTOM_FORMAL) proved the DB side: GTT_CLL_REPORT_DATA.TEXT_32 is VARCHAR2(32767) and already exists; P_CASE_DRILL_DOWN has exactly 19 arguments matching the 19-'?' call; the deployed PACKAGE BODY (last_ddl_time 2026-07-30) line 2732 still reads 'INSERT INTO gtt_cll_report_data( ... clob_8, clob_9, number_5, text_30)' with no text_32 — the DB half was not yet deployed, and the app change is still null-safe. Executing the new select shape against the live schema returned the alias label as exactly 'cmadlflagEligibleLocalExpdtd', confirming the map lookup. Logs were useless as predicted (a missing SELECT column throws nothing): a 168h tail on 'Case Drill down flow|GTT_CLL_REPORT_DATA|cmadlflagEligibleLocalExpdtd' returned '(no matching lines in window)' on both pvs and pvs-angular. Fix verified fail-first after extracting the list into buildDrillDownReportColumns: AggregateCaseAlertServiceSpec = '173 tests completed, 43 failed' with the fix and '45 failed' with only the 5-line FAERS branch reverted, the 4 negative controls (jader/vaers/vigibase/eudra) passing both ways; the 43 are pre-existing. Separately, compileTestGroovy fails at HEAD on this branch from a duplicate class: src/test/groovy/unit/com/rxlogix/user/GroupControllerSpec.groovy vs src/test/groovy/com/rxlogix/user/GroupControllerSpec.groovy, both committed (03013580a2, 28c2373146).

---

## 'Column is blank ONLY on the Case Series' -> a derivation that returns null for (isTempCaseSeriesFlow && type=='CUMM'); and when replacing that derivation with a mart column, a NULL under the key satisfies containsKey and suppresses the fallback, so the app half must gate on a NON-BLANK value or it blanks every env where the DB half is not deployed   <!-- learned:mart-sourced-replacement-of-a-runtime-derivation-null-key-tr -->
_Learned from PVS-97316 · 2026-09-01 · confidence 0.85 · route A_

**Applies when:** Any ticket asking that a value be 'derived through direct mapping from Mart tables instead of calculated at run time'; any column blank or '-' on a Case Series while correct on the scheduled alert or the analysis report for the same datasource; any app-half ticket that references a delivered DB ticket staging a value into a gtt_cll_report_data slot; before making a new mart read unconditional in a path whose consumer guards with containsKey; and before adding an entry to caseDrillDown.javaVariableViewInstanceKeyMap for a newly staged column.

Two joined lessons for any 'derive it from the mart instead of computing it at run time' ticket. FIRST, the localisation. When a PVS column is empty on a Case Series but fine on the scheduled alert for the same datasource, do not hunt the grid or the drill-down SQL first — look for a value-derivation helper whose FIRST line short-circuits on the temp-case-series flow. SingleCaseAlertService.checkIfInitialOrFu opens with 'if (!(isTempCaseSeriesFlow && type?.equals("CUMM")))' and therefore falls off the end returning NULL for exactly the cumulative drill-down, while returning Initial/'f/u' everywhere else. The data signature is unmistakable and needs no repro: group the JSONB key by value and you get a large present-but-null bucket, a small populated bucket, and ZERO instances of the else-branch literal (here 2672 null / 51 'Initial' / 0 'f/u' for faers). A key that exists with a null value, plus a literal that never appears at all, means a guarded derivation returned null — not that the field was never written. SECOND, the trap when you fix it. These tickets are split into a DB half (stage the mart value into a GTT slot) and an app half (read that slot), and the app half always ships first. Adding the column to the projection alone is NOT enough and is actively dangerous, because the downstream consumer typically guards with containsKey, not with truthiness — SingleCaseAlertService.createSingleCaseAlert:376 reads '!data.containsKey(initialFu)'. A NULL arriving under the key still satisfies containsKey, so the unconditional read SILENTLY DISABLES the fallback and blanks the column on every environment whose package body predates the DB half. Drop the key when the mart value is blank instead. This is safe to reason about precisely because a well-built mart decode stages an explicit literal ('Unknown') for unknown/absent source codes and NULL only when the staging itself is missing — so blank unambiguously means 'DB half not deployed here'. Third, and this is what makes the whole thing checkable read-only: 'delivered' on the DB ticket does not mean deployed on your environment, and column EXISTENCE does not mean POPULATION. Check both, separately, with three cheap queries: all_tab_columns for the GTT slot (it will exist — the TEXT_n/CLOB_n/NUMBER_n slots are pre-created, which is why the app change is null-safe), all_source ... INSTR(LOWER(text),'<slot>')>0 for the INSERT column list in the package body, and a GROUP BY on the underlying mart column itself. On custom-formal all three disagreed: TEXT_31 existed, the package body did not stage it, and the source C_IDENTIFICATION_FU.VERSION_TYPE_DESC was NULL on all 28.3M rows — so an unconditional 'replace the derivation' would have been a straight regression there. Finally, when aliasing the new slot, alias it DIRECTLY to the logical grid key and check that key is absent from caseDrillDown.javaVariableViewInstanceKeyMap; do NOT invent a mart java-variable name and add a map entry, because ViewInstanceService.migrateLegacySCAViewsToFlexibleTemplate remaps legacy columnSeq through the INVERSE of that map and then DISCARDS any resulting javaVariable that is neither a PVR template field nor in configurations.pvsSpecificFields — a helpful-looking map entry would silently drop the column from every migrated legacy view.

**Evidence (PVS-97316):** PVS-97316 on custom-formal, Route A live (postgres, ssh, oracle_sources). Line-verified at HEAD: the projection with jader/vaers branches and no faers branch at AggregateCaseAlertService.groovy:2675-2688, its row mapper 'map.put(martColumnLabelMap[it.key] ?: it.key, value)' at :2716, the containsKey guard at SingleCaseAlertService.groovy:376, and the null-returning short-circuit 'if (!(isTempCaseSeriesFlow && type?.equals("CUMM")))' at :646. Constants.ICRFields.INITIAL_FU='initialFu' at Constants.groovy:1773; Constants.DataSource FAERS/JADER/VAERS/EUDRA at :612-616; 'initialFu' is NOT in caseDrillDown.javaVariableViewInstanceKeyMap (application.groovy:2788-2843) and NOT in configurations.pvsSpecificFields (application_two.groovy:483), while the discard-on-migrate logic sits at ViewInstanceService.groovy:4246-4256. The data signature, from live Postgres: faers key-present-and-null 2672, faers 'Initial' 51, no 'f/u' row for ANY datasource; sample row id 557090 US-LEO PHARMA-336737 v1 with initialFu null despite ciTxtDateReceiptInitial and cifInitialDateLocked both = 26-MAY-2021; view_instance ids 1594957/1596794/2396405/3004467 for alert_type 'Single Case Alert - Faers' all carry initialFu in column_seq. The existence-vs-population split, from live FAERS Oracle: GTT_CLL_REPORT_DATA.TEXT_31 = VARCHAR2(32767) present, PACKAGE BODY line 2732 INSERT list ends '... text_26 , text_28, text_29, clob_8, clob_9, number_5, text_30' with no text_31, C_IDENTIFICATION_FU GROUP BY version_type_id, version_type_desc returns the single row (null, null, 28295626), and P_CASE_DRILL_DOWN has exactly 19 arguments matching the 19-'?' call. The reporter's attachment image-20260825-091454.png shows the same query on a deployed env returning text_31 AS "Initial/F/u" = Initial/Follow-up, and image-20260825-091504.png cross-checks it against c_identification_fu.version_type_desc for cases 21876581 (v5 Follow-up) and 21891978 (v1 Initial). Fix verified fail-first: AggregateCaseAlertServiceSpec '180 tests completed, 43 failed' with the fix and '180 tests completed, 56 failed' with only AggregateCaseAlertService.groovy reverted — exactly the 13 new tests — with jader/vaers/vigibase/eudra negative controls passing both ways. Separately reconfirmed on this branch: compileTestGroovy fails at HEAD from the duplicate com.rxlogix.user.GroupControllerSpec (03013580a2 vs 28c2373146), the same blocker recorded for PVS-103939.

---

## Feature named in the ticket does not exist on the run's base branch -> the env runs a different release line; date the env's build from its databasechangelog, and check the audit/event table's id+date range before trusting 'the row does not exist'   <!-- learned:verify-feature-exists-on-base-branch-before-investigating -->
_Learned from PVS-104154 · 2026-09-09 · confidence 0.60 · route A_

**Applies when:** Before investigating ANY ticket: after the first grep for the ticket's central feature name returns nothing on the base branch; whenever a ticket's environment and the run's base branch might belong to different release lines; whenever a screenshot cites a database id you cannot find; and whenever you need to date what an environment was actually running at the time of a report.

Two cheap pre-flight checks that can save an entire run, both done before any localisation work. FIRST: grep the ticket's feature name across the base branch you were handed. PVS maintains parallel release lines (release_7.1.3 alongside release_7.5 / release_7.6) and the bug factory's DEFAULT_BASE_BRANCH is a single constant (config.py:73), so a ticket raised on an environment running one line is routinely dispatched against another. When 'git grep -i <feature> origin/<base> -- grails-app/*' returns ZERO hits in BOTH repos, stop — you cannot produce a committable fix, and the correct output is a full RCA against the branch that does have the code (investigate read-only with 'git show <ref>:<path>' and 'git grep <term> <ref>' — no checkout needed, the worktree stays clean) plus recommendation RCA_ONLY. Do not conclude 'non_reproducible' or 'already_fixed' from the feature's absence on the wrong branch; that misattributes a harness misconfiguration to the product. The decisive, non-inferential way to identify which line an environment actually runs is its OWN migration ledger: pick a changeset file unique to the feature and check 'SELECT filename, max(dateexecuted) FROM pvs_web_app.databasechangelog GROUP BY filename ORDER BY 2 DESC', then diff that filename against 'git ls-tree -r --name-only origin/<branch>' for each candidate branch. Presence/absence of one feature-specific changeset settles the branch question outright, and its dateexecuted dates the deploy. SECOND, the trap that follows: PVS dev environments are periodically rebuilt with a fresh database, so a screenshot's audit_log / event id from even two weeks ago may simply no longer exist. Before reporting 'the row the reporter showed is not in the database' as a finding, bound the table with 'SELECT min(id), max(id), count(*), min(date_created), max(date_created)' — if max(id) is orders of magnitude below the screenshot's id and the earliest row postdates the ticket, the history was wiped and absence proves nothing about the bug. In that situation you can still settle the CURRENT behaviour statistically instead of by repro: for any two-phase action that writes a start row and a completion row, group the audit children by category and check they pair 1:1 (e.g. property_name IN (...) GROUP BY category giving 6 INSERT / 6 UPDATE). An unmatched start row is the bug; perfect pairing across the whole post-rebuild window is solid evidence the reported gap is closed on the deployed build, even with no reproduction and no surviving historical data.

**Evidence (PVS-104154):** PVS-104154: run log 'resolved 1 ticket(s); base=release_7.1.3' (config.py:73 DEFAULT_BASE_BRANCH), but 'git grep -i aidisposition origin/release_7.1.3 -- grails-app/*' returned 0 hits and 'git ls-tree -r --name-only origin/release_7.1.3 | grep -c com/rxlogix/ai/AiDisposition' returned 0, in both pvsignal and pvs-ng — the AI Proposed Disposition feature exists only on origin/release_7.5 and origin/release_7.6. The environment was identified by its ledger: pvs_web_app.databasechangelog contains '2026-08-07-ai-disposition-options-hash.groovy' executed 2026-09-02 07:38:59, and 'git ls-tree -r --name-only' finds that file on release_7.5 (1) and release_7.6 (1) but not on release_7.1.3 (0). The rebuild trap fired in the same run: the screenshot's auditLogEvent/show/6262509 returned 0 rows, explained by 'SELECT min(id), max(id), count(*), min(date_created), max(date_created) FROM pvs_web_app.audit_log' = 42 / 61668 / 4102 / 2026-09-02 07:39:16 / 2026-09-09 04:52:58. The pairing check then settled current behaviour without any reproduction: joining audit_child_log to audit_log on property_name IN ('AI Proposed Disposition','AI Narrative Summary') gave exactly 6 INSERT and 6 UPDATE, e.g. 'Triggered' at 2026-09-08 11:42:47.472 paired with 'success — 255 case(s) updated' at 11:54:53.760 — consistent with PVS-103003 (efdb371a27) merging into release_7.5 on 2026-09-04 via PR #20432.

---

## 'Already fixed' is release-line-specific: a fix on release_7.5 is routinely absent from release_7.6, which diverged earlier -- check every active line with merge-base before ever concluding already_fixed   <!-- learned:already-fixed-is-release-line-specific-check-sibling-branche -->
_Learned from PVS-104154 · 2026-09-09 · confidence 0.80 · route A_

**Applies when:** Before emitting verdict already_fixed on any ticket; whenever the first grep for a ticket's feature returns nothing on the dispatched base branch; whenever a fix is claimed 'merged to release' and more than one release line is active; when a ticket is a RESUME whose prior run concluded already_fixed from commit ancestry on a single branch; and whenever reviewing an audit or notification payload in which any field is computed from a status.

PVS maintains several release lines concurrently and they are NOT ancestors of one another (release_7.5 and release_7.6 are mutually non-ancestral; their merge-base is weeks old). So proving a fix commit exists and reaches origin/release_7.5 does NOT license the verdict already_fixed: the same feature can sit on a sibling line in a much earlier state, and a sibling with a NEWER tip date can still be MISSING the fix, because tip recency reflects unrelated merges rather than forward-ports. Always run 'git merge-base --is-ancestor <fix-sha> origin/<line>' for EVERY active line that contains the feature, and corroborate with a content probe on the sibling ('git grep -n <helper> origin/<line>' plus a line count of the file) -- absence of the collaborator, e.g. signalAuditLogService, proves the sibling lacks the whole mechanism, not just the patch. Two further habits this ticket confirmed. FIRST, when the harness dispatches a ticket against a base branch that lacks the feature entirely (git grep for the feature name returns 0 files under grails-app/), do NOT convert that into a product verdict of already_fixed or non_reproducible -- that misattributes a dispatch misconfiguration to the code. Investigate the correct line read-only with 'git show <ref>:<path>' and 'git grep <term> <ref>' (no checkout, worktree stays clean), deliver a full RCA plus the exact patch to apply, and recommend RCA_ONLY. Do NOT set tests_blocked_preexisting in this situation either: the spec is ABSENT from the branch, not broken on it, and that flag is reserved for a spec that exists and will not compile. SECOND, when a prior run has already remediated the headline symptom, re-read the audit/notification writer for SIBLING fields derived from the same status: a helper that ternaries one field on status while hardcoding another three lines away (newValue correctly 'Failed' while description says 'generation completed') leaves the ticket's stated impact literally true, and these survive because status-parameterised specs assert only the child value and never the header. Grep the where-block for the fields it does NOT assert.

**Evidence (PVS-104154):** PVS-104154 on custom-formal, Route A live (postgres, ssh, oracle_sources). Dispatched base release_7.1.3 (HEAD 92f2d2b788 contained in origin/release_7.1.3) where 'git grep -il aidisposition -- grails-app/*' = 0 files in both pvsignal and pvs-ng, versus 23 on origin/release_7.5 and 24 on origin/release_7.6 -- so no committable fix existed and the prior run's already_fixed verdict was unsupportable on two counts. Line-verified on origin/release_7.5: logAiDispositionTriggerAudit:737 with newValue 'Triggered' hardcoded at :746, logAiDispositionResultAudit:752 with the status ternary at :759, the outcome-independent description at :765, concludeAiDispositionRun:773. The sibling-line trap, proven: merge-base showed e4affdd6cf (PVS-103462, 2026-08-19) and efdb371a27 (PVS-103003, 2026-08-26) both IN origin/release_7.5 and both NOT in origin/release_7.6, which diverged at 6404b8bd37 (2026-08-18) yet has the NEWER tip (2026-09-08 vs 2026-09-04); the content probe confirmed the mechanism is wholly absent there -- zero signalAuditLogService references and 887 lines against 7.5's 922 -- so the AI-disposition trigger writes no audit row at all on 7.6. The sibling-field defect was corroborated in live data: audit_log id 59224 (2026-09-08 11:40:24.646, SYSTEM) has description 'AI Proposed Disposition generation completed' with audit_child_log.new_value 'Failed'; and AiDispositionServiceSpec:879-906 parameterises FAILED/SUCCESS/PARTIAL_SUCCESS asserting children[0].newValue but never header.description. Also reconfirmed the dev-DB rebuild trap: audit_log min_id 42, max_id 61821, count 4107, first_row 2026-09-02 07:39:16, so the reported auditLogEvent/show/6262509 was unrecoverable and its absence proved nothing; and that a redeploy carrying no changeset is invisible in databasechangelog, whose newest AI row remained 2026-08-07-ai-disposition-options-hash.groovy executed 2026-09-02 07:38:59 despite the fix reaching the env between Sep 3 and Sep 7.

---

## 'The Audit log details page for <action> is incorrect' -> fix the createAuditLog CHILD triple, not the header: show.gsp renders only Field Name/Old Value/New Value, so description and entityValue are invisible there; and a status-parameterised spec that asserts newValue against the raw enum is why the leak shipped   <!-- learned:audit-details-page-renders-only-the-child-triple -->
_Learned from PVS-104154 · 2026-09-09 · confidence 0.70 · route A_

**Applies when:** Any ticket saying an audit log entry, audit trail, or 'Audit log details page' shows a wrong, blank, stale or non-updating Old Value / New Value / Field Name; any ticket asking that an audited value 'shall be updated'; before blaming the audit-logging plugin, the details GSP, or auditLogConfig.json for an audit-content defect; before treating a wrong audit_log.description as the reported symptom; and proactively whenever writing or reviewing a hand-rolled signalAuditLogService.createAuditLog call or its spec.

For any 'audit log details page is incorrect / New Value is wrong / blank' ticket, first fix your idea of what that page shows. Rxlogix-Audit-Logging/audit-logging/grails-app/views/auditLogEvent/show.gsp renders a fixed header (User Name, Entity from moduleName, Entity Value, Category, Log Entry Date) and then ONE grid with exactly four columns: Sub-Entity, Field Name, Old Value, New Value (:87-90), fed by AuditTrailService:276 which passes propertyName through VERBATIM when it contains a space and only splitCamelCase's it otherwise -- there is no auditLogConfig.json label lookup on this path. The audit_log.description column is NEVER rendered on the details page (nor on list.gsp), so a wrong description is a real data/API/export defect but can NOT be the reporter's symptom: chasing it wastes the run. Everything the reporter sees comes from the child list passed as the SECOND argument to SignalAuditLogService.createAuditLog, so that is the only place to fix. Four things to check in any hand-rolled createAuditLog call, in this order. (a) oldValue: "" -- extremely common, lands as NULL, and makes the row read as a fresh value with no before-state; if the ticket says 'shall be updated', this is usually it. (b) Raw enum/constant interpolation into newValue: PVS status constants are camelCase internals (Constants.groovy AiDispositionStatus SUCCESS='success', PARTIAL_SUCCESS='partialSuccess'), so "${status} - ..." leaks 'success -'/'partialSuccess -' straight into a user-facing column, and the tell is that a sibling branch on the SAME line hand-capitalizes one case ('Failed'), proving nobody routed the others through a label. (c) A synthetic marker value ('Triggered', 'Submitted', 'Requested') with no real field change recorded -- audit rows are IMMUTABLE, so such a value can never 'become updated'; the data lives on a second, SYSTEM-authored row the reporter usually never found, and the correct answer to 'why is New Value not updated' is often 'it structurally cannot be, look at the other row'. (d) Header fields derived from a status by a ternary while a sibling is hardcoded three lines away. Two force multipliers. FIRST, SignalAuditLogService.createAuditLog:572 SKIPS any child where oldValue == newValue, so re-keying a marker row onto a real field change can produce an audit event with an EMPTY Log history when the field was already at the target value -- always APPEND the real-change child alongside the marker, never substitute it. SECOND, this class of bug ships because the spec pins it: a where-block parameterised over statuses that asserts only children[0].newValue against the raw constant string BOTH enshrines the leak and never covers oldValue or header.description. Grep the spec's then-block for the fields it does NOT assert before believing the behaviour was intended. Finally, these defects are falsifiable read-only with no repro at all -- join on the non-obvious column name audit_child_log.audit_trail_id (NOT audit_log_id) and group by property_name: old_value NULL across every row, or a new_value containing a camelCase constant, settles it in one query.

**Evidence (PVS-104154):** PVS-104154 on custom-formal, Route A live (postgres, ssh, oracle_sources). Render surface line-verified: Rxlogix-Audit-Logging/audit-logging/grails-app/views/auditLogEvent/show.gsp header rows at :33-72 and the four-column child grid at :87-90 with no description anywhere, plus AuditTrailService.groovy:276 'field: (propertyName.contains(" ") ? propertyName : AuditLogViewHelper.splitCamelCase(propertyName))'; the old==new child skip at SignalAuditLogService.groovy:572. All four defects line-verified on origin/release_7.5 AiDispositionService.groovy: marker child oldValue ""/newValue 'Triggered' at :746 inside logAiDispositionTriggerAudit :737-750, the real unrecorded state change (generateAiProposedDisposition -> true) at :677 immediately before the audit call at :679, raw-enum summary at :759 and oldValue "" at :767 inside logAiDispositionResultAudit :752-771, outcome-independent description at :765 despite aiDispositionNotificationCopy already resolving per-status keys at :727-735 (messages.properties:4817-4822); constants at Constants.groovy:189-195 (SUCCESS='success', PARTIAL_SUCCESS='partialSuccess'); Constants.AuditLog.SINGLE_REVIEW='Individual Case Review' at :276 matching the live entity_name. Proven in live data with ONE read-only query joining audit_child_log.audit_trail_id to audit_log.id on property_name IN ('AI Proposed Disposition','AI Narrative Summary'): 19 rows, old_value NULL on ALL of them, new_value 'success - 231 case(s) updated' (33265), 'partialSuccess - 3951 case(s) updated' (66110), and id 59224 description 'AI Proposed Disposition generation completed' against child new_value 'Failed'. The spec-pins-the-bug trap confirmed verbatim at AiDispositionServiceSpec (release_7.5) :904-905 asserting 'success - 5 case(s) updated' and 'partialSuccess - 2 case(s) updated', with neither the trigger block :832-859 nor the result block :879-906 asserting oldValue or header.description. Logs were useless as expected (both audit helpers try/catch with log.error): a 168h tail for 'Failed to write AI disposition' returned '(no matching lines in window)' on pvs and pvs-angular. Also reconfirmed the dev-DB rebuild trap -- the reporter's auditLogEvent/show/6262509 returned 0 rows against audit_log min_id 42 / max_id 66148 / count 4171 / first_row 2026-09-02 07:39:16.

---

## 'Feature came back with the role but the widget/column/menu entry never did' -> a permission-filtered projection is being persisted back as the model, so the gating is irreversible; the tell is an existing union-heal that runs only at bootstrap   <!-- learned:role-filtered-projection-persisted-back-is-a-one-way-prune -->
_Learned from PVS-104297 · 2026-09-10 · confidence 0.88 · route A_

**Applies when:** Any ticket where a per-user-persisted UI element vanished with a permission change and did not return when the permission was restored ('X shall be available when the role is assigned back'); any 'Discrepancy with User Management' / role-change-not-taking-effect report; before blaming caching, session refresh, localStorage staleness or the frontend for such a symptom; and proactively whenever reviewing code that mutates a parsed user-config map with remove() inside an authorization check, or whenever a per-user config store is migrated to a new table (check every union/backfill heal that wrote the old column).

When a PVS ticket says a per-user UI element (dashboard widget, chart in an Add-Widget menu, saved grid column, favourite) disappeared when a role was removed and did NOT return when the role was granted back, do not hunt caching, session refresh, or the Angular/JS layer. Look for a server-side builder that applies role gating with Map.remove() / list subtraction to a map it PARSED FROM the user's persisted config, and then check whether the browser writes that same map back. That combination is a one-way prune: the filtered projection becomes the stored model, and because the builder only ever subtracts, no later grant can re-add the key. The canonical instance is DashboardController.buildDashboardWidgetConfig, whose role block is pure remove(), feeding JSON that dashboardWidget.js re-seeds into localStorage on every load and POSTs back whole (isDirty and all) to a save method that overwrites CONFIG_JSON wholesale. Four force multipliers. (a) The decisive tell that PVS already knows about the class: grep BootstrapService for a union/backfill loop over the default config - updateUserPreferenceDashboardJson unions missing keys with the comment 'may be due to roles config or new widgets addition', but it runs ONLY at application startup, which is exactly why a tester's log-out/log-in changes nothing; and after a store migrates (preference.dashboardConfig -> the Dashboard table on 7.5+) such a heal silently stops covering the live column altogether, so the same ticket regresses on the newer line. (b) It is falsifiable read-only with NO repro and no UI: census the persisted JSON for the gated keys (count(*) FILTER (WHERE cfg LIKE '%<key>%')), then join the shortfall to the CURRENT role grants - any user who holds the granting authority yet lacks the key is a live instance of the bug. A key set where ONLY the role-gated ids are absent, everything else intact, proves prune-not-corruption; and a client-only artefact persisted alongside it (here 'isDirty') proves the browser round-tripped the server's filtered map rather than composing its own. (c) Rule out the client as the deleter before blaming it: check whether the JS deletes keys or merely sets visible:false - PVS deletes only dynamically-created ids (pvWidgetDA-*, custom widgets) and hides the static ones. (d) Role gating in PVS is hierarchy-mediated, so a ticket that says 'removed the Admin role' is really about a derived authority: resolve it through BootStrap.setRoleHierarchy (ROLE_ADMIN > ROLE_AGGREGATE_CASE_CONFIGURATION > ...) before deciding which predicate flipped. FIX AT THE READ SIDE, not only the write side: a save-side merge stops future loss but cannot restore the rows already corrupted in the field, so union the missing default keys back in at render time (forcing the restored entry to hidden/inactive so nothing is injected into a layout the user arranged) and place that union BEFORE the role filter so a restored entry still cannot escape authorization - then add the save-side merge as prevention. Mind the spec trap: an existing test may assert '0 * cloneDefaultDashboardWidgetConfig()' to pin 'defaults are never consulted for an existing config', which is precisely the wrong invariant and will fail on the correct fix.

**Evidence (PVS-104297):** PVS-104297 on fdr-custom, Route A live (postgres, ssh, oracle_sources). Line-verified at release_7.6 HEAD: DashboardController.buildDashboardWidgetConfig:927-975 parses Dashboard.configJson at :929-931 then removes pvWidgetChart-3/-10 at :948-949 under !isAggregateReviewer(), with no re-add anywhere; dashboardWidget.js:46 re-seeds localStorage from the server JSON every load, :215-273 refreshDashboardConfigJSON sets isDirty, :191-213 POSTs the whole map to dashboard/saveDashboardConfig (DashboardController:626-629 -> DashboardService.saveDashboardConfiguration:144-155, a wholesale overwrite), :884-901 populateClosedWidgetsMenu builds the '+' menu from that map and its comment at :856 already says 'Widgets missing from the dashboard config (e.g. removed by role gating) are simply skipped', and :1400-1404 deletes only pvDashDataAnalysis/pvDashCustomWidget ids while setting visible:false for static ones. Gate resolution: BootStrap.setRoleHierarchy:193 'ROLE_ADMIN > ROLE_AGGREGATE_CASE_CONFIGURATION' + User.isAggregateReviewer:238. The bootstrap-only heal is BootstrapService.updateUserPreferenceDashboardJson:679-707, still invoked at :105, writing only preference.dashboardConfig - which on 7.6 DashboardService:84 uses merely as the seed for a NEW Dashboard row, so Dashboard.configJson is never healed. Proven read-only with no repro: pvs_web_app.preference total=775, containing pvWidgetChart-3=759 and -10=759, and three of the 15 shortfall rows currently hold ROLE_AGGREGATE_CASE_CONFIGURATION (201094 pvsauto164, 201671 pvsauto161, 202716 pvsauto189); jsonb_object_keys on 201094 = 'inbox,isDirty,pvWidgetChart-11,-12,-13,-14,-5,-6' shows only the gated ids missing plus the persisted client 'isDirty', while 201742 pvsauto135 (SINGLE_CASE_CONFIGURATION only) kept -2/-9 and lost -3/-10 exactly per the gating. Logs were useless as predicted (Map.remove throws nothing): 24h tail returned '(no matching lines in window)'. The wrong-invariant spec trap was real - DashboardControllerSpec asserted '0 * mockDashboardService.cloneDefaultDashboardWidgetConfig()'. Fail-first: '33 tests completed, 6 failed' with the fix vs '8 failed' with only DashboardController.groovy reverted, the delta being exactly the two fix-dependent tests, negative controls passing both ways. Also reconfirmed on release_7.6: compileTestGroovy fails at HEAD from duplicate com.rxlogix.user.GroupControllerSpec (03013580a2 vs 28c2373146) AND a duplicate orderQueryFieldsMap() at unit/com/rxlogix/AlertServiceSpec.groovy:354/515 (0ad0701e5f) - two blockers, so discover them in a loop. Cross-line note: the reported env had no 'dashboard' table and no 2026-02-20-user-multidashboard-addition.groovy changelog row, i.e. it runs release_7.1.3, where the identical prune sits inline in DashboardController.index() (origin/release_7.1.3:79-121) against preference.dashboardConfig.

---

## 'Column is blank in the grid' but its own filter dropdown LISTS the value -> the value contains angle brackets and DataTables' innerHTML cell write parses it as an unknown tag; origin is the plain-column branch of mapColumnsFromAPI, not the backend   <!-- learned:grid-cell-blank-but-filter-dropdown-shows-value-innerhtml-sw -->
_Learned from PVS-104287 · 2026-09-10 · confidence 0.88 · route A_

**Applies when:** Any ticket saying a pvs-ng grid column is blank, empty, missing or 'has no data' while the value is visible somewhere else (case details, the Case Line Listing, an export, or - decisively - that column's own filter dropdown); any 'field is coming empty even though X is visible' report; before querying the mart or blaming an external source for a blank grid column; whenever a reported blank column's DB value turns out to be a non-empty string containing '<'; and proactively when adding a column to the alert-details grid, or when reviewing a symptom whose screenshot shows an open header filter listing values the cells do not show.

When a pvs-ng grid column renders blank, first ask whether the value is EMPTY or merely INVISIBLE - these have opposite origins and the distinction is free. The tell is an asymmetry inside the reporter's own screenshot: if the column's header filter dropdown lists a value while the cells are blank, the data reached the browser intact and only the cell write lost it. That happens because DataTables writes plain cell data as HTML (td.innerHTML = val, dataTables.js _fnWriteCell) while the filter dropdown builds options with new Option(text, id), i.e. textContent. So any value containing '<' followed by a letter is parsed as an unknown HTML element and displays as nothing, whereas the same value shows fine in the filter list, in exports, and in the Case Line Listing. The canonical instance is the safety-DB placeholder '<UNCODED>' (Constants.Commons.UNCODED, Constants.groovy:451 - note it is DEFINED but never referenced in pvsignal, which proves the string arrives from the mart/Argus, not from PVS code), but the class covers any mart string with markup. Origin is the FINAL plain-column branch of AlertDetailsComponent.mapColumnsFromAPI, whose installed createdCell calls formatCells - and formatCells only applies styling, it never writes cell text - so no display renderer escapes the value. Fix there with DataTables' own DataTable.render.text() (returns {display:_escapeHtml, filter:_escapeHtml}; requires the default import 'import DataTable, { Api } from "datatables.net"'), not with a hand-rolled escape and not in the backend. Escaping that branch is safe by design because markup columns opt in elsewhere: the renderFunction switch (htmlRenderer, escapedHtmlRenderer, clobDataRenderer, badgeRenderer, customCaseNumberRenderer) and customComponent both short-circuit before it, the only backend columns setting renderType:'html' also set customComponent, and renderType is not read anywhere in pvs-ng - but re-verify those three facts before applying, and note the renderer's filter escaping is inert only because the main grid is serverSide:true. Three traps worth pre-empting. FIRST, resist 'fix the data': a legitimate placeholder must be DISPLAYED, and suppressing or remapping it in pvsignal is a wrong-layer fix. Confirm legitimacy cheaply with GROUP BY product_name, reported_product_name - finding the placeholder sitting in reported_product_name on six figures of rows whose product_name is a real drug proves it is normal source data. SECOND, a date-bounded census can look exactly like a code regression and mislead you into a git bisect: 'placeholder appears only where is_case_series=true, first_seen 2026-07-07' invites blaming the July ICR field-resolution commit that introduced icr.fixedFieldMap, but that map left productName->productProductId byte-identical to the old in-class FIXED_FIELD_FOR_ICR, so the window was just when uncoded test data first landed. Diff the suspect commit before trusting a correlation in dev-env data. THIRD, the same case number legitimately carries different product names under different executions, so 'this case shows a real product elsewhere' does not prove a mapping bug. Finally, this whole class is provable with no repro and no working spec suite: run the real node_modules/datatables.net/js/dataTables.js in headless chrome, set td.innerHTML to the raw value and assert textContent === '' plus firstElementChild.tagName === the swallowed tag, then repeat through the renderer - which is essential leverage because pvs-ng spec bundles frequently will not compile at HEAD.

**Evidence (PVS-104287):** PVS-104287 on siabformal, Route A live (postgres, ssh, oracle_sources). Data end, live Postgres: all 140 rows of the reported alert have product_name='<UNCODED>' (agg_execution_id='88517', agg_alert_id='474961'), matching 'Showing 1 to 50 of 140 entries' in attachment image-20260902-102848.png, whose open Product Name filter lists '<UNCODED>' as its sole distinct value beside entirely blank cells; sample rows 648974-648979 have BOTH product_name and reported_product_name='<UNCODED>'; legitimacy shown by 127351 rows with product_name='HUMIRA' and reported_product_name='<UNCODED>'; the misleading census was is_case_series=true/true 1433 rows first_seen 2026-07-07 against 302555 + 162494 clean rows back to 2024-08-14. Render end, line-verified at release_7.6 HEAD: cell write td.innerHTML = val in _fnWriteCell at node_modules/datatables.net/js/dataTables.js:2820; DataTable.render.text() at :12876 returning {display:_escapeHtml, filter:_escapeHtml} with _escapeHtml at :1317 escaping &<>" and passing non-strings through; typings text(): ObjectColumnRender at types/types.d.ts:2954; the escaping filter dropdown at alert-details-handler-service.model.ts:374 (new Option(option.text, option.id)) and serverSide:true at :173; the plain-column branch at alert-details.component.ts:833 and formatCells at :1273 (styling only, never writes text); the backend spec attaching only multiSelectFilter to resolveColumnKey(isPva,'productName') at SingleCaseAlertRestService.groovy:902, with renderType:'html' set only at :909 and :913 alongside customComponent:'SignalCellComponent'; Constants.Commons.UNCODED='<UNCODED>' at Constants.groovy:451 with zero other references in pvsignal, pv-dictionary or pvs-ng. Behavioural proof, real headless google-chrome-stable + real dataTables.js: BEFORE cell visible text "" with before.firstElementChild.tagName === 'UNCODED', AFTER cell visible text '<UNCODED>' via render.text().display -> '&lt;UNCODED&gt;'. The disproved regression lead: git log -S 'icr.fixedFieldMap' -> ba17a1c669 (2026-07-06, one day before first_seen) but its diff shows productName->productProductId unchanged from the removed in-class FIXED_FIELD_FOR_ICR. Test blocker on this branch: alert-details.component.spec.ts will not compile at HEAD from a stale @rxlogix/ui-sdk in node_modules (4x 'no exported member IRowGroupingModel', unresolvable pvoneai/* subpaths, common/service/tenant-sync not exported, missing pvai-popover.scss), confirmed identical after reverting both changed files - distinct from the pvsignal-side compileTestGroovy blockers previously recorded.

---

## Blank report/export while the on-screen data is fine -> a callable-statement placeholder/param arity mismatch (ORA-17041) swallowed by a catch that returns an empty list, which the consumer reads as 'nothing to refresh'   <!-- learned:callable-stmt-placeholder-arity-drift-swallowed-as-blank-rep -->
_Learned from PVS-103883 · 2026-09-10 · confidence 0.92 · route A_

**Applies when:** Any ticket where a generated artefact (Spotfire/analysis file, export, case series, report) is blank, empty or missing rows while the interactive screen for the same data is correct; any ticket whose comments mention ORA-17041 or 'Missing IN or OUT parameter at index'; before concluding a blank report is a data problem or an external (PVR/Spotfire) problem; whenever reviewing or bisecting a commit whose message says it dropped or added a positional argument to stored-proc calls 'in lockstep with the DBA'; and proactively whenever a placeholder string for a stored proc lives in a different file from its argument list.

When a PVS report, export or Spotfire/analysis file comes out blank or short while the equivalent on-screen grid for the same data is correct, suspect a stored-proc CALL ARITY mismatch on the report-generation path, not the report template and not the data. Three joined lessons. FIRST, the failure is client-side and never reaches Oracle: groovy.sql.Sql logs 'Found N parameter placeholders but supplied with M parameters' at WARNING and then throws 'ORA-17041: Missing IN or OUT parameter at index: N'. Grep the app logs for ORA-17041 and for that setParameters warning - they are the cheapest possible confirmation, and the ORA- prefix makes it look like a database problem when the database was never contacted. SECOND, the origin is routinely SPLIT ACROSS TWO FILES: the placeholder string lives in a helper (src/main/groovy/com/rxlogix/util/SignalQueryHelper.groovy, as `static <name>_proc = { ... '{call PKG.X(?,?,?,?)}' }`) while the argument list lives in the calling service. 'DBA lockstep' commits that add or drop a positional argument (domainId, pvrTemplateId, a trailing analysis-file name) update the service's arg list and miss the helper's string, or vice versa. When you find one such commit, audit EVERY proc it claims to have changed - a single commit can fix six call sites correctly and miss the seventh, and the commit message will confidently describe the intended arity rather than the shipped one. THIRD, and this is why these live for months: the caller wraps the call in `catch (Exception e) { log.error(...) }` and returns an EMPTY list, and the downstream consumer guards on truthiness - AlertService.saveCaseSeriesInMart does `if (caseAndVersionNumberList) { delPrevGTTS...; INSERT INTO GTT_FILTER_KEY_VALUES ... }` and then calls f_save_cstm_case_series REGARDLESS. So an empty list means 'skip the refresh and persist whatever stale/empty state is there', the alert reports success, and a hard DB error surfaces only as blank downstream output. Treat 'empty collection' and 'the read failed' as different states whenever reviewing this shape. PRACTICAL RULE: never trust the commit message, the RCA, or the previous app code for a proc's arity - read it from the live database with `SELECT object_name, overload, subprogram_id, argument_name, position, data_type, in_out, defaulted FROM all_arguments WHERE package_name='<PKG>' AND object_name='<PROC>' ORDER BY subprogram_id, position` (check OVERLOAD is null before assuming a single signature), and corroborate with the spec text via all_source. Crucially, when the calling method is datasource-parameterised - AggregateCaseAlertService.generateCaseVersionList resolves its datasource at runtime and fires the SAME call string at pva, faers, vigibase and vaers - you must confirm the arity on EVERY source before changing it, or you fix one datasource and break three.

**Evidence (PVS-103883):** PVS-103883 on fdr-custom, Route A live (postgres, ssh, oracle_sources). Live pva all_arguments: PKG_PVS_ALERT_EXECUTION.P_GET_QUANT_CASE_SERIES_NEW = subprogram_id 14, OVERLOAD null, exactly 2 args (PI_EXECUTION_ID NUMBER IN pos1, PO_CASE_SERIES_NEW REF CURSOR OUT pos2); _CUM = subprogram_id 15, same shape; all_source PACKAGE lines 94-97 read 'PROCEDURE p_get_quant_case_series_new ( pi_execution_id IN pvs_case_drill_down.execution_id%TYPE, po_case_series_new OUT SYS_REFCURSOR );'. The datasource trap was real and checked: the identical 2-arg signature was confirmed on faers, vigibase, vaers and jader (eudra has none), because generateCaseVersionList fires the same string at all of them via generateCaseSeriesForFaersAlert/-Vigibase/-Vaers. App side line-verified at HEAD c1b4b82c4f: SignalQueryHelper.groovy:4834 emitted '(?,?,?,?)' while AggregateCaseAlertService.groovy:5331-5335 supplied 3 values [execConfigId, pvrTemplateId, Sql.resultSet(OracleTypes.CURSOR)]. The two-file split and the missed site are provable from the commits: 7d926e01c4 (2026-02-13, 'added domainId to DB package') took the helper string '(?,?,?)' -> '(?,?,?,?)'; 7491dd963c (2026-05-20, 'domainId decoupling - drop domainId arg from mart proc calls (DBA lockstep)') removed the domainId ARG from the service (4->3) and in the SAME diff correctly shrank the sibling pkg_pvs_case_drill_down.p_case_drill_down string 23->22, but 'git show 7491dd963c -- src/main/groovy/com/rxlogix/util/SignalQueryHelper.groovy' returns an EMPTY diff - the helper was never touched. The swallow-and-blank chain is line-verified: the catch in generateCaseVersionList, and the truthiness guard 'if (caseAndVersionNumberList)' at AlertService.groovy:12026 with the unconditional f_save_cstm_case_series call immediately after. Production confirmation in ticket attachment image-20260902-081549.png: 'Found 4 parameter placeholders but supplied with 3 parameters' followed by ORA-17041 at index 4, stack frames generateCaseVersionList:5306 <- generateCaseSeriesForQuantAlert:5248 <- generateReportsInBackground:5210; attachment image-20260902-081150.png shows the data was present all along (STUDY_CASE_COUNT 338 / NEW_CASE_COUNT 2758 for execution 59793). Fixed behaviour proved with the real groovy-sql-3.0.23 against a recording CallableStatement proxy: before, bound indexes [1,2,3] of 4 -> 'ORA-17041: Missing IN or OUT parameter at index: 4'; after, bound [1,2] of 2 -> clean execute for both _NEW and _CUM. Also reconfirmed on this branch: compileTestGroovy fails at HEAD from the duplicate com.rxlogix.user.GroupControllerSpec (src/test/groovy/unit/... vs src/test/groovy/...), verified by reverting all changes and re-running - the same blocker already recorded for PVS-103939 and PVS-97316.

---

## Report/export fails for ONE hierarchy dimension only -> a per-alert getter returns a different JSON TYPE for that dimension and it is posted into a sibling DTO field; discriminate dimensions via the generated report_name/audit entityValue segment, and never census by report status (a failed PVR callback leaves the row GENERATING)   <!-- learned:per-alert-payload-built-in-a-sibling-dto-fields-shape -->
_Learned from PVS-103371 · 2026-09-10 · confidence 0.82 · route A_

**Applies when:** A generated artefact (PVR report, adhoc export, criteria sheet) fails only for a particular hierarchy level or grouping while the same template succeeds for the default level; a ticket says a report 'keeps failing' from a drill-down/PEC menu; a report is reported failed by the user but the DB row says GENERATING and there are no ERROR rows; a ticket claims 'this worked in <older release>' for a defect whose commit is an ancestor of that release (check with git merge-base --is-ancestor - the environment probably ran a build predating the commit rather than a different branch); or proactively when reviewing any getter that returns JSON whose top-level type depends on a domain enum.

When a PVS report or export to PVR fails for exactly one drill-down dimension (Event Group, SMQ, product group) while the same template on the same config succeeds for PT, do not chase the report template, the case series, or PVR. Look for a per-alert payload getter - e.g. AdhocDataMiningAlert.getEventSelectionJson() - that switches on the alert's eventType/prodHierarchyId and returns a DIFFERENT JSON TYPE for the odd dimension: a bare ARRAY for the special case, a level-keyed OBJECT for everything else. That array is usually the canonical shape of a SIBLING DTO field (eventGroupSelection, productGroupSelection), so the payload is being written into the wrong field in the wrong shape; the sibling field meanwhile is filled from the configuration, which on ADMC/adhoc configs is NULL. Confirm the target shape read-only by sampling the real column (rconfig.event_group_selection = [{"name":"X (id)","id":id}]) and by reading the two parsers in AuditLogConfigUtil - getAllEventNameFieldFromJsonForAudit expects the level map, getEventGroupFromJsonForAudit expects the list. Fix by splitting the getter per field and setting the sibling on the DTO at both report entry points (ReportIntegrationService.executeAdhocReport's isDataMining branch AND dataMiningExecuteAdhocReport) - patching one leaves the other broken. Three force multipliers. (a) The cheapest discriminator is the generated NAME: ReportTemplateRestService.calculateReportName drops the '<Count>-<event>' segment when ptName is blank, and createAuditForReportGenerate drops the '-(PT - x)' part, because the drill-down URL passes preferredTerm=alert.pt and non-PT rows store the literal string 'undefined' in pt. So grouping signal_report.report_name / audit_log.entity_value by whether that segment is present separates the dimensions instantly, with no repro and no logs. (b) Do NOT census by signal_report.report_execution_status: PublicReportController.adhocReportsCallback notifies and audits '(Failed)' but never sets reportExecutionStatus = ERROR, so PVR-side failures sit forever at GENERATING - a 'zero ERROR rows' census will make you conclude nothing is failing. Use the paired (Executing)->(Failed)/(Executed) rows in audit_log instead, and note the turnaround time: a 3-7s failure is a payload/parse rejection, a ~17s success is a real report run. (c) Rule out the empty-case-series explanation before blaming the payload: count single_case_alert rows for the ex_rconfig named '<config>_<product>_<event>_..._(Case Series)<millis>' - non-zero rows plus a non-null pvr_case_series_id prove the drill-down works for that dimension.

**Evidence (PVS-103371):** PVS-103371 on fdr-custom, Route A live (postgres; ssh log tail timed out on 168h/24h/2h windows; PVR app DB not present in the pva oracle source). Line-verified at HEAD c1b4b82c4f: AdhocDataMiningAlert.getEventSelectionJson():923 returned JsonOutput.toJson(eventGroup) (array) for EventType.EVENT_GROUP and toJson(evenJsonMap) (level map) otherwise; consumed at ReportIntegrationService:434 and :507 into ExecutedConfigurationDTO.eventSelection, with eventGroupSelection = ec.eventGroupSelection at ExecutedConfigurationDTO.groovy:70 and :113; canonical parsers at AuditLogConfigUtil:90 (level map) and :123 (list); the '(Failed)' audit + no status write at PublicReportController.adhocReportsCallback:72-75; report-name blanking at ReportTemplateRestService.exportConfiguration ('preferredTerm != "undefined"' guard) fed by AdhocDataMiningAlert:723-727 passing this.pt. Proven in live data: audit_log 18307644 '-(PT - Rash)()(Executing)' 08:16:52 -> 18307647 '(Executed)' 08:17:09, against six '()(Executing)' -> '(Failed)' pairs in 3-7s at 08:10/08:27/08:37/08:38x3 plus four more on 2026-08-12; signal_report x adhoc_data_mining_alert showed COMPLETED = event_type PT (14533838 'Rash', 14533927 'Fever neonatal') and every failure = event_type EVENT_GROUP (14546518/14548788/14550315 event_group 'Malaria (EG)' event_code 1880511 event_hierarchy_id 600 pt='undefined'; 14552370 event_code 1163412); rconfig 118491 had event_selection and event_group_selection both NULL with event_hierarchy_master_tmplt {"1":"PT",...,"6":"EVENT_GROUP"}; canonical shape sampled from rconfig 1245 [{"name":"CommentEventGroup-UId04012026_031253 (673697)","id":673697}] and 2305 (id as string); empty-case-series excluded via ex_rconfig 231187/236840/230881 holding 22/3/1 single_case_alert rows with pvr_case_series_id 3743427/4228741/3741873; status census showed 0 ERROR rows with is_adhoc_dm=true and 13 GENERATING, which is exactly the misleading picture. Fail-first: reverting only the domain file gave '6 tests completed, 5 failed' with 'parsed instanceof Map ... false ... [[name:Malaria (EG), id:1880511]] (java.util.ArrayList)'. The 'worked in 712' claim was disproved by 'git merge-base --is-ancestor d9c262bb46 origin/release_7.1.2' succeeding (also 7.1.3/7.5/7.6). Also reconfirmed on this branch: compileTestGroovy is blocked at HEAD by TWO pre-existing duplicates - com.rxlogix.user.GroupControllerSpec (03013580a2 vs 28c2373146) and orderQueryFieldsMap() at unit/com/rxlogix/AlertServiceSpec.groovy:354/515 (0ad0701e5f) - discover them in a loop, move them aside to run a targeted spec, and restore.

---

## 'SMTP is sending individual mails instead of one' -> origin is a caller that loops .each and passes a single-element toAddress; EmailService.sendNotifyingEmails emits exactly ONE message per element of toAddress, so the fix is to hand it the whole recipient list - and the correct twin usually already exists in the same method's else branch   <!-- learned:individual-mails-instead-of-one-origin-is-a-caller-loop-not- -->
_Learned from PVS-103350 · 2026-09-10 · confidence 0.92 · route A_

**Applies when:** A ticket says a mail/notification is being sent individually per user when one mail is expected (or vice versa); a ticket compares mail behaviour between two alert types ('ICR shall behave like aggregate alert'); a ticket blames 'the SMTP server' for message COUNT or for the To/recipient list; a mail arrives with one recipient where a user GROUP was assigned; before hunting a mail-server, grails.mail or mail-plugin configuration issue for a recipient-batching symptom; and proactively when reviewing any new send*Email / sendEmailSingleNotification / sendNotificationEmail call site in pvsignal, or when an empty email_log tempts you to conclude no mail was sent.

Any PVS ticket of the form 'individual mails are sent where a single mail is expected' (or the reverse) is a CALLER-SHAPE bug, never an SMTP, mail-plugin or mail-config bug. The mechanism: EmailService.sendNotifyingEmails is reached via methodMissing for any send*Email name, and it resolves args['toAddress'] by Groovy's spread-subscript over the argument array - so args['toAddress'] is a ONE-element list wrapping whatever the caller passed (this is why the surrounding code writes args['title'][0] and args['currentMS'][0]). It then does address.each { sendEmailHtml(it.flatten(), ...) }, i.e. exactly ONE SMTP message per element of toAddress. Therefore: passing the full List<String> of recipients => one mail with everyone in To; calling the composer N times with [oneEmail] => N mails. sendEmailSingleNotification is a thin composer that forwards toAddress straight through, so the message count is decided purely by the call site. Four practical consequences. (a) When you see a symptom of 'too many mails', grep the caller for '.each {' wrapped around a send*/mailHandler* call rather than reading the mail plugin or the SMTP config. (b) Check the SAME method's other branches before designing a fix - the canonical instance had the correct one-call-with-full-list form sitting in its own else branch, so the fix was to delete the loop, not to invent batching; an asymmetry this narrow (one branch of one method disagreeing with its sibling) is the usual shape. (c) Watch the status/type gate that selects the branch: the defect was gated on executionStatus == COMPLETED, so the SAME alert type behaved correctly when the execution FAILED - a tester or engineer reproducing with a failing alert sees no bug, and a 'failed to execute' screenshot is therefore not a valid control for a success-path mail bug. (d) Use userService.getRecipientsList(domain) (returns List<String> emails) rather than getUserListFromAssignToGroup(domain) (returns List<User>) when you only need addresses - both resolve the identical member set via UserGroupService.fetchUserListForGroup with the same enabled-filter and sort, so swapping loses no recipient, and a trailing ?.findAll() reproduces any old 'if (user.email)' guard. Two further traps worth knowing. FIRST, these mails are often UNPROVABLE from data or logs: a send path that passes 'allowNotification': true sets rmmNotification=false in sendNotifyingEmails and skips logMail entirely, so alert-execution mails never reach email_log or inbox_log - do not conclude 'no mails were sent' from an empty email_log, and expect the only runtime trace to be the '>>>>>>>>>>>>>>> Sending email to : ' log line. SECOND, collapsing per-member mails into one puts every group member's address in the To header (sendMail binds 'to targets', not bcc), mutually visible where individual mails disclosed nothing - flag that for human review as a PII/disclosure decision even when the ticket explicitly asks for the single mail.

**Evidence (PVS-103350):** PVS-103350 on fdr-custom, Route A (Postgres live; SSH log tail returned 'error: ssh/log query timed out' at 168h/6h/2h, so no log evidence). Mechanism line-verified at HEAD c1b4b82c4f: methodMissing at EmailService.groovy:37-41 routing any send*Email to sendNotifyingEmails:43-77, whose 'address.each { ... sendEmailHtml(it.flatten(), title, type, args['map']) }' is the one-message-per-element loop, with the spread-subscript idiom visible in the neighbouring args['title'][0] / args['inboxType'].join(',') / args['currentMS'][0] / args['allowNotification'] == [true]; the composer forwarding toAddress verbatim via sendNotificationEmail(['toAddress': toAddress, ...]) at :370; 'to targets' (not bcc) in sendMail at :118-121; and rmmNotification=false suppressing logMail at :49 for the 'allowNotification': true execution-mail path. The defect and its correct twin sat 2 lines apart in sendEmailNotification (pre-fix :240-259): the ICR branch looped 'getUserListFromAssignToGroup(executedConfiguration).each { User user -> ... sendEmailSingleNotification(..., [user.email], totalCases) }' while its own else branch already did 'getRecipientsList(...)' then ONE sendEmailSingleNotification with the full list - and the branch gate 'type == SINGLE_CASE_ALERT && executionStatus == COMPLETED' is why ICR FAILURE mails were already single. Recipient equivalence checked at UserService.groovy:803-809 -> UserGroupService.groovy:43-47 and :85-87. Ticket attachments confirmed the asymmetry for the SAME group 'All Users': image-20260810-114054.png (ICR) one address in To, image-20260810-114105.png (aggregate) the whole group in one message. Live Postgres quantified it: ex_rconfig has 149 group-assigned 'Single Case Alert' execs, and joining groups/user_group_mapping/pvuser (enabled, email NOT NULL) gives group id 2 'All Users' = 80 mailable members across 90 ICR execs, i.e. 80 SMTP messages per completed run. Fail-first proof by executing the real method with only EmailService.groovy reverted: '2 tests completed, 1 failed' with 'dispatchedMails.size() == 1 | 3 false' and [[toAddress:[first.user@fake.com], totalCases:7], [toAddress:[second.user@fake.com], ...], [toAddress:[third.user@fake.com], ...]]; post-fix tests=2 failures=0. Also newly recorded on this branch: EmailServiceSpec is broken at HEAD untouched ('2 tests completed, 2 failed', both dying in setup() at :45-46 with 'IllegalStateException: Either class [com.rxlogix.config.Disposition] is not a domain class' because it implements ServiceUnitTest<EmailService> but not DataTest) - so add a NEW spec with ServiceUnitTest + DataTest instead of editing that setup; and the two previously-recorded compileTestGroovy blockers are both still present here (duplicate com.rxlogix.user.GroupControllerSpec, and duplicate orderQueryFieldsMap() at unit/com/rxlogix/AlertServiceSpec.groovy:354/515).

---

## Grid column blank but the row's own popup shows the data -> the two read different stores bridged by a surrogate identity table that holds duplicate rows, and the resolvers pick different members   <!-- learned:grid-blank-popup-populated-duplicate-identity-row-fracture -->
_Learned from PVS-104276 · 2026-09-15 · confidence 0.88 · route A_

**Applies when:** Any ticket where a grid/list column is blank, empty or 'not displaying' while the same value IS visible in that row's popup, detail dialog, or export; any 'X module is not working properly in review screen' report comparing two views of the same record; before concluding a blank grid column is missing data, an external-source problem, or a frontend/renderer bug; and proactively when reviewing any code that resolves a surrogate identity row by findBy.../first-match, or that builds a keyed index from a list that can contain duplicates.

When a PVS review grid shows a column empty while the popup/detail dialog for that same row shows the values, do not chase the grid renderer or the backend column spec. Ask which STORE each side reads. The recurring PVS shape is that the dialog talks to an external service keyed by business attributes (PVCC categories: tenant, productId, ptCode, smq, prodHierarchyId, eventHierarchyId - see CommonTagService.getQuantitativeAlertCategories) while the grid reads a LOCAL MIRROR keyed by a surrogate identity row id (PVS_GLOBAL_TAG.global_id -> GLOBAL_PRODUCT_EVENT). The dialog is therefore immune to identity-row problems and the grid is not, which is exactly why they disagree - and it means the popup is NOT evidence that the grid's data exists under the grid's key. The defect is that the surrogate identity table has no unique constraint and accumulates duplicate rows per business key, so the alert's FK and the mirrored child rows land on different members of the same family. Three force multipliers. (a) It is provable read-only with no repro: group the identity table by its business key having count(*)>1, then for the reported execution count alerts whose child rows sit on their OWN id versus only on a SIBLING id - a split like 15 own / 225 sibling-only out of 247 settles it instantly, and the count of alerts with no visible value often equals the 'filtered from N entries' number in the reporter's screenshot. (b) Look for OPPOSITE TIE-BREAKS rather than one bad line: the same duplicated list was indexed with putIfAbsent (first wins) in one setter and collectEntries (last wins) in its sibling setter, with a third site using findBy... (arbitrary) - grep every builder of the same map and diff their collision behaviour. Note the two resolvers are often reached from different alert types (the regular aggregate path writes the mirror, the adhoc/on-demand path sets the alert FK), so the bug only shows on one screen. (c) FIX THE READ SIDE TOO, not just resolution: aligning generation only helps future runs, while the rows already in the field stay broken - expand the requested id to its whole family at read time and map results back to the id the row carries, gating the expansion on the domain and short-circuiting to the original code path when nothing spans more than one row. Two traps: the identity table may have ONLY a PK index (so any lookup by business key seq-scans millions of rows - add the composite index with the fix), and a unique constraint cannot ship in the same change because the existing duplicates must be merged first.

**Evidence (PVS-104276):** PVS-104276 on fdr-custom, Route A live Postgres. Line-verified at release_7.1.3 HEAD 92f2d2b788: popup path CommonTagRestController.getQuanAlertCategories:31 -> CommonTagService.getQuantitativeAlertCategories:1435 (globalLevelParams = tenantId,productId,ptCode,smq,prodHierarchyId,eventHierarchyId) -> getTagData:366 posting to Holders.config.pvcc.api.url, i.e. GPE-id independent; grid path AggregateOnDemandAlertService:664 getAllGlobalTags(agaList.collect{it.globalIdentityId}) with the join at :766 globalTagMap.getOrDefault(aga.globalIdentityId, []); alert FK set at AggregateOnDemandAlertService:267 via dataObjectService.getGlobalProductEvent (alertGlobalProductEventIndex, built by collectEntries = LAST wins) while the mirror is written at AggregateCaseAlertService:5448/5473 via getGlobalProductEventList (alertGlobalProductEventIndexMap, built by putIfAbsent = FIRST wins), and PvsGlobalTagService.fetchGlobalId:278 used findByProductEventCombAndProductKeyIdAndEventKeyId (arbitrary). Duplicates originate at AggregateCaseAlertService.fetchNewProductEvent, which filtered pec only against rows already in the DB and never against itself, while fetchPECfromdata:4129 appends one entry per alert-data row per datasource. Live data: global_product_event 1,638,523 rows, 128,108 duplicate families (59,140 of size 5, 65,449 of size 2, 331 with perfectly consecutive ids = same-batch inserts), and only a PK index on the table. Reported exec_configuration_id 246116 = 247 agg_on_demand_alert rows (matches 'Showing 1 to 50 of 247 entries'): 15 alerts have tags on their own global_identity_id, 225 only on a sibling, 240 have them on the min-id member while only 14 alerts point there; 247-15=232 equals the 'filtered from 247 total entries' count in attachment image-20260902-094146.png. Alert 832399 -> GPE 1411032 (0 tags) while GPE 16523 (same '6363-10003569-null'/200/11) holds 'Age Group'/'Child' and 'Requires Review' - the exact two rows in that popup screenshot. Fix verified: fail-first revert of PvsGlobalTagService.groovy gives '34 tests completed, 1 failed'-style failures on the 4 new tests with pre-fix output globalId:2 vs alert row id 3; 34/34 green after; live replay of the healed resolution over exec 246116 raises visible categories 15/247 -> 240/247. Pre-existing blockers on this branch, confirmed identical at clean HEAD and NOT caused by the fix: AggregateCaseAlertServiceSpec 48 failures, DataObjectServiceSpec 3 caseTagMap failures. Also note getAllGlobalTags cannot be driven end-to-end under DataTest because its criteria calls resultTransformer(ALIAS_TO_ENTITY_MAP), unsupported by the simple GORM datastore (and executeQuery/HQL is unsupported too) - stub PvsGlobalTag.metaClass.static.createCriteria for that one test and use criteria projections, not HQL, in the production helper.

---

## A merged pvs-ng fix that still fails -> the flag it branches on has NO producer in pvsignal; grep the flag name across BOTH repos before trusting any prior PR   <!-- learned:frontend-feature-flag-with-no-backend-producer-dead-merged-f -->
_Learned from PVS-104410 · 2026-09-15 · confidence 0.88 · route A_

**Applies when:** Any ticket that was rejected, reworked or reopened despite an existing MERGED PR in pvs-ng; any prior-attempt diff that introduces `if (this.detailsConfig?.isSomething)` or reads a new key off an `any`-typed config blob; any 'works for client A but not client B' display-format bug where the discriminator must be the safety source; any need to detect LSMV/LSDB, or to add an environment-level boolean that an Angular screen must see; and whenever you must prove a DataTables cell-rendering bug on a branch whose ng specs will not compile.

When a ticket is rejected/reworked after a pvs-ng PR was already MERGED, and that PR's diff gates its new behaviour on a detailsConfig/appConfig property (this.detailsConfig?.isXyz), the first check is not the logic - it is whether anything produces the property. Run `grep -ri <flagname>` over pvsignal AND pvs-ng: a single hit (the consumer itself) proves the merged branch is dead code and production behaviour never changed, which is the whole explanation for the rejection. This is invisible to compiler and reviewer because detailsConfig is typed `any` (declared `public detailsConfig: any = null`, fed straight from `response.data` of the screen's fetchAlertDetails), so an undefined key is silently falsy rather than a type error. To close the loop, find the screen's config producer by following the handler service's getDetailsConfig() URL to its Grails action (ICR -> singleCaseAlertRest/fetchAlertDetails -> SingleCaseAlertRestController, whose `Map dataMap = [...]` literal is where isPVCM/isJader/isCaseVersion/isCaseSeries live) and add the key there; environment-shaped booleans are resolved once at boot into dataObjectService's datasource map via RefreshConfigurationService.populateValueInDataSourceMap (BootStrap.groovy:241) and read back with dataObjectService.getDataSourceMap(Constants.DbDataSource.X), which returns false for an unset key - so a missing producer degrades to 'feature off' rather than crashing. Two reusable specifics fall out. FIRST, the PVS-wide discriminator for LSMV/LSDB safety sources is PVR_ETL_CONSTANTS on the pva datasource: ETL_KEY='IS_SOURCE_LSMV', SOURCE_ID=1, ETL_VALUE='1'; the key is seeded per client, so an ABSENT row (not a '0' row) is the normal non-LSMV state and must default to false - the same table also holds SOURCE_TYPE per SOURCE_ID (1=ARGUS, 2=PVCM). Place a new lookup BEFORE the existing SOURCE_TYPE block in populateValueInDataSourceMap and give it its own try/catch: that block does `Holders.config.signal.datasource.list.contains(...)` and NPEs when the config is unset, and the shared outer catch would silently swallow anything sequenced after it. SECOND, for a symptom that lives in a DataTables createdCell you can prove reproduction and repair with no browser, no repro and no working spec suite: slice the exact source lines out of the .ts file, eval them with `this.` rebound to a stub, and drive them with the values visible in the ticket's screenshots - matching the reported strings byte-for-byte is far stronger evidence than a paraphrased re-implementation, and it also lets you demonstrate that the OTHER branch (the earlier client's fix you must not regress) still behaves.

**Evidence (PVS-104410):** PVS-104410 on JnJ 7.1.3.1. pvs-ng#1401 (MERGED, review CHANGES_REQUESTED) added the `if (this.detailsConfig?.isLSMV)` branch at alert-details.component.ts:656-661, yet `grep -ri lsmv` over pvsignal returned ZERO hits and over pvs-ng returned exactly one - the consumer - proving the merged fix was inert; detailsConfig is `public detailsConfig: any = null` at :123, fed by individual-alert-details-handler.service.ts:241-249 from singleCaseAlertRest/fetchAlertDetails, whose `Map dataMap = [...]` (SingleCaseAlertRestController.groovy:284-371, isPVCM at :362) had no isLSMV key. customCaseNumberRenderer is emitted only by SingleCaseAlertRestService.getCustomFields:657, so the blast radius is the ICR grid alone. Live read-only Oracle on an internal env: PVR_DB_APP.PVR_ETL_CONSTANTS = (SOURCE_ID NUMBER, ETL_KEY VARCHAR2, ETL_VALUE VARCHAR2) and the IS_SOURCE_LSMV row is ABSENT while SOURCE_TYPE returns (1,'ARGUS'),(2,'PVCM') - which is why the default had to be 'missing row => false' (matching the PVD team's NO_DATA_FOUND -> '0' snippet in the ticket). Reproduction with zero repro access: eval'ing lines 656-661 verbatim with isLSMV undefined produced '20160113629 (4)(5)', '20170221359 (10)(11)', '20220859031 (15)(16)', '20221227210 (5)(6)', '20230356702 (10)(11)', '20230830111 (3)(4)' - identical to attachment image-20260909-102225.png - and with isLSMV true produced the six correct strings, while 'EU-EC-1234(2019)'+fu3 -> 'EU-EC-1234(2019)(3)' showed the earlier EMA fix was preserved. Fix verified by unit.com.rxlogix.RefreshConfigurationServiceSpec: 6 tests / 0 failures, fail-first 6/6 FAILED with only RefreshConfigurationService.groovy reverted. Test-infra notes for this branch: compileTestGroovy is CLEAN on release_7.1.3.1 (unlike 7.5/7.6 and 7.1.3, which carry duplicate-spec blockers), a @Transactional Grails service under ServiceUnitTest throws 'No GORM implementations configured' until you also implement DataTest, and an in-memory HSQLDB JDBCDataSource (hsqldb is a testImplementation dep; h2 is excluded repo-wide) lets a spec exercise a real groovy.sql.Sql query end to end.

---

## Grid/advanced filter 'system error + stuck grid' on a value containing $, quote or backslash -> the filter condition is COMPILED Groovy source; origin is the per-branch interpolation in AdvancedFilterService.generateCriteria, and post-hoc regex clean-up in AlertService re-breaks already-escaped values   <!-- learned:filter-values-compiled-as-groovy-source-escape-once-at-emit -->
_Learned from PVS-104727 · 2026-09-22 · confidence 0.92 · route A_

**Applies when:** Any PVS ticket reporting a system/admin error, a 500, or a stuck grid when applying a column filter or advanced filter — especially when the selected value contains $, an apostrophe, a double quote or a backslash, and most especially for placeholder-looking values from the mart such as IME$DME; any ticket mentioning MissingPropertyException or 'No such property' from a filter or export; any 'filtering works on column A but errors on column B' report; before blaming the frontend, the grid renderer, the mart data or an external source for a filter that errors; and proactively when reviewing a new filter column, any edit to AdvancedFilterService.generateCriteria, or any regex that post-processes generated criteria text.

PVS does not bind filter values — it builds each grid/advanced filter condition as Groovy SOURCE text (AdvancedFilterService.createAdvancedFilterCriteria -> generateCriteria) which AlertService then hands to GroovyEvaluator.evaluate to compile and run. So any stored value containing $, a single or double quote, or a backslash is a COMPILE-TIME surface, and the two failure modes look different: a $ followed by a letter becomes a GString property reference and fails at RUN time with MissingPropertyException: No such property: <word after the $> (e.g. IME$DME -> 'No such property: DME'), while a bare double quote fails at PARSE time with MultipleCompilationErrorsException. Both surface to the user as an admin/500 page plus a grid whose DataTables processing spinner never clears. Localize by branch, not by column: generateCriteria is one long if/else chain and the branches disagree — the CLOB, new-count, disposition, priority and Assigned To branches call escapeSpecialCharactersGroovyCriteria, but the integrated-source branch (integratedReviewColumn: the (E)/(F)/(VA)/(VG)/(J) columns), the tag branch (tags/subTags/currentRun) and the three sub-group branches interpolated the raw value. So 'this column errors but that one is fine' is expected and is the fastest way to find the defective branch; diff the branches against each other before anything else. Two traps. FIRST, escaping the branch is NOT sufficient on the column-filter path: AlertService.generateColumnAdvancedFilter used to re-process the finished source with two regex passes, and the backslash-doubling pass turned an already-escaped \$ into \\$ — a literal backslash followed by LIVE interpolation — so a correctly escaped value failed with the identical error. Any 'clean-up' regex that runs over generated code after it is built will fight the escaper; escape once, at emit, and delete the downstream passes. SECOND, adding backslash to the shared escaper has a known collision: the CLOB branch pre-encodes real newlines for caseClassification, and if that pre-encoding runs BEFORE the escaper its literal \n gets doubled to \\n and the filter matches backslash-n instead of a newline. The correct order is escape first, then map the escaper's own \r\n back to \n for that field. Finally, this class is fully provable with no UI and no working spec suite: slice the method source out of the .groovy file (or out of `git show HEAD:<path>`), eval it, and compile the emitted condition with new GroovyShell(new Binding([:])).parse(...).run() against a delegate that has methodMissing but no propertyMissing — the delegate MUST NOT be an Expando or a map coercion, since those silently return null for the unknown property and hide the exact bug you are trying to reproduce.

**Evidence (PVS-104727):** PVS-104727 on fdr-custom, Route A live Postgres. Data: SELECT (evdas_columns::json ->> 'dmeImeEvdas'), count(*) FROM pvs_web_app.agg_alert GROUP BY 1 -> 'IME$DME' 315 rows (with 'IME' 65694, 'IME/DME' 4874, 'DME' 1092), sitting on integrated EVDAS executions via ex_rconfig (e.g. 18507 'IntegratedAlert-UId13012026_115459'). Line-verified at release_7.1.3.1 HEAD c3c45a8243: dmeImeEvdas declared 'IME/DME (E)' at grails-app/conf/application.groovy:1721; member of AdvancedFilterService.integratedReviewColumn:170; the unescaped branch at AdvancedFilterService.groovy:590 emitting \"${formatValue(expressionObj.value)}\", with the unescaped tag branch at :562 and the three sub-group branches at :579/:583/:587, against escaped siblings at :557/:596/:604/:610; the helper's character class /["'$]/ at :642 (no backslash); the clean-up passes at AlertService.groovy:7010-7021 and the column-filter entry point generateColumnAdvancedFilter at :6989 feeding GroovyEvaluator.evaluate (grails-app/services/com/rxlogix/signal/GroovyEvaluator.groovy, GroovyShell.parse + script.run()). Behavioural proof on real groovy-3.0.23 with source sliced verbatim from the repo and from `git show HEAD:`: HEAD condition -> 'MissingPropertyException: No such property: DME'; ALREADY-escaped condition + the two HEAD clean-up passes -> the same error; both removed -> 'OK -> [IME$DME]'; value a$b\c"d'e -> MultipleCompilationErrorsException at HEAD, OK after. The Expando trap was hit and confirmed: a first harness using an Expando delegate returned 'IMEnull' instead of throwing, masking the bug entirely. Fail-first: reverting only AdvancedFilterService.groovy takes AdvancedFilterServiceSpec from 15 to 27 failures (12 of the 21 new tests), all 21 green with the fix. Regression check by failing-test-NAME set-diff on AlertServiceSpec: 70 failures at HEAD vs 68 after, zero new. The caseClassification ordering collision is real and pre-recorded: commit 35d543f23c on release_7.5 ('keep caseClassification newlines intact after backslash escaping') is the same fix for the same collision, and had to be ported here as a direct consequence of adding backslash to the escaper. Branch note: compileTestGroovy is CLEAN on release_7.1.3.1, unlike 7.5/7.6/7.1.3; and Groovy rejects methodMissing on a STATIC INNER class ('a synthetic version is added during compilation for the purpose of outer class delegation') — declare such a recorder as a top-level class in the spec file.

---

## Advanced-filter / dropdown option list empty while the grid shows the value -> a cache getter with no DB fallback, gated on a boot-time flag that ships FALSE in APP_CONFIG_PVS.csv   <!-- learned:empty-dropdown-cache-only-getter-with-default-off-warmup-fla -->
_Learned from PVS-104289 · 2026-09-22 · confidence 0.88 · route B_

**Applies when:** Any ticket reporting that a dropdown, typeahead, filter operand list or option set is empty / 'No items found' / 'values not available' while the underlying grid, export or detail view shows those very values; any 'not reproducible in internal' that becomes reproducible at a client (the client has the perf-tuning flag off); any RCA blaming an empty cache; before classifying a missing-values report as a configuration issue or an external data problem; and proactively when reviewing any new getCache(...).get(key) that feeds a user-visible list, or any new prepare*() added to CacheService.initCache() behind an if (Holders.config.<flag>) guard.

When a PVS filter or dropdown offers no options although the same value is plainly visible in the grid behind it, and there is no error, no toast and no log line, do not chase the Angular component or the grid spec: look for a backend getter that reads a Hazelcast cache and nothing else. The canonical shape is CacheService.getPossibleValuesByKey -> getCache(NAME).get(key), whose only writer is a prepare*() method called from initCache() inside a config guard. Three things make this class of bug long-lived. FIRST, the guard's config key routinely ships FALSE: the shipped defaults for PVS live in grails-app/conf/APP_CONFIG_PVS.csv (one row per key, column 2 is the default), NOT in application.groovy — so before accepting 'the customer misconfigured it', grep the CSV, because 'prepare.possible.values.cache,false' means the DEFAULT configuration is the broken one and it is a product bug, not a config issue. SECOND, a cache miss is indistinguishable from 'no such value': the getter returns null, the formatter (formatDataForAdvancedFilter) iterates null into an empty list, and the user sees 'No items found' with zero diagnostics — so absence of a log line is expected and proves nothing. THIRD, only the fields listed in the advancedFilter.possible.values.map config (country, submitter) are cache-only; every other advanced-filter field is computed per request, which is exactly why 'filtering works on column A but not column B' and why the symptom looks field-specific rather than structural. Fix in the getter, not the caller, so all consumers (rest service + both controllers) are covered at once, and share ONE load method between the boot-time population and the lazy fallback so the eager and lazy queries cannot drift; also collapse any duplicated cache-key derivation (the country -> derived_country rename was repeated in the writer and the reader) so the write key and read key stay in lockstep. Two pvsignal test-infra facts fall out: many cache/alert specs including CacheServiceSpec and PvsAlertTagServiceSpec are @Ignore'd at CLASS level, so adding a feature method there runs nothing — create a new spec instead; and you cannot stub hazelcastService.getMap with a LinkedHashMap because it is declared to return com.rxlogix.util.WrapperMap (you get 'Cannot cast object {} ... to class WrapperMap'), so stub the seam one level up with service.metaClass.getCache = { String name -> aPlainMap } and metaClass-stub the public DB-read method, which avoids mocking SingleCaseAlert (a GroovyInterceptable, @CollectionSnapshotAudit domain) under DataTest entirely.

**Evidence (PVS-104289):** PVS-104289 on release_7.1.3.1 HEAD c3c45a8243, Route B (no envs.yml on the box, so no LB DB/log access). Line-verified: CacheService.getPossibleValuesByKey:1774 was a bare getCache(CACHE_NAME_ADVANCED_FILTER_COLUMNS).get(key); its only writer prepareAdvancedFilterPossibleValues:1730 is called from initCache() at :173-176 behind 'if (Holders.config.prepare.possible.values.cache)'; that key ships false at grails-app/conf/APP_CONFIG_PVS.csv:1590, and advancedFilter.possible.values.map = {"country":"country","submitter":"submitter"} at APP_CONFIG_PVS.csv:18 is the exact set of cache-only fields. Consumer path traced end to end: pvs-ng/src/app/shared/services/advanced-filter.service.ts:117 -> SingleCaseAlertRestController.fetchPossibleValues:525 -> SingleCaseAlertRestService.groovy:152 -> the getter, with formatDataForAdvancedFilter at SingleCaseAlertRestService:224 iterating the null into []. The same getter also serves SingleCaseAlertController:2950 and SingleOnDemandAlertController:356. Attachments proved the symptom pair: image-20260902-105032.png shows 5 ICR rows with Case Country=CHINA ('filtered from 2,016 total entries'), image-20260902-105103.png and image-20260911-054937.png show the Add New Filter dialog answering 'No items found' for CHINA/ch on that same screen; image-20260915-053230.png shows 'Prepare Possible Caches' = true in PV Admin, after which the tester confirmed resolution on 15-Sep. Fail-first with only CacheService.groovy reverted: the new unit.com.rxlogix.cache.AdvancedFilterPossibleValuesSpec ran 7 tests / 6 failed, every failure reading 'values as Set == [...] | null false'; 7/0 after the fix. No regression: SingleCaseAlertRestServiceSpec is tests=32 failures=16 at clean HEAD and identical (same failing test-name set, empty diff) with the fix. Test-infra facts hit directly in this run: the first spec attempt died with 'Cannot cast object {} with class LinkedHashMap to class com.rxlogix.util.WrapperMap' from stubbing hazelcastService.getMap, and CacheServiceSpec/PvsAlertTagServiceSpec are both class-level @Ignore. compileTestGroovy is clean on release_7.1.3.1, consistent with the earlier PVS-104410 note.

---

## Grid cell blank but the column's own filter dropdown lists the value -> the value is a tag-like literal hitting [innerHTML]; the origin is the backend column spec's missing renderFunction, and the consuming renderer may live on a DIFFERENT release branch than the ticket's fixVersion   <!-- learned:renderer-name-contract-consumer-on-a-different-release-line -->
_Learned from PVS-104287 · 2026-09-22 · confidence 0.88 · route B_

**Applies when:** Any ticket where a grid column is blank/empty while that column's own filter dropdown, export, or detail screen shows the value; any report mentioning '<UNCODED>', '<Unknown>' or another angle-bracketed dictionary placeholder; any ticket bounced back to BE with 'we only need renderFunction X in the fetchFieldSpecification API'; any ticket still open despite a MERGED pvs-ng PR (check the merge's branch against the Jira fixVersion before anything else); and proactively when adding a renderFunction to a Grails column spec or a case to the pvs-ng renderer switch.

When a PVS grid column renders blank while the SAME column's filter panel lists a value for it, stop before blaming missing data or the backend query: the filter list is built through textContent and the cell through an [innerHTML] binding, so that pair inside one screenshot is a self-contained control proving the value is present and the defect is in rendering. The values that do this are tag-like literals from the safety source — Argus's uncoded-product placeholder '<UNCODED>' above all — which the browser parses into an unknown empty element (verify in DevTools: the <td> contains <uncoded></uncoded>, not nothing). The ORIGIN is not the Angular component: it is the backend column spec, because pvs-ng's mapColumnsFromAPI is server-driven and a column with isElipsis:true but no renderFunction falls through to EllipsisPopoverComponent, which binds [innerHTML]. Fix by emitting a renderFunction from the Grails field-spec builder (SingleCaseAlertRestService.getCustomFields for ICR; AggregateCaseAlertRestService for aggregate). Three force multipliers. (a) Escape with a textContent round-trip (div.textContent = v; return div.innerHTML), NOT DomSanitizer.sanitize — the sanitizer strips the unknown tag and a tag-only string like '<UNCODED>' sanitizes to the empty string, reproducing the exact bug you are fixing. (b) CHECK WHICH BRANCH THE CONSUMER IS ON. renderFunction is a stringly-typed cross-repo contract with nothing verifying both ends exist, and pvs-ng release branches do not map 1:1 onto pvsignal's — a merged pvs-ng PR may sit on release_7.5 while the ticket's Jira fixVersion is 7.1.4, whose frontend line is pvs-ng release_7.1.3.1 (pvs-ng has no 7.1.4 branch at all). Always run `grep -r <rendererName>` over BOTH repos and over the specific target branch via `git grep <name> origin/<branch>`, and read the Jira fixVersion rather than assuming the worktree branch is the whole story. (c) On the older line the renderFunction switch's `default:` is a bare `return col` with no isElipsis fallback, so shipping the backend flag to a frontend that lacks the case is strictly WORSE than doing nothing: the cell stays blank and the column also loses its ellipsis popover. Either port the consumer in the same change or do not emit the flag. Finally, when pvs-ng has no node_modules and no run-spec.sh (common on these boxes), you can still prove a createdCell/innerHTML defect with zero install: slice the renderer helper out of the .ts file with a regex, rebind `this` with Function.prototype.call, and run it in headless Google Chrome (--headless --dump-dom on a file:// URL) — real DOM parsing semantics, and matching the ticket screenshot's values byte-for-byte is far stronger evidence than a re-implementation.

**Evidence (PVS-104287):** PVS-104287, fixVersion 7.1.4, pvsignal worktree c3c45a8243 (== origin/release_7.1.4). Origin line-verified: SingleCaseAlertRestService.groovy:555 case 'productName' emitted only a filter; productName is in ELLIPSIS_FIELDS at :42 so isElipsis:true is set at :653. Fail-first printed the served map verbatim — [name:productName, data:productName, title:Product Name, visible:true, showDefault:true, className:col-min-180 col-max-180, filter:[isEnabled:true, type:TEXT, ...], isSecondary:false, isElipsis:true] — renderFunction null. Symptom at pvs-ng ellipsis-popover.component.ts:13, reached via alert-details.component.ts:674 `else if (col.isElipsis)`. Branch-line trap confirmed: pvs-ng PR #1398 merged as af52b968 and `git branch -r --contains af52b968` returned ONLY origin/release_7.5, origin/release_7.5_dev, origin/7.5_merger_v1 and four bug/* branches — while `git grep plainTextRenderer origin/release_7.1.3.1` and `origin/release_7.1.3` both returned zero, and pvs-ng has no release_7.1.4 branch; `grep -rn plainTextRenderer` over all of pvsignal also returned zero, so the producer never existed anywhere. The `default: return col` with no isElipsis fallback is at alert-details.component.ts:666-667 on the 7.1.x line (the 7.5 merge added the fallback). Browser proof with source sliced verbatim and run in headless Chrome: '<UNCODED>' -> innerHTML '<uncoded></uncoded>', querySelectorAll('*') = ['UNCODED'], textContent '' pre-fix; '&lt;UNCODED&gt;' -> textContent '<UNCODED>' post-fix; control 'Paracetamol M Marketed Drug 12345 ES' identical both ways. Backend fail-first: 17 failures with only the service reverted vs 16 with the fix, failing-set diff = one fixed / zero new. Env notes for this box: pvs_bug_factory Route A is dead here (no envs.yml, pyyaml missing from every python3), pvs-ng has NO node_modules and no run-spec.sh so ng test cannot run at all, and the suite is additionally broken at HEAD by a committed merge-conflict marker at src/app/signal/components/signal-form/signal-form.component.spec.ts:3 and :26 (the runbook names signal.component.spec.ts — the file has since moved). SingleCaseAlertRestServiceSpec has no package declaration, so the gradle filter is `--tests SingleCaseAlertRestServiceSpec`, NOT com.rxlogix.SingleCaseAlertRestServiceSpec (that spelling fails with 'No tests found for given includes' after a 3-minute compile); its 16 baseline failures are all 'Cannot invoke method cleanClassName() on null object' from an unmocked aggregateCaseAlertRestService.

---

## GTT populated then read by a proc must share ONE session — `new Sql(pooledDataSource)` silently splits them; and a count-triple UT on the proc decides DB-vs-app ownership   <!-- learned:session-scoped-gtt-through-pooled-datasource -->
_Learned from PVS-103883 · 2026-09-22 · confidence 0.85 · route B_

**Applies when:** A grid/screen shows cases but the generated analysis/Spotfire file or saved case series does not; any aggregate alert case-series or report-generation ticket on the pva datasource; any ticket bounced between the app team and the DB team over who owns a missing-rows defect; any ORA-17041 / 'Found N parameter placeholders but supplied with M' on a PKG_PVS_* call (check the branch from the stack line before fixing); and proactively whenever reviewing code that inserts into GTT_FILTER_KEY_VALUES / GTT_REPORT_INPUT_PARAMS and then calls a PL/SQL package, or any new `new Sql(signalDataSourceService.getDataSource(...))`.

Two reusable facts from the aggregate case-series / analysis-file path. FIRST, ownership triage: when an aggregate alert's Data Analysis (Spotfire) file is blank or short of cases while the Case Series screen shows them, do not start in Grails. The saved series comes straight from PKG_PVS_ALERT_EXECUTION.P_GET_QUANT_CASE_SERIES_NEW/_CUM, which takes only (pi_execution_id IN, po_case_series_* OUT SYS_REFCURSOR) — so the procedure can be driven with NO application on the path, and the count triple settles ownership in one query: BULK COLLECT the cursor into gtt_pvs_common and compare `count(distinct ud_number_2)` against `count(distinct case_id) from pvs_case_drill_down where execution_id = X and DATE_RANGE_TYPE_FLAG = 1`, split by STUDY_FLAG. If returned = total − study, the rows are being dropped inside the PL/SQL (P_CASE_DRILL_DOWN applies a CUMM_FLAG = 1 count-column filter even when p_report_generation = 1, and Study-only cases carry CUMM_FLAG = 0) — that is PVR_DB_APP / pvs_app_db, not pvsignal. Note these package bodies sit on the `pva` datasource in the PVR_DB_APP schema, so app-side 'fixes' can only paper over them. Also check the BRANCH before believing an app-side rejection: the ORA-17041 'Found 4 parameter placeholders but supplied with 3' on this proc exists only on release_7.5/7.6 (identify it by the stack line — AggregateCaseAlertService.groovy:5306 on 7.6 vs :4765 on 7.1.4) and is already fixed there; release_7.1.4 has emitted `(?,?)` since 2020. SECOND, the durable engineering rule: GTT_FILTER_KEY_VALUES / GTT_REPORT_INPUT_* are SESSION-SCOPED Oracle global temporary tables, so the statement that populates them and the procedure that reads them must run on ONE connection. groovy.sql.Sql constructed from a DataSource borrows and releases a fresh connection for EVERY statement (createConnection/closeResources in groovy-sql 3.0.23), so `new Sql(signalDataSourceService.getDataSource(ds)); sql.execute(gttSql); sql.call(proc)` writes the GTT on one session and reads it on another. The house idiom everywhere else is `new Sql(signalDataSourceService.getReportConnection(ds))` — a single java.sql.Connection closed in finally. tomcat-jdbc returns connections LIFO (FairBlockingQueue.offer → items.addFirst), so the second borrow usually gets the same connection when uncontended — which is exactly why this survives review and only misfires under concurrent load, producing a bug that 'works fine in the lower env'. When you see a GTT write followed by a proc call, check what the Sql was constructed from before anything else.

**Evidence (PVS-103883):** PVS-103883 on release_7.1.4 (HEAD c3c45a8243). Ownership half: the DB team's SQL Developer UT on PVR_DB_51_AFF_PVI, execution 59793, calling p_get_quant_case_series_new(pi_execution_id => 59793, po_case_series_new => l_cur) with no application on the path — before the package change REPORT_CASE_COUNT=2758 with TOTAL=3096 / STUDY=338 / NEW=2758 (2758 = 3096 − 338), after it 3096 (attachments image-20260902-080443.png and image-20260902-081150.png; open tabs PKG_PVS_CASE_DRILL_DOWN Body and PKG_PVS_ALERT_EXECUTION Body on PVR_DB_APP@CUSTOM_7.1.1); fixed in pvs_app_db#3141. Branch half: the ORA-17041 stack (image-20260902-081549.png) lands at AggregateCaseAlertService.groovy:5306 with `{call …P_GET_QUANT_CASE_SERIES_NEW(?,?,?,?)}`, whereas release_7.1.4 has SignalQueryHelper.groovy:4701 `(?,?)` and two bound args at AggregateCaseAlertService.groovy:4765-4768, blame 3a8ecd896b2 (2020); commit 880ff7c7c2 (PR pvsignal#20539) is reachable from origin/release_7.6 and that call site now binds two args. Session half: AggregateCaseAlertService.generateCaseVersionList:4748-4788 builds `new Sql(signalDataSourceService.getDataSource(selectedDataSource))` (pooled bean, SignalDataSourceService:25-31) and runs getGttInsertForAnalysis (SqlGenerationService:4158, KEY_ID 199 = product group, visible in the app log as `Insert into GTT_FILTER_KEY_VALUES (KEY_ID,CODE,TEXT) VALUES (199,2924193,'PG-PVS-103883')`) followed by the proc call; every sibling pins one Connection — AlertService.saveCaseSeriesInMart:11035 and pvreports ReportExecutorService:2747/3187/5077 (the last doing the identical KEY_ID 199 GTT block then `sql2.call("{call PKG_INBOUND_COMPLIANCE.P_MAIN}")`). Verified empirically against real groovy-sql 3.0.23 with a stub DataSource: HEAD shape → 'sessions used: 2, GTT rows in proc session: 0'; `sqlObj.cacheConnection { }` → 'sessions used: 1, GTT rows in proc session: 1'. LIFO return confirmed in tomcat-jdbc 9.0.119 FairBlockingQueue.offer ('we always add first, so that the most recently used object will be given out'); the pva pool runs initialSize/minIdle 30, maxActive 130 (application.groovy:367+). Same un-pinned shape also at ProductGroupService:47 (with a comment showing the single-Connection version was deliberately removed 'due to creating new connection not taking from pool') and CaseInfoService:2196. Route A was dead on this box: evidence check returned 'pyyaml not installed — Route A disabled' and no envs.yml match.

---

## Analysis-file 'Generate' click silently does nothing -> the button state and the backend duplicate check read different tables   <!-- learned:spotfire-generate-button-reenabled-but-pva-executor-dedupe-b -->
_Learned from PVS-103434 · 2026-09-23 · confidence 0.60 · route B_

**Applies when:** Any ticket saying Generate Analysis File / Data Analysis does nothing, never reaches Spotfire, or has no error; especially retries after an earlier failed Spotfire job, alerts configured with a Spotfire file at alert level, or reports that only the safety-DB (not FAERS/VAERS) file fails.

The PVS Data Analysis (Spotfire) dropdown decides 'Generate' vs 'in progress' from SPOTFIRE_JOB_INSTANCES (fetchAnalysisFileUrlCounts -> isSpotfireJobFailedForRange), but SpotfireService.executeSpotfireReport (the pva/safety-DB executor, which also serves the Vaccine file type) refuses to call Spotfire whenever a SPOTFIRE_NOTIFICATION_QUERY row exists for the file name. That row is only marked FAILED, never deleted, except at executionLevel 4/5 (resume during alert execution). So on a completed alert, a failed or missing file shows a clickable Generate button, but the click sets EX_STATUS.SPOTFIRE_EXECUTION_STATUS=ERROR and skips generate() without any message, while generateDataAnalysis still returns success. The FAERS/VigiBase/VAERS executors have no such check, so a 'only the safety-DB/Vaccine file fails' report points here. A second silent skip exists in generateCaseSeriesIfRequired: the last case-series step's boolean wins and saveCaseSeriesInMart returns false if even one case is not saved. Check both before blaming Spotfire or PVR.

**Evidence (PVS-103434):** SpotfireService.groovy HEAD 92f2d2b788 :1630-1634 (guard at executionLevel 4/5 only, from PVS-93039 7d8256133e), :224 (failed job marks the notification FAILED but keeps it), PVS-100556 1c55e8d7dc (button re-enabled from SpotfireJobInstances). Fail-first unit test: generate() invoked 0 times at HEAD vs 1 with the fix; full SpotfireServiceSpec failure set unchanged apart from the new tests.

---

## Group-assigned alert sends one mail per member -> the composer loops getUserListFromAssignToGroup instead of passing getRecipientsList once   <!-- learned:notification-fanout-per-member-vs-recipient-list -->
_Learned from PVS-103350 · 2026-09-23 · confidence 0.80 · route B_

**Applies when:** Tickets about individual/duplicate mails for user-group assignment, mail counts per alert type, or SMTP load from notifications; any review of a new notification handler.

EmailService.sendNotifyingEmails (reached via the methodMissing send*Email) sends exactly one SMTP message per element of toAddress, so the number of mails is decided entirely by the caller. PVS composers split into two styles: some pass userService.getRecipientsList(domain) in one call (one mail to the whole group), others do userService.getUserListFromAssignToGroup(domain).each { sendNotificationEmail(toAddress:[it.email]) } (one mail per member). A 'group mail is split into individual mails' ticket usually has more than one such loop per alert type (execution mail AND disposition-change mail), and the tester's screenshot may show a different mail than the STR names, so grep every getUserListFromAssignToGroup / recipientsList.each for that alert type and fix every loop the ticket covers. The per-user assigned-to-change mails (generateEmailDataForAssignedToChange) are per user on purpose, because old and new assignees get different messages.

**Evidence (PVS-103350):** PVS-103350: EmailService.groovy:295 (ICR execution) and EmailNotificationService.groovy:241 (ICR disposition change) looped per member. The earlier PR pvsignal#20542 fixed only the first, while the ticket screenshot shows the second. The fail-first spec showed 3 sends -> 1. mailHandlerForDispChangeACA/Evdas/Literature still loop per recipient.

---

## Grails error opening an alert from one screen only -> that screen's link still targets the legacy Grails action after the screen moved to pvs-ng   <!-- learned:legacy-grails-link-left-behind-after-ng-migration -->
_Learned from PVS-103329 · 2026-09-23 · confidence 0.72 · route B_

**Applies when:** Any ticket where navigating to an alert details screen from a secondary screen (signal Linked Configuration tab, inbox, email link, dashboard widget, action item) shows a Grails error or the old UI, while the primary review list opens the same alert correctly.

When a PVS details screen moves to pvs-ng, the Grails side routes to it through signal.angular.* config keys (app.alert.details, app.alert.icr.details, adhoc.agg.alert.details), but each entry point does the rewrite itself: page-local JS url vars rewritten under `if (angularBaseURL)`, or a service building createCustomHref. Entry points get missed. The symptom is 'opening alert X from screen Y gives a Grails error' while the same alert opens fine from its own review list. Grep the Angular config key and the legacy createLink(controller, action) across views/assets/services, and list which entry points switched and which didn't; the one that didn't is the origin. Fix by routing it to Angular like its siblings, not by patching the legacy Grails action.

**Evidence (PVS-103329):** PVS-103329: linked_configurations.js:12-15 rewrote only aggregateCaseDetailsUrl and singleCaseDetailsUrl. signal.angular.adhoc.agg.alert.details (application.groovy:2262) was already used by AggregateOnDemandAlertController:268, _topNav.gsp:81, inboxLog/index.gsp:21, InboxLogService:112, EmailService:361, DashboardController:132 and AggregateOnDemandAlertRestController:645, but not by validatedSignal/details.gsp. The node harness showed the href changing from /signal/aggregateOnDemandAlert/adhocDetails to /adhoc/adhocAggregateCase/details.

---

## Postgres CPU / tuple-lock convoy on a Hibernate entity UPDATE -> a bulk HQL executeUpdate inside the per-alert loop forces a session flush each iteration   <!-- learned:bulk-hql-inside-entity-loop-forces-flush-row-lock-convoy -->
_Learned from PVS-103150 · 2026-09-23 · confidence 0.70 · route B_

**Applies when:** Performance/CPU/lock-wait tickets on SINGLE_CASE_ALERT, AGG_ALERT or EVDAS_ALERT UPDATEs; bulk disposition/priority/assignment changes that get slower with selection size; any loop in a @Transactional service that mutates managed entities and also calls a static util that runs HQL.

When DB evidence shows many sessions waiting (Tuple/Transactionid locks) on a Hibernate-generated '/* update com.rxlogix.signal.X */ update ... where id=? and version=?', read the SET column list: PVS alert domains use dynamicUpdate true, so the dirty-column set fingerprints the exact code branch that wrote it (e.g. previous_due_date + disp_last_change + is_disp_changed = bulk disposition change to a closed/review-completed disposition). Then look inside that branch's loop for any executeUpdate/executeQuery/HQL/criteria call. Hibernate auto-flushes the whole session before a bulk statement on the same entity, so each iteration pushes all already-modified rows to the DB early and holds their locks until the batch transaction commits, and re-dirty-checks every loaded entity (quadratic). MiscUtil.calcDueDate is the canonical offender: its closed/reviewCompleted branch issues 'set dueDate=null where caseNumber=... and executedAlertConfiguration!=...' bulk updates per alert for SCA, ACA and EVDAS. Fix by collecting keys and running one set-based statement after the loop, with a predicate that skips rows already in the target state.

**Evidence (PVS-103150):** PVS-103150: lock evidence column set matched SingleCaseAlertService.changeDisposition :3766-3772 (closed/reviewCompleted branch); MiscUtil.groovy:93-97 at HEAD c3c45a8243 issued SingleCaseAlert+ArchivedSingleCaseAlert executeUpdate per alert; fail-first spec event order at HEAD [reset, reset, activity, reset, reset, activity] vs fixed [activity, activity, reset x4]; the same per-alert bulk pattern remains for AggregateCaseAlert/EvdasAlert in MiscUtil.calcDueDate.

---

## App 'up' after restart but empty caches, no username, 500s -> a BootStrap step threw inside withTimedLock, which swallowed it and boot was still marked complete   <!-- learned:bootstrap-lock-swallows-step-failure-zombie-boot -->
_Learned from PVS-103062 · 2026-09-23 · confidence 0.78 · route B_

**Applies when:** Tickets reporting that after a restart nothing loads, the username is missing, counts are 0, or many screens 500, especially following an unrelated config change; any new step added to BootStrap; any use of withTimedLock where the caller treats return as success.

pvsignal runs all BootStrap steps inside lockManagerService.withTimedLock('PVS-BOOTSTRAP'). LockManagerService (both the Hazelcast and in-memory paths) catches Exception from the critical section and only logs 'Error during <Hazelcast|in-memory> lock for PVS-BOOTSTRAP: <msg>'. Any throwing step silently skips everything after it (cacheService.initCache, quartzScheduler.start), yet BootStrap still sets signal.boot.status=true and logs 'Booting the PVS application completed'. The result is a zombie app: blank 'Welcome !', zero counts, cache-only getters returning null (getCurrentUserPreference -> NPE 500s), and no jobs. Grep the log for that lock-error line to find the failing step. The whole boot closure can be unit-tested by rehydrating BootStrap.init onto a recorder object with methodMissing/propertyMissing; per-instance metaClass cannot override BootStrap's private helpers or typed-arg overloads.

**Evidence (PVS-103062):** PVS-103062 on release_7.1.4 HEAD c3c45a8243: LockManagerService.groovy:52-54/77-78 swallow; BootStrap.groovy:136 lock, :202 bare shareWithAllUsers, :230 initCache, :295 boot.status. BootStrapSpec fail-first: at HEAD, a throwing shareWithAllUsers gives 0 quartz starts and 'Booting ... completed' logged; 3/3 green with the fix.

---

## Grid comment differs from comment modal -> grid map built last-write-wins over ORDER BY ID DESC rows   <!-- learned:grid-comment-last-write-wins-vs-modal-latest -->
_Learned from PVS-103040 · 2026-09-23 · confidence 0.85 · route B_

**Applies when:** Tickets where the grid comment text or comment icon colour disagrees with the Comments window for aggregate alerts, especially after resumed/duplicated executions or migrations.

The aggregate grid Comments column is built from AlertCommentService.getAlertCommentByConfigIdList (ORDER BY ID DESC) and a plain per-key map put, so with duplicate ALERT_COMMENT rows the LOWEST id (often a propagated/migrated row → purple icon) wins, while the Comments modal uses listAggregateCaseComments (isPropagated=false, lastUpdated desc). Any 'grid shows old comment / wrong bubble colour but modal is right' ticket is a selection-rule mismatch between these two reads; data dedup scripts only mask it until the next duplicate. Fix the read-side selector to match the modal (now AlertCommentService.buildAggregateCommentMap).

**Evidence (PVS-103040):** PVS-103040: AlertCommentService.groovy:1454 ORDER BY ID DESC; AlertAsyncUtil.groovy:93-99 and AggregateCaseAlertService.groovy:3660-3666 last-write-wins; listAggregateCaseComments at AlertCommentService.groovy:172-188; HEAD loop run verbatim returned id=100 propagated row over id=900 user row.

---

## Master-child 'Product Group' filter offers siblings the user can't open -> masterExConfigId-scoped suggestions not intersected with the access map   <!-- learned:master-child-sibling-list-must-intersect-access-map -->
_Learned from PVS-102448 · 2026-09-23 · confidence 0.85 · route B_

**Applies when:** Tickets where a master-child/child alert's Product Group (or other sibling-spanning) filter lists values from children the user can't see, or selecting a product group in that filter 'does nothing'.

For master-child aggregate alerts, the productName column suggestions deliberately span all children via executedAlertConfiguration.masterExConfigId (AlertService filter closures), and the frontend uses each entry's url to jump to that child. The access check lives separately in AlertService.getProductIdMapForMasterConfig (owner/assigned/shareWith/autoShareWith + exconfig share tables), which SuggestionService.angularUrlForMaster turns into a name->url map. An entry with no url means an inaccessible child, and the UI's redirectToChildAlert silently no-ops on it. Filter sibling lists by that access map; don't fix it in the Angular component.

**Evidence (PVS-102448):** PVS-102448: SuggestionService.processProductFilters:648-653 returned [text,isSelected] without url for values not in productMap; AlertService.groovy:1982-1985 masterExConfigId scope; pvs-ng alert-details-handler-service.model.ts:547 url guard; fail-first spec: 3 tests fail at HEAD ([OQ_149_PG3, OQ_149_PG4]) and pass with the fix.

---

## Duplicate/concurrent Lambda or Glue runs from one PVS trigger -> AWS SDK default retry resends a timed-out RequestResponse invoke   <!-- learned:aws-sdk-default-retry-duplicates-sync-lambda-invoke -->
_Learned from PVS-102363 · 2026-09-23 · confidence 0.80 · route B_

**Applies when:** Tickets reporting multiple simultaneous data-load/aggregate/DSS Lambda or Glue executions, duplicate success/failure notification mails, or 'Read timed out' from any PVS Lambda invoke; reviews of any new LambdaClient.builder()

PVS LambdaClients built without an explicit retryStrategy get AWS SDK v2 LEGACY retries (4 attempts), which resend on IOException/SocketTimeoutException and ApiCallAttemptTimeoutException. A synchronous invoke is not idempotent: the function is already running when the client times out, so each SDK retry starts another concurrent execution. The fingerprint is Lambda log streams / Glue job runs starting one timeout apart (about 30s on older builds) in groups of 3-4, with 'Read timed out' plus 'Suppressed: Request attempt N failure' in the PVS log. Making timeouts configurable does not fix it. Set a retry strategy that only retries service-answered 5xx/throttling (LambdaInvokeUtil.sdkRetryStrategy). LambdaInvokeUtil.invokeWithRetry covers only 409/429 and cannot see the SDK's own retries.

**Evidence (PVS-102363):** PVS-102363: CloudWatch streams 03:46:33/03:47:02/03:47:33 UTC and 4 concurrent Glue IncrOrchestration runs; SdkDefaultRetrySetting (sdk-core 2.27.21) Legacy MAX_ATTEMPTS=4 with IOException and ApiCallAttemptTimeoutException retryable; LambdaSdkRetryStrategySpec shows 4 sends with the default client vs 1 with sdkRetryStrategy

---

## Cached-user group id lists doubled -> User.allGroups merges cached copies with session-loaded Groups in an identity HashSet   <!-- learned:cached-user-groups-identity-duplicates -->
_Learned from PVS-102330 · 2026-09-23 · confidence 0.72 · route B_

**Applies when:** Tickets with doubled group counts for a user, slow or hanging review grids (listConfig pending) for users in many groups, or any code comparing or collecting Group/other domain instances from a cached user against session-loaded instances

User.getGroups()/allGroups() unions this.groups with UserGroupMapping.findAllByUser(this).group into a HashSet, and Group has no id-based equals/hashCode. On a user taken from pvUserCache (a detached copy), the two sources are different instances of the same groups, so every group in both appears twice. Any SQL built from currentUser.groups ids (review listing visibility IN clauses, share checks) gets a doubled IN list. On a user loaded fresh in the session the instances are the same, which is why a fresh DB check looks correct and the RCA blamed Hazelcast serialization.

**Evidence (PVS-102330):** PVS-102330: User.groovy:295-312 at HEAD c3c45a8243; AlertController.createAlertReviewDTO:926,945; SqlGenerationService.groupSql/autoGroupSql:4037-4058; the fail-first UserGroupsDistinctSpec shows 63 groups at HEAD vs 32 fixed, matching the RCA's 62 ids / 31 distinct

---

## Export fails / miscounts on a date advanced filter while the grid is fine -> export uses criteriaConditionsDate (GORM), grid uses dateSql (SQL); they drift on value format and relative-operator arity   <!-- learned:export-gorm-date-closure-vs-grid-sql-date-drift -->
_Learned from PVS-102297 · 2026-09-23 · confidence 0.80 · route B_

**Applies when:** Case form / export / aggregate-listing failures or count mismatches tied to a date-type advanced filter (case creation/receipt/locked date, dispLastChange, lastUpdated, onset, DOB), especially 'grid filters fine but export fails', or any date-parse change in criteriaConditionsDate or AdvancedFilterService.

PVS applies the same saved advanced filter through two generators. The ICR grid builds SQL via AlertService.dateSql; case form export (CaseFormService.fetchDataBackground -> generateAlertList), aggregate grids and other GORM listings evaluate the saved criteria string, which calls AlertService.criteriaConditionsDate. The date VALUE contract differs per domain: pvs-ng saves dd-MMM-yyyy (validateDateFormat regex), but AdvancedFilterService.generateCriteria rewrites AggregateCaseAlert dispLastChange/lastUpdated to MM/dd/yyyy. Any hard-coded single format in criteriaConditionsDate breaks one domain (7.1.1.2 used MM/dd/yyyy and broke ICR; PVS-101151 flipped it to dd-MMM-yyyy and broke aggregate). The closure also called RelativeDateConverter.(op)(null,1,'UTC') for TODAY/BETWEEN, which have different signatures (today(Date,String), between(Date,String,String)) -> MissingMethodException. When an export/listing fails on a date filter but the grid works, diff criteriaConditionsDate against dateSql before anything else, and check the value AdvancedFilterService actually emits for that domain.

**Evidence (PVS-102297):** PVS-102297: release_7.1.1.2 AlertService:2762 Date.parse('MM/dd/yyyy') vs pvs-ng '17-Jul-2026' -> ParseException; HEAD AlertService:2925 dd-MMM-yyyy vs AdvancedFilterService:542-548 MM/dd/yyyy for aggregate -> ParseException; valueless branch (null,1,'UTC') -> MissingMethodException for today/between while dateSql:14230-14238 dispatches them correctly. Fail-first 13/23 -> 0/23; the 8 PVS-101151 specs using '03/15/2024' were silently failing at HEAD.

---

## Action fails for one user only -> a non-nullable field is filled from User.fullName, which is nullable for LDAP-provisioned users   <!-- learned:user-fullname-null-breaks-required-audit-fields -->
_Learned from PVS-102262 · 2026-09-23 · confidence 0.82 · route B_

**Applies when:** A create/update works for everyone except one user, or 'Failed null' toasts; the user management grid shows an empty Full Name; human RCA says 'env issue, populate FULL_NAME'.

User.fullName and User.email are nullable (User.groovy:113-114), and LDAP-provisioned accounts can lack them. Required string fields such as SignalStatusHistory.performedBy that are filled from ?.fullName become null and fail GORM validation, rolling back the whole save with a blank or 'null' error toast. User.getName() / toString() already return fullName ?: username; use that for required fields. Internal QA can't reproduce because every internal user has a full name, so tickets like this get labelled env issues.

**Evidence (PVS-102262):** PVS-102262: ValidatedSignalService.groovy:6437 ?.fullName -> ?.name; SignalStatusHistory.performedBy has no nullable constraint; fail-first ValidatedSignalServiceSpec test performedBy null -> 'oaa_user'.

---

## Aggregate Trend Flag NEW again / blank Reviewed Freq Period -> lookup only counts in-version user reviews, which often live in ARCHIVED_AGG_ALERT   <!-- learned:aggregate-trend-flag-counts-only-in-version-user-reviews-inc -->
_Learned from PVS-102022 · 2026-09-23 · confidence 0.72 · route B_

**Applies when:** Tickets about Trend Flag NEW/YES/NO wrong across versions, Reviewed Freq Period blank, or 'already triggered in the previous cycle'; any change to fetchPreviousAlertsForTrendFlag or aggregate archiving order.

The aggregate Trend Flag lookup (AggregateCaseAlertService.fetchPreviousAlertsForTrendFlag, used by setTrendFlag and for reviewedFreqPeriod) only counts previous rows with a review-completed disposition set by a non-System user in that same version (disp_last_change >= date_created). It does not check the previous trend flag. Carried-forward dispositions do not qualify, so after an unreviewed version the only qualifying row is usually in an older, already-archived version, and the lookup must hit ARCHIVED_AGG_ALERT. If archived rows are missed, the PEC goes NEW again with blank Reviewed Freq Period. PECs never user-reviewed are NEW every run by design (BR from commit 439c554c5e), so separate those out before calling it a bug. Tell the cases apart with the per-version disposition column: user-set closed disposition in V1 + system disposition in V2 -> NEW in V3 = archived-lookup defect.

**Evidence (PVS-102022):** PVS-102022: AggregateCaseAlertService.groovy:1121 instanceof on a Class (always false); 7.0.1.1/7.0.1.6 lack the sqlText.replace that release_7.1+ has (PVS-93718, 2569e6dfbc); archive runs after the trend lookup (:563); customer xlsx: 50 PTs NEW(NSO)->NO(TNM)->NEW vs 22 NEW(NSO)->NO(NSO)->NO; spec shows the 7.0.x shape emits FROM AGG_ALERT for the archived domain.

---

## Drill-down/case list empty only for names with an apostrophe -> literal-concatenated {call proc(...,?)} swallows the out-param ?, ORA-17003   <!-- learned:string-built-jdbc-call-apostrophe-ora-17003-silent-empty -->
_Learned from PVS-104303 · 2026-09-24 · confidence 0.80 · route B_

**Applies when:** Case list / drill-down / report shows no data for one product, substance, PT or alert only, and the name contains an apostrophe (5' CAPPED, Crohn's, Sjogren's), especially if the log has 'Invalid column index' or ORA-17003 next to a {call ...} built from GStrings.

PVS builds many PL/SQL calls by string-concatenating names into quoted literals ('${substance}', '${alertName}') with only an OUT cursor as a real bind. If any concatenated value contains an apostrophe, the Oracle driver's SQL parser treats the trailing ? as inside a string literal and finds 0 placeholders, so registerOutParameter(1) fails with ORA-17003 Invalid column index before anything reaches the DB. Callers catch and log the exception and return an empty list, so the UI says 'No data available' with no error. The fix is bind variables (Sql.VARCHAR) for every free-text argument, not more quote-doubling. You can prove it offline by calling oracle.jdbc.driver.OracleSql initialize()/getParameterCount() reflectively from the project's ojdbc8 jar. Watch the existing escape depth: four-quote escaping in a literal means the proc re-embeds that parameter in dynamic SQL, so bind the value with the apostrophe doubled once to keep what the proc receives unchanged.

**Evidence (PVS-104303):** EvdasAlertService.groovy:722/767 at HEAD c3c45a8243; ojdbc8 19.19 OracleSql.getParameterCount = 0 for the HEAD call with the mRNA-1345 substance vs 1 for a plain name vs 4 for the bind-variable form; EvdasCaseDrillDownSpec fail-first 3/3 -> 0/3.

---

## Alert-workflow side effects fire when the workflow is disabled -> AlertLevelReview is always created; only the UI checks SystemConfig.enableAlertWorkflow   <!-- learned:alert-level-review-created-regardless-of-workflow-toggle -->
_Learned from PVS-102855 · 2026-09-24 · confidence 0.82 · route B_

**Applies when:** Tickets about alert-level review emails, due dates, overdue reminders or workflow activity appearing for customers with the alert workflow disabled; any new job or report that reads ALERT_LEVEL_REVIEW.

An AlertLevelReview with a priority-based due date is created for every scheduled alert run (ReportExecutorService/MasterExecutorService) whether or not the Control Panel alert workflow is on. The only gate is AlertLevelReviewService.isAlertLevelReviewEnabled, which covers the UI (role + SystemConfig.enableAlertWorkflow + workflowAlertTypes). Background consumers such as the due/overdue notification job read AlertLevelReview directly and must apply that same SystemConfig gate. Note the type-string mismatch: workflowAlertTypes stores 'Individual Case Alert'/'Aggregate Alert' while AlertLevelReview.alertType returns 'Single Case Alert'/'Aggregate Case Alert'.

**Evidence (PVS-102855):** PVS-102855: AlertLevelReviewService.actionDueNotification (HEAD c3c45a8243, ~594-630) had no SystemConfig check; isAlertLevelReviewEnabled at :526-532 has one; createAlertLevelReview is called unconditionally at ReportExecutorService:3121, :5220 and MasterExecutorService:1248. Fail-first spec: 5 of 6 new cases fail at HEAD, 6 of 6 pass with the fix.

---

## New group member doesn't inherit a group-wide setting -> it's a per-user row copied at save time, and each membership-write path must re-sync it   <!-- learned:group-inherited-default-is-per-user-row-synced-on-every-memb -->
_Learned from PVS-102766 · 2026-09-24 · confidence 0.80 · route B_

**Applies when:** Tickets where a newly added or newly granted user sees the wrong or system default view, filter or setting while existing group members see the configured one; or a fix that works from the Group screen but not from Edit User or a bulk import.

PVS settings that look 'inherited from a group', such as the shared Default View, are denormalized into per-user rows (DEFAULT_VIEW_MAPPING, one row per user and alertType) written when the admin saves. Nothing stores the group-level value, so users who join later depend on a catch-up. Two failure modes recur. (1) The catch-up loops several candidate values into the single per-user row, so the last processed wins and the user gets an arbitrary shared view. Pick one value per alert type, e.g. the one most existing members hold. (2) Only some membership-write paths call the catch-up. There are at least five: UserController.save, UserController.update (Edit User), GroupController.update, AdminService bulk add and ConfigManagementService import. Grep createUserGroupMappingsForUser to list them all.

**Evidence (PVS-102766):** PVS-102766 on HEAD c3c45a8243: SignalQueryHelper.groovy:4237-4251 returns all shared views held as anyone's default; UserGroupService.updateDefaultViewMappingGroup overwrites one mapping per view via ViewInstanceService.updateDefaultViewInstancesForUserList; UserController.update, AdminService:64 and ConfigManagementService:2166 wrote USER_GROUP_MAPPING without the catch-up. The repro spec showed candidate list [1,2] -> 'New Fatal', and the fixed selector -> 'Viatris Default'.

---

## NonUniqueObjectException / 'different object with the same identifier' on save -> a User from cacheService was assigned to a domain association   <!-- learned:cached-user-detached-assigned-to-managed-association -->
_Learned from PVS-102577 · 2026-09-24 · confidence 0.72 · route B_

**Applies when:** Import/batch/job tickets failing with NonUniqueObjectException, EntityExistsException or HHH000346; failures tied to the case or full-name form of a username in an uploaded file; any code that assigns cacheService.getUser* results to a domain field.

cacheService user getters (getUserByUserName, getUserByUserNameIlike, getUserByUserId, generateUserListFromCache) return deserialized Hazelcast copies: detached, and a new instance on every read. Assigning one to a managed entity's association (owner, assignedTo, createdBy) while the session already holds a managed User with the same id fails at the next auto-flush with NonUniqueObjectException, often inside an unrelated query such as the share-with binding, and in single-transaction batch services it rolls back the whole batch. This typically happens where code resolves a user through the cache in one place and a case-sensitive User.findByUsername in another, then falls back to the cached copy when the finder misses. Fix: resolve once and re-fetch by id (User.get(cached.id)) before assigning.

**Evidence (PVS-102577):** PVS-102577: ImportConfigurationService.groovy:1026 cacheService.getUserByUserNameIlike vs User.findByUsername at :1221/:1238/:1740/:2740/:3056, fallback owner at updateAlertFromTemplate (configuration.owner = configOwner). The fail-first spec at HEAD shows the user passed down is not User.get(id) (the detached copy); fixed via resolveImportUser.

---

## pvs-ng shows raw 'a.b.c' translation keys only for some users -> stale cached assets/i18n/en.json (un-hashed URL) paired with new hashed bundle   <!-- learned:pvs-ng-raw-i18n-keys-stale-unhashed-en-json -->
_Learned from PVS-102232 · 2026-09-24 · confidence 0.80 · route B_

**Applies when:** Any pvs-ng ticket where labels/menus/toasts show dotted keys (e.g. alerts.xxx.yyy) or the 'JSON format', only for some users/after a release, resolved by hard refresh or cache clear

pvs-ng loaded translations from the fixed, un-hashed URL ./assets/i18n/en.json (core.module.ts CustomTranslateLoader), while templates using new keys ship in content-hashed bundles. After an upgrade, browsers that cached an older en.json render literal keys (reported as 'fields shown in JSON'). It can't be reproduced internally and goes away after clearing cache. Find the key's introducing commit with `git log -S <key> -- src/assets/i18n/en.json` to confirm. Fix in the app by bundling en.json (resolveJsonModule import); don't rely on the customer's server headers alone. index.html/env.js have the same fixed-URL exposure.

**Evidence (PVS-102232):** PVS-102232: action-dropdown.component.html:36-69 keys added to en.json in 99c2cea1 (2025-11-17); en.json at a fixed URL since 8f188684 (2025-05-22); spec fail-first 1 failure at HEAD → 0 with bundled loader

---

## Notification job silently skips signals -> job's parent save() revalidates legacy data against a newer validator   <!-- learned:batch-job-parent-save-revalidates-legacy-fields -->
_Learned from PVS-102176 · 2026-09-24 · confidence 0.82 · route B_

**Applies when:** Scheduled-job tickets where notifications or memos are missing for some records and delayed for others, not reproducible internally, and the customer log shows a ValidationException on a field the job never edits.

pvsignal runs with grails.gorm.failOnError=true, so any job that attaches a child row via parent.addToX(child); parent.save() revalidates every constraint on the parent, including validators added after old rows were written (e.g. the ValidatedSignal.name special-character validator from PVS-47989). One legacy row then throws a ValidationException, and since job loops usually lack per-record try/catch and the outer catch(Throwable) only logs, the whole batch stops at that row. Later records are skipped every run, depending on queue order, which shows up as 'email never sent' or 'arrived days late'. Renaming one record doesn't help because there are usually many. Fix: validate only what the job writes, save the parent with validate:false, and catch per record inside the callee's @Transactional boundary (an exception escaping a joined transactional method marks the outer job transaction rollback-only).

**Evidence (PVS-102176):** PVS-102176: ValidatedSignalService.groovy:8405 validatedSignal.save(flush:true) in saveSignalMemoInCommunication; SignalMemoReportService.persistRecordForSingleConfig:236-249 had no per-signal catch; APP_CONFIG_PVS.csv:1369 grails.gorm.failOnError=true. The fail-first spec on HEAD rejected only field 'name' = 'Hepatitis and acute liver failure/hepatic injuries'.

---

## Ad-Hoc field enabled in PVADMIN but not shown -> config 'name' key edited away from the code-bound field name   <!-- learned:adhoc-field-config-name-is-code-key-not-label -->
_Learned from PVS-102135 · 2026-09-24 · confidence 0.80 · route B_

**Applies when:** Any 'field enabled in PVADMIN but not displayed' ticket for Ad-Hoc alert create/edit/detail screens, especially when it works in lower envs

The PVADMIN Ad-Hoc Alert Field Configuration JSON 'name' is a code key (GSP branch selector, form param and AdHocAlert property), not a label. The Ad-Hoc create/edit GSPs (e.g. _adhocAlertHaSignalStatusDynamic.gsp) render a field only on an exact name match, and CacheService passes names through unvalidated. A renamed entry is counted as enabled but renders nothing and gives no error. Diff the env's JSON names against APP_CONFIG_PVS.csv before touching code.

**Evidence (PVS-102135):** PVS-102135: env screenshot shows name 'SignalStatus'/'DateClosed'; default APP_CONFIG_PVS.csv:2562/2572 'haSignalStatus'/'haDateClosed'; GSP exact-name checks at _adhocAlertHaSignalStatusDynamic.gsp:4,17

---

## EVDAS 'IMP Events filter wrong' -> tester is reading the EVDAS-source IME/DME column, not PVS IMP Events   <!-- learned:evdas-imp-events-vs-ime-dme-lookalike-columns -->
_Learned from PVS-100951 · 2026-09-24 · confidence 0.68 · route B_

**Applies when:** EVDAS ticket saying an IMP Events / DME / IME filter returns blank or unrelated rows, or the export lacks DME, especially when the screenshots show an 'IME/DME' header

EVDAS alert grids carry two similar columns: 'IMP Events' (impEvents / IMP_EVENTS, from PVS Emerging Issue / Important Events config via AlertService.setImpEventValue, stored as keys dme/ime/sm/ei, often hidden) and 'IME/DME' (dmeIme / DME_IME, copied verbatim from EVDAS data, values IME, IME/DME or blank). An IMP Events filter correctly returns rows whose IME/DME is blank or IME, and the export may show only IME/DME. Check which column the tester is reading before patching the filter SQL; the aggImpEventList CLOB path is aggregate-only and not used for EVDAS impEvents (plain criteriaConditions).

**Evidence (PVS-100951):** PVS-100951: _details_tab.gsp:371 (impEvents) vs :375-376 (dmeIme); EvdasAlertService.groovy:2166 vs :2191; AdvancedFilterService.clobColumn:63-66 lacks impEvents; screenshots show only the IME/DME column, export values IME, IME/DME, (Blanks)

---

## Import/alert action NPE on workflowGroup.id for one owner -> group edit form posts only enabled members, save replaces membership   <!-- learned:group-edit-drops-disabled-members-workflow-group-null -->
_Learned from PVS-104305 · 2026-09-25 · confidence 0.72 · route B_

**Applies when:** Ticket where an import/job/action fails only for records owned by a particular user, especially a disabled user, and the User Management grid shows a blank Workflow Group column for that user.

User.getWorkflowGroup() is derived from USER_GROUP_MAPPING rows. The Grails group edit screen renders members from UserGroupService.fetchUserListForGroup(group), which filters enabled users, as hidden selectedUsers inputs; GroupController.update -> GroupService.saveUsersInUserGroup deletes all mappings (and USER_GROUP_S rows) and re-inserts only the posted ids. So any workflow-group edit silently strips disabled users of their workflow group. Many services then do user.workflowGroup.id unguarded (ImportConfigurationService.getConfig/getTemplateConfig and :143/:706), so a disabled or never-assigned owner turns into an NPE that fails a whole batch.

**Evidence (PVS-104305):** PVS-104305 on release_6.2.3.1 HEAD e142d42068: UserGroupService.groovy:42-46 enabled filter; group/_form.gsp:206 hidden selectedUsers; GroupService.groovy:94-128 delete+reinsert; ImportConfigurationService.groovy:2149 unguarded dereference; screenshots show arpit.yadav (Enabled=No) and pvsauto81 with blank Workflow Group and imports Failed with no log.

---

## ICR add-case/case-series/drill-down values shifted between columns -> 'PVS Case Drilldown Template' in PVR was recreated with a different field order   <!-- learned:gtt-cll-report-data-layout-driven-by-pvs-dd-template -->
_Learned from PVS-104923 · 2026-09-28 · confidence 0.88 · route A_

**Applies when:** Grid/case-detail fields show values that belong to other fields (dates in PT, product in country) only for some rows, especially rows added via Add Case / case series / drill-down after a certain date

Add Case, case series and case drill-down read GTT_CLL_REPORT_DATA with hardcoded TEXT_n/CLOB_n aliases (SingleCaseAlertService.saveCaseSeriesInDB, AggregateCaseAlertService.getReportSqlforPVA). The TEXT_n layout is not fixed: PKG_PVS_CASE_DRILL_DOWN fills the GTT from PVS_CACHED_DD_TEMPLATE_CONFIG.TEMPLATE_SQL, generated by P_GENERATE_DRILLDOWN_TEMPLATE_SQL from the newest RPT_TEMPLT named by F_PVS_CONFIG(2,'PVS_DD_TEMPLATE'). Any same-named template saved in PVR with another field order silently shifts every value, while rows from the main alert run (a different path) stay correct. Diff the template's rpt_field_info order against the aliases before touching code.

**Evidence (PVS-104923):** PVS-104923 siabformal: RPT_TEMPLT 214445191 created 2026-08-27; the cached TEMPLATE_SQL has TEXT_5=txt_date_locked and TEXT_9=INITIAL_DATE_LOCKED, read by SingleCaseAlertService.groovy:4830-4850 as assessOutcome/masterPrimEvtPrefTerm; date-valued pt rows are 0/day before 08-27 and up to 736/day after

---

## SAML logout 401 / lost SAML principal after Angular screens -> JwtAuthenticationFilter rewrites the session SecurityContext   <!-- learned:jwt-filter-overwrites-session-saml-auth -->
_Learned from PVS-105480 · 2026-10-08 · confidence 0.80 · route B_

**Applies when:** Tickets where SSO/SAML logout, session-based features or SAML-specific behaviour fail only after using Angular (pvs-ng) screens; empty-body HTTP 401 at /signal/logout/saml2; any new servlet Filter bean that touches SecurityContextHolder.

pvsignal's JwtAuthenticationFilter is a plain bean, so Spring Boot auto-registers it after springSecurityFilterChain (order 100). It runs with the SecurityContext loaded from the HTTP session, and pvs-ng XHRs carry both the session cookie and a Bearer token. Before PVS-105480, it set a UsernamePasswordAuthenticationToken(CustomUserDetails) on that context, and SecurityContextPersistenceFilter persisted it. So after any Angular call the session lost its Saml2Authentication and relyingPartyRegistrationId. Anything that needs the original login (SAML logout at /logout/saml2, which returns an empty 401 from Saml2RelyingPartyInitiatedLogoutSuccessHandler; or refreshSecurityContext's Saml2Authentication branch) breaks only after visiting Angular screens.

**Evidence (PVS-105480):** JwtAuthenticationFilter.groovy:40-43 at HEAD 0029ebbf7b; resources.groovy:356 bean-only registration; SpringSecurityCoreGrailsPlugin.groovy:221-235 chain order 100; Saml2RelyingPartyInitiatedLogoutSuccessHandler:76-80; JwtAuthenticationFilterSpec fails at HEAD (session auth becomes UsernamePasswordAuthenticationToken) and passes 4/4 with the fix.

---

## Alert fails at ~90% with 'Could not roll back ... connection has been closed' -> the ALERT-TAG re-link query (not the archive itself) blocks on the caller's uncommitted rows until the pool reaps it   <!-- learned:archive-separate-connection-self-block-abandoned-reaper -->
_Learned from PVS-104689 · 2026-10-10 · confidence 0.60 · route A_

**Applies when:** Any alert-execution ticket (aggregate, ICR, EVDAS, literature) failing late (~90%) with TransactionSystemException / 'Unable to rollback against JDBC Connection' / 'This connection has been closed', or where an alert's previous version is archived but the new version is missing; also any native SQL run on a separately borrowed connection inside a service transaction. The RLS query trick applies to any read-only Postgres evidence query on env DBs.

CORRECTED 2026-10-10 from the app log at /home/ec2-user/apps/.signal (the first run could not reach it and inferred the wrong method). moveDatatoArchive is NOT the culprit: on 2026-10-08 it logged 'Archiving old alert data for (C:821 and EC:926) completed successfully in (8.508secs)'. The failure is the NEXT step, moveAlertTagDataFromArchive (ArchiveService.groovy:281 entry, :328 query), which ran 09:09:22.464 -> 09:11:22.560 = 120.096s, exactly tomcat-jdbc removeAbandonedTimeout=120 (application.groovy:139-140), then died with 'An I/O error occurred while sending to the backend' / JDBCConnectionException: could not extract ResultSet. Its SELECT DISTINCT ON joins pvs_alert_tag -> archived_agg_alert -> agg_alert on (product_id, pt_code) and filters agg.exec_configuration_id = the NEW execution, and it runs on sessionFactory.openSession() (ArchiveService.groovy:288), not the caller's transaction. DO NOT claim it 'waits on the caller's uncommitted rows' -- that was asserted on 2026-10-10 and is WRONG: Postgres is MVCC, a plain SELECT never blocks on another transaction's uncommitted rows. Why it takes 120s is still OPEN; two hypotheses, both testable with EXPLAIN + pg_stat_activity while an alert runs: (1) ONE connection in practice -- the datasource sits behind a transaction-aware proxy, so openSession() reuses the transaction's connection; the query then sees ~1850 freshly inserted, NOT-YET-ANALYZED rows, so the planner assumes an almost-empty table and walks every archived row with the same product/PT across all past runs; (2) TWO connections -- the query cannot see the new rows at all, which would mean archived categories are silently never carried forward. Note the reaper's timer runs from BORROW time, not last use, which fits several alerts failing together. NOT an index problem: (product_id, pt_code, soc) indexes exist on both agg_alert and archived_agg_alert. The remedy is the same shape as before -- run inside the caller's transaction on the session's own connection -- but it must be applied to moveAlertTagDataFromArchive, not moveDatatoArchive.

RLS on env Postgres: tables use f_tenant_security(pvs.tenant_id), so read-only evidence queries return 0 rows unless the tenant is set FIRST. PITFALL: putting set_config in one CTE and the scans in SIBLING CTEs silently returns 0 -- Postgres may evaluate the scan CTEs first (verified: sibling-CTE form -> 0 rows, correct form -> 64637). ALWAYS use scalar subqueries in the SELECT list: select (select set_config('pvs.tenant_id','-99999',false)) as cfg, (select count(*) from <t>) as n. A 0-row result from an env query is suspect until re-checked in that form.

**Evidence (PVS-104689):** PVS-104689: ex_status 1870781 and 1511532 both ARCHIEVE 130s with final_status 1; EC 926 agg_alert 0 / archived 1850 while EC 17050 has 0 rows; ArchiveService.groovy:52 (HEAD) getReportConnection("dataSource"); application.groovy:139-140 removeAbandonedTimeout=120; ArchiveServiceMoveDataSpec 3/5 fail at HEAD, 5/5 with the fix

---

## Grails-screen UI bug (highlight/alignment/selection) → reproduce headlessly with repo assets + ui/document-management jar vendor libs via Chrome CDP   <!-- learned:pvsignal-ui-headless-harness-from-asset-jars -->
_Learned from PVS-100118 · 2026-10-10 · confidence 0.82 · route B_

**Applies when:** Tickets about highlight, selection, alignment or layout on Grails (non-Angular) screens such as case detail/compare, where logs and DB hold no evidence and a fix would otherwise be verified only by reading the code.

pvsignal UI bugs in GSP+Handlebars screens can be proven without a running app. The vendor JS/CSS the GSPs load live in Gradle-cache jars: com.rxlogix:ui (META-INF/assets/vendorUi: jquery 3.7.1, jstree 3.3.4 RxLogix build that adds .pv-tree to the container ul, handlebars 4.7.8 full build, bootstrap, app/pv-app.css) and com.rxlogix:document-management (wikidiff.js, text_difference.js = fetchDiff, text_diff.css). Build an HTML page that loads those plus the repo's own asset files, stub $.ajax with the controller JSON, and drive Chrome headless over the DevTools protocol from node (node 22+ has global WebSocket; --dump-dom/--virtual-time-budget hang or return early on pages with timers or animations). Committed *.precompiled.js templates are hand-edited and drift from their .hbs; compile the .hbs with the jar's handlebars.min.js under node vm to check they still render the same. Gotchas: jstree with array data renders asynchronously via a blob Worker in an unrestricted browser, so set $.jstree.defaults.core.worker=false to match the synchronous production behaviour; template whitespace inside <pre> before a block-level diff div renders as a blank line.

**Evidence (PVS-100118):** PVS-100118: HEAD harness showed narrative offset 22px vs 2px, dual tree highlight (jstree-clicked + active) and ReferenceError at case_diff.js:394; the fixed worktree showed none. Precompiled-vs-fresh compile compared with ui-6.0-JDK11-M24 handlebars 4.7.8.

---

## Batch insert fails only for FAERS/VigiBase (or one variant) on 7.6 -> ojdbc11 23c metadata parser crashes on a trailing TO_DATE(?) bind   <!-- learned:ojdbc11-to-date-bind-last-insert-value-ioobe -->
_Learned from PVS-105312 · 2026-10-10 · confidence 0.90 · route A_

**Applies when:** A 7.x/7.6-only regression where a batch/GTT insert or import fails for one data source or variant only, with IndexOutOfBoundsException from oracle.jdbc.driver.OracleParameterMetaDataParser in the log, or a job/export stuck 'generating' for FAERS/VigiBase but fine for PVA. Grep for 'TO_DATE(?' in Groovy SQL strings.

pvsignal 7.6 moved from ojdbc8 19.19 to ojdbc11 23.3 (6c96c2564e). groovy.sql.Sql calls PreparedStatement.getParameterMetaData() on every addBatch/executeUpdate with params and only catches SQLException. ojdbc11's OracleParameterMetaDataParser.getParameterMetaDataSqlForInsert throws IndexOutOfBoundsException ('Index N out of bounds for length N') when an INSERT's last VALUES item is a function wrapping a bind such as TO_DATE(?, 'fmt'). Conditional SQL that drops a trailing column for some data sources (e.g. FOLLOWUP_NUM omitted for FAERS/VigiBase) breaks only that variant. Callers that swallow the exception leave jobs silently stuck. Fix: bind java.sql.Timestamp with a plain '?' instead of TO_DATE(?). Prove it offline by reflectively calling OracleParameterMetaDataParser.initialize(sql, SqlKind.INSERT, n) + getParameterMetaDataSql() from the gradle-cache ojdbc11 jar.

**Evidence (PVS-105312):** PVS-105312: custom-formal log 2026-10-10 11:19:51 IndexOutOfBoundsException at CaseFormService.groovy:144 (addBatch) for a 'Single Case Alert - Vigibase' case form. Offline parser: ojdbc8 19.19 OK for both variants, ojdbc11 23.3 fails the 7-col FAERS/VigiBase INSERT only, plain '?' OK. Same defect earlier in EvdasDataImportService (PVS-102249, 700a7747c8).

---

## 7.6 query slow/120s-reaped only inside alert runs -> RLS + non-leakproof numeric '=' blocks index use, nested loop calls f_tenant_security per row per loop   <!-- learned:rls-numeric-eq-not-leakproof-nested-loop-rescan -->
_Learned from PVS-104689 · 2026-10-10 · confidence 0.88 · route A_

**Applies when:** A 7.6 alert step or native SQL joining agg_alert/archived_agg_alert/pvs_alert_tag/single_case_alert etc. is fast in isolation but takes minutes or dies at exactly removeAbandonedTimeout during alert execution; any EXPLAIN on RLS tables showing numeric-key predicates as 'Filter' next to f_tenant_security instead of 'Index Cond'.

On 7.6 Postgres every alert table has RLS tenantpolicy = f_tenant_security(tenant_id), a VOLATILE non-leakproof plpgsql function. numeric_eq is NOT leakproof (int8eq/texteq are), and PVS id columns are numeric, so under RLS no predicate or join on id/exec_configuration_id/product_id/pt_code/alert_id can be an index condition; they are filters applied after the policy function. When stats are stale (rows just inserted in the same transaction) the planner underestimates and picks a nested loop, re-scanning a whole table and calling the policy function per row per outer row: ~1.3us/call on custom-formal, so 1,850 x 75k = 139M calls > 120s, and the tomcat-jdbc abandoned timeout closes the connection ('I/O error occurred while sending to the backend' + 'Could not roll back Hibernate transaction'). Fix by reading each RLS table once in its own MATERIALIZED CTE and joining only the CTEs; '= ANY(ARRAY(...))' does not help (also non-leakproof, becomes a filter). This corrects the earlier archive-separate-connection-self-block-abandoned-reaper entry: the 120s on PVS-104689 is this plan, not locks.

**Evidence (PVS-104689):** PVS-104689: pg_proc numeric_eq proleakproof=false on custom-formal; f_tenant_security provolatile=v; log 12:47:18.912 -> 12:49:18.956 for config 821; local PG16 repro of aca_archivedAlertCat_sql 62.7s (plan: Seq Scan Filter f_tenant_security AND exec_configuration_id, rows=30/24 vs 1,850) vs 0.21s with materialized CTEs; env HEAD SQL >10 min vs fixed ~1.5s on EC 11334->11367 (8,681 rows).

---

## Excel export missing title/interval/product header while PDF/DOCX have it -> ReportBuilder.buildXlsxReport drops the header for all reports (PVS-92962)   <!-- learned:excel-export-header-dropped-by-pvs-92962-shared-builder -->
_Learned from PVS-105514 · 2026-10-12 · confidence 0.85 · route B_

**Applies when:** Any PVS report/export ticket where the XLSX lacks the header/title/date range shown in PDF/DOCX, or a header shows a stray '{}' or '[]' product line for product-group reports.

Since c1dcbebf67 (PVS-92962, July 2025), ReportBuilder.buildXlsxReport and createSubReportFromList only render the page header (title + getReportHeader) in Excel when params.signalActionReport is set; every other ReportBuilder subclass exports data-only Excel. 'Header missing only in Excel' tickets on 7.x are this intentional-but-contested change, not a per-report bug. Restore it per report through the isExcelPageHeaderRequired(params) hook (added for PBRER), not by setting signalActionReport, which also hides the logo and changes styling. Related: ReportService.processReportHistory used to print the raw '{}'/'[]' when productName holds a product-GROUP list (ReportController copies productGroupSelection into productName for group-only runs).

**Evidence (PVS-105514):** PVS-105514: c1dcbebf67 removed setPageHeaderText at ReportBuilder.groovy:341; attachments XLSX sheet2 row 1 = column titles, DOCX 'Product Group: ... | {}'; fail-first specs 3+3 fail at HEAD, 133/133 pass with fix.

---

## ICR fields blank/undefined after upgrade -> rptFieldIndexCache built from every RPT_FIELD_INFO row, orphan Case_num copies win   <!-- learned:icr-rpt-field-index-cache-reads-all-field-lists -->
_Learned from PVS-105398 · 2026-10-12 · confidence 0.82 · route B_

**Applies when:** ICR/Individual Case Review screen or ICR export shows blank/'undefined' for many fields while GTT_CLL_REPORT_DATA has the data, only on an upgraded client DB, not reproducible internally, and aggregate case series is fine.

ICR alert attributes are stored and read as <argusName>_<RF_INFO_IDX>, with the index taken from the Hazelcast rptFieldIndexCache (CacheService.prepareRptFieldIndexCache). Before PVS-105398 the cache was filled from all RPT_FIELD_INFO rows with no template filter, so any orphan or other-template field list with a different position for the same argusName silently redirects lookups to non-existent keys. This shows up when an upgrade renumbers the live Case_num list (7.1 removed assessOutcome) but leaves unlinked copies. Look for RPT_FIELD_INFO_LIST ids not referenced by any CLL_TEMPLT before suspecting the mart/GTT.

**Evidence (PVS-105398):** CacheService.groovy:1894-1912 at HEAD 529212fd2b; SingleCaseAlertService.getTransformedMap:5621 and SingleCaseAlert getAttr(getRptFieldIndexCache) use the cache; Training orphan lists 7242/7325/7404/7531; CacheServiceSpec fail-first 1 failure at HEAD (productProductName_73) -> 0 with the fix.

---

## SSO setting ignored on 7.x -> BootStrap/resources tweak spring-security-saml 3.x beans that the 5.x plugin no longer defines   <!-- learned:saml-3x-bean-tweaks-dead-on-saml2-plugin-5x -->
_Learned from PVS-104914 · 2026-10-12 · confidence 0.85 · route B_

**Applies when:** A client-specific SAML/SSO behaviour (ForceAuthn, IsPassive, LB/proxy context, NameID policy, signing) worked on 6.x and stops on 7.x with config unchanged and no error in logs; or any code referencing grailsApplication.mainContext.<saml bean>.

pvsignal 7.x uses grails spring-security-saml 5.1.0 on Spring Security saml2-service-provider 5.8. The old 3.x beans (webProfileOptions, samlEntryPoint, contextProvider/SAMLContextProviderLB, metadata/keyManager beans) no longer exist. Code that sets fields on them in BootStrap fails inside try/catch with only printStackTrace, so the setting silently has no effect. Unit specs that register stand-in beans with those names hide the break. In 7.x, customize SAML messages by overriding the plugin bean by name in resources.groovy (e.g. saml2AuthenticationRequestFilter with an OpenSaml3AuthenticationRequestResolver + authnRequestCustomizer, keeping authenticationRequestRepository), the same way the repo already overrides saml2LogoutResponseFilter. With the plugin's default factory path a false ForceAuthn is omitted from the XML entirely.

**Evidence (PVS-104914):** PVS-104914: BootStrap.groovy:2319-2328 at HEAD 529212fd2b sets webProfileOptions/samlEntryPoint, which are absent from spring-security-saml-5.1.0 sources. The plugin's default filter (SpringSecuritySamlGrailsPlugin:234-247) emits an AuthnRequest without ForceAuthn (SamlForceAuthnRequestCustomizerSpec). resources.groovy:208-215 still defines the 3.x SAMLContextProviderLB under saml.lb.enabled, the same dead-bean class.

---

## Real-time push (export auto-download, inbox toast) works only sometimes on multi-node clients -> STOMP SimpleBroker is node-local   <!-- learned:stomp-simple-broker-node-local-no-relay -->
_Learned from PVS-104770 · 2026-10-12 · confidence 0.85 · route B_

**Applies when:** A ticket where a WebSocket-driven UI reaction (auto-download, live progress, notification toast) is intermittent on a client but always works internally, especially when the work runs in a queue consumer or job.

pvsignal's WebSocket uses Spring's in-memory enableSimpleBroker('/queue','/topic') (CustomWebSocketConfig). NotificationHelper.convertAndSend reaches only browsers connected to the node that sends. Work done on another node (RabbitMQ export consumers, Quartz jobs, alert executions) and pushed from there does not reach a browser connected elsewhere, failing about 1 in N times on N-node clients without stickiness. It is never reproducible on single-node internal envs. Fixed for PVS-104770 by relaying through the Hazelcast ITopic 'PVSWebSocketRelay' in NotificationHelper.send. Any code calling brokerMessagingTemplate directly bypasses that relay.

**Evidence (PVS-104770):** PVS-104770: NotificationHelper.pushToUser at HEAD 529212fd2b used local convertAndSend; the two-member Hazelcast NotificationHelperSpec fails at HEAD (node B receives nothing) and passes with the relay.

---

## Advanced filter Product/Event Group search returns nothing -> LIKE-escaping turned 'PG_' into 'PG\_' before the group prefix check   <!-- learned:like-escape-before-pg-eg-prefix-check -->
_Learned from PVS-105756 · 2026-10-12 · confidence 0.82 · route B_

**Applies when:** A ticket where advanced filter or column filter with the Product Group / Event Group checkbox (Contains / Does Not Contain) returns no or all rows, especially on builds after PVS-94977 (eb574abf07), or any change adding escaping to filter values

Advanced-filter group values are sent as 'PG_<id>' / 'EG_<id>' and recognised by value.contains('PG_'/'EG_'). escapeForLike (LIKE_ESCAPE_REGEX /([%_\\])/) escapes '_', so any builder that escapes first silently loses group detection. The query then LIKE-searches the literal id: Contains returns nothing and Does Not Contain returns everything, with no error. Check the order of escaping vs prefix checks in every advanced-filter SQL builder (generateClobSql, advancedFilterSql, generateSqlRestrictionClobSql, criteriaConditions).

**Evidence (PVS-105756):** PVS-105756: AlertService.generateClobSql at HEAD b9751bc552 escaped at :14238 before the PG_/EG_ checks at :14252-14253; the sibling builder (~:14861 vs :14883) checks first. The AlertServiceSpec fail-first cases failed 4/4 at HEAD and pass 4/4 with the fix.

---

## Master alert ERROR with SQLGrammarException at MasterExecutorService poll -> MasterConfigStatus.errorMsg is Boolean but error_msg holds text   <!-- learned:master-config-status-errormsg-boolean-masks-db-error -->
_Learned from PVS-105484 · 2026-10-13 · confidence 0.70 · route A_

**Applies when:** Master/child aggregate alerts end in ERROR with 'could not execute query' at MasterExecutorService executeMasterDbActivityAndPoll, or the log shows 'Cannot cast to boolean: "<message>"'.

When any node writes an error string into master_config_status.error_msg (e.g. DssExecutorService 'DSS Failed!' via updateMasterConfigStatus), the master's outer all-child-done poll calls MasterConfigStatus.findByNodeUuidAndMasterExecId, and Hibernate fails with 'Cannot cast to boolean' because the domain declares Boolean errorMsg. The master and its children end as ERROR with a generic SQLGrammarException stack trace, hiding the real cause. Look in the app log a minute or two earlier for the original error (e.g. ORA-00942 in ReportExecutorService.checkPECsInDB).

**Evidence (PVS-105484):** PVS-105484 on 75freshsiab-bqa: MasterConfigStatus.groovy:24 Boolean errorMsg vs PG master_config_status.error_msg character varying; log 2026-10-07 16:24:12 ORA-00942 -> 'DSS Failed!' -> 16:24:50 'Cannot cast to boolean: "DSS Failed!"' at MasterExecutorService.groovy:875; ex_status 255167 ERROR.

---

## Async history/activity missing on 7.6 MT only -> notify payload not tenant-tagged, subscriber writes under DEFAULT_TENANT_ID   <!-- learned:untagged-notify-async-write-lands-in-default-tenant -->
_Learned from PVS-105390 · 2026-10-14 · confidence 0.88 · route A_

**Applies when:** A 7.6-only ticket where a history, activity or log entry created in the background (via notify) is missing for users but the main action succeeded, with no log errors. Grep the event name: check the notify for tagTenant and the @Subscriber for withPayloadTenant, then query the table with set_config('pvs.tenant_id','-99999') and compare row tenant_id to the parent's.

On 7.6 multi-tenant installs, Grails notify/@Subscriber work runs on an ExecutorEventBus pool thread with no TenantContext. If the publisher does not wrap the payload in TenantContext.tagTenant and the subscriber does not use TenantContext.withPayloadTenant, TenantStampingPreInsertListener stamps DEFAULT_TENANT_ID (e.g. 9999999) on inserted rows, and RLS hides them from the real tenant. RLS also filters the subscriber's reads, so lookups of the user's rows return empty and dependent writes (activities) are silently skipped. There is no error in the logs. Code identical to 7.1.x 'stops working' on 7.6.

**Evidence (PVS-105390):** PVS-105390: AlertLevelReviewService.groovy:305 untagged notify 'alert.workflow.history.event.published'; ConsumerService.groovy:133-136 unwrapped subscriber; on 75freshsiab-bqa all alert_level_status_history rows have tenant 9999999 vs alert tenants 3/4, and there are 0 workflow-change activities; ConsumerServiceSpec fail-first test.

---

## History/tag/disposition history missing only for FAERS/VigiBase/VAERS/JADER case series -> SCA product_family NULL fails CaseHistory validation   <!-- learned:non-pva-case-series-null-product-family-breaks-case-history -->
_Learned from PVS-104907 · 2026-10-14 · confidence 0.88 · route A_

**Applies when:** A ticket where Case History is empty for non-PVA (VigiBase/FAERS/VAERS/JADER) ICR or case-series alerts but works for PVA or on 7.1.x, especially when the Activities tab shows the change; grep the log for "CaseHistory on field 'productFamily'". Also check other '?: BLANK_STRING' defaults in saveFieldsInSingleCaseAlert, since Grails binding turns those into null too.

On 7.5+/7.6, SingleCaseAlertService.saveFieldsInSingleCaseAlert reads columns by logical key; non-PVA sources have no productFamily, and the '' default is turned into null by Grails map-constructor binding. CaseHistory.productFamily (and the DB column) is NOT NULL, so every CaseHistory save for those alerts throws a ValidationException that callers catch and log. The activity is still written, so Activities look correct while the History modal is empty. 7.1.3 defaulted to Constants.Commons.UNDEFINED.

**Evidence (PVS-104907):** PVS-104907: custom-formal log 'Some exception occured while updating Auto Route Disposition' + productFamily nullable error from CaseHistoryService.groovy:55; SCA 288952 product_family NULL; 0 case_history rows for vigibase/vaers/jader SCAs; regression in 183767641c at SingleCaseAlertService.groovy:525.

---

## Categories vanish right after save -> PVS persistCategories callback failed and PVCC soft-deleted the rows   <!-- learned:pvcc-callback-failure-soft-deletes-categories -->
_Learned from PVS-104905 · 2026-10-14 · confidence 0.87 · route A_

**Applies when:** Ticket says categories or sub-categories are added but missing when the modal is reopened, for some alert types or data sources only. Query: select id, is_deleted, created_date, last_ins_upd_dt, last_ins_upd_usr from cat_fact_case_a (or cat_fact_pe_a / cat_fact_lit_a) for the alert's keys.

Category save is two-phase. PVS posts to PVCC (pvcc/api/category), PVCC writes CAT_FACT_* in the pva mart and calls back into PvsAlertTagService.persistCategories. Any exception there, including the trailing saveHistory/saveCaseHistory, is caught at the end of persistCategories and returns status=false. PVCC then soft-deletes the rows it just wrote (IS_DELETED=1, LAST_INS_UPD_USR=PVR_DB_APP, LAST_INS_UPD_DT 1-3s after CREATED_DATE). The UI shows a successful save, then empty categories on reopen. Find the real cause with grep 'Categories Persisting Failed' and the exception logged with it. A history-only failure (e.g. CaseHistory.productFamily null on non-PVA alerts) is enough to wipe the categories.

**Evidence (PVS-104905):** PVS-104905: CAT_FACT_CASE_A 346660-346662 created 2026-09-24 11:04:54, IS_DELETED=1 at 11:04:55 by PVR_DB_APP. 2026-10-04 09:50:12-15 log for SCA 221930 shows the save, 'Categories Persisting Failed', and the CaseHistory productFamily ValidationException at PvsAlertTagService.groovy:541. Catch at PvsAlertTagService.groovy:1032.

---

## Saved view vanishes / blank columns on FAERS/VAERS/VigiBase adhoc case series -> REST saveViewInstance remaps to PVA Adhoc DrillDown type   <!-- learned:rest-saveview-adhoc-remap-misses-external-sources -->
_Learned from PVS-104900 · 2026-10-14 · confidence 0.85 · route A_

**Applies when:** A pvs-ng view save/edit ticket for a non-PVA or adhoc/drill-down grid where the new view isn't listed or its columns go blank; check view_instance.alert_type for the saved name and grep the log for 'Upgraded legacy SCA view id='.

pvs-ng saves views through ViewInstanceRestController.saveView -> ViewInstanceService.saveViewInstance, a separate port of the Grails ViewInstanceController.saveView. Alert-type remapping rules (isAdhocCaseSeries -> 'Single Case Alert - Adhoc DrillDown', DrillDown -> base) drifted between the two: the REST path excluded only JADER. A view saved with the wrong PVA type disappears from the source's view list, and at the next boot migrateLegacySCAViewsToFlexibleTemplate (which skips only alertTypes containing Faers/Vaers/Vigibase/Jader) templatizes it and rebuilds its columns to PVA javaVariables, so the source grid renders blank. Compare both save paths when a view bug is 'fine in 7.1.3 (GSP) but broken in pvs-ng'.

**Evidence (PVS-104900):** PVS-104900: ViewInstanceService.groovy:383 at HEAD d5af507590 (JADER-only exclusion, from 2e670cea9c5) vs ViewInstanceController.groovy:37 (excludes all four); custom-formal log 2026-10-07 18:51:07 saveView alertType 'Single Case Alert - Vaers' + isAdhocCaseSeries -> 2026-10-08 15:12:10 'Upgraded legacy SCA view id=1616889 ... template 2963632'; view 780290 'All Case Fields-VB' stored as 'Single Case Alert - 2963632 - Adhoc DrillDown'.

---

## Score filter/suggestion returns nothing on 7.6 but works on 7.1.3 -> REAL columns compared with a bound double   <!-- learned:pg-real-score-columns-vs-double-eq -->
_Learned from PVS-104897 · 2026-10-14 · confidence 0.85 · route A_

**Applies when:** Numeric score filter, search or suggestion returns no rows or 'No Matches' only on 7.6/Postgres while the saved advanced filter or 7.1.3 works. Check information_schema data_type = real and grep for eq('<score>', ... toDouble()).

On 7.6 Postgres the aggregate score columns (prr_value, ror_value, ebgm, eb05, eb95, chi_square, prr05/95, ror05/95 on agg_alert, archived_agg_alert and agg_on_demand_alert) are REAL, carried over from Oracle FLOAT(24), which was a decimal NUMBER. Any Hibernate eq(field, Double) binds float8, Postgres widens the real (3.99 -> 3.990000009536743), and the match silently fails. Paths that CAST to DECIMAL/NUMERIC (criteriaConditionsCount) still work, so one screen works and another doesn't. The pvs-ng SDK suggestion list also copies the typed term into columns[col].search.value, so AlertService.filterClosure runs on every suggestion search.

**Evidence (PVS-104897):** PVS-104897: custom-formal agg_alert EC 9290: prr_value = 3.99::float8 -> 0 rows; CAST(prr_value AS DECIMAL)=3.99 -> 146; prr_value = 3.990000009536743 -> 146. AlertService.filterClosure eq() branches at HEAD d5af507590 :1550-1585; fail-first AlertServiceSpec 21 tests.

---

## EVDAS Case Listing 'Error occurred while persisting data from file' -> mart PKG_EVDAS_STG step failed, read PVR_ETL_LOG   <!-- learned:evdas-case-listing-persist-error-is-mart-etl -->
_Learned from PVS-104664 · 2026-10-14 · confidence 0.70 · route A_

**Applies when:** EVDAS Case Listing (or eRMR) upload FAILED with 'Error occurred while persisting data from file' and no ORA-/exception in the PVS log

The Case Listing 'persisting data' failure usually comes with no PVS exception: EvdasCaseListingImportService inserts EVDAS_CASE_LISTING_STG, then calls pkg_evdas_transform.p_main, which catches its own errors and simply doesn't return status 1. The failing step is recorded only in the eudra mart table PVD_EVD_STAGE.PVR_ETL_LOG (script_name PKG_EVDAS_STG.*/PKG_EVDAS_TRANSFORM.*, status FAILED), without SQLERRM. Check that log and whether the staging rows are still present before suspecting PVS code. Package bodies are not readable with PVS_EVDAS_DB, and the PVS_EVDAS_DB.PKG_MART_SET_CONTEXT synonym points to PVD_VPD, not PVD_EVD_VPD. For logs older than 14 days, grep the dated files /home/ec2-user/apps/.signal/pvsignal-*-DD-Mon-YYYY.log directly.

**Evidence (PVS-104664):** PVS-104664: PVR_ETL_LOG 'PKG_EVDAS_STG.P_CREATE_CASE_ID FAILED' on each of 11 failed uploads 2026-09-10..09-28; PVS log 2026-09-28 19:55 shows the insert and p_main call with no exception; EVDAS_CASE_LISTING_STG still holds 1734 clean rows.

---

## Export 500 only for 'big' results / 'works in lower env' -> per-row submit to bounded executor throws TaskRejectedException   <!-- learned:export-per-row-executor-fanout-task-rejected -->
_Learned from PVS-104671 · 2026-10-14 · confidence 0.88 · route A_

**Applies when:** An export/report ticket that fails only for one filter, hierarchy or larger dataset, or only on a bigger env; grep the reported day's log for TaskRejectedException or 'did not accept task'.

Several pvsignal list builders (e.g. AdhocDataMiningService.fetchValuesForAggregatedReport) submit one task per row to a shared ThreadPoolTaskExecutor such as aggregateOnDemandTaskExecutor (12 threads + queue 250 from executor.adhoc.alert.*). Grids are paginated and stay under the limit, but exports load every row, so any export over pool+queue rows throws an uncaught TaskRejectedException and returns HTTP 500. Testers then blame whatever filter or hierarchy they used, and it 'works in lower env' because that env has fewer rows. Fix by chunking to at most maxPoolSize tasks and running rejected chunks on the caller. Also, executor.submit(closure) is ambiguous for Groovy Closures (Runnable vs Callable) and can return null futures, so use execute(new FutureTask(callable)).

**Evidence (PVS-104671):** PVS-104671: custom-formal log 2026-09-16 05:46:11 TaskRejectedException at AdhocDataMiningService.groovy:1191 from DataMiningResultRestController.exportReport:773; config 34 has 928-4741 rows per hierarchy vs capacity 262; the fail-first spec throws the same exception at HEAD and passes with the fix.

---

## Tenant-only NPE on user.fullName / 'No user found for given name' -> global pvUserNameToIdCache points into a per-tenant pvUserIdCache   <!-- learned:global-user-name-index-vs-per-tenant-user-region -->
_Learned from PVS-105163 · 2026-10-15 · confidence 0.86 · route A_

**Applies when:** A 7.6 screen/grid fails only for tenant users (fine at Organization), log shows NPE on fullName/username after getUserFromCacheByUsername or getUserByUserId, plus 'CacheService.getUserByUserNameIlike No user found for given name'; or the issue vanished after a 'cache warm-up started for tenant N' log line.

On 7.6, CacheConstants declares pvUserNameToIdCache global but pvUserIdCache per tenant (tenant_<id>:...). getUserByUserNameIlike resolves the id globally, then reads the tenant region; if that tenant was never warmed, or the user was written through under another tenant (setUserCacheByUserId only writes the caller's tenant), it returns null. Unguarded `.fullName` callers then 500. It works at Org level and 'fixes itself' after a tenant force warm-up, which makes it look environmental. Fixed with a DB read-through in CacheService.loadUserIntoTenantCache; other per-tenant regions keyed from global data can drift the same way.

**Evidence (PVS-105163):** PVS-105163: 75freshsiab-bqa NPE at Justification.groovy:78 2026-09-28 06:58 UTC; tenant 3 pvUserIdCache first warmed 2026-09-29 06:31, no failures after; CacheConstants.groovy:158 (isMultiTenant true) vs :171 (false); fail-first specs in CacheServiceSpec / JustificationGridControllerSpec.

---

## Aggregate field enabled in AGG_RPT_FIELD_MAPPING reverts to disabled after restart -> boot sync from PVAdmin SELECTABLE   <!-- learned:agg-field-enabled-reset-at-boot-by-pvadmin-selectable -->
_Learned from PVS-105510 · 2026-10-15 · confidence 0.68 · route B_

**Applies when:** A ticket says an aggregate count/statistic column was enabled but is disabled again after restart, or 'not getting enabled post restart', especially when screenshots show a direct UPDATE on AGG_RPT_FIELD_MAPPING.

For AGG_RPT_FIELD_MAPPING rows whose KEY_ID is CONFIGURABLE='1' in VW_ADMIN_APP_CONFIG (PVA-DB, and the external DBs when enabled), ENABLED is owned by PVAdmin. BootstrapService.updateDbConfigurations -> RefreshDbConfigService.updateConfigurableAggFields rewrites ENABLED from JSON SELECTABLE at every boot and on each CMT notification. So enabling a configurable count (e.g. newObsCount/REPORT_OBS_FLG, newRcCount/REPORT_PRC_FLG) by direct SQL, or by the 7.6 Agg Field Config workbook at Org level, is undone on the next restart, with no error. Fix the PVAdmin config, not the code. A separate cause of 'enabled field still not in views' is a crashing view refresh (grep 'Error while refreshing view').

**Evidence (PVS-105510):** PVS-105510: screenshots show ids 59/61 ENABLED=1 at 17:34 and 0 at 18:42 after restart; RefreshDbConfigService.groovy:302-353 UPDATE ... SET enabled = CASE key_id WHEN ... THEN SELECTABLE; called from BootstrapService.groovy:1126-1132 for PVA_DB; seed KEY_IDs REPORT_OBS_FLG/REPORT_PRC_FLG in defaultAggregateField_SAFETY.sql.

---

## Default view differs between Dashboard and Review after saving -> '(default)' label sent back as flag, propagateViews toBoolean() reads false   <!-- learned:view-defaultview-label-roundtrip-propagate-toboolean -->
_Learned from PVS-105498 · 2026-10-15 · confidence 0.85 · route B_

**Applies when:** Tickets where view state (default, sharing, flags) differs between linked view copies (Review vs Dashboard vs DrillDown) after saving from pvs-ng, or any pvs-ng payload field that is pre-filled from a backend list attribute that is a label/string.

ViewInstanceService.fetchViewInstanceList returns defaultView as a display label ('(default)' or ''), not a boolean, while pvs-ng's View model types it boolean. Anything that echoes that field back into a save/update payload sends the string. Groovy reads that string two ways: assigning to Boolean uses Groovy truth (non-empty == true), but String.toBoolean() is true only for 'true'/'y'/'1'. Code that mixes the two (updateView vs propagateViews/propagateViewstoDrillDown) acts differently on the edited copy and on its linked Dashboard/Review/DrillDown copies. Normalise the flag once at the service entry and write it back into the request map.

**Evidence (PVS-105498):** PVS-105498: ViewInstanceService.groovy:640-646 label; HEAD :497 Boolean coercion vs :1741-1744 toBoolean(); groovy -e shows true/false; save-edit-view.component.ts:226/334 forward label; ViewInstanceServiceSpec updateView cases pass with the normalisation.

---

## Audit Log Listing PDF/Excel 500 while Audit Log Details export works -> audit plugin writes to aged-out tempDirectory   <!-- learned:audit-plugin-exports-write-tempdirectory-without-mkdirs -->
_Learned from PVS-105493 · 2026-10-15 · confidence 0.80 · route B_

**Applies when:** An export 500s on a long-running server, can't be reproduced internally and is fixed by a restart, especially when the export code lives in a plugin (audit-logging, rxlogix-export) instead of pvsignal.

The audit-logging plugin (Rxlogix-Audit-Logging, AuditLogEventController.exportPdf/exportExcel) and the shared rxlogix-export library (PdfService/ExcelService.generateFile -> new FileOutputStream(path), no mkdirs) write into Holders.config.tempDirectory, which pvsignal creates only at boot. PVS-103332 fixed pvsignal's own writers via CaseFormScratchDir.resolveSharedTempDir(), but plugin/library writers are separate code lines and still fail once OS tmp cleanup removes /tmp/pvs. Exports built in memory (Audit Log Details) keep working, which tells the two apart. Fix in the plugin repo, then bump the plugin version in pvsignal build.gradle.

**Evidence (PVS-105493):** PVS-105493: AuditLogEventController.groovy:401/528 at 06abd9ea; rxlogix-export PdfService.generateFile FileOutputStream(dto.fileName); screenshot shows Details export succeeding at 06:30 and Listing exportPdf 500 at ~07:10 on 2026-10-08.

---

## Aggregate export/grid AIOOBE on some clients only -> legacy AGG_RPT_FIELD_MAPPING '#OR' label has fewer parts than code indexes   <!-- learned:agg-rpt-field-mapping-legacy-or-label-split-index -->
_Learned from PVS-105415 · 2026-10-15 · confidence 0.85 · route B_

**Applies when:** An Aggregate/ICR export or screen fails only on a client env (works internally) and only when a particular column is in the view; grep the column name with split("#OR")[ in src/main/groovy/com/rxlogix/dynamicReports and services.

AGG_RPT_FIELD_MAPPING display labels encode variants as 'A #OR B #OR C' and many pvsignal paths index split('#OR')[n] directly. Seeds are insert-only, so upgraded client DBs keep older labels with fewer parts (e.g. rationale 'Rationale(Prior Review/DSS) #OR DSS' vs current 3-part). Grid paths were hardened piecemeal (getCustomFields uses parts.last()) while export builders were not, so 'export fails only with column X selected, not reproducible internally' is usually an unguarded split index in a ReportBuilder.

**Evidence (PVS-105415):** PVS-105415: AggregateCaseAlertReportBuilder.groovy:162/205 parts[2] at HEAD 168077cd3a vs AggregateCaseAlertRestService.groovy:549-557 guarded; AggregateCaseAlertReportBuilderSpec two-part label case passes with the fix.

---

## Wrong value only on 'Due from Previous Period' ICR cases after upgrade -> carry-forward rebuilds rows from the stored raw source copy   <!-- learned:missed-case-carry-forward-reuses-raw-stored-copy -->
_Learned from PVS-105342 · 2026-10-15 · confidence 0.80 · route B_

**Applies when:** An ICR field is wrong only for 'Due from Previous Period' cases while 'New' cases read fresh from the mart are right, especially on the first run after a version upgrade.

With missedCases on, SingleCaseAlertService.processMissedCaseItem rebuilds pending cases from the previous row's stored source map (caseDataJson on 7.5+, attributes via getTransformedMap on 7.1.x), not from its persisted columns. Any normalisation applied when saving (follow-up -1 in 6.2.3, defaults, label mapping) is lost on carry-forward. Values that were correct on the previous row come out wrong only on carried-forward ('Due from Previous Period') cases, typically on the first run after an upgrade.

**Evidence (PVS-105342):** PVS-105342: SingleCaseAlertService.groovy:1209 copies caseDataJson; :536 reads followUpNumber from it; alert 474253 has 16 carried cases at (1) vs 15 new cases at (0); SingleCaseAlertServiceMissedCaseSpec.

---

## ICR column shows full long text without [...] View All -> backend ELLIPSIS_FIELDS allowlist, not pvs-ng   <!-- learned:icr-ellipsis-hardcoded-allowlist -->
_Learned from PVS-100795 · 2026-10-15 · confidence 0.80 · route B_

**Applies when:** A ticket says some ICR/grid column doesn't truncate with [...] / View All while others do, especially client-only fields that internal envs can't reproduce.

pvs-ng ICR grid clamps a cell to 3 lines with the '...' View All popover only when the server column spec sets isElipsis. SingleCaseAlertRestService.getCustomFields used to set it only for names in the hardcoded ELLIPSIS_FIELDS list, so template/client-specific fields (FDA, PVCM, custom) never clipped. Since PVS-100795 it is derived from dataType (String with no customComponent/renderFunction). Columns with a renderFunction other than plainTextRenderer/default, or with a customComponent, ignore isElipsis in pvs-ng.

**Evidence (PVS-100795):** SingleCaseAlertRestService.groovy:55-62 ELLIPSIS_FIELDS and :959 isElipsis decision; pvs-ng alert-details.component.ts:855-865 buildEllipsisColumnConfig gating; PVS-100795 screenshots (All PTs clipped, All Suspect Unique PAIs not).

---

## EBGM/EB05/EB95 ignore Division-by-Zero config while PRR/ROR honour it -> boot-only ebgmDefaultValues cache + EB05 fed from UCI (pre-7.6)   <!-- learned:ebgm-div-by-zero-defaults-boot-cache-eb05-uci -->
_Learned from PVS-100787 · 2026-10-15 · confidence 0.85 · route A_

**Applies when:** Ticket says EBGM/EB05/EB95 or subgroup EBGM scores don't reflect the Division by Zero config, or EB05 equals EB95 for zero-expected PECs, especially on 7.1.x/7.5 envs or right after a PV Admin change without restart

EBGM default (divide-by-zero) values are sent to the EBGM ML module in the getMlInfoTableData metaInfo payload (default_ebgm/eb05/eb95) from CacheService ebgmDefaultValues. Before 7.6 that cache is loaded only at boot (loadIfAbsent) and never refreshed when PV Admin saves the NEEDS_RESTART=0 *_DIV_BY_ZERO rows, and default_eb05 is read from UCI_DIV_BY_ZERO, so EB05 always equals EB95. PRR/ROR read the config fresh in the mart, so they look right. On 7.6 PVS-93503 fixed both (rebuildEbgmDefaults on DB-config refresh; EB05<-LCI). Diagnose by comparing displayed scores with VW_ADMIN_APP_CONFIG values before and after the change.

**Evidence (PVS-100787):** PVS-100787: 71formal pva VW_ADMIN_APP_CONFIG PVA-DB 3.99/1.99/9.99 (updated 2026-05-08 11:15) vs screenshot EBGM 3.99 / EB05 9.99 / EB95 9.99 under config 2/4/6; origin/release_7.1.3 AggregateExecutorService.groovy:586 default_eb05 <- UCI; CacheService.groovy:193 loadIfAbsent only; 7.6 CacheService.groovy:2069 rebuildEbgmDefaults

---

## Case Detail 404 after an action on a Spotfire-opened case -> params.getInt drops decimal-formatted '3.00' version   <!-- learned:spotfire-decimal-version-getint-null -->
_Learned from PVS-99785 · 2026-10-15 · confidence 0.80 · route B_

**Applies when:** A screen opened from a Spotfire analysis link works on the first load but 404s or loses state on the next interaction; the link's query string has decimal-formatted numbers; grep the controller for params.getInt/getLong on those params.

Spotfire/PVR analysis links into PVS pass numeric ids formatted as decimals (version=3.00). The first GET works because most paths take the version as a String, but any code using GrailsParameterMap.getInt/getLong silently gets null (TypeConvertingMap catches NumberFormatException). The page then renders empty hidden fields, and the next client re-post (version dropdown, prev/next) sends an empty id, hitting the controller's guard page (errors/errorCaseDetail 'Carriage return/Enter is not allowed', 404).

**Evidence (PVS-99785):** PVS-99785: video URL caseDetail?caseNumber=100014_CASE_NUM_3&version=3.00; CaseInfoController.prepareCaseDataDTO :304 used params.getInt('version'); grails-core 6.1.2 TypeConvertingMap.getInt('3.00') -> null; case_diff.js :46-50 posts $('#version').val() when #caseVersion is empty.

---

## ICR signal-column filter returns wrong cases -> advanced filter compares per-value picks against a STRING_AGG projection   <!-- learned:icr-aggregated-signal-column-filter-vs-string-agg -->
_Learned from PVS-99774 · 2026-10-15 · confidence 0.72 · route A_

**Applies when:** An ICR/SCA column filter or advanced filter on a multi-value computed column (signals, tags, other aggregated lists) returns too few or too many cases, typically only for cases that have more than one value.

Since PVS-102812 the ICR data-list SQL projects signalsAndTopics and allSignalsByCaseNumber as per-alert STRING_AGG subqueries (comma-joined), while the suggest/checkbox list fans out to individual signal names. AlertService.advancedFilterSql maps these fields through columnFilterAliasMap to the aggregate alias and the generic handleOtherOperators (UPPER(col) IN / NOT IN / NOT LIKE), so EQUALS misses multi-signal cases, NOT_EQUAL fails to exclude them, and DOES_NOT_* drops NULL (no-signal) rows. No error is raised; the results are just wrong. Filter such columns with [NOT] EXISTS against the source link table on b.actualCaseNumber / b.ids instead.

**Evidence (PVS-99774):** PVS-99774: 75freshsiab-bqa tenant 4, case 20260600018 = 'BAC1 Signal-AK,Signal_1'; HEAD clause UPPER(allSignalsByCaseNumber) IN (UPPER('Signal_1')) excluded it, EXISTS on CASE_NUMBER_SIGNAL_MAP included it; AlertService.groovy getColumnFilterAliasMap (~:17100) and SqlGenerationService ALL_SIGNALS_BY_CASE_NUMBER_SUBQUERY.

---

## pvs-ng column-filter suggestions empty ('No Matches') but grid fine -> URL has archived=false, ui-sdk treats 'false' as true   <!-- learned:ui-sdk-archived-query-param-truthy-string -->
_Learned from PVS-99538 · 2026-10-15 · confidence 0.82 · route B_

**Applies when:** A pvs-ng alert-details ticket where column-filter suggestion lists are empty or wrong only when the screen is reached from a particular link (action modal, history, comments, email), while the grid rows are correct; check the address bar for archived=false.

@rxlogix/ui-sdk datatable sets dtService.isArchived = !!(queryParams['archived'] || false) and sends it as isArchived in every fetchSuggestionList POST, while pvs-ng's own grid parses archived === 'true'. Any backend- or frontend-built pvs-ng link carrying archived=false makes the grid load live rows but the suggestion list query Archived*Alert with the live exec config id -> 'No Matches' for every column. Emit archived only when true.

**Evidence (PVS-99538):** PVS-99538: video URL ?configId=37157&callingScreen=review&archived=false; ui-sdk 7.6.0-beta10 rxlogix-ui-sdk-datatable.mjs:2544 and :1714; SuggestionService.groovy:453; ActionService.groovy:1174 (also AlertCommentService:1867, ProductEventHistoryService:98)

---

## Hiding/adding a Spotfire date-range option breaks data-source enabling -> multi_datasource_dictionary.js indexes options by position   <!-- learned:spotfire-daterange-js-positional-option-index -->
_Learned from PVS-99207 · 2026-10-15 · confidence 0.80 · route B_

**Applies when:** A ticket to hide, add or reorder a Spotfire date-range option on the alert configuration screen, or to drop a key from the Spotfire analysis-status map for some clients.

The aggregate alert configuration Spotfire Date Range select (#spotfireDaterange) is enabled/disabled per data source in multi_datasource_dictionary.js disableEnableDateRange using hard-coded option positions (0-9) matching DateRangeEnum.newPeriodicReportTemplateDateRangeOptions order. Any server-side change to that option list (filtering by a flag, adding a range) shifts the slots and silently enables/disables the wrong FAERS/VAERS/Data Mining ranges. Since PVS-99207 the select carries data-range-order with the unfiltered order and the JS resolves by value; keep that attribute in sync. Also, alert-details JS (agg_case_alert_details.js ~3909) dereferences analysisStatusJson.CUMULATIVE_EX_NARRATIVE/PR_DATE_RANGE_EX_NARRATIVE unguarded, so SpotfireService.getAnalysisStatus-style maps must always contain those keys. In PVS the 'regulatory authority / FDA build' flag is custom.qualitative.fields.enabled.

**Evidence (PVS-99207):** PVS-99207: multi_datasource_dictionary.js:54-55 at HEAD 3653793c9c built daterangeList from option:eq(0..9); ViewHelper.getNewDateRangeReportSection order; prior closed PR #18891 removed CUMULATIVE_EX_NARRATIVE from the status map while agg_case_alert_details.js:3909 reads .CUMULATIVE_EX_NARRATIVE.status unguarded.

---

## User view named 'System View' missing/undeletable -> system view detected by name instead of null owner   <!-- learned:system-view-identified-by-name-not-owner -->
_Learned from PVS-97448 · 2026-10-15 · confidence 0.85 · route B_

**Applies when:** A view appears in the view tabs but not in the Edit/View Manager list, can't be edited or deleted, or edits the wrong view, especially for a user view whose name matches a seeded view, or on upgraded envs.

pvs-ng (save-edit-view, alert-details-tools) and pvsignal ViewInstanceRestController.deleteView treated any view named Constants.Commons.DEFAULT_VIEW ('System View') as the seeded system view. ViewInstance.name is unique only per (user, alertType), and old builds let users save that name, so upgraded envs can hold user-owned 'System View' rows that show in the tab bar but are hidden from View Manager and blocked from delete. The real discriminator is owner == null (viewUserId null in the fetchViewInstances payload; ViewInstance.isSystemView()). Many boot/sync paths in ViewInstanceService still match DEFAULT_VIEW by name.

**Evidence (PVS-97448):** PVS-97448: save-edit-view.component.ts:100 name filter; ViewInstanceRestController.groovy:112 name-based delete guard; ViewInstance.groovy unique: ['user','alertType']; video audit log 11-Sep-2024 'System View' with User=Abhay.Goel.

---

## Configuration export sheet blank or only 'Enable' filled -> business.config.export.map keys don't match ConfigManagementService.columnsMapping   <!-- learned:business-config-export-sheet-key-drift -->
_Learned from PVS-97369 · 2026-10-15 · confidence 0.82 · route A_

**Applies when:** A PVS configuration-export ticket where some sheets are empty or only partly filled while the UI shows the data; compare the workbook's sheet names with columnsMapping keys and VW_ADMIN_APP_CONFIG business.config.export.map.

ConfigManagementService.exportBusinessConfiguration creates a sheet for every key in the DB app config business.config.export.map, but fills it only via columnsMapping[sheetName]. A sheet name or column the code doesn't know produces a header-only sheet or empty columns, with no error. PVS-30631 (7.0) renamed sheets (Disposition->Dispositions, Topic Category->Risk Topic Category, Business Configuration->Business Rule, legacy Business Rule->Sub Rule, Business Rule Export->Business Rule (View Only)), so envs carrying an older map export blank sheets. Legacy 'Business Rule' meant sub-rules, so only the shared 'Enable' column fills. Fix the config from APP_CONFIG_PVS.csv, not the code.

**Evidence (PVS-97369):** PVS-97369: attached export sheets Disposition/Topic Category/Business Configuration/Business Rule Export header-only; columnsMapping at ConfigManagementService.groovy:145-208 lacks those keys; fdr-custom's current map uses the new names.

---

## Hierarchy alert empty after failed re-run -> children archive previous data before the grouped alert's isLatest flips   <!-- learned:hierarchy-child-archives-before-group-latest-switch -->
_Learned from PVS-96883 · 2026-10-15 · confidence 0.72 · route B_

**Applies when:** A hierarchy/grouped aggregate alert shows no rows or partial rows after a failed or interrupted re-run, especially when the footer says 'filtered from <large> total entries' with no filter applied.

Hierarchy (alert-bursting) aggregate alerts show data through GroupedAlertInfo.execConfigList. Children run per node via HierarchyAlertExecutorJob -> processAlertExecutionAndData -> saveQuantData -> AggregateCaseAlertService.createAlert, which archived the child's previous agg_alert rows as soon as that child finished. GroupedAlertInfo.isLatest only flips after all children finish (updateOldGroupedConfigWithDispCounts), so any mid-run failure leaves the latest grouped alert pointing at archived rows: the grid shows 0 rows 'filtered from N total', where N is the stale dispCounts. Since PVS-96883 the child archive runs at hierarchy completion (ReportExecutorService.archivePreviousHierarchyChildAlerts).

**Evidence (PVS-96883):** PVS-96883: AggregateCaseAlertService.groovy:581-588 archive in createAlert at HEAD 3653793c9c; ReportExecutorService.startAlertBurstingExecutionByLevels level 2 -> AlertService.updateOldGroupedConfigWithDispCounts sets isLatest; AlertService.getTotalCount:5707 uses GroupedAlertInfo.dispCounts; screenshot 'Showing 0 to 0 of 0 entries (filtered from 32,903 total entries)'.

---

## Spotfire status stuck on clock (SCHEDULED) after alert COMPLETED for FAERS/VAERS -> PVS still saving the source case series into the mart   <!-- learned:spotfire-scheduled-until-mart-case-series-saved -->
_Learned from PVS-94275 · 2026-10-15 · confidence 0.72 · route A_

**Applies when:** A ticket says Spotfire is 'scheduled' or the clock icon persists after the alert completed, especially FAERS/VAERS/VigiBase, or the Spotfire team says the job ran fast. Grep the app log for 'Time taken to save the Case Series' and 'Calling generateSpotfireReport()', and compare spotfire_job_instances.date_created with ex_status.end_time.

For aggregate alerts with Spotfire, ex_status.spotfire_execution_status stays SCHEDULED until AggregateCaseAlertService.generateReportsInBackground has saved every interval/cumulative case series into the source mart (AlertService.saveCaseSeriesInMart -> PKG_QUERY_HANDLER.f_save_cstm_case_series). Only then does generateSpotfireReport set GENERATING and submit the job. External sources (FAERS/VAERS) have huge case series, so a slow GTT load (per-row literal INSERTs before 2026-04) delays submission by up to ~2h. Spotfire's JOB_INSTANCES then shows a fast job created long after the alert, which looks like a Spotfire overload. Any exception in that background task used to leave SCHEDULED forever, because the Promise onError only rethrew.

**Evidence (PVS-94275):** siabformal 2026-01-23 EC 97713: 'Time taken to save the Case Series OQ_005_FAERS1 in DB : 2189.328secs' (618242 cases), generateSpotfireReport at 12:56:27 vs alert end 12:08:00; lags 47m-1h45m for ex 73829/97713/59765; AggregateCaseAlertService.groovy:5142-5154 at HEAD 3653793c9c; executionStatus.js:321 SCHEDULED -> clock.

---

## Batch Lot / Product Group API 500 java.io.IOException -> PVCC RabbitMQ publish, not pvsignal   <!-- learned:pvcc-batchlot-500-ioexception-is-rabbitmq-publish -->
_Learned from PVS-93696 · 2026-10-15 · confidence 0.75 · route B_

**Applies when:** A batch lot or product group API ticket showing 500 java.io.IOException from pvcc swagger, or a PVCC log with 'Connection reset' from ForgivingExceptionHandler / 'sending to Queue' with no 'sent to Queue'.

The /pvcc/api/batchLot/importBatchLotData and productGroups APIs live in the separate pvcc-api service. PVCC authenticates against pvsignal (/signal/api/token/authentication), then publishes to RabbitMQ; its own @RabbitListener later calls pvsignal. A 500 with message java.io.IOException is the AMQP publish failing (broker unreachable or connection reset), not pvsignal. PVCC QueueConfig.connectionFactory() sets only host/username/password, so spring.rabbitmq.port and SSL settings in the .pvcc config are silently ignored (always plain AMQP on 5672).

**Evidence (PVS-93696):** PVS-93696: PVCC log 2025-09-27 shows auth 200 OK then 'sending to Queue' plus a continuous AMQP Connection reset loop to 10.100.21.73:5672; pvcc-api ClientDataController.java:83 convertAndSend; QueueConfig.java:96-102 has no port/SSL; pvsignal has no AMQP code.

---

## Embase query alert != grid column filter -> Elsevier phrase search vs PVS substring ilike, plus a saved query copy   <!-- learned:embase-query-alert-vs-grid-filter-semantics -->
_Learned from PVS-92980 · 2026-10-15 · confidence 0.60 · route B_

**Applies when:** A ticket says an Embase query-based literature alert returns different rows than the same criteria as grid column filters, or a partial value returns nothing.

Embase literature alerts built from a PVR query send a field-scoped Embase search to Elsevier: CONTAINS becomes 'v':code (phrase/word match), EQUALS becomes 'v'/code (exact). The Embase grid's column filters are SQL ilike '%v%' substring matches, so partial terms (e.g. CAS '146-91-') never match through the API, and 'ct' (Citation) is not the grid's 'Citation Title' ('ti'). The alert also keeps a saved literatureQueryParametersJson copy; create.gsp/edit.gsp rebuild from it, so editing the PVR query later does not change the alert's search string.

**Evidence (PVS-92980):** PVS-92980: LiteratureAlertService.groovy:3349-3369 operator mapping; :1856 ilike; edit.gsp:62 createSearchStringFromJson; screenshots show 'The Lancet'/jt under a CONTAINS query and 146-91-:rn = 0 hits in Postman.

---

## 500 on screens reading alert-field labels on 7.6 -> NULL DISPLAY on unlabelled newUdNCount slots   <!-- learned:agg-field-null-display-ud-count-slots -->
_Learned from PVS-105945 · 2026-10-17 · confidence 0.86 · route A_

**Applies when:** A 7.6 screen or export that builds field or filter lists returns 500 with 'Cannot invoke method contains()/split() on null object' on a display-label line; check whether the list includes disabled fields and query AGG_RPT_FIELD_MAPPING WHERE DISPLAY IS NULL.

On 7.6 the mart field mapping (AGG_RPT_FIELD_MAPPING / VW_AGG_RPT_FIELD_MAPPING) contains user-defined count slots newUd1Count..newUd20Count with DISPLAY NULL and ENABLED 0 until a tenant labels them. Caches filtered to enabled fields are safe, but alertFieldService.alertFields(dbType, alertType) without enableCheckFlag (e.g. the ADHOC_DATA_MINING list) includes them. Any code that calls display.contains/split on that list throws an NPE and fails the whole request.

**Evidence (PVS-105945):** PVS-105945: custom-formal 2026-10-16 16:06-16:10 UTC NPE at AdhocDataMiningService.groovy:1780 from DataMiningResultRestController.fetchAlertDetails; pva AGG_RPT_FIELD_MAPPING ids 928-947 DISPLAY NULL, ENABLED 0.

---

## Resolve to PT / SOC expansion short by ~1/3 -> PRIMARY_SOC_FG='Y' filter inherited from ADMC   <!-- learned:resolve-to-pt-primary-soc-filter-drops-secondary-pts -->
_Learned from PVS-105932 · 2026-10-18 · confidence 0.85 · route A_

**Applies when:** A ticket says resolving or expanding a MedDRA SOC/HLGT/HLT to PT misses some PTs compared with a PVR_MD_HIERARCHY query; compare GROUP BY PRIMARY_SOC_FG counts with the reported number.

Queries that expand a SOC/HLGT/HLT to PTs over VW_PVR_MD_HIERARCHY_DSP with PRIMARY_SOC_FG = 'Y' return only primary-path PTs (e.g. Psychiatric disorders 584 of 934). Testers compare against PVR_MD_HIERARCHY without the flag, so the count is short with no error. ADMC's getPTCodeFromHigherLevels intentionally keeps the filter; Important Events Resolve to PT should not.

**Evidence (PVS-105932):** PVS-105932: SignalQueryHelper.getPtTermsFromHigherLevels / getPtCodesByHigherLevelCode; pva PVR_MD_HIERARCHY dict 100281 Psychiatric disorders Y=584, N=350; exported 584 PTs.

---

## User settings 'reset after deployment' on 7.6 -> setting moved from Preference to PVUSER_TENANTS without carry-over   <!-- learned:preference-to-user-tenant-move-drops-saved-settings -->
_Learned from PVS-105919 · 2026-10-18 · confidence 0.88 · route A_

**Applies when:** A ticket says users' saved layout/preferences/hamburger options were reset after a 7.6 deployment for many users. Compare count(non-null) of the column on preference vs pvuser_tenants and check databasechangelog dateexecuted for the column-add changeset.

7.6 moves per-user UI settings from the global PREFERENCE row to per-tenant PVUSER_TENANTS columns (signalAssessmentOptions PVS-105222, agg/scaAlertCriteriaOptions PVS-105425). The changesets only add the columns and the getters read only UserTenant, so every user's saved setting looks reset after the deploy that adds the column, with no error. The legacy PREFERENCE value is still there: fall back to it on read (or backfill), and keep writes per tenant.

**Evidence (PVS-105919):** PVS-105919: 75freshsiab-bqa preference 315 SCA layouts vs pvuser_tenants 34; changeset 20261013-pvs105425-01 ran 2026-10-15 14:36; UserService.groovy:1327-1333 at c33a4dcbfe read only findUserTenant(userId).

---

## Control-Panel import made tenant-aware -> shared read folder becomes a cross-tenant file collision   <!-- learned:control-panel-import-shared-folder-vs-tenant-scoped-log -->
_Learned from PVS-105405 · 2026-10-18 · confidence 0.80 · route A_

**Applies when:** A 7.6 ticket where an upload/import 'succeeds' but every record fails for tenant users, or any fix that adds tenant_id to an *_IMPORT_LOG table whose files live in a shared config folder (grep 'folder.base as String + "/read"').

pvsignal Control-Panel file imports (IBD/TA, Product Assignment, Import Configuration) queue a log row and a file in <base>/read, and the controller rejects duplicate names via a count on the log table. Once the log gets tenant_id (RLS), that duplicate check becomes per tenant while the folder is still shared, so two tenants uploading the same file name overwrite each other and the job (which finds the file by name) can process another tenant's data. Making such an import tenant-aware therefore needs per-tenant folders (tenant_<id>/read|upload|fail|logs) as well as the allTenantId() queue read and withId(log.tenantId) binding, plus a FAILED path when the queued file is missing.

**Evidence (PVS-105405):** PVS-105405: IbdtaGroupImportController.upload countByImportedFileNameAndStatusInList + shared <base>/read (HEAD c33a4dcbfe); ProductAssignmentImportService.groovy:73-104 already uses tenant_<id> folders; log 2026-10-06 10:29 'Total records imported: 6' -> 'IB and TA Group List to be processed: 0'.

---

## ICR/case-series Version:0 and empty Case Detail -> drill-down PVR template missing Case ID/Version Number   <!-- learned:icr-version-zero-from-template-missing-fields -->
_Learned from PVS-105261 · 2026-10-18 · confidence 0.85 · route A_

**Applies when:** Case links show (0)/Version:0 or Case Detail sections are all '-' for a whole alert or case series; check single_case_alert.case_data_json->>'masterVersionNum' IS NULL for the exec config and compare with cll_templt/rpt_field_info for its pvr_template_id.

SCA case_version is read from the PVR template output (masterVersionNum via icr.fixedFieldMap) and silently defaulted to 0 in SingleCaseAlertService.saveFieldsInSingleCaseAlert. If the imported template or the mart DP SQL lacks Version Number, every case shows Version:0 and Case Detail (version=0) renders empty, with no error logged. This is a template/config problem, not code; previously created rows stay at 0 after the template is fixed.

**Evidence (PVS-105261):** PVS-105261: 75freshsiab-bqa exec config 113, SCA 8762/8763 case_version 0 with masterVersionNum null; all 1426 version-0 rows have a null json version; none after the 2026-10-13 template refresh; SingleCaseAlertService.groovy:522.

---

## Export audit detail missing 'Output Format' -> action never put outputFormat in params   <!-- learned:export-audit-output-format-needs-params-outputformat -->
_Learned from PVS-105954 · 2026-10-19 · confidence 0.90 · route A_

**Applies when:** A ticket says an export's audit details lack Output Format (or show it for one export option but not another on the same screen).

SignalAuditLogService.createAuditForExport -> prepareChildDataForNonCriteria adds the 'Output Format' child row only when the params map passed in contains outputFormat. Export actions that always produce a fixed format (XLSX) and whose link carries no outputFormat param log audits without that row, while sibling exports on the same screen that set params.outputFormat show it. Testers often name the wrong export option; match audit_log.date_created against the controller's export log lines to tell which action wrote the entry.

**Evidence (PVS-105954):** PVS-105954: audit 1101937 (no Output Format) at 14:28:07 = EmergingIssueController.exportReport:447 log line; PT-detail exports set outputFormat and have it; SignalAuditLogService.groovy:426-427.

---

## GSP screen async export: alert toast text and no progress bar -> shared AsyncExportCapable message + asyncExportHandler.js drops EXPORT_PROGRESS   <!-- learned:gsp-async-export-handler-ignores-progress-and-alert-toast -->
_Learned from PVS-105953 · 2026-10-19 · confidence 0.62 · route A_

**Applies when:** A ticket on a non-alert GSP screen (Important Events, case detail, ad-hoc, etc.) says the async export toast mentions alerts, or that no progress bar or percentage shows while the export runs

Classic (GSP) screens that queue exports go through AsyncExportCapable.handleAsyncExport and signal.asyncExport (asyncExportHandler.js). The trait's success toast was written for alert grids ('do not update the alert output'), and the GSP handler only acted on EXPORT_STATE_CHANGE, so the EXPORT_PROGRESS pushes from ExportProgressReporter never reached the page. pvs-ng alert screens show a progress bar from the same messages, so testers compare against them. Fix per screen: pass successMessage and opt in with showProgress.

**Evidence (PVS-105953):** PVS-105953: AsyncExportCapable.groovy:100-102 hard-coded message; asyncExportHandler.js _onWsMessage returned on any type other than EXPORT_STATE_CHANGE; ExportProgressReporter.groovy:89 pushes EXPORT_PROGRESS; 75freshsiab-bqa log 2026-10-18 14:34:46 IMPORTANT_EVENTS_PT_DETAILS enqueued, 2313 rows in 46557 ms

---

## Audit Log Entity dropdown missing an entity -> pvsignal audit.custom.module.names hardcoded list   <!-- learned:audit-entity-dropdown-hardcoded-module-list -->
_Learned from PVS-105952 · 2026-10-19 · confidence 0.90 · route A_

**Applies when:** A ticket says an audit log entity shown in the grid is not available in the Entity dropdown/filter. Compare SELECT DISTINCT module_name FROM audit_log with audit.custom.module.names.

The audit-logging plugin's AuditLogEventController.list builds the Entity dropdown only from config audit.custom.module.names (pvsignal application.groovy) when that key is set, and ignores auditLogConfig.json and stored data. SignalAuditLogService.createAuditForExport writes '<module>: Export' (or ': Generate'), so every new export audit needs a matching list entry, or it shows in the grid but can't be filtered. Several export names on 7.6 are missing or mis-cased.

**Evidence (PVS-105952):** PVS-105952: application.groovy:695-742 lacked 'Important Events: Export'; AuditLogEventController.groovy:120-121; SignalAuditLogService.groovy:378; 75freshsiab-bqa audit_log 74 'Important Events: Export' rows; AuditLogEntityDropdownSpec already guards EDI/AI entities the same way.

---

## Event side effect never happens and nothing is logged after an 'after commit' fix -> Grails 7 notify called from a manual afterCommit is dropped   <!-- learned:grails-notify-inside-aftercommit-dropped -->
_Learned from PVS-105390 · 2026-10-19 · confidence 0.85 · route A_

**Applies when:** A subscriber-written side effect (history, activity, audit, email batch) stops appearing after a change that added registerSynchronization/afterCommit around notify, the publishing request commits without error, and grep finds no subscriber or Hibernate error.

On Grails 7 (pvsignal 7.6), AbstractEventBus.notify(Event) already defers delivery to AFTER_COMMIT whenever transaction synchronization is active. Calling notify from a hand-written TransactionSynchronization.afterCommit() registers a new sync during the afterCommit phase. Spring iterates a snapshot, so that sync never gets afterCommit, and Grails' afterCompletion ignores AFTER_COMMIT. The event disappears with no exception or log line. A plain notify inside @Transactional is already after commit. Specs that metaClass-mock notify cannot see this; use a real ExecutorEventBus via service.targetEventBus with a real transaction-manager commit.

**Evidence (PVS-105390):** PVS-105390: AlertLevelReviewService.groovy:317-334 at abb431ff8e (PR #20881); 75freshsiab-bqa alert_level_review 1039274 committed 2026-10-19 06:46:29.069 with 0 alert_level_status_history and 0 ALR_ACTIVITIES rows and no ERROR; grails-events 7.2.3 AbstractEventBus.notify(Event) -> notify(Event, AFTER_COMMIT) and EventTriggerTransactionSynchronization.afterCompletion handling only AFTER_COMPLETION/AFTER_ROLLBACK.

---

## pvs-ng modal/screen ignores a server error message or stays disabled although the backend responded -> zoneless app, HTTP callback writes fields without markForCheck   <!-- learned:pvs-ng-zoneless-http-callback-no-render -->
_Learned from PVS-105792 · 2026-10-24 · confidence 0.88 · route A_

**Applies when:** A pvs-ng ticket says a message/validation/list never appears or a button stays disabled after an action, it works on a zone-based env (siabformal, 7.1.x), and the pvsignal log shows the endpoint answered quickly with no error.

pvs-ng 7.5/7.6 (Angular 21+) bootstraps with bootstrapApplication and app.config.ts has no provideZoneChangeDetection, so Angular's default zoneless scheduler is active even though zone.js is still in polyfills. HttpClient completion only calls scheduler.notify(11), which sets no dirty flag, so plain field writes in a subscribe callback (showAlert, isSubmitting, lists) are not rendered, even in ChangeDetectionStrategy.Eager components. The backend is correct and logs nothing. Fix per component with ChangeDetectorRef.markForCheck() (or signals), as in new-form-modal 6a4f3c27. State-only unit specs pass, so assert DOM under provideZonelessChangeDetection().

**Evidence (PVS-105792):** PVS-105792: 75freshsiab-bqa 2026-10-13 05:40:52 exportCaseForm id 1409 filename 'generate' ended in 5 ms with case_form id 187 already present (TXN_FAILURE branch, SingleCaseAlertRestController.groovy:1041-1043); @angular/core 21.2.22 internalCreateApplication adds provideZonelessChangeDetectionInternal(); HttpInterceptorHandler finalize -> PendingTasks -> notify(11) with no dirty flag; zoneless spec fails at HEAD and passes with markForCheck in generate-modal.component.ts:161.

---

## Case/compare tree shows two selected sections -> 'active' class and jstree-clicked styled the same by pv-tree   <!-- learned:jstree-pv-tree-active-vs-clicked-double-highlight -->
_Learned from PVS-100118 · 2026-10-24 · confidence 0.80 · route B_

**Applies when:** A ticket says two tree sections are highlighted, or tree clicks behave differently after collapsing a parent, on caseDetail, compareVersions or evdasCaseDetail screens (any #caseDetailTree jstree).

The ui jar's jstree 3.3.4 (vendorUi/jsTree/jstree.js) adds class 'pv-tree' to every tree's root <ul>, and pvs_app_css.css styles '.pv-tree li a.active' and '.pv-tree li a.jstree-clicked' identically (bold #23527c). Case Detail and Compare screens use per-anchor click handlers that add 'active' and return false (skipping jstree) when the target container exists, and let jstree select otherwise, so the two highlights never clear each other. Those per-anchor handlers are bound right after .jstree({data: array}); jstree may build the tree in a background worker and redraw_node replaces anchors, so the bindings and hrefs can be missing. Use a delegated handler bound before .jstree(), with stopImmediatePropagation and deselect_all(true) + select_node(node, true), so jstree's selection is the only highlight.

**Evidence (PVS-100118):** PVS-100118: jstree.js:516 (ui-7.6.0-M1) root ul class pv-tree; pvs_app_css.css:1426-1433; compare_versions.js:84-101 at 65948bc058; headless-Chrome harness at HEAD: 'Device Information[ clicked]' + 'Case Narrative[active]' after two clicks, a single 'clicked' with the fix.

---

## PVS pages slow/hang when PVR is unreachable -> render-time PVR GET over timeout-less restTemplate with 3 retries   <!-- learned:pvr-render-time-call-no-timeout-resttemplate -->
_Learned from PVS-101083 · 2026-10-26 · confidence 0.70 · route B_

**Applies when:** A ticket reports PVS screens slow or hanging while PVR (or another integrated app) is down or unreachable, and internal 'PVR stopped' testing cannot reproduce it.

The shared restTemplate bean (resources.groovy) sets only an error handler, so it has no connect/read timeout, and ReportIntegrationService.get() retries 3 times. Any PVR call made while building a page model (e.g. getCioms1Id on Signal details and alert create/edit) blocks the page while PVR hangs. Stopping PVR on a test box gives connection-refused and fails fast, so internal testing shows no slowdown.

**Evidence (PVS-101083):** PVS-101083: ValidatedSignalController.groovy:569 cioms1Id model entry; ReportIntegrationService.get() retryCount 3; resources.groovy:410 restTemplate with no request factory; ticket comment confirming slowness ended when PVR became reachable.

---

## Embase field looks right on Alert Details but wrong on Signal / report / archived views -> normalisation lives only in EmbaseLiteratureAlert.toDto   <!-- learned:embase-field-display-normalised-only-in-todto -->
_Learned from PVS-100168 · 2026-10-26 · confidence 0.85 · route B_

**Applies when:** A ticket says an Embase literature value (authors, organizations, chemicals and similar) displays differently on the signal's Safety Observations tab, in a signal report or in archived alerts than on Literature Alert Details.

Embase literature fields are stored raw from the Elsevier XML: multi-valued fields are newline-joined, and authors are concatenated per <author-group>, so they repeat across affiliations. The Embase Alert Details grid formats them in EmbaseLiteratureAlert.toDto. Other consumers (ValidatedSignalService.composeDataLiterature for the signal's Literature Review Observations, the signal summary report mapping, ArchivedEmbaseLiteratureAlert.toDto) read the raw column, so the same article looks different there. Fix by sharing one formatter (BaseLiteratureAlert.formatAuthors since PVS-100168), not by patching one consumer.

**Evidence (PVS-100168):** PVS-100168: EmbaseLiteratureAlert.groovy:131 deduped while ValidatedSignalService.groovy:3231 and ArchivedEmbaseLiteratureAlert.groovy:129 returned raw articleAuthors; LiteratureAlertService.handleAuthorGroup:3739 appended per author-group; screenshots of signal 6183165 vs Alert Details configId 6204133.

---

## 'Module X has no async export' -> check AsyncExportCapable + ExportMessageHandlerService registry; it's a feature gap, not a bug   <!-- learned:async-export-coverage-check-exportmessagehandler-registry -->
_Learned from PVS-93758 · 2026-10-26 · confidence 0.90 · route B_

**Applies when:** A ticket asks for async/large/'increase row limit' export on a specific module, or reports that a module's export doesn't queue/show progress while others do.

PVS-94961 async export is opt-in per module: a controller must implement AsyncExportCapable and call handleAsyncExport, DomainExportType needs a domain/type, ExportMessageHandlerService.initExportHandlerRegistry must register a request-independent service method, and the pvs-ng screen must use ExportService.handleAsyncExportResponse/restoreExportStates. A module missing all four (e.g. ADMC's DataMiningResultController) is an unimplemented requirement. Treat it as a story, not a code fix.

**Evidence (PVS-93758):** PVS-93758: DataMiningResultController.groovy:47 (no AsyncExportCapable), :218-368 synchronous exportReport; ExportMessageHandlerService.groovy:104-138 registry lacks ADMC; DomainExportType.groovy has no ADMC constant.

---

## Custom SQL background-query values not saved / bind key unreplaced in ViewSQL -> blankParameters.js names fields '.qev[n].*'   <!-- learned:custom-sql-param-leading-dot-name-not-bound -->
_Learned from PVS-82743 · 2026-10-26 · confidence 0.88 · route B_

**Applies when:** A ticket says a Custom SQL (PVR) background or foreground query parameter isn't kept on an alert, or ViewSQL shows a ':name' bind key unreplaced, on any datasource. Inspect the posted field names in DevTools before blaming the execution path or a FAERS-specific config copy.

PVS alert screens add Custom SQL parameter inputs with appendNewCSQLContainers (app/pvs/configuration/blankParameters.js). It built names as namePrefix + '.' + type, and the alert screens pass namePrefix '', so the form posted '.qev[0].key/.value'. AlertController.assignParameterValuesToAlertQuery only reads 'qev[n].*', and GrailsParameterMap doesn't normalise the leading dot, so alertQueryValueLists is silently empty and SqlGenerationService leaves ':param' in GTT_QUERY_SETS. Query-builder blanks (appendNewQEVContainers) were fine, so only Custom SQL parameters broke, for every datasource. PVR's copy of blankParameters.js is the reference implementation.

**Evidence (PVS-82743):** PVS-82743: blankParameters.js:1303-1304 at 59b4836149; alert_query_utils.js:858 passes ''; AlertController.groovy:439 containsKey('qev[0].key'); headless-Chrome harness HEAD vs fix; GrailsParameterMap check; pvreports blankParameters.js:1455 has no dot.

---

## Field shows in audit trail despite plugin defaultIgnore -> domain's own auditable.ignore replaces the default   <!-- learned:audit-domain-ignore-list-replaces-plugin-default -->
_Learned from PVS-105454 · 2026-10-26 · confidence 0.85 · route B_

**Applies when:** A ticket says a technical field (tenantId, version, dateCreated...) appears in audit details for some entities but not others, or after a plugin defaultIgnore change did not take effect.

RxAuditLogListener/AuditLogListener.ignoreList(domain) returns the domain's auditable.ignore list (or getCustomIgnoreProperties()) INSTEAD of the plugin defaultIgnore, never merged. A field added to the plugin defaultIgnore (e.g. tenantId in PVS-104683) still gets audited for every domain that declares its own ignore list. Fix by adding the field to each such domain's effective list (getCustomIgnoreProperties wins over the static list). Constants.AuditLog.PLUGIN_DEFAULT_IGNORE is a stale copy that lacks tenantId.

**Evidence (PVS-105454):** PVS-105454: Rxlogix-Audit-Logging AuditLogListener.groovy:295-310; M2 jar plugin.groovy:19 defaultIgnore has tenantId; screenshots auditLogEvent/show/3858896 (Action) Tenant Id 1; Action.groovy:27 ignore list lacked tenantId; AuditTenantIdIgnoreSpec.

---

## Spotfire report blank for a tenant user on 7.6 -> username-only token row stuck on another tenant   <!-- learned:spotfire-blank-mt-username-token-tenant-row -->
_Learned from PVS-106345 · 2026-10-26 · confidence 0.85 · route A_

**Applies when:** Spotfire dashboard (SOM/AOM/data analysis) blank for multi-tenant users while rx_validate without X-TENANT-ID succeeds; grep logs for uc_spotfire_sessiontoken_col and compare spotfire_session.tenant_id with the tenant_id in the Spotfire URL.

Spotfire auth token = SecurityUtil.encrypt(secret, username), identical in every tenant, but spotfire_session is RLS tenant-scoped with a global unique token constraint. Spotfire's rx_validate callback sends X-TENANT-ID (trusted action), so it only sees the row if it carries that tenant. A tenant-scoped findByToken in addAuthToken cannot see another tenant's row, and the insert fails on uc_spotfire_sessiontoken_col (caught and logged only), so the row stays on the first tenant and validation returns Failed -> blank Spotfire.

**Evidence (PVS-106345):** PVS-106345: 75freshsiab-bqa spotfire_session 1364015 User1 tenant 9999999 vs tenant_id=4 in URL; SpotfireService.addAuthToken:1131 duplicate-key errors 2026-10-26 12:11-12:50 UTC; TenantContextInterceptor TENANT_HEADER_TRUSTED_ACTIONS ['spotfire:rx_validate'].

---

## REST screen 404/empty only for tenant users -> controller missing from AllExceptRestAPIInterceptor excludes   <!-- learned:rest-controller-missing-from-allexceptrestapi-excludes -->
_Learned from PVS-106343 · 2026-10-26 · confidence 0.90 · route A_

**Applies when:** A pvs-ng screen 404s or shows no data for tenant users only. The pvsignal log shows 'moved session tenant null -> N' followed on the same exec thread by 'Failed to update tenant last login date for tenantId=<default>' (written only by AllExceptRestAPIInterceptor).

pvs-ng JWT calls carry X-TENANT-ID but no session cookie. TenantContextInterceptor binds the asserted tenant, but cannot persist it in a session. Any controller not excluded in AllExceptRestAPIInterceptor then sees no session tenant and rebinds TenantContext to the user's defaultTenant (often 9999999). So tenant-owned rows vanish under RLS (404 / empty grid), while users whose default tenant equals the selected one see no problem. Fix: add the controller to the excludes list.

**Evidence (PVS-106343):** PVS-106343: AllExceptRestAPIInterceptor.groovy excludes lacked singleOnDemandAlertRest; 75freshsiab-bqa log 2026-10-26 11:49:13 exec-1743; ex_rconfig 9261 tenant 3 invisible at tenant 9999999; pvuser 10482 default_tenant_id 9999999.

---

## MissingMethodException Logger.error(<SomeError>) on 7.6 -> bare log.error(ex) hides the real error and aborts the caller   <!-- learned:grails7-log-error-throwable-masks-real-error -->
_Learned from PVS-106340 · 2026-10-26 · confidence 0.90 · route A_

**Applies when:** A 7.6 stack trace shows 'No signature of method: ch.qos.logback.classic.Logger.error() is applicable for argument types: (<Throwable>)', or a feature fails after the Grails 7 upgrade with NoClassDefFoundError javax/xml/ws, javax/jws or javax/xml/bind.

On 7.6 (Grails 7, Logback/SLF4J) log.error(ex) with only a Throwable has no matching method, so a catch block meant to log and continue throws groovy.lang.MissingMethodException, and the real exception only appears inside its 'values: [...]' text. In SpotfireService this turned a legacy reflective Class.forName probe (lib/ jar compiled against javax.xml.ws, removed by the jakarta move in PVS-103901) into a failure of every Spotfire submission. Read the wrapped exception in the message, and grep reflective Class.forName / lib/*.jar classes for removed javax packages. Before calling a ticket still broken, compare the deployed log line numbers with HEAD to tell whether the env runs the fix.

**Evidence (PVS-106340):** PVS-106340: 75freshsiab-bqa 2026-10-26 12:17:06 invokeReportGenerationAPI:716 MissingMethodException wrapping NoClassDefFoundError javax/xml/ws/Service; guard removed in cfb2662c36 (PR #21089); 6 other bare log.error(ex) remain (ViewInstanceController:329, UserService:297, ...).

---

## Aggregate Trend '-' / no chart for one tenant -> trend metric label matched only against the tenant's relabelled field labels   <!-- learned:trend-metric-org-key-vs-tenant-relabelled-fields -->
_Learned from PVS-106329 · 2026-10-26 · confidence 0.75 · route A_

**Applies when:** A per-tenant feature driven by a PV Admin config value works for some tenants but silently does nothing for another; grep the code for Holders.config.<key> and compare the tenant's field labels in view_instance.column_seq or PV Admin.

On 7.6 the trend metric (signal.trend.configured.field) is a display label matched against the bound tenant's ALERT_FIELD cache, which is built from VW_AGG_RPT_FIELD_MAPPING with tenant relabels. Two defects, both needed: (1) the trend keys were read from bare Holders.config, ignoring the tenant override (fixed by eaad58931d via UtilService.getAppTenantSpecificProperty); (2) the metric label was matched ONLY against the tenant's own labels, so a tenant that relabelled the field (e.g. 'New Count@DMV/Cum Count@DMV') never matches the Org label 'New Count' or 'Cum Count' — one WARN per row ('does not match any valid column for tenant N') and NULL trend_category/trend_chart_data, no error. Fix (2) by trying the tenant's labels first, then the Org's (6ce053ed69, PR 21232). Reading the override alone is a PARTIAL fix: it works only if the tenant types its own relabelled text. Test with the failing tenant's relabelled labels and the Org value, not with an unrelabelled tenant. Any IS_TENANT_OVERRIDEABLE key read via Holders.config.x.y, and any config keyed on display labels, has the same weaknesses.

**Evidence (PVS-106329):** PVS-106329: 75freshsiab-bqa 2026-10-26 15:28 WARN 'Configured trend field New Count does not match any valid column' for tenant 4 exec 9576; tenant 4 view_instance label 'New Count@DMV/Cum Count@DMV'; AggregateCaseAlertService.groovy:5711 read Holders.config.signal.trend.configured.field.

---

## Config visible only to Org admin on 7.6 -> IS_TENANT_OVERRIDEABLE=0 in mart APP_CONFIG plus Holders.config reads   <!-- learned:tenant-config-not-visible-is-tenant-overrideable-flag -->
_Learned from PVS-106325 · 2026-10-26 · confidence 0.72 · route A_

**Applies when:** A 7.6 ticket says a configuration is available only to the Org admin and not at tenant level, or a tenant override has no effect.

Whether a PV Admin config key can be set per tenant depends on IS_TENANT_OVERRIDEABLE in mart APP_CONFIG (VW_ADMIN_APP_CONFIG). It is seeded from installer-artifacts/APP_CONFIG_PVS_HH.xlsx / _AH.xlsx (split 2026-10-21; AH can lag HH), not from APP_CONFIG_PVS.csv, which has no such column. Envs are often not reseeded, so compare the env's flag with the xlsx. Flipping the flag is not enough: the code must read the key with UtilService.getAppTenantSpecificProperty, or the tenant value is ignored silently.

**Evidence (PVS-106325):** PVS-106325: 75freshsiab-bqa VW_ADMIN_APP_CONFIG secondary-view keys IS_TENANT_OVERRIDEABLE=0 (242 overrideable vs 362 in HH xlsx); AH xlsx M866-870 false; ViewInstanceService.isSecondaryViewEnabled read Holders.config.aggregate.secondary.enabled while ICR used getAppTenantSpecificProperty.

---

## DSS modal shows literal 'prr_value'/'ror_value' -> null score in mart PVS_DSS_EVID built by P_PVS_DSS_FULL (pvs_app_db)   <!-- learned:dss-rationale-placeholder-null-score-in-mart-evid -->
_Learned from PVS-106320 · 2026-10-26 · confidence 0.85 · route A_

**Applies when:** A DSS Details/rationale ticket shows a raw placeholder or missing score that the grid shows correctly, especially for DMV, product-group or other batch-keyed runs. Grep agg_alert.dss_score for the placeholder and read pvs_logging for the run's pvs_dss_evid_<run> DDL.

DSS rationale text is created by the ML lambda from mart table PVS_DSS_EVID_<run>, built by P_PVS_DSS_FULL (pvs_app_db, deployed in PVR_DB_APP), and saved as-is in agg_alert.dss_score. A literal placeholder such as 'PRR : prr_value' means that score column was NULL in the DSS input, not a UI bug. For DMV (data-mining-variable) runs, PRR/ROR rows are keyed base_id='BS_PG' and batch_id='<VAR>_<value id>', and pvsignal maps them by the batch_id suffix (StatisticsService:340), but P_PVS_DSS_FULL joins base_id = product_id AND batch_id IS NULL, so DMV DSS never gets PRR/ROR while the grid does.

**Evidence (PVS-106320):** PVS-106320: 75freshsiab-bqa agg_alert 488893/488896 (exec 8670) prr_value 3.99 with dss_score 'PRR : prr_value'; pvs_logging run 8670 seq 43454410/43454420/43454471/43454529; pvs_app_db origin/release_7.6 P_PVS_DSS_FULL.SQL:238-268.

---

## Blank pvs-ng screen + CORS error only for Age Group DMV -> AWS WAF on the ALB blocks 'Aggregate Case Alert-Age' in the query string   <!-- learned:awswaf-blocks-age-group-dmv-alerttype-query -->
_Learned from PVS-106314 · 2026-10-26 · confidence 0.88 · route A_

**Applies when:** A pvs-ng screen is blank or shows a CORS error for one specific alert type or label while siblings work, and the pvsignal log shows nothing. Replay the exact URL with curl -X OPTIONS plus Origin and check for a 403 with 'server: awselb/2.0' before debugging backend code.

pvs-ng GETs carry alertType (e.g. 'Aggregate Case Alert-<DMV label>') in the URL (viewInstanceRest/fetchViewInstances, viewColumnInfo). On BQA the ALB's AWS WAF blocks query strings containing 'Aggregate Case Alert-Age' with a 403 from awselb/2.0, including the CORS preflight, so the browser shows a CORS error and the screen stays blank with nothing in the backend logs. Other DMV labels pass. This is an infra WAF false positive, not missing view instances or tenant seeding.

**Evidence (PVS-106314):** PVS-106314: 2026-10-26 curl OPTIONS fetchViewInstances?alertType=Aggregate%20Case%20Alert-Age%20Group -> 403 awselb/2.0, '-Gender' and 10 other DMV labels -> 200; view_instance 117434 (tenant 4, 'Aggregate Case Alert-Age Group') exists; view.service.ts:69,117 send alertType as GET params.

---

## PVOne.AI response layout/format bug -> @rxlogix/ui-sdk pvoneai renderer, not pvs-ng   <!-- learned:pvoneai-response-rendering-lives-in-ui-sdk -->
_Learned from PVS-106311 · 2026-10-26 · confidence 0.80 · route B_

**Applies when:** A ticket on how a PVOne.AI response is displayed (tables, column widths, wrapping, markdown, links) in pvs-ng.

pvs-ng's PVOne.AI panel (src/app/components/pvone-ai) only embeds <rx-pvoneai>/<rx-pvone-ai-panel> from @rxlogix/ui-sdk/pvoneai/chat. Markdown, tables, cell clamping and their CSS come from the SDK's MarkdownRendererComponent (fesm2022/rxlogix-ui-sdk-pvoneai-rendering.mjs). Since the Angular 22 SDK build (ngUpgradeV22, beta11, beta12) tables use table-layout:fixed with width:100% and overflow-wrap:anywhere, so columns are equal-width and words break mid-character. To inspect, npm pack the exact SDK version from package.json (registry 10.100.21.16:8080/repository/ui-sdk-group) and read the component styles; fixes go to the SDK, then pvs-ng bumps the version.

**Evidence (PVS-106311):** PVS-106311: pvone-ai.component.ts:2 imports PvOneAiComponent from @rxlogix/ui-sdk/pvoneai/chat; SDK 7.6.0-beta12 rendering.mjs styles table{width:100%;table-layout:fixed}, td{overflow-wrap:anywhere}; beta10 had display:block;overflow-x:auto; headless Chrome: equal 59px columns at 352px.

---

## Product Group API 'Faers data invalid' / Processed 0 -> PVR PublicDictionaryGroupController rejects FAERS level 2   <!-- learned:pvcc-product-group-api-faers-level2-rejected-by-pvr -->
_Learned from PVS-106309 · 2026-10-26 · confidence 0.85 · route A_

**Applies when:** A Product Group API ticket where the audit log or status shows Processed 0 with a validationError string; grep pvreports i18n for the message before debugging pvsignal.

Product Group API validation errors are produced by PVR (pvreports public_api/PublicDictionaryGroupController.saveBulkUpdate) and only copied into ProductGroupData.validationError by pvsignal ProductGroupStatusService.saveToMart. PVR's checkValidFaersData rejects any FAERS product at level 2 or 4, but the FAERS mart's products live at level 2 (DISP_VIEW_201), so every non-ingredient FAERS product fails while the PVCC call still returns SUCCESS (async ack).

**Evidence (PVS-106309):** PVS-106309: audit log 1295241 'Faers data invalid'; pvreports PublicDictionaryGroupController.groovy:187-192 (origin/release_7.6); FAERS DISP_VIEW_201 has HUMIRA 289724 and 561085 rows, DISP_VIEW_202/203 are empty; DICT_GRP_DATA has 1026 groups with FAERS level-2 products

---

## OOB/fresh-build item silently missing -> LIST_OF_MAP seed value not strict JSON, loader drops the key   <!-- learned:oob-seed-missing-list-of-map-not-strict-json -->
_Learned from PVS-106283 · 2026-10-26 · confidence 0.80 · route A_

**Applies when:** A fresh-build or OOB seed item (group, disposition, code list, rule) is missing with no error, or a config-driven default seems ignored. Grep the app log for 'Failed to update config for key' and parse the installer-artifacts/APP_CONFIG_PVS_*.xlsx value with JsonSlurper.

pv-dynamicConfigUpdater ApplicationConfigService parses APP_CONFIG LIST/LIST_OF_MAP/JSON/MAP values with a strict JsonSlurper. A value in Groovy-literal syntax ([["k":"v"]]), with single quotes or with a missing comma throws; the loader logs only INFO 'Failed to update config for key : <key>' and skips the key. Bootstrap code like grailsApplication.config.x.collect{} then iterates null, so the OOB entity is never created and nothing errors.

**Evidence (PVS-106283):** PVS-106283: 75freshsiab-bqa log 'Failed to update config for key : configurations.freshBuild.productGroups'; groups table has no Signal Management; APP_CONFIG_PVS_HH.xlsx Technical PVS!B79; BootstrapService.groovy:438-442; pv-dynamicConfigUpdater 7.6.0-M1 ApplicationConfigService.groovy:350-363,375-377.

---

## PVOne.AI ignores a grid value for selected rows -> pvsignal.ai.chatbot.selectedRowFields allowlist strips it   <!-- learned:pvoneai-chat-selected-rows-allowlist -->
_Learned from PVS-106209 · 2026-10-26 · confidence 0.60 · route B_

**Applies when:** A PVOne.AI ticket says the AI does not use, or contradicts, a value visible on the selected rows in the grid.

pvs-ng sends the full selected grid rows to api/chatBot/streamMessage, but ChatBotSseController keeps only the keys in pvsignal.ai.chatbot.selectedRowFields (application_4.groovy, not overridden in APP_CONFIG) before building the AI payload. Any column not on that list (AI Proposed Disposition, scores, narrative...) never reaches PVOne.AI for selected rows, so the AI cannot use it and may make up or regenerate the value. Answer quality and wording are external (PVOne.AI service / ui-sdk); the data PVOne.AI is given is PVS's responsibility.

**Evidence (PVS-106209):** PVS-106209: application_4.groovy:1166 allowlist lacked aiProposedDisposition/proposedDisposition; ChatBotSseController.groovy:148-154 filter; SingleCaseAlertService.groovy:6276 puts the AI fields on grid rows.

---

## Case detail behaviour differs by env -> JS reads an input rendered only inside a CMT-toggled section   <!-- learned:case-detail-cmt-section-owned-input-as-page-state -->
_Learned from PVS-106100 · 2026-10-26 · confidence 0.85 · route A_

**Applies when:** A case detail / compare versions ticket works on one env but not another with no server error; query CASE_DETAILS_SECTION flag_enable on the pva source and grep caseDetail.gsp for the id the JS reads.

Since PVS-79047 the PVS case-detail sections (workflowManagement, attachments, comments, action, history) render only when mart CASE_DETAILS_SECTION.FLAG_ENABLE=1 (CaseInfoService pvsSections). Page-level JS that reads global ids living inside those blocks (#caseVersion in History, #caseNumber/#caseId in Comments) silently gets undefined on envs with the section off and takes a fallback branch. Fix the JS to not depend on section-owned inputs.

**Evidence (PVS-106100):** PVS-106100: custom-formal CASE_DETAILS_SECTION all five sections FLAG_ENABLE=0; caseDetail.gsp:1094-1097 #caseVersion inside the History block; case_diff.js:46-51 used it as a mode switch; headless-Chrome harness HEAD vs fix.

---

## PVOne.AI 'forgets' earlier messages -> convAI keys memory on sessionId; pvsignal reissues ids after 30-min TTL/restart   <!-- learned:pvoneai-context-loss-session-ttl-reissue -->
_Learned from PVS-106092 · 2026-10-26 · confidence 0.75 · route A_

**Applies when:** A PVOne.AI ticket says the AI lost context or replied 'this is the first exchange'. Grep the pvsignal log for 'streamMessage | userId=<u> | sessionId=<id>' followed on the same exec thread by 'Session created' with a different id.

Since d4bc2c79eb pvsignal sends conversationHistory [] and convAI keeps chat memory under the sessionId in the WS URL (/api/v1/ws/stream/<sessionId>). ChatSessionService is an in-memory map with a 30-min idle TTL and is lost on restart; ChatBotSseController.streamMessage silently creates a new session when the client's chatSessionId is unknown, so convAI starts fresh while the panel still shows the old conversation. Answer quality and text2sql SQL are convAI-owned; session-id continuity is PVS-owned.

**Evidence (PVS-106092):** PVS-106092: custom-formal 2026-10-21 12:17:09 user 15057 sent aa4c7681 (idle since 11:42:21) -> Session created de17c5c2; ChatSessionService.groovy:21-22 TTL, ChatBotSseController.groovy:263-266 orElseGet createSession; ChatAIGatewayService.buildPayload conversationHistory [].

---

## ICR advanced filter group/field bug on 7.6 -> legacy generateClobSql is dead; template fields use javaVariables via jsonAdvancedFilterSql   <!-- learned:icr-advanced-filter-76-json-path-and-legacy-field-allowlists -->
_Learned from PVS-105756 · 2026-10-26 · confidence 0.72 · route A_

**Applies when:** Any 7.6 ICR advanced-filter ticket (wrong/empty results, missing checkbox), especially one forward-porting a 7.1.x AlertService filter fix; check whether the touched method is reachable on 7.6 and which field keys advanced_filter rows actually store.

On release_7.6, ICR advanced filters on PVR-template fields go processAdvancedFilterValue -> jsonAdvancedFilterSql -> buildJsonClobSql/buildJsonStringSql, keyed by PVR javaVariables (masterSuspProdAgg, cprmConditionAll, ccCoddRptdCauseDeathAll, productProductId...). AlertService.clobSql/generateClobSql have no callers, so fixes ported from 7.1.x there do nothing. pvs-ng expression-row allowlists hardcode legacy JSON list names (suspectProductList, allPtList) that neither the 7.1 field list (suspProd, allPt) nor 7.6 (javaVariables) sends. Real CLOB list elements carry prefixes ('Historical Condition: X', 'Autopsy Result: X', '<b>Current Condition:</b> X'), so exact element matching silently returns nothing.

**Evidence (PVS-105756):** PVS-105756: grep shows no callers of clobSql on release_7.6 (c483ff80c7); AlertService.groovy:15609-15633 routing; 75freshsiab-bqa advanced_filter fields productProductId/masterPrimEvtPrefTerm; cprmConditionAll 'Rash' exact 0 vs substring 2243; nonsiab-71formal patientMedHist 'Historical Condition: Atrioventricular block'; expression-row.component.ts:91-92.

---

## Security header missing only on /assets/* -> asset-pipeline filter (order 0) ends the request before springSecurityFilterChain (order 100)   <!-- learned:assets-bypass-spring-security-header-filter -->
_Learned from PVS-105971 · 2026-10-27 · confidence 0.80 · route B_

**Applies when:** A pentest or security ticket says a header (nosniff, charset, CSP, HSTS, cache) is present on pages/API responses but missing on /signal/assets/* (look for asset-pipeline's ETag plus 'Cache-Control: public, max-age=31536000' on the response).

pvsignal sets security headers (nosniff, CSP, HSTS, Cache-Control) in SecurityHeadersFilter, registered inside the Spring Security filter chain (FilterRegistrationBean order 100). asset-pipeline-grails registers AssetPipelineFilter at order 0 on /assets/*. It serves the file itself (Content-Type from the servlet MIME map, no charset) and never calls chain.doFilter, so no Spring Security filter, and no header it sets, ever applies to static assets. SecurityHeadersFilter's own '/assets/' branch is dead code. Header fixes for assets need a separate servlet FilterRegistrationBean with order < 0.

**Evidence (PVS-105971):** PVS-105971: asset-pipeline-grails 4.5.2 AssetPipelineGrailsPlugin assetPipelineFilter order=0, AssetPipelineFilter.doFilterInternal never calls chain; spring-security-core 6.1.1 springSecurityFilterChainRegistrationBean order=100; pvsignal resources.groovy registerFilter('securityHeadersFilter'); pentest screenshot of /signal/assets/application-*.js without nosniff/CSP.

---

## Pentest 'low entropy SESSION id' -> Spring Session 2.7 hard-codes UUIDv4; hook only in 3.2+ (7.6)   <!-- learned:session-id-entropy-spring-session-2x-no-generator-hook -->
_Learned from PVS-105969 · 2026-10-27 · confidence 0.85 · route B_

**Applies when:** A security ticket concerns SESSION cookie entropy, format, or ID generation.

The pvsignal SESSION cookie ID comes from Spring Session, not Tomcat. On 7.1.x (Grails 6, spring-session 2.7.4) MapSession.generateId() is a private static UUID.randomUUID() (122 bits) in a final class, used both for new sessions and for the login-time changeSessionId, so it cannot be configured. On release_7.6 (spring-session 3.5.7) a SessionIdGenerator bean is picked up automatically by HazelcastHttpSessionConfiguration, and MapSessionRepository has a setSessionIdGenerator setter.

**Evidence (PVS-105969):** PVS-105969: spring-session-core 2.7.4 MapSession.java:49 (final), :225-226 (generateId); 3.5.7 HazelcastHttpSessionConfiguration.java:80,165 and MapSessionRepository.java:46; pvsignal resources.groovy:118-143.

---

## Tightening pvsignal CSP form-action -> must allow SAML IdP origins (HTTP-POST logout auto-submit form)   <!-- learned:csp-form-action-must-allow-saml-idp-post-binding -->
_Learned from PVS-105968 · 2026-10-27 · confidence 0.80 · route B_

**Applies when:** A pentest or security ticket asks to add or tighten CSP directives (form-action, default-src, connect-src, frame-src) in pvsignal, or SAML login/logout breaks after a CSP change.

pvsignal's CSP is a single string built in SecurityHeadersFilter (registered in the Spring Security chain at FIRST+1, so it applies to every non-asset response). The SAML single logout binding defaults to HTTP-POST (application.groovy saml.logout.binding.urn), so Spring Security renders an auto-submitting form to the IdP. A plain form-action 'self' would break SAML logout (and POST-binding login). The IdP origins can be read from the RelyingPartyRegistrationRepository bean (InMemory..., Iterable) via assertingPartyDetails SSO/SLO locations. grails.cors.allowedOrigins may be ['*'] (application_4.groovy), so filter '*' out before reusing it in CSP directives.

**Evidence (PVS-105968):** PVS-105968: SecurityHeadersFilter.groovy:94 hard-coded CSP; resources.groovy:485 singleLogoutServiceBinding default HTTP-POST; resources.groovy relyingPartyRegistrationRepository(InMemoryRelyingPartyRegistrationRepository, registrations); application_4.groovy:585 allowedOrigins ['*'].

---

## Pentest 'state change via GET/CSRF' -> controller action lacks allowedMethods; PVRequireCsrfProtectionMatcher exempts GET   <!-- learned:csrf-get-bypass-missing-allowedmethods -->
_Learned from PVS-105967 · 2026-10-27 · confidence 0.85 · route B_

**Applies when:** A security/pentest ticket reports a state-changing endpoint reachable by GET or a CSRF bypass on /signal/<controller>/<action>, or after adding allowedMethods existing controller specs start returning 405.

pvsignal's CsrfFilter uses PVRequireCsrfProtectionMatcher, which never checks GET/HEAD/TRACE/OPTIONS, and most GSP-era controllers declare no static allowedMethods. Any mutating action called by jQuery $.ajax without a type (GET by default) can be triggered cross-site. Fix: add allowedMethods POST and switch the JS to POST; application.js ajaxSend adds X-CSRF-TOKEN only for non-GET. Grails enforces allowedMethods inside the action in ControllerUnitTest, so existing specs calling those actions need request.method = 'POST'.

**Evidence (PVS-105967):** PVS-105967: PVRequireCsrfProtectionMatcher.groovy:13; application.js:1284-1288 ajaxSend sets header only when options.type !== 'GET'; userGroupSelect.js:440 $.ajax without type; InboxLogControllerSpec GET -> 405 after adding allowedMethods.

---

## Pentest reflected input in a GSP error banner -> binding typeMismatch with no messages.properties key falls back to exception text   <!-- learned:gsp-binding-error-reflects-raw-input-no-typemismatch-key -->
_Learned from PVS-105966 · 2026-10-27 · confidence 0.85 · route B_

**Applies when:** A security ticket shows a submitted parameter echoed inside an alert-danger <ul><li> error banner on a classic GSP create/run/save page, especially text like 'Invalid boolean value', 'Failed to convert' or 'No enum constant'.

pvsignal GSP screens show validation errors via _flashErrorsDivs.gsp <g:renderErrors codec="none">. ValidationTagLib HTML-encodes message args but not the resolved text. A Grails data-binding failure creates a FieldError whose defaultMessage is the conversion exception text, which carries the raw input (e.g. Spring 'Invalid boolean value <input>'). If no typeMismatch.* key resolves, that raw text is printed. Fix in messages.properties (type-specific keys plus a generic 'typeMismatch'), not per controller.

**Evidence (PVS-105966):** PVS-105966: _flashErrorsDivs.gsp:8 codec="none"; gsp 6.2.4 ValidationTagLib.renderErrors:250-257 and messageImpl/encodeArgsIfRequired; grails-web-databinding 6.2.3 GrailsWebDataBindingListener.bindingError defaultMessage = cause.message; HEAD messages.properties:94-103 had no boolean/generic typeMismatch keys; resolution at HEAD printed the pentest payload.

---

## Pentest 'bearer token accepted outside cookies' -> pvs-ng JWT design; refresh is keyed on the caller's session id   <!-- learned:pvs-ng-jwt-bearer-not-session-bound -->
_Learned from PVS-105964 · 2026-10-27 · confidence 0.80 · route B_

**Applies when:** A security/pentest ticket about JWT lifetime, bearer tokens, localStorage tokens or tokens surviving logout/timeout, or a ticket where pvs-ng users are logged out at token-refresh time.

pvsignal's JwtAuthenticationFilter authenticates any request with a valid HS512 Bearer token (TTL from jwt.ttl, default 240h; refresh 2x). It does not check that the issuing session is alive, and only LogoutController blacklists tokens; session timeout does not. pvs-ng keeps the tokens in localStorage. JwtAuthController.refresh looks up the stored refresh token under username_<current session id>, but pvs-ng's refresh call does not set withCredentials, so shortening jwt.ttl can force-logout users if pvs-ng is served from another origin.

**Evidence (PVS-105964):** PVS-105964: application.groovy:2246 jwt.ttl='240h'; JwtService.groovy:60,80; JwtAuthenticationFilter.groovy:38-43; JwtAuthController.groovy:38-43; LogoutController.groovy:41-45; pvs-ng auth.service.ts:38-45,69; no SessionDestroyed listener in pvsignal.

---

## Pentest outdated JS under /signal/assets/vendorUi/* -> com.rxlogix:ui jar, not pvsignal   <!-- learned:pentest-outdated-js-vendorui-is-ui-jar -->
_Learned from PVS-105960 · 2026-10-27 · confidence 0.85 · route B_

**Applies when:** A security/SCA ticket names an outdated client-side library by /signal/assets URL.

Static libraries served from /signal/assets/vendorUi/... (tinymce771, dom-purify, jstree...) come from the shared com.rxlogix:ui jar (META-INF/assets/vendorUi) referenced in build.gradle. Upgrading them needs a ui jar release and a version bump. Libraries under other /signal/assets/<dir>/ paths (purify/, tinymce/) are vendored in pvsignal grails-app/assets/javascripts and can be replaced directly. Vendored *.min.js files skip Closure only when served directly; when pulled into a bundle via //= require they are Closure-compiled with languageMode ES6, so a replacement must parse as ES2015.

**Evidence (PVS-105960):** PVS-105960: ui-6.0-JDK11-M24-plain.jar and ui-7.6.0-M1.jar both carry vendorUi/tinymce771 (TinyMCE 7.7.1) and vendorUi/dom-purify 3.2.4; pvsignal grails-app/assets/javascripts/purify/purify.min.js was DOMPurify 3.3.0, required by alert_review.js:5; asset-pipeline-core 4.5.1 AssetCompiler.groovy:166 skips minify only for '.min' filenames.

---

## System Health check red while the service is up -> stale duplicate system_pre_config row   <!-- learned:system-health-red-check-duplicate-system-pre-config-rows -->
_Learned from PVS-106354 · 2026-10-27 · confidence 0.85 · route A_

**Applies when:** A precheck (PVCC, PVR, Spotfire, EBGM, DSS, DB check) shows an error or holds alerts but the target is reachable or the ticket insists the service is up. Run SELECT name, db_type, app_type, count(*), array_agg(running), array_agg(version) FROM system_pre_config GROUP BY 1,2,3 HAVING count(*)>1 before debugging URLs or config.

System Health rows (system_pre_config) are written by findBy-then-insert upserts in PreCheckService, run unlocked from boot (BootstrapService.seedAndStartSystemPrecheck thread), SystemPrecheckExecutorJob and the Dashboard widget refresh. Overlapping runs leave duplicate rows per name/db_type/app_type. Later runs update only one of them, so the other stays frozen at its last status. preCheckList() lists every row with failures first, and AlertService.isPreCheckVerified's findByName picks any one, so a stale failed row shows red and can hold alerts in Scheduled although the URL or DB is fine.

**Evidence (PVS-106354):** PVS-106354: custom-formal system_pre_config PVCC rows 3813537 (running=false, 'Error in PVCC URL', version 24) and 3813578 (running=true, version 224->225 live); PVR, SPOTFIRE and URL_LITERATURE are duplicated likewise; healthCheck URL returns 200; PreCheckService.groovy:416-421 findBy upsert; AlertService.groovy:14714 findByName.

---

## Template-library report 'is failed' seconds after 'being run' -> PVR callback status, not PVS   <!-- learned:pvs-adhoc-report-failed-means-pvr-callback-status -->
_Learned from PVS-106355 · 2026-10-27 · confidence 0.60 · route A_

**Applies when:** A ticket says a case line listing / template report shows the success banner and then fails moments later.

For template-library (adhoc) reports, PVS creates signal_report, posts importConfiguration to PVR and stores the returned report_id. The 'Report X associated with Y is failed.' notification plus an audit_log '(Failed)' entry is written only when PVR calls /publicReport/adhocReportsCallback with a non-COMPLETED status (PublicReportController.applyAdhocReportCallback). If report_id is set and '(Failed)' follows '(Executing)', the run failed inside PVR. Its cause is in PVR EX_STATUS.MESSAGE/STACK_TRACE, not in PVS logs. On that path the signal_report row stays GENERATING.

**Evidence (PVS-106355):** PVS-106355: 75freshsiab-bqa signal_report 1370459 report_id 239957467 GENERATING; audit_log 1370460 '(Executing)' -> 1370464 '(Failed)'; inbox_log 1370463 created 9 s later with viewMultiTemplateReport/239957467.

---

## PVOne.AI case-series value wrong for a case -> compare with single_case_alert.case_data_json of the drill-down case series   <!-- learned:pvoneai-case-series-truth-in-scs-case-data-json -->
_Learned from PVS-106360 · 2026-10-27 · confidence 0.78 · route A_

**Applies when:** A PVOne.AI ticket says a per-case value in a case-series answer differs from the mart/case detail.

The aggregate case-series AI input is built from aggregateCaseAlertService.caseDrillDown (CaseSeriesService.prepareAndUploadCaseSeriesData) as one JSON line per case. The same drill-down is saved per case in single_case_alert.case_data_json when the user creates the PEC's case series (exec name '<alert>_<PEC>_NEW_COUNT(Case Series)...'). Comparing those rows with the AI table shows whether PVS sent wrong data or the LLM attached the right totals to the wrong cases (convAI-owned).

**Evidence (PVS-106360):** PVS-106360: exec 10163 case_data_json has masterPrimProdName Paracetamol M for 20260900074 and NULL only for 20260600004; the AI table had the same 37/7/1 totals on 15 wrong cases.

---

## pvs-ng logs out mid-activity with a full-length session popup -> keep-alive catchError logout on one failed beat   <!-- learned:pvs-ng-midactivity-logout-keepalive-single-failure -->
_Learned from PVS-106376 · 2026-10-27 · confidence 0.72 · route A_

**Applies when:** A pvs-ng ticket reports a logout or redirect to the login page while the user is active, with no 401 or server-side logout in the app log, often with a session-expiry popup flashing at the same time.

PvsShellComponent polls keep-alive-sync every 5s, and its catchError used to call AuthService.logout() on ANY error. logout() clears localStorage, and ng-idle then sees no 'ng2Idle.main.expiry' and fires onIdleStart with a full countdown. So a 'Session Expiration Warning' showing the full reminder time (e.g. 50:00) at the moment of a logout to <logoutUrl> means a client-side logout() call, not an idle timeout. A 401-driven logout goes to /login/auth instead. To find the trigger, compare the user's keep-alive-sync beats in the Tomcat access log (docker exec pvs, /usr/local/tomcat/logs/*access*): a missing beat right before GET /signal/logout/saml2 means a request that failed before reaching Tomcat (load balancer or network).

**Evidence (PVS-106376):** PVS-106376: 75freshsiab-bqa access log 2026-10-27 08:43:29-08:43:49 keep-alive-sync 200 every 5s, no 08:43:54 beat, 08:43:55 GET /signal/logout/saml2; pvs-shell.component.ts setupKeepAliveInterval catchError -> logout(); ng-idle 16.0.0 watchFn/getExpiryDiff with a null expiry fires toggleState; video shows the 50:00 popup during the logout navigation.

---

## pvs-ng 'Unable to determine your tenant' on non-MT -> currentUser returned raw unbound tenant   <!-- learned:non-mt-currentuser-null-tenant-breaks-pvs-ng -->
_Learned from PVS-106370 · 2026-10-27 · confidence 0.85 · route A_

**Applies when:** A pvs-ng feature fails with a tenant-related message or a missing tenantId, but only on a Non-MT environment.

pvs-ng learns its tenant only from userRest/currentUser (core.module.ts). TenantContextInterceptor does nothing when IS_MT_ENV=false, so a raw TenantContext.getCurrentTenant() is always null on single-tenant installs, while server-side writes use TenantContext.currentId() (default tenant). Any pvs-ng feature that requires AuthService.getTenantId() (async export status/download, tenantId payloads) breaks only on non-MT envs.

**Evidence (PVS-106370):** PVS-106370: custom-formal export_jobs eff9491e tenant_id=1 never streamed; UserRestController.groovy:97 raw getCurrentTenant; TenantContextInterceptor.groovy:63-65 early return; export.service.ts:390-398.

---

## Advanced filter and column filter disagree on relative dates -> two separate date implementations   <!-- learned:advanced-vs-column-filter-relative-date-two-implementations -->
_Learned from PVS-101708 · 2026-10-27 · confidence 0.80 · route B_

**Applies when:** A ticket says the advanced filter and the column filter return different rows for the same date field and relative operator (LAST WEEK/MONTH/X DAYS, TODAY...), often only on certain days.

Alert-details relative date operators are implemented twice. The basic Advanced Filter (AdvancedFilterService -> AlertService.criteriaConditionsDate) uses RelativeDateConverter (Java Calendar, Sunday-start weeks, whole previous periods, UTC). The column-level advanced filter (AlertService.advancedColumnDateFilterClosure) uses inline Postgres date math (date_trunc, ISO Monday weeks, rolling N-day windows for LAST_X_*, user timezone). Any 'filters not in sync' ticket on a date field is almost certainly one of these divergences; check the weekday or timezone of the report date.

**Evidence (PVS-101708):** PVS-101708: AlertService.groovy:1411-1415 date_trunc('week') vs :3350 criteriaConditionsDate -> RelativeDateConverter.lastXWeeks:82-117 (DAY_OF_WEEK=1); reported Sunday 2026-06-21 with lastUpdated 18-Jun gave 14-20 Jun vs 8-14 Jun.

---

## GSP shows literal 'null' in a message → controller model entry dropped by a grid refactor   <!-- learned:gsp-model-var-dropped-in-server-side-grid-refactor -->
_Learned from PVS-101703 · 2026-10-27 · confidence 0.88 · route B_

**Applies when:** A classic GSP screen shows 'null' inside a message or modal text where a count or name is expected, with no error in the logs.

Several pvsignal GSP index screens were moved from a server-rendered list to a DataTables ajax loader (e.g. ba5792aaa7 for User Management). Those refactors cut the index() model down to a few flags, but the GSPs still read old model variables in modals and labels (g:message args). Grails renders a missing model variable as the text 'null' with no error. Find it with git log -S<var> on the controller.

**Evidence (PVS-101703):** PVS-101703: index.gsp:70 args [activeUsersCount]; UserController.index() model lost it in ba5792aaa7; screenshot 'copy null users to PVR'.

---

## ADMC column-filter suggestions list every PT -> pvs-ng sent eventSelection [] (modal mutated the shared selection array)   <!-- learned:admc-suggestion-empty-eventselection-shared-array -->
_Learned from PVS-100909 · 2026-10-27 · confidence 0.72 · route A_

**Applies when:** An ADMC (Data Mining) suggestion/filter list disagrees with the grid even though the backend resolver fix is present. Grep the pvsignal log for 'processSuggestionRequestForADMC:.*requestBody' and check eventSelection/productSelection before debugging backend criteria.

The ADMC suggestion list takes eventSelection from DMRStrategyService.searchPayload, not from the grid payload. Before PVS-100909 it held a live reference to the event-browser selection array, and PvsDictionaryComponent passed that same array into the reopened PvsEventDictionaryModal, whose removeItem() splices EVENT_GROUP/SMQ in place. Reopening the browser after Search and removing a chip empties the searched selection with no new Search, so fetchSuggestionList sends eventSelection [] and pvsignal generateSuggestionForADMC falls back to eq(eventType, PT): every PT in the config. Backend fixes cannot help when the selection never arrives.

**Evidence (PVS-100909):** PVS-100909: custom-formal 2026-10-19 13:49:01/13:49:08 requestBody eventSelection [] with eventType EVENT_GROUP and showPTLevelInfo true, while 12:42 requests on the same screen carried the full EG list; pvs-dictionary.component.ts:48-53 passed this.selectedEventItems by reference; pvs-event-dictionary-modal.component.ts:512 splice; data-mining-result.component.ts onColumnUpdated stored the reference.

---

## Export-failed inbox text wrong with RabbitMQ down -> AsyncExportService queue-unavailable path, not the export worker   <!-- learned:export-failure-inbox-two-paths-queue-down-vs-worker -->
_Learned from PVS-100845 · 2026-10-27 · confidence 0.85 · route A_

**Applies when:** A ticket about the text, type or link of an export success/failure inbox notification, especially when the STR involves RabbitMQ/queue being down or the toast 'Queue unavailable. Please retry.'

Async export failures write inbox notifications from two places. ExportMessageHandlerService.sendFailureNotification runs when the worker fails; AsyncExportService.sendQueueUnavailableInboxNotification runs when publishing to the queue fails (broker down), and the worker never runs. Fixing only one leaves the other wrong. Tell them apart by inbox_log.content: 'Queue unavailable. Please retry.' with executed_config_id 0 is the publish path; '<span>X Export</span>' is the worker path.

**Evidence (PVS-100845):** PVS-100845: 71formal inbox_log 17721077 content 'Queue unavailable. Please retry.', type 'Individual Case Review Export'; AsyncExportService.groovy publishAfterCommit catch -> sendQueueUnavailableInboxNotification; prior PR #20073 patched only ExportMessageHandlerService.sendFailureNotification.

---

## Secondary-view cell blanks/wrong after an in-place row update -> SDK data-col-index counts only non-empty columns   <!-- learned:ui-sdk-child-row-col-index-is-filtered -->
_Learned from PVS-100782 · 2026-10-27 · confidence 0.80 · route A_

**Applies when:** A pvs-ng ticket where a secondary-view (child row) value disappears or shows another field's value after an in-place update (disposition, comment, tag, assignedTo) but is correct after a page reload.

The @rxlogix/ui-sdk datatable child row (secondary view) renders only the secondaryViewColumns that have a value for the row (createChildRow columnsWithData) and numbers data-col-index within that filtered list; it also writes data-col-key=<col.data>. Any pvs-ng code that maps a child cell back to its column via secondaryViewColumns[data-col-index] picks the wrong column as soon as an earlier secondary field is empty, so in-place refreshes overwrite or blank other cells (e.g. StackedCellComponent counts). Resolve by data-col-key.

**Evidence (PVS-100782):** PVS-100782: ui-sdk 7.6.0-beta12 rxlogix-ui-sdk-datatable.mjs createChildRow/formatChildRow (columnsWithData filter, data-col-index=idx); pvs-ng alert-details.component.ts getColDefForPairEl used secondaryColumns[colIndex]; fdr-custom agg_alert 934849/934850/934854 counts intact; changeDisposition 2026-05-08 06:50-06:59 UTC succeeded.

---

## Product Dictionary New/Update Group errors -> PVR DictionaryGroupService, not pvsignal ProductGroup   <!-- learned:pvs-product-dictionary-group-save-is-pvr-owned -->
_Learned from PVS-100572 · 2026-10-27 · confidence 0.80 · route B_

**Applies when:** A ticket about creating or updating a product/event group from the dictionary modal (name uniqueness, sharing, permission, save errors).

Product/Event groups created from the Product/Event Dictionary dialog (New Group / Update Group) are saved by the pv-dictionary plugin's DictionaryGroupController.saveData, which only forwards to PVR /reports/public/api/dictionaryGroup/save. All validation (name uniqueness, permission, data JSON) runs in pvreports DictionaryGroupService.save. pvsignal's ProductGroup domain belongs to an unrelated legacy screen. A dialog error such as 'Product Group "X" already exists' is PVR's DictionaryGroupException message.

**Evidence (PVS-100572):** PVS-100572: pv-dictionary DictionaryGroupController.groovy:18-53 + DictionaryGroupService.save (REST only); pvreports DictionaryGroupService.save global findByGroupNameIlikeAndTypeAndIsDeleted vs DictionaryGroup.groovy:53-67 owner-scoped validator; rejected PR #20048 patched pvsignal ProductGroup.groovy.

---

## Adhoc field cleared on Edit/Update -> configurationCommon.onFormSubmit rebuilds hidden JSON from an unseeded JS global   <!-- learned:adhoc-generic-wiped-onformsubmit-js-global -->
_Learned from PVS-100213 · 2026-10-27 · confidence 0.85 · route A_

**Applies when:** A classic GSP alert-edit ticket says a selection (product, generic, study, event) is removed after Update while the edit page displayed it correctly.

Adhoc create/edit submit runs configurationCommon.js onFormSubmit, which rewrites hidden selection fields before posting. For the generic radio it serialized the global productValues, which (with the pv-dictionary plugin on) is filled only by picks made in the current page session, so edits silently posted an empty selection and the backend stored it. When a field 'disappears after edit', read audit_child_log old_value/new_value for that property: a structurally valid but empty JSON means the client rebuilt it, not a backend bind or render problem.

**Evidence (PVS-100213):** PVS-100213: custom-formal audit_child_log 3323327/3331261 productSelection {..."5":[{"genericName":"PARACETAMOL"}]} -> {"1":[],"2":[],"3":[],"4":[],"5":[]}; configurationCommon.js:448-454; dictionary-utils.js:80 productValues all-empty; headless harness HEAD vs fix.

---

## Retained ('*') categories missing from a filter/suggestion → query scopes pvs_alert_tag by current exec_config_id   <!-- learned:retained-category-keeps-previous-exec-config-id -->
_Learned from PVS-99248 · 2026-10-27 · confidence 0.80 · route B_

**Applies when:** A ticket says categories shown with '*' on the latest alert version are missing from a dropdown, filter, export or count, while non-retained categories work.

On re-run, ArchiveService.moveAlertTagDataFromArchive clones BR auto-tagged categories of not-review-completed PECs as new pvs_alert_tag rows (is_retained=true, tag_text+'*') and resets only alertId/id, so the clone keeps the PREVIOUS run's exec_config_id. Any SQL that restricts pvs_alert_tag to the current exec_config_id silently drops retained categories unless it also admits is_retained=true.

**Evidence (PVS-99248):** PVS-99248 video (fdaval config 132581: 'Break-After BR* (A)' on grid, Categories filter 'No Matches'); ArchiveService.groovy:381-398; fix 0657163f90 at AlertService.groovy:6558 and 12226-12227.

---

## Bell shows a notification twice briefly then one -> pushNotification.js included twice in _topNav.gsp   <!-- learned:gsp-bell-duplicate-push-double-script-include -->
_Learned from PVS-98628 · 2026-10-27 · confidence 0.85 · route A_

**Applies when:** A ticket says duplicate notifications or toasts appear only momentarily, or the inbox_log/notification table has a single row while the UI shows two.

In the classic GSP UI, a transient duplicate in the bell (badge N+1, same message twice, collapsing after the poll) is client-side: each run of pushNotification.js opens its own STOMP subscription, appends the pushed row and then re-polls. Check how many times the script is included before debugging notification writers; asset-pipeline <asset:javascript> skips repeats only with uniq="true".

**Evidence (PVS-98628):** PVS-98628: _topNav.gsp:11-14 and 147-150 both included pushNotification.js; custom-formal inbox_log 0 duplicate Literature/EVDAS notification groups in 120 days; headless Chrome harness HEAD rows=2 clients=2 vs fix rows=1 clients=1; asset-pipeline-grails 5.0.34 AssetsTagLib uniqMode.

---

## Audit log row with blank Entity / 'null' Entity Value -> domainToEntityMap missing domain or literature DTO carries only execConfigId   <!-- learned:audit-entity-null-domain-to-entity-map-and-literature-execco -->
_Learned from PVS-98603 · 2026-10-27 · confidence 0.88 · route A_

**Applies when:** An audit-log ticket shows a blank Entity or the literal 'null' Entity Value for an alert action. Query audit_log for NULL entity_name/entity_value grouped by description to see which flows are affected.

Manual audit entries built with Constants.AuditLog.domainToEntityMap.get(domain.simpleName) get a null entity/module name for any domain missing from the map (Embase literature domains were missing). AlertLevelDispositionDTO.execConfig is typed ExecutedConfiguration, so literature flows only set execConfigId; code that reads dto.execConfig for literature gets null. Resolve ExecutedLiteratureConfiguration by id, not ExecutedConfiguration (rejected PR #20097 used the wrong table).

**Evidence (PVS-98603):** PVS-98603: 71formal audit_log Literature ALD rows entity_value NULL, Embase rows entity_name+value NULL; AlertService.groovy:9430; Constants.groovy:320-330; AlertLevelDispositionDTO.execConfig typed ExecutedConfiguration.

---

## Aggregate category on grid but popup empty (or vice versa) -> grid=pvs_global_tag by global_identity_id, popup=PVCC mart by product/PT keys   <!-- learned:agg-category-grid-vs-popup-two-stores -->
_Learned from PVS-98325 · 2026-10-27 · confidence 0.60 · route A_

**Applies when:** A ticket says categories show on the grid but not in the Edit Category popup, or an added category shows in activity/popup but not on the grid, for specific PECs only. Query global_product_event for duplicate (product_event_comb, product_key_id, event_key_id) and compare agg_alert.global_identity_id and pvs_global_tag.global_id with the lowest id.

The aggregate review grid's category column reads PVS pvs_global_tag joined on agg_alert.global_identity_id. The Categories popup (commonTagRest/getQuanAlertCategories -> CommonTagService.getTagData) reads the PVCC mart by tenant,productId,ptCode,smq,prodHierarchyId,eventHierarchyId and swallows errors into an empty list. Any disagreement means the two stores diverged: either the alert is linked to a different global_product_event duplicate than the one category save/delete resolves (fetchGlobalId = lowest id), or a mart write succeeded and the webapp write failed. Duplicates come from GPE creation in createAlert, which is check-then-insert inside the uncommitted run transaction.

**Evidence (PVS-98325):** PVS-98325: screenshots (grid tags vs empty popup); custom-formal 1024 duplicate GPE pairs (e.g. 1-10029216-null 189194/189449); CommonTagService.groovy:474 getCategories + getTagData PVCC call; AggregateCaseAlertService.groovy:4249-4297 grid tags by globalIdentityId; PvsGlobalTagService.fetchGlobalId lowest-id resolution (PVS-101577).

---

## Config export sheet blank (header only) -> business.config.export.map key not in columnsMapping   <!-- learned:business-config-export-blank-sheet-legacy-export-map-key -->
_Learned from PVS-97369 · 2026-10-27 · confidence 0.85 · route A_

**Applies when:** A configuration-export (CMT) ticket reports a sheet that is blank or has only some columns filled while the UI shows data; compare the workbook's sheet and column names with ConfigManagementService.columnsMapping.

ConfigManagementService.exportBusinessConfiguration creates one sheet per key of the app-config business.config.export.map and fills it from columnsMapping[sheetName]. A key or column name absent from columnsMapping (e.g. legacy 6.1 names Disposition, Topic Category, Business Configuration, Business Rule Export, renamed by PVS-30631) silently produces a header-only sheet or empty columns. Legacy 'Business Rule' meant sub-rules; current 'Business Rule' is BusinessConfiguration. This is config drift in PVAdmin VW_ADMIN_APP_CONFIG, not code.

**Evidence (PVS-97369):** PVS-97369: attached export's header-only sheets = legacy keys; ConfigManagementService.groovy:144-209 columnsMapping keys; 0154e23db5 (PVS-30631) ancestor of origin/release_6.2.3; APP_CONFIG_PVS.csv:95 seed matches code.

---

## AWS datamining / S3 caching status or kill request -> PVS has no run state; Lambda is start-only   <!-- learned:aws-s3-caching-no-pvs-side-run-state -->
_Learned from PVS-91952 · 2026-10-27 · confidence 0.80 · route B_

**Applies when:** A ticket asks to show, gate or cancel AWS/S3 caching or the cloud datamining run from PVS UI, or reports that caching status is wrong.

Hierarchy-alert S3 caching runs inside AWS after AggregateExecutorService.checkETLStatusAndTriggerS3Load or DataMiningResultController.triggerS3JobManually starts the data-load Lambda. PVS saves only HIERARCHY_ALERTS_CACHING_LOG (ETL status id, ETL status, date): no caching outcome, no per-configuration progress, no cancel handle. Any 'show running caching', 'disable until done' or 'kill caching' request needs an AWS-side status/cancel contract first.

**Evidence (PVS-91952):** PVS-91952: AggregateExecutorService.groovy:911-934; HierarchyAlertsCachingRecordLog.groovy; DataMiningResultController.groovy:579-603 (from f5663eecfb, PVS-90152)

---

## Custom SQL query parameter value lost after save/edit -> PVS _customSQLValue.gsp lacks queryBlankContainer, JS never renames saved rows   <!-- learned:custom-sql-blank-values-lost-on-edit-missing-queryblankconta -->
_Learned from PVS-82743 · 2026-10-27 · confidence 0.80 · route B_

**Applies when:** A ticket says a query blank / Custom SQL parameter value is not retained, or works after create but breaks after edit/copy, or View SQL shows an unreplaced :param. Serialize the edit form (or check audit/parameter_value rows before and after Update) and compare PVS vs PVR query/_customSQLValue.gsp and blankParameters.js.

Alert query parameters reach AlertController only as qev[n]/fev[n] params. On page load blankParameters.js updateInitialAJAXLists renames saved rows found via '.queryExpressionValues .queryBlankContainer'. PVS's _customSQLValue.gsp, unlike PVR's, had no queryBlankContainer class, so saved Custom SQL rows kept the generic inputSQLValue/inputSQLKey names and an empty value box, and any Update wiped alertQueryValueLists. A fix to the create-time naming alone (appendNewCSQLContainers) still loses the values on the first edit.

**Evidence (PVS-82743):** PVS-82743: _customSQLValue.gsp:1 class lacked queryBlankContainer (PVR has it); blankParameters.js:303/665 selectors; AlertController.groovy:439 'qev[0].key' gate; headless Chrome harness: HEAD and PR #21088 edit posted no qev params, the fix posted qev[0]/fev[0].

---

## 'Business Rules are mandatory' with an empty/disabled BR select -> domain validator out of sync with fetchRulesAndGroupsDataMap   <!-- learned:business-rule-mandatory-validator-vs-dropdown-visibility -->
_Learned from PVS-106419 · 2026-10-28 · confidence 0.82 · route A_

**Applies when:** An aggregate alert save fails with 'Business Rules are mandatory' while the Business Rules select is greyed/empty, or after a tenant enables/disables a global/product business rule.

The aggregate BR dropdown data (BusinessConfigurationService.fetchRulesAndGroupsDataMap) and the save-time check (Configuration.alertLevelBusinessRules validator) independently decide whether rules apply to a datasource. The JS (updateSelect2Options) disables the select when a datasource is absent from the map or is product-rule only. Since PVS-105359, a tenant-disabled global rule removes the datasource from the map, so any validator that does not mirror 'enabled global rule and no enabled product rule' (tenant-overlay aware) blocks the save.

**Evidence (PVS-106419):** PVS-106419: 75freshsiab-bqa business_configuration_tenant_disabled row for config 714 tenant 3 at 08:05; AggregateCaseAlertController.run:1332 ValidationException from 10:48; Configuration.groovy:314-325; BusinessConfigurationService.fetchRulesAndGroupsDataMap globalRuleDataSources (28b0587195); common_alert_utils.js updateSelect2Options.

---
## Screen stuck on "Loading…" with MissingMethodException on `$tt__<method>` -> Class-typed param on a @Transactional service under grails-melody   <!-- learned:melody-transactional-class-param-missingmethod -->
_Learned from PVS-105866 · 2026-10-28 · confidence 0.95 · route A_

**Applies when:** A screen or API fails right after a deploy, and the log shows `groovy.lang.MissingMethodException: No signature of method: com.rxlogix.<X>Service.$tt__<method>() is applicable for argument types: (..., Class, ..., DefaultTransactionStatus)` with `net.bull.javamelody.MelodyInterceptorEnhancer` in the stack. Also check this during review whenever a PR adds or changes a `Class`-typed parameter on a public method of a `@Transactional` / `@ReadOnly` service. Find the method's last signature change with `git log -L` and look for a `Class` parameter.

Grails' `@Transactional` transform makes each public service method call a protected `$tt__<method>` copy dynamically. grails-melody-plugin 7.0.0-M1 replaces `invokeMethod` on every service metaClass and resolves the target with `metaClass.getMetaMethod(name, args)`. That lookup treats a `Class` argument *value* as the argument *type* (`SingleCaseAlert`, not `java.lang.Class`). Its fallback `getMethods()` scan does not find the protected `$tt__` copy, so it calls `invokeMissingMethod`. The class file is correct: `javap` shows the exact signature, and plain Groovy dispatch works. Direct-call unit specs pass. Only a deployed app fails, on every call. Fix: declare the parameter untyped (`def x = null`), as `AlertService.buildColumns` already does for `domainClass`. Alternatives are passing a boolean or String computed by the caller, or marking the method `@NotTransactional` if it touches no DB. A regression spec should resolve it the way melody does: `service.metaClass.getMetaMethod('$tt__<method>', <real values incl. the Class>) != null`. After any deploy, `products.pvs.environments.evidence smoke --env <url>` flags `$tt__` dispatch failures.

**Evidence (PVS-105866):** f06813d802 (#21095) added `Class domainClass = null` to `AlertService.collectAdvancedFilterFields`; it is called from `getAlertFilterCountAndListICR` on every ICR grid load, not only on export. devmt 2026-10-28: 24× `MissingMethodException` from `SingleCaseAlertRestController.listByExecutedConfig` → `AlertService.groovy:4336`, stack via `MelodyInterceptorEnhancer.groovy:70`. The deployed class had `$tt__collectAdvancedFilterFields(Map,Map,Map,Class,TransactionStatus)`. A Groovy 4.0.33 repro with a melody-style interceptor failed with a Class value and passed with `null` or an `Object` parameter. The fix (`def domainClass`) is 7a1336f0af on 76dev and #21185 to release_7.6. After the redeploy at 14:25 UTC, ICR `listByExecutedConfig` completed with no errors.

---


## Alert fails with ConcurrentModificationException at ArrayList.sort / children show 'null' trace -> in-place sort of the static PVDictionaryConfig views   <!-- learned:shared-pvdictionaryconfig-views-in-place-sort-cme -->
_Learned from PVS-106424 · 2026-10-28 · confidence 0.82 · route A_

**Applies when:** An alert error page shows stack trace 'null' and no milestones: query ex_status for rows sharing the same end_time and read the master row's stack_trace, which holds the real error. Also applies to any ConcurrentModificationException at ArrayList.sort under DefaultGroovyMethods.sort.

PVDictionaryConfig.ProductConfig (and DeviceConfig, productConfigByDomain) is a process-wide static whose views/filters are plain ArrayLists. Groovy list.sort{...} sorts IN PLACE, so concurrent alert runs (saveExecutedConfiguration) and requests (ViewHelper, dictionary modals) sorting the same list throw ConcurrentModificationException. Use sort(false). Separately, MasterExecutorService.startMasterAlertExecutionByLevel's catch bulk-wrote th.message to every child ex_status via raw SQL, so a message-less exception shows as the literal 'null' with time_stampjson 'null' (no milestones).

**Evidence (PVS-106424):** PVS-106424: 75freshsiab-bqa ex_status 1482848 CME trace vs 1482867/1482903/1482942 'null', same end_time 1793135077139; ReportExecutorService.groovy:2275 views?.sort{}; MasterExecutorService.groovy:594 th.message; pv-dictionary PVDictionaryConfig.groovy:30-31,101.

---

## Alert 'DB activity failed!' with no detail -> read vw_check_alert_status.ERROR on the FAERS/AWS mart   <!-- learned:db-activity-failed-read-vw-check-alert-status-error -->
_Learned from PVS-106423 · 2026-10-28 · confidence 0.80 · route A_

**Applies when:** An aggregate/integrated alert fails with 'DB activity failed!' (child ex_status) or an ExecutionException wrapping it (master ex_status).

MasterExecutorService.checkDbActivityStatus throws a fixed 'java.lang.Exception: DB activity failed!' when any mart status view (vw_check_counts_status / ebgm / prr / alert) returns CURRENT_STATUS = alertExecution.status.failure.code (1). The FAERS AWS mart's vw_check_alert_status has an ERROR column with the drilldown Glue job's real error (e.g. ORA-00942 from pvs-faers-alert-drilldown-<env>). For integrated 'pva,faers' alerts, query it with the FAERS master execution id (the master_executed_configuration row with datasource 'faers' and integrated_ex_id = the master id), not the child ex_rconfig id.

**Evidence (PVS-106423):** PVS-106423: 75freshsiab-bqa ex_status 1482958 / exec 10520, master 10507, FAERS master 10508; FAERS mart vw_check_alert_status 10508 CURRENT_STATUS 1, ERROR 'ORA-00942 ... o524.load'; MasterExecutorService.groovy:1248-1253.

---

## Alert fails with ORA-20003 'Over All Status Found As 2' -> read the failed DBMS_SCHEDULER job, not the PVS stack   <!-- learned:ora-20003-overall-status-2-read-scheduler-job-errors -->
_Learned from PVS-106415 · 2026-10-28 · confidence 0.85 · route A_

**Applies when:** An aggregate/integrated/master alert error page shows ORA-20343/ORA-20001/ORA-20003 'Over All Status Found As 2' from PKG_EBGM_DATA_MINING / PKG_PVS_CASE_DRILL_DOWN.

ORA-20003 'Over All Status Found As 2. Exiting P_DRILL_DOWN_REMAINING' is a downstream guard: an earlier quant routine (PRR/Ebgm/Drill_Down_main) of the same run failed. Bulk/master (product-hierarchy) runs execute those routines as DBMS_SCHEDULER jobs (is_job=1 via bulk_is_job); single alerts run them in-session (is_job=0). Get the real error from pvs_quant_execution_status (execution_id = master exec id) joined to all_scheduler_job_run_details.additional_info. Jobs run in a new session, so session context (tenant, VPD/PII) must be set inside the job action; a VPD rule that rejects scheduled jobs (ORA-20053 'PII not unmasked ... from a scheduled job') breaks every master alert while single alerts still pass.

**Evidence (PVS-106415):** PVS-106415: 75freshsiab-bqa masters 10505/10509; jobs PRR_/EBGM_/DRILL_DOWN_MAIN_10505210739 and _10509210458 FAILED with ORA-20053 at PVD_VPD_SRC_IND.P_SET_CONTEXT:67; PKG_PVS_CASE_DRILL_DOWN:318-336; is_job=0 runs 10596-10613 completed.

---

## Integrated master alert: 'never called in VAERS/FAERS schema' -> pva leg failed first, legs dispatch sequentially   <!-- learned:integrated-master-secondary-leg-never-called-when-pva-leg-fa -->
_Learned from PVS-106415 · 2026-10-28 · confidence 0.85 · route A_

**Applies when:** A DB team says an external-source alert was 'never called' in its schema, or a VAERS/FAERS/VIGIBASE-named alert shows a PVR_DB_APP stack trace.

For integrated master alerts (pva,vaers / pva,faers / pva,vigibase), MasterExecutorService.doMasterDataSetup calls initiateMasterRun per datasource sequentially, pva first, and each call runs P_MAINS synchronously and rethrows. If the pva leg throws, the secondary leg's master exec id (master_executed_configuration with integrated_ex_id) gets no rows in its own schema. A PVR_DB_APP stack trace on a VAERS-named alert is the pva leg's error, not wrong schema routing.

**Evidence (PVS-106415):** PVS-106415: master 10505 (pva) failed with all quant jobs status 2; vaers leg 10506 has no rows in the vaers schema; MasterExecutorService.groovy:631-647 and 1298-1339.

---

## FAERS/VigiBase AWS ORA-00942 on an integrated master -> pva leg failed first, finally cleanup dropped the AWS leg's tables   <!-- learned:integrated-master-failure-drops-aws-leg-objects-ora-00942 -->
_Learned from PVS-106423 · 2026-10-28 · confidence 0.85 · route A_

**Applies when:** A FAERS/VigiBase alert of an integrated master fails with 'DB activity failed!' and the AWS mart shows ORA-00942 from pvs-faers-alert-drilldown, or the DB team reports that PVS dropped objects before Glue finished.

executeMasterDbActivityAndPoll polls each leg of an integrated master on its own thread. When any leg fails, future.get() throws and the finally block calls p_drop_objects_alert for EVERY leg, including an AWS FAERS/VigiBase leg whose Glue pipeline is still running. The Glue drill-down then fails with ORA-00942 on PVS_MEDDRA_PRIM_CHK_<id> and writes it into VW_CHECK_ALERT_STATUS.ERROR, which looks like the cause. Compare the faers PVS_LOGGING p_drop_objects_alert timestamp with ex_status.end_time, and read the pva leg's PVS_LOGGING errors (error_number not '0') for the real failure.

**Evidence (PVS-106423):** PVS-106423: pva 10507 ORA-20053 21:08:31, pva drop 21:10:49, faers drop 10508 21:11:15.22, child end_time 21:11:15.467, Glue drill-down 21:19-21:21 ORA-00942; MasterExecutorService.groovy:846-849 and 913-923.

---

## Alert Run Date shows 05:30 AM IST / midnight -> Oracle TO_DATE in native SQL truncates on Postgres   <!-- learned:postgres-to-date-truncates-next-run-date-midnight -->
_Learned from PVS-106440 · 2026-10-29 · confidence 0.85 · route A_

**Applies when:** A scheduled/next run date, or any timestamp written by raw SQL, shows exactly 00:00 UTC (05:30 IST) on Postgres. Grep native SQL for TO_DATE( on timestamp columns.

Native SQL ported from Oracle that writes timestamps with TO_DATE('dd-MM-yyyy HH:mm:ss','dd-MM-yyyy HH24:MI:SS') returns a DATE on Postgres, so the time is dropped and the row is stored at 00:00 (shown as 05:30 AM to IST users). It usually goes unnoticed because a midnight time in the past still runs the alert immediately; it shows only when the alert is not picked up for another reason. In PVS-106440 that reason was a stuck Quartz scheduler (see learned:alert-stuck-scheduled-quartz-triggers-overdue), NOT this defect: a past next_run_date never blocks pickup. Bind a timestamp parameter instead (MasterExecutorService already uses TO_TIMESTAMP).

**Evidence (PVS-106440):** PVS-106440: 75freshsiab-bqa rconfig 8430/9430/7257/9081 next_run_date 2026-10-29 00:00:00; pg_typeof(to_date(...))='date'; ConfigurationController.groovy:317; same pattern in ConfigurationService.groovy:828,866,933.

---

---

## Alert stays "Scheduled" / never runs -> check Quartz triggers before the alert; a stuck scheduler blocks every alert   <!-- learned:alert-stuck-scheduled-quartz-triggers-overdue -->
_Learned from PVS-106440 (human review of the bot's RCA) · 2026-10-29 · route A_

**Applies when:** A ticket says alerts never ran, stay in Scheduled, show a past Run Date, or are late, on any alert type or tenant.

Run `evidence scheduler --env <env>` first. It reads qrtz_triggers: if the alert-executor jobs (QuantitativeReportJob, ScheduledReportJob, MasterAlertExecutorJob, the FAERS/VAERS/VigiBase/JADER/EVDAS/Literature jobs) are past next_fire_time, nothing can start, so the cause of "never ran" is the environment (usually heap exhaustion; fix is an app restart plus a heap investigation). Only if the scheduler is firing, check the alert against Configuration.getNextConfigurationToExecute (enabled, not executing/paused/deleted/auto-paused, masterConfigId null, nextRunDate <= now). A wrong or past next_run_date does not block pickup. Do not use log lines to judge scheduler liveness: the executor jobs log only when they select something, and other scheduler threads keep logging in bursts while the executors are frozen.

**Evidence (PVS-106440):** 75freshsiab-bqa on 29-Oct: all 9 alert-executor triggers last fired 28-Oct 21:16-21:19 UTC, next_fire 21:22 UTC (573 min overdue), qrtz_scheduler_state last check-in 05:50 UTC (3 s interval); heap OutOfMemoryError bursts from 21:2x UTC; rconfig 8430/9430/7257/9081 eligible for pickup. The bot's first RCA blamed the TO_DATE run-date defect, which cannot stop pickup.


## Field shows 'X(null)' / 'X(<value>)' in aggregate field selection -> AGG_RPT_FIELD_MAPPING subGroup rows built from mart display-view labels   <!-- learned:subgroup-field-null-label-from-mart-display-view -->
_Learned from PVS-106438 · 2026-10-29 · confidence 0.80 · route A_

**Applies when:** A ticket says the aggregate/adhoc field selection panel shows odd, duplicated or 'null' subgroup field names.

Safety subgroup fields (PRR/ROR/Chi-Square/EBGM '(label)') are rows inserted into the shared pva AGG_RPT_FIELD_MAPPING (type='subGroup') by CacheService.updateSubGroupingConfiguration. Their names and display text come from the LABEL column of the mart views named by DSP_VIEW_NAME in the PRR_/EBGM_SUBGROUP_* app-config rows, read for every tenant. A view that returns a NULL/odd label (e.g. VW_PVS_COUNTRY_DISP gives (NULL, NULL) when no countries are configured) becomes a permanent field such as 'PRR(null)' for all tenants. Query AGG_RPT_FIELD_MAPPING WHERE type='subGroup' and the DSP_VIEW_NAME views before debugging the Angular panel.

**Evidence (PVS-106438):** PVS-106438: 75freshsiab-bqa AGG_RPT_FIELD_MAPPING ids 332-386 '*null'; VW_PVS_COUNTRY_DISP -> (NULL, NULL); CacheService.groovy labelList/allOtherSubGroupColumnUIList/updateSubGroupingConfiguration.

---

## Broken header logo + grid with bare headers on a GSP screen -> assets failed (check JVM OOM), not the screen's code   <!-- learned:broken-logo-bare-grid-means-assets-failed-check-oom -->
_Learned from PVS-106435 · 2026-10-29 · confidence 0.70 · route A_

**Applies when:** A GSP-screen ticket reports an empty list plus a broken logo or other missing images, often with 'no success or error message' after a form submit.

In the classic GSP UI, the header logo (_topNav.gsp asset pv-signal-logo.png) and all page JS are served by the pvs app through the asset pipeline. A screenshot showing a broken logo together with a DataTable that has only <thead> (no search box, info line or 'no data' row) means the page's assets did not load or run, so the list was never fetched. Before debugging the screen, grep the app log for 'OutOfMemoryError' and 'ErrorPageFilter ... /assets/' on the reported day (UTC), and check the DB/audit log to see whether the reported save happened at all.

**Evidence (PVS-106435):** PVS-106435: 75freshsiab-bqa OOM 2026-10-28 21:22-21:24 and 23:39 UTC (ErrorPageFilter on /assets/application.js); screenshot at 22:16 UTC with broken logo and bare #stopListTable; no emerging_issue/audit_log row for the reported save; logo 200 after the 2026-10-29 07:55 restart.

---

## Integrated alert on a product group: all Safety DB values -1 -> group IS_DELETED=1 in pva DICT_GRP_DATA (DISP_VIEW_199 join drops every row)   <!-- learned:integrated-alert-safety-blank-product-group-is-deleted-in-pv -->
_Learned from PVS-106447 · 2026-10-29 · confidence 0.80 · route A_

**Applies when:** A product-group alert (especially pva + faers/vaers) shows '-' for every Safety DB value while the other source is filled; the log shows 'PE combinations- PVA: 0' after an EBGM payload with TOTAL_PEC_COUNT > 0.

The pva mart builds PVS_APP_AGG_COUNTS_<exec> from PVS_APP_AGG_COUNTS_T_<exec> with an INNER JOIN on DISP_VIEW_199 (DICT_GRP_DATA WHERE IS_DELETED=0). If the product group is flagged deleted in the pva DICT_GRP_DATA (while live in PVR and active in the FAERS schema), the final table is empty, pvaList is empty, and every agg_alert row is built by createAggAlertForOtherDataSources with Safety DB fields -1. Case generation and EBGM still run on the group, so the run looks healthy. The pva DICT_GRP_DATA.LAST_INS_UPD_DT is refreshed by P_DICT_GRP_RESOLVE at every alert start, so it does not show when the delete happened.

**Evidence (PVS-106447):** PVS-106447: sales6 pva PVS_LOGGING runs 98/128/140 _T_ 258/304/304 -> final 0; DICT_GRP_DATA 2988767 IS_DELETED=1 (pva) vs 0 (faers); DISP_VIEW_199 view text; AggregateCaseAlertService.groovy:5795 createAggAlertForOtherDataSources.

---

## Aggregate details error page for one tenant only -> tenant field configuration upload enabled a field with no label   <!-- learned:agg-details-npe-tenant-field-config-unlabelled-enable -->
_Learned from PVS-106454 · 2026-10-29 · confidence 0.85 · route A_

**Applies when:** A tenant-only failure of aggregate/adhoc details or field lists with an NPE on display/label (contains/split on null) shortly after Control Panel field configuration uploads.

fetchAlertDetails/fieldListAdvanceFilter and other readers call display.contains/split on every enabled ALERT_FIELD entry. Tenant field configuration uploads (AggFieldConfigWorkbookService) write TENANT_AGG_RPT_FIELD_MAPPING, and VW_AGG_RPT_FIELD_MAPPING COALESCEs onto base rows; the newUd*Count slots have base DISPLAY NULL. Enabling a slot without a label therefore yields an enabled field with null display that breaks every aggregate details screen for that tenant only. The tenant table is protected by the VPD policy, so read Postgres audit_log/audit_child_log (entity_name 'Aggregate Field Configuration') to see what was enabled or renamed.

**Evidence (PVS-106454):** PVS-106454: 75freshsiab-bqa NPE AggregateCaseAlertService.groovy:4883 for tenant 4 only; audit 1533295-1533305/1534355 Enabled N->Y with no Display Label; pva AGG_RPT_FIELD_MAPPING 261-280 DISPLAY NULL; all_policies STRICT_DATA_POLICY on TENANT_AGG_RPT_FIELD_MAPPING.

---

## "All Angular screens show the error page" -> one row per screen in the incident table; often two defects, or a fix merged but not deployed   <!-- learned:angular-error-page-several-screens-separate-defects -->
_Learned from PVS-106454 (human review of the bot's RCA) · 2026-10-29 · route A_

**Applies when:** A ticket says several pvs-ng screens (ICR, Aggregate, Adhoc, ...) show the warning icon with "Go To Previous Page", or "no Angular screen opens".

pvs-ng shows that same page whichever backend call fails, so one report can cover unrelated defects. Map each named screen to its own endpoints and find each one's row in the harness's "Every failing site" table: the grid/list call (`*RestController.listByExecutedConfig`) as well as `fetchAlertDetails`. Do not clear a screen because the access log shows 200: these APIs catch the exception and return resultCode 500 in the body. When a screen fails with an exception that an existing ticket already fixed, compare that fix against the "Deployed build" commit (`git merge-base --is-ancestor <fix> <deployed>`). If the fix is merged but not deployed, the symptom is `cause: "environment"` with action "redeploy from <base>", not "unexplained".

**Evidence (PVS-106454):** 75freshsiab-bqa on 29-Oct. Aggregate details: NPE AggregateCaseAlertService.groovy:4883 (tenant 4, unlabelled enabled fields). ICR and Adhoc grids: MissingMethodException AlertService.$tt__collectAdvancedFilterFields from SingleCaseAlertRestController/SingleOnDemandAlertRestController.listByExecutedConfig, the PVS-105866 defect; its fix a91c71f5f9 merged 28-Oct 15:06 UTC but the env ran build 1c361a9 cut at 08:08 UTC. The bot fixed the aggregate defect and left ICR/Adhoc "not established" because the ICR details call returned 200 and the harness's incident block had been filled by id-varying TenantOwnershipPreUpdateListener noise.

---

## PVA drill-down 'no data' / empty case list -> caseDrillDown called with pvrTemplateId null builds 'SELECT  FROM gtt_cll_report_data'   <!-- learned:case-drill-down-null-template-empty-select-swallowed -->
_Learned from PVS-106017 · 2026-10-29 · confidence 0.60 · route B_

**Applies when:** A PVA report/export/case-series feature built on caseDrillDown returns no cases or blank case numbers while the Case Series screen for the same PEC lists cases; grep the log for 'Executing Report SQL: SELECT  FROM gtt_cll_report_data'.

Since template-driven drill-down, ReportExecutorService.fetchAlertDataFromReportSql selects only the columns of the CaseLineListingTemplate for pvrTemplateId. With a null id, CacheService.getAlertFieldsForICR returns [], the SQL becomes 'SELECT  FROM gtt_cll_report_data' and fails, and AggregateCaseAlertService.caseDrillDown swallows it into an empty list (the old log.error(e.printStackTrace()) logged only 'null'). Any caller that passes null instead of alertService.resolveTemplateId(...) shows 'no data'. Rows are keyed by javaVariable (icr.fixedFieldMap: masterCaseNum/masterVersionNum), not the legacy getRptFieldIndexCache '<field>_<idx>' keys.

**Evidence (PVS-106017):** PVS-106017: ReportIntegrationService.adhocDataMiningCaseData passed null (HEAD 47c6527393); ReportExecutorService.groovy:3127-3133; CacheService.groovy:2815-2829; SingleCaseAlertController.groovy:2621 resolves the template and works.

---

## Org PV-Admin value visible at Org but not for tenants -> refresh handler synced only the Org's per-tenant rows   <!-- learned:org-config-change-not-propagated-to-inheriting-tenants -->
_Learned from PVS-106481 · 2026-10-30 · confidence 0.88 · route A_

**Applies when:** A ticket says a value changed in PV Admin at Organization level shows in PVS for the Org but not for tenants, while PV Admin shows it for the tenant. Compare the per-tenant table's rows and last_updated across tenant_id, and grep the log for '<Domain>[tenant=...] synced'.

Business-config code lists (RMM_LOOKUP, SignalCodeList-style domains, reference types, action status labels, etc.) are materialized per tenant by BusinessConfigCodeListService.sync*(tenantId). RefreshConfigurationService.refreshConfigData passes a bare (Org) key with the Org tenant id, and handlers that call sync*(tenantId) directly update only the Org's rows. Tenants without a tenant_<id>.<key> override inherit the Org value through UtilService.getPropertyForTenant, so their rows go stale until restart. Use the inheriting-tenant sweep (as refreshDataSourceEnabled / handleAdhocAlertDynamicFields do).

**Evidence (PVS-106481):** PVS-106481: 75freshsiab-bqa rmm_lookup 'New Value' only for tenant 9999999 at 2026-10-29 16:19-16:23 UTC; log 'RmmLookup[tenant=9999999] synced' only; RefreshConfigurationService.groovy:252-255 syncRmmLookups(tenantId).

---

## Comment Template 'Last Updated By' stale / unexpected template updates -> aggregate label rename rewrites templates   <!-- learned:agg-label-rename-rewrites-comment-templates-without-modifier -->
_Learned from PVS-106482 · 2026-10-30 · confidence 0.85 · route A_

**Applies when:** A ticket says a comment template changed or shows the wrong modifier/date with no user edit; check audit_log for an 'Aggregate Field Configuration' UPDATE just before the commentTemplate UPDATE.

When an aggregate field label is renamed (7.6 AggFieldConfigWorkbookService.refreshAfterUpload, or Bootstrap on older releases), AlertFieldService.updatePreviousCommentTemplate rewrites every comment template's text and saves it. The audit log records the renaming user and lastUpdated moves, but modifiedBy was not stamped. Comment template audit entries that appear seconds after an 'Aggregate Field Configuration' audit entry come from this rewrite, not from a user editing the template.

**Evidence (PVS-106482):** PVS-106482: 75freshsiab-bqa audit_log 1300119 (label rename 10:22:37) -> 1300123/1300125 (commentTemplate UPDATE 10:22:40); comment_template 1070394 modified_by unchanged at version 7.

---

## 'Alert got failed while PRR score calculating' + 'URI is not absolute' -> statistics.internal.url blank in APP_CONFIG   <!-- learned:prr-score-uri-not-absolute-blank-statistics-internal-url -->
_Learned from PVS-106495 · 2026-10-30 · confidence 0.90 · route A_

**Applies when:** Aggregate alerts fail with 'Alert got failed while PRR/ROR score calculating' and the error text or log shows 'URI is not absolute', typically right after an env reinstall.

StatisticsService.callPRRStatisticalApi/callRORStatisticalApi POST to Holders.config.statistics.internal.url + 'getRorPrrSubgrps' (statistics.url for EBGM). The CSV default is blank and the value lives only in the pva APP_CONFIG / VW_ADMIN_APP_CONFIG row, so a PV-Suite reinstall/DB re-seed blanks it and every PRR alert fails with 'URI is not absolute'. Grep the log for 'PRR Statistics URL :' to see the resolved value, and check that the ror_prr container is up on :6365. This is config, not code.

**Evidence (PVS-106495):** PVS-106495: 75freshsiab-bqa 2026-10-30, URL http://10.105.1.152:6365/ before the reinstall and blank after; APP_CONFIG ids 4625/4631 NULL; StatisticsService.groovy:191-213; ReportIntegrationService.groovy:884.

---

## Case series 'no data' for one tenant + 'caseDrillDown > null' -> tenant's PVR drill-down template QUALITY_CHECKED=0   <!-- learned:case-series-empty-drilldown-template-not-quality-checked -->
_Learned from PVS-106514 · 2026-10-30 · confidence 0.85 · route A_

**Applies when:** Case series / drill-down returns 0 cases for alerts of one tenant (or one pvrTemplateId) while alert counts are present. Grep the app log for 'returned no column mapping for ICR template' and compare RPT_TEMPLT.QUALITY_CHECKED across the tenants' pvrTemplateIds.

pva case drill-down (p_case_drill_down) reads the template SQL from PVS_CACHED_DD_TEMPLATE_CONFIG (line ~4647, NO_DATA_FOUND if missing). That cache is filled only by P_GENERATE_DRILLDOWN_TEMPLATE_SQL, which ignores templates with RPT_TEMPLT.QUALITY_CHECKED <> 1. A tenant whose PVS Case Drilldown Template is not QC'd gets an empty case series for every alert. The app log shows only 'caseDrillDown:2774 > null' because the catch logs e.printStackTrace(). The real ORA-01403 is in container stdout, and AlertFieldInfoService warns 'DP package ... returned no column mapping for ICR template <id>' every 5 min.

**Evidence (PVS-106514):** PVS-106514: 75freshsiab-bqa ex_rconfig 11903 tenant 4 pvrTemplateId 235163700 QC=0 -> ORA-01403 PKG_PVS_CASE_DRILL_DOWN:4647; tenant 3 234986813 QC=1 works and started caching 63 s after its 30-Oct 09:43:14 edit; package body lines 4647, 4775.

---

## Alerts/screens fail with 'Pool empty busy:100' for hours -> leaked pva connection (unclosed new Sql(getPvaConnectionFromPool())), not load   <!-- learned:pva-pool-empty-check-unclosed-pooled-sql-leak -->
_Learned from PVS-106522 · 2026-10-31 · confidence 0.78 · route A_

**Applies when:** Several unrelated pva consumers (alert execution, refreshConfigData, dictionary search, UI) all log PoolExhaustedException 'size:100; busy:100' over a long window ending only at an app restart.

When dataSource_pva stays at busy:100 continuously until a restart, the pool is holding leaked connections, not just busy ones. SignalDataSourceService.getPvaConnectionFromPool() hands over ownership, and a Sql built on it that is not closed in finally leaks one connection per call. Count the leaky caller's log lines since the container start (e.g. 'buildCaseDetailModel: assembling model'). The stack in the failing alert or screen only names the victim. The last burst of load, such as an all-tenant RefreshConfigurationService fan-out, only tips the pool over.

**Evidence (PVS-106522):** PVS-106522/PVS-106527: 75freshsiab-bqa 31-Oct, Pool empty 08:01-09:35 UTC, restart 09:41; 83 case detail opens since 29-Oct 14:00 start; CaseInfoService.groovy:241 unclosed Sql; fix fc8b076d04 (PR #21230).

---

## Trend '-' for one tenant even with its own Trend Metric Field set -> the metric label is matched only against the tenant's relabelled field labels   <!-- learned:trend-metric-label-vs-tenant-relabelled-fields -->
_Learned from PVS-106329 · 2026-10-31 · confidence 1.00 · route human-approved in ticket chat_

**Applies when:** An aggregate Trend column shows '-' for one tenant only, and the log shows "Configured trend field '<X>' does not match any valid column for tenant <id>", even after the tenant set its own Trend Metric Field.

signal.trend.configured.field is a display label (e.g. 'New Count') that resolveTrendFieldFromDisplayName matches against the bound tenant's ALERT_FIELD cache. Tenants can relabel fields in Field Config (VW_AGG_RPT_FIELD_MAPPING coalesces tenant overrides), so an Org label no longer matches. Compare the tenant's labels in view_instance.column_seq with the configured value. Reading the tenant override alone (eaad58931d) is not enough: matching must fall back to the Org labels (6ce053ed69). Any feature that keys config on display labels has the same weakness.

**Evidence (PVS-106329):** PVS-106329: 75freshsiab-bqa 31-Oct, exec 12945 (tenant 4) WARN "'New Count' does not match ... for tenant 4" on every row at 10:38 UTC; tenant 4 view_instance newCount label 'New Count@DMV/Cum Count@DMV' vs tenant 3 'New Count/Cum Count'; 0 trend_category rows across execs 12906/12942/12945.

---

## Settings still 'reset' after a backfill fix -> rows saved with defaults before the backfill, or tenant rows created after it   <!-- learned:backfill-skips-rows-written-in-pre-backfill-window -->
_Learned from PVS-105919 · 2026-11-01 · confidence 1.00 · route human-approved in ticket chat_

**Applies when:** A per-user setting moved to a new table was backfilled, BQA passed, and the ticket is reopened with the setting reset again for some users.

A one-shot backfill that fills only NULL rows misses two groups: (1) rows the UI saved with defaults between the column-add deploy and the backfill deploy (an auto-save on a panel toggle stores the default field state), and (2) rows created after the backfill ran (new tenant memberships). Compare a stored value against the GSP default object: a stored value with every field false but panels open is a saved default, not an empty seed. Also check that UI fixes for save-on-load races are in the deployed build (deployed_build + merge-base --is-ancestor). A read fallback covers (2); (1) needs a data correction.

**Evidence (PVS-105919):** PVS-105919: 75freshsiab-bqa backfill ran 21-Oct 13:19 UTC; Snehee Gour's tenant-4 aggregate row has all fields false and was last used at 11:06 UTC that day; 17 NULL rows created after the backfill; deployed 2bfc5d4705 lacks aa618e31ed (PVS-106386); OptimisticLockingFailure on PVUSER_TENANTS 30/31-Oct.

---

## Signal details 500 with AIOOBE in _aggregateReview.gsp -> aggregate count label with '_' (pre-PVS-106205) or without '/'   <!-- learned:signal-details-500-aggregate-label-split -->
_Learned from PVS-106570 · 2026-11-01 · confidence 0.88 · route A_

**Applies when:** Every signal details page shows the 500 page, and the log shows 'details.gsp:620 ... _review.gsp:3 Error executing tag <g:render>' with an AIOOBE in gsp_signal_validatedSignal_includes_aggregateReview_gsp. Read AGG_RPT_FIELD_MAPPING.DISPLAY for newCount/newSeriousCount/eb05/rorValue in pva.

validatedSignal/details renders _aggregateReview.gsp, which indexes split('/')[1] on count labels and split('#OR')[1] on rorValue. Builds before 26fb704a0f packed labels as display+'_'+enabled and cut at the first '_', so any Org or tenant count label with an underscore before the '/' gives a 500 on every signal. At HEAD, a label with no '/' still breaks the template.

**Evidence (PVS-106570):** PVS-106570: 75freshsiab-bqa 2026-11-01 17:01 UTC; pva newCount DISPLAY 'New Count_DR/Cum Count_DR'; deployed 2bfc5d4705 lacks 26fb704a0f; Groovy replay reproduced the AIOOBE.

---

## Business Rule save silently fails + '"".id' MissingPropertyException -> PVCC ORA-00001 on tenant-blind UK1_CODE_VALUE   <!-- learned:business-rule-category-ora00001-tenant-blind-code-value-key -->
_Learned from PVS-106574 · 2026-11-02 · confidence 0.80 · route A_

**Applies when:** A Business Rule (or any PVCC category/code value) save fails for some tenants or some category names, with saveRule:378 MissingPropertyException '.id on String' and 'Response received: ... status:Fail' in the PVS log.

BusinessConfigurationService.populateRuleInformation posts each rule category to PVCC /pvcc/api/codevalue and reads result.data.id without checking result.status. On 7.6, pvcc-api CategoryServiceImpl.saveCodeValue looks the value up under tenant VPD and then inserts. PVR_DB_APP.UK1_CODE_VALUE is (code_list_id, value, parent_id) with no tenant_id, so a category name already owned by ANOTHER tenant gives ORA-00001. PVCC returns HTTP 200 status Fail with empty data, and PVS throws 'No such property: id for class: java.lang.String' and re-renders Create Rule with no message. The PVCC container log (evidence logs --container pvcc) shows the bound tenant and the ORA code. PVS logs 'Response received:' with the Fail body.

**Evidence (PVS-106574):** PVS-106574: 75freshsiab-bqa 2026-11-01, 6 failures, all tenant 3, ORA-00001 UK1_CODE_VALUE at CategoryServiceImpl.java:200. all_ind_columns UK1_CODE_VALUE = CODE_LIST_ID, VALUE, PARENT_ID. CODE_VALUE has STRICT/HYBRID VPD policies. BusinessConfigurationService.groovy:163.

---

## Groovy Sql.call NPE 'close() on null object' -> explicit NULL bind overrode a PL/SQL DEFAULT and the proc never opened its cursor   <!-- learned:plsql-explicit-null-overrides-default-cursor-not-opened -->
_Learned from PVS-106561 · 2026-11-02 · confidence 0.85 · route A_

**Applies when:** A mart procedure call (often p_case_drill_down) fails with the close()-on-null NPE right after the closure's 'Data is present in cursor' log line, typically after a release that changed the number of bind arguments.

groovy.sql.Sql.call with a Sql.resultSet(CURSOR) out parameter throws 'NullPointerException: Cannot invoke method close() on null object' (GroovyResultSetExtension.invokeMethod <- Sql.closeResources) when the procedure returns without opening the cursor. In PVS this happens when a call widened to more positional arguments passes null for optional parameters: an explicit NULL overrides the procedure's DEFAULT, so guards like IF p_report_generation = 0 are false. Pass the declared defaults, read from the package spec or all_arguments.

**Evidence (PVS-106561):** PVS-106561: 75freshsiab-bqa 2026-11-01 12:00:50 addCaseToSignal NPE at SingleCaseAlertService.groovy:4636; pva PKG_PVS_CASE_DRILL_DOWN p_report_generation DEFAULT 0 (line 3858) and OPEN ref_cur only under IF p_report_generation = 0 (4685-4699); the 7.1.3 call passed 10 arguments.

---

## Alert grid 'Showing 0 of 0 (filtered from N)' after a re-run -> failed run archived the latest rows and the restore SQL failed   <!-- learned:grid-filtered-from-n-failed-rerun-archived-rows-stranded -->
_Learned from PVS-106558 · 2026-11-02 · confidence 0.88 · route A_

**Applies when:** An aggregate/ICR alert opens with an empty grid ('No matching records found', footer 'filtered from N total entries') and no filter applied, especially when ex_rconfig shows a later non-latest execution for the same config; grep for 'Data cleanup failed for failed execution'.

When a re-run fails after ArchiveService.moveDatatoArchive, handleFailedExecution calls AlertService.dataCleanUpForFailedExecution to move the previous execution back from archived_* tables. On Postgres that DO block used INSERT INTO attachment_link ... ON CONFLICT (reference_id), and attachment_link has only PK(id), so every restore rolled back. The latest exec_config is left with 0 live rows (rows only in archived_agg_alert/archived_single_case_alert), and the failed exec keeps its rows in the live table. Compare live and archived row counts per exec_configuration_id for the config before debugging grid filters or the Angular view.

**Evidence (PVS-106558):** PVS-106558: 75freshsiab-bqa 01-Nov, config 13852: agg_alert exec 14643 = 179, archived_agg_alert exec 14640 = 179, ex_rconfig 14640 is_latest; log 10:11:41 ON CONFLICT error at AlertService dataCleanUpForFailedExecution; SignalQueryHelper.groovy agg/icr_data_clean_for_failed_execution; local PG16 replay reproduced 'inline_code_block line 147 at RAISE'.

---

## ICR grid shows another profile's fields (HH vs AH) -> profile CLL template at save time is persisted on the alert   <!-- learned:icr-grid-wrong-profile-fields-template-stamped-at-save -->
_Learned from PVS-106605 · 2026-11-03 · confidence 0.82 · route A_

**Applies when:** A ticket says ICR grid fields belong to a different profile (HH vs AH/Vet). Grep the log for '[Profiles][tenant=N] ... caseLineListingTemplate=' and 'Case Line Listing template changed', compare its time with the alert's run time, and check the view's alertType 'Single Case Alert - <pvrTemplateId>'.

An ICR alert's columns and java variables come from Configuration.pvrTemplateId, set once at save by AlertController.setTemplateToAlert from the tenant profile's caseLineListingTemplate and copied into every execution. If the PV Admin usergroup.profiles named the wrong template when the alert was saved/run (e.g. a VET profile pointing to the Drug 'PVS Case Drilldown Template'), the alert shows those fields for good. Correcting the profile ('Case Line Listing template changed' in RefreshConfigurationService) fixes only alerts saved after the change.

**Evidence (PVS-106605):** PVS-106605: devintmtvig tenant 4 exec 45 ran 09:05:50 UTC 02-Nov; profile changed 11:07:44 UTC; view 47317 = 'Single Case Alert - 382178'; AlertController.groovy:70-91; ReportExecutorService.groovy:2407-2408

---

## Product Dictionary 'foreground for data mining run' checkbox missing -> no selectable=1 row in pva pvs_search_attributes (OOB seeds none)   <!-- learned:foreground-run-checkbox-needs-pvs-search-attributes-mapping -->
_Learned from PVS-105877 · 2026-11-03 · confidence 0.70 · route B_

**Applies when:** A ticket says the Product Dictionary foreground-run checkbox disappeared, especially on a fresh or siab install.

The #fRun checkbox shows only when DictionaryProductGroupService.getPvsSearchAttributes finds a pvs_search_attributes row with selectable=1 for a selectable SELECTBOX attribute in pvr_search_dict. The OOB mart script seeds only DISP_VIEW_10000 with selectable=0, so every fresh install hides it. A SELECTABLE=1 flag on the DISP_VIEW_* value rows is irrelevant. The usual 'worked earlier' is a different environment with configured mappings.

**Evidence (PVS-105877):** PVS-105877: tester screenshots of 75BQA_MT pvs_search_attributes (1 row, selectable 0) and the OOB MERGE script; DictionaryProductGroupService.groovy:311-332; dictionaries.js:2980-2995; working screenshot from pvs-custom-fdr.

---

## Alert config 'File Type' shows 'No results found' / wrong type -> user has no group-mapped profile, or the tenant has duplicate profiles   <!-- learned:spotfire-file-type-empty-no-group-profile-or-duplicate-tenan -->
_Learned from PVS-106669 · 2026-11-03 · confidence 0.78 · route A_

**Applies when:** A ticket says the Generate Analysis File Type is empty or offers the wrong profile type (Drug instead of Vet) on an alert configuration page.

#spotfireType (_templateQueries.gsp) is rendered empty and filled only by syncSpotfireTypeFromProfile from user/getAssignedProfiles (group-mapped profiles). A user whose groups map no profile (e.g. only the tenant's 'Default' WORKFLOW_GROUP) gets an empty list. Separately, a tenant with more than one user_profile row is skipped by BootstrapService.generateProfilingData ('N profiles exist, only one allowed'), so its configured VET profile never replaces a stale DRUG one, and AH tenants see Drug/Vaccine.

**Evidence (PVS-106669):** PVS-106669: devintmtvig user 28665 only in group 40467 (WORKFLOW_GROUP, no mapping); tenant 5 user_profile 40889/42705/44660 all DRUG; Bootstrap log 03-Nov 06:37:18 '[Profiles][tenant=5] 3 profiles exist'; configurationCommon.js:51-60; UserService.getAssignedProfilesWithDefault.

---

## Odd/bare chips under 'Previous Period Fields' -> AGG_RPT_FIELD_MAPPING.IS_PREVIOUS_ENABLE + #OR label split drops 'Prev Period n'   <!-- learned:prev-period-fields-from-is-previous-enable-and-or-label-pref -->
_Learned from PVS-100084 · 2026-11-04 · confidence 0.72 · route B_

**Applies when:** A ticket says the aggregate field-selection panel lists unexpected, duplicated or unprefixed fields under 'Previous Period Fields'.

The aggregate column panel's Previous Period groups are generated by ViewInstanceService.preparePrevColumns/preparePrevColumnsForViews: one exe<n><name> per prev column for every AGG_RPT_FIELD_MAPPING row of type count/subGroup/countStacked with IS_PREVIOUS_ENABLE=1, labelled 'Prev Period n <display>'. updateFieldLabel then splits on '#OR' for rationale/ror*/pt/currentDisposition, so before the PVS-100084 fix a prev column of a #OR field showed only the alternative (bare 'DSS', 'iROR'). Unexpected entries usually mean a mart row with IS_PREVIOUS_ENABLE=1, not domain or Angular logic.

**Evidence (PVS-100084):** PVS-100084: screenshots show DSS x3 and iROR/iROR05/iROR95 x3; ViewInstanceService.groovy preparePrevColumns (~4505) and updateFieldLabel (~4310); defaultAggregateField_SAFETY.sql rationale/pecImpNumHigh rows.

---

## ICR grid 'fields missing / wrong profile fields' with the right template -> System View = profile column-order list ∩ PVR template fields   <!-- learned:icr-system-view-is-profile-list-intersect-template -->
_Learned from PVS-106605 · 2026-11-10 · confidence 1.00 · route human-approved in ticket chat_

**Applies when:** A ticket says ICR grid fields are missing, extra, or in Optional instead of the System View, while ex_rconfig.pvr_template_id already points to the correct profile template.

ICR columns = PVR CLL template fields (synced into PVS cll_templt/rpt_field_info). Selected/System View = configurations.profileTypeViewMapping[profile].icr list (scaColumnOrderListDrug/Vet, code default + APP_CONFIG workbook) filtered to template javaVariables (AlertFieldService.buildConfigFields); list entries not in the template are silently dropped, template fields not in the list go to Optional. Compare three sets: PVR template columns (PVR_WEB_APP_* cll_templt -> rpt_field_info -> rpt_field), PVS rpt_field_info for the template, and the profile list. A missing field is a PVR template or spec gap; a key mismatch (same label, different javaVariable) puts a field in Optional.

**Evidence (PVS-106605):** PVS-106605: devintmtvig exec 66 template 500518; PVR 500518/500198/501793 identical 60 fields, equal to PVS list 55416; VET list eventDetailRechallenge vs template prodDrugsPosRechallenge; doseRegimensDose not in template; 12 expected AH fields in neither.

---

## 'Exception occured while creating Config and Ex Config for Master Template' -> real exception is in container stdout; often getAll nulls for stale assignment ids   <!-- learned:master-template-wrapper-exception-real-cause-in-stdout -->
_Learned from PVS-107137 · 2026-11-13 · confidence 0.85 · route A_

**Applies when:** A hierarchy/master-template (PAHA) aggregate alert fails at ~10% with 'Exception occured while creating Config and Ex Config for Master Template'.

createConfigurationsAndExConfigurationsBasedOnPVA caught every exception, called ex.printStackTrace() and rethrew a cause-less wrapper, so the app log and error page show only the wrapper. Read the real trace with `evidence logs --container pvs --pattern "Cannot get property|NullObject|closure2[0-9]{2}"`. A common cause: pva PRODUCT_ASSIGNMENT_USERS/GROUPS reference ids absent from PVS pvuser/groups (mart shared or stale), and User.getAll/Group.getAll return nulls for them.

**Evidence (PVS-107137):** PVS-107137: custom-formal 2026-11-12 10:10:26 stdout NPE at ReportExecutorService.groovy:5652; pva assignment users 71916/311795/8750 and group 6033769 missing from Postgres pvuser/groups.

---

## ICR advanced filter value list 'No items found' for a PVS column -> template-mode processData isAutocomplete=false with no possible values   <!-- learned:icr-template-pvs-field-empty-advanced-filter-values -->
_Learned from PVS-107071 · 2026-11-13 · confidence 0.78 · route A_

**Applies when:** An ICR (single case) advanced filter Value dropdown is empty for a PVS column while the column-level filter lists values; the view's alert_type is 'Single Case Alert - <templateId>'.

In template mode SingleCaseAlertRestService.processData marks every PVS-only field (no javaVariable: name, comments, justification, ...) isAutocomplete=false, so pvs-ng shows a static select filled from fetchPossibleValuesForTemplate. That method supplies values only for template fields and a fixed set of PVS keys (priority, disposition, assignedTo/Group, signal, tags, currentRun, aiProposedDisposition). Any other PVS string field shows 'No items found'. Either add it to the autocomplete list (served by AdvancedFilterRestController.fetchAjaxAdvancedFilterSearch) or populate its values.

**Evidence (PVS-107071):** PVS-107071: 75freshsiab-bqa view 1294507 'Single Case Alert - 234986813 - Dashboard'; SingleCaseAlertRestService.groovy:1244; fetchPossibleValuesForTemplate has no 'name'; expression-row.component.ts computeShowSelect/computeShowAutoComplete.

---

## Emails not received + 'constructed without a message content render' -> mail-oauth Graph/OAuth builder factories lack the renderer   <!-- learned:graph-oauth-mail-no-content-renderer-view-emails-dropped -->
_Learned from PVS-106920 · 2026-11-13 · confidence 0.85 · route A_

**Applies when:** A ticket says notification or memo emails are not received while the UI shows them as sent; grep the app log for 'Sending email failed for tenant' and 'without a message content render'.

On 7.6, EmailService.sendMail sends body(view: ...) through tenantMailService (mail-oauth TenantMailService). For oAuth/Graph mail it uses graphMailMessageBuilderFactory/oauthMailMessageBuilderFactory, which mail-oauth 7.6.0-M4 registers without mailMessageContentRenderer (and Graph without grailsMimeUtility), so every view-based email throws GrailsMailException in AppTenantMailService and is only logged. Callers such as Signal Memo stamp 'Email Sent' anyway. html-only sends are unaffected. Fix by wiring the factories in resources.groovy (or in the plugin).

**Evidence (PVS-106920):** PVS-106920: 75freshsiab-bqa 2026-11-08 05:07:20 UTC signal 4001488 memo -> AppTenantMailService GrailsMailException at EmailService.groovy:181; Org config grails.mail.oAuth.enabled/graph.enabled=true; MailOauthGrailsPlugin M4 doWithSpring bytecode; mail-oauth bumped to M4 in 8fec54459b (2026-11-04).

---

## pvs-ng modal 'nothing happens / no warning' with 200 response -> ngb-alert rendered off-screen at top of scrolled modal body   <!-- learned:pvs-ng-modal-alert-offscreen-no-feedback -->
_Learned from PVS-106714 · 2026-11-13 · confidence 0.85 · route A_

**Applies when:** A pvs-ng modal action (delete/save) reportedly gives no feedback, the network call returns 200 and the modal stays open, while the GSP equivalent shows the message.

pvs-ng modals (e.g. AdvancedFilterModalComponent) show server failure messages in an ngb-alert at the top of the modal body and auto-close them after 5 s. When the modal body is scrolled to the action buttons, the message renders out of view, so a correct backend TXN_FAILURE looks like 'nothing happens'. Check whether the modal stayed open after a 200 response and whether the backend's success-only log line is missing before suspecting the backend.

**Evidence (PVS-106714):** PVS-106714: custom-formal 2026-11-04, filter 6244562 linked to view 'try delet'; video shows DELETE advancedFilterRest/delete 200 with the modal scrolled down; no 'deleting advance filter' log; advanced-filter-modal.component.html:13-17 / .ts showAlertMessage.

---

## Aggregate grid 'X of N (filtered from N+k)' with no filter -> tenant and Org dispositions share a display name, name resolved to one id   <!-- learned:grid-filtered-count-short-same-name-tenant-and-org-dispositi -->
_Learned from PVS-106710 · 2026-11-13 · confidence 0.85 · route A_

**Applies when:** A tenant user sees fewer grid entries than the total ('filtered from N') with no filter, and the missing rows all carry one disposition that is Org-owned.

recordsTotal comes from ex_rconfig.disp_counts, but recordsFiltered/list resolve the default open-disposition NAMES via CacheService.preferOwnTenantRows (one row per displayName, tenant-own wins). If a tenant has its own disposition with the same displayName as an enabled Org disposition, PECs on the Org one disappear wherever the filter compares ids (pre-ce27a5b4ad aggregate list/count; check any remaining dispId/disposition.id paths). Group agg_alert by disposition_id for the exec, diff against disp_counts, then search audit_log (entity_name='disposition') for a same-name rename in the tenant. To identify the build that ran on a past day, match the logged method line numbers (e.g. generateFilteredCountAlertList:<line>) against git rev-list --first-parent of the release branch.

**Evidence (PVS-106710):** PVS-106710: 75freshsiab-bqa exec 17593/17588, 98x590 + 1x137379 (Org 'Correction'); tenant-3 disposition 131476 named 'Correction' 29-Oct 11:54 to 05-Nov 09:21 UTC (audit 1553220/3253131); log generateFilteredCountAlertList:17680 = build 2c0d08c8e0 without PVS-106369.

---

## ICR field configured containerView 1 shows under Optional -> column-order list uses a legacy SCA name the template lacks   <!-- learned:icr-config-legacy-sca-name-dropped-to-optional -->
_Learned from PVS-106703 · 2026-11-13 · confidence 0.88 · route A_

**Applies when:** A ticket says an ICR/adhoc field configured in sca*ColumnOrderList* with containerView 1/2 appears under Optional Fields or is missing from the System View.

For template ICR/on-demand alerts, AlertFieldService.buildConfigFields keeps only column-order entries whose name is a template javaVariable or pvsSpecificField. An entry with a legacy SCA column name (e.g. seriousUnlistedRelated instead of cpatPrimarySur) is silently dropped, and the template's own field falls to Optional (containerView 3) via buildTemplateOnlyFields. Compare the PV Admin list names against rpt_field_info.java_variable for the alert's pvr_template_id before suspecting the Angular panel.

**Evidence (PVS-106703):** PVS-106703: custom-formal APP_CONFIG 5973 'seriousUnlistedRelated' vs template 5377974 java_variable cpatPrimarySur; AlertFieldService.groovy buildConfigFields.

---

## Case series slow to open -> fixed 20-80 s per p_case_drill_down call in the template SQL step, independent of row count   <!-- learned:case-series-slow-fixed-cost-drilldown-template-sql -->
_Learned from PVS-106591 · 2026-11-13 · confidence 0.85 · route A_

**Applies when:** A ticket says a case series / drill-down from an aggregate count is slow or blank for a long time.

Case series opening time is dominated by pva PKG_PVS_CASE_DRILL_DOWN executing the cached CLL template SQL (INSERT INTO gtt_cll_report_data || PVS_CACHED_DD_TEMPLATE_CONFIG.TEMPLATE_SQL). PVS_LOGGING logs that step as g_sql 'TEXT' (or 'EOF' for the empty last chunk), and its duration is the per-call cost. It is roughly constant (20-80 s) whether 0, 1 or 200 rows return, so the synchronous first batch of 50 and each background chunk, including a final empty EOF call, each pay it. App-side timing: 'total time taken in fetching cases: N from mart is X s'.

**Evidence (PVS-106591):** PVS-106591: 75freshsiab-bqa 02-Nov run 14654: TEXT 80 s for 50 rows, 31 s for 9, EOF 43 s for 0; 11-13 Nov TEXT 22-57 s for 1-200 rows; package body lines 4668-4698.

---

## ICR Optional Fields lists internal fields (Case ID, Version Number, ...) -> unified OOB template carries them; 7.6 offers every template field   <!-- learned:icr-optional-panel-shows-template-internal-fields -->
_Learned from PVS-104724 · 2026-11-13 · confidence 0.78 · route A_

**Applies when:** A ticket says the ICR / case series field panel shows extra, internal-looking or 'new' fields compared with 7.1.x.

In 7.6, AlertFieldService.fetchICRAlertFieldsNew offers every template field the profile column-order list does not place as an Optional field (buildTemplateOnlyFields). The unified OOB 'PVS Case Drilldown Template' carries app-internal fields so PVS can read them. pvsignal.icr.fixedFields (PVS-97534) hides only fields PVS appends itself (rpt_field_info.fixed_field=true); before PVS-104724, a fixed field the template already had was shown. Compare the template's rpt_field_info (fixed_field) with the fixedFields list and the column-order list before touching pvs-ng.

**Evidence (PVS-104724):** PVS-104724: custom-formal templates 5377974/5924342 hold all 23 fields with fixed_field=false; env fixedFields DRUG has 14 entries; AlertFieldService.groovy fetchICRAlertFieldsNew/buildTemplateOnlyFields.

---

## Case series feature returns only the first 50 cases -> action ran while background chunk load was still storing rows   <!-- learned:case-series-partial-while-background-loading -->
_Learned from PVS-107209 · 2026-11-13 · confidence 0.80 · route A_

**Applies when:** A ticket says a case series derived report/export/summary has exactly 50 (or the first-batch size) cases while the count is larger, and the same action from the aggregate count works.

7.6 case series (SingleCaseAlertController.caseSeriesDetails) stores only the first drill-down batch synchronously and loads the rest via parallelyCreateSCAlerts -> case.drilldown.data.prepared -> CaseSeriesService.generateCaseSeriesData in chunks. Anything that reads single_case_alert for the case series exec during that window (Template Library report, exports) sees a partial list. Compare the action's timestamp with single_case_alert.date_created grouped by second for the exec, and with the 'fetching chunk with offset' / 'send complete notification' log lines.

**Evidence (PVS-107209):** PVS-107209: 75freshsiab-bqa exec 28310 rows 50 at 12:13:48 + 50 at 12:14:37 UTC; report exportConfiguration at 12:14:15; signal_report 5995861; ReportIntegrationService.singleCaseData.

---

## Template Library Run / report from PEC slow to respond -> case drill-down + PVR submit ran on the request thread   <!-- learned:template-library-run-blocks-on-sync-drilldown -->
_Learned from PVS-107166 · 2026-11-13 · confidence 0.80 · route A_

**Applies when:** A ticket says Run on a Template Library report (aggregate/ICR/signal PV Reports page) takes long before the confirmation message appears.

ReportTemplateRestController.runReport (api/reportBuilder) called exportConfiguration synchronously: caseDataForExport -> caseDrillDown with the template id (pva TEXT step 20-80 s) -> PVR case series -> executeAdhocReport, and only then redirected with 'report.builder.ok'. A slow page after Run is therefore the drill-down cost on the request thread; check exec-thread timing between 'Calling exportConfiguration..' and 'Params: -------------'.

**Evidence (PVS-107166):** PVS-107166: 75freshsiab-bqa 13-Nov 04:56:18-04:57:11 UTC exec-20; 'total time taken in fetching cases: 99 from mart is 48 s'; pva PVS_LOGGING run 27240 TEXT 47 s; ReportTemplateRestController.groovy runReport.

---

## /signal returns Tomcat 404 after restart -> startup migration blocked on a table lock, then a restart left the Liquibase lock held   <!-- learned:signal-404-liquibase-lock-stuck-rls-setup -->
_Learned from ISSUE-2 · 2026-11-14 · confidence 1.00 · route human-approved in ticket chat_

**Applies when:** The whole PVS app is unreachable with Tomcat's own 'HTTP Status 404 - Not Found' on /signal/, other containers up, pvs container log quiet or ending in 'Could not acquire change log lock'.

A bare Tomcat 404 means the signal context failed to start; read `docker logs --tail` of pvs and `docker events --filter container=pvs` for restarts. If startup hit LockException, read pvs_web_app.databasechangeloglock and pg_stat_activity/pg_blocking_pids: a runAlways changeset (tenantContextSetup) waiting on AccessExclusiveLock behind a long-running reader hangs the boot with no error, and a restart during that wait leaves the lock row set. Check the deployed build contains 478efbbbf1 (PVS-106079, no global policy drop). Recovery is environment work: identify and stop the blocker, kill the orphaned migration backend, release the lock, restart once.

**Evidence (ISSUE-2):** ISSUE-2: pvs-custom-formal 13-Nov 20:13-20:49 UTC; DO-block DROP POLICY pid 53625 waiting on priority_disposition_config behind f_alert_operational_case_review_compliance() pid 11699 (from 10.105.0.97, running since 13:22); docker restart 20:42 left lock held by 6f96da2217a1; deployed 70625a145f lacks 478efbbbf1.

---

## PEC/case linked to a Read Only signal with no message -> that alert type's changeDisposition lacks checkAlertsLinkedToSignal   <!-- learned:signal-read-only-bypassed-by-alert-link-path-missing-check -->
_Learned from PVS-107212 · 2026-11-15 · confidence 0.88 · route A_

**Applies when:** A ticket says an alert row could be linked to a Read Only or rule-blocked signal from one alert type's review screen with no message, while other alert types are refused.

Signal Validation Rules (PVS-41128) are enforced on alert->signal links only where the alert service calls SignalValidationRuleService.checkAlertsLinkedToSignal before writing (Aggregate, ICR, Literature, Ad-hoc). An alert type whose changeDisposition omits it (EVDAS before PVS-107212) links silently to Read Only or rule-blocked signals. grep checkAlertsLinkedToSignal across *AlertService before suspecting the rule engine.

**Evidence (PVS-107212):** PVS-107212: 75freshsiab-bqa signal 5981627 / evdas_alert 386028 linked 13-Nov 13:40:17 UTC during Read Only rule 5714108; EvdasAlertService.changeDisposition had no call, unlike AggregateCaseAlertService.groovy:3314.

---

## Success toast but nothing changed after a Signal Validation Rule -> GSP .done() ignores {status:false} from a PVS-41128 check   <!-- learned:signal-rule-block-shown-as-success-js-ignores-status-false -->
_Learned from PVS-107211 · 2026-11-15 · confidence 0.88 · route A_

**Applies when:** A ticket says a signal action shows success (or no message) but the change was not applied while a Signal Validation Rule is configured; the app log is silent and the audit log has no entry for the action.

PVS-41128 added Signal Validation Rule checks to many ValidatedSignalController endpoints. They return HTTP 200 with {status:false, message:violationMessage} (or success:false). GSP page scripts written before that show a success toast based on response.data or on reaching .done, so a rule-blocked action looks successful while nothing changed. The fix belongs in the endpoint's JS caller, not in the rule engine.

**Evidence (PVS-107211):** PVS-107211: 75freshsiab-bqa signal 6021341, validated_agg_alerts row still present, no 'PEC dissociated' audit; disassociate.js:126-141 vs ValidatedSignalController.groovy:1907-1912.

---

## Save passes a Signal Validation Rule but leaves the signal violating it -> rules evaluated before the save recalculates Due Date   <!-- learned:signal-rule-bypassed-by-recalculated-due-date -->
_Learned from PVS-107205 · 2026-11-15 · confidence 0.85 · route A_

**Applies when:** A save succeeds but the signal then breaks a Due Date/Date Closed rule and the next update is refused; look for a System 'Due date has been updated.' history row seconds after the user's save.

PVS-41128 rule checks evaluate the signal plus a changeContext of the edited fields. Saves that recalculate derived fields afterwards (calculateDueIn after a Workflow Log save, priority change, disposition change) store a Due Date the rules never saw, so the next unrelated save is blocked. The fix is to project the recalculated value into changeContext ('General Information|Due Date' / 'Due In').

**Evidence (PVS-107205):** PVS-107205: 75freshsiab-bqa signal 5942297, Assessment Date row 5945447 at 11:19:49 UTC and Due Date row 5945658 at 11:19:53; ValidatedSignalController.groovy:2496-2506; ValidatedSignalService.groovy:7305

---

## pvs-ng shows raw i18n keys intermittently -> translate.instant() read once before en.json loads   <!-- learned:pvs-ng-raw-i18n-key-instant-before-translations-load -->
_Learned from PVS-107186 · 2026-11-15 · confidence 0.85 · route B_

**Applies when:** A pvs-ng ticket shows a raw message key (often the tab title or dropdown/grid labels) only sometimes, while the rest of the page is translated.

pvs-ng loads translations only in an APP_BOOTSTRAP_LISTENER (app.config.ts), after the first navigation's resolvers and component field initialisers may run. Any translate.instant() in a route title resolver, field initialiser or one-shot config returns the key on a direct open/reload and is never re-read. Template | translate pipes are unaffected, which is why only some labels on the page are raw.

**Evidence (PVS-107186):** PVS-107186: signal-validation-rules.routes.ts:10-16 and rule-editor.component.ts:46-55 at 73ace3d8; screenshot tab 'signalValidationRules.editor.title' with panel header translated; fix 35dddd80 translation.util.ts.

---

## Archived hierarchy alert case series empty -> drill-down keyed by masterCachedConfigId, not execution   <!-- learned:hierarchy-alert-drilldown-keyed-by-master-cached-config -->
_Learned from PVS-107176 · 2026-11-16 · confidence 0.70 · route B_

**Applies when:** A ticket says case series from an archived or previous execution of a hierarchy/master-template aggregate alert is empty or wrong while the current execution works.

For master-template (hierarchy) aggregate alerts, AggregateCaseAlertService.fetchParameterMap replaces the execution id with the master template's masterCachedConfigId and passes only that to p_case_drill_down. The mart's pvs_dd_temp_<id>_cloud tables hold only the latest run, so New-count drill-downs from archived executions return nothing, and may return cases from a newer run when date ranges overlap. Cum count still works because it is fetched dynamically.

**Evidence (PVS-107176):** PVS-107176: AggregateCaseAlertService.groovy:2366-2370, 2243-2244; SingleCaseAlertController.groovy:2484-2491; EMA ASPARAGINASE Monthly screenshots.

---

## ICR alert lost/gained fields after a PVR template edit -> PVR callback rewrites the shared per-template field set in place   <!-- learned:icr-pvr-template-edit-retroactively-changes-alert-columns -->
_Learned from PVS-107135 · 2026-11-16 · confidence 0.85 · route A_

**Applies when:** A ticket says ICR grid fields changed, disappeared or appeared for an existing alert after someone edited a Case Series/CLL template in PV Reports; grep the app log for 'AlertFieldInfoService.*<templateId>' and '1 removed ['.

ICR alert columns are keyed only by ex_rconfig.pvr_template_id (CacheService.getAlertFieldsForICR / CaseLineListingTemplate by pvrTemplateId). A PVR template save posts a callback to AlertFieldInfoService.updateCllAndRefreshView, which rebuilds every holding tenant's columnList, refreshes all ICR views of that template and prunes filters/sorting on removed fields. No per-execution snapshot exists, so existing alerts change immediately. PVS keeps its own template name, so a PVR rename is not mirrored and the profile health check then reports the name 'does not exist in PVR'.

**Evidence (PVS-107135):** PVS-107135: pvsng-ah-bqa 2026-11-12 11:30:55 UTC callback for 127121, '1 removed [case.patient.breed]' for tenants 2/4/5/6/9999999; exec 67 rows still hold the case.patient.breed key in case_data_json; AlertFieldInfoService.groovy:157-191.

---

## Template Library report 'failed' from PVS -> PVR ORA error in PVR_DB_APP.PVR_APP_EXCEPTION, often a missing field lookup view   <!-- learned:template-library-report-failed-read-pvr-app-exception -->
_Learned from PVS-107051 · 2026-11-16 · confidence 0.85 · route A_

**Applies when:** PVS adhoc/signal report from the Template Library fails for one template while others on the same case series complete.

When PVS shows 'Report ... is failed' for a Template Library/case series report, the PVS log only shows adhocReportsCallback executionStatus:ERROR. PVR_WEB_APP.EX_STATUS/EX_RCONFIG are VPD-hidden for the read-only user, but PVR_DB_APP.PVR_APP_EXCEPTION (filter by exception_dt and OBJECT_NAME = upper(report name)) holds the real ORA error. For ORA-00942 in PKG_CREATE_REPORT_SQL, join the template's RPT_FIELD_INFO -> RPT_FIELD -> SOURCE_COLUMN_MASTER and check that TABLE_NAME_ATM_ID / LM_TABLE_NAME_ATM_ID exist in all_objects. Compare with an OOB template on the same case series to separate template problems from PVS ones.

**Evidence (PVS-107051):** PVS-107051: 75freshsiab-bqa 11-Nov 12:26:43 UTC, template 231806165 (tenant 4, QC 0) ORA-00942 at PKG_CREATE_REPORT_SQL:8608; case.patient.agePrecision lookup VW_VICH_PRECISION_CATEGORY absent; OOB 73687283 completed at 12:28:15 on the same case series.

---

## Spotfire analysis file opens in another tenant -> dataAnalysis/view trusts fileName; tenant is the library folder suffix   <!-- learned:spotfire-file-tenant-is-library-folder-suffix -->
_Learned from PVS-107037 · 2026-11-16 · confidence 0.88 · route A_

**Applies when:** A multi-tenant ticket says a Spotfire/analysis/dashboard file from one tenant opens in another via a copied URL. Grep the app log for 'Server Url --------' lines where the file folder suffix (PVA_Reports_N) differs from &tenant_id=.

Spotfire analysis/report files are stored per tenant under <spotfire.libraryRoot>_<tenantId> (SpotfireService.appendTenantSuffix / resolveTenantPath). DataAnalysisController.view builds the Spotfire render URL straight from the request fileName, and Spotfire only receives tenant_id=<session tenant> without enforcing it. The folder suffix is therefore the only tenant boundary, and PVS must compare it with TenantContext.currentId().

**Evidence (PVS-107037):** PVS-107037: 75freshsiab-bqa 2026-11-11 10:42:51 UTC, file PVA_Reports_4/U_Copied_alert_Drug_Interval_pva_ex_25436 with tenant_id=3; DataAnalysisController.view had no ownership check.

---

## Blank/partial page instead of the standard error screen -> GSP action used render(status: 404) without a view   <!-- learned:gsp-action-status-only-render-blank-page -->
_Learned from PVS-107022 · 2026-11-16 · confidence 0.82 · route A_

**Applies when:** A ticket reports a blank 'Page Not found' or empty page instead of the standard error screen, often when opening another tenant's URL, and the log shows ErrorPageFilter.handleCommittedResponse for that request.

In Grails 7, render(status: X) with no text/view only sets the status (ResponseRenderer.handleStatusArgument) and leaves renderView true. A full-page GSP action that returns after it still renders its default view and layout with no model. That render fails after commit ('Cannot create a session after the response has been committed'), and Spring Boot ErrorPageFilter logs 'Cannot forward to error page ... response has already been committed', so the user gets a blank page instead of the errors/notFound page. HTML actions should redirect(controller: 'errors', action: 'notFound'/'forbidden'). Cross-tenant URLs reach these branches because RLS hides the row.

**Evidence (PVS-107022):** PVS-107022: 75freshsiab-bqa 2026-11-11 08:00:51 UTC exec-71 for /template/index configId=25436 (tenant 4) opened from BQA_Automation; TemplateController.groovy:68/81 render(status: NOT_FOUND); grails-controllers 7.2.3 ResponseRenderer.handleStatusArgument.

---

## ICR column always '-' although the source has data -> compare the key across executions and with mart package last_ddl_time   <!-- learned:icr-null-field-check-mart-package-ddl-time-and-per-exec-hist -->
_Learned from PVS-106936 · 2026-11-16 · confidence 0.80 · route A_

**Applies when:** A ticket says an ICR/case series column is empty while PVCM or the case form shows a value, especially vet multi-select fields (Breed, Cross Breed).

ICR case_data_json values are copied one-to-one from the PVR template's gtt_cll_report_data TEXT_n columns at run time. When a field is null, group single_case_alert by exec_config_id for the key (count of non-null values) and compare run times with all_objects.last_ddl_time of PVR_DB_APP PKG_CREATE_REPORT_SQL / PKG_PVS_CASE_DRILL_DOWN. A switch from null to filled with no PVS deploy means a mart-side fix, and old executions stay null. SOURCE_COLUMN_MASTER shows the field's source table; an _FU child table with CONCATENATED_FIELD null multiplies ICR rows per case. Mart C_* tables are VPD-hidden, but all_tab_col_statistics gives null counts.

**Evidence (PVS-106936):** PVS-106936: pvsng-ah-bqa template 127121, execs 61/104 null and exec 113 filled after the 16-Nov 06:28-06:35 UTC package recompile; exec 113 39 rows for 35 cases; SOURCE_COLUMN_MASTER CPI_PATIENT_BREED_ID -> C_PATIENT_BREED_FU, CONCATENATED_FIELD null.

---

## ICR Initial/F/u always 'f/u' -> 7.6 template date text formats differ from the legacy parse formats   <!-- learned:icr-initial-fu-all-fu-template-date-format-mismatch -->
_Learned from PVS-106935 · 2026-11-16 · confidence 0.85 · route A_

**Applies when:** A ticket says the ICR Initial/F/u column (or any value derived from a mart date at alert run) is the same for every case. Compare the stored case_data_json date strings with the format the computing code expects.

Initial/F/u is computed once at alert run (SingleCaseAlertService.checkIfInitialOrFu) and stored in case_data_json.initialFu. In 7.6 template mode, masterInitReptDate arrives as 'dd-MMM-yyyy' and cifInitialDateLocked as a timestamp, but the legacy code parsed them as 'yyyy-MM-dd' and 'dd-MMM-yyyy'. DateUtil.parseDate swallows ParseException, so both dates are null and every case is 'f/u', with no error in the logs.

**Evidence (PVS-106935):** PVS-106935: pvsng-ah-bqa exec 61 (cumulative), 1196 rows f/u and 0 Initial; masterInitReptDate '03-NOV-2026', cifInitialDateLocked '2026-11-03 08:45:30.0'; SingleCaseAlertService.groovy:733-734.

---

## Alert runs despite a red System Health row -> tenant row has alert_type NULL / gate is tenant-blind   <!-- learned:tenant-health-row-not-gating-alerts-null-alert-type -->
_Learned from PVS-107134 · 2026-11-16 · confidence 0.80 · route A_

**Applies when:** A ticket says an alert executed even though the System Health widget showed an error, or one tenant's health error blocks or misses another tenant's alerts.

Alert execution is held only by AlertService.isPreCheckVerified, which considers system_pre_config rows with optional=false and alert_type in (<alert type>, 'ALL'). A health row written with alert_type NULL is shown in the widget but never holds an alert; on 7.6 the per-tenant USER_PROFILE and ICR_TEMPLATE rows were written that way. Per-tenant rows share a name across tenants, so the gate must read them via SystemPreConfig.visibleTo(tenant), never findByName.

**Evidence (PVS-107134):** PVS-107134: pvs-ah-bqa system_pre_config USER_PROFILE/ICR_TEMPLATE rows alert_type NULL; PreCheckService.saveUserProfilePrecheck cfg.alertType = null; tenant-2 alert 77 executed 12-Nov 11:29 UTC

---

## AH/Vet value mismatch in a PVR query PVS uses -> the profile names a human-health PVR OOB query   <!-- learned:ah-profile-reuses-human-health-pvr-oob-queries -->
_Learned from PVS-106954 · 2026-11-16 · confidence 0.85 · route A_

**Applies when:** A ticket says a PVR query or template used by PVS (Non-Valid query, CLL template) shows values that do not exist in PVCM on an Animal Health / Vet environment.

PVS 7.6 user profiles reference PVR objects only by name (Non-Valid queries, CLL templates). The PVS AH installer config (installer-artifacts/APP_CONFIG_PVS_AH.xlsx.txt usergroup.profiles) maps the Vet profile to the same OOB PVR queries as Drug (PVS-Qual/Quan-Exclude-Non-Valid-Query). Those are PVR OOB rows (SUPER_QUERY IS_OOB=1, tenant 9999999) whose values come from the human-health code lists ('Non-Valid' Case Category), so on AH their criteria never match. Read the query JSON from PVR_WEB_APP.SUPER_QUERY and the field's lookup from SOURCE_COLUMN_MASTER (LM_TABLE_NAME_ATM_ID). The content is PVR-owned; PVS changes only the name mapping.

**Evidence (PVS-106954):** PVS-106954: ah-bqa SUPER_QUERY 135956/135980 rule 'Deleted OR Non-Valid'; classificationsClassificationId -> VW_CASE_CATEGORY (code list 274); user_profile Vet rows on tenants 2/4/5/6/8/9999999 all name these queries; PVS-97534 FR 'Non Valid Queries shall be configured in PVR'.

---

## GSP dashboard widget controls dead after Refresh -> gridstack removeWidget($jq) no-op leaves a duplicate widget   <!-- learned:gsp-dashboard-gridstack-removewidget-jquery-noop-duplicate-i -->
_Learned from PVS-107133 · 2026-11-16 · confidence 0.88 · route A_

**Applies when:** A GSP dashboard widget control (accordion, toggle, button) stops responding only after the widget's Refresh, and works again after a browser reload.

The GSP dashboard uses gridstack 7+ (vendorUi/gridstack/gridstack-all.js from com.rxlogix:ui). Its removeWidget/getElements accept only DOM elements or selector strings; a jQuery object is silently ignored. Code that re-renders a widget with removeWidget($(...)) + addWidget leaves two widgets with identical inner ids, and Bootstrap collapse/selectors act on the stale first copy, so controls in the visible widget look dead until a page reload.

**Evidence (PVS-107133):** PVS-107133: dashboardWidget.js refreshWidget removeWidget($('#'+widgetId)); closeWidget fixed for the same thing in 610ff50585; headless replay with ui-7.6.0-M1 gridstack-all.js showed 2 widgets / 2 #id0 before the fix, 1 after.

---

## Angular screens still work after GSP logout -> MT SAML logout filter bypasses LogoutController JWT revocation   <!-- learned:mt-saml-logout-bypasses-logoutcontroller-jwt-revocation -->
_Learned from PVS-106749 · 2026-11-17 · confidence 0.80 · route A_

**Applies when:** A ticket says Angular (pvsng-) screens stay usable or keep saving after logging out from a GSP screen, or that some logout-time cleanup did not happen on a multi-tenant/SAML environment. Grep the app log for 'Access token for user .* invalidated' (absent = no revocation) and 'User authenticated as' after the logout time.

pvs-ng authenticates every API call with a Bearer JWT (240h TTL) keyed '<username>_<sessionId>' in Hazelcast; ending the HTTP session does not affect it. Only an explicit JwtService.invalidateCurrentToken blacklists it. On MT/SAML the GSP logout URL is /logout/saml2 (TenantIdentityConfig.currentLogoutUri), which relyingPartyLogoutFilter handles with the samlLogoutHandlers list, so logic placed in LogoutController.index never runs. Logout side effects must live in a LogoutHandler (CustomSessionLogoutHandler).

**Evidence (PVS-106749):** PVS-106749: 75freshsiab-bqa 2026-11-04, activities 2658202 written 12:34:13 UTC after logout; APP_CONFIG saml.logout.uri=logout/saml2; 0 invalidation log lines 03-05 Nov; LogoutController.groovy:44-47 vs resources.groovy:595-597.

---

## Aggregate disposition change 'Error occurred' only on hierarchy alerts -> Postgres NUMERIC id read as BigDecimal into a Long-typed closure   <!-- learned:pg-numeric-id-bigdecimal-breaks-long-typed-closure -->
_Learned from PVS-107340 · 2026-11-17 · confidence 0.88 · route A_

**Applies when:** A failure on aggregate actions limited to hierarchy/master-template alerts, or any 'No signature of method ... closure ... doCall() is applicable for argument types: (BigDecimal)' in the app log.

On Postgres, PVS id columns are NUMERIC, so groovy.sql rows return BigDecimal. Code that adds row.X ids to a List<Long> without 'as Long' and then iterates with a typed closure ({ Long id -> }) throws MissingMethodException doCall(BigDecimal) at runtime. Hierarchy (PAHA) aggregate disposition changes run the grouped roll-up (fetchAllGroupedInfoConfigsId -> updateDispCountOfGroupedAlertInfos) after the disposition is saved, so the user sees a failure toast although agg_alert was updated and a retry returns 409.

**Evidence (PVS-107340):** PVS-107340: perf-nonsiab-dev 2026-11-17 11:16:30 UTC alert 286853753, AggregateCaseAlertService.groovy:8629 (typed closure from 052a649df5c) vs 8617 raw row.ALERT_GROUP_INFO_ID; group_alert_exec_config.alert_group_info_id numeric.

---

## Master/child alert runs hours late -> another master's child persistence holds the single master gate   <!-- learned:master-alert-late-blocked-by-other-master-child-persist -->
_Learned from PVS-107065 · 2026-11-18 · confidence 0.85 · route A_

**Applies when:** A master/child (template) aggregate alert ran late although its ex_rconfig.next_run_date is correct; compare master_executed_configuration.date_created across masters for a gap, then grep 'persistChildAlert end' / 'saveMasterDone success' for a child persistence spanning it.

MasterAlertExecutorJob starts a master alert only when masterChildQueueSize < 1 and runningChildQueueSize < 1, so any master's long child persistence (about 1 h for ~12k PECs, mostly ActivityService.batchPersistMapping) blocks every other master of every tenant, with no log unless show.alert.execution.queue.size is set. Non-master alerts keep running. When it clears, overdue masters start one per 16 s cron tick, newest nextRunDate first (getNextConfigurationToExecute uses .last()).

**Evidence (PVS-107065):** PVS-107065: 75freshsiab-bqa 2026-11-11, no master started 11:26:48-14:10:16 UTC; ITF1 child 25669 persistChildAlert durationMs 3808864 ended 14:10:14.765; SMQ FE exec 25782 (due 12:12) started 14:11:16, after four masters due 12:26.

---

## Flowable act_*/flw_* tables missing in one PVS schema -> Flowable existence check sees another schema on the same database   <!-- learned:flowable-tables-missing-shared-pg-database-null-schema -->
_Learned from PVS-106719 · 2026-11-18 · confidence 0.70 · route B_

**Applies when:** A schema comparison or a startup/onboarding error shows act_*/flw_* tables missing in one PVS schema, especially on envs that share an RDS database

PVS 7.6 creates Flowable tables through Flowable's own databaseSchemaUpdate='true', not Liquibase. With databaseSchema unset, Flowable's isTablePresent passes schema=null to JDBC getTables, and pgjdbc then matches every schema in the database, so when several PVS envs share one Postgres database (e.g. devint and pvs_web_app on pvs-siab-dev-eng) only the first env gets the tables. Schema comparisons that filter information_schema by table_schema show them as missing.

**Evidence (PVS-106719):** PVS-106719: flowable-engine-common 7.2.0 AbstractSqlScriptBasedDbSchemaManager.isTablePresent; pgjdbc 42.7.14 PgDatabaseMetaData.getTables adds the nspname filter only when the schema is non-null; resources.groovy:697-705; HSQLDB two-schema replay in SchemaScopedProcessEngineConfigurationSpec

---

## EVDAS alert has data for a product with no upload listed -> mart kept eRMR loads older than the app DB   <!-- learned:evdas-upload-list-is-app-db-only-mart-keeps-older-loads -->
_Learned from PVS-105507 · 2026-11-18 · confidence 0.82 · route A_

**Applies when:** A ticket says an EVDAS alert shows data for a substance with no (or only failed) uploads in /evdasData/index.

EVDAS PECs come from eRMR data in the eudra mart (PVD_EVD_STAGE/MART). The EVDAS Data File List shows only Postgres evdas_file_process_log. When an env's app DB is rebuilt or migrated (7.6 Postgres) while the EVDAS DB is kept, earlier successful loads exist only in PVD_EVD_STAGE.EVDAS_FILE_LOG, so the list looks empty or failed while alerts have data. Match evdas_file_process_log.saved_name with the EVDAS_FILE_LOG file names (UUIDs) and compare with databasechangelog min(dateexecuted).

**Evidence (PVS-105507):** PVS-105507: custom-formal databasechangelog starts 2026-09-02, PVS log starts 2026-09-03; stage ids 2-121 (20-Dec-2025 to 16-Jul-2026) unmatched; alert 1197 292 PECs = stage id 2 row_count 292.

---

## Logout in one PVS UI not ending the other -> keep-alive pollers ignore 401 / get IdP redirects   <!-- learned:cross-app-logout-needs-401-aware-keepalive -->
_Learned from PVS-106749 · 2026-11-18 · confidence 0.75 · route A_

**Applies when:** A ticket says logging out (or session end) on GSP screens does not end the Angular screens, or the other way round, especially on MT/SAML environments.

GSP (pvs-<env>) and pvs-ng (pvsng-<env>) are different origins, so localStorage logout flags never cross. Each UI learns of a logout made in the other only through its keep-alive. Grails returns 401 for an unauthenticated XHR only when X-Requested-With is present (302 -> /login/authAjax); otherwise it 302s to the SAML IdP, which fails cross-origin as status 0. A poller without a 401 handler (GSP customise-jquery-idleTimeout.js) or without the header (pvs-ng keep-alive-sync) never logs out, or only after retries. Also check that the fix is in the deployed build (git.properties) before trusting a retest.

**Evidence (PVS-106749):** PVS-106749: curl on 75freshsiab-bqa 18-Nov: /keep-alive with XHR header -> 302 /login/authAjax -> 401 with CORS for the pvsng origin; without it -> 302 saml2/authenticate; customise-jquery-idleTimeout.js keepSession had no error callback; #21563 not in deployed cd620bcf28.

---

## Signal Safety Observations values flip on sort -> current+archived PEC links deduped after ORDER BY   <!-- learned:signal-safety-observations-current-and-archived-pec-sort-ded -->
_Learned from PVS-107317 · 2026-11-18 · confidence 0.88 · route A_

**Applies when:** A signal page grid (Safety Observations aggregate/EVDAS) shows different values for the same PEC depending on sort or page, typically after the alert was re-run.

After an aggregate re-run, a PEC linked to a signal is linked twice: the new AGG_ALERT row via VALIDATED_AGG_ALERTS and the archived row via VALIDATED_ARCHIVED_ACA (same product/pt/soc/config). ValidatedSignalService.getAggEvdasCombinedAndPrevAggAlertListsMap unions both, applies the user's ORDER BY/LIMIT, and then dedups first-wins in Groovy, so the sort column decides which run's counts or stats are shown. Deduplicate in SQL (rank current over archived, then latest exec) before ORDER BY/LIMIT.

**Evidence (PVS-107317):** PVS-107317: pvs-ah-bqa signal 72002, agg_alert 776 (9/9) and archived_agg_alert 719 (0/9); log 2026-11-17 05:15-05:28 UTC ASC/DESC newCount1; env SQL replay before and after.

---

## Aggregate grid '0 of 0 (filtered from N)' with no filter -> previous exec's PECs stranded in archived_agg_alert by a failed re-run restore   <!-- learned:agg-grid-empty-pecs-stranded-in-archive-after-failed-rerun -->
_Learned from PVS-106773 · 2026-11-18 · confidence 0.90 · route A_

**Applies when:** Any aggregate/ICR alert grid shows 0 rows 'filtered from N' with no filter, and agg_alert has 0 rows while archived_agg_alert has N for the latest exec; grep the app log for 'Data cleanup failed for failed execution'.

recordsTotal comes from ex_rconfig.disp_counts, the list from agg_alert. A re-run archives the previous latest execution before running. If it fails, dataCleanUpForFailedExecution must move the rows back, but on Postgres its DO block used INSERT ... ON CONFLICT (reference_id) on attachment_link, which has no unique constraint, so the restore always rolled back. The previous exec stays is_latest with 0 agg_alert rows. This is independent of datasource or upgrade. The PVS-106558 code fix (PR #21254) was closed unmerged, so check the deployed build before assuming it shipped.

**Evidence (PVS-106773):** PVS-106773: custom-formal exec 926 (config 821) 0 agg_alert / 1850 archived; restore failures 2026-10-08 09:11:26 (17050) and 2026-10-10 12:49:23 (17891); attachment_link PK(id) only; SignalQueryHelper.groovy:8520-8529 at f9d88fcecb.

---

## Open disposition unchecked after refresh -> in-place grid action changed dispositions without resyncing sessionStorage filter selection   <!-- learned:pvs-ng-disposition-filter-unchecked-after-refresh-session-no -->
_Learned from PVS-107363 · 2026-11-19 · confidence 0.78 · route A_

**Applies when:** A ticket says a disposition becomes unchecked in ☰ -> Disposition only after a refresh following some grid action (undo, alert-level disposition, bulk); check the action's REST response for 'filters' and whether its pvs-ng handler emits dispositionFilterOptions$.

pvs-ng alert grids rebuild the ☰ Disposition filter after a refresh from sessionStorage (sca_/agg_ disposition_filters_value): on first load only saved values are ticked, whatever the disposition's closed flag. The selection is saved only inside AlertDetailsToolsComponent.onDispositionFilterOptions, which runs when dispositionFilterOptions$ emits (list response or a change response carrying 'filters'). Any in-place action whose response lacks 'filters' (ICR undo before PVS-107363, aggregate undo) leaves a stale saved selection, so a disposition that was emptied and then repopulated comes back unticked and its rows are hidden.

**Evidence (PVS-107363):** PVS-107363: 75freshsiab-bqa exec 33085 alert 277213, 17-Nov 18:49:51-18:50:03 UTC RR->Correction->RR->Undo; SingleCaseAlertRestController.revertDisposition had no filters; alert-details.component.ts:550 handler; alert-details-tools.component.ts onDispositionFilterOptions first-load branch.

---

## Datasheet(s) Selection slow -> P_PVS_DS_DROP_DOWN dynamic SQL picks a Cartesian plan   <!-- learned:datasheet-dropdown-slow-p-pvs-ds-drop-down-plan -->
_Learned from PVS-107361 · 2026-11-19 · confidence 0.80 · route A_

**Applies when:** A ticket says datasheets (or a similar PVS DB drop-down fed by a p_pvs_* procedure) load slowly or only sometimes load slowly

The alert-config Datasheet(s) Selection makes one POST dataSheet/dataSheets; DataSheetService logs 'calling P_PVS_DS_DROP_DOWN' and then waits on the PVS DB procedure's dynamic cursor. The same SQL text gets several child cursors with different plans; one joins all datasheet rows to the display view before narrowing to the selected ingredient (4k+ skip-scan probes into VW_PROD_INGRED_LINK, about 75 s), others run in under 1 s. Find it with v$sql where sql_text like '%VDSN.SHEET_NAME%' (elapsed, buffer_gets and plan_hash per child). The fix is DB-side in pvs_app_db, not in the app.

**Evidence (PVS-107361):** PVS-107361: 75freshsiab-bqa 17-Nov 18:32:15 exec-1 ~88 s; v$sql 0d7ykpyywqxwh child 0 plan 2513138789 75.6 s / 1,091,346 gets vs plan 2420608275 0.4 s

---

## Product hierarchy shows 'Product Generic Name' -> caller uses getHiearchyValues (JSON_COLUMN_TEXT) or the row stored it   <!-- learned:hierarchy-label-vs-json-column-text-stored-as-key -->
_Learned from PVS-107358 · 2026-11-19 · confidence 0.85 · route A_

**Applies when:** A ticket says a product hierarchy level shows an internal name (e.g. 'Product Generic Name') instead of the dictionary label on any screen or grid

On 7.6 ViewHelper.getHiearchyValues returns PVR_SEARCH_DICT.JSON_COLUMN_TEXT; only getHierarchyLabels/getMessage(view.code) give the FIELD_LABEL the dictionary modal shows. Product assignment stores the hierarchy LABEL string as a matching key in product_view_assignment.hierarchy, so a screen that posts the fieldName breaks lookups, and rows stored under an old name keep showing it and stop matching new saves. Decide per symptom: is the screen rendering a fieldName list (code), or showing a stored string (data correction)?

**Evidence (PVS-107358):** PVS-107358: custom-formal dictionary202 FIELD_LABEL 'Product Name' vs JSON_COLUMN_TEXT 'Product Generic Name'; _populateUnassignedProductsModal.gsp:16; product_view_assignment 19 rows 'Product Generic Name' from Aug-Sep 2026

---

## Signal Spotfire/report case series empty for tenants -> ReportTemplate.findByName hits RLS-hidden joined-subclass row   <!-- learned:reporttemplate-findbyname-rls-joined-subclass-empty-template -->
_Learned from PVS-107416 · 2026-11-19 · confidence 0.82 · route A_

**Applies when:** A 7.6 multi-tenant ticket says a signal or case-series derived file/report has no data for tenant users while the alert-level equivalent works; grep the app log for 'Sql received after pkg_create_report_sql.p_main() is : SELECT  from' or 'Data is fetched from mart : 0'.

ReportTemplate is tablePerHierarchy false: rpt_templt (no tenant policy) is left-joined to cll_templt and the other subclass tables (strict f_tenant_security). A lookup through the base class (ReportTemplate.findByName/get) returns any tenant's rpt_templt row; when its subclass row is RLS-hidden, Hibernate builds a bare ReportTemplate whose getAllSelectedFieldsInfo() is [], so PVR/mart SQL is 'SELECT  from' and the case series is empty with no app-log error (the exception goes to printStackTrace). Query the subclass (CaseLineListingTemplate.findBy...) so RLS returns the tenant's own row, and handle tenants that lack the system template.

**Evidence (PVS-107416):** PVS-107416: 75freshsiab-bqa 18-Nov 10:07 UTC, Signal_memo_18_36629_7661595 (tenant 3) 'SELECT  from' and 0 cases; as tenants 2 and 3 'rpt_templt left join cll_templt where name=Case_num limit 1' -> [7498, NULL]; tenants 3/4 have no Case_num/Spotfire_Only cll_templt row; SqlGenerationService.groovy:3067-3073 at b36bbc2119.

---

## Dashboard widget 'Assigned To Me' not restored after refresh -> sessionStorage 'null' kept by design (PVS-72948)   <!-- learned:dashboard-widget-filter-sessionstorage-persists-across-refre -->
_Learned from PVS-107445 · 2026-11-19 · confidence 0.85 · route A_

**Applies when:** A ticket says a dashboard widget's default Select Users / Assigned To Me filter does not come back after a refresh or navigation

GSP dashboard widget user filters (alertDashboard, signalDashboard, configDashboard) live in sessionStorage. A cleared chip is stored as the string 'null' and treated as an explicit 'no filter'. The 'AssignToMe_<id>' default is seeded only when the key is missing, which happens only after login/logout. A refresh therefore keeps the cleared state, which PVS-72948 specified ('persist throughout the session'). Before treating it as a bug, check whether the ticket contradicts PVS-72948.

**Evidence (PVS-107445):** PVS-107445: dashboard.min.js:315-317, 437-441, 1202-1208; dashboardWidget.js:530-533; PVS-72948 description and its refresh/logout verification comment

---

## 'Dynamic Key' in PVS Configuration Snapshot export -> internal compare key, not a UI field   <!-- learned:config-snapshot-dynamic-key-is-compare-key-not-ui -->
_Learned from PVS-105926 · 2026-11-19 · confidence 0.80 · route B_

**Applies when:** A ticket compares PV Admin Import/Export snapshot columns (especially Dynamic Key) with what a PVS module screen shows.

The Dynamic Key column in the PV Admin 'PVS Configuration Snapshot' export is the configuration-compare primary key from APP_CONFIG (Configuration Compare- Primary Key). ConfigManagementService builds it by joining fields, and for Important Events it is SHA-256 hashed. No module screen renders it, so asking to show it in the app is an enhancement, not a bug.

**Evidence (PVS-105926):** PVS-105926: ConfigManagementService.groovy:192, 1570-1576, 2463-2469; APP_CONFIG_PVS.csv:674-691; no view references Dynamic_Key; PVS-93740 closed 7.1 export-only.

---

## Product Dictionary blank children/parents for products missing an optional level -> PVR LINK_VIEW inner joins   <!-- learned:product-dictionary-level-gap-from-inner-joined-link-views -->
_Learned from PVS-105761 · 2026-11-19 · confidence 0.80 · route A_

**Applies when:** A Product Dictionary ticket says selecting at one level leaves the next levels or the parent levels empty for some products only, with no server error

pv-dictionary walks the product hierarchy only through adjacent LINK_VIEW_n_n+1 views (ProductDictionaryService getChildProducts/getParentProducts). If a PVR_DB_APP DISP_VIEW/LINK_VIEW for an intermediate level (e.g. 202 Product-Dosage Form via vw_prod_form_link) inner-joins optional data, products without that data break the walk in both directions with no error. Read the view text from all_views; the views are VPD-filtered, so row counts are 0 without PKG_MART_SET_CONTEXT.

**Evidence (PVS-105761):** PVS-105761: 75freshsiab-bqa all_views text for DISP_VIEW_202, LINK_VIEW_201_202, LINK_VIEW_202_203 (all on vw_prod_form_link); product set 1207 has no dosage form; no LINK_VIEW_201_203

---

## Score fields missing in Field Selection though PV Admin 'Enable EBGM' is true -> Safety flag comes from PVA-DB PQR_Ebgm HIDE, views from a Redis-cached evaluation   <!-- learned:safety-score-flags-derived-from-pva-db-pqr-rows -->
_Learned from PVS-105750 · 2026-11-19 · confidence 0.60 · route A_

**Applies when:** A ticket says EBGM/PRR/ROR/IC fields are missing from (or still in) aggregate Field Selection while PV Admin shows them enabled (or disabled)

On 7.6 the per-tenant statistics.enable.ebgm/prr/ror/ic flags are overwritten by RefreshConfigurationService.applyScoreFlags from VW_ADMIN_APP_CONFIG PVA-DB rows PQR_Ebgm/PQR_PRR/PQR_IC (HIDE=='0'). The PVS 'Enable EBGM' boolean row is not the deciding value. Whether a view includes each score field is evaluated once and cached per tenant in Redis (EVAL_CACHE_MAP via ViewInstanceService.isFieldEnabledBasedOnFlag). Before 0e287f3a00 a restart did not clear that cache, so views could miss or keep score fields. Check the PQR_* rows in Oracle pva and the view_instance column_seq before suspecting the Field Selection UI.

**Evidence (PVS-105750):** PVS-105750: 75freshsiab-bqa tenant 3 view 51749; RefreshConfigurationService.groovy:938-959; ViewInstanceService.groovy:4604-4610; restart 2026-10-11 17:07 UTC, view rebuild 2026-10-12 07:28 UTC

---

## Renamed alert still shows old name on analysis file/notification -> name fixed when files were requested   <!-- learned:spotfire-file-and-notification-name-fixed-at-request-time -->
_Learned from PVS-104738 · 2026-11-19 · confidence 0.88 · route A_

**Applies when:** A ticket says the alert's new name is missing from analysis files or notifications after a rename.

Spotfire analysis file names and SpotfireNotificationQuery.configurationName are built from executedConfiguration.name when the files are requested (SpotfireService.createNotifications / getFileNameWithoutRegex). A rename after that point does not change them, so the in-flight run completes under the old name, while PVR 'Report Generated' notifications read the current name. Compare audit_log rename time with spotfire_notification_query.created for the ex id, and check the first run created after the rename.

**Evidence (PVS-104738):** PVS-104738: custom-formal config 4978 renamed at 16:59:47 UTC; ex 5663 files requested at 16:59:17 with the old name; ex 5766 at 17:56 used the new name.

---

## DMV values/validation differ from PV Admin -> code still reads obsolete PVS_BATCH_SIGNAL_CONSTANTS(_DSP)   <!-- learned:dmv-values-from-obsolete-pvs-batch-signal-constants -->
_Learned from PVS-104649 · 2026-11-19 · confidence 0.86 · route A_

**Applies when:** A ticket says DMV dropdown values, paste validation or stratification for a data mining variable do not follow the PV Admin configuration

On 7.6, Data Mining Variable definitions are owned by PV Admin as JSON VW_ADMIN_APP_CONFIG rows BS_<keyId> under PVA-DB/FAERS-DB (DECODE_TABLE/DECODE_COLUMN, stratification flags). PVS_BATCH_SIGNAL_CONSTANTS and its _DSP view still exist on envs with older, different decode tables (Batch -> VW_PVS_BS_FILL_BATCH_NAME vs PV Admin PVS_BATCH_LOT_MAP). Any PVS code that still reads the old tables shows or validates DMV values that differ from PV Admin. CacheService moved in 12aa71ae33; grep pvs_batch_signal_constants for the rest (SignalQueryHelper stratification SQL).

**Evidence (PVS-104649):** PVS-104649: custom-formal BS_8 Batch -> PVS_BATCH_LOT_MAP.BATCH_LOT_NUM; PVS_BATCH_SIGNAL_CONSTANTS key 8 -> VW_PVS_BS_FILL_BATCH_NAME whose values match the reported screenshot; ImportService.getDmvValidValues read pvs_batch_signal_constants_dsp

---

## ICR row not 'Last Modified' after an inline action -> the write never touches single_case_alert   <!-- learned:icr-last-modified-needs-explicit-lastupdated-stamp -->
_Learned from PVS-104017 · 2026-11-19 · confidence 0.78 · route A_

**Applies when:** A ticket says an ICR/EDA action does not count as Last Modified, or a row does not sort to the top after an edit, while the same action on aggregate does

ICR/EDA grids order by single_case_alert.last_updated (GORM autoTimestamp). Many ICR inline actions write elsewhere: comments go to the mart (GlobalCaseCommentMapping), attachments to attachment_link, action updates to actions, and Assigned To uses an HQL bulk update that bypasses autoTimestamp. So the row's last_updated never moves. Aggregate gets it for free because its paths dirty the agg_alert entity (addToAlertCommentHistory, assignGroupOrAssignTo + save). Fix by explicitly stamping lastUpdated (AlertService.markSingleAlertsModified / lastUpdated in the HQL).

**Evidence (PVS-104017):** PVS-104017: custom-formal case_history ASSIGNED_TO 69297 2026-11-11 vs sca lu 2026-10-07; attachment on 97865 after lu; aggregate alert_comment 7563 -> agg_alert lu +35 ms; AlertService.bulkUpdateAssignedTo HQL

---

## Aggregate Quick Disposition unchecked for a displayed PEC -> first-load tick rule ignores show.all.dispositions   <!-- learned:pvs-ng-disposition-panel-first-load-ignores-show-all-disposi -->
_Learned from PVS-103682 · 2026-11-19 · confidence 0.60 · route A_

**Applies when:** A ticket says an aggregate disposition checkbox (or Select All) is unchecked while PECs in that disposition are shown, especially for review-completed dispositions such as Threshold Not Met, and 'it works in 7.1.x'.

pvs-ng ticks the ☰ Disposition panel in AlertDetailsToolsComponent.onDispositionFilterOptions with three branches (advanced filter / previous form value / first load). The backend's default filter (isFilterRequest=false) is SuggestionService.getFiltersFromParamsList: all dispositions when show.all.dispositions && isAggregate, else open-not-reviewed. Any branch that ticks only !closed && !isClosed (isClosed = reviewCompleted) disagrees with the grid when Show All Dispositions is on. Release 7.6 (c07f2396) lost the showAllDispositions check in the first-load branch. Compare the three branches against the backend default before changing either side.

**Evidence (PVS-103682):** PVS-103682: pvs-ng 7d6e17a5 (release_7.1.3) vs c07f2396 first-load branch; SuggestionService.groovy:487-488; fdr-custom show.all.dispositions=true.

---

## Export shows 'null' or duplicate score under EB05 / PRR LCI -> export transform still stacks the 7.1 combined field   <!-- learned:export-transforms-still-stack-split-score-columns -->
_Learned from PVS-103573 · 2026-11-19 · confidence 0.82 · route A_

**Applies when:** A ticket says an exported (PDF/Word) aggregate or adhoc report shows 'null' under a score or a repeated score value, while the grid looks correct.

7.6 split the stacked score fields (EB05/EB95, PRR LCI/UCI, ROR LCI/UCI) into separate mart columns, with ebStacked as the explicit combined field. Export transforms (AggregateOnDemandAlertExportService, AggregateCaseAlertController export) still write primary + newline + secondary into the primary cell, and the 7.6 DTOs fill only visible columns. So a hidden secondary prints 'null', and a visible one prints twice. The fix belongs in the export transform, not the grid or the field list.

**Evidence (PVS-103573):** PVS-103573: AggregateOnDemandAlertExportService.groovy:156 (pre-fix), AggregateOnDemandAlert.toDtoWithVisibleColumns:1130-1131, defaultAggregateField_SAFETY.sql:18-20; the same pattern remains at AggregateCaseAlertController.groovy:2327.

---

## View page shows an option the edit page disables for that data source -> JS only disables the checkbox; server saves the posted values   <!-- learned:aggregate-option-disabled-in-js-still-posted-and-saved -->
_Learned from PVS-106684 · 2026-11-19 · confidence 0.82 · route A_

**Applies when:** A ticket says View Alert shows a field/option that is disabled or hidden on Edit for the alert's data source; check rconfig for the stored value and audit_child_log for when it was saved together with selectedDatasource.

On the GSP aggregate create/edit pages, per-data-source option gating (e.g. Foreground Query only when the source includes pva) is done in JS by disabling/unchecking the hamburger checkbox and hiding the section; the select, hidden name/id and fev[] inputs keep their values and are still posted. AlertController.assignParameterValuesToAlertQuery is the server-side binding point and must enforce the same source rule, otherwise the value is persisted, shown on View Alert and applied at execution.

**Evidence (PVS-106684):** PVS-106684: 75freshsiab-bqa rconfig 11176 faers alert_fg_query_id=58881306 saved at INSERT audit 1721950; alert_query_utils.js:92-105; AlertController.groovy:427-429 gated only on dataMiningVariable.

---

## Audit entry with empty Log history -> save did not change the value (children skipped when old == new)   <!-- learned:empty-audit-log-history-means-unchanged-save -->
_Learned from PVS-106661 · 2026-11-19 · confidence 0.82 · route A_

**Applies when:** A ticket says an audit log entry shows no Field Name/Old/New rows, especially for entries repeated by automation users on the same entity.

SignalAuditLogService.createAuditLog always saves the parent AuditTrail but writes an AuditTrailChild only when oldValue != newValue. Manual audit callers (e.g. review-screen Share With) call it on every save, so a save that changes nothing gives a 'Record Updated' entry with an empty Log history. Before treating it as lost audit data, compare the child rows just before and after the empty entry for the same entity_value: if the earlier new value equals the later old value, nothing changed.

**Evidence (PVS-106661):** PVS-106661: custom-formal 'Adhoc-VigiBase21st' entries 4980324-5268112 empty between 4980314 (new '[Vishal Saini, Pvs Auto106, All Users]') and 5527610 (old identical); SignalAuditLogService.groovy:597-602.

---

## Emails from the wrong sender -> env APP_CONFIG grails.mail.username plus a token owned by that account   <!-- learned:graph-mail-sender-is-configured-username-token-owner -->
_Learned from PVS-106648 · 2026-11-19 · confidence 0.88 · route A_

**Applies when:** A ticket says emails or Control Panel Test Email come from an unexpected sender or another environment's mailbox

With Graph delegated mail (grails.mail.oAuth.graph.enabled=true, daemon=false), PVS sends as the owner of the mail_oauth_token for the sending tenant (Org = 9999999). The mail-oauth plugin rejects a token whose account differs from grails.mail.username ('Generated token is not for account X rather but for Y'). So the sender is decided by grails.mail.username/default.from in PVR_DB_APP.VW_ADMIN_APP_CONFIG (PVS/PVR/PV-ADMIN rows), not by code. Check those rows and mail_oauth_token.tenant_id before looking at code. Tenants with their own grails.mail.enabled need their own token row.

**Evidence (PVS-106648):** PVS-106648: ah-bqa VW_ADMIN_APP_CONFIG grails.mail.username=pvsuite71customformal@rxlogix.com (modified_by 5360); mail_oauth_token only tenant 9999999; 2026-11-03 05:39:38 callback validation error; Org test mail at 05:40:22 UTC

---

## Alert 'Failed due to application restart.' with no notification -> restart cleanup skips the failure handler   <!-- learned:restart-cleanup-failed-execution-no-notification -->
_Learned from PVS-106598 · 2026-11-19 · confidence 0.85 · route A_

**Applies when:** A ticket says something that happens on alert failure (notification, email, audit, cleanup) is missing only when the failure was caused by a restart; ex_status.stack_trace is 'Failed due to application restart.'

Executions killed by a restart are failed by AlertService.executeIncompleteJobs (and executeMasterIncompleteJobs) at startup, not by the execution services' handleFailedExecution. Before PVS-106598 that cleanup only set ERROR and freed the config, so the inbox notification, email and execution audit sent on normal failures were all missing. Any side effect expected on alert failure must also be added to the restart cleanup.

**Evidence (PVS-106598):** PVS-106598: 75freshsiab-bqa 2026-11-02 09:29:13 UTC 'ExecutionStatus killed during restart cleanup' exec 15216; inbox_log 0 rows for 15216/15566-15568; ReportExecutorService.handleFailedExecution:1676-1679 vs AlertService.executeIncompleteJobs.

---

## pvs-ng grid custom-component column shows wrong/empty data -> component lacks the 'fieldKey' property the grid duck-types on   <!-- learned:pvs-ng-dynamic-cell-fieldkey-ducktyping -->
_Learned from PVS-106090 · 2026-11-19 · confidence 0.88 · route A_

**Applies when:** A pvs-ng alert grid column rendered by a customComponent shows '-' or another column's values while the export (or the backend payload) has the right data for that column.

AlertDetailsComponent creates customComponent cells dynamically and passes the column's data key only when the instance has a property literally named 'fieldKey' (hasFieldKey / applyFieldKey). A cell component that names its key differently (e.g. dataKey) silently keeps its default field, so two columns sharing one component show the same data, or '-'. There is no compile or runtime error.

**Evidence (PVS-106090):** PVS-106090: SignalCellComponent.dataKey vs alert-details.component.ts:89-91/891-894; exec 7166 cases 20260500152/20261000005 had allSignalsByCaseNumber but empty signalsAndTopics.

---

## Tenant toggle of an ORG/OOB config doesn't update Last Modified By -> overlay write; tenant state lives in CONFIG_TENANT_STATE (PVS-106965)   <!-- learned:inherited-config-toggle-modifier-in-config-tenant-state -->
_Learned from PVS-107118 · 2026-11-19 · confidence 0.85 · route A_

**Applies when:** A ticket says Last Modified / Last Updated By does not change when a tenant user enables or disables a configuration created at ORG level or shipped OOB (business rules, dispositions, justifications, comment templates, signal validation rules, etc.)

On 7.6 a tenant enabling or disabling an inherited (ORG or OOB) configuration never writes the shared row: ConfigStateService.setState writes only the <X>_TENANT_DISABLED overlay. From PVS-106965 (#21581) the tenant's time and user go to CONFIG_TENANT_STATE, and list screens show it when ConfigTenantState.supersedes(row.lastUpdated). Any 'Last Modified not updated for an ORG/OOB config at tenant level' ticket is that mechanism. Check whether the env has the CONFIG_TENANT_STATE table and whether the deployed build contains #21581 before treating it as a new bug.

**Evidence (PVS-107118):** PVS-107118: 75freshsiab-bqa business_configuration 723 tenant 9999999 unchanged after pvsauto103 tenant-3 toggles on 12-Nov (audit_log); no config_tenant_state table on the env; e548bb31c1 not in deployed cd620bcf28

---

## Angular screen shows info the old GSP page hid -> REST port dropped the GSP's g:if gate   <!-- learned:rest-port-dropped-gsp-view-gate -->
_Learned from PVS-107072 · 2026-11-19 · confidence 0.85 · route A_

**Applies when:** A ticket says an Angular (pvsng-) screen shows a tooltip, field or section that older (GSP) versions did not show for some data source or alert type.

pvs-ng screens get their data from REST controllers that were ported from GSP actions. The data was ported, but the GSP's view-level gating (g:if on selectedDatasource, roles, flags) often was not, so Angular shows things the GSP hid, and 'it works in lower versions'. Example: aggregate details breadCrumbsData.otherDataSourcesDataRange was built for every alert, while details.gsp only showed it when selectedDatasource was not a single faers/vaers/eudra/vigibase. Compare the matching GSP's g:if conditions with the REST payload before changing the Angular template.

**Evidence (PVS-107072):** PVS-107072: details.gsp:267 gate vs AggregateCaseAlertRestController:367-372 (from PVS-88601 cfca417e8d); exec 25808 vaers standalone CUMULATIVE on 75freshsiab-bqa.

---

## Some export rows have blank lookup values (only some rows) -> parallelStream worker runs as the default tenant   <!-- learned:parallelstream-worker-loses-tenant-rls-null -->
_Learned from PVS-107055 · 2026-11-19 · confidence 0.85 · route A_

**Applies when:** An export or list shows a missing name/label for some rows only, while the on-screen grid (built on the request thread) is correct; grep the code path for parallelStream/executor use.

On 7.6, Java parallelStream runs some items on ForkJoin common-pool threads that do not inherit TenantContext, so GORM lookups there run as DEFAULT_TENANT_ID and RLS returns null for tenant data. The calling thread also processes part of the stream, so only SOME rows are blank and the result varies from run to run. Fix: wrap the per-item closure with TenantContext.preserveTenant. Lookups on tables without RLS (e.g. pvuser) still work, which hides the problem.

**Evidence (PVS-107055):** PVS-107055: LiteratureHistoryController.literatureHistoryToMap parallelStream; 75freshsiab-bqa literature_history 2246254/2246222 and config 2242486, all tenant 4; one of the two rows blank in the 2026-11-11 13:06:49 export (audit_log 4840904).

---

## Literal <br> in pvs-ng ICR/case-series cells -> plainTextRenderer escapes the backend's <br> line separator   <!-- learned:pvs-ng-plaintextrenderer-escapes-api-br-separator -->
_Learned from PVS-107004 · 2026-11-19 · confidence 0.80 · route A_

**Applies when:** A pvs-ng alert grid / case series column shows a literal '<br>' or other HTML tag, or line breaks are missing for multi-value fields.

The backend sends multi-value case fields with '<br>' as the line separator (SingleCaseAlertService converts stored \r\n to <br>). Since PVS-104287, SingleCaseAlertRestService PLAIN_TEXT_FIELDS (suspProd, conComit, doseDetails, indication, therapyDates, ...) get renderFunction plainTextRenderer, and pvs-ng escapePlainText HTML-escapes the whole value, so any escaping renderer must keep <br> as markup. When pvs-ng shows a literal HTML tag, look at the column's renderFunction from the backend spec and the escaping in alert-details.component.ts before changing the data.

**Evidence (PVS-107004):** PVS-107004: custom-formal exec 34382 case_data_json suspProd with \r\n; SingleCaseAlertService.groovy:6411; SingleCaseAlertRestService.groovy:72-74/1092-1094; alert-details.component.ts escapePlainText.

---

## FAERS Case Details takes minutes -> per-section p_dynamic_case_details waits on a loaded shared FAERSDB   <!-- learned:faers-case-details-slow-is-shared-faersdb-load -->
_Learned from PVS-107003 · 2026-11-19 · confidence 0.70 · route A_

**Applies when:** A ticket says FAERS (or VigiBase/JADER) Case Details or another FAERS-DB screen is very slow while safety-DB Case Details is fast.

FAERS/public-source Case Details runs 15 parallel calls to pkg_module_case_details.p_dynamic_case_details, one per section on its own unpooled connection, and the page waits for the slowest. Time it from the app log: pair each eDetailPool thread's 'INSERT INTO GTT_INP_CASE_DETAILS ... SECTION_ID' line with its 'p_dynamic_case_details calling finished' line. Minutes-long sections that run in about 1 s at other times mean DB contention: FAERSDB hosts many environments' FAERS schemas on the shared mart PVD_MART_FAERS_DEV, and the env's own FAERS case-series drill-down or Spotfire saveCaseSeriesInMart load the same schema. Check v$sql per-exec times and same-time FAERS jobs before changing code.

**Evidence (PVS-107003):** PVS-107003: custom-formal 11-Nov 04:10:45-04:22:16 (691 s) overlapping exec 33337 drill-down and 3x3868-case saveCaseSeriesInMart; 12-Nov 152 s on one section; 16-Nov same case 1.3-4.3 s; v$sql cnm0tnq3pc8z6 1.08 s/exec; ~35 FAERS schemas on FAERSDB.

---

## ICR export date column exported as text -> PVR partial-date fields are typed java.lang.String   <!-- learned:pvr-partial-date-fields-typed-string-export-as-text -->
_Learned from PVS-106963 · 2026-11-19 · confidence 0.88 · route A_

**Applies when:** A ticket says a date field (Death Date, DOB, onset/stop date, LMP) in an ICR/case series export is text, not a date, while other date columns are fine; check rpt_field.data_type for the column's java variable

On 7.6 the ICR export decides date columns from the PVR template field dataType (AlertService.resolveDateFields). PVR types every partial-date report field (*Partial, *PartialJ, *PartialNf[J], e.g. deathDeathDatePartial, patInfoPatDobPartial, eventOnsetDatePartial) as java.lang.String, so they export as text even when values are full dd-MON-yyyy dates. ReportColumnUtils.dateColumn already handles partial values with a text fallback.

**Evidence (PVS-106963):** PVS-106963: ah-bqa rpt_field 42 '%partial%' names all java.lang.String; view 45590 deathDeathDatePartial; SingleCaseReviewAlertsReportBuilder.groovy:156

---

## 'PV Admin' audit trail / tenant logo in exports -> PV Admin app, not PVS   <!-- learned:pv-admin-screens-and-tenant-logos-are-pvadmin-owned -->
_Learned from PVS-106796 · 2026-11-19 · confidence 0.70 · route A_

**Applies when:** A PVS-project ticket reports a PV Admin screen (Audit Trail, Tenant Management, Holiday Calendar, Gateway) or a tenant-specific logo/name in an export header.

PVS tickets that say 'Navigate to the PV Admin application' are about a separate app (pvcmadmin-<env>); PVS's top nav just opens grails config pvadmin.web.url. Tenant-specific company logos are configured in PV Admin Security > Tenant Management and written by PV Admin, while PVS exports (including its own audit-logging export) always use the single global externalDirectory/company-logo.png and never render a tenant name. A tenant-name-or-wrong-logo export header ticket is therefore owned by PV Admin.

**Evidence (PVS-106796):** PVS-106796: _topNav.gsp:533-535; AuditTrailService.groovy:463-470; ImageService.getImage; no PVS audit export in logs 2026-11-06 04:35-04:49 UTC; PVADMIN-50961 / PVADMIN-50639 on 75freshsiab-bqa.

---

## Renamed product group still old on executed/archived alerts or tenant configs -> PVR rename sync skips EX_RCONFIG and runs tenantless   <!-- learned:pg-rename-sync-skips-ex-rconfig-and-tenant -->
_Learned from PVS-107335 · 2026-11-19 · confidence 0.75 · route A_

**Applies when:** A ticket says an updated product group name is not shown on an alert/archived version/signal/business rule; compare product_group_selection across rconfig/ex_rconfig with audit_log old values around the 'Data : [isTemplate:false, name:...]' log line.

A PVR product group rename reaches PVS via productGroupRest/syncProductGroupUpdate -> event 'update.product.group' -> ProductAssignmentService.updatePGSelection, which rewrites the JSON name with raw Sql. Before PVS-107335 it never touched EX_RCONFIG, so every executed run (archived and latest) kept the name from its own execution, and on 7.6 it ran on an event-bus thread with no tenant, so fail-closed RLS hid tenant rows while it still logged 'Successfully updated'. Names only looked right where a user re-saved the config.

**Evidence (PVS-107335):** PVS-107335: ah-bqa 17-Nov 10:21:30 sync for group 747176; audit_log 76671 at 10:21:44 still had the old rconfig value; ex_rconfig 173 kept 'ah groupnn (747176)'; ProductAssignmentService.updatePGSelection table list.

---

## pvs-ng grid cell stale after an inline save -> view state set only in ngOnInit, row now patched in place   <!-- learned:pvs-ng-inplace-rowdata-patch-skips-ngoninit-state -->
_Learned from PVS-107328 · 2026-11-19 · confidence 0.80 · route B_

**Applies when:** A pvs-ng aggregate/ICR grid cell shows stale or empty secondary UI (popover, tooltip, '...' ellipsis, icon) right after an inline save, while a page refresh shows it correctly.

Since PVS-96647/PVS-98748, pvs-ng alert grids no longer reload after inline actions (categories, assigned-to, comments, disposition undo): AlertDetailsComponent.applyRowFieldUpdates assigns a new rowData to the existing dynamically created cell component. Assigning the instance property directly fires neither ngOnInit nor ngOnChanges, so any cell state derived in ngOnInit (flags, computed lists, EllipsisMultilineDirective overflow, which unobserves after its first check) keeps its pre-save value until a full reload. Fix it in the cell: make rowData a setter, or derive the state from it on every assignment.

**Evidence (PVS-107328):** PVS-107328: alert-tags.component.ts populateCategoriesTypes only in ngOnInit; alert-details.component.ts:1048-1064 applyRowFieldUpdates sets componentRef.instance.rowData; d23cb32a removed the ajax.reload for categories.

---

## Scores show 16 digits only after repeating an action -> real column read in pgjdbc binary mode   <!-- learned:float4-scores-widen-after-pgjdbc-prepare-threshold -->
_Learned from PVS-107319 · 2026-11-19 · confidence 0.85 · route B_

**Applies when:** A ticket says numbers gain long decimal tails (e.g. x.xx0000009536743) only after sorting, paging or refreshing several times, on a 7.6 Postgres screen fed by native SQL.

PVS score columns (prr_value, ror_value, ebgm, eb05, eb95; FLOAT(24)) are Postgres real. Native SQL that selects them uncast (or a CASE/UNION that resolves to real) is read as text for the first 5 executions of a statement on a connection, then in binary from the 6th (pgjdbc prepareThreshold=5). getDouble then widens the float4 to 3.990000009536743. Cast to NUMERIC in the SQL (float4->numeric keeps 6 significant digits).

**Evidence (PVS-107319):** PVS-107319: video values 3.990000009536743/1.10399997/0.611000001 on signal 72002; local PG16 + pgjdbc 42.7.14 replay of SignalQueryHelper.agg_evdas_combined_alert_list_sql flips at exec 6; pg_typeof(score CASE)=real.

---

## Signal create 'succeeds' but no signal exists -> id assigned before a failing insert, exception swallowed   <!-- learned:signal-create-redirects-on-swallowed-insert-failure -->
_Learned from PVS-107207 · 2026-11-20 · confidence 0.80 · route B_

**Applies when:** A ticket says Create Signal (or another create that redirects on status) goes back to the list with no error but the record is missing, often only for long or special input.

ValidatedSignalService.saveValidatedSignal catches every exception and only logs it, while ValidatedSignalController.save decided success by validatedSignal.id != null. A sequence id is assigned before the INSERT, so any DB-level insert failure (a column narrower than the domain constraint, etc.) looked like success and redirected to the Signal list. Check the domain constraints against the column sqlType first: PVS-32856 widened topic to varchar(4000) and dropped its maxSize.

**Evidence (PVS-107207):** PVS-107207: git show 58eb7b7a92 removed 'topic maxSize: 255'; ValidatedSignal.groovy:285 sqlType varchar(4000 char); ValidatedSignalController.save 'if (validatedSignal?.id)'; saveValidatedSignal catch(Exception) only logs.

---

## Setting change never in Audit Log -> field is in the domain's auditable.ignore list   <!-- learned:audit-ignore-list-suppresses-update-audit -->
_Learned from PVS-107206 · 2026-11-20 · confidence 0.82 · route B_

**Applies when:** A ticket says changing a specific field/setting produces no Audit Log entry while other changes on the same entity do.

The Rxlogix audit plugin's static auditable = [ignore:[...]] applies to INSERT and UPDATE alike. If a user action changes only an ignored property, RxAuditLogListener finds no child changes and writes no AuditTrail at all. Fields were added to ignore lists to clean up INSERT entries (e.g. PVS-81044 for Preference/User), which silently removed their UPDATE audit. Check the domain's ignore list and its git history; restore the audit with an explicit signalAuditLogService.createAuditLogFor in the action rather than removing the field from the ignore list.

**Evidence (PVS-107206):** PVS-107206: Preference.groovy:10-11 ignore includes isLiteratureAbstractView (82189395b9, PVS-81044); RxAuditLogListener.pushDataToAuditTables skips ignored keys and writes a trail only when auditChildChanges is non-empty.

---

## GSP button/state wrongly enabled for an empty DataTable -> rows().length used as row count   <!-- learned:datatables-rows-length-is-table-count -->
_Learned from PVS-107372 · 2026-11-20 · confidence 0.88 · route B_

**Applies when:** A GSP screen enables a button, ticks a box or shows UI based on whether a DataTables grid has rows, and does so even when the grid shows 'No data available in table'. Grep the JS for 'rows().length' or 'rows();' followed by '.length'.

In the GSP DataTables 1.10 code, DataTable().rows().length is the number of tables in the API context (1), not the number of rows, so any 'rows().length > 0' check is always true. Checks run right after ajax.url().load() also see the old data. Use rows().count() or data().count(), in the ajax.load callback or the xhr/draw event.

**Evidence (PVS-107372):** PVS-107372: adhoc.js matched-alerts handlers; headless Chrome with DataTables 1.10.10 gave rows().length=1 and rows().count()=0 for the empty Matched Alerts table.

---

## Export ignores search with '&' -> GSP export handler appends search text unencoded   <!-- learned:gsp-export-url-unencoded-search-truncates-at-ampersand -->
_Learned from PVS-107371 · 2026-11-20 · confidence 0.88 · route B_

**Applies when:** An export's criteria sheet shows a truncated search/filter value, or the export ignores a search containing &, #, + or %

GSP review screens build export URLs in JS by string concatenation (clickedURL + '&search=' + search). An unencoded '&' splits the value, so the server gets only the text before it: the criteria sheet shows the truncated text and the export filters on it (often matching every row). Check the export click handler's URL building before the server-side filter.

**Evidence (PVS-107371):** PVS-107371: ad_hoc_alert_list.js:739 '&search=' + search; screenshot Filter Text 'R' for 'R&D'; same pattern at product_assignment.js:904

---

## GSP AJAX param with '&' truncated although the code calls encodeURI   <!-- learned:encodeuri-whole-url-leaves-ampersand-unencoded -->
_Learned from PVS-107348 · 2026-11-20 · confidence 0.85 · route B_

**Applies when:** A GSP screen fails or finds no match only when user text contains '&', '#' or '+', and DevTools shows the value split in the request URL even though the JS calls encodeURI.

GSP JS often builds a query string by concatenating raw values and then calls encodeURI(url). That looks encoded, but encodeURI leaves '&', '#', '+', '=' and '?' alone, so a value containing '&' splits into a new parameter, '#' cuts off the rest of the URL, and '+' becomes a space on the server. Encode each value with encodeURIComponent (or use $.param).

**Evidence (PVS-107348):** PVS-107348: adhoc.js:129-131 findMatchedAlerts URL; the Node replay of HEAD reproduced topic=Liver%20&%20Kidney and server topic 'Liver '

---

## GSP action works first time, fails after a bulk use -> modal 'show' handler re-clicks a radio and the change handler rebinds without context   <!-- learned:gsp-comment-modal-radio-rebind-loses-row -->
_Learned from PVS-107347 · 2026-11-20 · confidence 0.86 · route B_

**Applies when:** A GSP popup action (comment, disposition, priority) silently fails or targets the wrong record only after the user previously used its 'Selected (n)' bulk option.

Several GSP modals (e.g. #commentsModal) run a show.bs.modal script that clicks the default radio. A click on an already-checked radio fires no change event, so the binding made on row click survives. It fires change only when the previous use left another radio checked (bulk mode). The change handler then rebinds the action button, often without the row or other context the row-click path passed. So a bug that appears only after a bulk action usually lives in that radio change handler.

**Evidence (PVS-107347):** PVS-107347: _addCommentNotesModal.gsp show.bs.modal clicks #current; ad_hoc_alert_list.js:834-838 called bindAddCommentNotes without currentRow, so saveComment got [null]; the headless Chrome replay showed [null] vs [103].

---

## User text shows as HTML in pvs-ng ellipsis cells/View All -> app-ellipsis-popover binds unescaped value via innerHTML   <!-- learned:pvs-ng-ellipsis-popover-innerhtml-renders-user-markup -->
_Learned from PVS-107434 · 2026-11-20 · confidence 0.85 · route B_

**Applies when:** A pvs-ng grid cell or View All popover shows user-entered text with formatting (bold/italic) or missing tags, while another screen (Comments pop-up, GSP page) shows it as typed.

pvs-ng columns marked isElipsis render through EllipsisPopoverComponent. It UnescapeHTML()s the value and binds it with [innerHTML] in both the cell and the View All popover, so user-entered tags (or &lt;-escaped text) become markup, while screens that use {{ }} interpolation show them literally. Fix per screen with [renderAsText]="true" rather than globally, because some callers (case drill-down) rely on the backend's <br> markup.

**Evidence (PVS-107434):** PVS-107434: ellipsis-popover.component.ts template [innerHTML]="displayValue"; activities-table.component.html:9; comments-modal.component.html:199 uses interpolation; GSP activities.js escapeAllHTML (PVS-104835).

---

## pvs-ng column filter value list in wrong order -> backend fetchAjaxAdvancedFilterSearch sorts jsonb values as text   <!-- learned:pvs-ng-column-filter-values-server-ordered-text-sort -->
_Learned from PVS-107422 · 2026-11-20 · confidence 0.82 · route B_

**Applies when:** A ticket says values in a pvs-ng column filter / suggestion list are in the wrong order (numbers like 100 before 65, dates out of order) or missing from the first page

The pvs-ng (ui-sdk) column header filter checkbox list is filled page by page (30 per page) from advancedFilterRest/fetchAjaxAdvancedFilterSearch and shown in server order; the ui-sdk SuggestionsListComponent does not sort. For template and external-source ICR fields, values come from case_data_json via SingleCaseAlertService.getDistinctCaseDataJsonValuesForFilter, which before PVS-107422 ordered with ORDER BY 1 on the text value, then AdvancedFilterService re-sorted with String sort. Any ordering bug in that list is backend-side and must be fixed in the SQL before OFFSET/LIMIT, not only in memory.

**Evidence (PVS-107422):** PVS-107422: screenshot of the configId=37166 FAERS case series Age filter; ui-sdk 7.6.0-beta15 SuggestionsListComponent concat pages without sort; SingleCaseAlertService.groovy:5629 ORDER BY 1; AdvancedFilterService.groovy:663 sort(); local PG16 replay

---

## Product assignment ignored by PVR views or Spotfire for one hierarchy level -> HIERARCHY label vs dictionary fieldName drift   <!-- learned:product-view-assignment-hierarchy-label-vs-fieldname-contrac -->
_Learned from PVS-107395 · 2026-11-20 · confidence 0.70 · route A_

**Applies when:** A ticket says product assignments are not applied (dashboard filter, auto-assign, unassigned products, PVR view) for some products only. Run SELECT hierarchy, count(*) FROM product_view_assignment GROUP BY hierarchy in pva and compare with PVR_SEARCH_DICT field_label/json_column_text.

PRODUCT_VIEW_ASSIGNMENT.HIERARCHY is a string key shared by PVS code, PVR_DB_APP views (VIEW_PRODUCT_ALERT_ASSIGNMENTS, VIEW_20x_PRODUCT_ASSIGNMENT filter 'Product Name') and the Spotfire Product Profile Dashboard function F_GET_PRODUCT_VIEW_ASSIGNMENT. PVS writes the English i18n label (messageSource, Locale.default). Between cd314534cc (11-May-2026) and PVS-104804 (22-Sep) it wrote PVDictionaryConfig fieldName instead. For level 202 the label 'Product Name' differs from fieldName/PVR_SEARCH_DICT.JSON_COLUMN_TEXT 'Product Generic Name', so tables hold both values, and any consumer keyed on the other spelling silently drops those assignments. Other levels match, which hides the bug.

**Evidence (PVS-107395):** PVS-107395: custom-formal row 342 'Product Name' vs 19 'Product Generic Name' rows (2026-08-11..09-08); PVR_SEARCH_DICT id 3; VIEW_PRODUCT_ALERT_ASSIGNMENTS text; git cd314534cc / 2d27678d69 / d11e82d721.

---

## Drug Record Number blank in Product Dictionary -> WHO DD not loaded in the PVD mart   <!-- learned:who-drug-record-number-blank-who-dd-not-loaded -->
_Learned from PVS-107410 · 2026-11-20 · confidence 1.00 · route human-approved in ticket chat_

**Applies when:** A ticket says the Drug Record Number row in the Product Dictionary Selected section is blank after adding a substance/product with Include WHO Drugs checked, and there is no server error

Drug record numbers come only from PVR PKG_PVR_APP_UTIL.P_POP_DRUG_REC_NUM, which joins the selected substance ids to PVD_MART_SRC_IND.WHO_DRUG_REC_SUBSTANCE_LINK. The procedure logs every step with its row count in PVR_DB_APP.PVR_APP_LOG (package_name 'PKG_PVR_APP_UTIL.P_POP_DRUG_REC_NUM', script 'SUBSTANCE RESOLVED TO DRUG RECORD NUMBER'). Read those rows at the reported time first: row_count 0 with no err_num means the call succeeded and found nothing. Then count WHO_DRUG_REC_SUBSTANCE_LINK (no tenant column, no VPD) and check PVR_ETL_CONSTANTS WHO_VERSION (-1 = never loaded). The Include WHO Drugs checkbox is shown for every pva dictionary whether or not WHO DD is loaded, so an empty row on an env without WHO DD is expected.

**Evidence (PVS-107410):** PVS-107410: ah-bqa PVR_APP_LOG 18-Nov 11:09:28/11:09:39 UTC tenant 2, both steps 0 rows; WHO_DRUG_REC_SUBSTANCE_LINK, WHODRL_DD, WHO_C_INGREDIENTS all 0 rows; WHO_VERSION=-1, PVD_WHO_USER null.

---

## iROR shown for FAERS/VAERS/JADER -> Safety-only ROR toggle applied to external-source labels   <!-- learned:iror-toggle-is-safety-only-external-labels -->
_Learned from PVS-107304 · 2026-11-20 · confidence 0.80 · route A_

**Applies when:** A ticket says iROR/iROR05/iROR95, or another Safety-only label, shows on a FAERS/VAERS/VigiBase/JADER adhoc or aggregate screen.

cacheService.getRorCache() (ROR vs iROR, from the PVA-DB setting) only applies to Safety fields, whose displays carry 'ROR#ORiROR'. External-source fields are plain 'ROR (F)'/'ROR (VA)'/'ROR (J)'. iROR appears on an external screen when that screen takes Safety labels (e.g. currentFieldLabels before PVS-107302) or when a string replace of ROR->iROR is not limited to Safety (fieldListAdvanceFilter, which skipped only (E)/(F)).

**Evidence (PVS-107304):** PVS-107304: custom-formal views 27822/27825 stored 'ROR (F)'/'ROR (VA)', mart AGG_RPT_FIELD_MAPPING has no iROR variant, screenshots show safety labels; ViewInstanceService.currentFieldLabels d188b8b06e; AggregateOnDemandAlertService.fieldListAdvanceFilter.

---

## Master-child alert stays Scheduled -> another master's child persist holds the global master gate   <!-- learned:master-scheduled-held-by-other-master-child-persist -->
_Learned from PVS-107208 · 2026-11-20 · confidence 1.00 · route human-approved in ticket chat_

**Applies when:** A master-child (imported) alert stays Scheduled well past its run time while non-master alerts keep running

MasterAlertExecutorJob starts a master only when no master child is persisting (runningChildQueueSize < 1 and masterChildQueueSize < 1), across all tenants. Do not call it a scheduler stall: list ex_status rows created in the delay window (all types). If non-master alerts kept starting and masters (is_master=true) resume all together, find the non-master child whose end_time is just before that resume, and read its persistChildAlert start/end durationMs and its 'Mapping data is batch persisted' / 'Secs were taken in the persistance' lines by correlationId. It is by-design queueing; the lever is child persistence time (ActivityService.batchPersistMapping), not the waiting alert.

**Evidence (PVS-107208):** PVS-107208: 75freshsiab-bqa 13-Nov, child F2 (ex 28258, 12,122 PECs) persisted 11:30:22-13:30:47 UTC, batchPersistMapping 12:17:00-13:26:29; first master resumed 13:30:48; master 26945 due 11:14 started 13:32:32. Same pattern in PVS-107065.

---

## GSP option works for OOB values but not custom ones -> shared class handler gated on the other grid's config list   <!-- learned:gsp-shared-class-handler-gated-by-other-grid-list -->
_Learned from PVS-103480 · 2026-11-20 · confidence 0.85 · route B_

**Applies when:** A ticket says a configurable option (popup, field) works for standard/OOB values but not for client-added custom values on a GSP screen with sibling grids.

Signal-page GSP grids (RMM vs Communication) give their selects the same CSS class, so a single change handler serves both. A gate that checks one grid's PV Admin list (e.g. signal.communication.type) silently blocks custom values that are configured only in the other grid's list, while OOB values pass because they appear in both lists. countrySpecificRMM is also rendered as a plain string ('${list}'), so .includes is a substring match, not exact membership.

**Evidence (PVS-103480):** PVS-103480: rmm_communication.js:1655 if(communicationType.includes(type)) wrapping countrySpecificRMM check, introduced in 4aaa124cb0 (PVS-11126); validatedSignal/details.gsp:120 countrySpecificRMM = "${countrySpecificRMM}".

---

## PVS signal report PDF/Word missing or download errors -> PVR export API swallows the failure reason   <!-- learned:pvr-signal-report-export-drops-failure-reason -->
_Learned from PVS-103188 · 2026-11-20 · confidence 0.80 · route B_

**Applies when:** A ticket says a PVS-generated report downloads fine in one format but errors or is missing in another (PDF/Word), or asks PVS to show why a format is unavailable.

PVS fetches each report format from PVR /reports/public/api/exportAdhocReportForSignal (ReportTemplateRestService.saveExportedFiles). PVR PublicReportsBuilderRestController.exportReportForSignal catches every exception (e.g. Jasper MaxPagesGovernorException) and returns {status:false} with no reason, so PVS leaves that SIGNAL_REPORT blob null and still marks the report COMPLETED. TemplateController.downloadSignalReport has no null guard (ByteArrayInputStream(null) -> ERR_INVALID_RESPONSE). PVS-97433 hides missing-file icons only on template/index; Signal Analysis (fetchAnalysisData) still shows all icons.

**Evidence (PVS-103188):** PVS-103188: signal_report 2137501 PDF/WORD null, EXCEL set; pvreports PublicReportsBuilderRestController.groovy:77-103; pvsignal TemplateController.groovy:1048-1076; ValidatedSignalController.groovy:2682-2688.

---

## Client-only 'Something went wrong' on a save that carries a URL/markup -> customer WAF block page, not PVS   <!-- learned:waf-block-page-generic-error-toast -->
_Learned from PVS-102441 · 2026-11-20 · confidence 0.85 · route B_

**Applies when:** A save works in validation/UAT but fails only in a customer production environment with a generic error, and the failing variant carries a URL or HTML in a form field (reference links, comments with links).

GSP ajax saves show a generic error toast in their .fail() handler when the response isn't JSON. On WAF-fronted customer prod environments (e.g. EMA), the WAF answers with an HTML 'Web Page Blocked!' page (with Attack ID / Message ID) when a field contains an absolute URL (RFI signature) or markup. The request never reaches Tomcat, so there are no app or access log entries. Ask for the DevTools Network Preview of the failing call before debugging code. Fix in the WAF with a scoped exception, never by encoding the field to evade the WAF. Check whether the build still does server-side URL fetches (MyLinks favicon, removed by PVS-101502) before arguing the WAF is wrong.

**Evidence (PVS-102441):** PVS-102441: image-20260731-063728.png WAF page for /signal/dashboard/addRefrence (Attack ID 20000008), DITP-222608 RFI on referenceLink, pvs-link-widget.js:288-290 .fail() toast.

---

## Batch ETL stuck after first lot -> synchronous PVS->PVCC->PVS HTTP hop with no read timeout   <!-- learned:batch-etl-pvcc-self-call-hangs-on-long-lot -->
_Learned from PVS-101667 · 2026-11-20 · confidence 0.78 · route B_

**Applies when:** A ticket says Batch ETL stays Running with only the first lot processed, or batch lots stay STARTED; check the log for 'p_pvs_bs_main COMPLETED <id>' followed by no further lots

Control Panel RUN ETL (BatchRestService.runEtlForRemainingApiBatchLot) used to POST each lot to PVCC /pvcc/api/runEtl, and PVCC (EtlServiceImpl, RestTemplate url.read.timeout=0) forwarded it to PVS /signal/api/runEtl, which runs pkg_pvs_bs_etl.p_pvs_bs_main synchronously. A long lot outlives an intermediate idle timeout, the caller blocks forever with no exception, and the remaining lots never start. A try/catch does not help; the lot must be run in-process.

**Evidence (PVS-101667):** PVS-101667: Sygnalize DEV 16-Jun 14:27:00-14:59:39 lot 591 on exec-313, nothing for 592-595; pvcc-api application.properties url.read.timeout=0; BatchRestService.groovy:213 pre-fix

---

## Whole-page slowness on a 7.6 env after an upgrade -> server.xml gzips only JSON (HTML ~8x larger)   <!-- learned:pvs-7-6-page-slowness-uncompressed-html-server-xml -->
_Learned from PVS-101083 · 2026-11-20 · confidence 0.82 · route A_

**Applies when:** A ticket reports several GSP screens slow (signal details, case detail, lists) on a 7.x env with no server error, especially soon after a redeploy; or a rejection says a perf fix 'does not work' while the targeted call is fast in logs.

When GSP pages turn slow on a 7.6 env right after a deploy or env upgrade, compare localhost_access_log %b for the same page across days before reading code. The 7.6 server.xml spells compressibleMimeType correctly but lists only application/json,text/json. The older file's misspelled compressableMimeType was ignored, so Tomcat's default gzip list (HTML/CSS/JS) applied. Every page then ships ~8x more bytes (Signal details 200 KB -> 1.75 MB). Before PR #21220, assets were also uncacheable (0 x 304). Server-side timings stay normal.

**Evidence (PVS-101083):** PVS-101083: custom-formal server.xml mtime 2026-10-29 15:16 = pvs container create time; details %b 202 KB (29-Oct) -> 1,712,183 (30-Oct) -> 1,754,603 (19-Nov); application.js 1,594,520 -> 5,386,753; CIOMS lookup 200 in 21 ms during the 30-Oct retest; 75freshsiab-bqa details 188 KB.

---

## User blank/empty after SCIM username change -> user cache refreshed only in the Org tenant region   <!-- learned:scim-rename-stale-tenant-user-cache -->
_Learned from PVS-106765 · 2026-11-20 · confidence 0.78 · route B_

**Applies when:** A user can log in but the header name is blank and the dashboard/alerts are empty right after a username/email change made through SCIM or another non-UI path

pvUserIdCache is per-tenant while pvUserNameToIdCache is global. SCIM user writes run under TenantContext.withId(DEFAULT_TENANT_ID), so only the Org region gets the renamed user. Other tenant regions keep the old User, and getUserByUserNameIlike rejects the id hit because the username differs, so the user resolves as null (blank name, 0 counts, empty widgets). On 7.1.x SCIM PATCH does no cache refresh at all. An admin save in User Management rebuilds the entry, which is why the workaround works.

**Evidence (PVS-106765):** PVS-106765: release_7.1.3 ScimUserRepositoryImpl.patch has no cacheService call; release_7.6 CacheConstants:169 pvUserIdCache isMultiTenant=true; CacheService.getUserByUserNameIlike username-mismatch check; CacheServiceUserRenameSpec replay

---

## Group shown twice for a user in User Management -> duplicate USER_GROUP_MAPPING rows (no unique key)   <!-- learned:user-group-mapping-duplicate-rows-no-unique-key -->
_Learned from PVS-106559 · 2026-11-20 · confidence 0.72 · route B_

**Applies when:** A ticket says a user or group appears twice in User Management, group member lists or a config comparison export

The User Management User Group/Workflow Group columns are STRING_AGG over USER_GROUP_MAPPING, which has no unique (user_id, group_id) key. A repeated name means duplicate rows. Consecutive ids point to one save looping twice: before PVS-102330 (7.1.4/7.6) User.allGroups could return the same group twice and createUserGroupMappingsForUser inserted per id. A unique index cannot simply be added, because GroupService.saveUsersInUserGroup deletes and re-inserts in one session and Hibernate flushes inserts before deletes.

**Evidence (PVS-106559):** PVS-106559: JNJ prod rows 2616118/2616119 (user 41132, group 20); UserGroupService.createUserGroupMappingsForUser; PVS-102330 b83bf101d9 not on release_7.1.3.1.

---

## Schedule saves a different time than shown -> Fuel UX combobox selection, not the input   <!-- learned:fuelux-scheduler-time-from-combobox-selection -->
_Learned from PVS-106487 · 2026-11-20 · confidence 0.90 · route B_

**Applies when:** A ticket says a scheduled alert/meeting runs at a time other than the one shown in the scheduler, often only at certain times of day.

The Fuel UX scheduler('value') reads the start time from the .start-time combobox's selected item and uses the input text only when nothing is selected. PVS code that writes $('#myStartTime').val(...) leaves an older selection in place, so the saved scheduleDateJSON differs from the screen. setToday() pads hours ('09:34 AM') while Fuel UX selectByText uses unpadded hours, so the stale selection exists only for hours 10-12, which makes the bug look intermittent. Set the time with combobox('selectByText', ...).

**Evidence (PVS-106487):** PVS-106487: scheduler.js:74 .val('12:00 AM'); fuelux.js:7532-7537 getValue and 7895 _setTimeUI; headless replay at 10:34 UTC saved 2026-11-07T10:34Z (tester's run date); same pattern in meeting.js:843-852.

---

## Alert fails 'Failed due to application restart' or StaleState while another node restarted -> node identity is the shared Hazelcast instance name   <!-- learned:restart-cleanup-kills-other-node-executions-shared-instance- -->
_Learned from PVS-106485 · 2026-11-20 · confidence 0.78 · route B_

**Applies when:** A multi-node env reports alerts failing with 'Failed due to application restart.' or an optimistic-lock error on APP_ALERT_PROGRESS_STATUS/EX_STATUS while the DB shows the run completed and another node restarted around that time

ExecutionStatus.nodeName used to be hazelcastService.getName(), the Hazelcast instance name from shared DB app config (hazelcast.server.instance.name, default 127_0_0_1), so it is identical on every node. Restart cleanup (AlertService.executeIncompleteJobs) failed every GENERATING execution matching that name, so one node's restart killed alerts running on the others: ERROR + config disabled + progress rows rewritten, then StaleStateException on APP_ALERT_PROGRESS_STATUS when the real owner finishes. Any node-ownership logic keyed on getName() has the same flaw; use the cluster member UUID.

**Evidence (PVS-106485):** PVS-106485: AlertService.groovy:13687-13702, HazelcastService.getName, PVHazelcastInstanceInitializer:25/48, APP_CONFIG_PVS.csv:1537; Ipsen 29-Oct-2026 node 18b403fdc26c restart overlapping alerts on 30574f89e33d

---

## Adhoc (on-demand) saved view loses FAERS/VAERS columns after restart -> refresh against incomplete field list   <!-- learned:adhoc-view-columns-lost-when-external-fields-not-loaded -->
_Learned from PVS-104645 · 2026-11-20 · confidence 0.80 · route B_

**Applies when:** A ticket says an adhoc/External Database Analysis view shows only Product Name/SOC/PT (or lost its datasource columns) after an upgrade or restart, while the missing fields appear under Optional Fields.

The adhoc on-demand field list for FAERS/VAERS/VigiBase is the Safety static set (productName, soc, pt, ...) plus the external mart's fields, read from the AGGREGATE_CASE_ALERT cache. If the external mart read fails at startup, only the static fields remain, and ViewInstanceService.refreshViewInstanceJSON permanently removes every other selected column with no log. PVS-106671's guard covered only Safety columns of non-on-demand views; PVS-104645 added missingOnDemandSourceFields for on-demand views. Lost selections cannot be recovered from the DB.

**Evidence (PVS-104645):** PVS-104645: view 3595191 screenshots 15-Sep (only fixed columns selected, FAERS fields listed as optional); AlertFieldService.fetchOnDemandAlertFieldsFromMart staticFieldList; ViewInstanceService.missingSafetyFields excludes hasSingleOptionalFieldContainer (on-demand).

---

## Fix 'works on fresh build, missing on upgraded env' -> APP_CONFIG_PVS.csv change never reaches existing APP_CONFIG rows   <!-- learned:app-config-csv-seed-not-applied-to-existing-db -->
_Learned from PVS-104627 · 2026-11-20 · confidence 0.87 · route A_

**Applies when:** A rejected ticket whose prior fix changed grails-app/conf/APP_CONFIG_PVS.csv (config-driven columns/fields), and the tester still sees the old behaviour on an upgraded env.

APP_CONFIG_PVS.csv only seeds keys for new installs. Upgrades do not rewrite an existing APP_CONFIG row (PVR_DB_APP / PVCM_SERVICE master), and keys with IS_DISPLAY=0 cannot be edited in PV Admin either. A fix that only edits a JSON value in the CSV (adding an export column, a field mapping) has no effect on existing customer or QA databases, so BQA rejects it. Either add a code-side fallback for the missing entry or ship an installer db-delta script, and check the env's stored value with DBMS_LOB.INSTR before blaming the build.

**Evidence (PVS-104627):** PVS-104627: custom-formal APP_CONFIG signal.export.summary.fields created 2026-01-13, IS_DISPLAY=0, INSTR('signalStatus')=0 while release_7.6 CSV line 2823 declares it (12c42340b5); SignalListReportBuilderService.addColumns is config-only.

---

## Client SQL can't join PVS_WEB_APP (Postgres) with mart tables -> oracle_fdw foreign tables need a USER MAPPING per querying role   <!-- learned:postgres-oracle-fdw-needs-per-role-user-mapping -->
_Learned from PVS-103505 · 2026-11-20 · confidence 0.80 · route B_

**Applies when:** A ticket says a client's custom SQL/views no longer work after the Postgres migration, or reports 'user mapping not found' on Postgres

From 7.1, PVS_WEB_APP is on Postgres and the pva mart is on Oracle. Of the product-assignment tables, only PRODUCT_VIEW_ASSIGNMENT is mirrored natively into Postgres (ProductViewAssignmentMirror); the join tables and COMMENT_CASE_G stay on Oracle. Client cross-joins need oracle_fdw foreign tables, and each querying role needs its own USER MAPPING; otherwise it gets 'user mapping not found for <role>' even with SELECT granted. This is DBA configuration, not a PVS code bug.

**Evidence (PVS-103505):** PVS-103505: ProductViewAssignment.groovy:74-79 (datasource pva), GlobalCaseCommentMapping.groovy:38-39, commit d79b41b0c6; Bayer data_analysis error resolved by DITP-224309

---

## Event Dictionary duplicates selected PTs on early open -> reset listener bound only after Polymer column-view upgrade   <!-- learned:dictionary-columnview-reset-bound-after-polymer-upgrade -->
_Learned from PVS-107399 · 2026-11-20 · confidence 0.85 · route B_

**Applies when:** A ticket says dictionary (event/product) selections appear duplicated or disappear in the plugin Event/Product Dictionary pop-up on an edit page, intermittently or only right after the page loads.

pv-dictionary's <column-view> is a Polymer element loaded via HTML Import, so it upgrades asynchronously, seconds after page load. Listeners it binds in ColumnView._clearAll (e.g. '#mainContent columnView.reset.<type>') do not exist before then. Code that triggers that event to clear dictionary values/chips and then re-renders (the #eventModal show handler) duplicates the selection on edit pages if the modal opens early. The display then desyncs from the data, and chip removal deletes real values.

**Evidence (PVS-107399):** PVS-107399: column-view-lib.js:395/645, dictionaries.js:2626-2634 and 2832-2835; headless replay 6 chips for 3 PTs at HEAD.

---

## Negative Due In on dashboard but '-' in grid -> priority change re-dated a closed PEC   <!-- learned:priority-change-recalcs-due-date-on-closed-pec -->
_Learned from PVS-107080 · 2026-11-20 · confidence 0.78 · route B_

**Applies when:** Dashboard Due In or the Due In filter shows a negative/odd value while the alert grid shows '-' for those PECs, or due dates appear on closed PECs; check audit for a priority change after the disposition closed.

MiscUtil.calcDueDate only nulls the due date of closed/review-completed items when resetDate=true (disposition change). Priority-change branches (Aggregate updateAggregateAlertStates, ICR, EVDAS) call it with resetDate=false, so a priority change after closing gives the closed PEC a due date again; it is written to PE/case history and carried to later runs. The grid hides Due In for reviewCompleted, but the dashboard MIN(due_date), the Due In filter and its value list read the stored date.

**Evidence (PVS-107080):** PVS-107080: AggregateCaseAlertService.groovy:2622-2627 PRIORITY branch, MiscUtil.calcDueDate resetDate block, SignalQueryHelper aca CTE MIN(due_Date), grid rule at AggregateCaseAlertService.groovy:10297; human RCA audit 05-Nov 14:12 priority change on closed PECs of run 24590.

---

## Master children stuck at 60% after a PVR outage -> same-thread lock wait on EX_RCONFIG across two connections   <!-- learned:master-child-hang-reporting-error-lock-on-ex-rconfig -->
_Learned from PVS-107024 · 2026-11-20 · confidence 0.75 · route B_

**Applies when:** Master/imported aggregate alerts hang (children at 60%, masters stay Scheduled) after a dependent-system failure, with no error logged and no 'persistChildAlert end' line; check pg_stat_activity for an 'idle in transaction' session plus a Lock wait on ex_rconfig.

On the master/child aggregate path, the child's EX_RCONFIG IS_LATEST/disp-count update (updateOldExecutedConfigurationWithDispCounts) runs on a separate raw connection after createAlert, while the child-save Hibernate transaction (ChildExecutorService class-level @Transactional) is still open. Any write to that EX_RCONFIG row made inside createAlert's transaction (e.g. sendReportingErrorNotifications when PVR case-series generation fails) makes the raw update wait forever. The DB cannot see a deadlock, so the thread hangs and the running-child slot is never freed, which blocks all later children and masters.

**Evidence (PVS-107024):** PVS-107024: AggregateCaseAlertService.groovy:612-618 defers the update for masterExConfigId; :5268 markReportingFailed; AlertService.groovy:12970 was REQUIRED; ChildExecutorService.groovy:19 and :266.

---

## Aggregate alert fails 'PRR score calculating / 500' with iROR + SMQ mining and no event selection -> ROR_A keeps the NULL-SMQ group, so ML_INFO PEC count exceeds PRR_FULL_DATA   <!-- learned:iror-smq-all-events-null-smq-pec-breaks-prr-subgroup -->
_Learned from ISSUE-6 · 2026-11-20 · confidence 1.00 · route human-approved in ticket chat_

**Applies when:** An aggregate alert fails with 'Alert got failed while PRR score calculating. Unexpected status: 500' while other alerts' PRR calls succeed; especially SMQ/Data Mining by SMQ alerts with iROR enabled and no event/event-group selection.

The ror_prr service (getRorPrrSubgrps) returns 500 when PRR_FULL_DATA_<exec> has fewer rows than (SUBGROUPS+1) * TOTAL_PEC_COUNT from PVS_PRR_ROR_ML_INFO_<exec>. TOTAL_PEC_COUNT is a FULL OUTER JOIN of PRR_FULL_DATA and ROR_FULL_DATA, so any ROR-only PEC breaks it. Failed runs keep their mart tables: compare ML_INFO TOTAL_PEC_COUNT with COUNT(DISTINCT base_id||meddra_pt_code) in PRR_FULL_DATA and list ROR_FULL_DATA rows missing from PRR. In the iROR path (pkg_prr_pvs.p_ror_a_create) ROR_A groups PRR_BASE_ROR without a NULL filter; for SMQ alerts with no event list, cases matching no SMQ have NULL SMQ_PARENT and become PT '-' (NULL||'-'||NULL) with the division-by-zero defaults 3.99/9.99/1.99, while the PRR side drops NULLs via equality joins. Use pvs_logging (run_id = exec id) to read the exact dynamic SQL that ran.

**Evidence (ISSUE-6):** custom-formal 20-Nov-2026 exec 40826 (config 38059) and 40627: ML_INFO 238 vs PRR_FULL_DATA 237 PECs; ROR_COUNTS_40826 row (6363, NULL, NULL, 3.99, 9.99, 1.99); ROR_A_40826 (NULL, NULL, 6363, a=90); PRR_BASE_ROR_40826 506 NULL-SMQ rows; pvs_app_db release_7.6 PKG_PRR_PVS_BODY.SQL p_ror_a_create ~2273.

---

## Batch ETL stuck 'Running' with ETL_STATUS NULL -> PVCC auth failure returns empty 200   <!-- learned:batch-etl-running-null-status-pvcc-auth-empty-200 -->
_Learned from PVS-99969 · 2026-11-20 · confidence 0.78 · route B_

**Applies when:** A ticket says Batch Lot ETL shows Running for a long time and PVS_BS_APP_BATCH_LOT_STATUS has ETL_STATUS NULL with an ETL_START_DATE, and pvs_logging has no p_pvs_bs_* run for those ids

Control Panel Run ETL stamps etl_start_date on every NULL-status lot, then posts each lot to PVCC /pvcc/api/runEtl. When PVCC's token check fails, EtlController returns null (HTTP 200, empty body), which PVS used to treat as success. The lots keep ETL_STATUS NULL with a start date, getETLStatus shows RUNNING, and Run ETL is hidden permanently. The recovery is ETL_START_DATE=NULL with status left NULL; never COMPLETED, because only NULL-status lots are runnable.

**Evidence (PVS-99969):** PVS-99969: screenshot lots 531/551/552 start 02-APR-2026 10:31:01, status NULL; pvcc-api EtlController.java:39-51 returns null on auth failure; BatchRestService.runEtlForRemainingApiBatchLot pre-fix; ApiControlPanelController.getETLStatus NULL -> RUNNING

---

## PV Admin edit to a JSON config's key order/removed key ignored until restart -> plugin merges into Holders.config   <!-- learned:pv-admin-json-key-order-frozen-by-config-merge -->
_Learned from PVS-63949 · 2026-11-20 · confidence 0.72 · route B_

**Applies when:** A ticket says re-ordering or deleting entries in a PV Admin JSON config has no effect (or only after restart), while editing values inside entries works.

pv-dynamicConfigUpdater applies an Org-level PV Admin JSON save by merging a ConfigObject into Holders.config. NavigableMap/ConfigObject merge updates values in place, so keys keep their first-load position and keys removed by the admin are never dropped (tenant-level Map values are put whole and are not affected). Any feature that reads meaning from JSON key order, or from a key's absence, via Holders.config only reflects the boot value. Read the stored value (AppConfigMartService.readValues) or encode order in a list.

**Evidence (PVS-63949):** PVS-63949: tester 06-Aug-2026 exports (image-20260806-120308/120838); SignalExportColumnOrderSpec 'observed 06-Aug case' with a real PropertySourcesConfig.merge keeps otherDefaultFields first; UtilService.setPropertyForTenant doc + javap of ApplicationConfigService.processSqlConfigRow (parseText -> ConfigObject.put -> merge).

---

## Old backlog ticket's UI entry point no longer exists -> check git log -S for its removal   <!-- learned:old-ticket-ui-entry-point-removed-by-story -->
_Learned from PVS-34910 · 2026-11-20 · confidence 0.88 · route B_

**Applies when:** The ticket was reported on 6.0 or earlier and its steps go through a popup or button you cannot find wired up on the current branch.

Backlog tickets from 2023 or earlier may describe UI that a later story removed (e.g. PVS-54684 in 6.1 removed calendar create options, flags and Save Case Series). Before fixing, grep for the GSP template/element id and run git log -S '<element id>'. If the template exists but is never rendered or opened, the flow is gone by design. Patching it (as PR #19207 did) ships dead code.

**Evidence (PVS-34910):** PVS-34910: _createEventModal.gsp is not rendered anywhere; 82c6dcf9b1 removed $('#createEventModal').modal() and both g:render lines; KB line 'Calendar widget options ... are removed (PVS-54684, v6.1)'.

---

## pvs-ng Clear Filters empties a stacked count filter box but the grid stays filtered -> SDK clears the stack column, not its hidden children   <!-- learned:pvs-ng-clear-filters-stacked-column-search-left-on-children -->
_Learned from PVS-107496 · 2026-11-20 · confidence 0.88 · route A_

**Applies when:** A pvs-ng ticket says a column filter box is cleared (Clear Filters/Reset) but the grid stays filtered, especially for stacked count columns (New/Cum).

In pvs-ng grids, stacked columns (New/Cum pairs) are built by ui-sdk's datatable.stackColumn.js. The real columns stay as hidden columns with _stackedParent, and the visible stack column has data:null. The basic filter searches the hidden children by name, but ui-sdk DtTableService.clearAllFilters clears search on _stackedParent. The input is cleared via updateBasicFilterModel, yet the reload still sends columns[].search.value on the children. Any stacked-column filter reset bug should be checked against which column index actually holds the search.

**Evidence (PVS-107496):** PVS-107496: ui-sdk 7.6.0-beta23 rxlogix-ui-sdk-datatable.mjs:415-427 vs :876-885; stackColumn.js processStackedColumns; headless Chrome replay with dataTables 2.3.2 (HEAD 2 rows, fixed 8 rows).

---

## pvs-ng row action allowed for users GSP blocks -> Angular port ORs in reviewer-access flags   <!-- learned:pvs-ng-permission-rule-broadened-vs-gsp -->
_Learned from PVS-107452 · 2026-11-20 · confidence 0.88 · route A_

**Applies when:** A ticket says a pvs-ng alert-details action (undo, disposition, assignment) is enabled for a non-admin user when it should be greyed out, while the GSP screen behaved correctly

pvs-ng alert-details row actions re-implement GSP permission checks in components (e.g. ActionDropdownComponent.hasUndoPermission). The Angular port of undo added '|| hasAggReviewerAccess || hasSingleReviewerAccess' to the GSP rule 'isAdmin || dispPerformedBy === currUserName'. Every reviewer has one of those flags, so the ownership check never applied. The backend revertDisposition has no ownership check, so the UI flag is the only gate. When pvs-ng allows something GSP denies, compare the component's condition with the GSP JS condition first.

**Evidence (PVS-107452):** PVS-107452: action-dropdown.component.ts:153 vs single_case_alert_details.js:818; case_history 7860348 UNDO_ACTION by pvsauto110 of pvsauto37's change 7656146

---

## IMP Events substring filter finds nothing -> typed text converted token-wise to codes ('null,null')   <!-- learned:imp-events-text-filter-code-conversion-breaks-substrings -->
_Learned from PVS-107438 · 2026-11-20 · confidence 0.90 · route A_

**Applies when:** A ticket says an IMP Events (or other code->label column) column filter works for Equals/whole values but not for Contains/Ends With on a substring of the displayed value.

AGG_ALERT.IMP_EVENTS stores lowercase codes (dme,ime,sm,ei) while the grid and suggestion list show tenant abbreviations upper-cased. AlertService.criteriaConditions used to run the user's text through convertImpEventsToDbValues, which maps only whole abbreviations; any fragment becomes the literal 'null', so Contains/Ends With silently match nothing and the negated operators never exclude. Search the 'Values for field' / criteriaConditions('impEvents',...) log lines, and compare against impEventsGroupMatchSql (the display expression used by row grouping).

**Evidence (PVS-107438):** PVS-107438: AH-BQA exec config 165, Pruritus imp_events='dme,ime,sm'; logged criteriaConditions('impEvents','CONTAINS',"E,IM"); HEAD SQL replay ilike '%null,null%' = 0 rows; AlertService.convertImpEventsToDbValues and buildPatternForImpEvents.

---

## System Health 'X is not configured for the User Profile' on an upgraded env -> new usergroup.profiles key absent from stored PV Admin JSON   <!-- learned:user-profile-precheck-key-missing-from-upgraded-usergroup-pr -->
_Learned from PVS-107414 · 2026-11-20 · confidence 0.85 · route A_

**Applies when:** System Health User Profile row reports a profile field not configured on an upgraded env; compare VW_ADMIN_APP_CONFIG usergroup.profiles keys with application_4.groovy

UserProfile rows are rebuilt from the stored usergroup.profiles JSON (BootstrapService.generateProfilingData/normalizedProfileConfig). Keys added later to application_4.groovy/installer xlsx (e.g. aggregateAlertTemplate) never reach upgraded envs, so the profile field stays NULL and the PreCheckService User Profile row fails. Fields need a code default in normalizedProfileConfig (as applyNonValidQueryDefaults does).

**Evidence (PVS-107414):** PVS-107414: custom-formal user_profile id 40 aggregate_alert_template NULL; stored JSON lacks the key; e51c8fcafb + f56ac372db

---

## pvs-ng new disposition missing from filters after bulk change -> popover close during Apply To All resets selectedDisposition   <!-- learned:pvs-ng-popover-close-resets-selected-disposition-before-moda -->
_Learned from PVS-105825 · 2026-11-20 · confidence 0.80 · route A_

**Applies when:** A pvs-ng ticket says rows changed to an open disposition disappear (filtered out) after refresh or reload, especially only for bulk/multi-select changes or in automation, while single-row manual tests pass.

DispositionComponent popovers use autoClose 'outside', so any click in an NgbModal opened from the popover flow (Apply To All, closed-signal confirm) fires (hidden)=onPopoverClose, which resets selectedDisposition to the current disposition. Code that reads selectedDisposition after an await (newDispName for filter bookkeeping) then gets the OLD disposition, so the new open disposition is never added to the session disposition filters and its rows vanish after refresh. Take the name from the target disposition argument.

**Evidence (PVS-105825):** PVS-105825: 75freshsiab-bqa 20-Nov 06:02:15 bulk RR->RNP exec 39590, reload SQL dispId in (578); disposition.component.ts handleDispositionUpdate awaits confirmModeSelection; onPopoverClose; rejection screenshot shows popover gone after the modal radio click.

---

## pvs-ng message/loader shows only after the next click -> app is zoneless since bootstrapApplication; subscription sets fields without markForCheck   <!-- learned:pvs-ng-zoneless-bootstrap-subscription-state-not-rendered -->
_Learned from PVS-102302 · 2026-11-20 · confidence 0.80 · route A_

**Applies when:** A pvs-ng ticket says a banner/alert/loader/grid state appears only after the user clicks or moves the mouse, or a spinner never clears although the API returned.

Since 77d5a72d (PVS-101040), pvs-ng boots with bootstrapApplication and has no provideZoneChangeDetection. On Angular 22 that defaults to zoneless (NoopNgZone), even though zone.js is still in the polyfills and components declare ChangeDetectionStrategy.Eager. Plain field changes made in subscribe/setTimeout/service Subject callbacks do not redraw until a template event (click) happens. Fix the component that owns the template with cdr.markForCheck(), not the component that publishes the event: detectChanges on a modal does not refresh the shell. Test with provideZonelessChangeDetection + autoDetectChanges + whenStable.

**Evidence (PVS-102302):** PVS-102302: 20-Nov screenshots + log (add succeeded 09:02:06 UTC, banner only after click); pvs-shell.component.ts addCasetext$ subscription; Angular core _internalCreateApplication -> provideZonelessChangeDetectionInternal; same fix shape as PVS-106714 e59b23f1.

---

## Shared view invisible to others / 'View name or filter name already available' -> same-named shared view already reaches a recipient   <!-- learned:pvs-ng-save-as-view-drops-duplicate-share-warning -->
_Learned from PVS-104755 · 2026-11-23 · confidence 0.85 · route A_

**Applies when:** A ticket says a shared view is not visible to other users, or saving or sharing a view with a particular name errors with 'View name or filter name already available.'

isViewFilterSharingAllowed blocks sharing when any recipient (owner or shared user, groups expanded) already has another user's same-named view of the same alertType. Save As still saves the view, unshared, and returns the warning in resultMsg of a SUCCESS response. pvs-ng's Save As ignores that message, so the view looks shared but is not. Edit returns it as an error. propagateViews shares the Dashboard copy anyway. Query view_instance by name with share_with_*_view and user_group_mapping before calling it a bug.

**Evidence (PVS-104755):** PVS-104755: siabformal views 7239749 (pvsauto106, shared with 6 users in group 15282) vs 9200490 (unshared) and 9200496 (Dashboard, shared); ViewInstanceService.groovy:2395/443/1779; save-edit-view.component.ts saveView subscribe.

---

## Integrated alert's FAERS/VAERS/VigiBase leg mined for the wrong period while its label is right -> hidden integrated rconfig kept an old date range type   <!-- learned:integrated-external-config-stale-daterange-enum -->
_Learned from PVS-103425 · 2026-11-23 · confidence 0.85 · route A_

**Applies when:** A ticket says FAERS/VAERS/VigiBase counts or case series in an integrated alert do not match the shown external date range, especially after a re-import or a change of date range type. Compare date_rng_enum of the child rconfig and its hidden integrated rconfig, and read the p_mains TO_DATE values logged for the external master run id.

Each integrated aggregate alert has hidden rconfig rows (integrated_configuration_id = child id, selected_datasource = faers/vaers/vigibase). The external leg's mining dates come from that row's ALERT_DATE_RANGE through getReportStartAndEndDate, which ignores the stored absolutes for relative types (LAST_X_*) and counts back from now (nextRunDate is null). The external-source label (ex_rconfig faers_date_range) is computed separately from the latest load, so it looks right. Before PVS-103425, refreshing an existing hidden row copied the absolutes but kept its old date_rng_enum.

**Evidence (PVS-103425):** PVS-103425 fdr-custom: rconfig 23 CUSTOM vs rconfig 24 LAST_X_YEARS with Q1 2026 absolutes; run 232347 p_mains 01-01-2025..31-12-2025; MasterExecutorService.createIntegratedConfigurations:2372

---

## Carried-forward category missing from filters/suggestions after re-run -> SQL scopes pvs_alert_tag by its own exec_config_id   <!-- learned:carried-forward-alert-tag-keeps-source-exec-id -->
_Learned from PVS-103328 · 2026-11-23 · confidence 0.88 · route A_

**Applies when:** A ticket says categories shown in the grid are missing from a column-filter suggestion list or filter results after a re-run (any alert type); grep the SQL for t.exec_config_id / pat.exec_config_id.

On re-run, ArchiveService.moveAlertTagDataFromArchive clones alert-level categories (PvsAlertTag) onto the new alerts and keeps execConfigId of the run where they were added. Any SQL that scopes pvs_alert_tag rows with t.exec_config_id = <viewed execution> silently drops them while the grid (which joins by alert) still shows them. Scope through the alert row (alias.exec_configuration_id / the *_alert_tags join) instead. Fixed this way for ICR (PVS-100948) and Aggregate suggestion/LIKE filter (PVS-103328). Re-stamping the copies instead changes 'Current Period Category' semantics.

**Evidence (PVS-103328):** PVS-103328: fdr-custom exec 229447 tags 18210574/18210575 exec_config_id=225254; AlertService.generateSuggestion:6884 and buildLikeTagSqlForAggregate; SQL replay old ['Action Taken With Drug'] vs new adds 'Infant (A)', 'Additional Drug Information (A)'.

---

## Adhoc aggregate grid value differs from export or old GSP -> toRestDto drifted from toDto/toDtoWithVisibleColumns   <!-- learned:adhoc-agg-three-dto-builders-drift -->
_Learned from PVS-103275 · 2026-11-23 · confidence 0.80 · route A_

**Applies when:** A pvs-ng adhoc/on-demand aggregate grid shows a value (0, raw number, blank) that the export or old GSP formats differently, or that should be masked for DMV/iROR/datasource reasons.

AggregateOnDemandAlert has three row builders. toDto is used by the old GSP and has no column list. toDtoWithVisibleColumns is used by exports with visibleColumnList. toRestDto is used by the pvs-ng grid, because listByExecutedConfig sends selectedFields and requiredFields is non-empty. Display rules added to one builder are often missing from the others (e.g. the DMV/iROR '-' mask was only in toDto and toDtoWithVisibleColumns). When a pvs-ng adhoc aggregate grid shows a raw value where the export or GSP shows '-', compare toRestDto's fieldLoaderMap with the other two builders.

**Evidence (PVS-103275):** PVS-103275: AggregateOnDemandAlertService.fetchValuesForAggregatedReport branch at ~line 829-835; AggregateOnDemandAlert.toDto:214 and toDtoWithVisibleColumns:1127 had checkRoR, toRestDto fieldLoaderMap did not; fdr-custom exec 226282 ror 0.0.

---

## pvs-ng number column filter ignores 0 / 0.0 → truthiness on term:0 in ui-sdk and AlertService   <!-- learned:pvs-ng-number-filter-zero-term-dropped -->
_Learned from PVS-101780 · 2026-11-23 · confidence 0.70 · route B_

**Applies when:** A ticket says a pvs-ng column filter works for other numbers but not for 0 or 0.0 (scores, counts, sub-group columns)

The ui-sdk NUMBER filter uses input type=number, so a typed 0/0.0 is sent as JSON number 0. ui-sdk applyFilter (!values[0]) resets the filter when all suggestions are ticked, and pvsignal AlertService.getAdvancedColumnFilterMap ('term && ...') and SuggestionService.mergeColumnRules treat 0 as no term. Any column filter bug that hits only value 0 is this, not the column's SQL.

**Evidence (PVS-101780):** PVS-101780: ui-sdk 7.6.0-beta23 rxlogix-ui-sdk-datatable.mjs:2174 and :2251-2256; AlertService.getAdvancedColumnFilterMap term checks; AlertServiceNumericZeroTermColumnFilterSpec

---

## pvs-ng column filter gives 0/wrong rows after 'Add to current filter' then another filter -> one global flag vs per-column entries   <!-- learned:pvs-ng-add-to-current-flag-global-vs-per-column-entries -->
_Learned from PVS-101757 · 2026-11-23 · confidence 0.80 · route A_

**Applies when:** A pvs-ng grid column filter returns 0 or too many rows only after 'Add to current filter' was used and another filter was applied; compare advancedColumnFilter entries per column with the request's addToCurrentFilter in the suggestion-request log lines.

ui-sdk PVDataTableService keeps appended entries in filterModel[column] but sets the single addToCurrentFilter flag from the last popup's checkbox (updateFilterModel 'this.addToCurrentFilter = !!data.AddTCFilter'). The backend (AlertService.resolveKeyword / combineAddToCurrentFilterNotEqualInclusion) used that flag for all columns, so mixed exclusion+inclusion columns were ANDed (0 rows), and a true flag ORed single-entry 'search + untick' columns. Since PVS-101757 the flag is worked out per column (more than one entry = add-to-current) via the addToCurrent marker from getAdvancedColumnFilterMap.

**Evidence (PVS-101757):** PVS-101757: fdr-custom 2026-06-23 18:09:27 config 187742 model [exclude 3, term 'abscess', exclude Aggression] with addToCurrentFilter=false; ui-sdk beta23 rxlogix-ui-sdk-datatable.mjs:380-388; AlertService.resolveColumnAddToCurrentFilter.

---

## Column filter vs advanced filter LAST WEEK disagree (often only on Sundays) -> Postgres date_trunc Monday week vs RelativeDateConverter Sunday week   <!-- learned:column-vs-advanced-filter-relative-week-start -->
_Learned from PVS-101708 · 2026-11-23 · confidence 0.88 · route A_

**Applies when:** A ticket says an advanced filter and a column-level filter on the same date field (Last Modified, Last Disposition Date, receipt/locked/creation date) return different PECs for a relative operator; check the weekday and the date it was reported.

Relative date operators are implemented twice. The pvs-ng column filter path (AlertService.advancedColumnDateFilterClosure) uses Postgres date math in the user's timezone, and date_trunc('week') starts weeks on Monday. The advanced filter (criteriaConditionsDate -> RelativeDateConverter) uses Java Calendar in UTC with Sunday-start weeks and whole calendar periods for LAST_X_*. Results differ whenever the windows differ: LAST/NEXT_WEEK on Sundays, LAST_X_* always, and near midnight because of the timezone.

**Evidence (PVS-101708):** PVS-101708: fdr-custom exec 184307 on Sunday 2026-06-21, old column LAST_WEEK 0 rows vs advanced 183; AlertService.groovy:1493-1496 vs RelativeDateConverter.groovy:82-117.

---

## Spotfire Report/Filter Criteria row blank or wrong -> check the job XML first; the rows come from PVA's F_REPORT_CRITERIA procedure   <!-- learned:spotfire-report-criteria-built-by-pva-f-report-criteria -->
_Learned from PVS-101101 · 2026-11-23 · confidence 0.80 · route A_

**Applies when:** A ticket says a value in the Spotfire analysis file's Report/Filter Criteria tab is blank or wrong, especially after a PVS change to SpotfireService.generatePVSAlertCriteria was already merged and the ticket was rejected.

The Report/Filter Criteria tab of a PVS-generated FAERS/VAERS/VigiBase Spotfire file is the data table F_REPORT_CRITERIA. The template loads it through an information link to an Oracle procedure (e.g. PVS_SF_FAERS_CSTM_FOR.F_REPORT_CRITERIA) that takes PI_PVR_CRITERIA (PVS's PVSCRITERIA) and PI_ANALYSIS_FILE_NAME and returns a fixed row list. PVS only supplies the inputs. Read pvs_web_app.spotfire_job_instances.job_content for the file: if the value is in PVSCRITERIA or the parameters, the gap is in the PVA/Spotfire procedure or template, not PVS. Spotfire library items can be inspected read-only via the spotfire source (lib_items + lib_data, gzip-compressed).

**Evidence (PVS-101101):** PVS-101101: custom-formal spotfire_job_instances 8063694 contains ##File_Name## while the tester's screenshot shows File Name blank; Drug Template 2b18750a... F_REPORT_CRITERIA -> info link 7e2d1b39... -> procedure e648ca32... PVS_SF_FAERS_CSTM_FOR.F_REPORT_CRITERIA (PI_PVR_CRITERIA, PI_ANALYSIS_FILE_NAME).

---

## AWS hierarchy alert stuck Scheduled after data load -> PKG_CACHE_ALERT_DATA query-name lookup fails on duplicate PVR query names   <!-- learned:aws-hierarchy-alert-scheduled-cache-query-name-lookup -->
_Learned from PVS-101005 · 2026-11-23 · confidence 0.75 · route B_

**Applies when:** A hierarchy/master-template aggregate alert on an AWS env stays Scheduled while the data-load emails say success and output.json shows only the DATALOAD entry.

On AWS, master-template (hierarchy) aggregate alerts run only when output/output.json has SCORES.<scoresConfigId> and COUNTS.<countsConfigId> = SUCCESS (AggregateExecutorService.isMiningAlertReadyForExecution, which swallows the NPE and returns false). Those entries come from pvs_app_db PKG_CACHE_ALERT_DATA.p_cache_alert_data, which for every cached config resolves PV Admin query names (disproportionality scores, non-valid) with a single-row SELECT id FROM super_query WHERE name=... INTO. Two live queries with the same name raise ORA-01422 (7.0.1.x) or ORA-20001 (7.6) and abort caching, so the alert waits forever. PVR's getQueryByName instead silently returns an arbitrary match.

**Evidence (PVS-101005):** PVS-101005: EMA UAT console output.json (only DATALOAD, 'Cannot get property 23 on null object'); pvs_app_db PKG_CACHE_ALERT_DATA_BODY.SQL release_7.0.1:738 / release_7.6:741-753; EMR cache jobs 23/24 succeeded after the duplicate 'PVS ROR criteria' query was deleted.

---

## pvs-ng secondary (detailed) view values shift/blank after an inline update -> SDK child row skips empty columns, so data-col-index is a filtered position   <!-- learned:pvs-ng-secondary-child-row-filtered-index -->
_Learned from PVS-100782 · 2026-11-23 · confidence 0.88 · route A_

**Applies when:** A pvs-ng ticket says secondary/detailed-view values disappear or show another field's value after disposition/assignment/category/comment changes, especially when it only reproduces on some PECs or envs.

ui-sdk formatChildRow renders only secondaryViewColumns with a non-empty value and numbers data-col-index within that filtered list; it also writes data-col-key=col.data. Any pvs-ng code that maps child-row cells back with secondaryViewColumns[data-col-index] is misaligned by one for every empty earlier column, so cells take their predecessor's value and custom cells (StackedCellComponent counts) are wiped. Columns whose data is a dotted path (exe0.* previous period) also need a nested lookup when re-rendered. Resolve by data-col-key.

**Evidence (PVS-100782):** PVS-100782: fdr-custom video 08-May 12:29 IST (E='Abhay Goel', New Ser='0.289', HLT=DSS value after the change); ui-sdk beta15 rxlogix-ui-sdk-datatable.mjs:3670-3710; alert-details.component.ts getColDefForPairEl.

---

## ADMC/aggregate caching fails with 'AND ()' in PVS_DD_TEMP -> REPORT_*_FLG config selectable but missing COUNT_CONDITION   <!-- learned:admc-caching-and-empty-count-condition-report-flg -->
_Learned from PVS-100744 · 2026-11-23 · confidence 0.85 · route A_

**Applies when:** A ticket says ADMC/PAHA or aggregate caching failed and the DB team quotes a PVS_DD_TEMP SQL with 'AND ()'. Query PVI_PVD_MART_51_QA.APP_CONFIG (application_name 'PVA-DB', config_key LIKE 'REPORT%FLG') for rows with SELECTABLE=1 and no COUNT_CONDITION (DBMS_LOB.INSTR).

PKG_CACHE_ALERT_DATA (pvs_app_db) builds the count-flag CASE expressions of PVS_DD_TEMP_<counts config> from every PVA-DB APP_CONFIG REPORT_%_FLG row with CONFIGURABLE=1 and SELECTABLE=1, pasting COUNT_CONDITION (and JOIN_CLAUSE) verbatim. A row in the pre-7.1 JSON shape (no COUNT_CONDITION/JOIN_CLAUSE) is harmless while SELECTABLE=0 but produces 'CASE WHEN A.CUMM_FLAG = 1 AND () ...' as soon as it is selectable. pvsignal only reads these rows. The fix is config (add the keys) plus PL/SQL hardening, never pvsignal code.

**Evidence (PVS-100744):** PVS-100744: nonsiab-71formal REPORT_HCP_FLG id 852; backups APP_CONFIG_BKP_12MAR2025/APP_CONFIG_MIG in the old shape with SELECTABLE=0; pvs_app_db release_7.1.1 PKG_CACHE_ALERT_DATA_BODY.SQL:3536-3560.

---

## Product/Event Group 'already exists' in Product Dictionary -> PVR DictionaryGroupService.save, not pvsignal ProductGroup   <!-- learned:dictionary-group-save-duplicate-check-in-pvr -->
_Learned from PVS-100572 · 2026-11-23 · confidence 0.85 · route B_

**Applies when:** A ticket reports a Product/Event Group create/update error ('already exists', permission) from the Product Dictionary modal on alert/signal screens.

Product Dictionary New/Update Group saves go pv-dictionary DictionaryGroupController.saveData -> REST to PVR /reports/public/api/dictionaryGroup/save. The name-uniqueness check is in pvreports DictionaryGroupService.save (findBy...GroupName...AndTypeAndIsDeleted), so the error is PVR's. pvsignal's ProductGroup domain/ProductGroupController is a separate legacy screen. Fixes to dictionary-group naming/sharing belong in pvreports.

**Evidence (PVS-100572):** PVS-100572: pv-dictionary DictionaryGroupService.save:36-41 REST only; pvreports origin/release_7.6 DictionaryGroupService.groovy:134 unscoped lookup; rejected pvsignal PR #20048 edited ProductGroup.groovy.

---

## ICR export count 0 / differs from grid under a column filter -> export used the GORM criteria path, not the grid's dynamic SQL   <!-- learned:icr-export-filter-engine-gorm-vs-grid-sql -->
_Learned from PVS-99776 · 2026-11-23 · confidence 0.72 · route A_

**Applies when:** An ICR export (Detection Summary, case list) shows 0 or wrong cases only when a grid filter is applied, while the grid itself is right; check which log line the export thread wrote and whether the env build contains af44d25315/2f7b24e1d6

ICR (single-case) grids filter through dynamic SQL (getAlertFilterCountAndListICR -> simplifyMap/tagSql). The older export id lookup AlertService.getAlertFilterIdList -> generateAlertList is a GORM-criteria path built for aggregate grids and silently drops or breaks ICR column filters (no error logged, empty list, Case Count 0). In the server log the two are easy to tell apart: grid/dynamic path logs 'sql Query:', GORM path logs 'Generating alert list started/Ended'. On release_7.6 the Detection Summary export calls getAlertFilterIdListICR (2f7b24e1d6, PVS-103158). A ticket rejected on an older build may already be fixed by that routing, not by its own RCA.

**Evidence (PVS-99776):** PVS-99776: fdr-custom 2026-07-29 09:39:18 and 2026-08-06 10:13:36/10:15:30 export threads logged 'Generating alert list' while the grid logged 'sql Query'; SingleCaseAlertRestController.groovy:1149 now calls getAlertFilterIdListICR; replayed tag SQL returns 4 cases for exec 215558

---

## SOC filter drops SMQ/JADER rows -> values with no SOC abbreviation map entry are stored raw   <!-- learned:soc-filter-unmapped-raw-values-smq-jader -->
_Learned from PVS-98540 · 2026-11-23 · confidence 0.80 · route A_

**Applies when:** A ticket says an SOC filter, suggestion list or export is wrong only for SMQ, JADER/Japanese or 'undefined' SOC values, or only on the dashboard where such rows mix with normal ones.

agg_alert.soc stores MedDRA SOC abbreviations, but SMQ alerts store 'SMQ', JADER alerts store Japanese SOC names and empty SOCs store 'undefined'; none of these is in dataObjectService.getAbbreviationMap() (pvr_md_soc, English). Any SOC filter or lookup that only keeps values that resolve through the map silently drops these rows. Keep unmatched values as stored and OR a raw-column match for text operators.

**Evidence (PVS-98540):** PVS-98540: custom-formal agg_alert soc='SMQ' 9,161 rows, Japanese 65,150, 'undefined' 159; AlertService.criteriaConditions SOC branches; replay EQUALS Card;SMQ 17,692 vs 26,853.

---

## Category added/deleted but grid or popup disagrees for some PECs -> duplicate GlobalProductEvent from parallel aggregate runs   <!-- learned:gpe-duplicates-from-parallel-createalert-transaction -->
_Learned from PVS-98325 · 2026-11-23 · confidence 0.78 · route A_

**Applies when:** A ticket says a global category is missing from the Categories pop-up, or an added category is not visible on the aggregate grid, only for some PECs and only on certain alerts.

Aggregate GPE creation (fetchNewProductEvent + batch insert) ran inside createAlert's single long @Transactional, so two overlapping executions on the same product each inserted their own GPE rows and the later run linked its alerts to its own (higher) copy. PVS-101577's lowest-id resolution cannot fix that run, because at link time it only sees its own uncommitted row. Category save/delete uses the lowest id, so tags go to a GPE the alert never reads. Check with GROUP BY (product_event_comb, product_key_id, event_key_id) HAVING count(*)>1 and join the high ids to agg_alert.global_identity_id to find the execution; ex_rconfig date_created/last_updated show the overlap.

**Evidence (PVS-98325):** PVS-98325: custom-formal execs 30183/30184 (3-Nov-2026, overlapping), 4496 duplicate groups, all 30184 agg_alert rows on high ids (Pruritus 5949455 vs lowest 5943479); AggregateCaseAlertService.createAlert:220-222 at release_7.6 6f267bb9e0.

---

## Aggregate config option wrongly enabled after datasource change -> PVS-84180 made #adhocRun fire change   <!-- learned:pvs-84180-adhocrun-trigger-exposes-legacy-handlers -->
_Learned from PVS-97942 · 2026-11-23 · confidence 0.85 · route B_

**Applies when:** A 7.1+/7.6 ticket says an Aggregate configuration checkbox or field becomes enabled or reset when a second data source is selected, and the tester says it worked in 7.0.

Since a23dcff39e (PVS-84180, 7.1.2+), common_alert_utils.js disableAdhocRun() unchecks Adhoc Run and calls $adhocRun.trigger('change') on every multi-datasource selection. Legacy #adhocRun listeners in aggregateCaseAlert/create.gsp and edit.gsp, and in configurationCommon.js, were written for user clicks only and now also run on datasource changes, so a weak precondition in them becomes a visible bug. A typical one is product-selected truthiness on '[]', which pv-dictionary writes when the dictionary closes empty. Look at the #adhocRun listeners first, not the datasource handler.

**Evidence (PVS-97942):** PVS-97942: create.gsp adhocRun handler (productSelection || productGroupSelection) with '[]'; a23dcff39e absent from release_7.0.1.5, present in 7.1.2/7.1.4/7.6; headless replay HEAD enabled vs fixed disabled.

---

## Tenant switch reverts / 409 tenantMismatch with cookieTenantId stuck -> PVS and PVR write the shared tenant cookie on different domains   <!-- learned:mt-tenant-cookie-domain-mismatch-across-apps -->
_Learned from PVS-107713 · 2026-11-23 · confidence 0.75 · route A_

**Applies when:** A 7.6 MT ticket says tenant switching shows errors, reverts to another tenant, or works only after clearing the cache; the logs show 'Tenant mismatch detected' with the same cookieTenantId across several switches

current-tenant-id<-envName> is shared by PVS, PVR, PV-Admin and PV-Triage. If PVS rxlogix.request.cookie.domainName differs from the other apps' cookie domain (e.g. .rxlogix.com vs dv.rxlogix.com), the browser keeps two cookies with the same name and path and sends the older one first. MiscUtil.getCookie takes the first, so PVS never sees its own switch: every AJAX call gets 409 tenantMismatch (generic 'Something went wrong' toasts) and the next page load switches back. Clearing cookies 'fixes' it temporarily. Compare the cookie-domain keys across apps in VW_ADMIN_APP_CONFIG before changing code.

**Evidence (PVS-107713):** PVS-107713: 75freshsiab-bqa log 22-Nov 20:28-20:31 userId=10720 cookieTenantId=9999999 for clientTenantId 3/4/303; VW_ADMIN_APP_CONFIG PVS domainName '.rxlogix.com' vs PVR/PV-ADMIN 'dv.rxlogix.com'; MiscUtil.getCookie first-match and writeTenantCookie

---

## Field selection change leaks to other alerts/versions/tabs -> unsaved columns live on the shared ViewInstance.tempColumnSeq   <!-- learned:pvs-ng-unsaved-field-selection-stored-on-shared-view -->
_Learned from PVS-107695 · 2026-11-23 · confidence 0.80 · route A_

**Applies when:** A ticket says columns added or removed in one alert, archived version or tab show up in another alert, version or user without saving the view.

pvs-ng field selection (Apply/tick) calls viewInstanceRest/updateViewColumnInfo with only viewId; the backend stores the unsaved column list in ViewInstance.tempColumnSeq on the shared view row (System Views have user_id NULL, so tenant-wide). viewColumnInfo, grid and export read tempColumnSeq ?: columnSeq for every alert, version and user on that view. pvs-ng discards only on window beforeunload, so SPA navigation and other tabs keep seeing the change; GSP got discard on every page change.

**Evidence (PVS-107695):** PVS-107695: ah-bqa 22-Nov 07:12:45 updateViewColumnInfo viewId 7929 (System View, user_id NULL) from archived run 380; latest run 381's panel listed IMP Events; ViewInstanceService.groovy:621-625 and 173-175; alert-details-tools.component.ts:91-97

---

## Integrated FAERS New(F)=Cum(F) or wrong period -> FAERS leg has no latest-load override, unlike VAERS/VigiBase   <!-- learned:integrated-faers-leg-dates-only-from-hidden-config -->
_Learned from PVS-107479 · 2026-11-23 · confidence 0.80 · route B_

**Applies when:** A ticket says FAERS (F) counts in an integrated alert are cumulative, zero, or for the wrong period while VAERS/VigiBase legs are fine; compare the hidden faers rconfig's date_rng_enum and absolutes with the main alert's.

In integrated aggregate alerts, the VAERS and VigiBase legs replace their dates with the latest load at mining time (isIntegratedVaers/isIntegratedVigibase in SqlGenerationService.initializeAlertGtts and initiateAggregateDataMining); only Cumulative is honoured. The FAERS leg has no such override: it mines exactly the hidden FAERS rconfig's ALERT_DATE_RANGE via getReportStartAndEndDate. Any mismatch between that row's enum and the main alert's (stale CUSTOM => 1900 start; relative enum => window counted back from now) shows up only in FAERS, while the FAERS label is computed separately and looks right.

**Evidence (PVS-107479):** PVS-107479: FAERS exec 1547 REPORT_START_DATE 01-01-1900 / END 30-06-2026; ReportExecutorService.groovy:396-411 pre-fix; SqlGenerationService.groovy:2005-2039 overrides only VAERS/VigiBase.

---

## Select2 option configured disabled still looks enabled -> page-scoped color !important on .select2-results__option hides the aria-disabled grey   <!-- learned:select2-disabled-option-grey-overridden-by-scoped-color -->
_Learned from PVS-106664 · 2026-11-23 · confidence 0.80 · route A_

**Applies when:** A ticket says a codelist value configured as disabled in PV Admin is 'not greyed out' in a Select2 dropdown on a GSP screen, especially in Signal Management.

GSP screens that converted a native select to Select2 (e.g. PVS-87997 for the Signal Workflow Log) sometimes added '#container .select2-results__option { color:#000 !important }'. That beats Select2's '[aria-disabled=true]{color:#999}', so disabled options render like enabled ones even though Select2 still blocks selecting them. Before rewriting disable logic, compare computed colours of aria-disabled options. Separately, disableOptions in validated_signal_create.js disables by option value, so codelist entries sharing a name are disabled together.

**Evidence (PVS-106664):** PVS-106664: pvs_app_css.css:3970 (c17d8e5299); headless replay with ui-6.0-JDK11-M24 select2 4.0.13: aria-disabled options rgb(0,0,0) at HEAD, rgb(153,153,153) after adding the [aria-disabled=true] rule.

---

## Signal created with Due In shows no 'Due Date added' activity -> Validation Date step already set actualDueDate, so the equal-date gate skips it   <!-- learned:signal-creation-due-date-activity-equal-date-gate -->
_Learned from PVS-106656 · 2026-11-23 · confidence 0.85 · route A_

**Applies when:** A signal ticket says a Workflow Log Due Date row exists but no matching Activities entry, especially at creation or right after a Validation Date or start-point change.

Signal Summary creation (saveValidatedSignal) saves the Validation Date history first; its trailing calculateDueIn sets actualDueDate. The following Due Date history is saved with createdDate = that same date, and saveSignalStatusHistory only builds a Due Date activity when previousDate1 (current actualDueDate) != createDate. So any Due Date write made after the due date is already computed gets the Workflow Log row but no activity. Alert-created signals suppress the activity on purpose (notCreated; the code comment cites PVS-69988, the flag came from PVS-72951), so check which creation path a ticket uses.

**Evidence (PVS-106656):** PVS-106656: 71formal signal 22212070 row 22212093 vs activities 22212085/22212087; ValidatedSignalService.groovy:4221-4231 and 6395/6527 on release_7.1.3.4.

---

## EVDAS case list empty with no app error -> p_evdas_drill_down swallowed it into evdas_excp   <!-- learned:evdas-drill-down-errors-in-evdas-excp-product-group-path -->
_Learned from PVS-104303 · 2026-11-23 · confidence 0.88 · route A_

**Applies when:** An EVDAS or integrated pva,eudra drill-down case list is empty with no ERROR in the app log; query evdas_excp in the eudra source by alert name and time, and check whether the p_evdas_drill_down log line has a productGroupId.

p_evdas_drill_down catches every exception, inserts it into the EVDAS schema table evdas_excp, and returns without opening the cursor, so PVS logs nothing and shows 'No data available'. When pi_prd_grp_id is set (integrated alerts or EVDAS configs with a product group), the procedure ignores PVS's pi_substance and re-reads INGREDIENT_NAME from VIEW_<PVR_FILTER_DICT product-group KEY_ID>_PRODUCT_LINK. That value is spliced into the dynamic SQL unescaped, so pvsignal-side escaping cannot help on that path.

**Evidence (PVS-104303):** PVS-104303: 71formal evdas_excp ORA-00920 at line 115 for PVS-104303-Integ-01 (productGroupId 3088800) while PVS-104303-EV (productGroupId null) worked; all_source P_EVDAS_DRILL_DOWN lines 48-53 and 101.

---

## GSP grid state (filters) leaks across runs only when child/detail rows are open -> DataTables 2 throttled save on row().child().show()   <!-- learned:dt2-child-row-show-resaves-state-after-clear -->
_Learned from PVS-97384 · 2026-11-23 · confidence 0.82 · route B_

**Applies when:** A GSP grid restores a filter, page or sort it should not, only when a detailed, abstract or child-row view is on, and the grid has stateSave:true plus state.clear() in drawCallback.

DataTables 2.0.8 (ui jar vendorUi/datatables/2.0.8) saves state from row().child().show() through a 500 ms throttled _fnSaveState, both immediately and on a trailing timer. GSP grids that keep stateSave:true but call state.clear() in drawCallback to avoid persisting state get the full state, including column filters, written back whenever they open child rows (abstract or detailed view). The key is DataTables_<tableId>_<location.pathname>, so it leaks to every page on that path, such as other alert runs. Block it at load (stateLoadParams returning false) rather than reordering the clear.

**Evidence (PVS-97384):** PVS-97384: literature_details.js:685/701-704; replay HEAD and PR #18748 leak 'Article B', fixed does not; datatables.min.js ue(...)->ge(n) with ge=$.util.throttle(Gt,500).

---

## Product-level count 0 but case in dynamic drill-down -> execution keeps lowest prod_rec_num, dynamic path checks all   <!-- learned:configurable-count-lowest-prod-rec-num-vs-dynamic-drilldown -->
_Learned from PVS-96936 · 2026-11-23 · confidence 0.70 · route B_

**Applies when:** A ticket says a +RC/+DC or other product-level configurable count is 0 or lower while the dynamic drill-down lists the case, and the case has several C_PROD_IDENTIFICATION rows with the same prod_id_resolved.

PKG_PVS_CASE_DRILL_DOWN (pvs_app_db) reduces each case/PT/ae_rec_num to the lowest prod_rec_num (ROW_NUMBER ... ORDER BY prod_rec_num ASC, rn = 1) before evaluating configurable COUNT_CONDITIONs on product-level decode tables (e.g. C_PROD_AE_MATRIX rechallenge/dechallenge). The dynamic case-series path evaluates COUNT_CONDITION on every prod_rec_num. A case with duplicate prod_id_resolved rows whose decode values differ is therefore excluded from the count but shown in the dynamic drill-down. The origin is PL/SQL, not pvsignal.

**Evidence (PVS-96936):** PVS-96936: EMA case 10003989687 prod 135466, prod_rec_num 10031479124 (rechallenge NULL) vs 128/129 (rechallenge 1); pvs_app_db release_7.6 PKG_PVS_CASE_DRILL_DOWN_BODY.SQL ~2015-2040 vs ~2755-2766.

---

## pvs-ng Field Selection label wrong/duplicated -> ViewInstanceService.viewColumnInfoList, not fetchFieldsSpecification   <!-- learned:pvs-ng-field-selection-labels-from-viewcolumninfo-not-grid-s -->
_Learned from PVS-95575 · 2026-11-23 · confidence 0.82 · route B_

**Applies when:** A ticket asks for a different or clearer label in the pvs-ng Field Selection panel only, or reports duplicate labels there (e.g. 'A' actions vs 'A' aValue score).

pvs-ng Field Selection chip labels come from viewInstanceRest/viewColumnInfo (ViewInstanceService.viewColumnInfoList). For aggregate views, applyCurrentLabels re-applies AGG_RPT_FIELD_MAPPING DISPLAY on every read, and so do the grid/export column maps (fetchSelectedColumnsList, getViewColumnMap(viewInstance)). A selector-only label can be set after applyCurrentLabels in viewColumnInfoList without touching the grid header (fetchFieldsSpecification title) or exports. Changing DISPLAY in the mart changes every surface.

**Evidence (PVS-95575):** PVS-95575: ViewInstanceService.groovy:194-205 and 3897-3928; defaultAggregateField_SAFETY.sql actions/aValue both 'A'; ui-sdk columns-panel collectHidden searches the label substring.

---

## Executed literature Alert Criteria missing a field shown in 6.x -> PVS-92475 moved the 'i' icon to the isExecuted branch of view.gsp   <!-- learned:literature-executed-view-branch-drops-config-fields -->
_Learned from PVS-95092 · 2026-11-23 · confidence 0.80 · route B_

**Applies when:** A literature alert ticket says a field is missing from the 'i' icon / Alert Criteria screen on 7.x but present in 6.x or on the configuration view.

literatureAlert/view.gsp has two branches: configuration (else) and executed (isExecuted, used only by viewExecutedConfig). Until PVS-92475 the details-page 'i' icon opened view (the configuration branch). It now opens viewExecutedConfig, whose branch renders fewer fields (originally no relative X, no Start/End for relative ranges). A 'value shown in 6.x but missing on the 7.x criteria screen' report is often a field the executed branch never rendered, not a wrong comparison.

**Evidence (PVS-95092):** PVS-95092: origin/release_6.2.3 details.gsp:117 links to view; commit 2c95d69a37 switched it to viewExecutedConfig; view.gsp executed branch lines 132-155 lacked relativeDateRangeValue.

---

## Wrong OOB PV Admin value on a fresh setup -> installer form defaultValue, not APP_CONFIG workbook   <!-- learned:fresh-install-default-from-installer-xml-not-app-config-work -->
_Learned from PVS-94890 · 2026-11-23 · confidence 0.72 · route A_

**Applies when:** A ticket says a PV Admin config is wrong 'OOB / on a fresh environment / as per CSD', especially after a workbook-only fix was rejected

On a fresh install, PV Signal config keys listed in installer-artifacts/Installer_XML/configPropertiesFieldDetails.xml (each <fields> has a configKey) take the installer form's defaultValue, which is persisted at install and overrides APP_CONFIG_PVS.csv / the HH/AH xlsx. If a fresh-setup default is wrong while the workbook is right, fix the installer field default in both the unzipped XML and Installer_XML.zip. The two drift (7 other boolean keys disagree on release_7.6).

**Evidence (PVS-94890):** PVS-94890: DSS_ENABLE_AUTOPROPOSED/PVS_DSS_ENABLED defaultValue=true vs workbook false; 7.6 fresh MT screenshot Auto-propose=true; precedent PVS-104409 helpUrl

---

## GSP date field shows 'Invalid date' after manual entry -> Fuel UX picker defaults to MM/DD/YYYY while focusout parses day-first   <!-- learned:fuelux-datepicker-default-l-format-vs-day-first-focusout -->
_Learned from PVS-94568 · 2026-11-23 · confidence 0.82 · route B_

**Applies when:** A GSP screen with a Fuel UX .datepicker input reports 'Invalid date', or day/month swapped, after typing a date, especially when the input also has a focusout handler calling newSetDefaultDisplayDateFormat.

Fuel UX 3.17.1 datepicker (vendorUi/fuelux) uses momentConfig {culture:'en', format:'L'} (MM/DD/YYYY) when none is given; its change handler (fires before focusout in Chrome) reparses the typed text with that format plus a new Date() fallback and writes it back as MM/DD/YYYY. A focusout handler using newSetDefaultDisplayDateFormat (DATE_TEMPLATES, day-first) then gets 'Invalid date' or a day/month swap. Setting only momentConfig.format=DD-MMM-YYYY is not enough: lenient moment parsing corrupts DD/MM/YYYY inputs (20/01/2022 -> 20-Jan-2001). Pass parseDate/formatDate options built on DATE_TEMPLATES.

**Evidence (PVS-94568):** PVS-94568: validated_signal_charts.js initializeDatePickersForEdit (no momentConfig) + focusout at lines 35-48; fuelux-3.17.1.min.js parseDate/formatDate/momentConfig defaults; headless replay HEAD vs PR #21379 vs fix.

---

## pvs-ng aggregate/adhoc/ADMC column filter value missing or not filtering -> SuggestionService.processResults + AlertService.buildAdvancedColumnFilterOutput (not ...ForICR)   <!-- learned:pvs-ng-agg-column-filter-two-builders-suggestion-vs-filter -->
_Learned from PVS-94463 · 2026-11-23 · confidence 0.62 · route B_

**Applies when:** A ticket says an aggregate/adhoc/ADMC grid filter popup is missing a value (blank, 'Is Empty', null) or a ticked suggestion returns 0 rows while ICR behaves correctly.

pvs-ng column filter popups for Aggregate, Adhoc Aggregate and ADMC get values from */fetchSuggestionList -> SuggestionService.process*SuggestionRequest -> AlertService.generateSuggestion(ForADMC), then processResults formats them (null -> [:] -> dropped). Ticked values are translated by AlertService.buildAdvancedColumnFilterOutput. ICR uses buildAdvancedColumnFilterOutputForICR and dynamic SQL instead, so a fix in one builder does not reach the other grid (PR #18619 changed the ICR builder for an aggregate ticket and was reverted).

**Evidence (PVS-94463):** PVS-94463: SuggestionService.processResults ~line 510, AlertService.buildAdvancedColumnFilterOutput ~8904 vs buildAdvancedColumnFilterOutputForICR ~8668 (IS_EMPTY conversion only in the ICR builder and for tags); generateSuggestion order(field, asc) puts NULLs last.

---

## Product/User assignment update not atomic -> PKG_USER_VIEW_RESOLVE procs COMMIT inside the app's pva transaction   <!-- learned:pva-user-view-procs-commit-inside-app-transaction -->
_Learned from PVS-93303 · 2026-11-23 · confidence 0.72 · route B_

**Applies when:** A Product Assignment ticket reports intermittent save/update errors, duplicate or partial assignments, or a proposed fix relies on transaction rollback or row locking in ProductAssignmentService.

ProductAssignmentService update/delete paths call pkg_user_view_resolve.p_delete_user_asgnmt_data (and p_process_bulk_user_data) through new Sql(dataSource_pva) on the same connection, and those procs COMMIT. Anything the app does before the call is committed mid-method, and pessimistic locks (domain.lock / SELECT FOR UPDATE) are released at that point. A server-side lock or rollback-based fix for concurrent product-assignment edits does not hold unless the PL/SQL commit is removed. Guard duplicate submits on the client and treat server-side serialization as a pvs_app_db change.

**Evidence (PVS-93303):** PVS-93303: pvs_app_db PKG_USER_VIEW_RESOLVE_BODY.SQL:470-506 (p_delete_user_asgnmt_data ... COMMIT), ProductAssignmentService.callProcToDeleteUserViewAssignment (new Sql(dataSource_pva)), called from deleteProductViewAssignment inside updateAssignmentForProductView's pva withTransaction

---

## Product Dictionary substance search slow on MT env -> SUBSTANCES full scan on an unshrunk segment, not app code   <!-- learned:product-dictionary-search-slow-substances-segment-not-shrunk -->
_Learned from PVS-107714 · 2026-11-24 · confidence 0.80 · route A_

**Applies when:** A ticket reports a slow Product Dictionary / product browser search on a multi-tenant env, especially after a DB cleanup was declared done.

Safety DB Product Dictionary search runs one query (DISP_VIEW_200, owned by PVR_DB_APP over PVD_MART SUBSTANCES with VPD tenant policy) with a leading-wildcard name LIKE, so only the tenant-led PK_SUBSTANCES helps. Poor clustering from multi-tenant copies flips large tenants to a full scan. Deleting inactive-tenant rows does not shorten that scan unless the segment is shrunk (blocks stayed 228,151 after 24.5M->6.4M rows). Compare all_tables.blocks before and after cleanup, and app time vs v$sql elapsed, before suspecting app code.

**Evidence (PVS-107714):** PVS-107714: pva v$sql d1fq0dx05cbfr; PVD_MART_SRC_IND.SUBSTANCES num_rows 6,428,547, blocks 228,151, PK_SUBSTANCES clustering_factor 5,423,970 (23-Nov stats); tester 12 s vs DB 10.58 s/exec.

---

## Audit Log detail shows an internal field (Deleted, flags) -> RULE_HIDE_PROPERTY in pvsignal auditLogConfig.json, not the domain ignore list   <!-- learned:audit-detail-internal-field-hide-via-auditlogconfig-json -->
_Learned from PVS-107688 · 2026-11-24 · confidence 0.85 · route A_

**Applies when:** A ticket says an Audit Log detail page shows an internal/back-end field (Deleted, Is Deleted, ids, flags) that is not on the entity's UI.

The audit-logging plugin stores every non-blank property on insert. pvsignal hides fields per entity name (audit_log.entity_name) through RULE_HIDE_PROPERTY in grails-app/conf/auditLogConfig.json, applied when the page is displayed (HidePropertyRule, order 2, before the PropertyChangeRule labels, so use the raw property name). Adding isDeleted to the domain's auditable ignore list instead would break soft-delete detection: onPreUpdate filters dirty properties by the ignore list before checking deleteKey, so no Record Deleted entry would be written. DELETE entries never render their child rows (AuditTrailService.fetchAuditTrailChildrenTableData), so hiding a field only affects Record Created/Updated. The display-time hide also cleans up rows already stored.

**Evidence (PVS-107688):** PVS-107688: ah-bqa audit_child_log isDeleted INSERT rows for 17 entities; RxAuditLogListener.groovy:412-450 (ignore filter before the deleteKey check), AuditTrailService.groovy:261 (DELETE returns blank); AuditLogDeletedFlagDisplaySpec.

---

## Adhoc ICR/aggregate bulk Categories popup empty or missing categories -> fetchCommonCategories adhoc-run gate on udNumber1   <!-- learned:adhoc-bulk-categories-adhocrun-gate-udnumber1-zero -->
_Learned from PVS-107683 · 2026-11-24 · confidence 0.85 · route A_

**Applies when:** A bulk (multi-select) Categories popup on an adhoc alert shows fewer or no categories than the single-case popup or the scheduled alert; check the existingRows execConfigId in the 'json content received' log line of CommonTagRestController.

CommonTagService.fetchCommonCategories (bulk popup, more than one alertId) filters on-demand category rows by ExecutedConfiguration.get(udNumber1).adhocRun (PVS-39004, meant for Aggregate adhoc). ICR category rows saved from pvs-ng carry udNumber1 0, because ICR row DTOs have no exConfigId and the popup sends execConfigId null. So any execution-based filter on ICR categories drops them all, while the single-case path (getQualAlertCategories) shows them.

**Evidence (PVS-107683):** PVS-107683: BQA 21-Nov 16:15/16:23 saves with execConfigId:null on alerts 33256/33255, read back as execConfigId:0; CommonTagService.groovy:1079-1090 pre-fix

---

## Duplicate product business rules -> PVS-97248 limits product reservation to enabled rules; enable toggle must recheck   <!-- learned:business-rule-product-dup-only-enabled-toggle-unchecked -->
_Learned from PVS-107505 · 2026-11-24 · confidence 0.78 · route A_

**Applies when:** A 7.6 ticket says two product business rules (or any per-product exclusive config) share a product without an error, especially when the tester toggled Status in between

Since PVS-97248 (7.6), BusinessConfigurationController.saveBusinessConfiguration reserves products only for effectively enabled rules (enabledRulesFor). A product rule can be created while its twin is disabled and reach the enabled state later through toggleEnable, which did not compare products. Check the audit_child_log 'enabled' transitions to see which path made the duplicate effective. Products may sit under dictionary key '5' (device model number), which the level 1-4 name lookup misses.

**Evidence (PVS-107505):** PVS-107505: BQA rules 7836010/7892631 enabled 20-Nov 07:39:49/53 via Status toggle; BusinessConfigurationController toggleEnable pre-fix had no product check; line 121 comment 'Products are reserved only by rules that are effectively enabled'

---

## pvs-ng export ignores a 0 basic column filter that the grid honours -> truthy check in prepateExportPayload   <!-- learned:pvs-ng-export-filterlist-truthy-drops-zero -->
_Learned from PVS-107492 · 2026-11-24 · confidence 0.85 · route A_

**Applies when:** An export or Generate Report from a pvs-ng alert grid ignores a basic column filter (often value 0) that the grid applies, or the criteria sheet's Column Level Filter is blank.

The pvs-ng grid request stringifies column search values (alert-details-handler searchValueReplacer), but the export/report payload builders (prepateExportPayload in 6 components plus generate-modal) build filterList with `if (column.search?.value)`. The ui-sdk number filter stores typed numbers via parseFloat, so a 0 filter is dropped from exports only: blank 'Column Level Filter' and unfiltered rows. Backend export services reuse the grid's filter path, so the fix belongs in pvs-ng (isBasicFilterApplied).

**Evidence (PVS-107492):** PVS-107492: ah-bqa 20-Nov 04:47:48 exportReport config 165; aggregate-case-details.component.ts:154; AggregateCaseAlertExportService.groovy:241-288 uses getAlertFilterCountAndListForRest.

---

## ICR grid hangs/500 'Could not roll back Hibernate transaction' on Current Period Category -> tagsCurrentRun config subquery is an unbounded tag x alert join   <!-- learned:icr-current-period-category-unbounded-tag-join-sql-path -->
_Learned from PVS-107404 · 2026-11-24 · confidence 0.88 · route A_

**Applies when:** An ICR/adhoc/archived grid filter or export on a category-type field takes about 120s and fails with 'Could not roll back Hibernate transaction' in listByExecutedConfig

The ICR dynamic-SQL grid (getAlertFilterCountAndListICR) builds Current Period Category through AlertService.generateSqlForCurrentRun. At HEAD it used APP_CONFIG advancedFilter.sqlRestrictionAliasTagMap.tagsCurrentRun, whose subQueryAlert joins pvs_alert_tag to single_case_alert on exec_config_id only (tags x alerts per run, across all runs). PVS-100952 fixed only the GORM twin (generateSqlRestrictionCurrentRunSql). When the connection closes at 120s, the surface error is 'Could not roll back Hibernate transaction' / 'This connection has been closed', not a timeout. Any run limit must follow callingScreenSql: cumulative mode spans execConfigIdList, and dashboard/EDA/triggered screens span all runs.

**Evidence (PVS-107404):** PVS-107404: custom-formal 18-Nov 09:44-10:37 x4; sum of tags x alerts = 388,658,086; HEAD subquery 00:05:38 vs bounded 0.006s for exec 39600

---

## pvs-ng grid cell shows stale popover/ellipsis after an inline update -> cell state computed only in ngOnInit since PVS-96647   <!-- learned:pvs-ng-cell-state-stale-after-inplace-rowdata-patch -->
_Learned from PVS-107328 · 2026-11-24 · confidence 0.88 · route A_

**Applies when:** A pvs-ng ticket says a cell's popover, '...' or derived display is wrong or blank right after an inline save but correct after refresh, and 'not replicable in the lower version'

Since PVS-96647/PVS-98748, inline updates (categories, assigned-to, comments, disposition) no longer reload the aggregate/ICR grid: alert-details.component.ts applyRowFieldUpdates assigns componentRef.instance.rowData on the existing custom-cell component. Any cell state derived in ngOnInit (popover section flags, EllipsisMultilineDirective's one-shot IntersectionObserver overflow check) stays at its pre-update value until a page reload. Fix by deriving that state in a rowData setter or computed signal and re-running the directive's measurement after render.

**Evidence (PVS-107328):** PVS-107328: ah-bqa pvs_alert_tag rows for alert 214 saved 17-Nov 08:35:46 UTC; alert-details.component.ts:1048-1064; alert-tags.component.ts populateCategoriesTypes only in ngOnInit pre-fix

---

## FAERS Case Details slow for minutes -> FAERS PVD mart ETL rebuilding CASE_DETAILS_* on the shared FAERSDB   <!-- learned:faers-case-details-slow-during-pvd-mart-etl -->
_Learned from PVS-107003 · 2026-11-24 · confidence 0.75 · route A_

**Applies when:** A ticket reports FAERS (or another public-source) Case Details or drill-down taking minutes on a shared public-source DB, especially at irregular times.

FAERS Case Details sections (pkg_module_case_details.p_dynamic_case_details in the client FAERS schema, e.g. FAERS_71_CUSTOM_FORMAL) read PVD_MART_FAERS_DEV.CASE_DETAILS_* through synonyms. The FAERS PVD mart ETL rebuilds those tables and gathers their stats on the same FAERSDB instance over many hours, so Case Details slows to minutes during the ETL. Check PVD_STAGE_FAERS_DEV.PVR_ETL_LOG (LOG_DT is TIMESTAMP WITH TZ in UTC). It logs only stats, merge and CDR steps, so a table's build happens in the gap before its P_GATHER_STATISTICS START. Map each slow section to its table via case_details_field_mapping.TGT_TABLE_NAME.

**Evidence (PVS-107003):** PVS-107003: run 746 active 10-Nov 16:20 to 12-Nov 16:32 UTC, covering both slow windows; FAERS_71_CUSTOM_FORMAL synonyms CASE_DETAILS_* -> PVD_MART_FAERS_DEV; Event Information -> CASE_DETAILS_EVENT, Product Information -> CASE_DETAILS_PRODUCT.

---

## GSP edit Update shows no validation error, page fails -> dirty bound instance flushed by topNav dashboard transaction   <!-- learned:gsp-update-rerender-dirty-instance-flushed-by-topnav-transac -->
_Learned from PVS-106028 · 2026-11-24 · confidence 0.82 · route A_

**Applies when:** A configuration edit screen reports 'no error message and value not saved' for invalid input (special characters, size) while the Create screen shows the error; grep the log for 'Validation error whilst flushing entity' under 'Error applying layout : main'.

On 7.6, every GSP page layout renders _topNav.gsp, which calls DashboardService.getAllDashboardsForUser -> resolveDefaultDashboard in a transaction. Its commit flushes the OSIV session. An update() action that bindData's onto a persistent domain and re-renders 'edit' on a validation failure without discard() has the dirty instance re-validated in onPreUpdate during that flush. The result is 'Error applying layout : main' caused by 'Validation error whilst flushing entity', so no validation message is shown and nothing is saved. Fix: discard() on every re-render path after bindData.

**Evidence (PVS-106028):** PVS-106028: devmt 2026-11-19 18:26:36 stack: ValidationException <- flushBeforeTransactionCompletion <- DashboardService.resolveDefaultDashboard <- topNav_gsp:55; DispositionController.update render at line 274 without discard.

---

## 'where, X =' missing on GSP alert view -> viewScheduler.js hides it unless #dateRangeValueRelative is present   <!-- learned:gsp-view-relative-x-needs-hidden-daterangevaluerelative-inpu -->
_Learned from PVS-105975 · 2026-11-24 · confidence 0.85 · route A_

**Applies when:** A ticket says the X value of a Last X Days/Weeks/Months/Years range is missing on a GSP view/viewExecutedConfig page, or a fix adding the X div 'did not work'.

Alert view GSPs that include app/pvs/configuration/viewScheduler.js have #relativeDateRangeValueX hidden on load; it is shown only if a hidden input #dateRangeValueRelative exists whose value (the DateRangeEnum name) contains 'x'. Adding just the 'where, X =' div (as PR #21730 did) renders server-side but stays invisible. Check the deployed build for an existing fix before patching: ab886d4194 already did this for the literature executed view.

**Evidence (PVS-105975):** PVS-105975: viewScheduler.js:3-30; literatureAlert/view.gsp:131-157 at release_7.6 (ab886d4194); PR #21730 diff lacks the hidden input; env ex_literature_date_range 3610973 LAST_X_DAYS 7.

---

## GSP grid has no horizontal scroller / right-hand columns missing -> responsive:true with DataTables Responsive CSS not loaded   <!-- learned:gsp-datatables-responsive-true-hides-columns-no-scroller -->
_Learned from PVS-105757 · 2026-11-24 · confidence 0.85 · route A_

**Applies when:** A GSP list/config screen reports a missing horizontal scroller or cut-off right-hand columns, often after new columns were added, or columns appear as a bullet list under a row after clicking the first cell.

The ui jar's DataTables 2.0.8 bundle includes Responsive 3.0.3, but its dtr-control CSS is not loaded in pvsignal. Any GSP grid initialised with responsive:true hides the columns that don't fit (table gets 'dtr-inline collapsed') instead of overflowing the .dt-layout-table overflow-x:auto host. The result is no scroller and an invisible click-the-first-cell details row. Setting responsive:false restores the scroller. Before treating a rejection as a failed fix, check the fix commit is in the deployed build.

**Evidence (PVS-105757):** PVS-105757: signal_workflow.js:96/:154; headless replay at 1366px with ui-7.6.0-M1 datatables 2.0.8, HEAD collapsed Display/Status/Action vs fixed scrollWidth 1472 > 1228; PR #21166 never merged into deployed 18dd3247bd.

---

## Audit entry missing a field set via customAuditProperties -> writeAuditRecords filters custom keys by auditableProperties   <!-- learned:custom-audit-key-dropped-unless-in-auditableproperties -->
_Learned from PVS-105508 · 2026-11-24 · confidence 0.82 · route A_

**Applies when:** A ticket says an alert's audit entry lacks a change that was made (signal link, category, tag), or a fix that adds a customAuditProperties key 'does not show up'

RxAuditLogListener appends appendAuditLogCustomProperties output after the dirty-property filter, but writeAuditRecords then drops every key (custom ones included) that is not in the domain's static auditable.auditableProperties. Domains with an explicit whitelist (SingleCaseAlert, AggregateCaseAlert and archived twins) silently discard any new custom audit key until it is added there. Associations written from the other side or by batch SQL (VALIDATED_*_ALERTS) never make the alert's collection dirty, so they must be audited as a custom property and whitelisted.

**Evidence (PVS-105508):** PVS-105508: Rxlogix-Audit-Logging RxAuditLogListener.groovy:432-441 (custom append) and writeAuditRecords (~line 589, isPropertyAuditable filter); BQA audit 7161532/7161566 justification-only for case 268335 with three linked signals

---

## Audit Log Field Name ignores tenant relabel -> plugin PropertyChangeRule reads Org Holders.config only; 'code:' is not evaluated there   <!-- learned:audit-field-label-holders-config-needs-tenant-in-plugin-rule -->
_Learned from PVS-105450 · 2026-11-24 · confidence 0.72 · route B_

**Applies when:** A 7.6 ticket says an Audit Log Field Name shows the default/Org label instead of a label relabelled in PV Admin for a tenant, while the screen itself shows the new label.

auditLogConfig.json RULE_CHANGE_PROPERTY values of the form 'Holders.config.<key>' are resolved by audit-logging PropertyChangeRule.changeProperty. Before the fix that read only the Org key, so 7.6 tenant overrides (tenant_<id>.<key>, as written by UtilService.setPropertyForTenant) never reached the Audit Log Field Name. Fix in the plugin using AuditTrail.tenantId (display time, so old rows are corrected too). 'code:' prefixes are evaluated only by IdToTextMappingRule (values), so a 'code:' mapping under RULE_CHANGE_PROPERTY renders the literal string.

**Evidence (PVS-105450):** PVS-105450: Rxlogix-Audit-Logging PropertyChangeRule.groovy changeProperty (Holders.config.getProperty only) vs IdToTextMappingRule.groovy:53-54 (only place CODE_RULE_PREFIX is evaluated); pvsignal UtilService.groovy:184-191; PR #21731 used code: under RULE_CHANGE_PROPERTY.

---

## Blank checkbox in aggregate/ADMC suggestion list -> map '' to null in showSuggestionValues, don't filter   <!-- learned:suggestion-blank-must-map-to-null-not-be-dropped -->
_Learned from PVS-103878 · 2026-11-24 · confidence 0.70 · route A_

**Applies when:** A ticket reports an empty or blank checkbox, or a missing 'Is Empty', in a pvs-ng aggregate, adhoc or ADMC column-filter popup, especially for columns stored as '' (e.g. imp_events).

Since PVS-94463, SuggestionService.processResults (blankAsEmpty) turns null/whitespace values of aggregate, adhoc and ADMC text columns into one 'Is Empty' option, while formatDefault still renders '' as a blank, ticked checkbox if it reaches it unconverted. Post-processing that drops blanks (findAll{it}) or SQL ne(field,'') (which also excludes NULL in Postgres) removes 'Is Empty' and leaves totals wrong. Map blanks to null in AlertService.showSuggestionValues instead.

**Evidence (PVS-103878):** PVS-103878: custom-formal adhoc_data_mining_alert.imp_events '' in 2020/2370 rows (config 37205); SuggestionService.groovy formatDefault ~846 and processResults ~530; AlertService.showSuggestionValues ~7724; PR #21733's ne(field,'') would drop PVS-94463's 'Is Empty'.

---

## Signal Safety Observations columns shifted -> GSP thead gated on label, review.js columns gated on enabled   <!-- learned:gsp-thead-vs-js-columns-gate-mismatch-signal-agg-review -->
_Learned from PVS-103723 · 2026-11-24 · confidence 0.85 · route A_

**Applies when:** A GSP grid ticket says data is 'misaligned' or 'under the wrong header' from some column onward, especially for signal Safety Observations or after a field was split or disabled.

The Aggregate Review Observations table (validatedSignal/includes/_aggregateReview.gsp) has a static GSP thead, while review.js create_aggregate_rule_table_columns builds the DataTables columns from labelConfigCopy (ENABLED). labelConfig holds DISPLAY labels. Any header cell gated on the label, any stacked header left over from a combined field (EB05/EB95 became separate eb05/eb95 rows), or any missing header makes the header count differ from the column count, so every value after it shifts one header. Count th against aoColumns before applying CSS alignment fixes.

**Evidence (PVS-103723):** PVS-103723: custom-formal PVR_DB_APP.AGG_RPT_FIELD_MAPPING eb05='EB05', eb95='EB95' both enabled; deployed 18dd3247bd header printed EB05 twice in one th (15 th vs 16 columns); PR #20484 (CSS only) rejected; AggregateReviewObservationsHeaderViewSpec.

---

## EVDAS Case Detail all sections empty -> ORA-28110 from EVDAS mart VPD policy, swallowed by getEvdasCaseInfoMap   <!-- learned:evdas-case-detail-empty-ora-28110-vpd-policy -->
_Learned from PVS-102935 · 2026-11-24 · confidence 0.85 · route A_

**Applies when:** An EVDAS (or other mart) Case Detail page shows every section and the version dropdown empty, while the drill-down list shows the case.

getEvdasCaseInfoMap catches every Throwable from p_case_details and returns empty section lists, so a DB-side failure looks like 'no data'. On 7.6 EVDAS marts the C_ tables carry VPD policies (PII_DATA_ENCRYPTION_POLICY). When the policy package is broken or mis-bound, p_case_details raises ORA-28110 and the page renders empty. Grep the reported day's log for 'CaseInfoService.*ORA-' and check all_policies on PVD_EVD_MART.C_IDENTIFICATION before suspecting column-label drift or PVS code.

**Evidence (PVS-102935):** PVS-102935: custom-formal 2026-08-03 11:50-11:51 UTC ORA-28110 PVD_EVD_VPD.PKG_MART_SECURITY at P_CASE_DETAILS line 13; all_policies now binds PVD_VPD.PKG_MART_SECURITY; CaseInfoService.groovy:1822-1890.

---

## Plugin-fix ticket rejected 'still not fixed' -> check the stack's line number against the fixed source   <!-- learned:rejected-retest-on-prefix-jar-check-stack-line -->
_Learned from PVS-102934 · 2026-11-24 · confidence 0.85 · route A_

**Applies when:** A ticket whose fix is a plugin version bump in pvsignal build.gradle was rejected, and the same exception class still appears in logs on the rejection day.

When a fix lives in a plugin jar (pv-dictionary, audit-logging) and the ticket is rejected, check the rejection-time stack trace's file:line against the fixed source. A line that matches only the pre-fix code means the environment was running the old jar (deployment lag), not that the fix failed. Then confirm the currently deployed build's plugin version contains the fix commit (git merge-base --is-ancestor in the plugin repo against the version-bump commit).

**Evidence (PVS-102934):** PVS-102934: 2026-10-09 10:46:53 UTC rejection stack at DictionaryGroupService.groovy:48 (pre-be5126e; the fixed call is at line 53). No occurrences after 2026-10-09 11:22. be5126e is an ancestor of the 7.6.0-PVS-M10 bump 64de907.

---

## DMV Paste/Import 'Validate Values' does nothing -> APP_CONFIG BS_n VALIDATABLE/DECODE_TABLE, then numeric decode values   <!-- learned:dmv-paste-validate-gated-by-app-config-validatable -->
_Learned from PVS-101660 · 2026-11-24 · confidence 0.70 · route A_

**Applies when:** A ticket says a Data Mining Variable's pasted/imported values are 'not validated', or the Validate Values button is inactive, on the alert configuration screen.

On 7.6 the aggregate DMV Paste/Import modal enables Validate Values only when the variable's APP_CONFIG BS_<n> JSON has VALIDATABLE='1' (application.js modalOpener reads #dmvDataValidatable). The legacy pvs_batch_signal_constants* tables are no longer read. ImportService.getDmvValidValues validates against that JSON's DECODE_TABLE/DECODE_COLUMN and returns nothing when they are blank. A validateValue 500 is only console-logged by copyPasteValues.js, so the user sees nothing. DB fixes that update only pvs_batch_signal_constants do not reach the running app.

**Evidence (PVS-101660):** PVS-101660: custom-formal APP_CONFIG PVA-DB BS_4 Years VALIDATABLE '0', DECODE_TABLE blank; 17-Jun ORA-00903 at ImportService.getDmvValidValues from the legacy row; PVS_YEAR_DMV_CONFIG.YEAR_FIRST_RECEIPT NUMBER broke replaceAll in getValidInvalidValues.

---

## Empty-grid wording differs between GSP grids -> DataTables zeroRecords vs emptyTable chosen by server recordsTotal   <!-- learned:datatables-zero-records-vs-empty-table-depends-on-server-tot -->
_Learned from PVS-107814 · 2026-11-25 · confidence 0.88 · route A_

**Applies when:** A ticket reports 'No matching records found' vs 'No data available in table' inconsistency, or a footer reading '(filtered from N total entries)' on an empty GSP grid.

DataTables shows language.zeroRecords ('No matching records found' by default) when recordsTotal>0 and recordsFiltered==0, and emptyTable when recordsTotal==0. PVS grids differ in how they compute recordsTotal: the Dashboard Alerts widget counts without the Select Users filter, while Aggregate/ICR review listConfig returns 0 totals on an empty page. Grids that do not override zeroRecords therefore show the default 'No matching records found'. The PVS convention is to set both to 'No data available in table' in the grid's language block.

**Evidence (PVS-107814):** PVS-107814: dashboard.min.js #assignedTriggeredAlerts language had only lengthMenu; SignalQueryHelper.getCountConfigurations:5867 passes [] as selected filter; AlertController.groovy:1197 empty guard; headless DT 2.0.8 replay.

---

## Config modal Edit/View 500 'Could not find which method X() to invoke' -> default param added to a 1-arg method broke a zero-arg caller   <!-- learned:groovy-default-param-makes-zero-arg-call-ambiguous -->
_Learned from PVS-107785 · 2026-11-25 · confidence 0.88 · route A_

**Applies when:** A log shows MethodSelectionException listing two overloads where one is the other plus a trailing parameter, often right after a 7.6 tenant-overlay change added a ConfigTenantState/tenant parameter to a toDto/getter.

Groovy lets a zero-argument call reach a one-parameter method by passing null. If someone then adds a defaulted second parameter (m(a, B b = null)), Groovy generates m(Object) and m(Object, B), and the zero-argument call fails at runtime with MethodSelectionException 'Could not find which method m() to invoke'. It still compiles. Fix the callers by passing the argument explicitly. Grep all callers of the changed method for bare m() calls.

**Evidence (PVS-107785):** PVS-107785: 0e7cec7fd6 changed Justification.toDto(timeZone) to toDto(timeZone, ConfigTenantState tenantState = null). JustificationController.edit:124 and view:112 called toDto() and failed 58 times on 75freshsiab-bqa on 2026-11-24.

---

## 7.6 EVDAS product-group lookups empty on config/report screens -> dataSource_eudra not in multiTenancy.datasources   <!-- learned:eudra-datasource-unwrapped-dict-grp-vpd-empty -->
_Learned from PVS-107718 · 2026-11-25 · confidence 0.80 · route A_

**Applies when:** An EVDAS or integrated (pva,eudra) screen shows a fallback value (today..today+10 date range, empty substance, 'Please upload evdas file first') while executed configs for the same product group are correct.

On 7.6 the EVDAS schema's DICT_GRP_* tables (behind VW_DICT_GRP_DATA) carry a fail-closed strict tenant VPD policy. Code that reads them via new Sql(dataSource_eudra) gets zero rows with no error, because dataSource_eudra was the one mart left out of multiTenancy.datasources (TenantAwareDataSourcePostProcessor). Alert execution still works because it reads through signalDataSourceService.getReportConnection(EUDRA), which stamps the tenant. If a screen fails but execution of the same group is correct, compare the connection paths before touching the lookup logic.

**Evidence (PVS-107718):** PVS-107718: 75freshsiab-bqa all_policies STRICT_DATA_POLICY on PVS_EVDAS_DB.DICT_GRP_DATA; startup log wraps all marts but eudra; ex_rconfig 43508 evdas_date_range '01-Mar-2018 - 31-Mar-2018' vs screen 22-Nov-2026..02-Dec-2026; AggregateCaseAlertController.groovy:4416-4432.

---

## Permission/visibility rejection 'still enabled for non-admin' -> check who actually acted (case_history.created_by + roles)   <!-- learned:rejection-retest-user-identity-check-case-history-created-by -->
_Learned from PVS-107452 · 2026-11-25 · confidence 0.85 · route A_

**Applies when:** A Code Rejected ticket about a button or menu item being enabled for a non-admin, where the fix is confirmed in the deployed bundle.

When a role- or ownership-gated UI fix (undo, edit, share) is rejected as 'still enabled for a non-admin', first find the action the tester performed (case_history / product_event_history created_by near the rejection time, and the 'User authenticated as' log lines on the request's exec thread). Then check that user's roles in pvusers_roles plus user_group_role through user_group_s. BQA automation accounts differ: pvsauto103 holds ROLE_ADMIN directly, while pvsauto108 and pvsauto110 are reviewer-only. A retest under an admin account shows the item enabled by design.

**Evidence (PVS-107452):** PVS-107452: 75freshsiab-bqa case_history 9114725 UNDO_ACTION by pvsauto103 (ROLE_ADMIN) at 2026-11-24 12:56:19 UTC, while the rejection comment named pvsauto108 (ROLE_SINGLE_CASE_REVIEWER); deployed chunk-C17YCcw2.js has the fixed hasUndoPermission.

---

## Rejected 'observed again' after a confirmed pvs-ng fix → the fix was lost in a later merge-conflict resolution   <!-- learned:pvs-ng-fix-lost-in-merge-conflict-check-history -->
_Learned from PVS-101783 · 2026-11-25 · confidence 0.90 · route A_

**Applies when:** A Code Rejected pvs-ng ticket whose earlier PR is MERGED and was confirmed 'working fine' by QA, but whose change is missing from the current template or code.

When a pvs-ng ticket that testers had confirmed fixed is reopened weeks later as 'observed again', check whether the fixed lines still exist at HEAD. Long-lived task branches (e.g. PVS-101040 guards-interceptors) merged release_7.6_dev in and resolved conflicts by taking their own side, silently reverting bug-fix attributes and the matching spec assertions. Find the dropping commit by checking each merge on the file's history against both parents.

**Evidence (PVS-101783):** PVS-101783: #1371 target=_blank confirmed 2026-09-07; ea067e3c (2026-09-10) parent2 has target, merge result does not; merged to release_7.6_dev via PR #1377 (14128f06, 2026-10-09).

---

## Data Analysis 'This content is blocked' -> PVS CSP frame-src misses the Spotfire iframe origin   <!-- learned:spotfire-iframe-content-blocked-csp-frame-src -->
_Learned from PVS-107755 · 2026-11-25 · confidence 0.62 · route A_

**Applies when:** A ticket says Spotfire / Data Analysis / Operational Reports show 'content is blocked' or a blank panel after a build containing PVS-105968.

Since PVS-105968 (a181be03b9), SecurityHeadersFilter sends a frame-src allow-list. Chrome's 'This content is blocked. Contact the site owner' on the Spotfire panel means PVS's own CSP refused the iframe; Spotfire's X-Frame-Options would instead show 'refused to connect'. Spotfire calls PVS /spotfire/rx_validate server-side as soon as it receives the iframe request, so a 'Server Url --------' log line from DataAnalysisController with no following 'The token to be validate is' line proves the browser blocked the frame. Compare the live CSP header's frame-src with the logged Server Url origin (scheme and port).

**Evidence (PVS-107755):** PVS-107755: nonsiab-71formal header frame-src http://sfwin-formal-bqacommon.dv.rxlogix.com:443 vs iframe https://…:443; rx_validate per open up to 19-Nov, none on 23-Nov; dummy-token probe logged rx_validate.

---

## pvs-ng save fails 'X cannot be blank' for read-only users -> disabled FormControl dropped from form.value   <!-- learned:pvs-ng-disabled-control-dropped-from-payload-vs-backend-guar -->
_Learned from PVS-105297 · 2026-11-25 · confidence 0.80 · route B_

**Applies when:** A pvs-ng save/update fails with a 'cannot be blank / required' message only for non-admin or shared-item users, while the field is visibly filled but greyed out.

pvs-ng forms disable controls for read-only cases (e.g. the View Manager View Name for a non-admin on a shared view). Payloads built from form.value silently omit disabled controls. Backend guards added later (PVS-101697 blank viewName in ViewInstanceRestController.updateView) then reject the request, even though the backend never uses that field for that user. Fix the payload with getRawValue(), not the guard.

**Evidence (PVS-105297):** PVS-105297: save-edit-view.component.ts:189-192 disables viewName; line 274 used viewForm.value.viewName; ViewInstanceRestController.groovy:64-73 returns app.label.view.name.blank; rejection screenshot 24-Nov on 71-nonsiab-formal.

---

## Export criteria sheet value wrong -> read it from audit_child_log (category EXPORT), before/after deploy   <!-- learned:export-criteria-sheet-values-in-audit-child-log -->
_Learned from PVS-107469 · 2026-11-26 · confidence 0.90 · route A_

**Applies when:** A ticket reports a wrong or duplicated value on an export's Criteria sheet (Sort Order, Filter, Column Level Filter, etc.)

Every alert export writes its criteria sheet rows (Sort Order, Filter, View, Column Level Filter...) to audit_log category 'EXPORT' with one audit_child_log row per label. The export request params themselves are not logged. Querying property_name = '<criteria label>' over time gives the exact value the tester saw and shows when a deploy changed it, without reproducing in the UI.

**Evidence (PVS-107469):** PVS-107469: ah-bqa audit_child_log 'Sort Order' 102171 = 'Comment: asc, CM-Comments: asc' (19-Nov) vs 'Attachment: asc' after the 24-Nov deploy of 18dd3247bd, which contains PVS-107474 2d52ab886f

---

## Spotfire SOM/AOM dropdown or widget empty on 7.6 -> pvs_web_app f_*_operational_* function uses pre-7.6 SYSTEM_CONFIG keys   <!-- learned:spotfire-som-functions-read-legacy-system-config-columns -->
_Learned from PVS-107341 · 2026-11-26 · confidence 0.90 · route A_

**Applies when:** A 7.6 Spotfire SOM/AOM report control or chart is empty while 7.1.x works, with no server error

7.6 (PVS-97133) made SYSTEM_CONFIG row-wise with camelCase config_key values (enableSignalWorkflow, enableAlertWorkflow, ...) and dropped the legacy columns. The Spotfire Signal/Alert Operational Metrics reports read pvs_web_app.f_signal_operational_* / f_alert_operational_* Postgres functions. These are not in the pvsignal repo, and one still filtered 'ENABLE_SIGNAL_WORKFLOW', which returns zero rows with no error. Dump the function with pg_get_functiondef and run it with --tenant <id> before looking at PVS code.

**Evidence (PVS-107341):** PVS-107341: f_signal_operational_workflow_config 0 rows for tenant 4; config_key 'enableSignalWorkflow' returns the row; migration 2026-07-31-system-config-row-wise.groovy

---

## ICR export field formatted correctly in 7.1 but raw in 7.6 -> template case_data_json columns skip generateValueForExport   <!-- learned:icr-template-export-columns-bypass-generatevalueforexport -->
_Learned from PVS-106757 · 2026-11-26 · confidence 0.82 · route B_

**Applies when:** A 7.6 ICR or adhoc ICR export shows raw or escaped values (HTML entities, codes, missing units) for a field that exported cleanly earlier, especially after 29-Oct-2026.

In getSingleCaseAlertListForExport, legacy SCA columns (sca row keys mapped through columnNames) are formatted by generateValueForExport (getPatientMedHist, HCP flag, med-error PTs, age units). Template fields (PVR javaVariables such as cprmConditionAll, from icrFields.rptMap) come from case_data_json in the visibleColumnsList loop and were copied verbatim. When a view switches from the legacy key to the template key (the PVS-97534 legacy-view upgrade), that field loses its export formatting. Look for the field's legacy formatter and route the template key through it.

**Evidence (PVS-106757):** PVS-106757: SingleCaseAlertService.groovy:3114 pre-fix caseData.put(col, caseDataJsonObj.get(col)); generateValueForExport case 'patientMedHist' -> getPatientMedHist; attachment showed &lt;b&gt;Historical Condition:&lt;/b&gt; Jaundice.

---

## ICR grid 'Requested unknown parameter analytic.*' -> fixed in backend by addNestedDataPaths (PVS-103045)   <!-- learned:icr-dotted-template-field-datatables-nested-path-pvs-103045 -->
_Learned from PVS-105876 · 2026-11-26 · confidence 0.85 · route B_

**Applies when:** A pvs-ng grid shows the DataTables 'Requested unknown parameter <dotted.key>' alert, especially for analytic.* template fields.

PVR/PVCM template fields have dotted javaVariables (analytic.*) that the ICR column spec uses as DataTables columns.data. DataTables reads the dots as a nested path. Since PVS-103045 (pvsignal e0df62b6c9), SingleCaseAlertRestService.addNestedDataPaths adds nested copies of dotted row keys in the ICR and adhoc ICR listByExecutedConfig. A new tn/4 warning on a dotted key means an endpoint that skips addNestedDataPaths or a build without e0df62b6c9; don't re-fix by escaping dots in pvs-ng.

**Evidence (PVS-105876):** PVS-105876: 15-Oct screenshot (analytic.productInformation.indicationcodedreportedAll, column 55); fix e0df62b6c9 merged 28-Oct; SingleCaseAlertRestController.groovy:597, SingleOnDemandAlertRestController.groovy:196; tester confirmed working on 17-Nov.

---

## 'Held connection keeps the wrong tenant stamp' after withTransaction -> false; spring-orm disconnects the OSIV session at commit   <!-- learned:osiv-withtransaction-releases-connection-no-held-stamp -->
_Learned from PVS-105791 · 2026-11-26 · confidence 0.80 · route B_

**Applies when:** A tenant-mismatch ticket (wrong id on first page after login, works after refresh), or a proposed fix that re-stamps the Hibernate session connection after a late tenant binding.

A 7.6 RCA blaming a request connection 'borrowed before the tenant was bound and held for the request' is wrong when the borrow happened inside withTransaction/@Transactional. GORM 7.2.3's GrailsHibernateTransactionManager inherits spring-orm 6.2.19 HibernateTransactionManager.doCleanupAfterCompletion, which calls disconnectOnCompletion (manualDisconnect) on the pre-bound OSIV session, so the next borrow is re-stamped from TenantContext. Look instead for code that seeds only session[SessionTenantResolver.ATTRIBUTE] without TenantContext.setCurrentTenant, and check the deployed build date against the commit that added the binding.

**Evidence (PVS-105791):** PVS-105791: spring-orm-6.2.19 HibernateTransactionManager.java:759-777; GrailsHibernateTransactionManager.groovy has no disconnect override; AllExceptRestAPIInterceptor TenantContext binding added by 1d10a64839 on 2026-10-14, one day after the 2026-10-13 report.

---

## PVR non-case template 'Only ANSI-compliant SQL' on PVS DB -> any SQL failure, often a missing Postgres relation   <!-- learned:pvr-noncase-pvs-db-ansi-error-means-any-sql-failure -->
_Learned from PVS-103505 · 2026-11-26 · confidence 0.85 · route A_

**Applies when:** A ticket reports the PVR 'ANSI-compliant SQL' error for a query on the PVS application DB, or client SQL needing mart tables from Postgres

PVR TemplateService rejects a Non Case template with 'Execute on PV Signal Application Database' using sql.incorrect.for.PVS ('Only ANSI-compliant SQL is supported') whenever validateCustomSQL fails on PVS Postgres, including 'relation does not exist'. Before treating it as a syntax problem, check information_schema.tables on PVS Postgres for the referenced table. Mart tables (COMMENT_CASE_G, PRODUCT_ASSIGNMENT_*) exist there only through a DBA-installed oracle_fdw, which pvs_web_app_user (not superuser) cannot create. The PRODUCT_VIEW_ASSIGNMENT mirror was removed from 7.6 by df20d615c6.

**Evidence (PVS-103505):** PVS-103505: custom-formal pg_extension plpgsql only, no comment_case_g; pvreports TemplateService.groovy:988-994; rejection screenshot 25-Nov

---

## Rejected 'Not Working' on fdr-custom -> env runs release_7.1.4, fix merged only to release_7.6   <!-- learned:release-line-mismatch-fix-merged-only-to-7-6 -->
_Learned from PVS-101577 · 2026-11-26 · confidence 0.85 · route A_

**Applies when:** A Code Rejected ticket on a 7.1.x-named env (fdr-custom, custom-formal) whose prior PR targeted release_7.6.

fdr-custom runs a release_7.1.4 build: PVS-104882 changesets applied, no tenant columns, no 7.6 changesets. A fix merged only to release_7.6, including its Liquibase data repoint, never reaches that env, so a retest there fails although the 7.6 logic is correct. Check databasechangelog for the fix's changeset id and the env's code line before reworking the fix; data-shape fixes also need the repoint run on the env.

**Evidence (PVS-101577):** PVS-101577: fdr-custom databasechangelog has PVS-104882-20260924-001/002 (2026-10-08), no PVS-101577-*; agg_on_demand_alert has no tenant columns; 3a01c6e41b not an ancestor of origin/release_7.1.4; 383/401 RXAdhoc01 PECs still mislinked.

---

## ICR grid/dropdown slow after a Categories column filter is applied -> IN sublink on the tags CTE becomes a nested-loop semi join   <!-- learned:tags-cte-in-filter-semi-join-nested-loop -->
_Learned from PVS-100465 · 2026-11-26 · confidence 0.80 · route A_

**Applies when:** A dashboard or ICR grid/count/dropdown is slow only after a Categories (alertTags) column filter with ticked values (EQUALS -> IN) is applied, especially for large dashboard scopes.

AlertService.columnFilterTagSql filters ICR grids with b.ids IN (SELECT single_alert_id FROM tags ...), where tags is a MATERIALIZED CTE with no index. Postgres pulls the IN up into a semi join, estimates 1 CTE row and picks a nested loop that rescans the CTE (and re-evaluates UPPER(tag_text)) for every alert in scope, with hash joins on or off. = ANY(ARRAY(subquery)) evaluates once (InitPlan), and NOT IN is already a hashed subplan. Check this before blaming the suggestion SQL when only filtered views are slow.

**Evidence (PVS-100465):** PVS-100465: custom-formal user 17806, 12,438 alerts: EXPLAIN Nested Loop Semi Join, 12,437 rows removed by join filter, 2.5 s per statement (hash on 2.54 s); = ANY(ARRAY) 0.32 s, identical results; AlertService.groovy columnFilterTagSql.

---

## AWS aggregate alert Error during INCR ETL -> Iceberg maintenance overlap; app gate reverted   <!-- learned:aws-aggregate-alert-fails-during-iceberg-maintenance -->
_Learned from PVS-99204 · 2026-11-26 · confidence 0.75 · route B_

**Applies when:** A ticket reports AWS aggregate alerts in Error with failed EMR jobs around the time Iceberg maintenance or an INCR ETL ran.

AWS-executed aggregate alerts fail on EMR (PvsDrillDownCountsCacheJob) when the INCR orchestration's Iceberg maintenance jobs (Case/OutputDatalakeMaintenanceJob_*) run at the same time. The AWS fix publishes ETL_MAINTENANCE.Status in output/output.json. The pvsignal check that reads it (PVS-101800, PR #21087) was reverted by PR #21148 on 2026-10-27; the replacement work is PVS-107461.

**Evidence (PVS-99204):** PVS-99204 screenshots (18:16 maintenance start, 18:17/18:19 job failures); git 7c642e3dbc revert in release_7.6 HEAD; Jira PVS-107461 New.

---

## pvs-ng user bounced to Dashboard/logged out after ~15 min -> backend session-bound refresh merged without the pvs-ng withCredentials half   <!-- learned:pvs-ng-logout-jwt-refresh-missing-credentials-release-line -->
_Learned from PVS-107861 · 2026-11-26 · confidence 0.80 · route A_

**Applies when:** A 7.1.x ticket reports pvs-ng screens intermittently navigating to the Dashboard/login mid-activity, and the env log shows 'JwtException: Unknown refresh token' from JwtAuthController around that time.

PVS-105964 made /signal/jwtAuth/refresh honour a refresh token only inside the issuing HTTP session and cut jwt.ttl to 15m. pvs-ng is cross-origin, so its refresh POST must use withCredentials. That pvs-ng commit (d93b0d89) went only to release_7.1.1.3; release_7.1.3.4 got the backend half. Every refresh then fails with 'Unknown refresh token' and the auth interceptor logs out, which shows as an intermittent jump to the Dashboard or a logout 15 minutes after the token was issued. For any paired backend/pvs-ng fix, check git branch -r --contains in BOTH repos for the env's release line.

**Evidence (PVS-107861):** PVS-107861: nonsiab-71formal 2026-11-25 01:59:22.965 refresh failure for the pvsauto60 token created 01:44:23; 44 such failures on 25-Nov; pvsignal 12314dc2e3 on release_7.1.3.4, pvs-ng d93b0d89 only on release_7.1.1.3.

---

## Field missing in 7.1.x Adhoc ICR field selection -> GSP adhoc grid + single_on_demand_alert schema never had it   <!-- learned:adhoc-icr-7-1-gsp-field-gap-vs-pvs-ng -->
_Learned from PVS-107840 · 2026-11-26 · confidence 0.85 · route A_

**Applies when:** A 7.1.x ticket says a field shown on ICR (pvs-ng) or on 7.6 Adhoc ICR is missing from Adhoc ICR field selection

On 7.1.x the Adhoc ICR screen is the GSP singleOnDemandAlert/adhocDetails with a fixed thead/JS column list, while normal ICR (7.1.x) and Adhoc ICR (7.6, PVS-98101) are pvs-ng screens. Optional ICR fields added later (eventReceiptDate/eventLockDate) live only on SingleCaseAlert; PVS-94856 (662edc5bd4) removed them from BaseSingleAlert because single_on_demand_alert lacks the columns. A missing adhoc field on 7.1.x is a feature gap needing domain, Liquibase and GSP work on the 7.1 line, not a regression.

**Evidence (PVS-107840):** PVS-107840: env PG single_on_demand_alert columns; 6d609007c3 _adhoc_details_tab.gsp grep = 0; commit 662edc5bd4

---

## Record Updated missing, 'Async Fatal error: Failed to create audit' -> lazy Hibernate collection passed to the async audit thread   <!-- learned:async-audit-lost-lazy-persistent-collection-old-value -->
_Learned from PVS-107850 · 2026-11-26 · confidence 0.85 · route A_

**Applies when:** A 7.6 ticket says an update saved but no Record Updated audit entry appeared for some records (often only those with an empty collection property); grep the log for 'Failed to create audit even before audit data push' for the entity id.

With grails.plugin.auditLog.async.enabled, RxAuditLogListener.onPreUpdate put a collection property's old value (a lazy, never-loaded Hibernate PersistentList/Set) into oldMap and read it on a Promises thread after the flush had detached it. The read fails (NPE 'key is null' in MetamodelImpl.collectionPersister, or LazyInitializationException) and the WHOLE UPDATE entry is dropped, not just that field. It happens when the domain code sets the collection to null or never reads it before save; replacing it with an equal non-empty list loads it first and hides the bug.

**Evidence (PVS-107850):** PVS-107850: 75freshsiab-bqa 2026-11-25 02:40-05:28 UTC, ruleInformation 9045734 (product rule, businessRuleGroups set to null by BusinessConfigurationService.populateRuleInformation:154); stack AuditLogListener.truncate:797 -> PersistentList.size; tenant-4 global sub-rule updates audited normally.

---

## Blinded ICR case shows product instead of study name -> studyCodeUnBroken stored as String '0', compared with == 0   <!-- learned:icr-case-blinding-status-string-flag-since-fixedfields -->
_Learned from PVS-107832 · 2026-11-26 · confidence 0.86 · route A_

**Applies when:** A 7.6 blinding ticket says a product name is shown where the study/reported name or 'Blinded' is expected, for a case that is blinded in a blinded study

Since PVS-97534 the ICR fixed fields (icr.fixedFields) declare studyCodeUnBroken as java.lang.String, so case_data_json holds "0". saveFieldsInSingleCaseAlert / SingleOnDemandAlertService computed caseBlindingStatus with == 0, which is false for a String in Groovy. case_blinding_status therefore stays false for every blinded case, and every 'case AND study blinded -> reported_product_name' rule (grid, productNameDisplay, exports, Case Detail) shows the real product. Check jsonb_typeof(case_data_json->'studyCodeUnBroken') against case_blinding_status before debugging display SQL.

**Evidence (PVS-107832):** PVS-107832: 75freshsiab-bqa all 13,602 rows with string '0' have case_blinding_status=false, all 3,314 numeric-0 rows have true; SingleCaseAlertService.groovy:555

---

## Async export option ignored -> read export_jobs.params_json for what the UI actually sent   <!-- learned:export-job-params-json-shows-what-the-ui-sent -->
_Learned from PVS-107784 · 2026-11-26 · confidence 0.86 · route A_

**Applies when:** A ticket says an export option or filter chosen in a pvs-ng export dialog had no effect on the file

7.6 async exports persist the full request params in pvs_web_app.export_jobs.params_json (job_id in the 'handleAsyncExport: enqueued jobId=' log line). When an export ignores a user choice (Include Case Narrative, cumulative, filters), read that row first. A missing key shows the pvs-ng screen dropped it. pvs-ng duplicates export payload builders per screen (e.g. Adhoc ICR vs ICR details), so one screen can omit a field the shared alert-details-tools emits.

**Evidence (PVS-107784):** PVS-107784: export_jobs 8d8c7ee5-4de7-4795-bb4e-31d8f326395d params_json had no promptUser while tenant 3 promptUser was on; adhoc-icr-case-details.component.ts getExportData dropped IExportEvent.promptUser

---

## Rule/config group links vanish with no audit and no version bump -> collections replaced then discard()ed   <!-- learned:group-links-vanish-dereferenced-collection-after-discard -->
_Learned from PVS-107783 · 2026-11-26 · confidence 0.72 · route A_

**Applies when:** A ticket says saved groups/links on a config record disappear later, the audit shows the save succeeded, and the owner row's version did not change after it.

If a controller replaces a persistent entity's hasMany collection (x.groups = []) and then discard()s the entity on a refusal branch (stale version, validation), evict only detaches the entity and its NEW collections. The OLD PersistentSets stay in the session as dereferenced collections, and the next flush in the OSIV session (e.g. the layout's topNav transaction) deletes all of the entity's join rows, with no entity UPDATE (no version bump) and no audit entry. Prove it with pg_stat_user_tables (n_tup_del vs n_dead_tup vs n_tup_upd on the owner table) and ctid gaps in the join table. Fix: run refusal guards before mutating collections.

**Evidence (PVS-107783):** PVS-107783: sales7 dispo_rules_user_group ctid gap (0,98),(0,99) and dispo_rules_workflow_group (0,117) for rule 325616; pg_stat ins 6/del 5/dead 39 = upd 34 + del 5; disposition_rules n_tup_upd 29 = 26 upgrade + 3 saves; WorkflowRuleController.update pre-fix lines 285-301.

---

## My Inbox ICR count lower than the Alerts widget -> PVR template refresh changed the default pvr_template_id (exact-id scoping, by decision)   <!-- learned:icr-inbox-count-drops-after-pvr-template-refresh -->
_Learned from PVS-107732 · 2026-11-26 · confidence 0.92 · route A_

**Applies when:** A 7.6 ticket says the My Inbox ICR count (or AI '<n> of <total>') is lower than, or 0 versus, the Requires Review totals in the Alerts widget.

On 7.6 the My Inbox ICR tile, the AI Prioritized tile and the ICR drill-down count only alerts whose ex_rconfig.pvr_template_id equals the profile's current default CLL template id. A PVR template callback creates a new id, so alerts run before it vanish from the count while the Alerts widget still lists them. The PVS-106065 fix that removed this was reverted on 17-Nov (ca718b78f7) as 'expected behaviour', so don't re-submit it without a product decision.

**Evidence (PVS-107732):** PVS-107732: 75freshsiab-bqa tenant 4, refresh 2026-11-23 07:34 UTC (235163700 -> 282302829); tile 540 = 533+7 from the two post-refresh alerts; SignalQueryHelper.groovy:4017.

---

## FAERS/VAERS case comment saves but icon/modal empty -> PVS source schema has a local empty COMMENT_CASE_G, PVCC writes elsewhere   <!-- learned:faers-case-comment-local-comment-case-g-vs-pvcc-target -->
_Learned from PVS-107667 · 2026-11-26 · confidence 0.72 · route A_

**Applies when:** A ticket says a comment on a FAERS/VAERS/VigiBase/JADER case series or ICR saves successfully but the comment icon or reopened modal is empty, while Safety DB (pva) comments work.

ICR comments on public sources are written by PVCC (saveGlobalCommentInMart, faersFlag/vaersFlag/vigibaseFlag) but read by PVS through GlobalCaseCommentMapping on that source's datasource (comment_case_g in the PVS source schema). On 7.6 fresh SIAB installs the PVS FAERS/VAERS/VB/JADER schemas carry a LOCAL COMMENT_CASE_G table (empty) instead of the synonym to the mart table older installs use, so a save succeeds and is audited as INSERT but is never read back. Confirm with all_objects/all_synonyms for COMMENT_CASE_G on the --source and repeated INSERT audits (old '') for the same case.

**Evidence (PVS-107667):** PVS-107667: 75freshsiab-bqa PVS_FAERS_75FRESHSIAB_BQA_DV.COMMENT_CASE_G TABLE created 2026-10-06, 0 rows; older schemas synonym to PVD_MART_FAERS_DEV.COMMENT_CASE_G; audit INSERT ''->'FAERS Current' 09:41:31 then INSERT ''->'Test' 09:43:05 on US-SA-2020SA030500 (tenant 4, 21-Nov).

---

## Column filter text operator on priority/association -> 'could not resolve property: pr' or 'column this_.null'   <!-- learned:criteria-text-filter-on-association-alias-null-column -->
_Learned from PVS-107477 · 2026-11-26 · confidence 0.86 · route A_

**Applies when:** A pvs-ng column filter with Contains/Starts/Ends on an association-backed column (Priority, Assigned To, etc.) gives an empty suggestion list and a Save toast 'An error occurred'; logs show 'could not resolve property: <short alias>' or 'this_.null'

In AlertService.criteriaConditions, text operators on association fields (priority.id, previously assignedTo.id) were rewritten to '<alias>.<prop>' with a createAlias guarded by currentColumnFilters, and the ilike branch fell to buildEscapedSqlRestriction(columnMap[field]) when the field was not in mappingFields. The result: suggestion calls fail with 'could not resolve property: <alias>' (alias skipped because the column is in the current filters) and grid calls fail with 'column this_.null does not exist'. Fix by resolving matching FK ids from the display property and filtering in('<assoc>.id', ids), as PVS-104706/PVS-107477 do.

**Evidence (PVS-107477):** PVS-107477: pvs-ah-bqa 2026-11-19 16:17:02 fetchSuggestionList 'could not resolve property: pr' and 16:17:09 'column this_.null does not exist' from criteriaConditions('priority.id','CONTAINS','be',...); AlertService.groovy:2995 aliasPropertiesMap, :3001 mappingFields, :3465 buildEscapedSqlRestriction

---

## PVS report from a count is empty but case series has cases -> PVR saveCaseSeriesForSpotfire returns an id for an unwritten series   <!-- learned:pvr-case-series-save-failure-returned-as-success -->
_Learned from PVS-106942 · 2026-11-26 · confidence 0.60 · route B_

**Applies when:** An intermittent 'report generated from PVS has no data' or ORA-01403 in P_POP_GTT_CASE_SERIES_DATA, where re-running the same criteria works

PVS posts the case list to PVR /executedCaseSeries/saveCaseSeriesForSpotfire, then runs the report on the returned id. In PVR, ReportExecutorService.saveCaseSeriesInDB catches every exception (GTT insert / f_save_cstm_case_series) and returns no warnings, so CaseSeriesService.save and the controller report success. The report then reads no PVR_QUERY_INFO row: VERSION_BASE SQL updates 0 rows (empty report) or P_POP_GTT_CASE_SERIES_DATA raises ORA-01403. Temp series are purged only when older than 1 day (03:00 job), so absence a week later is not evidence.

**Evidence (PVS-106942):** PVS-106942: report 1210615 criteria shows VERSION_BASE 0 rows for case_series_id 1210572 on 13-May-2026; pvreports origin/release_7.6 ReportExecutorService.saveCaseSeriesInDB catch(Exception) + CaseSeriesService.save + CaseSeriesService.deleteTemporaryCaseSeries (lastUpdated <= now-1)

---

## Event Dictionary SMQ list 20-40 s -> PVR_DB_APP.SMQ_BROAD_SEARCH CONNECT BY without START WITH   <!-- learned:smq-list-slow-pvr-smq-broad-search-connect-by -->
_Learned from PVS-105959 · 2026-11-26 · confidence 0.70 · route A_

**Applies when:** A ticket reports a slow Event/Product Dictionary list or any slow Oracle-backed screen on a 7.6 env

The pv-dictionary SMQ dropdown reads SMQ_BROAD_SEARCH_ALL / SMQ_NARROW_SEARCH_ALL (PVR_DB_APP views). On 7.6 the BROAD view's hierarchical subquery (CONNECT BY with no START WITH, joined to VW_MEDDRA_TENANT_MAPPING) can take a plan that walks the whole SMQ content hierarchy: about 8M buffer gets and 20+ s per open. The evidence oracle tool can read v$sql / v$sql_plan on the pva source, which gives per-exec time and gets for the app's own Hibernate statements (with tenant VPD applied). Use it before blaming app-server specs or PVS code for a slow Oracle-backed screen.

**Evidence (PVS-105959):** PVS-105959: 75freshsiab-bqa v$sql d9jrap9mbbdzn plan 3546703724 20.9/23.4 s, 8.02M gets vs plan 527453185 2.2 s, 44k gets; v$sql_plan CONNECT BY WITHOUT FILTERING over 220,815 rows

---