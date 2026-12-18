# Signal details

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a; refreshed 2026-11-13 against 89793db687 (validation rule banner PVS-41128, priority badge PVS-97591; no selector removed). Live 2026-11-13, 76-siab-mt BQA_Common, signal 5859033: `#validationRuleBanner` present and hidden, close button present; header priority `a.changePriority.ico-circle` title "Urgent" shows circle "U" |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (Signal_test-UId28102026_132408, id 3953367; 7 tabs: Signal Information, Safety Observations, Linked Configurations, Assessment & References, Actions & Workflow, RMMs & Communications, Signal Reports; 66 of 75 sampled ids found; not on this environment (configuration-dependent, as noted in the map): `#dueDatePicker`, `#activeProfileSelect`, `#detectedBy`, `#topic`, `#aggStartDate`, `#aggEndDate`, `#haSignalStatus`, `#haDateClosed`, `#sendToDmsModal`; nothing changed) |
| URL | /signal/validatedSignal/details?id=<signal id> |
| How to reach it | Signal > Signal Summary > click the signal name in the grid (see [[signal-list]]). Needs ROLE_SIGNAL_MANAGEMENT_CONFIGURATION, _REVIEWER, _VIEWER or ROLE_VIEW_ALL, and access to the signal's products (otherwise "not found") |

Browser tab title "Signal Details" (`validated.signals.label`). The page has a fixed header strip (name, priority,
workflow state, disposition, assigned to, due in) above seven tabs. Only the first tab is active on load, **but**
the page reopens the last tab you used (localStorage `activeTab`) if you come back to the same URL.

Most rows on this page are built at runtime: every grid is a DataTable filled by AJAX after load, and the Signal
Workflow Log is re-fetched as HTML (`refreshSignalHistory`) and replaced inside `#signalHistory` each time the
Actions & Workflow tab is shown and after workflow or disposition changes. Wait for those before reading values.

Users without reviewer access (`hasSignalReviewerAccess` false) get `buttonClass` = `hidden`: the Update button, add
icons and row save icons below are hidden for them, and clicks on Workflow State and Assigned To show the warning
toast "You don't have access to perform this action".

**Duplicate ids on this page** (use the scoped selector given in the table):
`signalId` (3 times: header hidden input, Safety Observations hidden input, form hidden field), `signalName` (the
Signal Name input and a hidden input at the bottom of the page), `dueDate` (header due date and the action form),
`exportTypes` (Meetings and Activities export menus), `edit-box` (disposition, priority and revert justification),
`confirmJustification` / `cancelJustification` / `addNewJustification` (disposition and priority popovers),
`confirmUndoJustificationSignal` / `cancelUndoJustificationSignal` (revert modal and undo popover),
`edit-boxDis` / `addNewJustificationForDisassociation` (two popovers), `appType` / `exeConfigId` (action modals).
`#signalDiv` and `#validatedSignalTableContainer` here belong to the **Activities** panel, not the signal grid.

## Elements

