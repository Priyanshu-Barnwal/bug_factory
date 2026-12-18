# Business Configuration — Create / Edit Rule (sub-rule with thresholds)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit e08f65d590; refreshed 2026-11-13 against 89793db687 (read-only View Rule, PVS-106528; no selector removed) |
| Built | 2026-10-31, by BQA bug tester (Claude) |
| Checked live | partly: yes, 76-siab-mt (BQA_Common), 2026-11-13: View Rule page only (sub-rule 1385969). Create/Edit not re-checked |
| URL | Create: /signal/businessConfiguration/createRule/<business rule id>. Edit: /signal/businessConfiguration/editRule/<rule id>. View (read-only): /signal/businessConfiguration/viewRule/<rule id> |
| How to reach it | Gear (settings) icon > Business Configuration > Business Rule > expand a business rule (`td.details-control`) > "Add Rule" (create) or the sub-rule's Edit action (edit). See `business-configuration.md`. Needs ROLE_CONFIGURATION_CRUD |

**View Rule (PVS-106528):** the sub-rule's View action renders the edit page read-only: browser title "View Rule",
heading "View Business Rule", form `businessConfigurationForm` with class `config-readonly` (`config-readonly-active` once
`configReadOnly.js` has locked it: inputs readonly, selects/select2/checkboxes/buttons disabled), the page's JS `editable`
flag is false, and the Update button `#saveBusinessConfigButton` is **not rendered**; Cancel stays. Wait for
`form.config-readonly-active` before reading values. **Live 13-Nov-2026 (76-siab-mt):** only the condition's Category
select was disabled; Attribute (`select.expressionAttribute`), Operator (`select.expressionOp`) and Threshold
(`select.expressionThreshold-combo`, select2) stayed enabled and `#addExpression` was present, so the condition can be
changed on screen although it cannot be saved (raised as PVS-107199, 13-Nov-2026).

Browser title: "Create Rule" / "Edit Rule". Heading `.rxmain-container-header-label`: "Rule Information" on
create, "Business Rule" on edit. The create form posts to /signal/businessConfiguration/saveRule, the edit form
to /signal/businessConfiguration/updateRule/<rule id>; both forms are named `businessConfigurationForm`.

