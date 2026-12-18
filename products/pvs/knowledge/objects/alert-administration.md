# Alert Administration

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit e08f65d590 |
| Built | 2026-10-31, by BQA bug tester (Claude) |
| Checked live | no — built ahead of deployment: this source (release_7.6 e08f65d590) is not on the BQA environments yet; check live once it is |
| URL | /signal/alertAdministration/index |
| How to reach it | Settings (gear icon in the top bar, `accesskey="t"`) > Control Panel (`a.apiControlPannel-redirect`, /signal/apiControlPanel/index, shown to ROLE_ADMIN) > section "Alert Administration" > button "Alert Administration" (`a[href="/signal/alertAdministration/index"]`). The page and its grid data (list), pre-check read (editAlertPreCheck) and delete (deleteAlerts) need ROLE_ADMIN |

Browser title: "PV Signal - Alert Administration" (message key `app.title.alert.administration`). The page has **no
visible heading text**: with the Alert Pre-Checks option the header bar shows only the alert-type tabs and the
header icons.

One grid, `#rxTableConfiguration`, reloaded for the chosen alert-type tab and the Scheduled / Unscheduled radio.
Each row is an alert **configuration**. Row action menus act on the row, or on **all checked rows** when any
checkbox is ticked. Several status info icons repeat the same id in every row (`#deletionFailedInfo` etc.); scope
them to a row (e.g. `#rxTableConfiguration tbody tr:has(td:contains("<alert name>")) i#deletionFailedInfo`).