### Header strip

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Signal name | `#validatedSignalName` | Signal Name | text | full name in the title (tooltip when truncated) |
| Signal id (hidden) | `#topic-page .fixed-page-head #signalId` | | hidden input | or `#signalIdPartner`, which is unique |
| Priority icon (can change) | `a.changePriority` in `.signalHeaderPriority` | Priority | popover trigger | opens `#priorityPopover`. Shown when the user is in any safety group, has a signal role (configuration, reviewer, admin, dev), or the signal uses a product group. Otherwise `a.priorityChangeNotAllowed` (no popover). Since PVS-97591 a priority with an abbreviation shows as a coloured circle `span.ico-circle` with the abbreviation inside the link (the icon `<i>` only when it has none); the priority name stays in the link's `title`. Same badge in `#priorityPopover` options (`a.changeToPriority[data-priority="<name>"]`) |
| Workflow state | `#workflowHeader` | Workflow State | link | only when Signal Workflow is enabled (otherwise the column has class `hide`). Click opens a select2 `select.manageWorkflowStateHeader` (name `manageWorkflowStateHeader`) whose options are built on click from the allowed next states |
| Current disposition | `h4.dispositionId` (attribute `data-id` = disposition id) | Current Disposition | text | |
| Undo disposition | `#revertDisposition` | (undo icon, title "Undo Disposition Change") | icon | only when undo is enabled for the last change and the user is admin or made that change. Opens `#revertJustificationSignalModal` or the undo popover |
| Disposition To buttons | `.currentDispOptions a.changeDisposition[data-disposition-id="<id>"]` | (disposition abbreviations; title = disposition name) | buttons | the list comes from the workflow rules for the current disposition. With forced justification each opens `#dispositionJustificationPopover` |
| Assigned to | `#assignedToAction` | Assigned To | link | click shows select2 `#assignedToActionAndWorkflow` (built by `g:initializeAssignToElement`) and opens it. Choosing a value saves at once |
| Due In | `#dueInHeader` | Due In | text | "<n> Days" or "-". Whole column shown only when system config Display Due In is on |
| Edit due date | `.editButtonEvent` (pencil) | | icon | only when `signal.editDueDate` is on and the user's role is in `signal.allowedUser`, and the signal has a due date. Shows `#dueDatePicker` with input `#dueInEdit #dueDate`; picking a date opens `#disassociationJustificationPopover` for a justification |

### Tabs

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Tab bar | `#detail-tabs` | | tabs | |
| Signal Information | `#signalInfoTab` (pane `#update`) | Signal Information | tab | active on load |
| Safety Observations | `#detailsTab` (pane `#details`) | Safety Observations | tab | label key `app.label.signal.management.review` |
| Linked Configurations | `#linkedConfigurationsTab` (pane `#linkedConfigurations`) | Linked Configurations | tab | tab shown only when `signalManagement.linkedConfigurations.enabled`; the pane is always in the page |
| Assessment & References | `#assessmentTab` (pane `#assessments`) | Assessment & References | tab | the template default text is "Assessment and References"; messages.properties gives "Assessment & References" |
| Actions & Workflow | `#actionAndWorkflow` (pane `#notifications`) | Actions & Workflow | tab | showing it reloads the activities grid and the Signal Workflow Log |
| RMMs & Communications | `#signalRmms` (pane `#rmmCommunication`) | RMMs & Communications | tab | |
| Signal Reports | `#documentManagement` (pane `#docManagement`) | Signal Reports | tab | tab shown only when `signalManagement.signalReports.enabled`; the pane is always in the page |

