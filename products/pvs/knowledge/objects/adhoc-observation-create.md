# Adhoc Observation (create)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a (refreshed 2026-10-28; first built from the 7.6.0-M1 export) |
| Built | 2026-10-28, by Abhishek Singh |
| Checked live | yes, 76-siab-mt, 2026-10-28 (page opened, nothing saved; menu entry not confirmed) |
| URL | /signal/adHocAlert/create |
| How to reach it | Alerts > Adhoc Observation Configuration (menu label built from `app.label.configuration` + `app.label.adhoc.review`; needs ROLE_AD_HOC_CRUD) |

Almost everything on this form is driven by the adhoc configuration (cached alert criteria, alert details and
signal status lists). Each field shows only when it is enabled there, its label is the configured label, and a red
`*` (`.required-indicator`) shows when it is configured as mandatory. Field ids and names below are fixed; the
visible labels and which fields appear are not. Section headings also come from configuration
(`alertcriteria`, `alertdetails`, `signalstatus`).

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| The form | `#configurationForm` | | form | posts to `/signal/adHocAlert/save` |
| **Alert criteria section** | `.rxmain-container-header-label` (first) | from configuration (`alertcriteria`) | heading | |
| Product selection display | `#showProductSelection` | from configuration | dictionary field | shows chosen products. Shared widget with study and generic selection |
| Product search icon | `#searchProductLink` | (search icon) | link | opens `#productModal` (or the dictionary plugin modal, see notes) |
| Study selection display | `#showStudySelection` | from configuration | dictionary field | when study is enabled |
| Generic names display | `#showGenericSelection` | from configuration | dictionary field | opens `#genericModal` |
| Product group display | `#showProductGroupSelection` | | dictionary field | product group values go in hidden `#productGroupSelection` |
| Limit to suspect product | `#limitToSuspectProduct` | | checkbox | not rendered on 76-siab-mt (neither `#limitToSuspectProduct` nor `#limitTosuspectProduct`); look for it in the product dialog, or it may be turned off by configuration |
| Profile drop-down | `#activeProfileSelect` | | select | only when the user has more than one profile |
| Event selection display | `#showEventSelection` | from configuration | dictionary field | value kept in hidden `[name="eventSelection"]` |
| Event search icon | `#searchEvents` | (search icon, title "Select Event") | link | opens `#eventModal` |
| Formulations | `#formulations` | from configuration | select2, multiple | |
| Indication | `[name="indication"]` | from configuration | input | |
| Report Type | `#reportType` | from configuration | select2, multiple | |
| Device Related | `#deviceRelated` | from configuration | select2 | defaults to "No" |
| Topic | `#topic` | from configuration | input | required by the domain ("Topic Information is required") |
| Country of Incidence | `#countryOfIncidence` | from configuration | select2, multiple | |
| Number of ICSRs | `[name="numberOfICSRs"]` | from configuration | input | |
| Reference Type | `#refType` | from configuration | select2 | first option "--Select One--" |
| Matching alerts | `#matching-alert-btn` | from configuration | button | opens `#matched-alert-modal`. Uses product, event and topic |
| **Alert details section** | `#pvsAlertDetails` | from configuration (`alertdetails`) | panel | |
| Alert name | `#configurationForm input[name="name"]` | from configuration | input | placeholder "Input name", max length 200 |
| Priority | `#priority` | from configuration | select2 | "--Select One--" first |
| Assigned To | `#assignedTo` | from configuration | select2 | name `assignedToValue`, class `assignedToSelect` |
| Detected / Evaluation date | `#adhocDetectedDate` | from configuration | date input | picker wrapper `#detectedDatePicker`. Cannot be a future date |
| Detected By | `#detectedBy` | from configuration | select2 | |
| Aggregate report start date | `[name="aggReportStartDate"]` | from configuration | date input | picker `#aggStartDatePicker` |
| Aggregate report end date | `[name="aggReportEndDate"]` | from configuration | date input | picker `#aggEndDatePicker` |
| Initial Data Source | `#initialDataSource` | from configuration | select2 | can be disabled by alert attributes |
| Shared With | `#sharedWith` | from configuration | select2, multiple | class `sharedWithControl` |
| Population Specific | `#populationSpecific` | from configuration | select2 | |
| Evaluation Methods | `#evaluationMethods` | from configuration | select2, multiple | |
| Last decision date | `[name="lastDecisionDate"]` | from configuration | date input | picker `#lastDecisionDatePicker` |
| Action Taken | `#actionTaken` | from configuration | select2, multiple | |
| Issue Previously Tracked | `#issuePreviouslyTracked` | from configuration | checkbox | inside `#check-public` |
| Description | `textarea[name="description"]` | from configuration | textarea | |
| Notes | `textarea[name="notes"]` | from configuration | textarea | |
| **Signal status section** | heading containing configured `signalstatus` label | | heading | only when a signal status field is enabled |
| HA Signal Status | `#haSignalStatus` | from configuration | select2 | |
| HA Date Closed | `[name="haDateClosed"]` | from configuration | date input | picker `#haDateClosedDatePicker` |
| Signal status comment | `textarea[name="commentSignalStatus"]` | from configuration | textarea | |
| Save | `#saveBtn` | Save | submit button | on success goes to `/signal/adHocAlert/index` |
| Cancel | `#configurationForm a.pv-btn-grey` | Cancel | link | goes to `/signal/` (the dashboard), not to the list |

