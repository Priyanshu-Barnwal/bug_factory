# EVDAS Alert Details (PEC review grid)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a; refreshed 2026-11-13 against 89793db687 (priority badge PVS-97591; no selector removed) |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (TestEVDAS-21Sep, configId 597, 3976 of 3984 rows in the default view; 62 of 66 sampled selectors found; not found: `#frequencyNames` (triggered alerts only), row signal links (no signal on page-1 rows), `#commentTemplateSelect` and `#commentHistoryTable` (not present until the comment dialog is opened); nothing changed) |
| URL | /signal/evdasAlert/details?callingScreen=review&configId=<executed config id> (from the review list); /signal/evdasAlert/details?callingScreen=dashboard (from the dashboard, all assigned PECs); archived run: same with the archived executed config id |
| How to reach it | Alerts > EVDAS Review > click the alert name in the grid (see [[evdas-review]]) |

This is a classic Grails page (`grails-app/views/evdasAlert/details.gsp`), not the pvsng (Angular) host. Page title is
"EVDAS Alert Details" ("Archived Alerts" for an archived run). One row per PEC (substance + PT).

What shows depends on how you arrived (`callingScreen`):
- **review**: breadcrumb "EVDAS Review > <alert name>: <date range>" and an info icon; Save View, Disposition quick filter and Alert Level Disposition are available.
- **dashboard**: heading "EVDAS Alert" only, an extra Alert Name column, no Detection Summary export, no Alert Level Disposition.
- **triggeredAlerts**: an extra Alert Name column and a Frequency drop-down `#frequencyNames`.