**Repeated ids:** each condition row is a copy of a hidden template (`#row-code-container #toAddContainer`), and
the copies keep the template's ids (`#category`, `#attribute`, `#operator`, `#threshold`, `#threshold-combo`,
`#isProductSpecific`, `#splitSignalToPt` …). Never use those ids alone. Scope to a condition with
`#builderAll .expression:nth-of-type(n)` (or the nth `.expression`) and use the classes below.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Error box | `#alertMessage` | | alert (`.alert-danger`) | hidden until a client check fails; holds the messages listed below |
| Data source | `label[for="ruleName"]` in the first column | Data Source:<name> | text | read-only; the business rule's data source |
| Rule Name | `#ruleName` | Rule Name * | input | `name="ruleName"`, maxlength 255 |
| Business Rule Group | `#businessRuleGroups` | Business Rule Group * | select2 (multiple, tags) | global rules only; wrapper `.business-rule-groups`. Placeholder "Select Business Rule Group". New groups can be typed (more than 255 characters is refused). Default on create: "Standard Rule". Hidden when Alert Type is Individual Case Alert |
| Break After Rule | `#isBreakAfterRule` | Break After Rule | checkbox | |
| Alert Type container | `#case-alert-type-container` | Alert Type | radio group | hidden on the edit page |
| Individual Case Alert | `#singleCaseAlertRadionButton` | Individual Case Alert | radio | `name="isSingleCaseAlert"` value true. Safety DB (pva) data source only |
| Aggregate Alert | `#aggregateAlertRadionButton` | Aggregate Alert (EVDAS Alert for the EVDAS data source) | radio | value false; default. Changing the type empties the rule builder |
| Add condition | `#addExpression` | (+ icon, no text) | button (`span.glyphicon-plus`) | adds a condition row to the selected group (`.group.selectedGroup`), or to the first group |
| Rules area | `#row-container` > `#builderAll` | Rules * | container | |
| Group | `#builderAll .group` | | container | click a group to select it (class `selectedGroup`); the next added condition goes into it. Only one top-level group is allowed |
| Remove group | `#builderAll .group > button.removeGroup` | x | button | removes the group and its conditions |
| Sub-group drop zone | `#builderAll .subgroup` | | drop zone | hidden; shows while a condition is dragged. Dropping a condition on it makes a new sub-group. There is no "Add group" button |
| Condition row | `#builderAll .expression` | | container (draggable) | holds one `.business-configuration-row` |
| Remove condition | `#builderAll .expression > button.removeExpression` | x | button | |
| AND / OR between conditions | `#builderAll select.keywordExpression` | and / or | select | changing one keyword in a list of 3+ conditions splits the list into sub-groups |
| AND / OR between groups | `#builderAll select.keywordGroup` | and / or | select | |
| Category | `.expression .expressionCategory` | Select Category | select (plain) | Aggregate: Algorithm, Counts, Last Review Disposition, Last Review Duration, Last Signal Review Disposition. Individual Case: Query Criteria, Last Review Disposition, Last Review Duration |
| Attribute | `.expression .expressionAttribute` | Select Attribute | select2 (after a category is chosen) | `name="algorithm"`. Options come from /signal/businessConfiguration/fetchSelectBoxValues/<business rule id>, sorted by label. Disabled for Last Review Duration. For Algorithm on Safety DB with IC enabled it lists IC, IC025, IC975 and the IC subgroup fields (IC_…, IC025_…, IC975_…) — only the ones with a label in field management **(new in e08f65d590)** |
| Product Specific | `.expression .isProductSpecific input[name="isProductSpecific"]` | Product Specific | checkbox | shown only for the IME, DME, Special Monitoring and Stop List attributes |
| Percent value | `.expression .percentValue` | (bars icon) | icon | grey and inactive until a numeric attribute and a comparison operator are chosen; then opens `#percentModal`. The value shows as its `title` ("<n>%") |
| Operator | `.expression .expressionOp` | Select Operator | select (plain) | also `name="algorithm"`. Options are shown by attribute type: numeric (Equal To, Not Equal To, Greater Than Equal To, Greater Than, Less Than Equal To, Less Than, Is Empty, Is Not Empty), text (Equal To, Is Empty, Is Not Empty, Contains, Does Not Contain, Does Not Start With, Ends With, Does Not End With), boolean (fixed to Equal To and disabled). Changing the attribute clears it |
| Threshold (list / tag) | `.expression .expressionThreshold-combo` (container `.threshold-combo`) | Select Threshold | select2 (tags) | used for Algorithm and Counts. Pick a listed value or type a new one in the open dropdown's `.select2-search__field` and press Enter. Allowed typed formats: see Notes. Multiple for Previous Category / All Category. Disabled for Is Empty / Is Not Empty |
| Threshold (text) | `.expression .expressionThreshold` (container `.threshold`) | placeholder "threshold" | input | used for Last Review Duration; no format check in the page. Disabled for Is Empty / Is Not Empty and for categories with no threshold |
| Signal review options | `.expression .checkBoxDiv` | | checkboxes | Last Signal Review Disposition only: `input[name="splitSignalToPt"]` "Split Signals to PT Level", `input[name="assClosedSignal"]` "Associate PEC’s to Closed Signals", `input[name="assMultSignal"]` "Associate Multiple Signals to PEC’s" |
| Disposition | `#dispositionAction` | Disposition | select2 | `name="disposition"`, first option "-Select-". Reloads the Justification list |
| Justification | `#justificationAction` | Justification | select2 | `name="justification"`, "-Select-". Options from /signal/justification/fetchJustificationsForDispositionForBR/<disposition id>. Choosing one fills Auto Text for routing |
| Categories | `#tags-business` | Categories | display | |
| Edit categories | `#tags-business a.editAlertTags` | (pencil, tooltip "Add/Edit Categories") | link | opens `#commonTagModal` |
| Signal | `#signal` | Signal | select2 (AJAX) | inside `#attach-signal-container`, shown only when the disposition is a validation-confirmed one. Placeholder "Select Signal". Search from /signal/validatedSignal/fetchSignalNotInAlertObj |
| Auto Text for routing | `#justificationText` | Auto Text for routing | textarea | `name="justificationText"` |
| Format | `#rule-format-container input.formatModal` | Edit Format | button | opens `#modalFormat`. Hidden for Individual Case Alert rules |
| Format preview | `#showFontColor #inputFontColor`, `#showCellColor #inputCellColor` | Font Color / Cell Color | color (disabled) | shown after a format is saved |
| Create / Update | `#saveBusinessConfigButton` | Create (create page) / Update (edit page) | submit button | disabled on click; enabled again if a check fails. Not rendered on View Rule |
| Cancel | `a[name="cancelButton"]` | Cancel | link | back to /signal/businessConfiguration/index |
| Hidden fields | `#queryJSON` (`name="JSONQuery"`), `#rule-id`, `#businessConfigurationId`, `textarea[name="allTags"]`, `#formatInfo` | | hidden | rule JSON, rule id, business rule id, categories JSON, format JSON |

