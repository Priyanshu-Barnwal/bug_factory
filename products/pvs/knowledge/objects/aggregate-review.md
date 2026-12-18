# Aggregate Review (alert list)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (all 35 sampled selectors found; 122 alerts, Show 25; nothing changed) |
| URL | /signal/aggregateCaseAlert/review |
| How to reach it | Alerts > Aggregate Review (menu link `a[href="/signal/aggregateCaseAlert/review"]`; the review action needs ROLE_AGGREGATE_CASE_VIEWER, ROLE_VIEW_ALL or a FAERS/VAERS/VigiBase/JADER configuration role) |

The alert DETAILS page that the Alert Name link opens is on the PVS-NG (Angular) host (pvsng-...), path
/alerts/aggregateCaseAlert/details. Its source is not in this checkout and it is **not covered by this map**.
The link target is built from the configuration values `signal.angular.app.base.url` +
`signal.angular.app.alert.details`; when the base URL is empty the link falls back to the classic
/signal/aggregateCaseAlert/details page instead.

If the user's preference "cumulative alert" (`isCumulativeAlertEnabled`) is on, this same URL renders the
cumulative details screen instead of this list.

There are no tabs on this screen (no Archived tab); archived executions are reached from the details page.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Page heading | `.rxmain-container-header-label` (the visible one) | Aggregate Review | text | message key `app.aggregated.case.review`. Browser title is the same. A hidden "Edit Dashboard" dialog on the page uses the same class and comes first: filter to the visible element |
| Column chooser | `#dropdownMenu1` | (list icon, tooltip "Add/Remove Columns") | dropdown | `accesskey="c"`. Opens a menu holding `#tableColumns` |
| Column chooser list | `#tableColumns` | Name / Show | table | one row per column, filled by script |
| Column show/hide checkbox | `#tableColumns .chk-table-columns[data-columns="<n>"]` | (column name in the same row) | checkbox | `<n>` is the column index (see Column headers). Clicking the row also toggles it. The last visible column's checkbox is disabled. The grid saves its state (stateSave), so hidden columns stay hidden on reload in the same browser |
| Filter bar | `#search-control` | | container | script moves it next to `#dropdownMenu1` and makes it visible |
| Select Users filter | `#alertsFilter` | Select Users | select2 (multiple) | `name="alertsFilter"`, label `label[for="alertsFilter"]`, wrapper `#dropdownUsers`. No placeholder. Options come from /signal/user/searchUsersAndGroupsForFilterAlertsAndSignals and include "Mine (I'm the owner)", "Assigned To Me", "Shared With Me", users and groups. A change saves the choice in the session and reloads the grid. The last choice is kept in hidden `#filterVals` |
| Search box | `#custom-search` | Search | input | label `label[for="custom-search"]` inside `#custom-search-label`. Filters the grid about 1.5 s after the last key up (server-side search) |
| Grid | `#simpleCaseAlerts` | | DataTable, server-side, scrollX | classes `simple-alert-table pv-list-table`. Wrapper `#simpleCaseAlerts_wrapper`. Data from /signal/aggregateCaseAlert/listConfig?adhocRun=false. Default sort: Last Execution, descending |
| Column headers | `#simpleCaseAlerts_wrapper .dt-scroll-head th` containing the label | Alert Name, Product, Description, Data Source, PEC Count, Closed PEC, Alert Priority, Date Range, Last Modified, Last Execution, State, Action | header | with scrollX the visible header is a copy in the scroll head; the original `#simpleCaseAlerts thead` row is a zero-height sizing row. Indexes 0-11 in this order when all show. "Closed PEC" shows only when config `show.all.dispositions` is false (then indexes after it shift by one). "State" shows only when Alert Level Review is enabled for aggregate alerts. Sortable: Alert Name, Description, Data Source, PEC Count, Closed PEC, Last Modified, Last Execution. Not sortable: Product, Alert Priority, Date Range, State, Action. "Product" and "PEC Count" are fixed text, not message keys |
| Alert Name link | `#simpleCaseAlerts td.check-role-access a` (or `a[href*="configId=<id>"]`) | (alert name) | link | opens the Angular details page on the PVS-NG host: /alerts/aggregateCaseAlert/details?callingScreen=review&configId=<id>&isAlertBursting=<true/false>. If the user has no role for the row's data source (FAERS, VAERS, VigiBase, JADER), the click is blocked and a warning shows |
| Product cell | `#simpleCaseAlerts td:nth-child(2)` | (product names) | text | `.col-container .col-height`. Data-mining variable alerts show "variable  (products)" |
| View All (Product / Description) | `#simpleCaseAlerts a.view-all` | (… icon, title "View All") | link, popover | class `ico-dots`. Shown only when the text overflows the cell; full text is in its `more-data` attribute |
| Description cell | `#simpleCaseAlerts td:nth-child(3)` | (description) | text | shows `-` when empty |
| Data Source cell | `#simpleCaseAlerts td:nth-child(4) span` | (e.g. Safety DB, FAERS) | text | |
| State link | `#simpleCaseAlerts a[href*="/signal/alertLevelReview/details?id="]` | (alert level review state) | link (button style) | classes `btn btn-default btn-xs openShareWithModal`. Opens /signal/alertLevelReview/details?id=<alertLevelReviewId>&isAlertBursting=<true/false> in this host. Empty cell when the user may not review it (read-only share, or grouped master-template child) |
| Row actions cell | `#simpleCaseAlerts td div.btn-group` | | button group | hidden until the mouse is over the cell (class `dataTableHideCellContent` is removed on hover) |
| Share (row action) | `#simpleCaseAlerts a.openShareWithModal[data-target="#sharedWithModal"]` (one row: `a.openShareWithModal[id="<executed config id>"]`) | Share | button | class `btn btn-success btn-xs`. The link's id is the numeric executed-configuration id. Shown only when the user has a share role (ROLE_SHARE_ALL, ROLE_SHARE_GROUP, ROLE_ADMIN, ROLE_SHARE_DASHBOARD) and the alert is not read-only, or the user is the owner or an admin. Opens `#sharedWithModal`. This is the only row action on this build |
| Hidden row flags | `#simpleCaseAlerts input.isAutoSharedWith`, `input.isAlertBursting` | | hidden input | values `true`/`false` per row |
| Rows per page | `select[name="simpleCaseAlerts_length"]` | Show 25 | select | options 25, 50, 100, 200, 500 |
| Entries info | `#simpleCaseAlerts_info` | Showing 1 to 25 of N entries | text | |
| Paging | `#simpleCaseAlerts_wrapper .dt-paging` | (first, previous, page numbers, next, last; chevron icons) | links | "full_numbers" type. Exact button markup to confirm live |
| Page messages | `.alert-success`, `.alert-warning`, `.alert-danger` above the grid | | alert | rendered by `/includes/layout/flashErrorsDivs` |

