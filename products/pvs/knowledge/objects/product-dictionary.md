# Product Dictionary (product selection dialog)

| | |
|---|---|
| Source | pvsignal Git clone. The local checkout is on branch release_7.1 (7b48c53a6b), so the files were read from `origin/release_7.6` at commit 15ae4203b5 (read-only `git show`). The dialog itself comes from the **pv-dictionary plugin** (`com.rxlogix:pv-dictionary:7.6.0-PVS-M3`), whose source is **not** in the clone: plugin ids below are taken from the PVS scripts that drive the plugin dialog and from PVS's own copy of it (the signal Assessment dialog) |
| Built | 2026-10-30, by BQA bug tester (Claude) |
| Checked live | no (tried 75-fresh-siab on 2026-10-30; Microsoft sign-in asked for a security key / Windows Hello, so the check was stopped). Labels and behaviour were cross-checked against a browser snapshot recorded on 2026-10-29 by an earlier run (another environment, `runs/_browser/`), which shows labels only, not ids |
| URL | none of its own: a dialog on the page that opens it |
| How to reach it | Click the product search icon (magnifier) next to the Product field: `a[data-target="#productModal"]` (title "Search product") on Create Signal / Signal Information, `#searchProductLink` on Adhoc Observation and alert configuration pages (see [[signal-create]], [[adhoc-observation-create]], [[adhoc-observation-edit]]) |

The dialog is `#productModal` in both variants. Heading "Product Dictionary".

**Two variants.** Which one the page renders depends on the server setting `pv.plugin.dictionary.enabled`:

- **Plugin dialog (pv-dictionary)**: the one our environments show. It has the Product Group filter, extra filters
  (for example Country, Data Source), the Exact Search / Include WHO Drugs / Multi-Ingredient (or Multi-Substance)
  check boxes, and the buttons Clear, Add, Add All, New Group, Update Group, Close.
- **Legacy dialog** (plugin off): four fixed columns Ingredient, Family, Product Name, Trade Name, and the buttons
  Clear, Add, Close only. Rare on our environments.

**The hierarchy columns are configured per tenant and per profile.** The 75-fresh-siab tester saw Substance, Product,
…, Device Model Number; the 2026-10-29 snapshot shows Ingredient, Family, Product Name, Trade Name, Case Country.
Find the column by its visible label, not by its position.

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Dialog | `#productModal` | Product Dictionary | modal | open when it has class `in` and is visible. Heading `#productDictionaryLabel` (legacy) |
| Close (×) in header | `#productModal .modal-header .close` | × | button | **only hides the dialog; it does not copy the selection to the page.** Use the Close button in the footer instead |
| Product Group | `#productGroupSelect` | Product Group | select2 (multi, searches as you type) | plugin only. Options read "<group> - Owner : <user>, Data Source:<source>". Choosing a group adds it to Selected without a search |
| Additional filters | `#productModal .additionalCriteria` (by visible label) | e.g. Country, Case Country | select2 / input / check box / date, from the dictionary configuration | plugin only. A filter left filled narrows every search; clear it if searches return nothing |
| Data Source | `#dataSourcesProductDict` (`name="dataSourcesProductDict"`) | Data Source | select | plugin only. Values: pva (Safety DB), faers (FAERS), eudra (EVDAS), vaers (VAERS), vigibase (VigiBase). Its row is hidden on Adhoc Observation pages and wherever data-source selection is turned off |
| Exact Search | `#product_exactSearch` (inferred) | Exact Search | check box | plugin only. Unticked = "contains" search. Tick it only when the bug is about exact search |
| Include WHO Drugs | `#who_dr_checkbox` (inferred) | Include WHO Drugs | check box | plugin only; not shown for the device profile |
| Multi-Ingredient | `#product_multiIngredient` | Multi-Ingredient (Multi-Substance on PVCM) | check box | plugin only. Its value is copied to the page's hidden `#isMultiIngredient` |
| Hierarchy search inputs | `#productModal input.searchProducts[level="<n>"]` (n = 1 for the first column, 2 for the second, …), or the text box under the column's label | Substance / Product / … / Device Model Number (tenant labels) | text input | one per column. The filter inputs share the class `searchProducts` but also have `additionalCriteria`; skip those |
| Paste icon in each column label | `#productModal .copy-n-paste` (`i.fa-pencil-square-o`, opens `#copyAndPasteDicModal`) | (pencil icon, almost invisible until the input below it has focus) | icon | **NOT the search.** Opens the separate "Paste Values" dialog (see below). Do not click it to search |
| Results area | `#productModal column-view` (id `columnView1`) | | column browser | one list per column, left to right in hierarchy order |
| Result row | `#productModal li.dicLi` (attribute `dictionarylevel` = column number, `data-value` = product id) | the product name | list item | click to highlight. Highlighted row gets `selectedBackground` (and `selected`) |
| Selected list | `#productModal .selectedProductDictionaryValue` (one row per level; values in `.productDictionaryValue.level<n>`, groups in `.level-product-group`) | Selected: | text | hidden until something is added. Each value shows "<name> (<id>)" with a × to remove it |
| Loading spinner | `#fetchingProducts` (legacy, in the heading); plugin: spinner in the dialog | | spinner | visible while a search or a click is loading |
| Clear | `#productModal button.clearProductValues` | Clear | button | empties search inputs, result lists and Selected. Legacy: also empties the page's product field |
| Add | `#productModal button.addProductValues` | Add | button | adds the highlighted row(s) to Selected |
| Add All | `#productModal button.addAllProductValues` (inferred) | Add All | button | plugin only. Adds every row of the column you last worked in to Selected |
| New Group | `#productModal button.createProductGroup` | New Group | button | plugin only. Disabled until Selected has values. **Saves a product group: do not use in a read-only check** |
| Update Group | `#productModal button.updateProductGroup` | Update Group | button | plugin only. Disabled until a group is chosen. **Saves: do not use in a read-only check** |
| Close (footer) | `#productModal button.addAllProducts` | Close | button | **copies Selected into the page's Product field and closes the dialog.** The class name says "addAll" but the label is Close |

