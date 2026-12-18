# Adhoc Observation (review list)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a (refreshed 2026-10-28; first built from the 7.6.0-M1 export); refreshed 2026-11-13 against 89793db687 (priority badge PVS-97591; no selector removed) |
| Built | 2026-10-28, by Abhishek Singh |
| Checked live | yes, 76-siab-mt, 2026-10-28 (grid had 1 row; Undo Disposition Change not seen) |
| URL | /signal/adHocAlert/index |
| How to reach it | Alerts > Adhoc Observation (needs ROLE_AD_HOC_CRUD or ROLE_VIEW_ALL) |

The menu label and page title come from `AdhocObservationLabelUtil` (message key `ad.hoc.review.label`). On
this build they show "Adhoc Observation". A tenant can relabel them.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Breadcrumb / page heading | `.whitestrip .p18` | Adhoc Observation | text | |
| Only tab | `#detail-tabs a[href="#details"]` | Alert List | tab | the tab is hidden with CSS (`visibility: hidden`) |
| Select Users filter | `#alertsFilter` | Select Users | select2 | built by `g:initializeUsersAndGroupsElement`. Changing it reloads the grid |
| Search box | `#custom-search` | Search | input | filters the grid on keyup. The script moves `#search-control` into the grid header |
| Field Selection (pinned icon) | `#ic-configureAdhocFields` | (gear icon, title "Choose fields") | link | shown only when pinned |
| Export to (pinned icon) | `span#exportTypes.grid-pin` | (export icon, title "Export to") | dropdown | shown only when pinned. **The id `exportTypes` appears twice**, so use the class too |
| Disposition (pinned icon) | `#dispositionTypes2` | (checkbox icon, title "Disposition") | dropdown | the menu inside is `ul#dispositionTypes`, which also has a duplicate id |
| Filter toggle (pinned icon) | `#ic-toggle-column-filters` | (filter icon, title "Filter") | link | shows or hides the column filter row (`.yadcf-filter-wrapper`) |
| List menu (hamburger) | `#reportIconMenu > .dropdown-toggle` | (list icon) | dropdown | opens the menu with Field Selection, Export To, Disposition and Filters |
| Field Selection (menu item) | `#configureAdhocFields` | Field Selection | link | opens the field configuration bar `adhocFields` |
| Export To (menu item) | `#reportIconMenu .exportPanel` | Export To | submenu | its items are `a.export-report` |
| Export to Word / Excel / PDF | `a.export-report[href*="outputFormat=DOCX"]` (or `XLSX`, `PDF`) | Save as Word / Save as Excel / Save as PDF | link | export runs asynchronously (asyncExportHandler) |
| Disposition (menu item) | `#reportIconMenu .dropdown-submenu .grid-menu-tooltip` containing "Disposition" | Disposition | submenu | the options are filled in by script |
| Filters (menu item) | `#toggle-column-filters` | Filters | link | same as the filter icon |
| Pin to top (each menu item) | `.pin-unpin-rotate[data-id="#ic-configureAdhocFields"]` (or `#exportTypes`, `#dispositionTypes2`, `#ic-toggle-column-filters`) | (pin icon, title "Pin to top") | toggle | |
| Grid | `#alertsDetailsTable` | | DataTable, server-side | wrapper `#alertsDetailsTable_wrapper`. Data comes from `/signal/adHocAlert/list` |
| Select all rows | `#select-all` | | checkbox | |
| Row checkbox | `.copy-select[data-id="<alert id>"]` | | checkbox | class `alert-check-box` too |
| Row action menu | `td.dropDown .dropdown-toggle` | (⋮) | dropdown | a chat icon `.mdi-chat.comment` shows when the row has a comment |
| Comments (row menu) | `.comment-icon[data-id="<alert id>"]` | Comments | menu item | opens `#commentsModal` |
| Undo Disposition Change (row menu) | `.undo-alert-disposition[data-id="<alert id>"]` | Undo Disposition Change | menu item, popover | not confirmed live (the row had no disposition change). Disabled-looking (opacity 0.65) when not allowed. Shown only for admins or the user who made the last change, and not once validation state is reached |
| Observation name link | `#alertsDetailsTable a[href*="/adHocAlert/alertDetail?id="]` | (observation name) | link | opens the detail screen |
| Priority cell | `td.priorityParent` | | popover trigger | only when priority is enabled. Opens `#priorityPopover`. Since PVS-97591 a priority with an abbreviation shows as a coloured circle `span.ico-circle` (abbreviation inside) instead of the icon |
| Current Disposition buttons | `td.dispositionAction` | (disposition names) | buttons or drop-down | `alert.disposition.useDropdown` decides which |
| Assigned To | `.assignedToSelect` | | select2 per row | |
| Column headers | `#alertsDetailsTable th[data-field="<field>"]` | from configuration | header | fields: `priority`, `name`, `productSelection`, `eventSelection`, `issueTracked`, `numOfIcsrs`, `initDataSrc`, `signalsAndTopics`, `currentDisposition`, `disposition`, `assignedTo`, `detectedDate`, `dueIn`, `dueDate`, `dispLastChange`. Labels and which columns show come from the view instance and the adhoc configuration, not fixed text |
| Signal link in Signals/Topics | `#alertsDetailsTable a[data-signal-id]` | (signal name) | link | goes to the validated signal details page. Each link sits in its own `span.click`; from 3b7c034a3a the separating comma is inside that span (after the link), and the cell wrapper `div.cell-break.word-wrap-break-word.col-max-150` now has a valid class. The link title (signal disposition) is HTML-escaped. Shows `-` when there are no signals |
| Column filter inputs | `#yadcf-filter-alertsDetailsTable-<n>` | | input | visible after Filters. `<n>` is the column index; on 76-siab-mt the filters start at 3 (priority) |
| Rows per page | `select[name="alertsDetailsTable_length"]` | | select | the script also listens for `.dt-pagination`, but that class is not on this build's page |

