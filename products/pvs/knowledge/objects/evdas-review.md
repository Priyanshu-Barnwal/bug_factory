# EVDAS Review (review list)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (all 24 sampled selectors found; 1 alert listed, TestEVDAS-21Sep; nothing changed) |
| URL | /signal/evdasAlert/review |
| How to reach it | Alerts > EVDAS Review (menu shows only when the tenant property `signal.evdas.enabled` is on and the user has ROLE_EVDAS_CASE_CONFIGURATION, ROLE_EVDAS_CASE_REVIEWER, ROLE_EVDAS_CASE_VIEWER or ROLE_VIEW_ALL) |

Page title and container title are "EVDAS Review" (message key `app.evdas.review`). The grid lists **executed EVDAS
alert configurations** (one row per alert run), not PECs. The PECs are on the details screen (see [[evdas-alert-details]]).

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Container heading | `label.rxmain-container-header-label` (rendered by `rx:container`) | EVDAS Review | text | |
| Columns menu (Add/Remove Columns) | `#dropdownMenu1` | (list icon, title "Add/Remove Columns") | dropdown | opens the column picker table `#tableColumns` (Name / Show checkboxes), filled by script |
| Search and user filter strip | `#search-control` | | container | hidden in the markup (`visibility: hidden`); the script moves it next to `#dropdownMenu1` and makes it visible |
| Select Users filter | `#alertsFilter` | Select Users | select2 | built by `g:initializeUsersAndGroupsElement` (alertType `evdas`). Changing it saves the choice in the session (`changeFilterAttributes`) and reloads the grid. Previous choice is kept in hidden `#filterVals` |
| Search box | `#custom-search` | Search | input | filters the grid about 1.5 s after the last key-up |
| Grid | `#evdasAlerts` | | DataTable, server-side | class `evdas-alert-table`. Wrapper `#evdasAlerts_wrapper`. Data from `/signal/evdasAlert/listConfig`. Default sort: Last Modified, descending. State is saved (sort, page length) but the search is cleared on load |
| Alert name link | `#evdasAlerts a[href*="/evdasAlert/details?callingScreen=review"]` | (alert name) | link | goes to `/signal/evdasAlert/details?callingScreen=review&configId=<executed config id>` |
| Description "View All" | `#evdasAlerts .view-all` | (… icon, title "View All") | popover trigger | shows the full description |
| Share button | `#evdasAlerts a[data-target="#sharedWithModal"]` | Share | button | in the Action column. Shown only when the row has share access (`IsShareWithAccess`). Hidden until the mouse is over the cell (class `dataTableHideCellContent`). **Its id is the numeric executed config id**, so do not select it by id |
| Column header: Alert Name | `#evdasAlerts_wrapper .dt-scroll-head th` with text | Alert Name | header | sortable |
| Column header: Description | as above | Description | header | |
| Column header: Product/Substance | as above | Product/Substance | header | not sortable |
| Column header: PEC Count | as above | PEC Count | header | sortable |
| Column header: New PEC | as above | New PEC | header | sortable |
| Column header: Closed PEC | as above | Closed PEC | header | sortable |
| Column header: Alert Priority | as above | Alert Priority | header | not sortable |
| Column header: Date Range | as above | Date Range | header | not sortable |
| Column header: Last Modified | as above | Last Modified | header | default sort column |
| Column header: Last Execution | as above | Last Execution | header | |
| Column header: Action | as above | Action | header | holds the Share button |
| Rows per page | `select[name="evdasAlerts_length"]` | Show | select | 25 (default), 50, 100, 200, 500 |
| Paging | `#evdasAlerts_wrapper .dt-paging` | (chevron icons) | links | full_numbers paging |

## Waits

- Screen loaded: `#evdasAlerts tbody tr` is present and the DataTables processing indicator (`#evdasAlerts_processing`) is hidden; `#search-control` is visible.
- After a Select Users change or a search: the grid redraws (processing indicator shows and hides again). The search waits about 1.5 s after typing stops.
- After Update in the Share dialog: the form submits (`editShare`) and the page reloads with a flash message.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Share | `#sharedWithModal`, title `#myModalLabel` "Share With Users". Current shares: `#sharedWithGroupList` (Group), `#sharedWithUserList` (User). Share With field `#sharedWith` (select2, class `sharedWithControl`). Hidden `#executedConfigId` is set from the clicked button | `#edit` "Update" (submit, class `shareBtn`), "Cancel" (`[data-dismiss="modal"]`), `.close` (×) |
| Page messages | rendered by `/includes/layout/flashErrorsDivs` inside the container, above the grid | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/evdasAlert/review.gsp
- grails-app/assets/javascripts/app/pvs/alerts_review/evdas_alert_review.js
- grails-app/assets/javascripts/app/pvs/dataTablesActionButtons.js
- grails-app/assets/javascripts/app/pvs/rxTitleOptions.js
- grails-app/assets/javascripts/app/pvs/common/rx_alert_utils.js (initializeShareWithValues)
- grails-app/assets/javascripts/application.js (insertFilterDropDown)
- grails-app/assets/javascripts/i18n/en.json
- grails-app/views/includes/modals/_sharedWithModal.gsp
- grails-app/views/includes/layout/_topNav.gsp
- grails-app/taglib/com/reports/RxContainerTagLib.groovy
- grails-app/taglib/signal/PvSignalTagLib.groovy (initializeUsersAndGroupsElement, initializeShareWithElement)
- grails-app/controllers/com/rxlogix/EvdasAlertController.groovy (review, listConfig, details)
- grails-app/i18n/messages.properties
