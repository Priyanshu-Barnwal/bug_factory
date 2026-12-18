# Literature Alert Details (article review grid)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a; refreshed 2026-11-13 against 89793db687 (priority badge PVS-97591; no selector removed) |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (newLit25thSept, configId 821877, 130 articles; 51 of 52 sampled selectors found once rows loaded (~30 s on a slow network); not found: `td.currentDisposition`, because this alert's columns (Field Selection) do not include Current Disposition; visible columns were P, A, Article ID, Categories, Title, Author Name, Disposition To, Signal, Assigned To, Publication Date, Product Name, Citation, Publication Year; nothing changed) |
| URL | /signal/literatureAlert/details?callingScreen=review&configId=<executed config id> (archived run: add `archived=true`) |
| How to reach it | Alerts > Literature Review > click the alert name in the grid (see [[literature-review]]) |

This is a classic Grails page (`grails-app/views/literatureAlert/details.gsp`), not the pvsng (Angular) host. Page title is
"Literature Alert Details" ("Archived Alerts" for an archived run). One row per article.

The columns depend on the alert's **data source** (`selectedDatasource`): PubMed and Embase show different columns, and
the Title link goes to PubMed (through the article URL configured for the tenant) or to doi.org for Embase.
Unlike the EVDAS details page there is **no advanced filter, no Save View and no saved-views bar** here.
Users without literature reviewer access get class `hidden` on Alert Level Disposition and New Action, and the
disposition and priority icons lose their popover target.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Breadcrumb back to the list | `.whitestrip a[href="review"]` | Literature Review | link | text after it is "<alert name>: (<date range>)" |
| Alert configuration info | `.whitestrip a[href*="/literatureAlert/viewExecutedConfig"]` | (i icon `.alert-details-info-icon`) | link | latest run only (not archived). New tab |
| Alert Details tab | `#detail-tabs a[href="#details"]` | Alert Details | tab | label is fixed English text in the template |
| Activities tab | `#activity_tab` | Activities | tab | the activities table is built only on the first click |
| Archived Alerts tab | `#detail-tabs a[href="#archivedAlerts"]` | Archived Alerts | tab | only on the latest run and when the user owns or shares the configuration (or is admin). Table built on click |
| Abstract View (pinned) | `#ic-abstractview input[name="detailed-view-checkbox"]` | Abstract View | checkbox | shown only when pinned. Ticking it adds an abstract child row under every article and saves the choice in the user preference. **The id `detailed-view-checkbox` is on two checkboxes** (pinned and menu), so scope by the parent |
| Field Selection (pinned icon) | `#ic-configureLiteratureFields` | (gear, title "Choose fields") | link | shown only when pinned |
| Export to (pinned icon) | `span#exportTypes.grid-pin` | (export icon, title "Export to") | dropdown | shown only when pinned. **The id `exportTypes` is used three times** (pinned span, its menu, and the list-menu submenu), and the Activities tab has another one |
| Disposition quick filter (pinned icon) | `#dispositionTypes2` | (checkbox icon, title "Disposition") | dropdown | list inside is `ul#dispositionTypes` (duplicate id in the menu) |
| Filter toggle (pinned icon) | `#ic-toggle-column-filters` | (filter icon, title "Filter") | link | shows or hides `.yadcf-filter-wrapper` |
| Alert Level Disposition (pinned icon) | `#ic-alert-level-disposition` | (D icon, title "Alert Level Disposition") | dropdown | hidden without reviewer access. Holds the bulk disposition icons |
| List menu (hamburger) | `#reportIconMenu > .dropdown-toggle` | (list icon) | dropdown | |
| Abstract View (menu item) | `#reportIconMenu a.abstract-menu` | Abstract View | link with checkbox | `data-checked` holds the state; kept in sync with the pinned checkbox |
| Field Selection (menu item) | `#configureLiteratureFields` | Field Selection | link | opens the field configuration bar `#literatureFields` |
| Export To (menu item) | `#reportIconMenu .exportPanel` | Export To | submenu | |
| Export grid to Word / Excel / PDF | `#reportIconMenu a[href*="/literatureAlert/exportReport"][href*="outputFormat=DOCX"]` (or `XLSX`, `PDF`) | Save as Word / Save as Excel / Save as PDF | link | under the heading "Export". The script adds abstract view, quick filter, selected rows, sort and column filters to the link on click |
| Disposition (menu item) | `#reportIconMenu .dropdown-submenu span[data-target="#bulkDispositionPopover"]` containing "Disposition" | Disposition | submenu | its sub-list `ul#dispositionTypes` holds the quick filter checkboxes. The label span also carries the bulk popover target |
| Quick filter: Select All | `#selectAllDispositions` | Select All | checkbox | runtime-built, can repeat in both lists |
| Quick filter: one disposition | `input.dynamic-filters[value="<disposition>"]` | (disposition name) | checkbox | runtime-built; ids `filter<n>` |
| Filters (menu item) | `#toggle-column-filters` | Filters | link | same as the filter icon |
| Alert level disposition (menu item) | `#reportIconMenu li.dropdown-submenu span[data-target="#bulkDispositionPopover"]` containing "Alert level disposition" | Alert level disposition | submenu | only when dispositions are available; hidden without reviewer access |
| Pin to top (each menu item) | `.pin-unpin-rotate[data-id="#ic-configureLiteratureFields"]` (or `#exportTypes`, `#dispositionTypes2`, `#ic-toggle-column-filters`, `#ic-alert-level-disposition`); Abstract View uses `[data-target="#ic-abstractview"]` | (pin icon, title "Pin to top") | toggle | |
| Grid | `#alertsDetailsTable` | | DataTable, server-side | header row `#literatureDetailsTableRow`. Wrapper `#alertsDetailsTable_wrapper`. Data from `/signal/literatureAlert/literatureSearchAlertList`. First 3 columns fixed (4 with priority) |
| Select all rows | `#select-all` | | checkbox | |
| Row checkbox | `.copy-select[data-id="<article alert id>"]` | | checkbox | class `alert-check-box` too |
| Row action menu | `#alertsDetailsTable td.dropDown .dropdown-toggle` | (⋮) | dropdown | chat icon `.mdi-chat.comment` (title "Comments Available") and clip `.mdi-attachment.attach` (title "Attachments Available") show when present |
| History (row menu) | `.literature-history-icon` | History | menu item | opens `#literatureHistoryModal` |
| Comments (row menu) | `.comment-icon[data-info="row"]` | Comments | menu item | opens `#commentModal` |
| Attachment (row menu) | `.show-attachment-icon[data-id="<article alert id>"]` | Attachment | menu item | opens `#showAttachmentModal` |
| Undo Disposition Change (row menu) | `.undo-alert-disposition[data-id="<article alert id>"]` | Undo Disposition Change | menu item, popover | same rules as on the EVDAS page: enabled for admins or the user who made the last change, before validation state; otherwise greyed |
| Priority icon | `#alertsDetailsTable td.priorityParent a.changePriority` | (priority icon, title = priority name) | popover trigger | column "P" only when the tenant property `alert.priority.enable` is on Since PVS-97591 a priority with an abbreviation shows as a coloured circle `span.ico-circle` (abbreviation inside) instead of the icon; the selector and `title` are unchanged. |
| Actions cell | `#alertsDetailsTable td.action-col .dropdown-toggle` | (action count) | dropdown | column "A". Items `a.action-create[alert-id="<id>"]` "New" (hidden without reviewer access), `a.list-action[data-id="<id>"]` "List" |
| Article ID | `#alertsDetailsTable th[data-field="articleId"]` column | (article id) | text | |
| Categories edit | `#alertsDetailsTable a.editAlertTags` | (pencil, title "Add/Edit Categories") | link | shown on hover (`pv-hidden-ic`). Opens `#commonTagModal`. With several rows selected it edits all of them |
| Categories "View All" | `#alertsDetailsTable a.view-all1` | (… icon) | popover trigger | |
| Title link (PubMed) | `#alertsDetailsTable a.articleTitle[data-articleid="<article id>"]` | (article title) | link | opens the article in a new tab; for users with literature viewer access it first calls `updateAutoRouteDisposition`, which can change the disposition and reload the grid. Without access: warning "You don't have access to perform auto route disposition" |
| Title link (Embase) | `#alertsDetailsTable a[href^="https://doi.org/"]` | (citation title) | link | new tab |
| Source Link (Embase) | `#alertsDetailsTable td a[target="_blank"]` in the Source Link column | (URL) | link | Embase only |
| Disposition To buttons | `#alertsDetailsTable td.dispositionAction a.changeDisposition` | (abbreviation in a coloured circle, title = disposition name) | buttons | ids `dispositionButton<row index>-<disposition id>`. Same popover rules as EVDAS. After validation state: one "Add Signal" link |
| Disposition To drop-down | `#alertsDetailsTable td.dispositionAction select.disposition-select2` | (current disposition) | select2 | only when `alert.disposition.useDropdown` is on |
| Current Disposition (text) | `#alertsDetailsTable td.currentDisposition` | (disposition name) | text | Embase: right after Disposition To; PubMed: near the end, after Publication Year |
| Signal link | `#alertsDetailsTable a.cell-break[href*="/validatedSignal/details?id="]` | (signal name) | link | with signal management access; otherwise `href="#"` (`.signalSummaryAuth`) and a warning. `-` when none |
| Assigned To | `#alertsDetailsTable td.assignedTo select.assignedToSelect` | (user or group) | select2 per row | |
| Abstract child row | `#alertsDetailsTable tr + tr .child-data-table` | (abstract text) | runtime row | built by script under each article when Abstract View is on |
| Column filter inputs | `#yadcf-filter-alertsDetailsTable-<n>` | | input | visible after Filters |
| Rows per page | `select[name="alertsDetailsTable_length"]` | | select | |
| Column headers | `#alertsDetailsTable_wrapper .dt-scroll-head th[data-field="<field>"]` | see the next list | header | |