## Waits

- Screen loaded: `#addExpression` and `#builderAll .group` are present (on edit, the saved conditions are drawn as `#builderAll .expression`). The attribute data is fetched synchronously before that.
- After choosing a Category: the row's Attribute becomes enabled (and a select2) and the threshold switches between the text box and the list.
- After choosing an Operator: the threshold list is rebuilt and becomes a select2 with placeholder "Select Threshold".
- After choosing a Disposition: the Justification list is refilled (synchronous).
- After Create / Update: redirect to the list with "Rule Information Created" / "Rule Information Updated"; on a client error `#alertMessage` becomes visible.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Percent value | `#percentModal`, title `#percentValueLabel` "Percentage Value", input `#percentValue` "Enter the Value" (number, max 3 digits, digits only) | `.savePercentValue` "Ok", `[data-dismiss="modal"]` "Cancel", `.close` |
| Format | `#modalFormat`, title "Formatting Options". Bold `#bold`, Italic `#italic`, Underline `#underline`, Font Color `#fontColor` (colour picker), Target Columns `#textTargetCol` (select2 multiple), Cell Color `#cellColor`, Target Columns `#cellTargetCol` (select2 multiple). Errors in `#modal-alert-container` | `#saveFormat` "Save", `#clearFormat` "Clear", `.close` |
| Format without target columns | "Please select target columns for formatting." | |
| Categories | `#commonTagModal`, title "Categories". Table `#categoryModalTable` (Category, Sub-Category(ies), Alert Specific, Private, Action), add row `#add-row` | `#addTags` "Save", `.closeGenericValues` "Close" |
| No rule name | "Rule name is required" | |
| No rule group (global) | "Business Rule Group is required" | |
| Group name too long | "Business Rule Group name should be less than 255 characters" | |
| No condition | "Please select at least one rule." | |
| A condition field left empty | "Invalid Rule" | |
| More than one top-level group | "Only one master block is allowed in the Business Rules configuration. Please re-arrange your setup so that all business rules are placed inside a single master block, which can then contain multiple sub-blocks." | |
| No action | "Fill in at least one action" (no disposition, no format and no categories) | |
| Disposition without auto text | "Required fields disposition and Justification" (checks Auto Text for routing, not the Justification list) | |
| Validation-confirmed disposition, no signal | "Please select signal" | |
| Signal name with < > ! \| / \ # | "Special characters <chars> are Not Allowed in Signal Name" | |
| Server: duplicate name | "Another rule exists with same name. Please select different name" / "Duplicate configuration exists. Please disable or delete the existing configuration to proceed." | |
| Server: group | "Business Rule Group is required" / "Business Rule Group can not be more than 255 characters" | |