### Signal Information tab (`#update`)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Edit form | `form[name="signalEditForm"]` | | form | Grails should give it id `signalEditForm` too; check live |
| Error alert | `#update .edit-alert-danger` (text in `.error-message`) | | message | hidden (`hide`) until an update fails. Close `.errorButton` |
| Success alert | `#alert-success` (text in `.success-message`) | | message | hidden until an update succeeds; hides itself after 5 s |
| Profile | `#activeProfileSelect` | Profile | select | only when the user has more than one profile. Hidden value `#selectedProfileId` |
| Section heading | `#update .rxmain-container-header-label` (first) | Signal Summary | text | |
| Product Selection | `#showProductSelection` (display), search icon `a[data-target="#productModal"]` | Product Selection * | dictionary picker | value in hidden `#productSelection` (or `#productGroupSelection`). With the PV dictionary plugin the modal comes from the plugin |
| Event Selection | `#showEventSelection`, search icon `#searchEvents` | Event Selection | dictionary picker | value in hidden `[name="eventSelection"]` / `#eventGroupSelection` |
| Signal Name | `#update input[name="name"]` | Signal Name * | input | id `signalName` is duplicated on the page |
| Linked Signal | `#linkedSignal` | Linked Signal | select2 (multi, searches as you type) | info icon `#linkedSignalInfo` opens `ul.viewLinkedSignal` (filled at runtime) and shows only when there are linked signals |
| Signal Source | `#initialDataSource` | Signal Source * | select2 (multi) | options from configuration; disabled values greyed |
| Detected Date | `#detectedDate` (picker `#detected-date-picker`) | Detected Date * | date input | placeholder "Detected Date" |
| Evaluation Method | `[name="evaluationMethod"]` | Evaluation Method | select2 (multi) | |
| Action Taken | `[name="actionTaken"]` | Action Taken | select2 (multi) | |
| Risk/Topic Category | `[name="signalTypeList"]` | Risk/Topic Category | select2 (multi) | |
| Signal Outcome | `#signalOutcome` | Signal Outcome | multi select | options loaded at runtime for the current disposition (`/validatedSignal/signalOutcomes`); check live whether it is select2 |
| Reason for Evaluation | `[name="reasonForEvaluation"]` (expand icon `#resonForEvModal`) | Reason for Evaluation & Summary of Key Data | textarea | expand opens `#textarea-ext1` / `#textarea-ext2` |
| Comments | `#genericComment` (expand icon `#genCommentModal`) | Additional Information/Comments | textarea | |
| Regulatory Authority | `#isRegulatoryAuthority` | Regulatory Authority | checkbox | when ticked, `#regulatoryAuthorityName` (select2, placeholder "Select Regulatory Authority Name") becomes required |
| Dynamic user-defined fields | `#UD_Dropdown<n>`, `#UD_Date<n>`, `#UD_Text<n>` (n = 1..12) | from configuration | select / date / text | only the fields enabled for the user's profile show; labels are configurable |
| Other Signal Details section | heading "Other Signal Details" | | section | only when Detected By, Topic Information, Aggregate Date or Share With is enabled |
| Detected By | `#detectedBy` | Detected By | select | tenant setting `validatedSignal.show.detected.by` |
| Topic Information | `#topic` | Topic Information | input | `validatedSignal.show.topic.information` |
| Aggregate Report Start / End Date | `#aggStartDate`, `#aggEndDate` | Aggregate Report Start Date / Aggregate Report End Date | date inputs | `validatedSignal.aggregateDate.enabled` |
| Share With | built by `g:initializeShareWithElement` | Share With | select2 | `validatedSignal.shareWith.enabled`; then required |
| Health Authority Signal Status section | heading "Health Authority Signal Status" | | section | only when `validatedSignal.show.health.authority` |
| HA Signal Status | `#haSignalStatus` | Signal Status | select2 | |
| HA Date Closed | `#haDateClosed` (picker `#haDateClosedDatePicker`) | Date Closed | date input | this is the Health Authority date closed, not the workflow log "Date Closed" |
| HA comments | `[name="commentSignalStatus"]` | Comments on Signal Status | textarea | |
| Update | `#updateSignal` | Update | submit button | hidden without reviewer access. Disabled while saving |

### Safety Observations tab (`#details`)

All four panels load **expanded** (`collapse in`). Panel headers are collapse links; the search icon in each header is
`.action-search-btn`.

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Aggregate panel toggle | `a[href="#accordion-pvs-aggreview"]` | Aggregate Review Observations | collapse link | |
| Aggregate grid | `#rxTableAggregateReview` | | DataTable | columns come from the aggregate field label configuration (name, productName, soc, newCount, newSeriousCount, prrValue, rorValue, eb/ebgm, disposition); labels are configurable |
| ICR panel toggle | `a[href="#accordion-pvs-singlereview"]` | "<ICR label> Observations" | collapse link | the prefix comes from `cacheService.icrLongLabel` (configurable) |
| Add Case | `#addCaseSignal` | (plus icon, title "Add Case") | icon | many roles allowed. Warns "Product Name for the Signal is mandatory while adding the cases" when the signal has no product |
| ICR grid | `#rxTableSingleReview` | | DataTable | columns: Alert Name, Priority, Case Number / Product / Event (labels from `columnLabelForSCA`, configurable), Disposition, History |
| Literature panel toggle | `a[href="#accordion-pvs-litereview"]` | Literature Review Observations | collapse link | |
| Literature grid | `#rxTableLiteratureReview` | | DataTable | columns: Alert Name, Priority, Title, Author Name, Publication Date, Disposition |
| Adhoc panel | `#adhocObservation`, toggle `a[href="#accordion-pvs-adhocreview"]` | Adhoc Review Observations | collapse link | label passes through `AdhocObservationLabelUtil` (tenant can relabel) |
| Adhoc grid | `#rxTableAdHocReview` | | DataTable | columns from `nameToLabelMap` (name, productSelection, eventSelection, detectedBy, initialDataSource, disposition), labels configurable |