## Waits

- Screen loaded: `#simpleCaseAlerts_info` shows "Showing 1 to … of N entries" (or "Showing 0 to 0 of 0 entries") and `#simpleCaseAlerts tbody tr` is present; `#search-control` is visible.
- After a search: wait at least 1.5 s after typing, then the info text / rows change.
- After a Select Users change: the grid reloads (info text changes).
- After Share > Update: the page reloads (the form posts to /signal/aggregateCaseAlert/editShare and redirects back to the review) with a success or warning message.
- After clicking Alert Name: the browser moves to the PVS-NG host (not covered here).

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Share (row action) | `#sharedWithModal`, title `#myModalLabel` "Share With Users". Current shares in `#sharedWithGroupList` (Group:) and `#sharedWithUserList` (User:). Select2 `#sharedWith` (`name="sharedWith"`, label "Share With") | `#edit` "Update" (class `shareBtn`, submits `form#shareForm` to editShare; disabled after one click), `.modal-footer .btn-default` "Cancel", `.close` (×). Hidden fields `#executedConfigId`, `#updatedSharedWith`, `#readOnlyList`, `#isAlertBursting` |
| Share saved | "Share With updated successfully for <alert name> alert" (`.alert-success`) | |
| Share failed | "Unable to Share configuration: <alert name>" (`.alert-warning`) | |
| No data-source access on Alert Name click | notification "Warning" / "You don't have access to perform this action" (top right, hides after 5 s) | |
| Spotfire not ready | `#spotfireNotReady`, title "Warning", text "Data Analysis file generation is not complete. Please try to open it later." | `.previous-followUp` "Close". No trigger on this list on this build |
| Select All Case Numbers | `#copyCaseNumberModel`, textarea `#caseNumbers` | "Close", "Save changes". Included on the page but no trigger on this list on this build |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/aggregateCaseAlert/review.gsp
- grails-app/views/aggregateCaseAlert/includes/_caseNumberModal.gsp
- grails-app/views/singleCaseAlert/includes/_sporfireWarningModal.gsp
- grails-app/views/includes/modals/_sharedWithModal.gsp
- grails-app/views/includes/layout/_flashErrorsDivs.gsp
- grails-app/views/includes/layout/_topNav.gsp
- grails-app/assets/javascripts/app/pvs/alerts_review/simple_case_alert_review.js
- grails-app/assets/javascripts/app/pvs/rxTitleOptions.js
- grails-app/assets/javascripts/app/pvs/dataTablesActionButtons.js
- grails-app/assets/javascripts/app/pvs/pvs_app_widget.js
- grails-app/assets/javascripts/app/pvs/common/rx_alert_utils.js
- grails-app/assets/javascripts/app/pvs/userGroupSelect.js
- grails-app/assets/javascripts/application.js (insertFilterDropDown)
- grails-app/assets/javascripts/i18n/en.json
- grails-app/taglib/com/reports/RxContainerTagLib.groovy
- grails-app/taglib/signal/PvSignalTagLib.groovy (initializeUsersAndGroupsElement, initializeShareWithElement)
- grails-app/controllers/com/rxlogix/AggregateCaseAlertController.groovy (review, editShare)
- src/main/groovy/com/rxlogix/controllers/AlertController.groovy (listConfig row fields)
- grails-app/services/com/rxlogix/UserService.groovy (hasAccessShareWith)
- grails-app/conf/application.groovy (signal.angular.app.* keys)
- src/main/groovy/com/rxlogix/Constants.groovy (FilterOptions)
- grails-app/i18n/messages.properties
