# Create Signal

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit 3b7c034a3a |
| Built | 2026-10-29, by BQA bug tester (Claude) |
| Checked live | yes, 76-non-siab, 2026-10-29 (page opened, nothing entered or saved; 23 of 31 sampled ids found; not on this environment (configuration-dependent): `#activeProfileSelect`, `#selectedProfileId`, `#detectedBy`, `#topic`, `#aggStartDate`, `#aggEndDate`, `#haSignalStatus`, `#haDateClosed`) |
| URL | /signal/validatedSignal/create |
| How to reach it | Signal > Signal Summary > list menu (hamburger) > Create Signal, or the pinned plus icon (see [[signal-list]]). Needs ROLE_SIGNAL_MANAGEMENT_CONFIGURATION |

A full page, not a modal. Browser tab title "Create Signal" (`app.label.createsignal`). The main fields are the same
template as the Signal Information tab of [[signal-details]] (`_signalConfiguration.gsp`), so the ids match. Editing an
existing signal happens on that tab; there is no separate edit page in the views folder.

Which optional sections show depends on tenant settings: Other Signal Details (Detected By, Topic Information,
Aggregate Report dates, Share With) and Health Authority Signal Status. User-defined fields depend on the user's profile.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Error area | `#errorElement` | | container | client-side and server errors are added here as `.alert-danger.edit-alert-danger` with a list in `.error-message` |
| Form | `form[name="saveSignal"]` | | form | the script listens on `#saveSignal`, so Grails gives it that id |
| Section heading | first `.rxmain-container-header-label` | Signal Summary | text | |
| Profile | `#activeProfileSelect` | Profile | select | only when the user has more than one profile. Hidden value `#selectedProfileId` |
| Product Selection | `#showProductSelection` (display), search icon `a[data-target="#productModal"]` (title "Search product") | Product Selection * | dictionary picker | value in hidden `#productSelection` or `#productGroupSelection`. One of them is required. With the PV dictionary plugin the modal comes from the plugin |
| Event Selection | `#showEventSelection`, search icon `#searchEvents` (title "Select event") | Event Selection | dictionary picker | optional, but saving without it asks for confirmation |
| Signal Name | `#signalName` (`name="name"`) | Signal Name * | input | required; over 255 characters is refused |
| Linked Signal | `#linkedSignal` | Linked Signal | select2 (multi, searches as you type) | info icon `#linkedSignalInfo` shows when a value is chosen |
| Signal Source | `#initialDataSource` | Signal Source * | select2 (multi) | required |
| Detected Date | `#detectedDate` (picker `#detected-date-picker`) | Detected Date * | date input | required; placeholder "Detected Date" |
| Evaluation Method | `[name="evaluationMethod"]` | Evaluation Method | select2 (multi) | |
| Action Taken | `[name="actionTaken"]` | Action Taken | select2 (multi) | |
| Risk/Topic Category | `[name="signalTypeList"]` | Risk/Topic Category | select2 (multi) | |
| Signal Outcome | `#signalOutcome` | Signal Outcome | multi select | options filled at runtime; check live whether it is select2 |
| Reason for Evaluation | `[name="reasonForEvaluation"]` (expand `#resonForEvModal`) | Reason for Evaluation & Summary of Key Data | textarea | |
| Comments | `#genericComment` (expand `#genCommentModal`) | Additional Information/Comments | textarea | |
| Regulatory Authority | `#isRegulatoryAuthority` | Regulatory Authority | checkbox | when ticked `#regulatoryAuthorityName` (select2) becomes required |
| User-defined fields | `#UD_Dropdown<n>`, `#UD_Date<n>`, `#UD_Text<n>` (n = 1..12) | from configuration | select / date / text | only those enabled for the profile |
| Detected By | `#detectedBy` | Detected By | select | tenant setting `validatedSignal.show.detected.by` |
| Topic Information | `#topic` | Topic Information | input | `validatedSignal.show.topic.information` |
| Aggregate Report Start / End Date | `#aggStartDate`, `#aggEndDate` | Aggregate Report Start Date / Aggregate Report End Date | date inputs | `validatedSignal.aggregateDate.enabled` |
| Share With | built by `g:initializeShareWithElement` | Share With | select2 | `validatedSignal.shareWith.enabled`; then required |
| HA Signal Status | `#haSignalStatus` | Signal Status | select2 | section "Health Authority Signal Status", setting `validatedSignal.show.health.authority` |
| HA Date Closed | `#haDateClosed` | Date Closed | date input | same section |
| HA comments | `[name="commentSignalStatus"]` | Comments on Signal Status | textarea | same section |
| Cancel | `#cancelSignalBtn` | Cancel | button | goes back to /signal/validatedSignal/index |
| Save | `#saveSignalBtn` | Save | submit button | Save and Cancel are disabled while the save runs |

## Waits

- Screen loaded: `#saveSignalBtn` is visible and `#initialDataSource` has its select2 container next to it.
- After Save with all data valid: the browser goes to /signal/validatedSignal/index (the new signal is in the grid).
- After Save with missing or wrong data: `#errorElement .alert-danger` appears and you stay on the page.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Mandatory field missing (client check: name, detected date, signal source, product, and regulatory authority name when ticked) | `#errorElement .error-message` "Please provide information for all the mandatory fields which are marked with an asterisk (*)" | `.errorButton` |
| Name too long | `#errorElement .error-message` "Signal name should be less than 255 characters" | `.errorButton` |
| No event chosen | bootbox `.bootbox.modal`, title "Warning", "Do you want to proceed and save the signal without selecting an event?" | `.bootbox .btn-primary` "Ok", `.bootbox .btn-default` "Cancel" |
| Server refused | `#errorElement .error-message`, e.g. "Detected Date cannot be future date", "Detected Date for a Signal cannot be earlier than 01-Jan-1900.", "Signal Share with field cannot be empty", "Signal name should be less than 255 characters", or a not-allowed-character message | `.errorButton` |
| Extended text | `#textarea-ext1` / `#textarea-ext2` | `.updateTextarea`, "Cancel" |
| Page messages | `/includes/layout/flashErrorsDivs` | `.close` |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/validatedSignal/create.gsp
- grails-app/views/validatedSignal/_signalConfiguration.gsp
- grails-app/views/validatedSignal/_signalDetails.gsp
- grails-app/views/validatedSignal/_signalDynamicFields.gsp
- grails-app/views/validatedSignal/includes/_ha_signal_status_create.gsp
- grails-app/views/validatedSignal/includes/_extendedTextarea.gsp
- grails-app/assets/javascripts/app/pvs/validated_signal/validated_signal_create.js
- grails-app/assets/javascripts/app/pvs/validated_signal/linked_signals.js
- grails-app/controllers/com/rxlogix/ValidatedSignalController.groovy (create, save)
- grails-app/i18n/messages.properties