### Linked Configurations tab (`#linkedConfigurations`)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Add configuration menu | `#linkedConfigurations .exportPanel` | (plus icon, title "Alert Configuration") | dropdown | only for configuration roles. Items open the ICR / "Aggregate Configuration" / "EVDAS Configuration" create pages in a new tab with `signalId` |
| Linked configuration grid | `#linkedConfigurationTable` | | DataTable | columns: Alert Name, Alert Type, Version, Date Range, Alert Criteria, Execution Date, Action |

### Assessment & References tab (`#assessments`)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| References panel toggle | `a[href="#accordion-pvs-references"]` | References | collapse link | loads expanded |
| Add reference | `#addReference` | (plus icon, title "Add reference") | icon | shows the new-row footer `tfoot.reference-table-foot` |
| References grid | `#reference-table` | | DataTable | columns: Reference Type *, Description, File Name *, Added By, Date, (actions) |
| New reference type | `#assessmentReferenceType` | | select2 | in the footer row |
| New reference description | `#referencesTextArea` | | textarea | |
| New reference file | `#attachmentFilePath` (read-only), browse button `button[data-target="#attachmentFileModal"]` | placeholder "Attach a file" | file picker | opens `#attachmentFileModal` |
| Save new reference | `tfoot.reference-table-foot .saveAttachment` | (tick, title "Save") | icon | |
| Assessment Reports panel | `a[href="#accordion-pvs-assessments"]` | Assessment Reports | collapse link | loads expanded |
| Assessment Criteria | `[href="#assessmentFilterPanel"]` header, body `#assessmentFilterPanel` | Assessment Criteria | panel | only for ROLE_ADMIN, reviewer or configuration roles. Body loads expanded |
| Advanced Field Options | `i[title="Advanced Field Options"]` | (list icon) | icon | toggles `#optionsPopup` (hidden on load) with checkboxes `#opt`, `#limitToSusProd`, `#queryOpt`, `#dateRangeTypeOpt`, `#evalCaseDate`, `#analysisFile` |
| Assessment product | `#showProductSelectionAssessment`, search `#searchProductsAssessment` | Product Selection | dictionary picker | opens `#productModalAssessment` |
| Assessment event | `#showEventSelectionAssessment`, search `#searchEventsAssessment` | Event Selection | dictionary picker | opens `#eventModalAssessment` |
| Date Range | `#assessmentFilterPanel select[name="dateRange"]` | Date Range | select2 | default Last Year. Custom shows `#assessmentCustomStartDate`, `#assessmentCustomEndDate` |
| Inclusion options | `#excludeFollowUp`, `#excludeNonValidCases`, `#missedCases`, `#limitToSuspectProduct` | | checkboxes | |
| Query | `select[name="alertQuery"]` (view link `#queryInfo`) | Choose a Query | select2 | |
| Date Range Type | `#dateRangeType` | Date Range Type * | select | |
| Generate Analysis | `#analysis`, type `#spotfireType` | Generate Analysis | checkbox + select | only for ROLE_DATA_ANALYSIS |
| Generate | `.data-analysis-assessment` | Generate | button | disabled (pointer events off) when the signal's data source is not Safety DB |
| Data Analysis And Reports | `a[href="#analysisDetails"]`, refresh `.refresh-analysis-table` | Data Analysis And Reports | collapse link | loads expanded |
| Analysis grid | `#signal-analysis-table` | | DataTable | columns: File Name, Product, Event, Date Range, Generated By, Generated On, Reports |