## Notes

Threshold formats typed into the threshold tag field (`.expressionThreshold-combo`), checked when Enter is
pressed after an Operator is chosen (a value that does not match is not added):

| Category / attribute | Accepted typed value |
|---|---|
| Counts (any attribute) | whole numbers only: 0, 5, 12 (no minus, no decimals) |
| Algorithm, IC attributes `ic`, `ic025`, `ic975` or names starting `IC_`, `IC025_`, `IC975_` | negative and decimal numbers: -1, -0.5, 0, 2.25 **(new in e08f65d590)**. Not accepted: "+1", ".5", "1.", "1e2" |
| Algorithm, other numeric attributes (EBGM, EB05, PRR, ROR …) | non-negative whole or decimal numbers: 0, 2, 2.5. A minus sign is refused |
| Algorithm text attributes (listedness, DME/IME, Special Monitoring, Stop List, New Event, trend, frequency, Positive Rechallenge, EVDAS text fields) | any text |
| Previous Category / All Category | multiple values; typing new ones only when non-configured categories are enabled |

- For IC attributes the threshold list offers the IC scores themselves (current and "Previous Period …"), and the IC subgroup fields for the current period only — the 'icType' path **(new in e08f65d590)**. Before this commit the IC attributes did not appear in the rule builder at all.
- The IC rules show only when the data source is Safety DB (pva) and IC is enabled for it. The IC scores are also added as Format target columns **(new in e08f65d590)**.
- Server side, an IC condition with no IC value matches only "Is Empty" **(new in e08f65d590)**.
- Right after the Attribute changes, the threshold list accepts any typed value until an Operator is chosen again (the attribute change clears the operator, and Create checks the operator is filled).
- On the edit page, saved thresholds are added to the list as selected options, so a saved value is shown even if it is not in the list.
- select2 controls: Attribute, Threshold list, Business Rule Group, Disposition, Justification, Signal, the two Format target-column lists, Category / Sub-Category in the Categories dialog. Plain selects: Category, Operator, and/or keywords.
- **Destructive:** Create/Update saves a live business rule that runs on the next alert execution. Delete and Enable/Disable of sub-rules are on the list (see `business-configuration.md`). Use a test business rule.

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/businessConfiguration/createRule.gsp
- grails-app/views/businessConfiguration/editRule.gsp
- grails-app/views/businessConfiguration/_ruleFormContent.gsp
- grails-app/views/businessConfiguration/_newDesignTemplate.gsp
- grails-app/views/includes/modals/_format_business_config.gsp
- grails-app/views/includes/modals/_percent_value_modal.gsp
- grails-app/views/includes/modals/_common_tag_modal.gsp
- grails-app/assets/javascripts/app/pvs/businessConfiguration/businessConfiguration.js
- grails-app/assets/javascripts/app/pvs/config/configReadOnly.js
- grails-app/assets/javascripts/app/pvs/query/businessConfigQueryBuilder.js
- grails-app/assets/javascripts/app/pvs/common/rx_alert_utils.js (get_tags_element)
- grails-app/controllers/com/rxlogix/BusinessConfigurationController.groovy (createRule, editRule, viewRule, saveRule, updateRule, fetchSelectBoxValues)
- grails-app/services/com/rxlogix/BusinessConfigurationService.groovy (getSelectBoxValues, icRuleFields, icFormatOptions, icRuleResult)
- grails-app/services/com/rxlogix/cache/CacheService.groovy (icSubGroupFields)
- grails-app/services/com/rxlogix/UtilService.groovy (isIcEnabled)
- src/main/groovy/com/rxlogix/Constants.groovy (Operators, BusinessConfigAttributes)
- grails-app/i18n/messages.properties
