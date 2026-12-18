# Aggregate alert configuration view (View Alert / Alert Criteria)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit e08f65d590; refreshed 2026-11-13 against 89793db687 (IC block from the tenant's IC configuration, "Scenario:" removed, PVS-106672) |
| Built | 2026-10-31, by BQA bug tester (Claude) |
| Checked live | no — built ahead of deployment: this source (release_7.6 e08f65d590) is not on the BQA environments yet; check live once it is |
| URL | Two modes, one template (`aggregateCaseAlert/view`). **Configuration mode**: /signal/aggregateCaseAlert/view/&lt;configuration id&gt; (also accepted as `view?id=<id>`). **Executed mode (Alert Criteria)**: /signal/aggregateCaseAlert/viewExecutedConfig/&lt;encoded executed configuration id&gt; (optional `?isAlertBursting=true`) |
| How to reach it | Configuration mode: Alerts > View Alerts (/signal/configuration/index) > row of an "Aggregate Configuration" > green **View** button (`a.btn-success[href*="/aggregateCaseAlert/view/"]`); the same View link exists on Alert Administration (/signal/alertAdministration/index), the Dashboard alert widget, Import Configuration (row menu "View") and the calendar. Executed mode: Aggregate Review > open an alert > the info icon (`i.glyphicon-info-sign`) next to the alert name/date range in the details header; it opens in a **new tab** (target _blank). On the PVS-NG (Angular) details page the same link is the breadcrumb info icon (URL built by the REST controller with `isAlertBursting`). Also from the on-demand (adhoc) aggregate details page |

Roles: configuration mode needs ROLE_AGGREGATE_CASE_CONFIGURATION or a FAERS/VAERS/VigiBase/JADER configuration role. Executed mode needs ROLE_AGGREGATE_CASE_VIEWER, ROLE_VIEW_ALL or a FAERS/VAERS/VigiBase/JADER configuration role.

The encoded id in executed mode is the executed configuration id in Base64 (e.g. id 12345 is `MTIzNDU=`). With `isAlertBursting=true` the decoded id is a grouped alert (GroupedAlertInfo) id and the first execution of the group is shown; name, product and Share With come from the group.

**The PVS-106326 IC block and every stratification column show only in executed mode** (`isExecuted` is true only from viewExecutedConfig; the `view` action always sets it false). Testers checking IC must open the criteria page from the alert details info icon, not from View Alerts.

Debug only: adding `?viewSql=true` in configuration mode prints the run SQL in `pre` blocks under the page. Not for normal testing.

## Elements

Most fields on this page are a `<label>` followed by a value `<div>` with no ids. For those the selector is given as a Playwright text selector on the label (`label:text-is("…")`), with a structural hint; the value is the next sibling `div` (or the text after the label in the same `div` for the stratification block). These are Playwright pseudo-classes, not plain CSS: they work in `browser_click`/`locator`, not in `document.querySelector`.

### Page frame

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Browser title | `title` | PV Signal - View &lt;alert name&gt; | text | key `app.View.Alert.title`. Group name when alert bursting |
| Page heading (configuration mode) | `.rxmain-container-header-label` | View Alert - &lt;alert name&gt; | text | key `app.View.page.title` |
| Page heading (executed mode) | `.rxmain-container-header-label` | Alert Criteria | text | key `app.label.alert.criteria`; the message has no `{0}`, so the alert name is not shown in the heading |
| Page messages | `.alert-success`, `.alert-warning`, `.alert-danger` | | alert | from `/includes/layout/flashErrorsDivs` (classes `alert alert-… alert-dismissible`) |
| Section heading bars | `.rxDetailsBorder label` | Alert Information / Alert Criteria / Advanced Options / Report Criteria &amp; Sections / Alert Details / Delivery Options &amp; Scheduler | text | each heading is a `div.row.rxDetailsBorder` with one `label`. Order as listed. "Report Criteria &amp; Sections" only when the alert has template queries or Spotfire settings. "Delivery Options &amp; Scheduler" only when not an adhoc run. Note the second heading "Alert Criteria" has the same text as the executed-mode page heading: use `.rxDetailsBorder label:text-is("Alert Criteria")` |