Users without EVDAS reviewer access (ROLE_EVDAS_CASE_CONFIGURATION or ROLE_EVDAS_CASE_REVIEWER) get class `hidden` on Save View,
Alert Level Disposition, New Action and the comment Add button, and the disposition and priority icons lose their popover target.
Columns marked "configurable" below can be hidden or reordered by the user with Field Selection and saved in a view.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Breadcrumb back to the list | `.whitestrip a[href="review"]` | EVDAS Review | link | review only. Text after it is "<alert name>: <date range>" |
| Alert configuration info | `.whitestrip a.alert-details-info-icon` | (i icon) | link | review only. Opens `/evdasAlert/viewExecutedConfig/<id>` in a new tab |
| Alert Details tab | `#detail-tabs a[href="#details"]` | Alert Details | tab | active on load |
| Activities tab | `#activity_tab` | Activities | tab | the activities table is built only on the first click |
| Archived Alerts tab | `#detail-tabs a[href="#archivedAlerts"]` | Archived Alerts | tab | only on the latest run and when the user owns or shares the configuration (or is admin); not on dashboard. Table built on click |
| Advanced filter | `#advanced-filter` | Filter | select2 | not on archived runs. Choosing a saved filter reloads the grid |
| Edit advanced filter | `#editAdvancedFilter` | (pencil, title "Edit Filter") | link | invisible without reviewer access. Opens `#createAdvancedFilterModal` |
| Add advanced filter | `#addAdvancedFilter` | (plus, title "Add Filter") | link | hidden without reviewer access. Opens `#createAdvancedFilterModal` |
| Saved views bar | `.views-list #sortable1 li.bookmark` | (view names) | tabs | built at runtime from the user's views. Active view has `.active-bookmark`. A temporary view shows as `#temp-view-bookmark` "Temporary View X". From the 5th or 6th view the rest go in a `>>` drop-down (`.bookmarks-list-opener`, list `#sortable2`) |
| Field Selection (pinned icon) | `#ic-configureEvdasFields` | (gear, title "Choose fields") | link | shown only when pinned |
| Export to (pinned icon) | `span#exportTypes.grid-pin` | (export icon, title "Export to") | dropdown | shown only when pinned. **The id `exportTypes` appears twice** (pinned span and the menu `ul`), so use the class too |
| Save View (pinned icon) | `#saveViewTypes2` | (star, title "Save View") | dropdown | review or dashboard, not archived. Items `.updateView` "Save", `.saveView` "Save As", `.editView` "Edit" |
| Disposition quick filter (pinned icon) | `#dispositionTypes2` | (checkbox icon, title "Disposition") | dropdown | review or dashboard. The list inside is `ul#dispositionTypes`, which also has a duplicate id in the menu |
| Filter toggle (pinned icon) | `#ic-toggle-column-filters` | (filter icon, title "Filter") | link | shows or hides the column filter row `.yadcf-filter-wrapper` |
| Alert Level Disposition (pinned icon) | `#ic-alert-level-disposition` | (D icon, title "Alert Level Disposition") | dropdown | not on dashboard; hidden without reviewer access; only when dispositions are available. Holds the bulk disposition icons |
| List menu (hamburger) | `#reportIconMenu > .dropdown-toggle` | (list icon) | dropdown | |
| Field Selection (menu item) | `#configureEvdasFields` | Field Selection | link | opens the field configuration bar `#evdasFields` |
| Export To (menu item) | `#reportIconMenu .exportPanel` | Export To | submenu | items in `ul#exportTypes` |
| Export grid to Word / Excel / PDF | `a.export-report[href*="exportReport"][href*="outputFormat=DOCX"]` (or `XLSX`, `PDF`) | Save as Word / Save as Excel / Save as PDF | link | under the "Export" heading. Selected rows and filters are added to the link by script |
| Detection Summary export | `a[href*="exportSignalSummaryReport?outputFormat=DOCX"]` (or `XLSX`, `PDF`) | Save as Word / Save as Excel / Save as PDF | link | under "Detection Summary"; not on dashboard or triggered alerts. Opens in a new tab |
| Save View (menu item) | `#reportIconMenu .saveViewPanel` | Save View | submenu | items in `ul#saveViewTypes`: Save, Save As, Edit |
| Disposition (menu item) | `#reportIconMenu .dropdown-submenu .grid-menu-tooltip` containing "Disposition" | Disposition | submenu | quick filter checkboxes, filled at runtime |
| Quick filter: Select All | `#selectAllDispositions` | Select All | checkbox | runtime-built; rendered in both disposition lists, so the id can repeat |
| Quick filter: one disposition | `input.dynamic-filters[value="<disposition>"]` | (disposition name) | checkbox | runtime-built; ids `filter<n>`. Closed dispositions start unchecked |
| Filters (menu item) | `#toggle-column-filters` | Filters | link | same as the filter icon |
| Alert level disposition (menu item) | `#reportIconMenu span[data-target="#bulkDispositionPopover"]` | Alert level disposition | submenu | same rules as the pinned icon |
| Pin to top (each menu item) | `.pin-unpin-rotate[data-id="#ic-configureEvdasFields"]` (or `#exportTypes`, `#saveViewTypes2`, `#dispositionTypes2`, `#ic-toggle-column-filters`, `#ic-alert-level-disposition`) | (pin icon, title "Pin to top") | toggle | |
| Frequency | `#frequencyNames` | Frequency | select | triggered alerts only |
| Grid | `#alertsDetailsTable` | | DataTable, server-side | wrapper `#alertsDetailsTable_wrapper`. Data from `/signal/evdasAlert/listByExecutedConfig` (POST). Header row `#alertsDetailsTableRow`. Fixed left columns |
| Select all rows | `#select-all` | | checkbox | |
| Row checkbox | `.copy-select[data-id="<PEC id>"]` | | checkbox | class `alert-check-box` too |
| Row action menu | `#alertsDetailsTable td.dropDown .dropdown-toggle` | (⋮) | dropdown | a chat icon `.mdi-chat.comment` shows when the PEC has a comment (title "Current Period Comment" or "Previous Period Comment"); a clip `.mdi-attachment.attach` when it has attachments |
| History (row menu) | `.evdas-history-icon` | History | menu item | opens `#evdasHistoryModal` |
| Comments (row menu) | `.comment-icon[data-info="row"]` | Comments | menu item | opens `#commentModal` |
| Charts (row menu) | `.show-chart-icon[data-value="<PEC id>"]` | Charts | menu item | opens `#show-evdas-chart-modal` |
| Reports (row menu) | `.show-report-icon[data-value="<PEC id>"]` | Reports | menu item | opens `/report/index?...&selectedDataSource=EUDRA` in a new tab; warning notification without reporting access |
| Attachment (row menu) | `.show-attachment-icon[data-id="<PEC id>"]` | Attachment | menu item | opens `#showAttachmentModal` |
| Undo Disposition Change (row menu) | `.undo-alert-disposition[data-id="<PEC id>"]` | Undo Disposition Change | menu item, popover | shown only after a disposition change. Enabled (popover) for admins or the user who made the last change and before validation state; otherwise greyed (opacity 0.65, not-allowed) |
| Priority icon | `#alertsDetailsTable td.priorityParent a.changePriority` | (priority icon, title = priority name) | popover trigger | column "P" only when `alert.priority.enable` is on. Opens `#priorityPopover` Since PVS-97591 a priority with an abbreviation shows as a coloured circle `span.ico-circle` (abbreviation inside) instead of the icon; the selector and `title` are unchanged. |
| Actions cell | `#alertsDetailsTable td.action-col .dropdown-toggle` | (action count) | dropdown | column "A". Items: `a.action-create[alert-id="<PEC id>"]` "New" (hidden without reviewer access), `a.list-action[data-id="<PEC id>"]` "List" |
| Substance | `#alertsDetailsTable span[data-field="productName"]` | (substance) | text | `.view-all` shows the full text |
| PT | `#alertsDetailsTable span[data-field="eventName"]` | (PT) | text | |
| Count drill-down | `#alertsDetailsTable a.evdas-case-drill-down-link` | (count) | link | in the New/Total count columns. Opens `#evdas-case-drill-down-modal`. When the count has an EVDAS link the count is a drop-down with "Case List" and "Evdas Link" (new tab). A zero count is plain text |
| Count cells by type | `span.newEvEvdas`, `.totalEvEvdas`, `.newEEAEvdas`, `.totEEAEvdas`, `.newHCPEvdas`, `.totHCPEvdas` (pattern continues for the other counts) | (number) | text | class names come from the script |
| Current Disposition (text) | `#alertsDetailsTable td.currentDisposition` | (disposition name) | text | column header "Current Disposition" (`data-field="disposition"`). Configurable |
| Disposition To buttons | `#alertsDetailsTable td.dispositionAction a.changeDisposition` | (disposition abbreviation in a coloured circle, title = disposition name) | buttons | header "Disposition To" (`data-field="currentDisposition"`). Ids are `dispositionButton<row index>-<disposition id>`. Target popover is `#dispositionJustificationPopover` (force justification on), `#dispositionSignalPopover` (validated-confirmed disposition) or none. After validation state the cell shows one "Add Signal" link instead |
| Disposition To drop-down | `#alertsDetailsTable td.dispositionAction select.disposition-select2` | (current disposition) | select2 | only when `alert.disposition.useDropdown` is on; the buttons are then hidden (`hidden-element`) |
| Signal link | `#alertsDetailsTable td.signalInformation a.cell-break` | (signal name, title = signal disposition) | link | goes to `/validatedSignal/details?id=<signal id>` when the user has signal management access; otherwise `href="#"` and a warning. Shows `-` when there are none |
| Assigned To | `#alertsDetailsTable td.assignedTo select.assignedToSelect` | (user or group) | select2 per row | a spinner `.assignToProcessing` shows while saving |
| Due In | `#alertsDetailsTable td.dueIn` | (days) | text | |
| Column filter inputs | `#yadcf-filter-alertsDetailsTable-<n>` | | input | visible after Filters. `<n>` is the column index; it shifts with the priority and dashboard columns |
| Rows per page | `select[name="alertsDetailsTable_length"]` | | select | the choice is kept in session storage |
| Column headers | `#alertsDetailsTable_wrapper .dt-scroll-head th[data-field="<field>"]` | see the next list | header | |