**Destructive / environment-wide actions on this screen:** Delete Latest Version, Delete All Versions (deletes
alert runs; Delete All also unschedules on the Scheduled view), Disable / Enable Alert(s), Update and Execute
Alert(s) (unschedules and runs the alert), and Save in Alert Pre-Checks (changes the pre-check rules for every
alert on the environment). Use only alerts created for the test.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Alert type tabs bar | `#detail-tabs` | | tabs (`ul.nav-tabs`) | in the container header. Each tab is shown only with its role (below) |
| Tab: Individual Case Alert | `a.alertTypeSelected[value="Single Case Alert"]` | Individual Case Alert | tab link | role ROLE_SINGLE_CASE_CONFIGURATION. Active on load. Grid loads Single Case alerts on load even if this tab is not shown (user without that role) |
| Tab: Aggregate Alert | `a.alertTypeSelected[value="Aggregate Case Alert"]` | Aggregate Alert | tab link | roles ROLE_AGGREGATE_CASE_CONFIGURATION, ROLE_FAERS_CONFIGURATION, ROLE_VAERS_CONFIGURATION or ROLE_VIGIBASE_CONFIGURATION |
| Tab: EVDAS Alert | `a.alertTypeSelected[value="EVDAS Alert"]` | EVDAS Alert | tab link | role ROLE_EVDAS_CASE_CONFIGURATION |
| Tab: Literature Alert | `a.alertTypeSelected[value="Literature Search Alert"]` | Literature Alert | tab link | role ROLE_LITERATURE_CASE_CONFIGURATION. A tab click clears the selection, the page messages and reloads the grid (list?alertType=<value>&alertRunType=<radio>) |
| Column chooser | `#dropdownMenu1` | (list icon, tooltip "Add/Remove Columns") | dropdown | `accesskey="c"`. Opens a menu holding `#tableColumns` (Name / Show) |
| Column filters toggle | `#toggle-column-filters` | (filter icon, tooltip "Filters") | link | `accesskey="y"`. Shows/hides the per-column filter boxes `.yadcf-filter-wrapper` (hidden on load) |
| Column filter boxes | `#rxTableConfiguration_wrapper .yadcf-filter` | (no placeholder) | input | only on Name, Run Times, Date Created, Date Modified, Next Run Date, Owner (column indexes 1, 5, 7, 8, 11, 12). Server-side filter. Exact yadcf ids to confirm live |
| Alert Pre-Checks (open dialog) | `#toggle-alert-pre-check` | (+ icon, tooltip "Alert Pre-Checks") | icon in link | parent link `accesskey="z"`. Loads /signal/alertAdministration/editAlertPreCheck and opens `#alert-pre-execution-check-modal` |
| Run type: Scheduled | `input[name="alertRunType"][value="Scheduled"]` | Scheduled | radio | class `viewAlertRadio`. Checked on load |
| Run type: Unscheduled | `input[name="alertRunType"][value="Unscheduled"]` | Unscheduled | radio | a change clears the selection and messages and reloads the grid. On Unscheduled, Next Execution Date Range / Next Run Date show `-` and rows with Run Times 0 cannot be selected |
| Alert Pre-Checks status | `#preChecksStatusDiv` | Alert Pre-Checks: Enabled / Disabled | text | right of the radios. Updated after Save in the pre-check dialog |
| Alert Pre-Checks info icon | `#alertPreCheckInfo` | (i icon) | icon | click opens `#alertPreCheckInfoDiv` (see Info boxes) |
| ETL Status | `#etlStatusDiv` | ETL Status: <status> | text | value from the server on page load |
| ETL Status info icon | `#etlStatusInfo` | (i icon) | icon | click opens `#etlInfoDiv` |
| Page messages | `.messageContainer` (and `.alert-success`, `.alert-warning`, `.alert-danger` from `/includes/layout/flashErrorsDivs`) | | alert | delete / disable / enable refusals are added here as `.alert.alert-danger.alert-dismissible` with a `.close` (×). Cleared on tab or radio change and before each action |
| Grid | `#rxTableConfiguration` | | DataTable, server-side, scrollX, scrollY 50vh | classes `table table-striped pv-list-table`. Wrapper `#rxTableConfiguration_wrapper`. Data from /signal/alertAdministration/list?alertType=<type>&alertRunType=<Scheduled/Unscheduled>. Default sort: Last Execution, descending. Empty: "No data available in table" |
| Column headers | `#rxTableConfiguration_wrapper .dt-scroll-head th` containing the label | (checkbox), Name, Product, Data Source, Description, Run Times, Date Range, Date Created, Date Modified, Last Execution, Next Execution Date Range, Next Run Date, Owner, Alert Status, Action | header | indexes 0-14 in this order. Sortable: Name, Run Times, Date Created, Date Modified, Last Execution, Next Run Date, Owner. Not sortable: checkbox, Product, Data Source, Description, Date Range, Next Execution Date Range, Alert Status, Action. With scrollX the visible header is the copy in the scroll head |
| Select all (this page) | `input.select-all-alert-config` | (checkbox in the first header) | checkbox | ticks every enabled row checkbox on the page. Unticked again on tab/radio change and after each action |
| Row checkbox | `#rxTableConfiguration input.alert-check-box[data-id="<config id>"]` | | checkbox | every row has the same id `checkBoxForAlertAdministration`; use the class + `data-id`. Disabled when status is In Progress, Deletion In Progress or Deletion Queued, or on Unscheduled with Run Times 0. Selection is kept across pages |
| Name cell | `#rxTableConfiguration td:nth-child(2)` | (alert name) | text | not a link. Long text has an ellipsis / view-all popover |
| Data Source cell | `#rxTableConfiguration td:nth-child(4)` | (e.g. Safety DB, FAERS, EVDAS, PubMed) | text | |
| Run Times cell | `#rxTableConfiguration td:nth-child(6)` | (number) | text | numOfExecutions |
| Alert Status cell | `#rxTableConfiguration td:nth-child(14)` | see Status values | text (+ info icon) | |
| Status info icon: In Progress | `#rxTableConfiguration i#alertInProgressInfo` | (i icon after "In Progress") | icon | click opens `#alertInProgressInfoDiv` |
| Status info icon: Deletion In Progress | `#rxTableConfiguration i#deletionInProgressInfo` | (i icon floated right in the cell) | icon | click opens `#deletionInProgressInfoDiv` |
| Status info icon: Deletion Queued | `#rxTableConfiguration i#deletionQueuedInfo` | (i icon floated right in the cell) | icon | (new in e08f65d590) PVS-106531. Click opens `#deletionQueuedInfoDiv`. On older builds a Deletion Queued row shows the `#deletionInProgressInfo` icon instead, which opens the Deletion In Progress box |
| Status info icon: Deletion Failed | `#rxTableConfiguration i#deletionFailedInfo` | (i icon floated right in the cell) | icon | (new in e08f65d590) PVS-106535. Carries the row's failure reason in `data-reason` (empty when the server has none). Click opens `#deletionFailedInfoDiv`. On older builds the icon has no id and no click box: the reason is only a hover tooltip (`title`) |
| Row actions cell | `#rxTableConfiguration td div.btn-group` | | button group | class `dataTableHideCellContent` (hidden) until the mouse is over the cell |
| Row actions toggle | `#rxTableConfiguration td div.btn-group button.dropdown-toggle` | (caret; screen-reader text "Toggle Dropdown") | button | **disabled** when status is In Progress, Deletion In Progress or Deletion Queued; on Unscheduled with Run Times 0; or a master-template alert without ROLE_DATA_MINING_ADVANCED_RUNS. Enabled for Deletion Failed (delete again to retry). Opens `ul.dropdown-menu` |
| Delete Latest Version | `a.delete-latest-alert-button[data-instanceid="<config id>"]` | Delete Latest Version | menu item | `deleteLatest="true"`, `alert-name` = alert name. **Destructive** (deletes the latest run). Opens the Delete Alert dialog (Aggregate tab: may first open Child Alert Deletion) |
| Delete All Versions | `a.delete-all-alert-button[data-instanceid="<config id>"]` | Delete All Versions | menu item | `deleteLatest="false"`. **Destructive** (deletes all runs). Same dialogs |
| Disable alert | `a.disable-alert-button[data-instanceid="<config id>"]` | Disable Alerts(s) | menu item | only on the Scheduled view and when the alert is not manually paused. Label typo "Alerts(s)" is in the source (to confirm live). Opens the Disable Alert dialog |
| Enable alert | `a.enable-alert-button[data-instanceid="<config id>"]` | Enable Alert(s) | menu item | only on the Scheduled view and when the alert is manually paused (status User Disabled). Opens the Enable Alert dialog |
| Update and Execute | `a.updateAndExecute[data-instanceid="<config id>"]` | Update and Execute Alert(s) | menu item | `data-productname` holds the product (EVDAS). Opens `.update_and_execute_modal` |
| Rows per page | `select[name="rxTableConfiguration_length"]` | Show 50 | select | options 50, 100, 200, 500. Hidden with the paging and info when there are no rows |
| Entries info | `#rxTableConfiguration_info` | Showing 1 to 50 of N entries | text | |
| Paging | `#rxTableConfiguration_wrapper .dt-paging` | (first, previous, page numbers, next, last; chevron icons) | links | "full_numbers" |
| Grid search | `#rxTableConfiguration_wrapper .dt-search input` | Search | input | DataTables search box (layout topEnd). Exact markup to confirm live |
| Hidden data source | `#selectedDatasource` | | hidden input | value `pva` |