### Alert Information section

Four `div.col-xs-3` columns, then an optional fifth/sixth.

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Name | `label:text-is("Name")` (first column) + next `div.wrap_text` | Name | text | alert name (group name when alert bursting) |
| Description | `label:text-is("Description")` + next `div` | Description | text | empty when none |
| Product | `label:text-is("Product Dictionary")`; marker `#showProductSelection` or `#showProductGroupSelection` (empty divs placed before the value) | Product Dictionary | text | `#showProductSelection` for products / data-mining variable; `#showProductGroupSelection` for product groups or a master-template product hierarchy. Both markers are empty; the product text follows them in the same `div.cell-break` |
| Multi-Ingredient / Multi-Substance | `#isMultiSubstance` (empty marker; Yes/No follows it) | Multi-Ingredient (Multi-Substance on PVCM) | text | label text depends on the PVCM data source |
| Study Dictionary | `#showStudySelection` (marker) | Study Dictionary | text | only when a study is selected |
| Exclude Non-valid Cases | `label:text-is("Exclude Non-valid Cases")` | Exclude Non-valid Cases | Yes/No | message has a leading space; match with `label:has-text("Exclude Non-valid Cases")` if `text-is` fails |
| Scheduled By | `label:text-is("Scheduled By")` | Scheduled By | text | owner full name |
| Include WHO Drugs | `#includeWHODrugs` (marker) | Include WHO Drugs | Yes/No | only when the data source includes Safety DB (pva) |
| Event | `label:text-is("Event Dictionary")`; markers `#showEventSelection`, `#showEventGroupSelection` | Event Dictionary | text | only when events or event groups are selected |
| Include All Study Drugs Cases | `label:text-is("Include All Study Drugs Cases")` | Include All Study Drugs Cases | text | configuration mode: Yes/No. Executed mode: the study drug names when on, "No" when off |
| Ignore Study Medication Type | `label:text-is("Ignore Study Medication Type")` | Ignore Study Medication Type | Yes/No | only when study cases is on |
| Consider only POI | `label:text-is("Consider only POI for Completed/Unblinded Studies")` | Consider only POI for Completed/Unblinded Studies | Yes/No | only when study cases is on |
| Adhoc Run | `label:text-is("Adhoc Run")` | Adhoc Run | Yes/No | |
| Data Source | `label:text-is("Data Source")` + next `div` | Data Source | text | display names of the selected data sources |
| Exclude Follow-Up | `label:text-is("Exclude Follow-Up")` | Exclude Follow-Up | Yes/No | |
| Selected Datasheets | `#selectedDatasheets` | Selected Datasheets | text | "-" when none. Class `word-break` |
| Data Mining Based on Product Level | `label:text-is("Data Mining Based on Product Level")` | Data Mining Based on Product Level | Yes/No | only for users with ROLE_DATA_MINING_ADVANCED_RUNS |
| Exclude Alert Group(s) | `label:text-is("Exclude Alert Group(s)")` | Exclude Alert Group(s) | text | only with ROLE_DATA_MINING_ADVANCED_RUNS; "No" when none |
| Data Mining based on | `label:text-is("Data Mining based on")` | Data Mining based on | text | "SMQ/Event group" or "PT". Fixed text, not a message key |
| Include Cases Missed | `label:text-is("Include Cases Missed in the Previous Reporting Period")` | Include Cases Missed in the Previous Reporting Period | Yes/No | |
| Limit to Primary Path | `label:text-is("Limit to Primary Path")` | Limit to Primary Path | Yes/No | (new in e08f65d590: hidden on Animal Health; on the current BQA build it still shows) its `div.col-xs-3` gets class `hidden` on Animal Health (PVS-106326): present in the DOM but not visible |
| Product Type | `label:text-is("Product Type")` | Product Type | text | only when the alert has a product type (drug type) |
| Include Locked Versions Only | `label:text-is("Include Locked Versions Only")` | Include Locked Versions Only | Yes/No | only with product type and tenant property `configurations.include.locked.versions.enabled` |

