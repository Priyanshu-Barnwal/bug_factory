# Aggregate alert details (PVS-NG, Angular)

| | |
|---|---|
| Source | none: built from the live page only (Angular PVS-NG source not available yet). Rebuild from source when the PVS-NG repository is available. |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (Agg-Daily-01, configId 23160, view 27808; menus and tabs opened, nothing applied or saved); 76-siab-mt, 2026-11-05 (PVS-96616 story test: Disposition filter, Field Selection lanes, Detailed View, Save As view, ad hoc and SMQ details) |
| URL | on the PVS-NG host (e.g. `https://pvsng-custom-formal.dv.rxlogix.com`): /alerts/aggregateCaseAlert/details?callingScreen=review&configId=<configId>&isAlertBursting=false (the app adds `&viewId=<viewId>`) |
| How to reach it | Alerts > Aggregate Review > click the alert name (see aggregate-review.md). Opening the PVS-NG URL directly in a fresh browser shows a blank page until the classic site (/signal/...) has been loaded once in the session: open any /signal page first. |

Notes:
- The page shares its layout and most ids with the ICR alert details page: header, breadcrumb, tabs, saved filter, Show More Tools, the column Sort & Group / Filters popup and the PVOne.AI panel are the same. See **icr-alert-details.md** for those; only what differs is listed here.
- Grid ids here start with `aggregate-case-alert-details-grid-…` (no execution number, unlike ICR). Panel/tab ids contain the view id: `aggregate-case-alert-<viewId>-…`.
- Row-level ids end in the row's id (e.g. `-501892`); `#pvs-alertsDetailsTable-…-qa`, `#disposition-option-qa`, `#datatable-ellipsis-icon-qa`, and the count-cell ids such as `#cummCount` repeat on every row: scope them to a row.
- The default view opened filtered: "Showing 1 to 50 of 237 entries (filtered from 247 total entries)" with no column filter icon showing, so the view itself filters some rows (probably closed dispositions). Read the "(filtered from …)" part before comparing counts.
- Columns come from the view (System View, saved views such as comment-test(S)) and Field Selection; the set below is System View on Agg-Daily-01 (Safety DB with FAERS and EVDAS columns).

## Elements

### Breadcrumb and panel tools (differences from ICR)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Back to the list | `a#pvs-breadcrumbs-link-qa` | Aggregate Review > | link | |
| Alert name and date range | `#pvs-breadcrumbs-dateRange-qa` | <alert name>: <from> - <to> | text | e.g. "Agg-Daily-01: 22-Oct-2026 - 23-Oct-2026" |
| Tabs | `#pvs-panelTools-alertDetails-qa`, `#pvs-panelTools-activities-qa`, `#pvs-panelTools-archivedAlerts-qa` | ALERT DETAILS, ACTIVITIES, ARCHIVED ALERTS | button (tab) | same ids as ICR |
| Tools list item | `[data-id="alert-details-tools-show-more-item-<n>"]` | 0 Field Selection, 1 Refresh, 2 Detailed View, 3 Export To, 4 Save View, 5 Alert Review, 6 Disposition, 7 Filters, 8 Clear Filters, 9 Alert Level Disposition, 10 Data Analysis | menu item | fewer items than ICR (no AI Proposed Disposition, PVOne.AI Summary, Add Case, Report); numbering differs, so match by text |
| View buttons | `[data-id$="-view-btn"]` | System View, comment-test(S), … | button | |

