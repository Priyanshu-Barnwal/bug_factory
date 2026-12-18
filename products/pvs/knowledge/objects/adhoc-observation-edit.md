# Adhoc Observation (edit)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a (refreshed 2026-10-28; first built from the 7.6.0-M1 export) |
| Built | 2026-10-28, by Abhishek Singh |
| Checked live | yes, 76-siab-mt, 2026-10-28 (observation 1112458 opened, nothing saved) |
| URL | /signal/adHocAlert/edit/<id> (also /signal/adHocAlert/edit?id=<id>) |
| How to reach it | Alerts > Adhoc Observation > click the observation name (opens /adHocAlert/alertDetail?id=<id>) > **Edit** button. Needs ROLE_AD_HOC_CRUD |

Page title: "PV Signal - Edit <observation name>". Heading: "Edit Alert". The container title is "Edit <observation name>".

This screen uses the same form as Create (`adHocAlert/_form.gsp`). Which fields appear, their labels, their order
and whether they are mandatory (`*`) all come from the adhoc field configuration. Fields are found by `name`,
and labels can differ per tenant. Differences from Create are listed after the table.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Form | `#configurationForm` | | form | posts to `/signal/adHocAlert/update` |
| Update | `#configurationForm input[name="_action_Update"]` | Update | button | name confirmed live. accesskey u. **Edit only**: Create has Save buttons instead |
| Cancel | `#configurationForm a.pv-btn-grey[href*="/adHocAlert/alertDetail"]` | Cancel | link | goes back to the observation's detail page. **Edit only** |
| Alert id (hidden) | `#alertId`, `#id` | | hidden | carries the observation id. `input[name="editable"]`=true (the id `editable` is on two hidden inputs, so use the name), `#schedulerFrom`=editPage. **Edit only** |
| Criteria section heading | `.rxmain-container-header-label` (first) | from `sectionLabelMap['alertcriteria']` | text | |
| Product selection | `#showProductSelection` | Product | dictionary display | opens the product dictionary through `#searchProductLink` |
| Product search icon | `#searchProductLink` | (search icon) | link | opens the product selection modal (or the pv-dictionary modal when that plugin is on) |
| Study selection | `#showStudySelection` | Study | dictionary display | only when study is enabled |
| Generic name | `#showGenericSelection` | Generic | dictionary display | |
| Limit to suspect product | `#limitToSuspectProduct` | Limit to Suspect Product | checkbox | not rendered on 76-siab-mt (neither id present); may be turned off by configuration |
| Profile | `#activeProfileSelect` | Profile | select | only for users with more than one profile. Saved value in `#selectedProfileId` |
| Event selection | `#showEventSelection` | Event | dictionary display | hidden field `[name=eventSelection]` |
| Event search icon | `#searchEvents` | (search icon, title "Select Event") | link | opens `#eventModal` |
| Formulations | `#formulations` | Formulations | select (multi) | |
| Indication | `[name=indication]` | Indication | input | |
| Report type | `#reportType` | Report Type | select | |
| Device related | `#deviceRelated` | Device Related | select | |
| Topic | `#topic` | Topic | input | |
| Country of incidence | `#countryOfIncidence` | Country of Incidence | select (multi) | |
| Number of ICSRs | `[name=numberOfICSRs]` | Number of ICSRs | input | |
| Reference type | `#refType` | Reference Type | select | |
| Matching alerts | `#matching-alert-btn` | from configuration | button | lists matching alerts (`includes/_matching_alerts.gsp`) |
| Details section | `#pvsAlertDetails` | from `sectionLabelMap['alertdetails']` | panel | |
| Name | `#configurationForm input[name=name]` | Name / Alert Name (from configuration) | input | maxlength 200. The field has no id |
| Priority | `#priority` | Priority | select | **Edit difference**: disabled when the observation has products and the user is not a safety lead for it. The value is then sent through a hidden `[name=priority]` |
| Assigned to | `#assignedTo` | Assigned To | select2 | built by the `initializeAssignToElement` tag |
| Detected date | `#adhocDetectedDate` | Detected Date | date input | picker `#detectedDatePicker`. Must not be a future date |
| Detected by | `#detectedBy` | Detected By | select | |
| Agg report start / end | `[name=aggReportStartDate]`, `[name=aggReportEndDate]` | Aggregate Report Start/End Date | date input | pickers `#aggStartDatePicker`, `#aggEndDatePicker` |
| Initial data source | `#initialDataSource` | Initial Data Source | select | may be disabled by attribute settings (`disabledValues.initialDataSource`) |
| Shared with | `#sharedWith` | Share With | select2 (multi) | built by the `initializeShareWithElement` tag |
| Population specific | `#populationSpecific` | Population Specific | select | |
| Evaluation methods | `[name=evaluationMethods]` | Evaluation Methods | select (multi) | |
| Last decision date | `[name=lastDecisionDate]` | Last Decision Date | date input | picker `#lastDecisionDatePicker` |
| Action taken | `[name=actionTaken]` | Action Taken | select (multi) | |
| Issue previously tracked | `#issuePreviouslyTracked` | Issue Previously Tracked | checkbox | inside `#check-public` |
| Description | `textarea[name=description]` | Description | textarea | not the attachment dialog's `#attachmentDescription` |
| Notes | `textarea[name=notes]` | Notes | textarea | |
| HA signal status | `#haSignalStatus` | HA Signal Status | select | only when the signal-status section is enabled |
| HA date closed | `[name=haDateClosed]` | HA Date Closed | date input | picker `#haDateClosedDatePicker` |
| Signal status comment | `textarea[name=commentSignalStatus]` | Comment | textarea | |
| Attachments panel | `#attachment-table` | Attachments | table | **Edit only**. Columns: Link, Description, Timestamp, Modified By, Action |
| Add File | `a[href="#myModal"]` | Add File | button | **Edit only**. Opens `#myModal` |
| Delete attachment | `#deleteAttachment` | (delete icon) | link | **Edit only**. One per row, so the id repeats when there are several attachments |