### Alert Criteria section

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Query Name | `label:text-is("Query Name")` (first in the section) + link `a[href*="/query/view/"]` | Query Name | link or "None" | opens the query in a new tab (target "blank"). The same label is reused in the Report Criteria &amp; Sections rows |
| Date Range Type | `label:text-is("Date Range Type")` | Date Range Type | text | |
| Date Range | `label:text-is("Date Range")` (first) | Date Range | text | relative ranges with X show `#relativeDateRangeValueX` "where, X = n" (hidden by script unless the value contains X). Hidden `#dateRangeValueRelative` holds the enum. Custom ranges add "Start Date" / "End Date" labels. Both ids can repeat in the template rows below |
| Evaluate On | `#evaluateCaseDate` | Evaluate On | text | "as of" versions add a date below |
| Master Configuration | `label:text-is("Master Configuration")` | Master Configuration | text | only for a master-config alert. Fixed text |
| Parameters | `label:text-is("Parameters")` (first) | Parameters | text | "Query" (italic) heading, query name, then "field operator value" rows; "None" when empty |
| FAERS / VAERS / EVDAS / VigiBase Date Range | `label:text-is("FAERS Date Range")`, `"VAERS Date Range"`, `"EVDAS Date Range"`, `"VigiBase Date Range"` | (same) | text | only for integrated alerts (primary data source not FAERS/VAERS/EVDAS) and only when that range exists. Configuration mode shows them only if the alert has at least one execution |
| Foreground Query | `label:text-is("Foreground Query")` + link `a[href*="/query/view/"]` | Foreground Query | link or "None" | new tab |
| Foreground Parameters | `label:text-is("Foreground Parameters")` | Foreground Parameters | text | "None" when empty |
| EVDAS MedDRA version | `label:text-is("MedDRA Version (EVDAS)")` | MedDRA Version (EVDAS) | text | executed mode only, when an EVDAS version was captured |
| Stratification columns | `.col-xs-4` columns after the Parameters column, each starting with a data-source label | Safety DB / FAERS / VAERS / VigiBase / JADER | container | executed mode only. See the next table |

### Stratification block (executed mode only; `_viewStratification`)

