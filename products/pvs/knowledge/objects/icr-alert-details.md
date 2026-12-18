# ICR alert details (PVS-NG, Angular)

| | |
|---|---|
| Source | none: built from the live page only (Angular PVS-NG source not available yet). Rebuild from source when the PVS-NG repository is available. |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (Test_ICR_16_oct, configId 21047, view 27931; menus and popups opened and closed, nothing applied or saved) |
| URL | on the PVS-NG host (e.g. `https://pvsng-custom-formal.dv.rxlogix.com`): /alerts/singleCaseAlert/details?callingScreen=review&configId=<configId>&viewId=<viewId> |
| How to reach it | Alerts > Individual Case Review > click the alert name (see icr-review.md). Opening the PVS-NG URL directly in a fresh browser shows a blank page until the classic site (/signal/...) has been loaded once in the session: open any /signal page first. |

Notes:
- Many `data-id`s contain numbers specific to the alert or case: `single-case-alert-<executionId>-...` (2963632 for Test_ICR_16_oct) and row ids ending in a case id (e.g. `-409843`). Match them by suffix or prefix, e.g. `[data-id$="-details-grid-header-masterprimevtprefterm"]`, `[data-id^="action-dropdown-history-"]`.
- Row-level `#pvs-alertsDetailsTable-…-qa` ids, `#disposition-option-qa` and `#datatable-ellipsis-icon-qa` repeat on every row (not unique): scope them to a row, e.g. the first `tbody tr`.
- The grid's columns come from the alert's view (System View, AI Disp, saved views) and Field Selection; the column set below is System View on our test alert.
- Only element ids were read from the live page; labels and behaviour are as seen on 76-non-siab.

## Elements

### Header (shared PVS-NG shell)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Open the side menu | `[data-id="shell-header-sidebarToggle"]` | Toggle navigation | button | |
| PV Reports link | `[data-id="shell-header-app-pvs-app-0"]` | PV Reports | link | |
| PV Admin link | `[data-id="shell-header-app-pvs-app-1"]` | PV Admin | link | |
| Open the PVOne.AI Assistant panel | `[data-id="shell-header-aiAssistant"]` | PVOne.AI | button | opens the dock panel on the right (see PVOne.AI panel) |
| User name | `[data-id="shell-header-userName"]` | Welcome <user>! | text | |
| Last login | `[data-id="shell-header-lastLogin"]` | Last Login : <date time> | text | |
| Notifications (inbox) | `#pvs-header-inbox-qa` | | icon | badge `#notificationBadge-qa` |
| Settings (gear) menu | `#pvs-header-setting-qa` | | icon | contains Logout |
| Left menu items | `[data-id="shell-menuLink-pvs-menu-<n>"]` | Dashboard (0), Alerts (1), Signal (2), Analysis (3), Adhoc (4), Alert Setup (5), Queries (6), Events (7) | link | |

### Breadcrumb and panel tools

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Back to the ICR list | `a#pvs-breadcrumbs-link-qa` | Individual Case Review > | link | |
| Alert name and date range | `#pvs-breadcrumbs-dateRange-qa` | <alert name>: <from> - <to> | text | e.g. "Test_ICR_16_oct: 01-Jan-1900 - 19-Oct-2026" |
| Alert info | `#pvs-breadcrumbs-info-icon-qa` | (i) | icon | |
| Alert Details tab | `#pvs-panelTools-alertDetails-qa` | ALERT DETAILS | button (tab) | default tab |
| Activities tab | `#pvs-panelTools-activities-qa` | ACTIVITIES | button (tab) | shows the Activities grid |
| Archived Alerts tab | `#pvs-panelTools-archivedAlerts-qa` | ARCHIVED ALERTS | button (tab) | shows the Archived Alerts grid |
| Saved filter | `#pvs-panelTools-advanced-filter-select-qa` | Filter: --Select One-- | drop-down (pvs-select) | |
| Edit saved filter | `[data-id="advanced-filter-tool-edit-icon"]` | Edit Filter | icon | |
| Add saved filter | `[data-id="advanced-filter-tool-add-icon"]` | Add Filter | icon | |
| Show More Tools menu | `[data-id="pvs-panelTools-bulletIcon-toggle"]` (`a#pvs-panelTools-bulletIcon`) | (list icon) | link | opens the tools list below; Escape closes it |
| Tools list item | `[data-id="alert-details-tools-show-more-item-<n>"]` | 0 Field Selection, 1 Refresh, 2 Detailed View, 3 Export To, 4 Save View, 5 Generate AI Proposed Disposition, 6 Alert Review, 7 Disposition, 8 PVOne.AI Summary, 9 Add Case, 10 Filters, 11 Clear Filters, 12 Report, 13 Alert Level Disposition, 14 Data Analysis | menu item | order seen on 76-non-siab; prefer matching by text. Pin icon per item: `[data-id="alert-details-tools-show-more-pin-<n>"]` |
| Save View submenu | `[data-id="alert-details-tools-save-view"]`, `[data-id="alert-details-tools-save-as-view"]`, `[data-id="alert-details-tools-edit-view"]` | Save, Save As, Edit | menu items | open from Save View (item 4) after the tools menu was opened by a real click. Save overwrites the current view; use Save As for a new one |
| Save As popup | `#viewName`, `#defaultView`, `[data-id="save-edit-view-save-button"]`, `[data-id="save-edit-view-cancel-button"]` | View Name*, Default View, Save, Cancel | text, checkbox, buttons | Default View is ticked by default. After Save the page opens the new view (`viewId` in the URL changes). Checked live 2026-10-30 |
| Field Selection panel | lanes `#selected` (groups `#pinnedColumns`, `#otherColumns`), `#secondary`, `#safety` (Optional Fields); apply `[data-id="alerts-field-selection-panel-save"]`, cancel `[data-id="alerts-field-selection-panel-cancel"]` | Selected Fields, Secondary Fields, Optional Fields | Angular CDK drop lists | fields are `.cdk-drag` chips; drag with the vision mouse tools (see the skill). Checked live 2026-10-30 |
| View buttons | `[data-id$="-view-btn"]` | System View, AI Disp, … | button | one per view; the active one is highlighted. The bar `.view-names-list` is a CDK drop list: dragging reorders the views and saves the order at once |