## Waits

- Screen loaded: `#alertsDetailsTable tbody tr` is present and the DataTables "processing" indicator is hidden (`#alertsDetailsTable_processing` not visible).
- After a Select Users change or a search: the grid redraws (rows change, "processing" goes away).
- After a disposition change: the row's `td.currentDisposition` text changes and the grid reloads.
- After saving a comment: `#commentsModal` closes and the grid reloads. The row shows `.mdi-chat.comment`.
- After an export: a download starts or an export-job message appears (asyncExport).

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Comments | `#commentsModal` (textarea `#commentNotes`, placeholder "Add your comments here...") | radios `#current` "Current Observation" / `#allSelected` "Selected Observations (n)". Buttons: `.addAdhocComment` "Add" (disabled while empty), `.previous-followUp` "Close", `.close` (×) |
| Disposition justification | `#dispositionJustificationPopover` | `#confirmJustification`, `#cancelJustification`, `#addNewJustification`, textarea `#edit-box`. The ids `edit-box`, `confirmJustification` and `cancelJustification` are repeated in the priority popover |
| Disposition to a signal | `#dispositionSignalPopover` | search `#signal-search`, list `#signal-list`, `#addNewSignal`, `#newSignalName`, `#newSignalJustification`, `#createSignal`, `#cancelSignal` |
| Priority change | `#priorityPopover`, then `#priorityJustificationPopover` | `#confirmJustification`, `#cancelJustification` |
| Undo disposition (row popover) | `.editedJustification` textarea in the popover | `#confirmUndoJustification` (Save), `#cancelUndoJustification` (Close) |
| Revert justification modal | `#revertJustificationModal` | `#confirmUndoJustification`, `#cancelUndoJustification` |
| Page messages | rendered by `/includes/layout/flashErrorsDivs`, placed between the breadcrumb and the tab (PVS-104882) | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|
| 76-siab-mt | 1 observation in the grid (2026-10-28) | grid, row menu, comments. Column labels seen: Priority, Alert Name, Product, Event, Issue Previously Tracked, Number of ICSRs1, Signal, Disposition To, Disposition, Assigned To, Detected Date, Due In. "Number of ICSRs1" is how this environment's configuration labels it |

## Source files used (paths only, no code)

- grails-app/views/adHocAlert/index.gsp
- grails-app/views/adHocAlert/includes/_details_tab.gsp
- grails-app/assets/javascripts/app/pvs/alerts_review/ad_hoc_alert_list.js
- grails-app/views/includes/modals/_addCommentNotesModal.gsp
- grails-app/views/includes/modals/_alert_revert_justification_modal.gsp
- grails-app/views/includes/popover/_dispositionJustificationSelect.gsp
- grails-app/views/includes/popover/_dispositionSignalSelect.gsp
- grails-app/views/includes/popover/_prioritySelect.gsp
- grails-app/views/includes/popover/_priorityJustificationSelect.gsp
- grails-app/views/includes/layout/_topNav.gsp
- grails-app/controllers/com/rxlogix/AdHocAlertController.groovy (index action, getLabelMap)
- grails-app/i18n/messages.properties