Structural hint: the Safety DB column is `div.col-xs-4:has(label:text-is("Safety DB"))`. Rows are `div.row` with two `div.col-xs-6` halves; parameter rows are `div.col-xs-6.pull-right` holding a label and the value text after it. Labels include the trailing colon. "Yes"/"No" come from fixed text, not message keys.

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Safety DB column | `div.col-xs-4:has(label:text-is("Safety DB"))` | Safety DB | container | (the "OR IC enabled" part is new in e08f65d590) shows when executed AND data source includes Safety DB (pva) AND (EBGM on OR PRR on OR IC enabled OR a Safety DB MedDRA version was captured) |
| MedDRA / VeDDRA version (Safety DB) | `label:text-is("MedDRA Version:")` or, on Animal Health, `label:text-is("VeDDRA Version:")` | MedDRA Version: / VeDDRA Version: | text | (new in e08f65d590: the "VeDDRA Version:" label on Animal Health; "MedDRA Version:" already existed) first row of the column, only when a Safety DB version was captured. Key `app.label.meddraVersion` or `app.label.meddraVersion.animal` (new). FAERS/VAERS/VigiBase/JADER columns always say "MedDRA Version:" |
| Stratification Safety DB | `label:text-is("Stratification Safety DB:")` | Stratification Safety DB: | text | (showing it for IC alone is new in e08f65d590) row also holds "EBGM = Yes/No". Shows when EBGM OR PRR OR IC enabled. With IC only, "EBGM = No" and "PRR = No" still show |
| EBGM flag | `div.col-xs-6:text-matches("^EBGM = (Yes|No)$")` | EBGM = Yes / No | text | no label element |
| EBGM Stratification Parameters | `label:text-is("EBGM Stratification Parameters:")` | EBGM Stratification Parameters: | text | when EBGM on; followed by "Age:", "Gender:", "Receipt Years:" rows |
| PRR flag | `div.col-xs-6:text-matches("^PRR = (Yes|No)$")` | PRR = Yes / No | text | |
| PRR Stratification Parameters | `label:text-is("PRR/ROR/Chi-Square Stratification Parameters:")` | PRR/ROR/Chi-Square Stratification Parameters: | text | when PRR on; followed by Age / Gender / Receipt Years |
| Age / Gender / Receipt Years (EBGM, PRR) | `label:text-is("Age:")`, `label:text-is("Gender:")`, `label:text-is("Receipt Years:")` | Age: / Gender: / Receipt Years: | text | appear once per method; scope to the row after the method's parameters label. "Gender" is key `app.stratificationCategory.STR_GENDER` |
| IC flag | `div.col-xs-4:has(label:text-is("Safety DB")) div.col-xs-6:text-matches("^IC = (Yes|No)$")` | IC = Yes / IC = No | text | (new in e08f65d590) shows when IC is enabled for the execution (see Notes). No label element. Placed after the PRR rows |
| IC Stratification Parameters | `label:text-is("IC Stratification Parameters:")` | IC Stratification Parameters: | text | (new in e08f65d590) only when IC = Yes (stratified) |
| Stratified by | `label:text-is("Stratified by:")` | Stratified by: | text | (new in e08f65d590) same row as the IC parameters label; value is a comma list of Age Group, Gender, Country, Region, Receipt Year (unknown names shown raw). Only when IC = Yes |
| Stratified E used | `label:text-is("Stratified E used:")` | Stratified E used: | Yes/No | (new in e08f65d590) only when IC = Yes |
| Scenario | `label:text-is("Scenario:")` | Scenario: | text | **Removed by PVS-106672 (89793db687)**: no longer rendered. Existed only in e08f65d590 builds |
| Sub-Group Parameters (EBGM) | `label:text-is("Sub-Group Parameters")` | Sub-Group Parameters | text | when the EBGM map has sub-groups; then "Age Group:", "Gender:", "Country:", "Region:" rows, each only when that sub-group is on. No colon on the heading |
| IC Sub-Group Parameters | `label:text-is("IC Sub-Group Parameters")` | IC Sub-Group Parameters | text | (new in e08f65d590) when IC enabled AND the run has sub-groups. Value (comma list, same names as Stratified by) is in the `div.col-xs-6.pull-right` of the same row. No colon. Comes after the EBGM sub-group rows |
| FAERS column | `div.col-xs-4:has(label:text-is("FAERS"))` | FAERS | container | "Stratification Faers DB:", EBGM/PRR rows, Sub-Group Parameters (Age Group, Gender). No IC |
| VAERS column | `div.col-xs-4:has(label:text-is("VAERS"))` | VAERS | container | "Stratification Vaers DB:", EBGM/PRR rows. No IC, no sub-groups |
| VigiBase column | `div.col-xs-4:has(label:text-is("VigiBase"))` | VigiBase | container | "Stratification VigiBase DB:". No IC |
| JADER column | `div.col-xs-4:has(label:text-is("JADER"))` | JADER | container | "Stratification JADER DB:". No IC |

### Advanced Options section

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Data Mining Variable | `label:has-text("Data Mining Variable")` | Data Mining Variable | text | only when a data-mining variable is set and the data source is not JADER. Message has a leading space |
| Values | `label:text-is("Values")` | Values | text | "variable operator value" or "… Equals All" |
| Background product | `label:text-is("Consider selected product as data mining background")` | Consider selected product as data mining background | Yes/No | not for VigiBase or JADER |
| Foreground filters | `label:text-is("Consider selected filters as the foreground for data mining run")` | Consider selected filters as the foreground for data mining run | Yes/No | not for VigiBase/JADER; only when the product profile has filters |
| Business Rules Selected | `label:has-text("Business Rules Selected")` | Business Rules Selected | text | not for adhoc runs. Leading space in the message |