The Charts and Assessment Details sections are inside a template condition that is always false, so they are not on
the page.

### Actions & Workflow tab (`#notifications`)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Signal Workflow Log section | `#signalHistory` | Signal Workflow Log | section | content replaced at runtime (see top). Loads expanded (no collapse) |
| Workflow log grid | `#signal-history-table` | | table (not a DataTable) | columns with workflow on: From State, To State *, Comment, Performed By, Date *, (icons). With workflow off: Status *, Comment, Performed By, Date * |
| Log row | `#signal-history-table tr.signalHistoryRow:not(.tr_clone)` | | row | hidden id in `input.signalHistoryId`. The template row `tr.tr_clone.hidden` is a copy for new rows |
| Row milestone (status) | `select.select2-status` in the row (id `signalStatus<i>`, i from 0; a new row on an empty log is `#signalStatusNew`) | To State / Status | select2 | options from the `signalHistoryStatus` attribute list (configurable) plus "Due Date" when Display Due In is on. Milestone names used by the code: Due Date, Date Closed, Validation Date, Assessment Date, Assessment Completion Date |
| "Date Closed" row | the row whose `select.select2-status` has "Date Closed" selected | Date Closed | row | its date is `input.date-created` in that row |
| Row date | `input.date-created` (name `date-created<i>`, or `Date` on new rows) | Date * | date input | placeholder "Select Date" |
| Row comment | `textarea.comment` (name `comment<i>`; workflow off: input `#SignalStatusComments`, repeated per row) | Comment | textarea | expand `.openStatusComment` opens `#textarea-ext1` titled "Status Comment" |
| Row from state | `input.workflow-from-state` | From State | input (disabled on saved rows) | workflow on only |
| Save row | `#signal-history-table .save-history` | (tick, title "Save") | icon | hidden without reviewer access |
| Add row | `#signal-history-table .btn-add-row` | (plus, title "Add row") | icon | only on the last row when adding is allowed; class `disabled` otherwise |
| Actions panel heading | `.rxmain-container-header-label` with text "Actions" | Actions | section | |
| Add Action | `#notifications a.action-create` (first) | (plus, title "Add Action") | icon | the script hides the second `.action-create`. Opens `#createActionModal` |
| Action search | `#notifications .action-search-btn` | (search icon) | icon | |
| Action grid | `#action-table` | | DataTable | columns: Id, Type, Action, Details, Due Date, Assigned To, Status, Completion Date |
| Meetings heading | text "Meetings" | Meetings | section | |
| Add Meeting | `a.meeting-create` | (plus, title "Add Meeting") | icon | opens `#createMeetingModal` |
| Meeting search | `.meeting-search-btn` | (search icon) | icon | |
| Meetings export | Meetings header `.exportPanel` | (export icon, title "Export to") | dropdown | its menu id `exportTypes` repeats in Activities |
| Meeting grid | `#meeting-table` | | DataTable | columns: Meeting Title, Meeting Date, Meeting Minutes, Owner, Agenda, Last Modified By, Last Modified, Action Status |
| Activities toggle | `#accordion-pvs-analysis-toggle` | Activities | collapse link | body `#signalDiv` loads **expanded** (`collapse in`) even though the link has class `collapsed`. Clicking also reloads the grid |
| Activity search | `.activity-search-btn` | (search icon) | icon | |
| Activities export | Activities header `.exportPanel`, links `a.js-export-signal-activities` | Save as Word / Save as Excel / Save as PDF | dropdown | go to /activity/exportSignalActivitiesReport?outputFormat=DOCX (or XLSX, PDF) |
| Activity grid | `#signalActivityTable` | | DataTable | columns: Activity Type, Description, Performed By, Timestamp. Data from /activity/activitiesBySignal?id=<signal id> |

