# Signal list (Signal Summary)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (206 signals, Show 25; 21 of 23 sampled ids found; pager fixed to `.dt-paging`; `#deleteSignalJustification` exists only inside the delete dialog; nothing changed) |
| URL | /signal/validatedSignal/index (from the dashboard: /signal/validatedSignal/index?callingScreen=dashboard) |
| How to reach it | left menu Signal > Signal Summary, or the dashboard "Signals" tile (needs one of ROLE_SIGNAL_MANAGEMENT_CONFIGURATION, _REVIEWER, _VIEWER or ROLE_VIEW_ALL to load the grid) |

The browser tab title is "Signal Summary" (`app.signal.summary`); the panel heading is "Signals" (`app.label.signals`).
The menu group label is "Signal" (`app.menu.signal`).

When the page is opened from the dashboard (`callingScreen=dashboard`) the Select Users filter is remembered separately
(session attribute `signalFilterFromDashboard`, hidden field `#filterValsForDashboard`) from the normal page
(`signalFilter`, `#filterVals`). A filter set on one is not applied to the other.

Which columns show is decided by the user's field selection (view instance), so a column can be missing for one
login and present for another. New Cases and Follow-Up Cases show only when signal-linked EDA is enabled
(`signalLinkedEdaEnabled`) **and** the field is selected.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Page container | `#accordion-pvs-analysis` | | container | |
| Panel heading | `.rxmain-container-header-label` (first on the page) | Signals | text | |
| Page messages area | `.messageContainer` | | container | error and success alerts from Delete are put here by script (`.alert-danger`, `.alert-success`) |
| List menu (hamburger) | `#reportIconMenu > .dropdown-toggle` | (list icon) | dropdown | the menu `ul.ul-ddm` opens on **mouse-over** of `#reportIconMenu` and closes on mouse-out, not only on click |
| Filters (menu item) | `#toggle-column-filters` | Filters | link | shows or hides the column filter row `.yadcf-filter-wrapper`. Hiding it also clears every column filter |
| Field Selection (menu item) | `#configureValidatedSignalFields` | Field Selection | link | opens the field selection bar `#validatedSignalFields` |
| Signal Tracker Export (menu item) | `#exportTypes` (inside `.export_icon_signal`) | Signal Tracker Export | link | exports XLSX of the grid; selected rows only if any are ticked. The script sets the href at click time |
| Create Signal (menu item) | `#create-signal` | Create Signal | link | goes to /signal/validatedSignal/create. Only for ROLE_SIGNAL_MANAGEMENT_CONFIGURATION. See [[signal-create]] |
| Pin to top (each menu item) | `.pin-unpin-rotate[data-id="#ic-toggle-column-filters"]` (or `#ic-configureValidatedSignalFields`, `#ic-exportTypes`, `#ic-create-signal`) | (pin icon, title "Pin to top" / "Unpin") | toggle | shows a success toast "<name> is Pinned" / "is Unpinned" |
| Filter (pinned icon) | `#ic-toggle-column-filters` | (filter icon, title "Filter") | link | shown only when pinned. In the template this link is not closed before the next one, so the browser may nest or split them; check live |
| Choose fields (pinned icon) | `#ic-configureValidatedSignalFields` | (gear icon, title "Choose fields") | link | shown only when pinned |
| Signal Tracker Export (pinned icon) | `#ic-exportTypes` | (export icon, title "Signal Tracker Export") | link | shown only when pinned |
| Create Signal (pinned icon) | `#ic-create-signal` | (plus icon, title "Create Signal") | link | shown only when pinned and the user has ROLE_SIGNAL_MANAGEMENT_CONFIGURATION |
| Select Users filter | `#alertsFilter` | Select Users | select2 | built by `g:initializeUsersAndGroupsElement` (alertType signalFilter). Changing it reloads the grid. Remembered in the session |
| Search box | `#custom-search` | Search | input | searches the grid about 1.5 s after the last key press. Cleared on page load |
| Grid | `#validatedSignalsTable` | | DataTable, server-side | wrapper `#validatedSignalsTable_wrapper`. Data from /signal/validatedSignal/list. 25 rows per page by default (25, 50, 100, 200, 500). Has horizontal scroll, so DataTables copies the header into `.dt-scroll-head` |
| Select all rows | `#select-all` | | checkbox | ticks every row on the current page. Ticked rows are kept per page in sessionStorage `signalCheckedBox` |
| Row checkbox | `.copy-select[data-id="<signal id>"]` | | checkbox | class `alert-check-box` too |
| Signal name link | `#validatedSignalsTable a[href^="details?id="]` | (signal name) | link | relative link, opens /signal/validatedSignal/details?id=<signal id>. See [[signal-details]] |
| New Cases count link | `#validatedSignalsTable a[href*="isNew=true"]` | (number) | link | opens the Angular early detection page in a new tab. Shows "-" or "0" without a link |
| Follow-Up Cases count link | `#validatedSignalsTable a[href*="followUpExists=true"]` | (number) | link | as above |
| Row Delete button | `a.delete-signal-button[data-instanceid="<signal id>"]` | Delete | button | only for users with both ROLE_ADMIN and ROLE_SIGNAL_MANAGEMENT_CONFIGURATION; others see a disabled `a.btn.disabled` "Delete". Sits in `.hidden-btn`, shown on row hover. If rows are ticked, Delete acts on all ticked rows, not just this one |
| Row action caret | `.hidden-btn .dropdown-toggle` in the row | (caret) | dropdown | opens `ul.signal-action-dropdown` |
| Add to Watchlist (row menu) | `.add-to-watchlist-button[data-instanceid="<signal id>"]` | Add to Watchlist | menu item | shown when the signal is not on the watchlist. Acts on ticked rows if any |
| Remove from Watchlist (row menu) | `.remove-from-watchlist-button[data-instanceid="<signal id>"]` | Remove from Watchlist | menu item | shown when the signal is on the watchlist |
| Column headers | `#validatedSignalsTable th[data-field="<field>"]` | see the list below | header | may match twice because of the scroll-head copy; use the visible one (inside `.dt-scroll-head`) |
| Column filter inputs | `#yadcf-filter-validatedSignalsTable-<n>` | | input | visible after Filters. `<n>` is the column index (0 = checkbox). Only searchable columns get one. Filters are kept in sessionStorage `signal_filterMap_<view id>` and come back after a reload |
| Rows per page | `#validatedSignalsTable_wrapper select` in the bottom bar | Show | select | |
| Pagination | `#validatedSignalsTable_wrapper .dt-paging` | (chevrons) | pager | `#validatedSignalsTable_paginate` (from source) does not exist on the live page |
| Field selection bar | `#validatedSignalFields` | | side panel | Save `#btnSaveListConfig` (title "Save Changes"), Cancel `#btnCloseListConfig` (title "Cancel Changes") |