### Status values (Alert Status column)

| Status | When | Info icon / box |
|---|---|---|
| In Progress | the alert is running (or its report / Spotfire part is scheduled or generating) | `#alertInProgressInfo` > `#alertInProgressInfoDiv` |
| Auto Disabled | an aggregate/single-case configuration paused by the pre-checks | none |
| Deletion Queued | deletion requested, waiting for a free deletion slot | `#deletionQueuedInfo` > `#deletionQueuedInfoDiv` (new in e08f65d590) |
| Deletion In Progress | deletion running | `#deletionInProgressInfo` > `#deletionInProgressInfoDiv` |
| Deletion Failed | last deletion ended in error or partially deleted, and the alert has not been scheduled again | `#deletionFailedInfo` > `#deletionFailedInfoDiv` (new in e08f65d590) |
| User Disabled | manually disabled (Disable Alerts(s)) | none |
| Completed | has at least one run | none |
| `-` | none of the above (never run) | none |

Order of precedence in the source: In Progress, Auto Disabled, Deletion Queued / In Progress, Deletion Failed, User Disabled, Completed.

### Info boxes (status and header)

All are absolutely positioned `div`s at the end of the page, hidden (`display: none`) until their icon is clicked.
They **close on a mouse click anywhere outside the box** (except on their own icon); there is no close button.
Clicking the same icon again does not close them.