Inferred = the id is the plugin id that PVS's own copy of the dialog uses with an "Assessment" suffix
(`#product_exactSearchAssessment`, `#who_dr_checkbox_assessment`, `.addAllProductValuesAssessment`). Check live before relying on it.

### Paste Values dialog (NOT the search)

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Dialog | `#copyAndPasteDicModal` (class `copyAndPasteModal`) | Paste Values: | modal | opens on top of the Product Dictionary (which stays open behind it, dimmed) |
| Delimiter | `#copyAndPasteDicModal input[name="delimiter"]` (values none, `,`, `;`, space, new line, others) | Delimiters: None / Comma / Semi-colon / Space / New Line / Others | radio buttons | "None" is selected each time it opens |
| Other delimiter | `#copyAndPasteDicModal .c_n_p_other_delimiter` | | text input | used with "Others" |
| Values | `#copyAndPasteDicModal textarea.copyPasteContent` | | text area | type or paste several names |
| Cancel | `#copyAndPasteDicModal button.cancel` | Cancel | button | closes it, nothing happens |
| Confirm | `#copyAndPasteDicModal button.confirm-paste-dic-values` | Confirm | button | disabled until the text area has text. Puts the text into the column input that last had focus and runs that column's search |
| Close (×) | `#copyAndPasteDicModal .modal-header .close` | × | button | same as Cancel |

This dialog has **no results and no product list**. If it is open, you have not searched yet: click Cancel and
search in the column input instead. Seeing no products here never means "no product available".

## Waits

**Select a product (plugin dialog), step by step:**

1. Click the product search icon on the page. Wait until `#productModal` is visible with class `in` and the footer
   buttons Clear / Add / Close are visible.
2. If the bug needs a data source other than Safety DB, choose it in `#dataSourcesProductDict` first (when its row is
   visible). Leave Product Group, the extra filters and Exact Search empty unless the bug needs them.
3. Click into the text input **under the column label** for the level you want (for a product name, the
   Product / Product Name column; for an active ingredient, Substance / Ingredient). Do not click the pencil icon in
   the label.
4. Type the name or part of it (unticked Exact Search finds names that contain the text) and press **Enter**. If
   nothing loads within 5 seconds, press Tab once (the plugin also searches when the input loses focus). The
   source sets no minimum length in PVS code; the plugin's own rule could not be checked, so type at least 3 characters.