### Report Criteria &amp; Sections (one row per template query; optional Spotfire row)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Template Name | `label:text-is("Template Name")` + `a[href*="/template/view/"]` | Template Name | link | same tab |
| Privacy / Blind Protected | `label:text-is("Privacy Protected")`, `label:text-is("Blind Protected")` | (same) | Yes/No | only when on |
| Query Name (template row) | second and later `label:text-is("Query Name")` + `a[href*="/query/view/"]` | Query Name | link or "None" | |
| Date Range / Query Level | `label:text-is("Date Range")`, `#queryLevel` | Date Range / Query Level | text | `#queryLevel` repeats per row |
| Parameters (template row) | `label:text-is("Parameters")` | Parameters | text | "Template" / "Query" italic headings, "None" when empty |
| Spotfire row | `div.row.spotfire` | Generate Analysis / File Type / Date Range | text | only when Spotfire settings exist. File Type "Drug" or "Vaccine" |

### Alert Details section

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Priority | `label:text-is("Priority")` | Priority | text | "None" for adhoc runs or no priority |
| Assigned To | `label:text-is("Assigned To")` | Assigned To | text | from the group when alert bursting |
| Category | `label:text-is("Category")` | Category | text | only when product assignment category is enabled and the alert is a master-template alert or child |
| Share With | `label:text-is("Share With Users/Groups")` | Share With Users/Groups | text | read-only shares are marked by the tag lib |
| Template Alert | `label:text-is("Template Alert")` | Template Alert | Yes/No | not for adhoc runs |

### Delivery Options &amp; Scheduler (not for adhoc runs)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Scheduler block | `#disabledScheduler` | | container | class `fuelux`. Hidden `#isEnabled` holds true/false |
| Scheduler (read-only) | `#myScheduler`, `#myStartDate`, `#myStartTime`, `#timezoneSelect`, `#MyEndDate`, `#MyEndAfter`, `#repeat-weekly-mon` … `#repeat-weekly-sun` | Start Date, Start Time, Timezone, Repeat, End | disabled inputs | only when the alert is enabled (scheduled). Script disables every input, button and fieldset on the page |
| Not scheduled | `#disabledScheduler label` | The Alert is currently not scheduled. | text | when not enabled |

### Buttons (configuration mode only)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Edit | `a.btn-primary[href*="/aggregateCaseAlert/edit/"]` | Edit | link (button style) | inside `.pull-right`. Only when the user may edit: admin or owner; for a master-template alert only with ROLE_DATA_MINING_ADVANCED_RUNS. Opens /signal/aggregateCaseAlert/edit/&lt;id&gt; |
| Cancel | `.pull-right a.btn-default[href$="/configuration/index"]` | Cancel | link (button style) | back to View Alerts |
| Hidden flag | `#editable` | | hidden input | value "false" |
| Delete dialog | `#deleteModal` | | modal | included but no trigger on this page |

## Waits

- Screen loaded: `.rxmain-container-header-label` shows "View Alert - …" (configuration mode) or "Alert Criteria" (executed mode), and the last section heading is present (`.rxDetailsBorder label:text-is("Delivery Options & Scheduler")`, or "Alert Details" for adhoc runs). The page is server-rendered; no grid or AJAX to wait for.
- Executed mode with IC on AWS: the IC values are read from the data lake while the page renders, so the page itself can be slow; there is nothing to wait for after it loads. A read failure is only logged and the IC block is simply absent.
- After Edit: /signal/aggregateCaseAlert/edit/&lt;id&gt; loads. After Cancel: /signal/configuration/index.
- From the details page info icon: a new browser tab opens; switch to it (`browser_tabs`).

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Wrong or deleted id | not-found handling (redirect with an error message); exact text not checked | |
| Delete (no trigger here) | `#deleteModal`, title `#deleteModalLabel` | "Cancel", `#deleteButton` "Delete" |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Notes: show/hide conditions (PVS-106326 and Animal Health)

