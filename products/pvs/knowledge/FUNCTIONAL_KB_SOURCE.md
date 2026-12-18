# Functional knowledge from BQA

| File | What it is |
|---|---|
| `pvs_functional_kb.md` | "PV Signal — Functional Knowledge Base v3". BQA compiled it from Jira (PVS stories and resolved bugs, data as of 04-Nov-2026). It describes intended product behaviour per module. |
| `objects/*.md` | BQA screen maps: URL, element ids, labels, and the source files behind each PVS screen. Built from pvsignal `release_7.6` at commit 3b7c034a3a. |

- **Origin:** the BQA bug tester bundle, dated 16-Nov-2026. Used with the agreement of the KB's compiler, Mohammad Kaif (BQA), on 2026-11-19.
- **Changes on import:** none, apart from removing the UTF-8 BOM from four maps.
- **How the fixer uses them:** `products/pvs/functional_kb.py`. The prompt always includes the business-logic rules (KB section 4). For each ticket it adds a trimmed slice of the matching module and lists the screen maps.
- **Refreshing:** when BQA publishes a new version, replace these files.
  - Keep the file names, or update `products/pvs/functional_kb.py`.
  - The module and section headings (`### <module>`, `#### Behaviour changed or clarified by bug fixes`, …) drive the slicing. If BQA renames them, the selftest `python -m pvs_bug_factory.products.pvs.functional_kb --selftest` fails.