Column headers (`data-field` = label; labels come from messages.properties and are the same for all tenants; stacked
headers show two labels):
`selected` (checkbox), `dropdown` (no label), `name` = Alert Name (dashboard and triggered alerts only), `priority` = P,
`actions` = A, `substance` = Substance, `soc` = SOC, `pt` = PT, `hlgt` = HLGT, `hlt` = HLT, `smqNarrow` = SMQ,
`impEvents` = IMP Events, `listed` = Listed, `dmeIme` = IME/DME, `newEv` = New EV / Total EV, `newEea` = New EEA / Total EEA,
`newHcp` = New HCP / Total HCP, `newSerious` = New Ser / Total Ser, `newMedErr` = New Med Err / Total Med Err,
`newObs` = New Obs / Total Obs, `newFatal` = New Fatal / Total Fatal, `newRc` = New +RC / Total +RC, `newLit` = New Lit / Total Lit,
`newPaed` = New Paed / Total Paed, `ratioRorPaedVsOthers` = Relative ROR (-) Paed vs Others, `newGeria` = New Geria / Total Geria,
`ratioRorGeriatrVsOthers` = Relative ROR (-) Geriatr vs Others, `sdrGeratr` = SDR Geriatr, `newSpont` = New Spont / Total Spont,
`totSpontEurope` = Tot Spont Europe, `totSpontNAmerica` = Tot Spont N America, `totSpontJapan` = Tot Spont Japan,
`totSpontAsia` = Tot Spont Asia, `totSpontRest` = Tot Spont Rest, `rorValue` = ROR (-) All, `sdr` = SDR,
`disposition` = Current Disposition, `signalsAndTopics` = Signal, `currentDisposition` = Disposition To, `assignedTo` = Assigned To,
`sdrPaed` = SDR Paed, `europeRor` = ROR(Europe), `northAmericaRor` = ROR(North America), `japanRor` = ROR(Japan),
`asiaRor` = ROR(Asia), `restRor` = ROR(Rest), `changes` = Changes, `dueDate` = Due In, `justification` = Justification,
`dispPerformedBy` = Performed By, `dispLastChange` = Last Disposition Date, `comment` = Comments.
Note the swap: header "Current Disposition" is `data-field="disposition"` and "Disposition To" is `data-field="currentDisposition"`.
The `listed` header shares `data-idx="48"` with `currentDisposition`.