### Alert Details grid

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Grid | `#alertsDetailsTable-qa` (table `#DataTables_Table_0`) | | grid | loading overlay `#DataTables_Table_0_processing` |
| Select all rows | `[data-id="aggregate-case-alert-details-grid-select-all"]` | | checkbox | |
| Column header | `[data-id="aggregate-case-alert-details-grid-header-<column>"]` | | header | click the title (`.dt-column-title`) to open Sort & Group / Filters (see icr-alert-details.md) |
| Single columns | `dropdown` (C), `priority` (P), `actions` (A), `productname`, `soc`, `pt`, `alerttags`, `listed`, `dmeimeevdas`, `sdrevdas`, `rorvalueevdas`, `eb05`, `eb95`, `eb05faers`, `eb95faers`, `signalsandtopics`, `disposition`, `currentdisposition`, `rationale`, `assignedto`, `duedate` | C, P, A, Ingredient, SOC, PT, Categories, Listed, IME/DME (E), SDR (E), ROR (-) All (E), EB05, EB95, EB05 (F), EB95 (F), Signal, Current Disposition, Disposition To, DSS, Assigned To, Due In | header | |
| Stacked (two-value) columns | header `…-header-<a>-<b>`, each half `[data-id="aggregate-case-alert-details-grid-stack-header-<a>"]` | New Count / Cum Count (`newcount-cummcount`), New Count (F) / Cum Count (F) (`newcountfaers-cummcountfaers`), New EV (E) / Total EV (E) (`newevevdas-totalevevdas`), New Ser / Cum Ser (`newseriouscount-cumseriouscount`), New Ser (F) / Cum Ser (F) (`newseriouscountfaers-cumseriouscountfaers`), New Fatal / Cum Fatal (`newfatalcount-cumfatalcount`) | header | |
| Rows per page | `[data-id="aggregate-case-alert-details-grid-page-length-select"]` | Show 50 / 100 / 200 / 500 | select | |
| Entries info | `[data-id="aggregate-case-alert-details-grid-info"]` | Showing 1 to 50 of N entries (filtered from M total entries) | text | |
| Paging | `[data-id="aggregate-case-alert-details-grid-pagination-<first/previous/n/next/last>"]` | « ‹ 1 2 … › » | button | |

### Grid row (scope to one `tbody tr`)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Select row | `[data-id="aggregate-case-alert-details-grid-row-select-<rowIndex>"]` | | checkbox | |
| Row actions menu (C) | `[data-id^="action-dropdown-toggle-"]` | ⋮ | link | items: History, Comments, **Charts**, Attachment (`[data-id^="action-dropdown-<item>-"]`), and **Undo Disposition Change** `[data-id^="action-dropdown-undo-disposition-"]` when available (**changes data**) |
| Priority (P) | `[data-id^="priority-toggle-"]` | e.g. To be Prioritized | icon/link | **changes data** |
| Action items (A) | `[data-id^="action-count-dropdown-toggle-"]` | count | button | New / List as in ICR |
| SOC | `#soc-title-qa` | abbreviated SOC, e.g. Surg | text | full text via `#datatable-ellipsis-icon-qa` (View All) |
| Edit categories | `[data-id^="alert-tags-edit-icon-"]` | Add/Edit Categories | icon | **changes data** |
| Count values | `#newCount`, `#newCountFaers`, `#cummCountFaers`, `#newEvEvdas`, `#totalEvEvdas`, `#newSeriousCount`, `#newSeriousCountFaers`, `#cumSeriousCountFaers`, `#newFatalCount`, `#cumFatalCount` | numbers or "-" | text | per row |
| Cum Count drill-down | `[data-id="stacked-cell-cummCount-toggle"]` (`#cummCount`) | the count | link | menu: Case Series `[data-id="stacked-cell-cummCount-case-series"]`, Report `[data-id="stacked-cell-cummCount-report"]` |
| Cum Ser drill-down | `[data-id="stacked-cell-cumSeriousCount-toggle"]` | the count | link | Case Series / Report as above (`stacked-cell-cumSeriousCount-…`) |
| Disposition buttons | `[data-id="disposition-option-button-<n>"]` | e.g. RR, NVO, ST, 1RR | button | **changes data**; not shown on rows whose disposition is closed (first two rows on Agg-Daily-01); list depends on configuration |
| Assigned To | `[data-id^="assigned-to-link-"]` | user name | link | **changes data** |
| Due In | `#due-in-qa` (red when overdue: `#due-in-red-qa`) | days | text | |

### Activities tab

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Grid | `#activities-table-qa` | | grid | |
| Columns | `[data-id="alerts-activities-grid-header-<col>"]`: `type`, `suspect`, `eventname`, `description`, `currentassignment`, `performedby`, `timestamp` | Activity Type, Suspect Product, Event, Description, Current Assignment, Performed By, Timestamp | header | no Case Number column (ICR has one) |

### Archived Alerts tab

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Grid | `#archived-alerts-table-qa` | | grid | |
| Columns | `[data-id="alerts-archived-alerts-grid-header-<col>"]`: `alertname`, `version`, `product`, `description`, `casecount`, `reviewedcases`, `daterange`, `lastmodified`, `state` | Alert Name, Version, Product, Description, **PEC Count**, **Reviewed PECs**, Date Range, Last Modified, State | header | same ids as ICR, labels say PEC |