| Box | Opened by | Exact text | Notes |
|---|---|---|---|
| `#alertInProgressInfoDiv` (class `infoBox`) | click `#alertInProgressInfo` | As the Alert is In Progress state, no operations are permitted. | placed below-left of the icon |
| `#deletionInProgressInfoDiv` (class `infoBox`) | click `#deletionInProgressInfo` | As the Alert is in Deletion In Progress state, no operations are permitted. | |
| `#deletionQueuedInfoDiv` (class `infoBox`) | click `#deletionQueuedInfo` | As the Alert is in Deletion Queued state, its deletion will start when a deletion slot is free. No operations are permitted. | (new in e08f65d590) height 90px (PVS-106531 made it taller so the text fits) |
| `#deletionFailedInfoDiv` (class `infoBox`) | click `#deletionFailedInfo` | As the Alert is in Deletion Failed state, delete it again to retry. Reason: <reason> | (new in e08f65d590, box and `#deletionFailedInfoReason`) reason in `#deletionFailedInfoReason`, set as plain text from the icon's `data-reason`; "Unknown" when empty. Refilled and re-placed at the clicked icon on every click. Grows with the reason up to 200px, then scrolls (PVS-106535) |
| `#alertPreCheckInfoDiv` (class `popupBox`) | click `#alertPreCheckInfo` (header) | "Disable Alerts on PVR Issues" `#disableOnPvrIssue` Yes/No; "Disable Alerts on ETL Issues" `#disableOnEtlIssue` Yes/No; section `#autoAdjustRuleInfoDiv` "Alert Execution Configuration for Disabled Alert" with `#scaAutoAdjustRuleInfo` "Individual Case Alert (scheduled)" > `#autoAdjustTypeIcr` and `#aggAutoAdjustRuleInfo` "Aggregate Alert (scheduled)" > `#autoAdjustTypeAgg` | data from editAlertPreCheck on each click. Rule text is one of: "Auto-Adjust Date and Execute alert for every skipped execution", "Auto-Adjust Date and execute a single alert for all skipped execution", "Disable Alert Execution and Enable based on Manual Intervention". The rule section shows only when a pre-check is on and that alert type's auto-adjust is enabled |
| `#etlInfoDiv` (class `popupBox`) | click `#etlStatusInfo` (header) | "ETL Run Status:" `#etlRunStatus`; "Last Successful Run:" `#lastSuccessfulEtl`; "Enabled:" `#etlEnabled`; "Scheduler:" `#etlScheduler` | data from /signal/etlSchedule/etlInfo. Before the reply the box may briefly show placeholder values (Success / 11-May-2022 09:01:12 AM / Yes / Yes) |
| `#pvrCheckInfoDiv` (class `infoBox`) | click `#pvrCheckInfo` (in the pre-check dialog) | If PV Reports is not accessible system then will not execute the alert and will move to the scheduled/disabled state, once the PV Reports is accessible then system will auto-execute the impacted alerts. The check is applicable for scheduled and non-scheduled alerts for all data sources. | opening one `infoBox` from the dialog hides the others |
| `#etlVersionAsOfCheckInfoDiv` | click `#etlVersionAsOfCheckInfo` | Alerts will not execute if the data is not present till data lock point i.e Version As Of Date, the system will move the Alerts to scheduled/disabled state, and once latest data is available then all impacted Alerts will auto-execute. The check is applicable for scheduled and non-scheduled alerts for Safety data source. | |
| `#etlLatestFailureInfoDiv` | click `#etlLatestFailureInfo` | Alerts will not execute if the last ETL is Failed, the system will move the Alerts to scheduled/disabled state and once the ETL is successfully completed then all impacted Alerts will auto-execute. The check is applicable for scheduled and non-scheduled alerts for Safety data source. | |
| `#etlLatestInProgressInfoDiv` | click `#etlLatestInProgressInfo` | Alerts will not execute if the ETL is In Progress state, the system will move the Alerts to scheduled/disabled state and once the ETL is successfully completed then all impacted Alerts will auto-execute. The check is applicable for scheduled and non-scheduled alerts for Safety data source. | |
| `#icrAutoAdjustmentInfoDiv` (text in `#icrAutoAdjustmentInfoDivValue`) | click `#icrAutoAdjustmentInfo` (pre-check dialog, Individual Case row) | depends on the rule selected in `#icrAutoAdjustmentRule` (see next row) | size and fixed page position change with the rule |
| `#aggAutoAdjustmentInfoDiv` (text in `#aggAutoAdjustmentInfoDivValue`) | click `#aggAutoAdjustmentInfo` (pre-check dialog, Aggregate row) | Every skipped: "All the skipped execution of the alert will be auto executed, if the alert is configured with “Evaluate Case Date On” as “Latest Version” then “Evaluate Case Date On” will be converted to “As of Version” with the below logic: (Date of the skipped Execution -1) will be used as the As of Date." Single alert: "Single Alert will be auto executed for all the skipped execution, the date range of the alert will be updated based on the below logic:" then Start Date / End Date / Evaluate Case Date On lines. Manual: "Alert will not auto-execute in case if there are any skipped execution, the user has to manually update the date range for all the impacted alert(s)." | same texts for both boxes |