### RMMs & Communications tab (`#rmmCommunication`)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| RMMs panel toggle | `a[href="#accordion-pvs-rmms"]` | RMMs | collapse link | loads expanded |
| Add RMM | `#addRMMSRow` | (plus, title "Add RMMs") | icon | shows the new-row footer `tfoot.newRow` |
| RMM grid | `#signal-rmms-table` | | DataTable | columns: Type, Country, Description, File Name, Resp., Status, Due Date, (actions). Rows built at runtime |
| New RMM type | `#rmmTypeSelect select[name="rmmType"]` | placeholder "Select" | select | |
| New RMM country / description / file | `#addNewCountry`, `#signalRMMDescription`, `#attachmentFilePathRmm` | | inputs | |
| Save RMM row | `#signal-rmms-table .saveRecord` | (tick, title "Save") | icon | |
| Row edit / delete | `.editRecord` (title "Edit"), `.deleteRecord` (title "Delete") | | icons | built at runtime per row |
| Communications toggle | `a[href="#accordion-pvs-communication"]` | Communications | collapse link | loads expanded |
| Add Communication | `#addCommunicationRow` | (plus, title "Add Communications") | icon | |
| Communication grid | `#signal-communication-table` | | DataTable | columns: Type, Country, Description, File Name, Resp., Status, Due Date, Email Sent, (actions) |
| New communication fields | `#communicationTypeSelect`, `#addNewCountryComm`, `#signalCommunicationDescription`, `#attachmentFilePathComm` | | inputs | |
| Send email (row) | `.table-row-mail` | (mail, title "Mail") | icon | opens `#emailGenerationModal` |

### Signal Reports tab (`#docManagement`)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Reports table | `#generated-reports` | Report Name / Download | table | |
| Signal Summary Report downloads | `#generated-reports a.downloadReport.pdf` (or `.xlsx`, `.word`) | Signal Summary Report | links | |
| Summary report settings | `a[data-target="#signalSummaryReportPreferenceModal"]` | (gear icon) | link | |
| PBRER Signal Summary Report | `a[href*="generateSignalReports"][href*="outputFormat=PDF"]` (or XLSX, DOCX) | PBRER Signal Summary Report | links | |
| All Signal Actions | `a[href*="exportSignalActionDetailReport"]` | All Signal Actions | links | |
| Send to DMS | `.sendToDms` | (upload icon, title "Send to DMS") | link | only when `dms.enabled`; opens `#sendToDmsModal` |
| Document Management section | heading "Document Management" | | section | shared document widget; not mapped in detail |

## Waits