### Tools menu, Disposition filter, Field Selection, Detailed View (checked live 2026-11-05)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Disposition filter | Tools item "Disposition" (`[data-id^="alert-details-tools-show-more-item-"]:has-text("Disposition")`) | Select All / one checkbox per disposition | checkbox list | default ticks only open dispositions, so **closed PECs are hidden** ("filtered from N total entries"). Tick Select All to see every PEC. Not saved with a view |
| Field Selection lanes | `#selected` (`#pinnedColumns`, `#otherColumns`), `#secondary`, `#safety`; FAERS / EVDAS / VAERS optional lanes beside `#safety` | Selected Fields, Secondary Fields, Safety Optional Fields … | CDK drop lists | chips are `.cdk-drag`; drag with real mouse moves (bqa-bug-repro "Drag and drop"). Dropping on the Categories chip inserts beside it; empty `#secondary` takes a drop anywhere. Apply `[data-id="alerts-field-selection-panel-save"]`, cancel `…-cancel` |
| Previous-period fields | chips "Prev Period 1/2/3 <field>" in the optional lanes | e.g. Prev Period 1 IC | chip | grid header reads "Prev Period 1 <field> <dd/Mon/yy>"; "-" on a first execution |
| Detailed View | Tools item "Detailed View" | Detailed View | menu item | adds `&isCaseDetailView=true`; each row then shows a block with the Secondary Fields and their values (business-rule cell colours apply there too). Empty when Secondary Fields is empty |
| Save As view | Tools > Save View > `[data-id="alert-details-tools-save-as-view"]`; dialog `#viewName`, `#defaultView` (ticked by default), `#view-modal-save-qa`, `#view-modal-cancel-qa` | View Manager | dialog | opens the new view (`viewId` changes). Keeps Selected and Secondary Fields; a "Filter w/o Saving" temporary filter and the Disposition choice are not kept |
| Advanced filter (temporary) | `[data-id="advanced-filter-tool-add-icon"]` > Select Field / Select Operator (ng-select) / `spinbutton "Value"` > **Add** > "Filter w/o Saving" | Add New Filter | dialog | the criterion must be added to the box with Add first; the filter bar then shows "Temporary Filter" |
| Horizontal scroll | first ancestor of a header with `scrollWidth > clientWidth` (class `DataTables_Table_Body colResize-enabled`) | | container | setting `scrollLeft` on `.dt-scroll-body` does nothing. The first unpinned columns can sit under the pinned ones |
| Close menus before a shot | Escape, then click `#pvs-breadcrumbs-dateRange-qa` | | | the Tools menu and Disposition list stay open otherwise |
| Criteria page | `a[href*="viewExecutedConfig"]` | (info icon) | link | classic host, executed mode; see aggregate-alert-config-view.md |

### Variants

- **Ad hoc runs** (Adhoc Run ticked, including ad hoc DMV alerts) are listed in Alerts > Aggregate Adhoc Review
  (`/signal/aggregateOnDemandAlert/adhocReview`) and open at `/adhoc/adhocAggregateCase/details?callingScreen=review&configId=<id>`
  (title "Adhoc Aggregate Details"; one tab, no Disposition or Prev Period fields; Tools items in a different order: match by text).
- **SMQ alerts** (Data Mining Based on SMQ/EventGroup) show a "SMQ/Event Group" column instead of SOC/PT. Saved views are per
  alert type: a PT-level `viewId` on an SMQ alert gives a blank grid; open without `viewId`.
- **DMV alert details** showed a blank white panel on 76-siab-mt (2026-11-05): open bug PVS-106314.

## Waits

- Screen loaded: `[data-id="aggregate-case-alert-details-grid-info"]` shows "Showing 1 to …" (the page title stays "Aggregate Details"). The grid shows a processing overlay first; allow ~20 s.
- After applying a column filter: the info text changes (allow ~4 s).
- After switching tab: the tab's grid headers appear (allow ~4 s).

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Column title clicked | `[role=dialog]` "Sort & Group / Filters" (see icr-alert-details.md) | apply, reset, hide popup |
| Long cell text | "View All" popover from `#datatable-ellipsis-icon-qa` | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|
| 76-non-siab | Agg-Daily-01 (configId 23160, view 27808), PARACETAMOL, Safety DB, 247 PECs (237 in the default view) (29-Oct-2026) | general aggregate checks |

## Source files used (paths only, no code)

- none (live page only)