## Waits

- Screen loaded: `#saveBtn` is visible and the select2 containers are built (`#priority + .select2-container` present).
- After choosing products or events: the modal closes and `#showProductSelection` / `#showEventSelection` shows the value.
- After Matching alerts: `#matched-alert-modal` is shown and `#matched-alerts-table` has rows (button stops spinning).
- After Save, success: URL is `/signal/adHocAlert/index` and the grid loads (see [[adhoc-observation-review]]).
- After Save, failure: still on the form (URL `/signal/adHocAlert/save`) with `.alert-danger` at the top.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Product dictionary | `#productModal` (title "Product Dictionary") | `.clearProductValues` Clear, `.addProductValues` Add, `.addAllProducts`, `.close` |
| Event dictionary | `#eventModal` (title "Event Dictionary") | `.clearEventValues` Clear, `.addEventValues` Add, `.addAllEventValues`, `.addAllEvents`, `.close` |
| Generic names | `#genericModal` | |
| Matched alerts | `#matched-alert-modal` (title "Matched Alerts"), table `#matched-alerts-table` | `#matched-alerts-update-bt` "Issue Previously Tracked" (disabled until a row is picked), `#matched-alerts-cancel-bt` Cancel |
| Missing mandatory field | `.alert-danger`: "Please provide information for all the mandatory fields which are marked with an asterisk (*)" | close (×) |
| Future detected date | `.alert-danger`: "<date label> cannot be future date" | |
| Invalid date | `.alert-danger`: "<date label> is invalid Date, Please enter valid Date." | |
| Mixed product types | `.alert-danger`: "You can only select one type in the product selection browser." | |
| Domain validation (defaults; configured labels are substituted) | e.g. "Alert Name is required", "Priority is required", "Topic Information is required", "Detected By is required", "Initial DataSource is required", "Evaluation Date is required", "Product Selection/Generic Names/Study Selection/Product is required Group" | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|
| 76-siab-mt | none created | Save is `#saveBtn` (name `_action_Save`); Cancel goes to `/signal/` |

## Notes

- When the `pv.plugin.dictionary.enabled` setting is on, the product and event dialogs come from the pv-dictionary
  plugin (not in this source), so `#productModal` / `#eventModal` and their buttons may differ. Check live.
- The create page hides the "data sources" row of the product dictionary on load.

## Source files used (paths only, no code)

- grails-app/views/adHocAlert/create.gsp
- grails-app/views/adHocAlert/_form.gsp
- grails-app/views/adHocAlert/includes/_alertConfiguration.gsp
- grails-app/views/adHocAlert/includes/_alertCriteriaDynamic.gsp
- grails-app/views/adHocAlert/includes/_adhocAlertCriteriaDynamicDetails.gsp
- grails-app/views/adHocAlert/includes/_alertDetailsDynamic.gsp
- grails-app/views/adHocAlert/includes/_adhocAlertDynamicDetails.gsp
- grails-app/views/adHocAlert/includes/_ha_signal_statusDynamic.gsp
- grails-app/views/adHocAlert/includes/_adhocAlertHaSignalStatusDynamic.gsp
- grails-app/views/adHocAlert/includes/_matching_alerts.gsp
- grails-app/views/includes/widgets/_product_study_generic-selection.gsp
- grails-app/views/includes/modals/_event_selection_modal.gsp
- grails-app/views/includes/modals/_product_selection_modal.gsp
- grails-app/views/includes/layout/_flashErrorsDivs.gsp
- grails-app/views/includes/layout/_topNav.gsp
- grails-app/assets/javascripts/app/pvs/adhocEvaluation/adhoc.js
- grails-app/taglib/signal/PvSignalTagLib.groovy (initializeAssignToElement, initializeShareWithElement)
- grails-app/controllers/com/rxlogix/AdHocAlertController.groovy (create, save)
- grails-app/i18n/messages.properties