### What differs from Create

- The button bar has **Update** and **Cancel** (back to the detail page). There are no Save buttons.
- **Attachments** panel with Add File and the upload dialog appear only on Edit.
- **Priority** can be read-only (disabled) on Edit for users who are not the safety lead of the observation's products.
- Hidden `#alertId`, `#id`, `#editable` and `#schedulerFrom`=editPage are present.
- **No Delete on this screen.** The PVS-104882 soft delete is on the detail page (`/adHocAlert/alertDetail`): a
  red **Delete** button (admins only) opens `#softDeleteAdhocModal`, titled from message `adhoc.observation.remove.title`.

## Waits

- Screen loaded: the heading "Edit Alert" and `#configurationForm` are visible, and `#showProductSelection` shows the saved product. Product and event are filled in by script after the page loads.
- After Update (success): the browser goes to `/signal/adHocAlert/index`. The source sets no success message for this, so wait for the review grid `#alertsDetailsTable`.
- After Update (validation error): the edit page renders again with a red message at the top (see below).
- After uploading an attachment: the page goes to the observation's detail page, with the message "Attachment added successfully.".

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Mandatory field empty | "Please provide information for all the mandatory fields which are marked with an asterisk (*)" | |
| Future evaluation date | "Evaluation Date cannot be future date" | |
| More than one product type picked | "You can only select one type in the product selection browser." | |
| Add attachment | `#myModal` (form `#attachmentForm`: file `[name=attachments]`, description `#attachmentDescription`) | upload `#disableBtn` |
| Product / event / study pickers | product selection modal, `#eventModal`, study selection modal, `#genericModal`; pv-dictionary modals when that plugin is on | |
| Copy/paste values | copy-paste modal (`/configuration/_copyPasteModal.gsp`) | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|
| 76-siab-mt | observation id 1112458 | `/signal/adHocAlert/edit/1112458`; Cancel goes back to `/signal/adHocAlert/alertDetail/1112458` |

## Source files used (paths only, no code)

- grails-app/views/adHocAlert/edit.gsp
- grails-app/views/adHocAlert/_form.gsp
- grails-app/views/adHocAlert/includes/_alertConfiguration.gsp
- grails-app/views/adHocAlert/includes/_alertCriteriaDynamic.gsp
- grails-app/views/adHocAlert/includes/_adhocAlertCriteriaDynamicDetails.gsp
- grails-app/views/adHocAlert/includes/_alertDetailsDynamic.gsp
- grails-app/views/adHocAlert/includes/_adhocAlertDynamicDetails.gsp
- grails-app/views/adHocAlert/includes/_ha_signal_statusDynamic.gsp
- grails-app/views/adHocAlert/includes/_adhocAlertHaSignalStatusDynamic.gsp
- grails-app/views/adHocAlert/alert_detail.gsp (Edit and Delete buttons, soft-delete modal)
- grails-app/views/includes/widgets/_product_study_generic-selection.gsp
- grails-app/views/includes/widgets/_attachment_panel.gsp
- grails-app/views/includes/modals/_attachments_modal_dialog.gsp
- grails-app/taglib/signal/PvSignalTagLib.groovy (initializeAssignToElement, initializeShareWithElement)
- grails-app/controllers/com/rxlogix/AdHocAlertController.groovy (edit, update, upload, deleteAttachment)
- grails-app/assets/javascripts/app/pvs/adhocEvaluation/adhoc.js (loaded by the page; not read in detail)
- grails-app/i18n/messages.properties
