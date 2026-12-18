# Business Configuration (Business Rule list and Business Rule form)

| | |
|---|---|
| Source | pvsignal Git checkout, branch release_7.6, commit e08f65d590; refreshed 2026-11-13 against 89793db687 (read-only View mode, PVS-106528; no selector removed) |
| Built | 2026-10-31, by BQA bug tester (Claude) |
| Checked live | partly: yes, 76-siab-mt (BQA_Common), 2026-11-13: list action menus and the View page. Form create/edit and dialogs not re-checked |
| URL | /signal/businessConfiguration/index (list). Form: /signal/businessConfiguration/create?isGlobalRule=false (product rule) or ?isGlobalRule=true (global rule); edit: /signal/businessConfiguration/edit/<id>?isGlobalRule=<true/false>; read-only view: /signal/businessConfiguration/view/<id>?isGlobalRule=<true/false> |
| How to reach it | Gear (settings) icon in the top bar (`a.dropdown-toggle[accesskey="t"]`, icon `i.md.md-settings`) > header "Business Configuration" > "Business Rule" (`#menuBusinessConfig a`, href /signal/businessConfiguration/index). The list needs ROLE_CONFIGURATION_VIEW; create, edit, copy, enable/disable and delete need ROLE_CONFIGURATION_CRUD |

The sub-rules (threshold rules) of a business rule are listed in this grid's expandable child rows. Their
create and edit pages are in `business-configuration-rule.md`.

The edit action renders the same page as create (view `create`), so create and edit share the selectors below.
The older `edit` view with "Minimum Number of Cases" and "Auto Routing Algorithm" (`input[name="minCases"]`,
`#autoStateConfiguration`) is only shown after the legacy save/update actions. Nothing on the list links to it,
so it is not mapped.

## Elements — list (/signal/businessConfiguration/index)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Page heading | `.rxmain-container-header-label` | Business Rule List | text | fixed text, not a message key. Browser title "PV Signal - Business Rule" (`app.BusinessConfiguration.title`) |
| Page messages | `.messageContainer`, `.alert-success`, `.alert-danger` | | alert | flash messages from `/includes/layout/flashErrorsDivs`; sub-rule enable/disable results are put in `.messageContainer` |
| Grid | `#rxTableQueries` | | DataTable, client-side (all rows loaded at once) | wrapper `#rxTableQueries_wrapper`. Data from /signal/businessConfiguration/list. Default sort: Date Modified, descending. 50 rows per page; the rows-per-page selector `.dt-length` is hidden |
| New Product Rule | `#rxTableQueries_wrapper .dt-buttons` button with the text "New Product Rule" | New Product Rule | button | opens /signal/businessConfiguration/create?isGlobalRule=false. Removed when the user has neither ROLE_ADMIN nor ROLE_CONFIGURATION_CRUD |
| New Global Rule | `#rxTableQueries_wrapper .dt-buttons` button with the text "New Global Rule" | New Global Rule | button | opens /signal/businessConfiguration/create?isGlobalRule=true. Same role rule as above |
| Search box | `#rxTableQueries_wrapper .dt-search input` | Search | input | client-side filter (not smart search). Cleared on load |
| Column headers | `#rxTableQueries thead th` | (blank), Rule Name, Description, Product, Last Updated By, Date Modified, Status, Action | header | index 0 is the expand column. Action shows only for ROLE_CONFIGURATION_CRUD (header) or ROLE_ADMIN/ROLE_CONFIGURATION_CRUD (column). Not sortable: expand column, Action |
| Parent row | `#rxTableQueries tr.business-configuration-parent-record` | | row | one per business rule |
| Expand / collapse sub-rules | `#rxTableQueries td.details-control` | + / − | cell (click) | adds `tr.shown` and a child row `tr.business-configuration-child-record` (see sub-rule table below). Loads /signal/businessConfiguration/fetchRules/<id> |
| Product cell "View All" | `#rxTableQueries a.view-all` | (… icon, title "View All") | link, popover | full text in the `more-data` attribute |
| Status cell | `#rxTableQueries span.config-status[data-config-id="<id>"]` | Yes / No | text | display only on the parent row; change it from the Action menu |
| Row actions cell | `#rxTableQueries .config-actions[data-config-type="BusinessConfiguration"][data-config-id="<id>"]` | | button group | hidden until hover (class `dataTableHideCellContent`). Menu order: View, Edit, Copy, Enable/Disable, Delete (View added by PVS-106528). `data-ajax="true"` |
| Primary action | `.config-actions a.btn-success.config-action` | View (usually; Edit before PVS-106528; live 13-Nov-2026: View on every row, the dropdown then lists Edit, Copy, Enable/Disable, Delete, with blocked ones last and disabled) | button | the first allowed action. Use the class selectors below to pick an action, not this button |
| View | `.config-actions a.config-action-view` | View | link | /signal/businessConfiguration/view/<id>: the form in read-only mode (see the form section). Needs ROLE_CONFIGURATION_VIEW or _CRUD. Also opens inherited and OOB rules that Edit cannot |
| Actions menu toggle | `.config-actions button.dropdown-toggle` | (caret) | button | opens `ul.dropdown-menu` |
| Edit | `.config-actions a.config-action-edit` | Edit | link | /signal/businessConfiguration/edit/<id>?isGlobalRule=<true/false> |
| Copy | `.config-actions a.config-action-copy[data-post="true"]` | Copy | link (POST) | posts to /signal/businessConfiguration/copy/<id>; message "Created copy of "<name>"" |
| Enable / Disable | `.config-actions a.config-action-enable_disable.config-status-toggle` | Enable / Disable | link (AJAX POST) | posts to /signal/businessConfiguration/toggleEnable/<id>; grid reloads. **Destructive** (see Notes) |
| Delete | `.config-actions a.config-action-delete` | Delete | link | opens a confirm dialog, then goes to /signal/businessConfiguration/delete/<id>. **Destructive** |
| Unavailable action | `.config-actions .config-action-blocked-entry a.disabled`, `.config-action-blocked a.disabled` | Edit / Delete / Enable / Disable | link (disabled) | the reason is the tooltip (`title`), for example out-of-the-box or organization-managed rules |
| Sub-rule area | `tr.business-configuration-child-record #child-record-container` | | container | |
| Add Rule (sub-rule) | `#child-record-container a[href*="/businessConfiguration/createRule/"]` | Add Rule | button link | admin only. Opens the Create Rule page for this business rule |
| Rearrange | `#child-record-container a.rank-rule` | Rearrange | button link | admin only. Opens `#modalRuleOrder` |
| Sub-rule table | `#child-record-container table` | Rule Name, Rule Groups, Last Modified, Last Modified By, Order, Rule Type, Status, Action | DataTable (no paging) | "Rule Groups" header text shows for global rules only. Has its own search box (`.dt-input[type="search"]`, label "Search"). Empty: "No Rule Exist". Rule Type: Individual Case / Aggregate / FAERS / VigiBase / JADER / VAERS / EVDAS |
| Sub-rule status | `#child-record-container span.config-status[data-id="<rule id>"]` | Yes / No | text, clickable | when the rule may be toggled it also has class `toggle-enable-rule`: **one click toggles it at once, with no confirm** |
| Sub-rule actions | `#child-record-container .config-actions` | View, Edit, Copy, Enable/Disable, Delete | button group | hidden until hover. View: /signal/businessConfiguration/viewRule/<id> (read-only, `business-configuration-rule.md`). Edit: /signal/businessConfiguration/editRule/<id>. Copy: `a[href*="/cloneRule/"]` (GET, no confirm). Enable/Disable: `a.toggle-enable-rule` (AJAX GET to toggleEnableRule/<id>?attribute1=<bool>). Delete: `a.deleteRuleUrl` (confirm, then GET deleteRule/<id>) |