## Waits

- Screen loaded: `#rxTableConfiguration_info` shows "Showing 1 to … of N entries" (or the grid shows "No data available in table" and the length/paging/info are hidden); `#etlStatusDiv` and `#preChecksStatusDiv` have text.
- After a tab click or radio change: the grid reloads (info text / rows change); `.messageContainer` is emptied.
- After clicking a status info icon: the matching `#…InfoDiv` becomes visible; for Deletion Failed `#deletionFailedInfoReason` has text.
- After Delete confirm: a "Success" notification (top right, hides after 5 s) and/or `.messageContainer .alert-danger` lines; the grid reloads and the row's status becomes Deletion Queued or Deletion In Progress (later Completed / `-` / Deletion Failed, or the row disappears).
- After Disable / Enable confirm: "Success" notification; grid reloads; status becomes User Disabled or returns to the previous value.
- After Alert Pre-Checks Save > Update: the dialog closes and `#preChecksStatusDiv` shows Enabled or Disabled.
- After Update and Execute submit: the form posts and the page navigates (to the alert type's update-and-execute action).

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Delete Latest Version / Delete All Versions | bootbox `.bootbox.modal`, title "Delete Alert". Text "Are you sure you want to delete the Alert(s)?" then the alert name(s) (all checked rows, or the row's alert) in bold, then "Justification" and textarea `#deleteAlertJustification` (class `deleteAlertJustification`, 8000-character counter) | confirm `.bootbox .btn-danger` with trash icon: "Unschedule & Delete Alert(s)" on the Scheduled view, "Delete Alert(s)" on Unscheduled. **Destructive.** `.bootbox .btn-default` "Cancel". (The source also gives the confirm button the id `deleteButton`; whether bootbox applies it, and the page has another `#deleteButton` in the hidden `#deleteModal`, so don't use the id) |
| Delete on the Aggregate tab when a selected alert is a master/child (template) alert | bootbox title "Child Alert Deletion", text "Do you want to delete all the child alerts generated with <child names>?" (from /signal/alertAdministration/fetchDataForChildAlertDeletion) | "No" (delete only the selected alerts), "Yes" (also delete the sibling child alerts; their names are added to the Delete Alert dialog). Both lead to the Delete Alert dialog |
| Delete scheduled | notification "Success" "Alert(s) deletion is scheduled. <alert names, comma separated>" (top right, hides after 5 s) | |
| Delete with empty Justification | `.messageContainer .alert-danger` "Justification can't be blank." | `.close` (×) |
| Delete refused: linked signals | `.messageContainer .alert-danger` "Cannot delete: <alert name> is used in <N> Signal(s). See Details" | link `a.linked-signals-info-icon2` "See Details" opens /signal/alertAdministration/linkedSignals?configId=<id>&alertType=<type>&deleteLatest=<true/false> in a new tab (separate page, not covered) |
| See Details link for an alert this user/tenant cannot see | /signal/alertAdministration/linkedSignals redirects back to this screen with `.alert-danger` "Alert Configuration not found with id <id>" | (new in e08f65d590) PVS-106500; older builds show the linked-signals page with "null" |
| Delete refused: already queued | "Cannot delete: <alert name> already has a deletion scheduled." (`.alert-danger`) | |
| Delete refused: no run | "Cannot delete: <alert name> has no run to delete." (`.alert-danger`) | |
| Delete refused: running | "Cannot delete: <alert name> is running. Try again after the run finishes." (`.alert-danger`) | |
| Delete refused: system down | "Cannot delete: <alert name>. <systems> cannot be reached right now, so nothing was deleted. Try again when it is back." (`.alert-danger`) | |
| Delete / child check server error | notification "Error" "Error occured while deleting the record" (spelling as in the source) | |
| Disable Alerts(s) | bootbox title "Disable Alert", text "Are you sure you want to disable the Alert(s)?" + name(s) + "Justification", textarea `#disableAlertJustification` (8000-character counter) | `.bootbox .btn-primary` "Disable Alert(s)", `.bootbox .btn-default` "Cancel". Justification is required by the server (same "Justification can't be blank." message) |
| Disable done | notification "Success" "Configuration has been successfully disabled." | |
| Enable Alert(s) | bootbox title "Enable Alert", text "Are you sure you want to enable the Alert(s)?" + name(s) + "Justification", textarea `#enableAlertJustification` | `.bootbox .btn-primary` "Enable Alert(s)", "Cancel" |
| Enable done | notification "Success" "Configuration has been successfully enabled." | |
| Disable / Enable failed | notification "Error" "Error occurred while updating the configuration." or `.alert-danger` "Configuration not found" | |
| Update and Execute Alert(s) | `.update_and_execute_modal` (no id), header "Update and Execute Alert(s)", form `#update_and_run_form`. Date Range `#dateRangeEnum` (Individual / Aggregate / Literature; `.configDateRangeDiv`) or `#dateRangeEnumEvdas` with From `#fromDate` / To `#toDate` (EVDAS; `.evdasDateRangeDiv`). "Evaluate Case Date On" `select[name="evaluateDateAsNonSubmission"]` in `#evaluatedDateAsDiv` (hidden for EVDAS and Literature). Checkboxes `#runNow` "Run Now" (checked) and `#futureSchedule` "Future Schedule" (shows the scheduler `#myScheduler`). Text `#updateAndExecuteInfoDiv` changes with the two checkboxes | submit `#update-and-run-alert`: "Unschedule and Run" on the Scheduled view, "Update and Run" on Unscheduled; disabled when neither checkbox is ticked. **Runs the alert.** `.modal-footer .btn-default` "Close", `.close` (×) |
| Update and Execute with a past start date | notification "Error" "Start Date cannot be past Date" | |
| Alert Pre-Checks | `#alert-pre-execution-check-modal` (class `alert-pre-execution-check-modal`), header "Alert Pre-Checks". Switches (hidden checkboxes; click the `label.switch-sm` around them): `#pvrCheck` "Disable Alerts On PVR Inaccessibility"; under "Disable Alerts On ETL Issues": `#versionAsOf` "Alerts Configured On Version As Of", "Alerts Configured On Latest Version" > `#etlFailure` "ETL Failure Check", `#etlInProgress` "ETL In Progress Check". Section "Auto Handling Of Date Range For Disabled Alerts": `#singleCaseAutoAdjustmentEnabled` "Individual Case Alert (Scheduled)" + select `#icrAutoAdjustmentRule`; `#aggregateAutoAdjustmentEnabled` "Aggregate Alert (Scheduled)" + select `#aggregateAutoAdjustmentRule`. Select options: ALERT_PER_SKIPPED_EXECUTION "Auto-Adjust Date And Execute Alert For Every Skipped Execution", SINGLE_ALERT_FOR_ALL_SKIPPED_EXECUTION "Auto-Adjust Date And Execute A Single Alert For All Skipped Execution", MANUAL_AUTO_ADJUSTMENT "Disable Alert Execution And Enable Based On Manual Intervention". The auto-adjust switches cannot be turned on unless at least one pre-check is on | `#save-alert-pre-check-values` "Save" (disabled until something changes), `.modal-footer .btn-default` "Cancel", `.close` (×). Backdrop is static (outside click does not close) |
| Pre-Checks Save | bootbox (title blank) "The updated configuration will be applicable only for those alerts which are planned to be executed post this configuration update. Do you want to proceed?" | `.bootbox .btn-primary` "Update" (**environment-wide setting**), "Cancel" |
| Delete record (template) | `#deleteModal`, `#deleteModalLabel`, `#nameToDelete`, `#deleteButton` | included on the page, but no trigger on this screen on this build |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/alertAdministration/index.gsp
- grails-app/views/alertAdministration/_alertDateRange.gsp
- grails-app/views/includes/modals/_alert_pre_execution_check_modal.gsp
- grails-app/views/includes/modals/_update_and_execute_modal.gsp
- grails-app/views/includes/widgets/_deleteRecord.gsp
- grails-app/views/includes/layout/_flashErrorsDivs.gsp
- grails-app/views/includes/layout/_topNav.gsp (Settings > Control Panel)
- grails-app/views/apiControlPanel/index.gsp (Alert Administration button)
- grails-app/assets/javascripts/app/pvs/alertAdministration/alertAdministration.js
- grails-app/assets/javascripts/app/pvs/hbs-templates/alert_administration_action_button_61.hbs
- grails-app/assets/javascripts/app/pvs/dataTablesActionButtons.js
- grails-app/assets/javascripts/app/pvs/rxTitleOptions.js
- grails-app/assets/javascripts/application.js (pageDictionary)
- grails-app/taglib/com/reports/RxContainerTagLib.groovy (alertPreCheck tabs and header icons)
- grails-app/controllers/com/rxlogix/AlertAdministrationController.groovy (index, list, editAlertPreCheck, updateAlertPreCheck, disableConfigurations, enableConfigurations, deleteAlerts, validateParams, fetchDataForChildAlertDeletion)
- src/main/groovy/com/rxlogix/controllers/AlertController.groovy (getAlertStatus, isDeletionFailed)
- src/main/groovy/com/rxlogix/Constants.groovy (AlertStatus)
- grails-app/domain/com/rxlogix/config/AlertDeletionData.groovy (FAILED_STATUSES, latestFailureReasons)
- grails-app/i18n/messages.properties
- Commits checked: f00bed7bad, d463a20c23 (PVS-106531), 503510cdf1, 387bd6bfe6 (PVS-106535)
