# Literature Review (review list)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (all 23 sampled selectors found; first alert newLit25thSept; nothing changed) |
| URL | /signal/literatureAlert/review |
| How to reach it | Alerts > Literature Review (needs ROLE_LITERATURE_CASE_CONFIGURATION, ROLE_LITERATURE_CASE_REVIEWER, ROLE_LITERATURE_CASE_VIEWER or ROLE_VIEW_ALL) |

Page title and container title are "Literature Review" (message key `app.new.literature.review`). The grid lists
**executed literature alert configurations** (one row per run), not articles. The articles are on the details screen
(see [[literature-alert-details]]).

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Container heading | `label.rxmain-container-header-label` | Literature Review | text | |
| Columns menu (Add/Remove Columns) | `#dropdownMenu1` | (list icon, title "Add/Remove Columns") | dropdown | opens the column picker table `#tableColumns` (Name / Show checkboxes), filled by script |
| Search and user filter strip | `#search-control` | | container | hidden in the markup; the script moves it next to `#dropdownMenu1` and makes it visible |
| Select Users filter | `#alertsFilter` | Select Users | select2 | built by `g:initializeUsersAndGroupsElement` (alertType `literatureFilter`). Changing it saves the choice in the session (`changeFilterAttributes`) and reloads the grid. Previous choice is kept in hidden `#filterVals` |
| Search box | `#custom-search` | Search | input | filters the grid about 1.5 s after the last key-up |
| Grid | `#simpleCaseAlerts` | | DataTable, server-side | class `simple-alert-table` (the id is a leftover from Individual Case Review; this is still the literature grid). Wrapper `#simpleCaseAlerts_wrapper`. Data from `/signal/literatureAlert/listByLiteratureConfiguration`. Default sort: 8th column (Last Execution), descending |
| Alert name link | `#simpleCaseAlerts a[href*="/literatureAlert/details?callingScreen=review"]` | (alert name) | link | goes to `/signal/literatureAlert/details?callingScreen=review&configId=<executed config id>` |
| Search String "View All" | `#simpleCaseAlerts .view-all` | (… icon) | popover trigger | long search strings are shortened with an ellipsis |
| Share button | `#simpleCaseAlerts a[data-target="#sharedWithModal"]` | Share | button | in the Action column. Shown only when the row has share access. Hidden until the mouse is over the cell (`dataTableHideCellContent`). **Its id is the numeric executed config id**, so do not select it by id |
| Column header: Alert Name | `#simpleCaseAlerts_wrapper .dt-scroll-head th` with text | Alert Name | header | |
| Column header: Search String | as above | Search String | header | fixed English text in the template (not from messages.properties) |
| Column header: Article Count | as above | Article Count | header | fixed English text in the template |
| Column header: Date Range | as above | Date Range | header | not sortable |
| Column header: Data Source | as above | Data Source | header | pubmed or embase |
| Column header: Modified By | as above | Modified By | header | |
| Column header: Last Modified | as above | Last Modified | header | data field `lastUpdated` |
| Column header: Last Execution | as above | Last Execution | header | data field `dateCreated`; default sort |
| Column header: Action | as above | Action | header | holds the Share button |
| Rows per page | `select[name="simpleCaseAlerts_length"]` | Show | select | 25 (default), 50, 100, 200, 500 |
| Paging | `#simpleCaseAlerts_wrapper .dt-paging` | (chevron icons) | links | full_numbers paging |

## Waits

- Screen loaded: `#simpleCaseAlerts tbody tr` is present and `#simpleCaseAlerts_processing` is hidden; `#search-control` is visible.
- After a Select Users change or a search: the grid redraws. The search waits about 1.5 s after typing stops.
- After Update in the Share dialog: the form submits (`editShare`) and the page reloads with a flash message.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Share | `#sharedWithModal`, title `#myModalLabel` "Share With Users". Current shares `#sharedWithGroupList` (Group), `#sharedWithUserList` (User). Share With field `#sharedWith` (select2). Hidden `#executedConfigId` is set from the clicked button | `#edit` "Update" (submit), "Cancel" (`[data-dismiss="modal"]`), `.close` (×) |
| Page messages | rendered by `/includes/layout/flashErrorsDivs` inside the container, above the grid | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/literatureAlert/review.gsp
- grails-app/assets/javascripts/app/pvs/alerts_review/literature/literature_alert_review.js
- grails-app/assets/javascripts/app/pvs/dataTablesActionButtons.js
- grails-app/assets/javascripts/app/pvs/rxTitleOptions.js
- grails-app/assets/javascripts/app/pvs/common/rx_alert_utils.js (initializeShareWithValues)
- grails-app/assets/javascripts/application.js (insertFilterDropDown)
- grails-app/assets/javascripts/i18n/en.json
- grails-app/views/includes/modals/_sharedWithModal.gsp
- grails-app/views/includes/layout/_topNav.gsp
- grails-app/taglib/com/reports/RxContainerTagLib.groovy
- grails-app/taglib/signal/PvSignalTagLib.groovy (initializeUsersAndGroupsElement, initializeShareWithElement)
- grails-app/controllers/com/rxlogix/config/LiteratureAlertController.groovy (review, listByLiteratureConfiguration, details)
- grails-app/i18n/messages.properties