## Elements — Business Rule form (create / edit)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Page heading | `.rxmain-container-header-label:visible` (a hidden "Edit Dashboard" label with the same class comes first in the DOM) | Business Rule (View: "View Business Rule") | text | `app.label.business.configuration.title`; View mode `app.label.business.configuration.view.title`, also the browser title |
| Read-only marker (View) | `#businessConfigurationForm.config-readonly` (`.config-readonly-active` once locked) | | form class | View mode only: text inputs/textareas become readonly, selects, select2, checkboxes and buttons are disabled, search icons blocked (`configReadOnly.js`) |
| Form | `#businessConfigurationForm` | | form | posts to /signal/businessConfiguration/saveBusinessConfiguration/<id> (product rule) or /saveGlobalRule/<id> (global rule) |
| Data Source (create) | `#dataSource` (`select[name="dataSource"].selectedDatasource`) | Data Source * | select | inside `#datasource`. Enabled data sources only; default `pva` (shown as the Safety DB name) |
| Data Source (edit) | `#datasource` | Data Source * | text | read-only name; hidden `input.selectedDatasource[name="dataSource"]` |
| Hidden data source copy | `#selectedDatasource` | | select2 (multiple, hidden) | its select2 container is hidden; follows `#dataSource`. Don't use |
| Rule Name | `#ruleName` | Rule Name * | input | `name="ruleName"`, maxlength 255 |
| Product Selection | `#showProductSelection` | Product Selection * | display box | product rules only (not shown for a global rule). Shows the chosen products |
| Product search icon | `i.fa-search.productRadio[data-target="#productModal"]` | (magnifier) | icon | opens the product dictionary dialog `#productModal` (pv-dictionary plugin; not mapped here) |
| Product hidden fields | `input[name="productSelection"]`, `#productGroupSelection`, `#isMultiIngredient` | | hidden | filled by the dictionary dialog |
| Description | `#brDescription` | Description | textarea | `name="description"` |
| Save / Update | `#saveBusinessConfigButton` | Save (create) / Update (edit) | submit button | disabled after one click. **Not rendered in View mode** |
| Cancel | `a[name="cancelButton"]` | Cancel | link | back to /signal/businessConfiguration/index |

