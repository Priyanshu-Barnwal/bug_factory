# Alert Level Review (details)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (TestAgg-23Oct, id 3854652; 59 of 62 sampled selectors found; not on the page, as the source says: `#assignedToAction`, `#assignedToActionAndWorkflow`, `#signal-rmms-table`; nothing changed) |
| URL | /signal/alertLevelReview/details?id=<id>&isAlertBursting=false |
| How to reach it | Alerts > Aggregate Review (or Individual Case Review) list > click the value in the "State" column |

The browser tab title is "Alert Review" (message `alert.level.review.label`). Page container `#alert-level-page`. The
header is read-only text except the Workflow State link. Below it, in page order: Distribution by Product,
Distribution by Disposition, References, Communications, Workflow Log, Activities.

**Collapsed panels.** Workflow Log (`#alertHistory`) and Activities (`#signalDiv`) load COLLAPSED on this screen. Their
grids are in the DOM but hidden, and nothing inside them can be clicked until the header link is clicked
(`#accordion-alert-history-toggle`, href `#alertHistory`; `#accordion-pvs-analysis-toggle`, href `#signalDiv`). References
(`#accordion-pvs-references`) and Communications (`#accordion-pvs-communication`) load EXPANDED. Clicking a header link
again collapses the panel.

**Risk Minimization Measures.** Live use reported a Risk Minimization Measures panel, but details.gsp at this commit
renders no RMM panel or `#signal-rmms-table`; the only "Risk Minimization Measures" text in the included source is the
default title of the mail dialog `#emailGenerationModal`. Not mapped; check live.

