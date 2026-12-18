# Adhoc Observation (detail)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a (refreshed 2026-10-28; first built from the 7.6.0-M1 export) |
| Built | 2026-10-28, by Abhishek Singh |
| Checked live | yes, 76-siab-mt, 2026-10-28 (observation 1112458, admin login; nothing changed) |
| URL | /signal/adHocAlert/alertDetail?id=<observation id> |
| How to reach it | Alerts > Adhoc Observation > click the observation name in the grid (see [[adhoc-observation-review]]) |

The page title is "Alert Details". Section titles come from the adhoc section label configuration
(`sectionLabelMap`: `alertdetails`, `workflow`) and can differ per tenant. The Document Management section shows only
when it is enabled in the adhoc configuration.

This screen has **no disposition or priority controls**. Workflow values (disposition, priority, assigned to and so on)
are shown read-only in the Workflow table. To change them, use the review grid or Edit.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Page container | `#adhoc-detail` | | container | |
| Back to the list | `#adhoc-detail a[href="/signal/adHocAlert/index"]` | Back | button (link) | always shown: the template's condition is a fixed string, so it is always true |
| Alert details section | first `.rxmain-container` under `#adhoc-detail` | from configuration (`alertdetails`) | read-only properties | label row `.prop-label`, value cells `.prop-value` |
| Workflow section | `.rxmain-container` containing `table.dataTable` (no id) | from configuration (`workflow`) | read-only table | header cells `th.sorting_disabled` |
| New Document | `a.document-create` | New Document | button | only when Document Management is enabled. Opens `#documentModal`. **The id `show-doc-list-bt` is on three buttons** (New Document, Filter Documents `a.filterDocuments`, Reset Filter `a.resetFilter`), so use the classes |
| Document table | `#alert-document-table` | | table | columns include Chronicle Id, Document Type, Document Link, Product Name, Status, Author, Comments |
| Document saved / error | `#successMessage` / `#errorMessage` | "Success! Document updated!" / "Error! …" | message | |
| Action Management section | `.panel-title` with text "Action Management" | Action Management | section | |
| New Action | `button.action-create` | New Action | button | added by the actions script to the `#action-table` toolbar. Opens `#createActionModal` |
| Action table | `#action-table` | | DataTable | columns: Action Id, Type, Action, Details, Due Date, Assigned To, Status, Completion Date. Wrapper `#action-table_wrapper` |
| Edit an action | `#action-table a.edit-action-link[data-id="<action id>"]` | (action id) | link | opens `#action-edit-modal` |
| Export actions | Action Management header `.exportPanel` | (export icon) | dropdown | links go to `/action/exportActionsReport?outputFormat=DOCX` (or `XLSX`, `PDF`). Its menu id `exportTypes` also appears in Activity Log |
| Add attachment | `a.btn[href="#myModal"]` | Add File | button | opens `#myModal` |
| Attachment table | `#attachment-table` | | table | columns: Link, Description, Timestamp, Modified By, Action |
| Delete attachment | `#deleteAttachment a[href]` | (delete link in the Action column) | link | `#deleteAttachment` is repeated on every row, so pick by row |
| Activity Log section | `.panel-title` with text "Activity Log" | Activity Log | section | |
| Activity table | `#activity_list` | | DataTable | columns: Activity Type, Description, Performed By, Timestamp |
| Export activities | Activity Log header `.exportPanel` | (export icon) | dropdown | links go to `/activity/exportActivitiesReport?outputFormat=DOCX` (or `XLSX`, `PDF`) |
| Copy | `a.btn[href*="/adHocAlert/copy/"]` | Copy | button (link) | opens the create screen filled from this observation |
| Edit | `a.btn-primary[href*="/adHocAlert/edit/"]` | Edit | button (link) | opens the edit screen |
| Delete (soft delete) | `button.btn-danger[data-target="#softDeleteAdhocModal"]` | Delete | button | admins only (ROLE_ADMIN), PVS-104882 |

## Waits

- Screen loaded: `#activity_list tbody tr` and `#action-table tbody tr` are present (either data rows or the "no data" row).
- After Upload in the attachments dialog: the page reloads and the file shows in `#attachment-table`.
- After Create in Create Action: `#createActionModal` closes and `#action-table` reloads with the new row.
- After Update in Edit Action: `#action-edit-modal` closes and `#action-table` reloads.
- After Remove in the delete dialog: you are redirected to `/signal/adHocAlert/index`, which shows a success message `.alert-success` reading "Adhoc Observation <name> deleted".

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Add File | `#myModal`, title "Attachments". Form `#attachmentForm`, file input `.attachment-file` (`name="attachments"`, multiple), description `#attachmentDescription` | `#disableBtn` "Upload" (disabled until a file is chosen), "Cancel" (`[data-dismiss="modal"]`), `.close` (×) |
| New Action | `#createActionModal`, title `#createActionLabel` "Create Action". Fields include `[name="type.id"]`, `#dueDate`, `#completedDate`, `[name="actionStatus"]`, `[name="details"]`, `#comments` | `#create-action-btn` "Create", "Close" |
| Edit action | `#action-edit-modal`, title "Edit Action", form container `#action-editor-container` | `#update-bt` "Update", `#cancel-bt` "Cancel" |
| New Document | `#documentModal` | not mapped in detail |
| Delete (admin) | `#softDeleteAdhocModal`, title `#softDeleteAdhocModalLabel` "Remove <name>", body "Are you sure you want to remove the <name>?" | "Cancel" (`[data-dismiss="modal"]`), `#softDeleteAdhocModal button[type="submit"]` "Remove", `.close` (×) |
| Comments (loaded on the page) | `#commentsModal`, `#commentNotes` | `.addAdhocComment` "Add", "Close". The detail page has no visible control that opens it |
| Page messages | `.alert-success`, `.alert-danger`, `.alert-warning` under `#adhoc-detail` | `.close` |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|
| 76-siab-mt | observation id 1112458 | `/signal/adHocAlert/alertDetail?id=1112458`. Copy, Edit and Delete all showed for the admin login |

## Source files used (paths only, no code)

- grails-app/views/adHocAlert/alert_detail.gsp
- grails-app/views/includes/widgets/_properties_panel.gsp
- grails-app/views/includes/widgets/_status_panel.gsp
- grails-app/views/includes/widgets/_documentManagement.gsp
- grails-app/views/includes/widgets/_action_management_panel.gsp
- grails-app/views/includes/widgets/_action_list_panel.gsp
- grails-app/views/includes/widgets/_attachment_panel.gsp
- grails-app/views/includes/modals/_attachments_modal_dialog.gsp
- grails-app/views/includes/modals/_actionCreateModal.gsp
- grails-app/views/includes/modals/_action_edit_modal.gsp
- grails-app/views/includes/modals/_addCommentNotesModal.gsp
- grails-app/views/includes/layout/_flashErrorsDivs.gsp
- grails-app/views/action/_form.gsp
- grails-app/assets/javascripts/app/pvs/alerts_review/ad_hoc_alert_details_details.js
- grails-app/assets/javascripts/app/pvs/actions/actions.js
- grails-app/taglib/com/reports/RxContainerTagLib.groovy
- grails-app/controllers/com/rxlogix/AdHocAlertController.groovy (alertDetail, softDelete)
- grails-app/i18n/messages.properties