Column headers (`data-field` = label):
- Always: `checkbox` (select all), `dropdown` (no label), `priority` = P (if enabled), `actions` = A, `articleId` = Article ID,
  `alertTags` = Categories, `title` = Title (Embase: Citation Title), `authors` = Author Name,
  `currentDisposition` = Disposition To, `signal` = Signal, `assignedTo` = Assigned To.
- PubMed only (after Assigned To): `publicationDate` = Publication Date, `productName` = Product Name,
  `citation` = Citation, `publicationYear` = Publication Year, `disposition` = Current Disposition.
  "Citation" and "Publication Year" are fixed English text in the template.
- Embase only: after Title `sourceLink` = Source Link, `sourceTitle` = Source Title, `abbreviatedJournalTitle` = Abbvr Journal Title,
  `publicationType` = Publication Type, `authorKeyword` = Author Keyword, `publicationDate` = Publication Date;
  after Disposition To `disposition` = Current Disposition; after Assigned To `affiliationOrganization` = Affiliation Organization,
  `publicationYear` = Publication Year, `externalSource` = External Source, `digitalObjectIdentifier` = Digital Object Identifier (DOI),
  `issn` = ISSN, `manufacturer` = Manufacturer, `enzymeCommissionNumber` = Enzyme Commission Number, `chemicalName` = Chemical Name,
  `casRegistryNumber` = CAS Registry Number, `tradeName` = Trade Name, `tradeItemManufacturer` = Trade Item Manufacturer,
  `publisherEmail` = Publisher E-mail, `descriptorGroups` = Descriptor Terms, `explosionGroups` = Exploded Terms.