### Alert Details grid

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Grid | `#alertsDetailsTable-qa` (table `#DataTables_Table_0`) | | grid | horizontal scroll container: `.DataTables_Table_Body` |
| Select all rows | `[data-id$="-details-grid-select-all"]` | | checkbox | |
| Column header | `[data-id$="-details-grid-header-<column>"]` | see columns | header | clicking the title (`.dt-column-title`) opens the Sort & Group / Filters popup |
| Columns (System View) | `<column>` = `dropdown` (C), `priority` (P), `actions` (A), `mastercasenum`, `alerttags`, `masterinitreptdate`, `productproductid`, `masterprimevtprefterm`, `assesslistedness`, `signalsandtopics`, `currentdisposition`, `disposition`, `assignedto`, `duedate`, `eventevtoutcomeid`, `cccoddrptdcausedeathall`, `assessseriousness` | C, P, A, Case Number(f/u#), Categories, Case Initial Receipt Date, Product Name CLL, Primary PT, Case Listedness, Signal, Disposition To, Current Disposition, Assigned To, Due In, Event Outcome, Cause of Death Reported/Coded All (PVS), Case Seriousness | | a filtered column shows a filter icon next to its title |
| Rows per page | `[data-id$="-details-grid-page-length-select"]` | Show 50 / 100 / 200 / 500 | select | |
| Entries info | `[data-id$="-details-grid-info"]` | Showing 1 to 50 of N entries (filtered from M total entries) | text | the UI case count for comparisons |
| Paging | `[data-id$="-details-grid-pagination-<first/previous/next/last/n>"]` | « ‹ 1 2 … › » | button | |

### Grid row (scope to one `tbody tr`)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Select row | `[data-id$="-details-grid-row-select-<rowIndex>"]` | | checkbox | |
| Row actions menu (C column) | `[data-id^="action-dropdown-toggle-"]` | ⋮ | link | items: History `[data-id^="action-dropdown-history-"]`, Comments `[data-id^="action-dropdown-comments-"]`, Attachment `[data-id^="action-dropdown-attachment-"]` |
| Comments available | `[data-id^="action-dropdown-comments-icon-"]` | (chat icon) | icon | shown when the case has comments |
| Priority (P column) | `[data-id^="priority-toggle-"]` | e.g. SP | icon/link | **changes data** |
| Action items (A column) | `[data-id^="action-count-dropdown-toggle-"]` | count, e.g. 0 | button | items New `[data-id^="action-count-dropdown-new-"]`, List `[data-id^="action-count-dropdown-list-"]` |
| Case number | link in the Case Number column | e.g. US20230553028(0) | link | opens the case |
| Edit categories | `[data-id^="alert-tags-edit-icon-"]` | Add/Edit Categories | icon | appears on hover; **changes data** |
| Full cell text | `#datatable-ellipsis-icon-qa` (per cell) | View All | icon | opens a popover with the full text |
| Disposition buttons | `[data-id="disposition-option-button-<n>"]` (per row) | e.g. NVO, CM, ST, TNM, RNP (Non-Valid Observation, Continued Monitoring, Safety Topic, Threshold Not Met, Review Next Period) | button | **changes data**; the list depends on workflow configuration |
| Assigned To | `[data-id^="assigned-to-link-"]` | user name | link | **changes data** |
| Due In | `#due-in-red-qa` | e.g. -9 | text | red when overdue |

### Column Sort & Group / Filters popup (opened from a column title)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Popup | `[data-id="pv-grid-header-filter-<field>"]` inside `[role=dialog]` | Sort & Group / Filters | dialog | `<field>` e.g. `masterPrimEvtPrefTerm` (camel case, unlike the header ids) |
| Sort ascending / descending | `[data-id="pv-grid-header-filter-sort-asc-button"]`, `…-sort-desc-button` | ↑ ↓ | button | multi-column: `…-sort-asc-multi-button`, `…-sort-desc-multi-button`; group: `…-row-group-button` |
| Filter operator | `[data-id="pv-grid-header-filter-operator-select"]` | Contains (text) / Equals (date) | ng-select | text columns: Contains…; date columns: Equals, Not Equal, Less than, Less than or equal, Greater than, Greater than or equal, Is Empty, Is Not Empty, Yesterday, Last Week, Last Month, Last Year, Last X Days/Weeks/Months/Years, Between, Today. To choose: click the arrow, type the first letters, press Enter |
| Filter text | `[data-id="pv-grid-header-filter-value-input-0"]` | Filter | input | on value-list columns typing narrows the list below (it also matches longer terms, e.g. "Pyrexia" shows Hyperpyrexia too) |
| Date range (Between) | inputs `From`, `To` (aria-label) | From / To | date input | format dd-Mmm-yyyy, e.g. 01-Jan-2023 |
| Value list: select all | `[data-id="pv-grid-suggestions-select-all-checkbox"]` | (Select All) | checkbox | |
| Value list item | `[data-id="pv-grid-suggestions-item-checkbox-<value>"]` | the value, e.g. Pyrexia, Is Empty | checkbox | click the checkbox itself; clicking the label does not toggle it. The list is virtual-scrolled: type in the filter box to find a value |
| Apply | `[data-id="pv-grid-header-filter-apply-button"]` | ✓ (apply filter) | button | disabled until something changes |
| Reset | `[data-id="pv-grid-header-filter-reset-button"]` | ↻ (reset filter) | button | |
| Close without applying | `[data-id="pv-grid-header-filter-close-button"]` | ✕ (hide popup) | button | |

### PVOne.AI Assistant panel (dock on the right)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Panel | `[data-id="pvoneai-chat-window"]` | PVOne.AI Assistant, <alert name and dates> | panel | inside `[data-id="shell-dock-content"]`; covers the right part of the grid |
| Close | `[data-id="pvoneai-header-close-button"]` | ✕ (Close) | button | |
| Messages | `[data-id="pvoneai-message-list"]` | "Hello <user>! I'm your PVOne.AI Assistant. Type your question below." | list | each message `[data-id^="pvoneai-message-message-"]` |
| Question box | `[data-id="pvoneai-input-textarea"]` | Ask about signals, trends, PTs… | textarea | counter `[data-id="pvoneai-character-count"]` "0 / 32000" |
| Send | `[data-id="pvoneai-input-send-button"]` | Send (arrow) | button | disabled while the box is empty |
| Voice input | `[data-id="pvoneai-voice-button"]` | Start voice input | button | |
| Answer | text in the last message | Results (Field / Value table, e.g. Case Count) and Insights (bullets) | text | answer ids not captured (no question asked during mapping); find by the text "Case Count" / "Insights" |

### Activities tab

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Grid | `#activities-table-qa` | | grid | |
| Columns | `[data-id="alerts-activities-grid-header-<col>"]`: `casenumber`, `type`, `suspect`, `eventname`, `description`, `currentassignment`, `performedby`, `timestamp` | Case Number, Activity Type, Suspect Product, Event, Description, Current Assignment, Performed By, Timestamp | header | |
| Rows per page | `[data-id="alerts-activities-grid-page-length-select"]` | Show 10 / 25 / 50 / 100 | select | |
| Entries info | `[data-id="alerts-activities-grid-info"]` | Showing 1 to N of N entries | text | |

### Archived Alerts tab

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Grid | `#archived-alerts-table-qa` | | grid | |
| Columns | `[data-id="alerts-archived-alerts-grid-header-<col>"]`: `alertname`, `version`, `product`, `description`, `casecount`, `reviewedcases`, `daterange`, `lastmodified`, `state` | Alert Name, Version, Product, Description, Case Count, Reviewed Cases, Date Range, Last Modified, State | header | |

## Waits

- Screen loaded: `[data-id$="-details-grid-info"]` shows "Showing 1 to …" (title changes from "Aggregate Details" to "Individual Case Details" when ready). A spinner shows first; allow ~15 s.
- After applying a column filter: the info text changes to "… (filtered from M total entries)" (allow ~4 s).
- After switching tab: the tab's grid info text appears ("Showing … entries").
- PVOne.AI panel open: text "Type your question below". After Send: the answer shows "Case Count" / "Results" (can take ~20 s; "Insights" may render after "Case Count").

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Column title clicked | `[role=dialog]` with "Sort & Group" and "Filters" | apply, reset, hide popup (see above) |
| Show More Tools clicked | tools list `[data-id^="alert-details-tools-show-more-item-"]` | Escape closes |
| Long cell text | "View All" popover from `#datatable-ellipsis-icon-qa` | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|
| 76-non-siab | Test_ICR_16_oct (configId 21047, view 27931), 3288 cases; Primary PT Pyrexia: 1141; Pyrexia received in 2023: 158 (28-Oct-2026) | PVOne.AI count checks (PVS-103790) |

## Source files used (paths only, no code)

- none (live page only)