## Panels and runtime content

- The page has no collapsed panels. The Activities and Archived Alerts tabs load their tables only when first clicked.
- Built by JavaScript after load: all grid rows and cells, the saved-views bar, the disposition quick filter lists, the
  column filter row, select2 widgets (advanced filter, Assigned To, disposition drop-down), and the content of every
  popover and modal table.
- Leaving the page discards temporary view changes (an AJAX call on unload).

## Waits

- Screen loaded: `#alertsDetailsTable tbody tr` is present (data rows or the empty row) and `#alertsDetailsTable_processing` is hidden; `.views-list #sortable1` is filled.
- After a disposition change: notification "Disposition changed successfully." (top right), and the grid reloads (the PEC may leave the grid if the new disposition is filtered out by the quick filter).
- After a priority change: the popover closes and the grid reloads with the new icon.
- After an Assigned To change: `.assignToProcessing` spinner shows, then hides.
- After the quick filter, advanced filter or a view change: the grid reloads (processing indicator shows and hides).
- After Activities tab click: `#activitiesTable tbody tr` is present.
- After a count click: `#evdas-case-drill-down-modal` is visible and `#evdas-drill-down-table-container` has a table.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Comments | `#commentModal`. Template select `#commentTemplateSelect` (label "Template"), textarea `#commentbox` (placeholder "Please enter your comment here."), history `#commentHistoryTable` (Period, Comment, Modified By, Date). With several rows selected: radios `#current` "Current PEC" / `#allSelected` "Selected PECs (n)" | `.add-comments` "Add" (reads "Update" when editing; hidden without reviewer access), `.alert-comment-modal-close` "Close", `#upper-close-comment` / `.close` (×). Export of comments in `#exportTypesTopic` |
| History | `#evdasHistoryModal`, product in `#productName`, event in `#eventName`, table `#evdasHistoryModalTable` (Disposition, Priority, Assigned To, Timestamp, Performed By, Justification) | `.evdas-history-modal-close` "Close", `.close` |
| Charts | `#show-evdas-chart-modal`, loader `#chart-loader-1`, charts `#evdas-count-by-status`, `#evdas-scores-by-status`, tables `#trend-div`, `#scores-div` | `#cancel-bt` "Close", `.close`. The id `cancel-bt` also exists in the advanced filter form |
| Attachment | `#showAttachmentModal`, form `#attachmentForm`, file input `[name="attachments"]`, description `[name="description"]`, list `#attachment-table` | `.upload` "Upload" (disabled until a file is chosen), "Cancel" |
| Case drill-down | `#evdas-case-drill-down-modal`, title "Cases Drill Down", table in `#evdas-drill-down-table-container` | export `#exportTypesEvdas` (title "Export to Excel"), `#attach-case-list` "Add to Attachments" (opens `#evdasAttachmentModal`), `#cross-icon` (×) |
| Attach case list | `#evdasAttachmentModal`, description `#evdas-attachment-box` (placeholder "Add Description") | `.add-evdas-attachment` "Add", `.evdas-attachment-modal-close` "Close", `#evdas-attachment-modal-close` (×) |
| Disposition justification | `#dispositionJustificationPopover` | `#confirmJustification`, `#cancelJustification`, `#addNewJustification`, textarea `#edit-box`. These ids repeat in the priority popover and the revert modal |
| Disposition to a signal | `#dispositionSignalPopover` | search `#signal-search`, list `#signal-list`, `#addNewSignal`, `#newSignalName`, `#newSignalJustification`, `#createSignal`, `#cancelSignal` |
| Alert level (bulk) disposition | `#bulkDispositionPopover`, icons `a.changeDisposition[data-bulk-disp-update="true"]` | then the justification or signal popover |
| Priority change | `#priorityPopover` (icons `a.changeToPriority[data-priority="<name>"]`), then `#priorityJustificationPopover` when justification is forced | `#confirmJustification`, `#cancelJustification` |
| Undo disposition (row popover) | `.editedJustification` textarea in the popover | `#confirmUndoJustification` (Save), `#cancelUndoJustification` (Close) |
| Revert justification modal | `#revertJustificationModal`, textarea `#edit-box` | `#confirmUndoJustification`, `#cancelUndoJustification` |
| Save View | `#save-view-modal`, title `#view-modal-title` "Save View". Select View `#viewsListSelect`, View Name `#view_name` (max 50), Default View `#view_default` | `.save-view` "Save", "Cancel"; in edit mode `#editViewButton`, `#deleteViewButton` |
| Field Selection | bar `#evdasFields` | `#btnSaveListConfig` (title "Save Changes"), `#btnCloseListConfig` (title "Cancel Changes") |
| Advanced filter | `#createAdvancedFilterModal`, name `#name` ("Filter Name"), description `#description`, share `#shareAdvFilterId` | `#btnSubmit` "Save", `.filtersWithoutSaving` "Filter w/o Saving", `.deleteAdvFilter` "Delete" (edit only), `#copyAdvancedFilters`, `#cancel-bt` |
| Create Action | `#createActionModal`, title `#createActionLabel` "Create Action" | `#create-action-btn` "Create", "Close" |
| Action list | `#action-modal`, title "Action List" | `.close` |
| Notifications | notify.js toast, top right (`.notifyjs-wrapper`), texts such as "Disposition changed successfully.", "Justification is mandatory", "You don't have access to perform this action" | auto-hide after 5 s |
| Page messages | rendered by `/includes/layout/flashErrorsDivs` under the tabs | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/evdasAlert/details.gsp
- grails-app/views/evdasAlert/includes/_details_tab.gsp
- grails-app/assets/javascripts/app/pvs/alerts_review/evdas_alert_details.js
- grails-app/assets/javascripts/app/pvs/alerts_review/alert_review.js (fetchViewInstanceList, comments)
- grails-app/assets/javascripts/app/pvs/alertComments/alertComments.js
- grails-app/assets/javascripts/app/pvs/disposition/disposition-change.js
- grails-app/assets/javascripts/app/pvs/common/rx_list_utils.js
- grails-app/assets/javascripts/app/pvs/actions/actions.js
- grails-app/assets/javascripts/app/pvs/hbs-templates/disposition_dss3.hbs
- grails-app/assets/javascripts/app/pvs/hbs-templates/disposition_filters1.hbs
- grails-app/assets/javascripts/application.js (priorityCircle; priority.hbs was removed by PVS-97591)
- grails-app/assets/javascripts/app/pvs/hbs-templates/views_list_v1.hbs
- grails-app/assets/javascripts/app/pvs/hbs-templates/action_drop_down_5.1.hbs
- grails-app/assets/javascripts/app/jquery.core.js (notifications)
- grails-app/assets/javascripts/i18n/en.json
- grails-app/views/includes/widgets/_activities_tab.gsp
- grails-app/views/singleCaseAlert/includes/_archivedAlerts.gsp
- grails-app/views/includes/widgets/_show_evdas_charts_modal.gsp
- grails-app/views/includes/modals/_alert_comment_modal.gsp
- grails-app/views/includes/modals/_alert_revert_justification_modal.gsp
- grails-app/views/includes/modals/_evdas_attachment_modal.gsp
- grails-app/views/includes/modals/_evdas_history_modal.gsp
- grails-app/views/includes/modals/_evdas_case_drill_down.gsp
- grails-app/views/includes/modals/_stratified_scores_modal.gsp
- grails-app/views/includes/modals/_actionCreateModal.gsp
- grails-app/views/includes/modals/_action_list_modal.gsp
- grails-app/views/includes/modals/_show_attachment_modal.gsp
- grails-app/views/includes/modals/_save_view_modal.gsp
- grails-app/views/template/_fieldConfiguration.gsp
- grails-app/views/includes/popover/_bulkDispositionSelect.gsp
- grails-app/views/includes/popover/_dispositionJustificationSelect.gsp
- grails-app/views/includes/popover/_dispositionSignalSelect.gsp
- grails-app/views/includes/popover/_priorityJustificationSelect.gsp
- grails-app/views/includes/popover/_prioritySelect.gsp
- grails-app/views/advancedFilters/_create_advanced_filters_modal.gsp
- grails-app/views/advancedFilters/includes/_form.gsp
- grails-app/controllers/com/rxlogix/EvdasAlertController.groovy (details, listByExecutedConfig)
- grails-app/i18n/messages.properties