### Grid columns (data-field, English label from messages.properties)

| Index | data-field | Label | Searchable (column filter) | Sortable |
|---|---|---|---|---|
| 0 | checkbox | (select-all box) | no | no |
| 1 | name | Signal Name | yes | yes |
| 2 | productName | Product Name | yes | yes |
| 3 | eventName | Event Name | yes | yes |
| 4 | noOfPec | PEC Count | no | yes |
| 5 | noOfCases | Case Count | no | yes |
| 6 | newCasesCount | New Cases | no | yes |
| 7 | followUpsCount | Follow-Up Cases | no | yes |
| 8 | monitoringStatus | Disposition | yes | yes |
| 9 | topicCategory | Risk/Topic Category | yes | no |
| 10 | assignedTo | Assigned To | yes | no |
| 11 | priority | Priority | yes | yes |
| 12 | actions | Actions | no | no |
| 13 | detectedDate | Detected Date | yes | yes |
| 14 | status | Status | yes | yes |
| 15 | dateClosed | Date Closed | yes | yes |
| 16 | dueIn | Due In | no | no |
| 17 | signalSource | Signal Source | yes | no |
| 18 | actionTaken | Action Taken | yes | no |
| 19 | signalOutcome | Signal Outcome | yes | no |
| 20 | signaId | Signal ID | no | yes |
| 21 | action | Action | no | no |

Note the Signal ID header's data-field is spelled `signaId` (missing "l") in the template. The indexes are the
template positions; hidden columns still count, so filter ids keep these numbers.

## Waits

- Screen loaded: `#validatedSignalsTable tbody tr` is present (data rows, or the "No data available in table" / "No matching records found" row).
- After a Select Users change, search text, or column filter (600 ms delay): the grid redraws.
- After Add to / Remove from Watchlist: success toast "<n> signal(s) added to watchlist" / "<n> signal(s) removed from watchlist", ticked rows are cleared and the grid reloads in place.
- After Delete (confirm): success toast "Successfully deleted signal(s)." plus the deleted names, and the grid reloads.
- After Signal Tracker Export: a file download starts.
- Toasts are top-right `.notifyjs-metro-base` popups that hide after about 5 seconds.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Delete | bootbox dialog `.bootbox.modal`, title "Delete Signal", text "Are you sure you want to delete the Signal(s)?", then the signal names and "Justification" with textarea `#deleteSignalJustification` (8000 character counter) | `.bootbox .btn-danger` "Delete", `.bootbox .btn-default` "Cancel" |
| Delete with blank justification (spaces only) | warning toast "Justification is mandatory." | |
| Delete with empty justification (server check) | error alert in `.messageContainer`: "Justification can't be blank." | `.close` |
| Delete refused because the signal has validated observations | error alert in `.messageContainer` ending "attached to the current Signal." with link `a.linked-pec-info-icon` "See Details" (opens validatedObservations in a new tab) | `.close` |
| Delete failed | error toast "Some error occurred while deleting the signal(s)." | |
| Watchlist failure | error toast "Failed to add signals to watchlist" / "Failed to remove signals from watchlist" / "Action failed" | |
| Pin / unpin | success toast "<item> is Pinned" / "<item> is Unpinned" | |
| Download report (memo) | `#downloadReportModal` (opened by `.downloadMemoReport` links if present in the grid) | `.close` |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/validatedSignal/index.gsp
- grails-app/assets/javascripts/app/pvs/validated_signal/validated_signal.js
- grails-app/assets/javascripts/app/pvs/hbs-templates/signal_management_action_button.hbs (loaded but not used by the grid on this build)
- grails-app/views/template/_fieldConfiguration.gsp
- grails-app/views/includes/modals/_downloadReportDatePickerModal.gsp
- grails-app/views/includes/layout/_topNav.gsp (menu)
- grails-app/views/dashboard/index.gsp (Signals tile link)
- grails-app/controllers/com/rxlogix/ValidatedSignalController.groovy (index, list, exportReport, deleteValidatedSignals, addToWatchlist, removeFromWatchlist)
- grails-app/assets/javascripts/app/jquery.core.js (toast)
- grails-app/i18n/messages.properties