- **IC enabled** (`stratificationMapIC.enabled`) is true only when ALL hold: executed mode; the execution is not a data-mining-variable alert (then the IC map is not built at all); the data source includes Safety DB (pva); tenant property `statistics.enable.ic` is true; and the run wrote IC run information (table PVS_IC_RUN_INFO_&lt;execution id&gt;, or the data lake for AWS runs). Alerts run before IC have no run information, so no IC block.
- IC enabled alone makes the Safety DB column and the "Stratification Safety DB:" / EBGM / PRR rows appear (with EBGM = No, PRR = No if those are off).
- "IC = Yes/No" shows whenever IC is enabled ("Scenario:" was removed by PVS-106672; the IC values now come from the tenant's IC configuration, not the execution's run information). "IC Stratification Parameters:", "Stratified by:" and "Stratified E used:" only when IC = Yes. "IC Sub-Group Parameters" only when the run has sub-groups.
- The IC block exists only in the Safety DB column; FAERS/VAERS/VigiBase/JADER have no IC rows.
- **Animal Health** (vet / VIGILANCE_TYPE 2): the "Limit to Primary Path" column is hidden with class `hidden` (still in the DOM; check visibility, not existence), and the Safety DB version label reads "VeDDRA Version:" instead of "MedDRA Version:". Other data-source columns and the EVDAS row keep "MedDRA Version". No other Animal Health differences were found in this page's templates.

## Source files used (paths only, no code)

- grails-app/views/aggregateCaseAlert/view.gsp
- grails-app/views/aggregateCaseAlert/includes/_QueryData.gsp
- grails-app/views/aggregateCaseAlert/includes/_displayProduct.gsp
- grails-app/views/aggregateCaseAlert/includes/_dataMiningAdvanecTemplate.gsp
- grails-app/views/includes/_viewStratification.gsp
- grails-app/views/includes/widgets/_includeStudyCasesConfiguration.gsp
- grails-app/views/includes/widgets/_deleteRecord.gsp
- grails-app/views/includes/_schedulerTemplate.gsp
- grails-app/views/includes/layout/_flashErrorsDivs.gsp
- grails-app/views/includes/layout/_topNav.gsp (View Alerts menu)
- grails-app/views/aggregateCaseAlert/details.gsp (info icon link)
- grails-app/views/aggregateOnDemandAlert/adhocDetails.gsp (info icon link)
- grails-app/views/configuration/index.gsp, grails-app/views/alertAdministration/index.gsp, grails-app/views/dashboard/index.gsp, grails-app/views/importConfiguration/importScreen.gsp (aga_view_url)
- grails-app/assets/javascripts/app/pvs/configuration/configuration.js
- grails-app/assets/javascripts/app/pvs/configuration/viewScheduler.js
- grails-app/assets/javascripts/app/pvs/hbs-templates/alert_config_edit_button_7.0.hbs
- grails-app/assets/javascripts/app/pvs/importConfiguration.js
- grails-app/assets/javascripts/app/pvs/calendar.js
- grails-app/controllers/com/rxlogix/AggregateCaseAlertController.groovy (view, viewExecutedConfig)
- grails-app/controllers/com/rxlogix/api/AggregateCaseAlertRestController.groovy (infoIconUrl, viewExecutedConfig redirect)
- grails-app/services/com/rxlogix/AggregateCaseAlertService.groovy (icRunInfo, icRunInfoLabels)
- grails-app/services/com/rxlogix/UtilService.groovy (isIcEnabled, isScoreEnabled)
- grails-app/services/com/rxlogix/ConfigurationService.groovy (encodeId, decodeId)
- src/main/groovy/com/rxlogix/util/SignalQueryHelper.groovy (fetchIcRunInfo)
- grails-app/taglib/com/reports/RxContainerTagLib.groovy
- grails-app/i18n/messages.properties
- Commit range reviewed: 3a51a5098d..e08f65d590 (PVS-106326)