5. Wait until the spinner has gone and `#productModal li.dicLi` rows appear in **that column's** list. Typing in one
   column clears the other columns' inputs.
6. Click the row you want. It is highlighted (`selectedBackground`); the parent levels fill in the lists to the left
   and the child levels to the right (wait for the spinner again). In the plugin dialog Ctrl+click should highlight
   more than one row (the source passes a Ctrl flag; not checked live).
7. Click **Add**. The value appears under "Selected:" next to its level as "<name> (<id>)". (Add All adds every row
   of that column instead.) Repeat 3–7 for more products.
8. Click **Close** in the footer (`button.addAllProducts`). The dialog closes and the page's Product field
   `#showProductSelection` lists the chosen names (a product group shows as "<group> (Product Group)"); the hidden
   `#productSelection` (or `#productGroupSelection` for groups) now holds them.

**Legacy dialog:** same steps without the filters: type in one of the four column inputs, press Enter (the legacy
dialog searches only on Enter), click a row, Add, then Close.

- No results: the spinner has gone and every `column-view` list is still empty. Before reporting "no product",
  check: the right column was used, the Paste Values dialog is not the thing open, Exact Search is unticked,
  Product Group and extra filters are empty, and the data source is the one the bug names. Then try a shorter term.
- After Clear: inputs, lists and Selected are empty.
- After Close: `#productModal` is hidden and `#showProductSelection` shows the names. If it is empty, nothing was
  added under Selected before Close.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Paste icon clicked | `#copyAndPasteDicModal` "Paste Values:" (see above). Not the search | `button.cancel` Cancel, `button.confirm-paste-dic-values` Confirm |
| New Group clicked | product group form (Product Group Name*, Share With*, Description). Saves a group | do not save in a read-only check; close it |
| More than one product type chosen (adhoc) | "You can only select one type in the product selection browser." | |
| Data Source changed | the lists and Selected for the other data source are kept separately; search again after changing it | |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|
| (2026-10-29 snapshot, environment linked to pvr-nonsiab-71formal) | product "GOCOLD Inhaler 34 nanocurie" (100013), group "ALP-GOCOLD" (3067530) | found by typing GOCOLD in Product Name; check it exists on your environment first |

## Source files used (paths only, no code)

- grails-app/views/includes/modals/_product_selection_modal.gsp (legacy dialog)
- grails-app/views/includes/widgets/_productDictionaryTemplate.gsp (legacy columns)
- grails-app/views/includes/widgets/_product_study_generic-selection.gsp (`#searchProductLink`, `#showProductSelection`)
- grails-app/views/validatedSignal/_signalConfiguration.gsp (Create Signal icon, data source preset on open)
- grails-app/views/validatedSignal/create.gsp (plugin switch, renders `/configuration/copyPasteModal` and the plugin's `/plugin/dictionary/dictionaryModals`)
- grails-app/views/adHocAlert/create.gsp (Data Source row hidden)
- grails-app/views/configuration/_copyPasteModal.gsp (Paste Values dialog)
- grails-app/views/validatedSignal/includes/_assessment_product_selection_modal.gsp (PVS copy of the plugin dialog)
- grails-app/views/validatedSignal/includes/_productDictionaryTemplateAssessment.gsp (PVS copy of the plugin columns and filters)
- grails-app/assets/javascripts/app/pvs/alert_utils/alert_product_utils.js (legacy search, Add, Close)
- grails-app/assets/javascripts/app/pvs/alert_utils/dictionary-utils.js (plugin glue)
- grails-app/assets/javascripts/app/pvs/configuration/dictionaryMultiSearch.js (paste icon and Confirm)
- grails-app/assets/javascripts/app/pvs/configuration/copyPasteValues.js
- grails-app/assets/javascripts/app/pvs/advanceOption.js (`#productGroupSelect`, `#dataSourcesProductDict`)
- grails-app/assets/javascripts/app/pvs/validated_signal/assessment_dictionary.js
- grails-app/assets/javascripts/application.js (Data Source row hidden when turned off)
- build.gradle (pv-dictionary plugin version)
- runs/_browser/page-2026-10-29T11-29-55-185Z.yml to page-2026-10-29T11-34-18-843Z.yml in this project (recorded snapshot, labels and behaviour)