- Screen loaded: `#validatedSignalName` has text and `#signalActivityTable tbody tr` is present.
- After a tab click: the pane (`#update`, `#details`, ...) gets class `active in`; grids in it re-adjust their columns.
- Actions & Workflow tab ready: `#signal-history-table` is present inside `#signalHistory` (re-rendered by AJAX) and `#signalActivityTable tbody tr` is present.
- After Update: `#alert-success` loses class `hide` (hides again after 5 s), or `.edit-alert-danger` shows with the error list. The page scrolls to the top.
- After a workflow state change: success toast "The workflow state changed successfully", `#workflowHeader` shows the new state, `#dueInHeader` may change, and the Signal Workflow Log and activities reload.
- After an assigned-to change: success toast "Assignee has been changed" and the activities grid reloads.
- After saving a workflow log row: success toast "Signal Status has been saved".
- After saving / deleting an RMM or communication row: toast "Record saved successfully" / "Record Deleted Successfully".
- After sending an RMM email: toast "Email has been sent successfully".
- Toasts are top-right `.notifyjs-metro-base` popups that hide after about 5 seconds.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Disposition with justification | `#dispositionJustificationPopover`, textarea `#edit-box` | `#confirmJustification`, `#cancelJustification`, `#addNewJustification` (ids repeat in the priority popover; scope by popover id) |
| Priority change | `#priorityPopover`, then `#priorityJustificationPopover` | `#priorityJustificationPopover #confirmJustification`, `#cancelJustification` |
| Signal validation rule blocks an action (PVS-41128) | red banner `#validationRuleBanner` (`.alert-danger`) above the tab panes, rule messages (bullet list) in `#validationRuleBannerContent`; error toasts holding a list are redirected here instead of a toast. Hidden by default (`display:none`) | close `#validationRuleBanner button.close` (×) |
| Save makes the signal Read Only (PVS-41128) | warning toast "Warning" naming the rules (server header `X-Signal-Read-Only-Warning`), shown 10 s | |
| Undo disposition | `#revertJustificationSignalModal` (textarea `#edit-box`) or popover `#undoableJustificationPopover` (`#edit-boxDis`) | `#confirmUndoJustificationSignal`, `#cancelUndoJustificationSignal`, `.modalCloseBTN` |
| Due date justification | `#disassociationJustificationPopover`, title " Justification " | `#confirmJustificationForDisassociation`, `#cancelJustificationForDisassociation`, `#addNewJustificationForDisassociation` |
| Workflow state blocked | warning toast "The decision for the signal has not been completed yet. Please change the disposition before moving to the next signal workflow state." | |
| No reviewer access | warning toast "You don't have access to perform this action" | |
| Workflow log row incomplete | warning toast "Please provide information for all the mandatory fields which are marked with an asterisk (*)" | |
| Workflow log future date | warning toast "User cannot create and save any entry with future date range." | |
| Validation date already present | error toast "Validation date is already available." | |
| Update failed | `.edit-alert-danger .error-message` list, e.g. "Please provide information for all the mandatory fields which are marked with an asterisk (*)", "Detected Date cannot be future date", "Detected Date for a Signal cannot be earlier than 01-Jan-1900.", "Signal Share with field cannot be empty", "Not able to update signal" | `.errorButton` |
| Create Action | `#createActionModal`, title `#createActionLabel` "Create Action". Fields: `[name="type.id"]`, `[name="config.id"]`, `#createActionModal #dueDate`, `#completedDate`, `[name="actionStatus"]`, `[name="details"]`, `#comments` | `#create-action-btn` "Create", "Close" |
| Edit Action | `#editActionModal`, title `#editActionLabel` "Edit Action" | `.update-action` "Update", "Cancel" |
| Create Meeting | `#createMeetingModal`, title `#createModalLabel` "Create Meeting". Fields `#meetingTitle`, `#meetingOwner`, `#meetingAttendees-create`, `#meetingDate`, `#meetingTime`, `#duration`, `#isRecurringMeeting`, `#meetingMinutes`, `#meetingAgenda` | `#create-meeting-btn` "Create", `.closeMeetingModal` "Close" |
| Edit / minutes of a meeting | meetingEditModal, meetingMinutesModal templates | not mapped in detail |
| Extended text | `#textarea-ext1` (textarea `#referencesExpandedTextArea`) or `#textarea-ext2` (`#textarea-ext-2`) | `.updateTextarea` "Update" / "Add", "Cancel" |
| Attach file (references) | `#attachmentFileModal`, radios `#filetypeAttach` / `#filetypeLink`, upload `#uploadAttachment` | |
| RMM email | `#emailGenerationModal`, title "Risk Minimization Measures" (or "Communications"). Fields `#sentTo` (select2), `#subject`, `#emailContentMessage` | `#emailGenResetBtn` "Reset", "Cancel" (`[data-dismiss="modal"]`), `#sendMessage` "Send" |
| Signal history | `#signalHistoryModal` "Signal History", table `#signalHistoryModalTable` | `.previous-followUp` "Close" |
| Topic upgraded | bootbox alert "<name> has been upgraded to signal successfully" | OK |
| Page messages | `/includes/layout/flashErrorsDivs` under the header strip | `.close` |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/validatedSignal/details.gsp
- grails-app/views/validatedSignal/_edit.gsp
- grails-app/views/validatedSignal/_signalConfiguration.gsp
- grails-app/views/validatedSignal/_signalDetails.gsp
- grails-app/views/validatedSignal/_signalDynamicFields.gsp
- grails-app/views/validatedSignal/_review.gsp
- grails-app/views/validatedSignal/_linkedConfigurations.gsp
- grails-app/views/validatedSignal/_actionsAndWorkflow.gsp
- grails-app/views/validatedSignal/includes/_ha_signal_status_create.gsp
- grails-app/views/validatedSignal/includes/_aggregateReview.gsp
- grails-app/views/validatedSignal/includes/_singleReview.gsp
- grails-app/views/validatedSignal/includes/_literatureReview.gsp
- grails-app/views/validatedSignal/includes/_adHocReview.gsp
- grails-app/views/validatedSignal/includes/_linkedConfigurationTable.gsp
- grails-app/views/validatedSignal/includes/_assessment.gsp
- grails-app/views/validatedSignal/includes/_signalWorkflow.gsp
- grails-app/views/validatedSignal/includes/_signal_history_panel.gsp
- grails-app/views/validatedSignal/includes/_signal_history.gsp
- grails-app/views/validatedSignal/includes/_signal_history_disable_workflow.gsp
- grails-app/views/validatedSignal/includes/_activities.gsp
- grails-app/views/validatedSignal/includes/_rmmCommunication.gsp
- grails-app/views/validatedSignal/includes/_signal_rmms.gsp
- grails-app/views/validatedSignal/includes/_signal_communication.gsp
- grails-app/views/validatedSignal/includes/_email_generation_modal.gsp
- grails-app/views/validatedSignal/includes/_documentManagement.gsp
- grails-app/views/validatedSignal/includes/_extendedTextarea.gsp
- grails-app/views/includes/widgets/_action_list_panel.gsp
- grails-app/views/includes/widgets/_meeting_minutes.gsp
- grails-app/views/includes/modals/_actionCreateModal.gsp
- grails-app/views/includes/modals/_action_edit_validated_signal.gsp
- grails-app/views/includes/modals/_meetingCreateModal.gsp
- grails-app/views/includes/modals/_signal_revert_justification_modal.gsp
- grails-app/views/includes/modals/_signalHistoryModal.gsp
- grails-app/views/includes/modals/_addAttachmentFileModal.gsp
- grails-app/views/includes/popover/_dispositionJustificationSelect.gsp
- grails-app/views/includes/popover/_undoableJustificationPopover.gsp
- grails-app/views/includes/popover/_JustificationSelectionForDisassociation.gsp
- grails-app/views/includes/popover/_prioritySelect.gsp
- grails-app/views/includes/_priorityBadge.gsp
- grails-app/views/includes/popover/_priorityJustificationSelect.gsp
- grails-app/views/action/_form.gsp
- grails-app/views/meeting/_form.gsp
- grails-app/assets/javascripts/app/pvs/validated_signal/validated_signal_create.js
- grails-app/assets/javascripts/app/pvs/validated_signal/review.js
- grails-app/assets/javascripts/app/pvs/validated_signal/actionManagement.js
- grails-app/assets/javascripts/app/pvs/validated_signal/rmm_communication.js
- grails-app/assets/javascripts/app/pvs/disposition/disposition-change.js
- grails-app/assets/javascripts/app/pvs/actions/actions.js
- grails-app/assets/javascripts/app/pvs/meeting/meeting.js
- grails-app/assets/javascripts/app/pvs/activity/activities.js
- grails-app/assets/javascripts/application.js (updateSignalOutcome)
- grails-app/assets/javascripts/i18n/en.json
- grails-app/controllers/com/rxlogix/ValidatedSignalController.groovy (details, update, refreshSignalHistory, saveWorkflowState, saveAssignedTo)
- grails-app/services/com/rxlogix/ValidatedSignalService.groovy (updateSignal messages)
- src/main/groovy/com/rxlogix/Constants.groovy (WorkFlowLog milestone names)
- grails-app/i18n/messages.properties