**Reviewer access.** When the page variable `hasReviewerAccess` is false, clicking Workflow State (or Assigned To) shows
the warning "You don't have access to perform this action", and the action column of References is hidden.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Page container | `#alert-level-page` | | container | |
| Alert id (hidden) | `#alertLevelReviewId`, also `#signalIdPartner` | | hidden input | both hold the alert level review id |
| Alert Name | `#alertName a` | (alert name) under "Alert Name" | link | goes back to the alert's review screen (URL built by the server). Full name in the `title` |
| Date Range | `#alertLevelDateRange` | (date range) under "Date Range" | text | |
| Workflow State | `#workflowHeader` | (current state) under "Workflow State" | link | click hides the link and opens select2 `#manageWorkflowStateHeader` listing the current state plus the allowed next states. Current state also in `data-original-title` |
| Workflow State picker | `#manageWorkflowStateHeader` (`[name="manageWorkflowStateHeader"]`, class `.manageWorkflowStateHeader`) | | select2 | hidden until `#workflowHeader` is clicked. Choosing a different state saves at once (no Save button): server first checks it is allowed, then saves, shows "The workflow state changed successfully", updates Due In and reloads Workflow Log and Activities. Closing without a change just shows the link again |
| Assigned To | header text under "Assigned To" (no id in source) | (user or group name) | text | **Source shows read-only text**: the `#assignedToAction` link and select2 `#assignedToActionAndWorkflow` are commented out in details.gsp at this commit, though the page script still handles them. Confirmed live on 76-non-siab (29-Oct-2026): neither id exists, Assigned To is plain text. If a later build restores them, a change saves at once and shows "Assignee has been changed" |
| Due In | `#dueInHeader` | "<n> Days" or "-" under "Due In" | text | refreshed after a workflow state change |
| Archived review pending note | text "One of the archived alert versions is pending review..." | | text | only when an archived alert version is pending review |
| Distribution by Product grid | `#productDistributionTable` (body `#distribution-by-product-body`) | Distribution by Product | DataTable | columns: Product (or the product hierarchy label), Total PECs / Total Cases, PECs Percentage (%) / Cases Percentage (%) (Cases wording for Individual Case Review alerts). 5 rows per page, page size 5/10/15/20, sorted by column 2 descending |
| Distribution by Disposition grid | `#distribution-by-disposition-table` (body `#distribution-by-disposition-body`) | Distribution by Disposition | DataTable | columns: Disposition, Total PECs / Total Cases, PECs Percentage (%) / Cases Percentage (%). Same paging as above |
| References panel header | `a[href="#accordion-pvs-references"]` | References | collapse link | panel body `#accordion-pvs-references`, expanded on load |
| Add reference | `#addReference` (class `.Add-new-row`) | (+ icon, title "Add reference") | icon link | shows the new-row footer `tfoot.reference-table-foot` |
| References grid | `#reference-table` | | DataTable | columns: Reference Type*, Description, File Name*, Added By, Date, (actions). Wrapper `#reference-table_wrapper` |
| New reference: Reference Type | `tfoot #assessmentReferenceType` (`[name="signalStatus"]`, class `.assessmentReferenceType`) | | select2 | mandatory; error "Please select a Reference Type" if empty. **`[name="signalStatus"]` and id `assessmentReferenceType` are repeated on every grid row**, so scope to `tfoot` or the row |
| New reference: Description | `#referencesTextArea` (class `.comment`) | | textarea | maxlength 8000. Expand icon `.reference-table-foot .openStatusComment` opens `#textarea-ext1` |
| New reference: File Name | `tfoot #attachmentFilePath` | placeholder "Attach a file" | input (disabled) | filled from the Add File dialog. Hidden file input `#assessmentFile` |
| New reference: browse | `.reference-table-foot button.btn-file-upload` | (search icon) | button | opens `#attachmentFileModal` |
| New reference: Save | `.reference-table-foot .saveAttachment` | (check icon, title "Save") | icon link | messages "Attachment Saved Successfully" / "Reference Saved Successfully" |
| New reference: discard | `#removeReference` | (x icon, title "Delete") | icon link | hides the new-row footer |
| Edit reference row | `#reference-table a.editAttachment` | (pencil, title "Edit") | icon link | turns the row editable; then `.updateAttachment` (title "Update") saves, `.cancelAttachment` (title "Cancel") reverts. Row file browse: `#reference-table button.btn-file-upload.allowEdit` |
| Delete reference row | `#reference-table a.deleteAttachment` | (x, title "Remove") | icon link | confirm dialog "Delete Attachment" / "Delete Reference" |
| Reference link / file | `#reference-table a.hyper-link` | (file or link name) | link | file links go to `/signal/attachmentable/download?type=assessment...`; reference links open in a new tab |
| Communications panel header | `a[href="#accordion-pvs-communication"]` | Communications | collapse link | panel body `#accordion-pvs-communication`, expanded on load |
| Add communication | `#addCommunicationRow` (class `.add-new-row`) | (+ icon, title "Add Communications") | icon link | shows the new-row footer `tfoot.newRowCommunication`; Performed By is pre-set to the current user and locked |
| Communications grid | `#signal-communication-table` | | DataTable | columns: Type*, Description, File Name, Performed By, Email Sent, (actions). Rows `tr[data-id="signal-communication-table"]`, sorted by Email Sent descending. Wrapper `#signal-communication-table_wrapper` |
| New communication: Type | `#communicationTypeSelect [name="rmmType"]` (class `.rmmType`) | Select | select | first option "Select"; default from configuration. `[name="rmmType"]` is reused in rows |
| New communication: Description | `#signalCommunicationDescription` (`[name="description"]`) | | textarea | maxlength 8000. Expand icon `.newRowCommunication .openStatusComment` opens `#textarea-ext1` |
| New communication: File Name | `#attachmentFilePathComm` | placeholder "Attach a file" | input | **id repeated in each grid row** (hidden there); scope to `tfoot` |
| New communication: browse | `.newRowCommunication button.btn-file-upload` | (search icon) | button | opens `#rmmAttachmentFileModal` |
| New communication: Performed By | `#communicationResp` | (current user) | select2 | disabled on this screen |
| New communication: Save | `.newRowCommunication .saveRecord` | (check, title "Save") | icon link | "Record saved successfully" |
| New communication: discard | `.newRowCommunication .remove-comm-row` | (x, title "Delete") | icon link | hides the new-row footer |
| Edit / delete / mail a communication | `#signal-communication-table .editRecord` / `.deleteRecord` / `.table-row-mail` | titles "Edit" / "Delete" / "Mail" | icon links | Edit and Delete only while Email Sent is empty. Row save `.saveRecord` (hidden until Edit). Delete asks "Delete Communication". Mail opens `#emailGenerationModal` |
| Workflow Log panel header | `#accordion-alert-history-toggle` (href `#alertHistory`) | Workflow Log | collapse link | **collapsed on load**; click before using anything inside |
| Workflow Log grid | `#alert-level-history-table` | | DataTable | columns: From Status, To Status, Comment, Performed By, Date, (save). Rows `tr.signalHistoryRow`. No search box |
| Row: From Status | `tr.signalHistoryRow input.workflow-from-state` | | input (disabled) | row id in hidden `.signalHistoryId` |
| Row: To Status | `tr.signalHistoryRow input.status` | | input (disabled) | |
| Row: Comment | `tr.signalHistoryRow textarea.comment` | | textarea | maxlength 8000; saved value in `data-original-value` |
| Row: expand comment | `tr.signalHistoryRow .openStatusComment` | (expand icon, title "Open in extended form") | icon link | opens `#textarea-ext1` titled "Status Comment" |
| Row: Date | `tr.signalHistoryRow input.date-created` | DD-MMM-YYYY | input (disabled) | |
| Row: Save | `tr.signalHistoryRow a.save-history` | (check, title "Save") | icon link | saves only if the comment changed; "Alert Level Review Status has been saved", then Activities reloads. Disabled after one click |
| Activities panel header | `#accordion-pvs-analysis-toggle` (href `#signalDiv`) | Activities | collapse link | **collapsed on load**; clicking it also reloads the grid |
| Activities search toggle | `#signalDiv` header `a.activity-search-btn` | (search icon, title "Search") | icon link | shows or hides the search box `#signalActivityTable_filter` (hidden by default) |
| Activities export | Activities header `span.exportPanel` (menu `#exportTypes`) | (export icon, title "Export to") | dropdown | links `a.js-export-signal-activities` to `/activity/exportSignalActivitiesReport?outputFormat=DOCX` (or `XLSX`, `PDF`): "Save as Word", "Save as Excel", "Save as PDF" (check labels live) |
| Activities grid | `#signalActivityTable` (container `#validatedSignalTableContainer`) | | DataTable | columns: Activity Type, Description, Performed By, Timestamp |
| Activity: view full description | `#signalActivityTable a.view-all` (class `.ico-dots`) | (dots icon, title "View All") | icon link | Description over 150 characters is cut with "..."; the dots link opens a popover `.webui-popover-inner` with the full text (also in the link's `more-data`) |

## Waits

- Screen loaded: `#workflowHeader` has text and `#productDistributionTable tbody tr` and `#distribution-by-disposition-table tbody tr` are present (data or "No data available in table").
- Before using Workflow Log or Activities: click its header link, then wait until `#alert-level-history-table` / `#signalActivityTable` is visible (Bootstrap collapse animation).
- After choosing a Workflow State: notification "The workflow state changed successfully" (or a warning/error, and `#workflowHeader` shows the old state again); `#workflowHeader` shows the new state.
- After Save on a Workflow Log row: notification "Alert Level Review Status has been saved".
- After Save on a reference or communication: notification ("Reference Saved Successfully", "Attachment Saved Successfully", "Record saved successfully") and the grid reloads.
- Notifications are top-right toasts that hide after about 5 seconds.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Expand a comment or description | `#textarea-ext1`, title `.modal-title` set to "Status Comment" (template default "Description"), text area `#referencesExpandedTextArea` (`.textAreaValue`), with a character counter (8000) | `.updateTextarea` "Update" (reads "Add" when the box was empty; copies the text back to the row field, does not save), "Cancel" (`[data-dismiss="modal"]`), `.close` (x). Read-only if the row field is disabled. `#textarea-ext2/3/4` also exist but this screen uses `#textarea-ext1` |
| Reference file/link (browse in References) | `#attachmentFileModal`, title "Add File". Name `#attachmentName` (label `#attachmentTypeName` "File Name" or "References"), radios `#filetypeAttach` "Attach File" / `#filetypeLink` "Reference Link" (`[name="filetype"]`), path `#literatureFilePath` | `#addFile` "Add", `#closeAttachModal` "Cancel", `.close` |
| Communication file (browse in Communications) | `#rmmAttachmentFileModal`, title "Add File". Name `#attachment-name`, radios `#file-type-attach` / `#file-type-link` (`[name="file-type"]`), path `#literature-file-path` | `#add-file` "Add", "Cancel", `.close` |
| Mail a communication | `#emailGenerationModal`, title set to "Communications" (template default "Risk Minimization Measures"). Form `#emailGenerationForm`: To `#sentTo` (select2), Subject `#subject`, Message `#emailContentMessage` | `#emailGenResetBtn` "Reset", "Cancel", `#sendMessage` "Send" -> "Email has been sent successfully" |
| Delete a reference | bootbox `.bootbox.modal`, title "Delete Reference" (or "Delete Attachment"), "Are you sure you want to delete this Reference?" | `.btn-danger` "Delete", `.btn-default` "Cancel" -> "Record Deleted Successfully." |
| Delete a communication | bootbox, title "Delete Communication", "Are you sure you want to delete this Communication?" | "Delete", "Cancel" -> "Record Deleted Successfully" |
| Workflow change not allowed | warning toast "The alert contains <case type> in <dispositions> disposition. Please update the disposition and then try again." | |
| No reviewer access | warning toast "You don't have access to perform this action" | |
| Mandatory fields missing | error toast "Please provide information for all the mandatory fields which are marked with an asterisk (*)" | |
| File too large | error toast titled "Failed" (max upload size message) | |
| Page messages (server) | `.alert-success`, `.alert-danger`, `.alert-warning` (flash divs) | `.close` |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/alertLevelReview/details.gsp
- grails-app/views/alertLevelReview/includes/_alert_level_review_comm.gsp
- grails-app/views/alertLevelReview/includes/_alert_level_review_history.gsp
- grails-app/views/validatedSignal/includes/_assessment.gsp (References part only; the assessment part is off here)
- grails-app/views/validatedSignal/includes/_activities.gsp
- grails-app/views/validatedSignal/includes/_extendedTextarea.gsp
- grails-app/views/validatedSignal/includes/_email_generation_modal.gsp
- grails-app/views/includes/modals/_addAttachmentFileModal.gsp
- grails-app/views/includes/modals/_rmmAttachmentFileModal.gsp
- grails-app/views/includes/layout/_flashErrorsDivs.gsp
- grails-app/assets/javascripts/app/pvs/alertLevelReview/alert_level_review.js
- grails-app/assets/javascripts/app/pvs/validated_signal/rmm_communication.js
- grails-app/assets/javascripts/app/pvs/activity/activities.js
- grails-app/assets/javascripts/i18n/en.json
- grails-app/i18n/messages.properties
- grails-app/controllers/com/rxlogix/AlertLevelReviewController.groovy (details, saveWorkflowState, checkUpdateAllowed, saveAssignedTo, updateAlertLevelStatusHistory, fetchAlertLevelHistory, productDistributionData, dispositionDistributionData, addReference, uploadAttachments, updateAttachment, updateReference, deleteAttachment)
