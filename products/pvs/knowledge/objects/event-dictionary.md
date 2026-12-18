# Event Dictionary (MedDRA event selection dialog)

| | |
|---|---|
| Source | pvsignal Git clone. The local checkout is on branch release_7.1 (7b48c53a6b), so the files were read from `origin/release_7.6` at commit 15ae4203b5 (read-only `git show`). The dialog itself comes from the **pv-dictionary plugin** (`com.rxlogix:pv-dictionary:7.6.0-PVS-M3`), whose source is **not** in the clone: plugin ids below are taken from the PVS scripts that drive the plugin dialog and from PVS's own copy of it (the signal Assessment dialog) |
| Built | 2026-10-30, by BQA bug tester (Claude) |
| Checked live | no (tried 75-fresh-siab on 2026-10-30; Microsoft sign-in asked for a security key / Windows Hello, so the check was stopped). Labels and behaviour were cross-checked against a browser snapshot recorded on 2026-10-29 by an earlier run (another environment, `runs/_browser/`), which shows labels only, not ids |
| URL | none of its own: a dialog on the page that opens it |
| How to reach it | Click the event search icon `#searchEvents` (magnifier, title "Select event" / "Select Event") next to the Event Selection field on Create Signal, Signal Information, Adhoc Observation and alert configuration pages (see [[signal-create]], [[adhoc-observation-create]], [[adhoc-observation-edit]]) |

The dialog is `#eventModal` in both variants. Heading "Event Dictionary".

Careful with the names: `#searchEvents` (id) is the **icon on the page**; `input.searchEvents` (class) are the
**search inputs inside the dialog**.

**Two variants**, chosen by the server setting `pv.plugin.dictionary.enabled`:

- **Plugin dialog (pv-dictionary)**: the one our environments show. Event Group and SMQ filters, Exact Search check
  box, columns SOC, HLGT, HLT, PT, LLT, Synonyms, buttons Clear, Add, Add All, New Group, Update Group, Close.
- **Legacy dialog** (plugin off): optional SMQ box, the same six columns, buttons Clear, Add, Add All, Close.

The event dictionary is MedDRA for every data source; it has **no Data Source selector** (none in the PVS code or
in the recorded snapshot).

## Elements

| Purpose | Selector | Visible label | Type | Notes |
|---|---|---|---|---|
| Dialog | `#eventModal` | Event Dictionary | modal | open when it has class `in` and is visible. Heading `#eventDictionaryLabel` (legacy) |
| Close (×) in header | `#eventModal .modal-header .close` | × | button | **only hides the dialog; it does not copy the selection to the page.** Use the Close button in the footer |
| Event Group | `#eventGroupSelect` | Event Group | select2 (multi, searches as you type) | plugin only. Hidden when the dialog is opened from a data-mining-variable icon (`.searchEventDmv`) |
| SMQ | `#eventSmqSelect` (plugin), `#smqValues` (legacy) | SMQ | select2 (multi) | chosen SMQs go to Selected as SMQ Broad / SMQ Narrow |
| Exact Search | `#event_exactSearch` | Exact Search | check box | plugin only. **Ticked by default** in the recorded snapshot: the term must match a whole name. Untick it to search by part of a name |
| Search inputs | `#eventModal input.searchEvents[level="<n>"]`: 1 SOC, 2 HLGT, 3 HLT, 4 PT, 5 LLT, 6 Synonyms (legacy order; plugin labels SOC, HLGT, HLT, PT, LLT, Synonyms in the same order), or the text box under the label | SOC / HLGT / HLT / PT / LLT / Synonyms | text input | one per column. Legacy inputs sit in `#eventSelectionDictionary` |
| Paste icon in each column label | `#eventModal .copy-n-paste` (`i.fa-pencil-square-o`, opens `#copyAndPasteDicModal`) | (pencil icon, almost invisible until the input below it has focus) | icon | **NOT the search.** Opens the separate "Paste Values" dialog (see below) |
| Results area | `#eventModal column-view` | | column browser | one list per column, left to right SOC → Synonyms |
| Result row | `#eventModal li.dicLi` (attribute `dictionarylevel`, `data-value` = MedDRA code) | the term | list item | click to highlight (`selectedBackground`). Clicking loads the parents to the left and children to the right |
| Selected list | `#eventModal .selectedEventDictionaryValue` (values in `.eventDictionaryValue.level<n>`, groups in `.level-event-group`) | Selected: (rows Event Group, SMQ Broad, SMQ Narrow, SOC, HLGT, HLT, PT, LLT, Synonyms) | text | hidden until something is added. Each value shows "<term> (<code>)" with a × to remove it |
| Loading spinner | `#fetchingEvents` (legacy, in the heading); plugin: spinner in the dialog | | spinner | visible while loading |
| Clear | `#eventModal button.clearEventValues` | Clear | button | empties inputs, lists, SMQ and Selected. Legacy: also empties the page's event field |
| Add | `#eventModal button.addEventValues` | Add | button | adds the highlighted row(s) to Selected |
| Add All | `#eventModal button.addAllEventValues` | Add All | button | adds every row of the column you last worked in |
| New Group | `#eventModal button.createEventGroup` | New Group | button | plugin only; disabled until Selected has values. **Saves an event group: do not use in a read-only check** |
| Update Group | `#eventModal button.updateEventGroup` | Update Group | button | plugin only; disabled until a group is chosen. **Saves: do not use in a read-only check** |
| Close (footer) | `#eventModal button.addAllEvents` | Close | button | **copies Selected into the page's Event field and closes the dialog** |