- Which of these show, and their order, can be changed with Field Selection.

## Panels and runtime content

- No collapsed panels. The Activities and Archived Alerts tabs load their tables only when first clicked.
- Built by JavaScript after load: all grid rows, the Categories cell (tags and pencil), abstract child rows, the disposition
  quick filter lists, the column filter row, select2 widgets, and popover and modal table content.
- The page is wrapped in `#accordion-pvs-analysis` and `#detailsTab`; these are containers only.

## Waits

- Screen loaded: `#alertsDetailsTable tbody tr` is present and `#alertsDetailsTable_processing` is hidden.
- After a disposition change: notification "Disposition changed successfully." (top right) and the grid reloads.
- After a Title click: a new tab opens; when auto-route applies, the grid reloads and the quick filter updates.
- After Abstract View on: `.child-data-table` rows appear under the articles.
- After Save in Categories: `#commonTagModal` closes and the row's Categories cell updates.
- After Activities tab click: `#activitiesTable tbody tr` is present.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| History | `#literatureHistoryModal`, title "Article History : <article id>" (`#articleID`). Two tables: current article `#literatureHistoryModalTable` and the article in other alerts `#literatureHistoryModalTableSuspect` (Alert Name, Disposition, Justification, Priority, Categories, Sub-Category(ies), Performed By, Date). The first table's heading is "Review History for Current Article" | `.literature-history-modal-close` "Close", `.close` |
| Comments | `#commentModal`, template `#commentTemplateSelect`, textarea `#commentbox`, history `#commentHistoryTable`; radios `#current` / `#allSelected` when several rows are selected | `.add-comments` "Add" / "Update", `.alert-comment-modal-close` "Close" |
| Attachment | `#showAttachmentModal`, form `#attachmentForm`, list `#attachment-table` | `.upload` "Upload" (disabled until a file is chosen), "Cancel" |
| Categories | `#commonTagModal`, title "Categories", table `#categoryModalTable` (Category, Sub-Category(ies), Alert Specific, Private, Action), add row `#add-row` | `#addTags` "Save" (disabled until something changes), `.closeGenericValues` "Close", `.close` |
| Alert tags (older modal, also loaded) | `#alertTagModal`, title "Annotations/Categories", select `#singleAlertTags` (multiple) | not mapped in detail |
| Disposition justification | `#dispositionJustificationPopover` | `#confirmJustification`, `#cancelJustification`, `#addNewJustification`, textarea `#edit-box` (ids repeat in the priority popover and revert modal) |
| Disposition to a signal | `#dispositionSignalPopover` | `#signal-search`, `#signal-list`, `#addNewSignal`, `#newSignalName`, `#newSignalJustification`, `#createSignal`, `#cancelSignal` |
| Alert level (bulk) disposition | `#bulkDispositionPopover`, icons `a.changeDisposition[data-bulk-disp-update="true"]` | then the justification or signal popover |
| Priority change | `#priorityPopover` (icons `a.changeToPriority`), then `#priorityJustificationPopover` when forced | `#confirmJustification`, `#cancelJustification` |
| Undo disposition (row popover) | `.editedJustification` | `#confirmUndoJustification` (Save), `#cancelUndoJustification` (Close) |
| Revert justification modal | `#revertJustificationModal` | `#confirmUndoJustification`, `#cancelUndoJustification` |
| Field Selection | bar `#literatureFields` | `#btnSaveListConfig`, `#btnCloseListConfig` |
| Create Action | `#createActionModal`, title "Create Action" | `#create-action-btn` "Create", "Close" |
| Action list | `#action-modal`, title "Action List" | `.close` |
| Notifications | notify.js toast, top right (`.notifyjs-wrapper`) | auto-hide after 5 s |
| Page messages | rendered by `/includes/layout/flashErrorsDivs` between the breadcrumb and the tabs | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/literatureAlert/details.gsp
- grails-app/views/literatureAlert/includes/_details_tab.gsp
- grails-app/views/literatureAlert/includes/_activities_tab.gsp
- grails-app/views/literatureAlert/includes/_archivedAlert.gsp
- grails-app/assets/javascripts/app/pvs/literatureSearch/literature_details.js
- grails-app/assets/javascripts/app/pvs/literatureHistory/literature_History.js
- grails-app/assets/javascripts/app/pvs/alerts_review/alert_review.js
- grails-app/assets/javascripts/app/pvs/alertComments/alertComments.js
- grails-app/assets/javascripts/app/pvs/common_tag.js
- grails-app/assets/javascripts/app/pvs/common/rx_alert_utils.js (get_tags_element)
- grails-app/assets/javascripts/app/pvs/common/rx_list_utils.js
- grails-app/assets/javascripts/app/pvs/disposition/disposition-change.js
- grails-app/assets/javascripts/app/pvs/actions/actions.js
- grails-app/assets/javascripts/app/pvs/hbs-templates/disposition_dss3.hbs
- grails-app/assets/javascripts/app/pvs/hbs-templates/disposition_filters1.hbs
- grails-app/assets/javascripts/application.js (priorityCircle; priority.hbs was removed by PVS-97591)
- grails-app/assets/javascripts/app/pvs/hbs-templates/action_drop_down_5.1.hbs
- grails-app/assets/javascripts/app/pvs/hbs-templates/literature_details_child_view.hbs
- grails-app/assets/javascripts/i18n/en.json
- grails-app/views/includes/modals/_literature_history_modal.gsp
- grails-app/views/includes/modals/_alert_comment_modal.gsp
- grails-app/views/includes/modals/_alert_tag_modal.gsp
- grails-app/views/includes/modals/_common_tag_modal.gsp
- grails-app/views/includes/modals/_alert_revert_justification_modal.gsp
- grails-app/views/includes/modals/_show_attachment_modal.gsp
- grails-app/views/includes/modals/_actionCreateModal.gsp
- grails-app/views/includes/modals/_action_list_modal.gsp
- grails-app/views/template/_fieldConfiguration.gsp
- grails-app/views/includes/popover/_bulkDispositionSelect.gsp
- grails-app/views/includes/popover/_dispositionJustificationSelect.gsp
- grails-app/views/includes/popover/_dispositionSignalSelect.gsp
- grails-app/views/includes/popover/_priorityJustificationSelect.gsp
- grails-app/views/includes/popover/_prioritySelect.gsp
- grails-app/controllers/com/rxlogix/config/LiteratureAlertController.groovy (details, literatureSearchAlertList)
- grails-app/i18n/messages.properties