## Waits

- List loaded: `#rxTableQueries tbody tr.business-configuration-parent-record` is present (or the DataTables empty-row text) and the two buttons show in `#rxTableQueries_wrapper .dt-buttons`.
- After expanding a row: `tr.business-configuration-child-record #child-record-container table` is present (the sub-table is turned into a DataTable about 0.1 s later).
- After parent Enable/Disable: the grid reloads and a message box `#configGridMessage` shows; the Status cell reads Yes/No.
- After sub-rule Enable/Disable: the child row is rebuilt and a message shows in `.messageContainer`.
- After Delete / Copy / Save: the page reloads (redirect to the list) with a flash message.
- Form loaded: `#ruleName` and `#saveBusinessConfigButton` are present (View mode: `#ruleName` readonly, no save button, form has `config-readonly-active`).

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Delete business rule | bootbox `.bootbox.modal`, title "Delete Business Rule", text "Are you sure you want to delete this Business Rule?" | "Delete" (`.btn-danger`), "Cancel" (`.btn-default`) |
| Delete sub-rule | bootbox, title "Delete Business Sub-Rule", text "Are you sure you want to delete this Business Sub-Rule?" | "Delete", "Cancel" |
| Rearrange sub-rules | `#modalRuleOrder`, title "Ordering Rules Priority". List `#ruleOrderList`: own rules `li.own-rule` (drag to reorder), organization rules `li.locked-rule` (lock icon, title "Managed at the organization level") | `#saveRuleOrder` "Save" (posts form `ruleRankOrder` to /signal/businessConfiguration/rulesOrder), `.close` (×) |
| Business rule deleted | "Business Configuration <name> deleted." | |
| Created / updated | "Business Rule Created" / "Business Rule Updated" | |
| Copied | "Created copy of "<name>"" | |
| Status changed | "<name> has been <enabled/disabled>" | |
| Status change failed | "The status could not be changed. Please try again." | |
| Global vs product rule clash | "<GLOBAL/PRODUCT> rule should be disabled before configuring or enabling <PRODUCT/GLOBAL> rule" | |
| Second global rule for a data source | "A global rule already exist for selected data source. Only one global rule can be configured for a datasource. Please select other data source if you wish to continue." | |
| Duplicate | "Duplicate configuration exists. Please disable or delete the existing configuration to proceed." / "The <field> '<value>' is already used by another configuration. Choose a different <field>." | |
| Product already used | "<product> and data source <data source> is already associated with other business configuration. Kindly choose another product" | |
| Mixed dictionary levels | "You can only select one type in the product selection browser." | |
| Edit not allowed | "This is an out-of-the-box configuration and cannot be edited. Copy it to create an editable version." / "This configuration is managed at the organization level and cannot be edited here. Copy it to create an editable version." | |
| Sub-rule results | "Rule Information Deleted Successfully", "Rule Information Cloned Successfully", "Error occurred while enabling or disabling rule information" | |

## Notes

- **Destructive:** Delete (business rule and sub-rule), Enable/Disable (parent and sub-rule) and Copy change shared configuration on the environment. The sub-rule Status "Yes/No" span toggles on a single click with no confirm. Use only on a rule created for the test.
- Parent Delete uses this page's own confirm (not the shared one) and then a GET to /delete/<id>.
- Nothing on the list or the Business Rule form changed in 3a51a5098d..e08f65d590.

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|

## Source files used (paths only, no code)

- grails-app/views/businessConfiguration/index.gsp
- grails-app/views/businessConfiguration/create.gsp
- grails-app/views/businessConfiguration/edit.gsp
- grails-app/views/businessConfiguration/_form.gsp
- grails-app/views/businessConfiguration/_businessConfigurationForm.gsp
- grails-app/views/includes/config/_configActions.gsp
- grails-app/views/includes/config/_configStatus.gsp
- grails-app/views/includes/modals/_rule_order_modal.gsp
- grails-app/views/includes/layout/_topNav.gsp
- grails-app/assets/javascripts/app/pvs/businessConfiguration/businessConfigurationListing.js
- grails-app/assets/javascripts/app/pvs/hbs-templates/rules_table.hbs
- grails-app/assets/javascripts/app/pvs/config/configGridActions.js
- grails-app/assets/javascripts/app/pvs/config/configReadOnly.js
- grails-app/assets/javascripts/app/pvs/alert_utils/common_alert_utils.js (onSubmitBusinessConfigForm)
- grails-app/controllers/com/rxlogix/BusinessConfigurationController.groovy
- grails-app/services/com/rxlogix/config/ConfigActionService.groovy
- src/main/groovy/com/rxlogix/enums/ConfigAction.groovy
- grails-app/i18n/messages.properties