### Paste Values dialog (NOT the search)

The same dialog as on [[product-dictionary]]: `#copyAndPasteDicModal`, title "Paste Values:", delimiter radio buttons
`input[name="delimiter"]` (None, Comma, Semi-colon, Space, New Line, Others + `.c_n_p_other_delimiter`), text area
`textarea.copyPasteContent`, buttons `button.cancel` (Cancel) and `button.confirm-paste-dic-values` (Confirm, disabled
until text is entered). Confirm puts the text into the event column input that last had focus and runs that
column's search. It has **no results and no event list**: if it is open, click Cancel and search in the column input.

## Waits

**Select an event (plugin dialog), step by step:**

1. Click `#searchEvents` on the page. Wait until `#eventModal` is visible with class `in` and the footer buttons are visible.
2. Leave Event Group and SMQ empty unless the bug needs them. If you will type only part of a term, untick Exact Search.
3. Click into the text input **under the column label** for the level you want (usually **PT**). Do not click the
   pencil icon in the label.
4. Type the term and press **Enter**. If nothing loads within 5 seconds, press Tab once (the plugin also searches when
   the input loses focus). No minimum length is set in PVS code; the plugin's rule could not be checked, so type at least 3 characters.
5. Wait until the spinner has gone and `#eventModal li.dicLi` rows appear in that column's list. (Recorded example:
   PT "Atrioventricular block" with Exact Search ticked gave one PT row.)
6. Click the row. It is highlighted; the SOC/HLGT/HLT lists to the left and the LLT list to the right fill in
   (wait for the spinner).
7. Click **Add**. The term appears under "Selected:" on its level as "<term> (<code>)", e.g.
   "Atrioventricular block (10003671)". Repeat 3–7 for more events.
8. Click **Close** in the footer (`button.addAllEvents`). The dialog closes and the page's Event field
   `#showEventSelection` lists the chosen terms; the hidden `[name="eventSelection"]` (or `#eventGroupSelection`
   for groups) holds them.

**Legacy dialog:** same steps; the legacy dialog searches only on Enter.

- No results: the spinner has gone and every list is empty. Before reporting "no event", check the right column was
  used (a PT name typed in SOC finds nothing), Exact Search (untick it for a partial term), Event Group / SMQ are
  empty, and the Paste Values dialog is not what is open.
- After Close: `#eventModal` is hidden and `#showEventSelection` shows the terms.

## Dialogs and messages

| When | Selector or text | Buttons |
|---|---|---|
| Paste icon clicked | `#copyAndPasteDicModal` "Paste Values:". Not the search | Cancel, Confirm |
| New Group clicked | event group form (name, Share With, description). Saves a group | do not save in a read-only check; close it |
| Create Signal saved without an event | bootbox "Do you want to proceed and save the signal without selecting an event?" (see [[signal-create]]) | Ok, Cancel |

## Test data on our environments

| Environment | Record | Use for |
|---|---|---|
| (2026-10-29 snapshot, environment linked to pvr-nonsiab-71formal) | PT "Atrioventricular block" (10003671); also added in that run: "Painful respiration" (10033517, level not recorded) | MedDRA terms, so they should exist on every environment with the same MedDRA version |

## Source files used (paths only, no code)

- grails-app/views/includes/modals/_event_selection_modal.gsp (legacy dialog)
- grails-app/views/includes/widgets/_eventDictionaryTemplate.gsp (legacy columns, SMQ)
- grails-app/views/validatedSignal/_signalConfiguration.gsp (`#searchEvents`, `#showEventSelection`)
- grails-app/views/validatedSignal/create.gsp (plugin switch, renders `/configuration/copyPasteModal` and the plugin's `/plugin/dictionary/dictionaryModals`)
- grails-app/views/configuration/_copyPasteModal.gsp (Paste Values dialog)
- grails-app/views/validatedSignal/includes/_assessement_event_selection_modal.gsp (PVS copy of the plugin dialog)
- grails-app/views/validatedSignal/includes/_assessmentEventDictionaryTemplate.gsp
- grails-app/assets/javascripts/app/pvs/alert_utils/alert_event_utils.js (legacy search, Add, Close)
- grails-app/assets/javascripts/app/pvs/configuration/copyPasteValues.js (`#eventGroupSelect`, group buttons, `.searchEventDmv`)
- grails-app/assets/javascripts/app/pvs/configuration/dictionaryMultiSearch.js (paste icon and Confirm)
- grails-app/assets/javascripts/app/pvs/dataMiningResult/dataMiningResult.js (`#eventSmqSelect`, `#eventGroupSelect`)
- grails-app/assets/javascripts/app/pvs/validated_signal/assessment_dictionary.js (`#event_exactSearch`)
- grails-app/assets/javascripts/app/pvs/alert_utils/dictionary-utils.js
- build.gradle (pv-dictionary plugin version)
- runs/_browser/page-2026-10-29T11-34-26-457Z.yml to page-2026-10-29T11-35-19-459Z.yml in this project (recorded snapshot, labels and behaviour)
