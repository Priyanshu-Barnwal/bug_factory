> **BQA bug tester — PV Signal knowledge file** (`.claude/skills/bqa-bug-repro/pvs-knowledge.md`)
> Assembled 06-Nov-2026 from PVS_Knowledge_Base_v3.md (Jira data as of 04-Nov-2026). Replace this whole file when the knowledge base is updated.
> **Contents:** the PV Signal Functional Knowledge Base v3, unchanged · Appendix B: PVS & PVA
> EPICs reference · Appendix C: screen terminology notes (both kept from the previous BQA knowledge file).
> **How the tester uses it:** search for the module, screen or term and read only that section. It explains how
> PV Signal works; the bug's Expected Result alone decides pass or fail. A disagreement between this file and a
> bug is reported to the tester, not decided.

# PV Signal — Functional Knowledge Base v3

> **Source:** Jira project PVS (rxlogixdev.atlassian.net), data as of **04-Nov-2026**. 1,435 PVS Stories with a fixVersion (983 outside Backlog) and 1,588 resolved PVS Bugs, of which 827 changed or clarified behaviour.
> **Fields used:** summary · description · fixVersions · status · cf[11753] Functional Requirements · cf[11752] Test Scenarios · cf[11976] Business/Functional Impact · cf[11979] Test Impact · cf[11977] Application Design Impact · cf[11978] DB Impact · cf[12199] Impact on Legacy Data · cf[12031] Risk Assessment · cf[12406] Performance Requirement Section; for bugs also cf[11786] Bug Classification, cf[11906] RCA, cf[11872] Bug Source, cf[11895] Reported Version.
> **Compiled by:** Mohammad Kaif, Jira data as of 04-Nov-2026
> **Supersedes:** PVS_Knowledge_Base_v2.md (965 stories, June 2026).

**How to read this KB**

- Module sections describe what PVS does in delivered releases (up to 7.1.x patches). A story tagged to a delivered version but still open in Jira is listed separately in each module as "not confirmed live".
- **6.5 and 7.2 are parking versions.** Jira marks them released, but none of their 274 stories is closed. Their content is specified, not confirmed live.
- **7.6 is in progress.** Each module has a "7.6 — in progress" heading with the Jira status of each story. Scope moved a lot after 30-Sep-2026 (112 stories on 30-Sep, 67 on 04-Nov); each 7.6 heading lists what left.
- **7.7, 8.0 and 9.0 are planned** and sit only in section 10.
- Bug-fix tables state the rule the system follows after the fix. The defect is never described as current behaviour. "Changed" means the fix deliberately changed or extended behaviour; "Clarified" means it restored intended behaviour.
- Where sources disagree: later bug fix > later story > earlier story > v2 text.

---

## Table of Contents

0. [What changed since v2](#0-what-changed-since-v2)
1. [Custom Field Reference](#1-custom-field-reference)
2. [Application Overview](#2-application-overview)
3. [Module Knowledge Base](#3-module-knowledge-base)
   - [🔔 Alert Configuration & Execution](#alert-configuration--execution)
   - [🔍 ICR / Qualitative Review](#icr--qualitative-review)
   - [📊 Aggregate / Quantitative Review](#aggregate--quantitative-review)
   - [📡 Signal Management](#signal-management)
   - [⚙️ Business Rules](#business-rules)
   - [🔄 Disposition & Workflow](#disposition--workflow)
   - [📈 Dashboard](#dashboard)
   - [📉 Trend Analysis](#trend-analysis)
   - [🤖 AI & GenAI](#ai--genai)
   - [🔐 User, Security & Multi-tenancy](#user-security--multi-tenancy)
   - [🌐 Localization & Internationalization](#localization--internationalization)
   - [🗃️ Data Sources & ETL](#data-sources--etl)
   - [🧮 Scoring & Statistical Algorithms](#scoring--statistical-algorithms)
   - [📄 Export & Reporting](#export--reporting)
   - [📧 Notifications & Email](#notifications--email)
   - [🛠️ System Configuration & Codelist](#system-configuration--codelist)
   - [📝 Audit & Activity Log](#audit--activity-log)
   - [⚡ Performance & Technical Infra](#performance--technical-infra)
   - [🔗 Other / Cross-cutting](#other--cross-cutting)
4. [Key Business Logic Rules](#4-key-business-logic-rules)
5. [Deprecated & Removed Features](#5-deprecated--removed-features)
6. [Version-Wise Evolution](#6-version-wise-evolution)
7. [Cross-Module Risk Register](#7-cross-module-risk-register)
8. [DB Impact Summary](#8-db-impact-summary)
9. [Performance & NFR Summary](#9-performance--nfr-summary)
10. [Planned — v7.7, v8.0 and v9.0](#10-planned--v77-v80-and-v90-not-implemented)
11. [Appendix: sources and JQL](#11-appendix-sources-and-jql)

---

<!-- KB3-MK · PV Signal Knowledge Base v3 · compiled by Mohammad Kaif · section 0 · id KB3-MK-04Nov2026-0592C5681A12 -->
[kb3-mk-1]: # "Compiled by Mohammad Kaif, section 0, id KB3-MK-04Nov2026-0592C5681A12"

## 0. What changed since v2

**Scope and method**

- 1,435 stories with a fixVersion (v2: 965), and a new bug layer: 1,588 resolved bugs, 827 of them behaviour-relevant, each stated as the post-fix rule in its module's table.
- Each module section was rewritten from the stories and bugs, not edited from v2. v2's bullet lists mixed 8.0 and 9.0 items into module text; v3 keeps planned work only in section 10.

**Corrections to v2**

- **6.5 is not "the largest release".** It is a parking version: 249 stories, none closed, and almost no bugs fixed or reported against it. The same holds for 7.2 (25 stories). v2 presented both as delivered.
- **No PVS story carries 7.5.** The GenAI features v2 dated 7.5 (case series summarization, AI Proposed Disposition, PVOne.AI, AI Early Case Detection, Trend Calculation, Flexible Case Series) carry 7.6. The 7.5 line has bug fixes only.
- **7.6 is much smaller than v2 described.** IC scores for aggregate alerts (PVS-101592), User Profile Phase 2 (PVS-97405, PVS-97530, PVS-97533, PVS-97536, PVS-97537) and the self-guided tour (PVS-101311) left 7.6 in September. Between 30-Sep and 04-Nov-2026 a further 46 stories went to Backlog, among them AI category assignment, literature AI, prompt management, PVOne.AI for signals and literature, Distribution, RGPS, the trend flag logic update and the Signal Assessment report via PV Publisher, and 4 went to 7.7.
- **Source-type handling removal, ADDL/V_J/DV removal, AWS Secrets Manager and tablespace segregation are 8.0**, not 7.6.
- **Statistics:** rolling average and AI cluster detection are 8.0; outlier and distribution detection are Backlog; only the Animal Health IC algorithm (PVS-96616) is in 7.6.
- **Default sort** on ad hoc ICR/Aggregate/EVDAS review screens is Last Modified (PVS-38024).
- **AI Proposed Disposition cache:** the cached result's identity includes the eligible disposition list and descriptions and the field descriptions; changing them invalidates the cache (PVS-102979).
- **FAERS cleaning** identifies uniqueness by product name and drug role; the manufacturer name is not used in the cleaned name (PVS-59023). Exclusion of FDA-deleted FAERS cases is 7.6 (PVS-49956), not 7.2.
- Section 4 re-checks all 34 v2 rules: 5 hold, 6 hold with corrected wording, 1 is obsolete, 6 are not confirmed live, 10 are 7.6 work in progress, 5 are planned and 1 was descoped. 28 new cross-module rules are added.

**New in v3**

- Per module: "Behaviour changed or clarified by bug fixes" tables, "Regression hotspots", and a "not confirmed live" list for open stories on delivered versions.
- Version 7.7 (Jira release date 31-Mar-2027) in section 10.
- October 2026 delta: 6 stories joined 7.6 (Grails 7.2.3, Java 21, Aurora PostgreSQL 17.9, Microsoft Graph certificate authentication, AWS SES mail, mail failure alerts), and 46 behaviour-relevant bug fixes resolved since 30-Sep were added to the module tables.

---

## 1. Custom Field Reference

Population counts are over the 983 stories outside Backlog, counting a field as populated when it holds usable text after distillation.

| Custom field | Official name | Content and purpose | Stories populated |
|---|---|---|---|
| `cf[11753]` | Functional Requirements | Detailed requirements and acceptance criteria; the primary specification | 489 / 983 (50%) |
| `cf[11752]` | Test Scenarios | Verification scenarios | 553 / 983 (56%) |
| `cf[11976]` | Business/Functional Impact | Business impact with severity and functional areas changed | 225 / 983 (23%) |
| `cf[11979]` | Test Impact | Impacted modules and areas; regression scope | 197 / 983 (20%) |
| `cf[11977]` | Application Design Impact | Application-level design changes | 198 / 983 (20%) |
| `cf[11978]` | DB Impact | Tables, packages, procedures and schema changes | 204 / 983 (21%) |
| `cf[12199]` | Impact on Legacy Data | Effect on existing data at upgrade | 120 / 983 (12%) |
| `cf[12031]` | Risk Assessment | Risk and compliance implications | 178 / 983 (18%) |
| `cf[12406]` | Performance Requirement Section | SLAs, performance constraints, NFRs | 71 / 983 (7%) |

Bug fields used: `cf[11786]` Bug Classification (e.g. Requirement Bug, Enhancement, Product Bug, Legacy Bug), `cf[11906]` RCA, `cf[11872]` Bug Source (BQA Testing, Development, Client - Production, Client - Non-Production), `cf[11895]` Reported Version.

> Custom fields are populated consistently from about 4.6 onward. Older stories rely on summary and description.

---

## 2. Application Overview

**PV Signal (PVS)** is RxLogix's signal detection and signal management application. It runs alerts over adverse event data, supports individual case review and aggregate (quantitative) review, and manages signals from detection to closure and reporting.

**Data sources (delivered):** the company safety database through PV DataHub (Argus, PVCM and other safety systems), FAERS, VAERS, VigiBase with WHODrug, JADER, EVDAS (eRMR and case line listing uploads), and literature through PubMed and Embase. MAUDE (devices) is 8.0.

**Key integrations:** PV DataHub (PVD) as the case data source since 7.0, PV Reports (PVR) for queries, templates and case series, Spotfire for data analysis (PVA) files, SSO, LDAP and SCIM for identity, AWS (EMR Serverless, Lambda) for cloud data mining. Generating the Signal Assessment report through PV Publisher moved to Backlog in October 2026.

**Alert types:** Individual Case Review (ICR), Aggregate, EVDAS, Literature (PubMed, Embase), ad hoc (on-demand) ICR and aggregate runs, ad hoc observations, hierarchy (health authority) alerts. Early Detection alerts are part of the 7.6 AI work.

**GenAI (7.6, in progress):** case series summarization in ICR and aggregate review, AI Proposed Disposition with rationale, confidence score and narrative summary, the PVOne.AI conversational assistant on Angular screens, the Early Detection Intelligence and AI Prioritized ICR dashboard widgets, and AI governance. AI category assignment, literature AI and prompt management are Backlog.

**Multi-tenancy (7.6, in progress):** Organization and tenant model, org/tenant/org-plus-tenant configuration classes, gold and OOB configuration, tenant switching and default tenant, data isolation per module, multi-tenant EVDAS and external sources, SCIM tenant parameters. A User Profile framework (templates, non-valid queries, case details, Animal Health dictionaries) ships alongside.

**Planned:** 7.7 (first-time-occurrence qualification, AI early case detection re-raised, trend chart enhancements), 8.0 (Japanese localization, device signalling with IMDRF and MAUDE, removal of source-type handling, AWS data mining expansion) and 9.0 (global tracking, multi-database signal detection, advanced auto-listedness). See section 10.

**Release history in brief:** 4.0 moved alert review to dispositions; 6.0 to 6.2 rebuilt the execution framework and added JADER, configurable counts, subgrouping and WHO Drug data mining; 7.0 added study alerts, blinding, alert-level review, the AWS data mining framework, Case Details from PVD and audit-log immutability; 7.1.x added FAERS cleaning and de-duplication and async export. 6.5 and 7.2 hold specified but undelivered work. See section 6.

---

<!-- KB3-MK · PV Signal Knowledge Base v3 · compiled by Mohammad Kaif · section 3 · id KB3-MK-04Nov2026-0592C5681A12 -->

## 3. Module Knowledge Base

### 🔔 Alert Configuration & Execution

**Scope:** Configuration, scheduling, execution and administration of PV Signal alerts (Individual Case/Qualitative, Aggregate/Quantitative, EVDAS, Literature and Adhoc Observation), covering alert criteria, data sources, assignment and sharing, hierarchy and master-child alerts, archived versions and alert-linked analysis files.
**Coverage:** 85 delivered stories · 3 7.6 stories · 114 behaviour-relevant bugs · releases 1.0–7.2

#### How it works today
A user builds an alert on the configuration screen by choosing products, product groups or a study, events, a date range, data source(s), inclusion and exclusion options and optional PVR background or foreground queries, then saves it, schedules it or executes it with Save & Run. Aggregate alerts run on Safety DB, FAERS, VAERS, VigiBase or JADER, alone or (except JADER) as an integrated alert in which each external source keeps its own executed date range. Who can see and work an alert is driven by Owner, Assigned To and Share With, optionally Auto Assign from Product Assignment; hierarchy-based alerts add roll-up, secondary assignees, alert groups, categories and grouped listings. Execution passes through queues and pre-checks (ETL, PVR, data source), and Execution Status shows progress plus the separate status of the alert, its PVR reports and its Spotfire/PVA analysis files, with resume on failure. Administrators manage all alerts, pre-check rules and deletions from Alert Administration in the Control Panel, and every successful run of a scheduled alert becomes a version listed on the Archived Alerts tab.

#### Capabilities and business rules

**Listing screens and alert criteria view**
- Qualitative, Quantitative, EVDAS, Ad-hoc review and View Alerts list screens sort by Last Modified Date by default (PVS-1063, v3.0).
- Qualitative, Quantitative and EVDAS list screens show only the latest execution of each alert, not one row per execution (PVS-1573, v3.1).
- An 'i' Alert Criteria icon beside the alert name on Qualitative, Quantitative and EVDAS review screens opens a read-only view of the configuration (same data as View Alerts, no Edit/Cancel buttons) (PVS-3502, v4.0).
- Alert Criteria shows the product hierarchy level (e.g. Ingredient) of the selected product dictionary entries under Alert Information (PVS-50011, v6.2).
- Viewing the query criteria and parameters used to create a Qualitative/Quantitative/EVDAS alert from its review screen is specified (PVS-1459, v6.5; status Open).
- A 'Run' option on View Alerts executes a saved alert on its last saved configuration without editing it (PVS-3495, v6.5; status Open).
- Scheduled alerts can auto-update the alert name based on schedule frequency (PVS-3402, v6.5; status Open).
- '/' is not supported in alert names; on upgrade the rename also applies to executed configurations, so past executions appear only under the new name and in that alert's Archived Alerts list (PVS-81972, v7.0).
- ADMC view screen sections are named 'View Configuration', 'Configuration Information' and 'Configuration Criteria', matching the configuration screen (PVS-84083, v7.0).

**Configuration form behaviour**
- Pressing Enter in the alert configuration form triggers the Update and Run button, so the alert is saved and executed; this is intended (PVS-83921).
- Update & Run with a changed product shows the popup 'Updated Alert Configuration': 'Selected Product is not same as original. This will have impact on PEC History and Activities of the subsequent runs. Please confirm...' with OK/Cancel (PVS-56915, v7.0).
- Saving or updating an EVDAS alert configuration does not execute it; execution happens only when scheduled or run explicitly (PVS-99886, v7.1.2).
- When pvsignal.multiple.datasource is false, aggregate alert creation initialises alert-level business rules, and the mandatory-rules validator runs only when enabled product rules exist for the data source (PVS-100828, v7.1.2).
- Configuration layout preference: Edit loads the layout from the alert owner's preference, Copy starts from the copying user's own layout; applies to Individual and Aggregate configuration (PVS-101029, v7.5).

**Product and event selection**
- Qualitative and Quantitative alerts can run on multiple products/ingredients or on a product group, reviewed as one entity (PVS-3401, v4.0).
- Qualitative alerts can select SMQs in the MedDRA browser; output is cases with events in the SMQ AND matching the query criteria (PVS-3456, v4.0).
- An alert must have at least one of product, product group or study selection to save; copying an alert carries the product group selection over (PVS-98734).
- Execution without product selection: a 'My assignments' checkbox appears above product selection; with no product the alert runs on all primary and other products assigned to the user's group, with My assignments only primary products; save/run warnings combine 'You have not selected any product', 'The date range selected is cumulative' and the 'executed on all/primary products assigned to your user group' message as applicable (PVS-3457, v6.5; status Product Owner Reviewed).
- FDA use: when User assignment or Application number is selected in the product dictionary, review screens, Top 50 Alerts, quantitative output (by Product-Event combination) and signals resolve to the associated products at any hierarchy below product name (PVS-7547, v4.6).
- Multi Ingredient checkbox in the Safety DB product dictionary (all safety sources incl. PVCM): unchecked, searching an ingredient fetches every product combination containing it; checked, the substances are searched as the combination and cases qualify only for that combination; supported in product groups, product-specific business rules, important events, categories, signals, bulk import, Spotfire/PVR reports, datasheet selection and listedness (PVS-26628, v6.1).
- With Multi Ingredient checked, the product dictionary prevents selecting non-multi-ingredient products (PVS-51897, v6.1).
- Product Dictionary display name is built OOB as TRIM(product_name || ' ' || formulation || ' ' || concentration_text || ' ' || unit), so formulation is appended to the product name (PVS-99303).
- Aggregate alert execution uses the product group definition current at execution time, so products added to a family later are included without refreshing the group (PVS-95333, v7.1.2 / 6.2.3.2).
- The product group an aggregate alert runs on must be shared with the alert owner; otherwise group details cannot be fetched from PVR and the alert fails (PVS-97966).
- A pre-check blocks executing one alert on multiple product groups whose Product Assignment primary assignees differ (PVS-55484, v6.1).
- Hierarchy alert configuration warns when the Event Selection hierarchy does not match 'Data Mining based on' (SMQ/HLGT/SOC/HGT events with PT mining, or PT/HLGT/SOC/HGT events with SMQ mining) (PVS-85335, v7.0).
- Include WHO Drugs on an upgraded aggregate alert reflects the checkbox value; a legacy product selection without a drug-record-number level defaults the flag to false (PVS-82771, v6.2.2).

**Study-based alerts**
- ICR alerts can be configured on Study hierarchies: Study Number qualifies all cases with that study number, Study Program qualifies all studies under the program; the study dictionary's Project number level is renamed Study Program for PVCM integration (PVS-59155, v7.2; status Open).
- Hiding the Study option in ICR configuration is configurable; when hidden, Product shows a mandatory asterisk. In the 5.6.3 patch line it is hidden, in 6.0/6.1+ it remains available (PVS-36157, v5.6.3; PVS-37022, v6.0).
- Selecting the Study option in ICR configuration unchecks and disables 'Limit to Suspect Product', in line with PVR (PVS-37032, v6.1).
- Spotfire analysis files are generated for ICR alerts configured on the Study dictionary when generate analysis is selected (PVS-33920, v5.6.3).
- Aggregate alerts configured and reviewed on the study library/study hierarchy with PT/SMQ/Event group, incl. Spotfire/PVR, signal creation and study selection in signal management (PVS-57013, v7.2; status Open).

**Date range, schedule-linked criteria and help text**
- ICR criteria option 'Trigger Alert at Threshold of X Cases in Last Y Days': X is mandatory numeric; with X and Y the alert triggers when the count is >= X including all cases, and follow-ups include prior cases; with only X set it alerts on every N cases (PVS-21, v2.0). [Jira: story still open, not confirmed live]
- On Demand is checked by default for Quantitative alerts; when unchecked, Date Range offers Yesterday, Last Week/Month/Year, Last X Days/Weeks/Months/Years, Cumulative and Custom (PVS-3997, v4.0).
- The Substance Frequency restriction is removed from Quantitative execution (Substance Frequency Viewer is informational only for Quantitative and FAERS) but still applies to EVDAS alerts (PVS-3997, v4.0).
- A '?' help popup on Date Range Type and relabelling 'Evaluate Case Date On' to 'Evaluate Case Data as of' are specified (PVS-3394, v6.5; status Open).
- Options help text: Exclude Follow-Up qualifies on the initial version but outputs latest/as-of-date data; Exclude Non-valid Cases uses the Non-Valid Cases Query; Include Cases Missed fetches cases missed in prior periods due to locked/finalized versions (PVS-82927, v7.0).
- Hierarchy-based alerts support updating the date range, so alerts can be generated for multiple past periods (PVS-90820, v7.0).
- Event Receipt Date qualification (ICR, aggregate and Signal Management case series for Assessment and References, Safety DB): with Event Receipt Date alone, cases qualify on case receipt date and data is filtered on event receipt date; with 'Include Cases Missed from Previous Reporting Period' checked, cases qualify on case lock date and data is filtered on event lock date, so only events locked in the reference period qualify (PVS-63971, v7.0).
- Event lock date is the lock date of the case version following the event's addition, computed in PVD; a case version already qualified is not included again; ICR brings non-review-completed cases in their latest version; Serious PT change and Death flags are enabled by default; applies to all new counts (New, Serious, Non-Serious, Paediatric, Geriatric, Interacting, Study, Sponsor, Fatal, etc.), not cumulative counts (PVS-63971, v7.0).

**Inclusion and exclusion options**
- 'Exclude Non-valid Cases' is shown and checked by default on Qualitative and Quantitative configuration; non-valid cases are removed from the review output and, for Quantitative, from statistical score calculation (PVS-5916, v4.5).
- The exclusion is driven by preconfigured PVR queries PVS-Qual-Exclude-Non-Valid-Query (Qualitative) and PVS-Quan-Exclude-Non-Valid-Query (Quantitative), Safety DB only; Spotfire output stays in sync with the case series (PVS-8835, v4.7).
- A backend configuration (disabled by default) excludes deleted cases independently of the non-valid query for ICR, aggregate, Spotfire and signal management charts; when enabled a case is excluded if deleted OR matching the non-valid query, incl. adhoc alerts and drug, drug & conmed and vaccine runs; when disabled only the non-valid query applies (PVS-19582, v5.6).
- 'Include Locked Versions Only' (under Options, Safety DB) is hidden by default via backend configuration, meaning only locked versions are used; when enabled it is checked by default, checked and disabled when Version As of is selected, disabled and unchecked for FAERS-only, enabled only when Safety DB is a data source, and once unchecked it is not editable for later versions of the alert (PVS-10147, v5.0).
- 'Limit to Suspect Product' (Qualitative) is unchecked by default; checked returns only cases where the selected product is suspect, unchecked returns cases where it is suspect or conmed; honours the as-of date and flows into PVR and Spotfire reports (PVS-8076, v4.7).
- 'Case Review Status' is removed from the Qualitative Alert Configuration screen (PVS-3824, v4.0).
- A 'Primary Suspect' checkbox to limit cases to those where the product is primary suspect is specified for alerts and reports (PVS-10309, v6.5; status Open).
- With Exclude follow up checked, an event newly added in a follow-up that falls in the alert date range is still included in Quantitative output (PVS-2164, v6.5; status Open).
- Drug Type option 'Suspect or Interacting' for Quantitative configuration, where a drug counts as Interacting if the suspect drug is flagged Interacting=YES or its Drug Type is Interacting (PVS-4357, v6.5; status Open).
- A multi-select tag field in Qualitative configuration to apply existing or new tags at alert level is specified (PVS-3238, v6.5; status Open).

**Product Type (aggregate)**
- 'Drug Type' is renamed 'Product Type' in aggregate configuration and is a multi-select typeahead; data mining can run on any configured product type (drug, device, vaccine, biological, combination) (PVS-19312, v6.0).
- Control Panel 'Aggregate Alert Product Type Configuration' (opens in a new tab) has mandatory Name, Product Type and Role, with add/edit/delete, sort, filter, export and pagination; Name is free text, case-insensitive and may repeat, and configurations sharing a Name are combined for counts and scores; Product Type is single-select from the source system (Argus/LSMV/ArisG/PVCM) (PVS-19312, v6.0).
- Child alerts of a template alert fail when the referenced product type no longer exists in Aggregate Alert Product Type Configuration; the import log excel shows a warning (PVS-34040, v6.0).

**Include All Study Drugs Cases**
- 'Include All Study Drugs Cases' under Options in ICR and aggregate configuration, for all product hierarchies incl. product groups; unchecked by default and enabled on product selection as in PVR (PVS-57018, v7.0).
- ICR: unchecked and greyed out when a study is used in the configuration or a data mining variable is selected. Aggregate: applies to the Safety data source only; in integrated alerts enabled only when Safety DB is one of the sources (PVS-57018, v7.0).
- When checked, sub-options 'Ignore Study Medication Type' and 'Consider only POI for Completed/Unblinded Studies' appear, both unchecked by default, either or both selectable; unchecking the parent deselects and hides them (PVS-57018, v7.0).
- Template alert selections propagate to all child alerts incl. Master-Child imported aggregate alerts; the options appear on the alert criteria page and the export criteria sheet (PVS-57018, v7.0).
- Qualification: parent option includes all cases from studies where the selected product is the study drug and is IMP or Study Medication Type is blank; Ignore Study Medication Type includes all such study cases regardless of medication type; Consider only POI includes all cases from blinded studies but only selected-product cases for completed/unblinded studies; non-study cases are unaffected; PVR framework PVR-4567 is reused with its default Option 2 (PVS-57932, v7.0).
- An earlier story specifies the same 'Include all Study Drugs Cases' checkbox under Options for ICR/Aggregate alerts (PVS-16399, v6.5; status Open).

**Queries and parameters**
- Saved PVR-style queries are selectable in qualitative and quantitative configuration and applied as an AND condition to filter cases or PECs (PVS-306, v2.0).
- PV Signal uses the common PVR query library, shown per user access; EVDAS and FAERS query capabilities are migrated to it; PVR is assumed installed with PVS (PVS-3569, v4.0).
- Only queries with 'Make Available for FAERS' checked are offered in FAERS configuration; all queries are offered for customer (Argus/ARISg) database alerts (PVS-2096, v4.0).
- PVR queries on case category and subcategory can filter qualitative alert output (PVS-8338, v4.7).
- Parameterized queries in ICR, aggregate and EVDAS configuration accept values via Paste/Import (with Validate Values, as in PVR) and, for MedDRA fields, an event dictionary icon; choosing a hierarchy other than the query's raises an error; with no values the query is treated as All values and the export shows 'ALL' (PVS-15964, v5.5).
- An alert whose selected query parameter is left blank still runs, simply not filtering on that criterion (PVS-6409, v6.5; status Code Rejected).
- PVS passes Reporting Period Start/End Date and dictionary parameters (Product, Family, Ingredient, Trade Name, SOC, HLGT, HLT, PT, LLT, Project, Study) to PVR, so parameterised background queries and associated reports return correct output (PVS-19648, v5.6).
- For Adhoc Data Mining and Product Assignment data mining alerts, the Background query dropdown lists only PVR queries with predefined filters; parameterized queries are hidden (PVS-87872, v7.0).
- Re-selecting the already selected background query keeps it attached and it is applied at execution (PVS-89135, v7.0).
- Query names containing apostrophes or other special characters are accepted in report execution, query copy/update and PV Signal alert execution (PVS-103516, v7.1.3).
- An 'i' icon with tooltip 'View Query' after a foreground, background or EVDAS query is selected opens the PVR query, for aggregate, EVDAS and ICR alerts (PVS-18467, v6.5; status Open).
- Advanced Search offers a 'Product Group' checkbox for product fields (All Suspect Products, All Conmeds, Primary Suspect Product/PAI, All Suspect PAIs, Patient Hist Drugs, Product Name) and an 'Event Group' checkbox for event fields such as All PTs (PVS-16708, v6.0 / 5.1.2.4).
- Batch alert background queries qualify at case level: if any product in the case has a lot number the whole case qualifies, then batch grouping runs across all its products, so products with a null lot show as 'Not Defined' (PVS-93652).

**Limit to Case Series (ICR)**
- Single-select 'Limit to Case Series' in ICR configuration lists PVR case series shared with or owned by the logged-in user (admins see all); the selected case series becomes the background/universe of the alert (PVS-12011, v5.1).
- When a case series is selected, all other Options are unchecked and disabled except On Demand, Exclude Non-valid Cases and Include Locked Version Only, and Evaluate Case Date On is set to Latest Version and disabled (PVS-12011, v5.1).

**Data sources: FAERS, VAERS, VigiBase, JADER**
- FAERS: product selection by Ingredient and Product Name only; Case Receipt Date is the only date range type; Evaluate Case Date On disabled with Latest Version; Exclude follow-up and Include Locked Versions Only disabled and unchecked; any HCP case counts as medically confirmed; Vaccines not offered in drug type; primary and secondary suspects are both suspect; On Demand Run checked by default until substance frequency is set (PVS-2095, v4.0).
- VAERS: aggregate criteria as for FAERS except drug classification; only Case receipt date and Latest Version; background query not applicable; Exclude Non-valid Cases, Exclude Follow-Up and Include cases missed from previous periods unchecked and disabled; Data mining based on SMQ/Event group unchecked by default; Adhoc Run enabled and checked (PVS-3146, v5.3).
- VigiBase: standalone or integrated; criteria as for FAERS except drug classification; Drug type defaults to Suspect with values Suspect, Suspect and Concomitant, Vaccines (PVS-13637, v5.5).
- JADER: standalone only (selecting JADER disables all other sources and vice versa), available only when enabled in system-level configuration; Date Range Type and Evaluate Case Date On disabled with Case Receipt Date and Latest Version; Product Type limited to Drug-J(S) and Drug-J(S+C); Exclude follow-up unchecked, Adhoc Run checked, Data Mining based on SMQ/Event group unchecked by default; no background/foreground queries, Advanced Options (data mining variables), Report section, Generate Analysis or Template Alert; loaded data date range shown beneath Date Range (PVS-15115, v6.1).
- Data Mining Variables are not supported for VigiBase; copying an alert and switching its source to VigiBase clears DMV selections (PVS-91863, v6.1.1 / 6.1.0.3).
- Extending drug classification to VAERS and VigiBase with a Data Source dropdown (FAERS/VAERS/VigiBase) is specified (PVS-19201, v6.5; status Open).
- After a new FAERS quarter is loaded into the Central FAERS schema the ETL Adapter must be run before FAERS alerts execute; otherwise they stay Scheduled (PVS-83356, PVS-93174).

**Integrated review (multiple data sources)**
- The Quantitative data source dropdown lists all data sources configured in the system; Safety DB is the default, else FAERS; selecting only EVDAS shows a warning to configure EVDAS alerts from EVDAS configuration; Drug classification applies only when FAERS alone is selected (PVS-9602, v4.8).
- With Safety DB in an integrated alert, the configured date range applies to Safety DB and the latest loaded quarter is used for VigiBase; without Safety DB the entered range applies to FAERS (or VAERS) while VigiBase and EVDAS use the latest loaded period, shown under the date range field and on the info icon hover (PVS-13637, v5.5).
- VAERS in integrated alerts follows the latest loaded data like other external sources; the latest loaded date is shown as the VAERS date range on the configuration page, scheduled alerts use the latest data at execution time, and import uses the same logic (PVS-67898, v6.2).
- Configuration shows 'Last Executed Date Range (<source>): From - To' for each configured source (EVDAS, FAERS, VigiBase, VAERS) after the Safety DB range (PVS-53074, v6.2).
- After execution, editing an integrated alert (UI or imported) shows the Safety DB range advanced to the next period and the EVDAS range set to the latest uploaded eRMR period for the substance (PVS-52985, v6.1).
- On every execution of a master integrated alert, the linked FAERS/VAERS/VigiBase child configuration's date range and version-as-of date are refreshed to the latest loaded ETL quarter (PVS-100052, v7.1.1; PVS-100610, v7.1.2).
- Integrated alerts with EVDAS need the product group present in EUDRA DB VW_DICT_GRP_DATA to resolve the EVDAS substance and its date range; a missing row fails the alert (PVS-95720).
- Previously executed EVDAS-integrated alerts can be converted to master/child alerts, with the EVDAS configuration created/linked so EVDAS data appears in the output (PVS-46913, v5.6.3.3).
- Unrefreshed external source reuse: when an external source's data has not been refreshed and the same date range applies, the integrated alert reuses the previous execution's counts/scores for that source, does not re-apply its business rules and carries its categories forward; normal behaviour resumes once the source is refreshed (PVS-44861, v7.2; status Open).
- 'Enable Caching' dropdown (Yes/No, default Yes for all sources, 'i' tooltip) controls that reuse; a pencil icon on hover allows updating the Date Range for Integrated Alert and Refresh External Data Sources Data (PVS-60139, v6.5; status Open).
- Aggregate and integrated alerts executing on product groups with VigiBase and VAERS, which always run on the latest available period while Safety DB uses the configured range (PVS-12407, v6.5; status Open).

**Data Mining Variables and Advanced Options (aggregate)**
- An 'Advanced Options' section (a separate section of Alert Criteria) holds a single-select 'Data Mining Variable'; it applies only to Safety DB and FAERS adhoc alerts, is enabled only when 'Adhoc Run' is selected, is unavailable for regular or integrated alerts and hidden for VAERS; Safety DB and FAERS values are configured separately (PVS-13690, v5.4; PVS-15964, v5.5).
- 'Consider selected product as data mining background' checkbox is unchecked by default; the field shows the info label 'Either Product or Variable selection is mandatory'; batch data excel can be loaded through an API process (PVS-13690, v5.4).
- DMV values are chosen from a dropdown or Paste/Import, with an operator dropdown: Equals (default), Not Equal, Contains, Does Not Contain (PVS-15964, v5.5).
- Ad Hoc alerts with Data Mining Variable = Year filter on the case year of first receipt (PVS-97959, v7.1.2 / 6.1.1.2).
- When a DMV is selected, Datasheet Selection and Foreground Query stay visible but disabled (PVS-18113, v5.5; changed by PVS-101611 in v7.5; previously the options were hidden and unchecked).
- The DMV option is disabled for hierarchy alerts (Adhoc Run unchecked with Data Mining Based on Product Level checked) (PVS-101923, v7.5).
- Selecting any DMV Variable with Adhoc Run unchecked disables the Template Alert checkbox (PVS-101938, v7.6).
- A hidden-by-default 'Generate IRIS Statistics' checkbox (Safety alerts only, unchecked by default) and a 'Frequency(IRIS)' column counting PTs flagged via business rules are specified (PVS-15586, v6.5; status Open).

**Alert-level datasheets**
- 'Datasheet(s) Selection' checkbox (unchecked by default, info icon) on aggregate alerts for all sources incl. integrated, and on EVDAS alerts; when checked a multi-select lists core/primary datasheets by default and 'Show All Datasheet(s)' lists all active datasheets (PVS-18113, v5.5).
- Listedness is calculated from the configured datasheets, using the conservative approach when more than one is selected; the import configuration template has a Datasheets field accepting only active datasheets (PVS-18113, v5.5).
- Listed (E) and Listed (F) are removed from optional grid columns, advanced filters, comment templates and business rules; only 'Listed' remains (PVS-18113, v5.5).
- JADER alerts support the same selection: Show All unchecked with no default selection; datasheets display as 'Datasheet name(substance/product/family)' e.g. IB(Paracetamol Family), CCDS(Humira), with type-ahead on name or product; selections persist when Show All is toggled; associating a datasheet checks the Datasheet(s) Selection box; editable from View Alerts and audited (PVS-22862, v6.1).

**Assignment, sharing and ownership**
- A multi-select 'Share with' in Alert Details of Qualitative, Quantitative, EVDAS and Ad-hoc configuration replaces Reference name (removed from Qualitative and Quantitative); defaults to the current user; the owner always sees alerts they created (PVS-4899, v4.6).
- Sharing stays bound by workflow group security; shared users see alert output, report configurations, report outputs and data analysis files (Qualitative, Quantitative), the alert on review screens and on the Top 50 Alerts widget; alerts can be shared from the review library Action column; roles 'Share with user group' and 'Share with all users' govern it (PVS-4899, v4.6).
- Sharing an alert after execution also shares the PVR reports already generated for it with the new users/groups (PVS-13294, v6.0).
- Auto Assign: when product assignment is configured, selecting a product in ICR or Aggregate alerts offers 'Auto Assign' in Assigned To (primary configured user/group) and in Share With (all users/groups assigned to the product); the Assigned To user/group auto-populates Share With (removable); Auto Assign is unavailable when multiple products are selected; new assignments apply only to executions after the update (PVS-11130, v5.0).
- Auto Assign is not pre-populated in Assigned To / Share With when a product has more than one assignment (different alert groups in the same workflow group) (PVS-82955, v7.0).
- A user or group auto-assigned via product assignment gets full access even if also marked read-only in Share With (PVS-89200, v7.0).
- On copying an alert, the Assigned To user is carried into Share With, and Assigned To users cannot be made read-only in Share With (PVS-90831, v7.0).
- Only users with the Data Mining Runs role can execute non-adhoc (scheduled/data-mining) alerts; copying an alert does not carry over run permissions the copying user lacks (PVS-84180, v7.1).
- Access to an alert's output is evaluated against the last successful executed configuration, so a failed run after re-assignment does not remove earlier assignees'/shared groups' access to earlier output (PVS-72188, v6.1.0.1 / 6.2.2).
- The alert owner (and executing user) must exist in PV Reports; an owner missing from PVR makes the PVR call and the ICR alert fail (PVS-89922, PVS-91556).
- On import, the alert owner is taken from the owner specified in the file, and archiving matches on name, type and owner so a re-run marks the earlier execution is_latest=0 (changed by PVS-98764 in v7.1.1 / 7.1.0.2; previously the importing user became owner and the Owner column was ignored, as confirmed in PVS-86180 for v7.0).
- Unscheduling an alert does not change its owner (PVS-99988, v7.1.1).

**Hierarchy-based alerts and Product Assignment**
- PV Admin flag 'Enable Secondary Assignment' (Yes/No, Advanced Options) replaces standard Share With with secondary assignment for hierarchy-based alerts and is auto-enabled with 'Roll Up Product Assignment'; all Share With users from product assignment become secondary assignees with full access; secondary assignees are alert-level, all PECs sit with the primary assignee, and the dashboard shows one grouped entry per primary assignee; other alert types keep Share With (PVS-65830, v7.0).
- Roll-up uses the rolled-up product name and hierarchy for the <Product Name> and <Product Hierarchy> tags (PVS-65830, v7.0).
- When several product assignments roll up into one hierarchy alert, the primary assignee is the assigned user who comes first alphabetically, applied consistently to every resulting alert (PVS-87176, v7.0).
- 'Alert Group' in Product Assignment segregates outputs for hierarchy-based alerts; names come from PV Admin; the same product can be assigned in different alert groups and uniqueness is by alert group name; an alert group maps to one workflow group ('Alert Group cannot be mapped to more than one Workflow Group.'), a user can be primary assignee of only one alert group ('A primary assignee cannot be assigned to more than one Alert Group.'), and the checks also apply on import (PVS-71155, v7.0).
- Grouping (enabled per alert group in PV Admin) shows one listing entry per master configuration for hierarchy-executed alerts assigned to the user or their groups, incl. secondary assignees; drilldown covers all linked drugs; <Product Name> in the alert name becomes the user's name; sharing a grouped alert shares all linked alerts; widget product name, Requires Review, Due In, PEC counts and activities reflect the whole group; newly assigned drugs appear only in the latest run (PVS-74212, v7.0).
- A deleted product assignment becomes a separate standalone listing entry, delinked from its group/master and keeping its history and reviews; re-adding the product starts a fresh alert with no history (PVS-86979, v7.0).
- 'Product Assignment Category' PV Admin option (disabled by default) adds a mandatory 'Category' field after Workflow Group (text input with Save-on-Enter, max 255 characters, message 'Category name cannot be longer than 255 characters'); when enabled Roll up and Secondary Assignee are disabled and Alert Group becomes mandatory (PVS-86923, v7.0).
- The owner of a hierarchy alert can open the executed alert on Aggregate Review even when it is assigned to another user (PVS-81052, v7.0).
- View Alert criteria shows the excluded alert group information configured on a hierarchy alert (PVS-81053, v7.0).
- Executed child alerts show the same date range as their hierarchy alert; with LAST_X_MONTHS the range derives from the updated nextRunDate (PVS-97518, v7.0.1.4).

**Master-child, template alerts and Import Configuration**
- A backend flag generates one interval and one cumulative case series per master configuration (alerts executed via Import Configuration), consumed by Spotfire for a single analysis file; extended to FAERS, not applicable to ICR or unlinked alerts; failed generation auto-resumes and resuming a failed analysis file reuses the same master case series (PVS-16530, v6.5; status Ready For Product Owner's Review).
- Import log has 'Configurations Created' and 'Configurations Updated Successfully' sheets; Unschedule=Yes in the import file unschedules and delinks master-child alerts; editing a template linked to a master warns that all linked alerts are affected (PVS-63909, v6.1).
- Sharing a template alert counts as an update and shows the re-import warning; it is informational and sharing alone has no impact on linked alerts (PVS-96580).
- Import Configuration help text: Multi-Ingredient in the Master Configuration must match the child rows; 1 marks a substance as multi-ingredient; leave it blank for non-multi-ingredient products, product hierarchies other than substances and external-source products; ICR/aggregate imports without a master set it in the Configurations tab (PVS-68074, v6.2).
- Import files must reference users by username, not full name; otherwise the row fails with 'User/group does not exist' (PVS-82894).
- If a product group named in the import file does not exist in PVR, the child alert row fails in the import log; the child is never left with the template's product details (PVS-81173, v6.1.0.2).
- The Master Alert Excel must not contain the same Product Group name with different Product Group IDs; such duplicates fail the master alert (PVS-93662).
- Importing an ICR alert without a template does not reschedule an already scheduled alert; its scheduled run date and date range are preserved (PVS-85976, v6.2.2).
- Child alerts with a master_config_id execute only through their master's schedule; a pre-existing child with a future next run date is left Scheduled by the master run (PVS-95184).
- If any child linked to a master lacks a valid product assignment, the whole master execution fails; stale children must be de-linked before re-import (PVS-97524).
- Update and Run on a child alert failed by its master schedules it (next run date populated), so it moves to In-Progress and shows in Execution Status (PVS-97498, v7.1.1).
- The PV Admin master alert queue size limits concurrent master executions; with size 1 a second master waits in Scheduled until the running one completes (PVS-95442).
- Each master execution writes a hidden EX_STATUS row with IS_MASTER=1, and since 6.1 a failed master marks all its past master statuses ERROR; custom SQL reports must filter on IS_MASTER to list child alerts only (PVS-95812).

**Scheduling**
- Next-run date/time in View Execution Status matches the scheduler configuration, converted correctly across the alert timezone, UTC and the viewing user's timezone (PVS-90209, v7.1.1).
- End-of-month date adjustment applies only to monthly schedules; a 4-week (28-day) schedule keeps a 28-day window even when the previous run ended on a month's last day (PVS-99930, v7.1.1).
- To change the schedule of an already scheduled alert, unschedule it and then reschedule; editing a live schedule is not the supported path (PVS-99766, v7.1.3).

**Execution, queues and status**
- Execution Status resumes alerts from the failed point for the alert, its Spotfire reports and its report templates, with a re-run icon in the relevant column; the grid has 'Alert Status' (renamed from 'Execution Status'), 'Report Execution Status' and 'Spotfire Status' columns (PVS-8179, v5.0).
- A progress bar with coarse percentages (e.g. 10%, 40%, 90%) replaces the In-progress icon in 'Alert Status' only while status is In progress; it is hidden for Scheduled, Completed and Error; a failed Spotfire or PVR report shows an error icon in its own column (PVS-8180, v5.0).
- Administrators can terminate running alerts and adhoc jobs: an 'Action' column X icon (tooltip 'Terminate Execution'), enabled only with DB terminate privilege, asks 'Do you want to terminate the execution' Yes/No; Yes kills the run with rollback and tablespace cleanup, sets Error with hover 'Execution manually stopped by <UserName>' and sends the failure email (PVS-10308, v6.5; status Ready for Development).
- An execution failure caused by a PVR query error shows a specific message referring to the PVR query (PVS-32807, v6.0).
- ICR parallel execution matches the configured thread limit; failed alert IDs are removed from the running queue and nodes do not pick the same scheduled job on restart (PVS-82814, v7.1).
- While an alert's configuration ID is in the ICR execution queue, re-execution and editing are blocked; the ID is removed when execution completes or fails (PVS-98077, v7.1.1).
- EVDAS executions are queued with at most 10 running concurrently (PVS-90236, v7.0).
- FAERS execution is serialised: one FAERS alert runs at a time, so an integrated alert waits while another FAERS execution occupies the queue (PVS-85263); scheduler polling for a long-running FAERS alert is bounded so later scheduled alerts proceed (PVS-99205, v7.1.1 / 6.1.1.2).
- If an aggregate alert fails at the archiving stage, its current-execution data is cleaned up so no rows from the failed run remain in the aggregate table (PVS-82803, from 6.1).

**AWS execution**
- Save & Run executes aggregate alerts that meet AWS compatibility on AWS, adhoc and non-adhoc alike (changed by PVS-89992 in v7.0; previously Save & Run executed on the database, with only adhoc aggregate alerts adjusted for AWS by PVS-86967).
- AWS alert reports and data analysis files show cases as of the alert execution date; Data Analysis is not offered from count hyperlinks; drill-down reports reflect generation date, using latest case versions for new counts and 1900-to-date for cumulative (PVS-82815, v7.0).
- On AWS, hierarchy alerts trigger only after the incremental S3 data load (INCR ETL) completes successfully (PVS-98532).

**Execution pre-checks (ETL, PVR, data source)**
- Alert Administration rules hold scheduled alerts when ETL failed or is running, latest data is missing or PVR is inaccessible; rules can be turned off or updated at any time; missed runs auto-execute after ETL succeeds with their original as-of dates, one run per missed schedule (PVS-13711, v5.6).
- The PVR inaccessibility check applies to all data sources; ETL checks apply only to safety-source alerts. With both ETL Failure Check and ETL In Progress Check enabled an alert runs only if the last ETL succeeded; with one enabled the other ETL state is tolerated. In integrated alerts ETL checks apply to the Safety DB part and FAERS, VAERS, JADER and VigiBase get only the PVR check (PVS-13711, v5.6).
- With ETL pre-checks enabled and ETL status ERROR, alerts stay Scheduled until ETL succeeds, independent of the health check toggle; with the Latest Version ETL check enabled, alerts are paused (Scheduled) until the latest data is loaded (PVS-98194, PVS-96520).
- A failed system precheck (PKG_PVS_SYSTEM_PRECHECKS at boot, per data source) blocks execution and keeps alerts Scheduled; data sources must be enabled with correct DB credentials (PVS-87167).
- FAERS pre-check covers FAERS DB, ETL Adapter status, MedDRA data, PVR metadata tables and PVS-PVD sync; any failure sends the alert to Scheduled with a pre-check failure message; pre-check history is not stored (PVS-95328, PVS-93174).

**Alert Administration and deletion**
- 'Alert Administration' in the Control Panel lists all ICR, Aggregate, EVDAS and Literature alerts, grouped by scheduled and unscheduled, with Field Selection, Filter and Alert Pre-Checks options (PVS-17451, v5.6).
- Default grid fields: Name, Product, Data Source, Description, Run Times, Date Range, Date Created, Date Modified, Last Execution, Next Execution Date Range, Next Run Date, Owner, Alert Status, Action; ETL Status shows the current ETL status with Last Successful Run, Enable and Scheduler on the info icon; Alert Pre-Checks shows Enabled when any PVR/ETL disabling rule is on, else Disabled (PVS-17451, v5.6).
- A search box finds alerts on the Individual Case Alert, Aggregate Alert, EVDAS Alert and Literature Alert tabs (PVS-23293, v6.0).
- Deleting an alert execution requires a justification, reverts the alert to its prior state and also wipes the related Spotfire and PVR-generated reports; signals can also be deleted (PVS-17451, v5.6).
- 'Delete Latest Version' and 'Delete All Version' are disabled for alerts with Run Times = 0 (PVS-26578, v6.0).
- Deleted alerts disappear from the review screen once deletion completes; while it is in progress the in-progress message is shown (PVS-55049, v6.1).
- An admin-only X/Delete icon in review and archived sections to delete a specific alert version (UI and DB) with justification, making the previous version current, is specified (PVS-11215, v6.5; status Open).

**On-demand and ad hoc alert retention**
- On-demand alert screens follow the standard alert detail model (views, advanced filters, column filters, same columns without previous periods, select fields, export, data analysis, PVR reports, categories, detailed view) but have no workflow, priority change, assignment, context menu, action items, case addition or Due In (PVS-11289, v5.1).
- On-demand alerts are purged after 30 days (configurable) and can be deleted from the listing Action column (PVS-11289, v5.1).
- signal.timespan.deletion.ondemand.alert sets the retention in days of ad hoc (on-demand) alerts; a value of 0 deletes them immediately, even mid-execution (PVS-94643).
- A cleanup job deletes adhoc/batch alert configurations older than the configured retention interval, so the interval must be set per environment (PVS-98740).
- On-demand runs default to no workflow with an option to move cases of interest through a workflow (PVS-3732, v6.5; status Open).

**Adhoc Observation (manual ad hoc alerts)**
- 'Ad-Hoc Review' is renamed 'Adhoc Observation' across menu, breadcrumb/title, My Inbox widget, export sheet, audit log, email subject/body and the AD-HOC Evaluator role description; the configuration section is 'Adhoc Configuration' (PVS-90789, v7.0).
- Mandatory fields: Product/Study/Generic, Topic Name, Alert Name, Priority, Assigned To, Detected Date, Detected By, Initial Data Source, Workflow State; saving with one missing shows 'Please enter value for <Field Label>' (PVS-133, v1.0).
- The alert details page shows 'Share With' with the users/groups the alert is shared with (PVS-46012, v6.1).
- The list shows only alerts the user owns, is assigned to, or that are shared with the user or their groups (PVS-86419, v6.2.0.1).
- Copying carries over Assigned To Group as well as Assigned To user; an alert needs at least one of them (PVS-92857, v6.1.1 / 6.1.0.3).
- Any comment update from Edit Ad-hoc Alert (incl. same or empty comment) sets Last Modified to the acting user and writes an Activity Log entry (PVS-89109, v7.0).
- The Notes field in the details is the Comment box, so comments added via the popup appear there (PVS-99816).
- In SIAB environments the Ad-Hoc Configuration warning uses 'substances' terminology and the Multi-Substance checkbox stays checked (PVS-54685, v6.2).

**Archived alerts and carry-forward between versions**
- An 'Archived Alerts' tab (beside Activities) on Qualitative, Quantitative, FAERS and EVDAS alert details lists previously executed versions of scheduled or edited alerts (not on-demand); only successful executions are archived; changes to the latest version do not affect archived versions and vice versa (PVS-4011, v4.0).
- Archived Alerts fields: Alert Name (hyperlink to that version's details with full functionality), Version, Product (Substance for EVDAS), Description, Case/PEC Count, Reviewed Cases/PECs, Date Range, Last Modified; the tab is hidden when arriving from My Inbox but visible from Triggered Review on the Dashboard; archived versions have no Archived Alerts tab themselves; Case/PEC history is the same from any version and only the latest version appears in screens such as Linked Case Series (PVS-4011, v4.0).
- Column-level filters are available on archived versions of all alert types (PVS-55163, v6.2).
- Archived versions stay linked to the alert across unschedule/reschedule and configuration changes (PVS-99988, v7.1.1).
- On re-run an open action item from the previous run is retained and no new one is created; if the previous action item was closed none is carried or created (PVS-48911, v6.2).
- Propagation of comments, attachments and action items (plus priority, disposition and tags for literature) from the previous version to the same cases/PECs/articles in the new version (PVS-8575, v6.5; status Ready for Code Review).
- Archived (previous version) alerts made view-only, blocking disposition, priority and comment updates (PVS-10740, v6.5; status Open).

**Analysis files (Spotfire/PVA) and reports linked to alerts**
- 'Analysis- New Analysis File' redirects to PVR Case Series Configuration so data analysis can be scheduled with the case series, and scheduled data analysis files are associated to alert output via the case series configured on the alert (PVS-12011, v5.1).
- VAERS aggregate alerts with Spotfire enabled show a 'Generate Analysis' checkbox (unchecked by default) with File Type 'Vaccine' and a multi-select Date Range of Interval VAERS and Cumulative VAERS (plus Interval/Cumulative SafetyDB for Safety + VAERS integrated alerts); files appear under Data Analysis as Current Period Analysis (VAERS) / Cumulative Period Analysis (VAERS) (PVS-16343, v5.5).
- PVA options without narrative: ICR 'Interval – w/o Narrative' / 'Cumulative – w/o Narrative' and aggregate 'Interval SafetyDB – w/o Narrative' / 'Cumulative SafetyDB – w/o Narrative' (Drug or Vaccine templates); only one Interval and one Cumulative option can be selected, the other being disabled; on the alert, 'Generate Current/Cumulative Period Analysis – w/o Narrative' likewise allow only one type of each file at a time (PVS-90231, v6.2.3).
- Spotfire (PVA) status of an aggregate alert is Success only when both the Interval and Cumulative files are generated (PVS-84193, v7.1); the Execution Status Spotfire indicator is green when all files complete, red when all fail and orange when only some fail (PVS-96544, v7.1).
- Each data source's PVA file of an integrated alert shows that source's own executed date range (PVS-96378, v7.1.1); manually generated FAERS/VigiBase/VAERS files use the executed configuration of the matching source (PVS-100756, v7.1.2 / 6.1.1.3).
- The analysis file is looked up by a stable execution identifier, so renaming an alert after execution still opens its file (PVS-97425, v7.1.1).
- Every case qualifying in the alert's case series appears in its PVA file, incl. VAERS (PVS-97435); case versions excluded from an ICR alert as already review-completed are also excluded from the interval PVA case series (PVS-99857, v7.1.2).
- Case numbers with special characters are sanitised when saving case series data to the FAERS mart so PVA generation completes (PVS-58015, v6.1).
- Interval and cumulative Spotfire files generated for all products and auto-associated to aggregate alerts (PVS-15020, v6.5; status Open).
- Greyed-out Generate Report / Data Analysis icons while a report or analysis file is pending, turning blue when ready (PVS-7806, v6.5; status Open).
- A case series saved from a Data Analysis file (Ad-hoc Cases tab, Export Case List to Case Series) appearing as a new Qualitative Alert under Triggered Alerts (PVS-7876, v6.5; status Open); a 'Save Case Series as Alert' option on the Spotfire Safety DB report Ad-Hoc cases tab creating an ICR alert named after the case series (PVS-12999, v6.5; status Open).

**Literature alerts**
- Triggered Alerts -> Literature Review lists literature alerts shared with the user: Alert Name (hyperlink), Search String, Date Range, Source (PubMed/Embase), Last Modified, Last Execution, Action (Share), with sort, search and pagination; clicking a name shows its articles without the Alert Name column (PVS-5054, v4.7).
- Literature configuration has 'Share with'; literature alerts are visible to users they are shared with even if not assigned, and hidden from users they are not shared with (PVS-5054, v4.7).
- Literature alert details have an archived alerts section listing multiple versions, each name opening that version's details; the archived view offers no views or advanced filter (PVS-8663, v4.7).
- The archived literature listing sorts Version numerically; the literature listing shows 'Article Count'; the review screen shows 'Citation' (new-line separated) and 'Publication Year' for PubMed, 'Citation Title' and 'Publication Year' for Embase, also in export; the 'Abstract View' choice is saved per user (PVS-69125, v7.0).
- Attachments added to Embase articles are retained across later executions and remain available in the archived run (PVS-100173, v7.1.1).
- Literature configuration redesign with a free-text Search String, Embase/PubMed radio buttons and an Advanced Search section for term/value conditions, product/event browsers removed (PVS-18078, v6.5; status Open).

**Product group API**
- A REST API syncs PSUR/custom product groups from Argus into PV Signal product groups in real time (Add/Update/Delete, FAERS and Integrated groups), in a pre-defined format with fields Product Group ID, Product Group Name, Product, ID, Hierarchy, Description, Share with (All Users group), Created/Modified, Owner (Seeding User), Source; not all parameters are mandatory on update/delete (PVS-12868, v5.4).
- Existing product group checks apply (a group without products is not saved); every add/update/delete is in the activity log; the API returns success/failure acknowledgement and only PVS users holding the access token can call it (PVS-12868, v5.4).

#### 7.6 — in progress (scope may change)
- Alert deletion re-design: deletion runs as a reliable background job for all alert types and sizes, shows "Deletion In Progress", shows a failed status with reason and allows re-trigger, removes all associated data (output, review actions, comments, attachments, assignments, case series, linked reports), hides deleted data everywhere at once, keeps mandatory justification, signal-linkage validation, child deletion options and RBAC, and audits request/completion/failure/re-trigger; scheduled selections show "Unschedule & Delete Alert(s)" instead of "Delete Alert(s)" [BQA Test In-Progress] (PVS-69114).
- Alert Configuration layout: Aggregate configuration shows only Product Selection, Event Selection, Date Range and Options ('Ad-hoc Run' and 'Data Mining Based On') by default, ICR the same with only 'Ad-hoc Run'; all other options (Date Range Type, Evaluate Case Date On, Background/Foreground Query, Product Type etc.) sit under a Hamburger Menu and are added to the page at predefined positions; Advanced Options, Report Section and Alert Schedule collapsed by default; layout driven by the user preference when the user owns the alert [BQA Test In-Progress] (PVS-99209).
- Data Mining Analysis files: a 'Data Mining Analysis' value in the aggregate Generate Analysis dropdown and on review screen menu > Data Analysis, with on-demand 'Generate Data Mining Analysis' covering all PECs and executions to date (incl. master and child alerts); archived versions keep a file with data up to that version; ADMC gets one file per configuration via a 'Generate Data Mining Analysis' checkbox, regenerated on demand and filtered to selected products; not for ICR or PAHA alerts; opened via PVS-PVA SSO [BQA Test In-Progress] (PVS-100253).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- CLONE - To know status of PVA file generation on UI → Backlog (PVS-102459).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| Listing/criteria: Alert Criteria shows the hierarchy level (e.g. Ingredient) of selected products in Alert Information | Changed | PVS-50011 | 6.2 |
| Listing/criteria: '/' is not supported in alert names; after upgrade past executions show only under the new name and its Archived Alerts | Clarified | PVS-81972 | 7.0 |
| Listing/criteria: ADMC view sections are 'View Configuration', 'Configuration Information', 'Configuration Criteria' | Changed | PVS-84083 | 7.0 |
| Configuration form: Enter key is bound to Update and Run, so it saves and executes the alert (intended) | Clarified | PVS-83921 | n/a |
| Configuration form: Update & Run with a changed product shows the 'Updated Alert Configuration' confirmation (OK/Cancel) about PEC History and Activities impact | Changed | PVS-56915 | 7.0 |
| Configuration form: saving/updating an EVDAS configuration does not execute it | Clarified | PVS-99886 | 7.1.2 |
| Configuration form: with pvsignal.multiple.datasource false, alert-level business rules are initialised and the mandatory-rules validator runs only if enabled product rules exist | Clarified | PVS-100828 | 7.1.2 |
| Configuration form: Edit uses the owner's layout preference, Copy uses the copying user's layout (Individual and Aggregate) | Changed | PVS-101029 | 7.5 |
| Product selection: an alert needs a product, product group or study; copy carries productGroupSelection | Clarified | PVS-98734 | n/a |
| Product selection: Multi-Ingredient checked blocks selecting non-multi-ingredient products | Changed | PVS-51897 | 6.1 |
| Product selection: 6.0/6.1 multi-ingredient alerts are not migrated to 6.2 (IDs changed) and must be recreated | Clarified | PVS-73376 | 6.2 |
| Product selection: dictionary display name = TRIM(product_name, formulation, concentration_text, unit joined by spaces) | Clarified | PVS-99303 | n/a |
| Product selection: aggregate execution uses the product group definition current at execution time | Changed | PVS-95333 | 7.1.2; 6.2.3.2 |
| Product selection: the product group must be shared with the alert owner or the alert fails | Clarified | PVS-97966 | n/a |
| Product selection: pre-check blocks running on multiple product groups with different primary assignees | Changed | PVS-55484 | 6.1 |
| Product selection: hierarchy alerts warn when Event Selection hierarchy differs from 'Data Mining based on' | Changed | PVS-85335 | 7.0 |
| Product selection: Include WHO Drugs on upgraded alerts reflects the checkbox; missing drug-record-number level defaults to false | Clarified | PVS-82771 | 6.2.2 |
| Study: hiding the Study option in ICR configuration is configurable; when hidden Product is mandatory (asterisk) | Changed | PVS-36157, PVS-37022 | 5.6.3; 6.0 |
| Study: selecting Study unchecks and disables Limit to Suspect Product | Changed | PVS-37032 | 6.1 |
| Study: Spotfire files are generated for Study-dictionary ICR alerts when generate analysis is selected | Changed | PVS-33920 | 5.6.3 |
| Options: help text says Exclude Follow-Up qualifies on the initial version but outputs latest/as-of data, Exclude Non-valid Cases uses the Non-Valid Cases Query, Include Cases Missed fetches cases missed due to locked/finalized versions | Clarified | PVS-82927 | 7.0 |
| Options: hierarchy-based alerts allow updating the date range to generate past periods | Changed | PVS-90820 | 7.0 |
| Product Type: template child alerts fail if the product type no longer exists in Product Type Configuration; import log warns | Changed | PVS-34040 | 6.0 |
| Queries: Adhoc Data Mining and Product Assignment data mining alerts list only non-parameterized background queries | Changed | PVS-87872 | 7.0 |
| Queries: re-selecting the same background query keeps it attached and applied | Clarified | PVS-89135 | 7.0 |
| Queries: query names with apostrophes/special characters work in PVS alert execution | Changed | PVS-103516 | 7.1.3 |
| Queries: failures caused by a PVR query show a PVR-query-specific error | Changed | PVS-32807 | 6.0 |
| Queries: Advanced Search has Product Group and Event Group checkboxes for product and event fields | Changed | PVS-16708 | 6.0; 5.1.2.4 |
| Queries: batch alert background query qualifies the whole case if any product has a lot number; null-lot products show 'Not Defined' | Clarified | PVS-93652 | n/a |
| Data sources: DMVs are not supported for VigiBase; switching a copied alert to VigiBase clears them | Clarified | PVS-91863 | 6.1.1; 6.1.0.3 |
| Integrated: configuration shows 'Last Executed Date Range (<source>)' per external source | Changed | PVS-53074 | 6.2 |
| Integrated: after execution, edit shows Safety DB range advanced to next period and EVDAS range at latest eRMR period | Changed | PVS-52985 | 6.1 |
| Integrated: master integrated runs refresh FAERS/VAERS/VigiBase child date range and version-as-of date to the latest ETL quarter | Clarified | PVS-100052, PVS-100610 | 7.1.1; 7.1.2; 6.1.1.2; 6.1.1.3 |
| Integrated: EVDAS part requires the product group in EUDRA VW_DICT_GRP_DATA | Clarified | PVS-95720 | n/a |
| Integrated: executed EVDAS-integrated alerts can be moved to master/child with EVDAS data retained | Changed | PVS-46913 | 5.6.3.3 |
| DMV: Year filters on case year of first receipt | Clarified | PVS-97959 | 7.1.2; 6.1.1.2 |
| DMV: with a DMV selected, Datasheet Selection and Foreground Query are visible but disabled (previously hidden and unchecked) | Changed | PVS-101611 | 7.5 |
| DMV: option disabled for hierarchy alerts | Changed | PVS-101923 | 7.5 |
| DMV: any DMV Variable with Adhoc Run unchecked disables Template Alert | Changed | PVS-101938 | 7.6 |
| Sharing: sharing after execution also shares already-generated PVR reports | Changed | PVS-13294 | 6.0 |
| Sharing: no Auto Assign pre-population when a product has more than one assignment | Changed | PVS-82955 | 7.0 |
| Sharing: auto-assigned user/group has full access even if marked read-only | Changed | PVS-89200 | 7.0 |
| Sharing: copy carries Assigned To into Share With; Assigned To cannot be read-only | Clarified | PVS-90831 | 7.0 |
| Access: only Data Mining Runs role holders can execute non-adhoc alerts; copy does not grant run permissions | Clarified | PVS-84180 | 7.1 |
| Access: output access follows the last successful executed configuration | Clarified | PVS-72188 | 6.1.0.1; 6.2.2 |
| Ownership: alert owner/executing user must exist in PV Reports | Clarified | PVS-89922, PVS-91556 | n/a |
| Ownership: import takes the owner from the file; archiving matches name, type and owner (previously the importing user was owner) | Changed | PVS-98764, PVS-86180 | 7.1.1; 7.1.0.2 |
| Hierarchy: rolled-up alert primary assignee is the alphabetically first assigned user | Clarified | PVS-87176 | 7.0 |
| Hierarchy: a deleted product assignment becomes a standalone delinked entry with its history; re-adding starts fresh | Changed | PVS-86979 | 7.0 |
| Hierarchy: owner can access executed hierarchy alert on Aggregate Review even if assigned to another user | Changed | PVS-81052 | 7.0 |
| Hierarchy: View Alert criteria shows excluded alert group information | Changed | PVS-81053 | 7.0 |
| Hierarchy: executed child alert date range equals the hierarchy alert's, derived from updated nextRunDate for LAST_X_MONTHS | Clarified | PVS-97518 | 7.0.1.4 |
| Master-child: import log sheets 'Configurations Created'/'Configurations Updated Successfully'; Unschedule=Yes unschedules and delinks; template edit warns | Changed | PVS-63909 | 6.1 |
| Master-child: sharing a template shows the re-import warning, informational only | Clarified | PVS-96580 | n/a |
| Master-child: Import Configuration help text on Multi-Ingredient values | Changed | PVS-68074 | 6.2 |
| Import: users referenced by username, else 'User/group does not exist' | Clarified | PVS-82894 | n/a |
| Import: child row fails if its product group is not in PVR; never keeps template product details | Clarified | PVS-81173 | 6.1.0.2 |
| Import: duplicate Product Group name with different IDs in the Master Alert Excel fails the master | Clarified | PVS-93662 | n/a |
| Import: ICR import without template preserves existing schedule and date range | Clarified | PVS-85976 | 6.2.2 |
| Master-child: children with master_config_id run only via the master; a child with a future next run date stays Scheduled | Clarified | PVS-95184 | n/a |
| Master-child: one child without valid product assignment fails the whole master execution | Clarified | PVS-97524 | n/a |
| Master-child: Update and Run on a child failed by its master schedules it and shows it In-Progress | Clarified | PVS-97498 | 7.1.1 |
| Master-child: master queue size (PV Admin) limits concurrent master executions | Clarified | PVS-95442 | n/a |
| Master-child: hidden EX_STATUS row with IS_MASTER=1 per master run; failed master marks past master statuses ERROR | Clarified | PVS-95812 | n/a |
| Scheduling: next-run date/time is converted correctly across alert timezone, UTC and user timezone | Clarified | PVS-90209 | 7.1.1 |
| Scheduling: end-of-month adjustment only for monthly schedules; 28-day schedules keep 28 days | Clarified | PVS-99930 | 7.1.1 |
| Scheduling: change a live schedule by unscheduling then rescheduling | Clarified | PVS-99766 | 7.1.3 |
| Execution: ICR parallelism matches the thread limit; failed IDs leave the running queue; no duplicate pickup on restart | Clarified | PVS-82814 | 7.1 |
| Execution: configuration ID in the ICR queue blocks edit/re-run and is always removed on completion or failure | Clarified | PVS-98077 | 7.1.1 |
| Execution: at most 10 EVDAS alerts run concurrently | Clarified | PVS-90236 | 7.0 |
| Execution: FAERS alerts run one at a time, so an integrated alert waits while another FAERS run holds the queue | Clarified | PVS-85263 | n/a |
| Execution: scheduler polling on a long-running FAERS alert is bounded so later scheduled alerts proceed | Changed | PVS-99205 | 7.1.1; 6.1.1.2 |
| Execution: failure at the archiving stage cleans up that run's aggregate rows | Clarified | PVS-82803 | n/a (from 6.1) |
| AWS: Save & Run runs AWS-compatible aggregate alerts on AWS, adhoc and non-adhoc (previously Save & Run ran on DB) | Changed | PVS-89992, PVS-86967 | 7.0 |
| AWS: reports/analysis files as of execution date; no Data Analysis from count hyperlinks; new counts latest versions, cumulative 1900-to-date | Changed | PVS-82815 | 7.0 |
| AWS: hierarchy alerts trigger only after successful INCR ETL | Clarified | PVS-98532 | n/a |
| Pre-checks: alerts stay Scheduled while ETL status is ERROR (independent of health check toggle) or until latest data loads with the Latest Version check | Clarified | PVS-98194, PVS-96520 | n/a |
| Pre-checks: failed boot-time system precheck per data source keeps alerts Scheduled | Clarified | PVS-87167 | n/a |
| Pre-checks: ETL Adapter must run after a new FAERS quarter load or FAERS alerts stay Scheduled | Clarified | PVS-83356, PVS-93174 | n/a |
| Pre-checks: FAERS pre-check scope (FAERS DB, ETL Adapter, MedDRA, PVR metadata, PVS-PVD sync); no history stored | Clarified | PVS-95328 | n/a |
| Administration: search box on all four alert tabs of Alert Administration | Changed | PVS-23293 | 6.0 |
| Administration: Delete Latest Version / Delete All Version disabled when Run Times = 0 | Changed | PVS-26578 | 6.0 |
| Administration: deleted alerts vanish from review once deletion completes; in-progress message meanwhile | Changed | PVS-55049 | 6.1 |
| Retention: signal.timespan.deletion.ondemand.alert sets ad hoc alert retention in days; 0 deletes immediately | Clarified | PVS-94643 | n/a |
| Retention: cleanup job deletes adhoc/batch configurations older than the configured interval | Clarified | PVS-98740 | n/a |
| Adhoc Observation: renamed from 'Ad-Hoc Review' across UI, exports, audit, email and role description | Changed | PVS-90789 | 7.0 |
| Adhoc Observation: details page shows Share With | Changed | PVS-46012 | 6.1 |
| Adhoc Observation: list shows only owned, assigned or shared-with-user/group alerts | Clarified | PVS-86419 | 6.2.0.1 |
| Adhoc Observation: copy carries Assigned To Group and user; one is required | Clarified | PVS-92857 | 6.1.1; 6.1.0.3 |
| Adhoc Observation: any comment update sets Last Modified and logs activity | Clarified | PVS-89109 | 7.0 |
| Adhoc Observation: Notes field is the Comment box | Clarified | PVS-99816 | n/a |
| Adhoc Observation: SIAB warning uses 'substances'; Multi-Substance stays checked | Clarified | PVS-54685 | 6.2 |
| Archived: column-level filters on archived versions of all alert types | Changed | PVS-55163 | 6.2 |
| Archived: unschedule keeps the owner; archived versions stay linked across unschedule/reschedule | Clarified | PVS-99988 | 7.1.1 |
| Carry-forward: open action item retained on re-run; closed one not carried or recreated | Changed | PVS-48911 | 6.2 |
| Analysis files: aggregate PVA status Success only when Interval and Cumulative both succeed; indicator green/red/orange for all/none/some complete | Clarified | PVS-84193, PVS-96544 | 7.1 |
| Analysis files: each source's file in an integrated alert uses that source's executed configuration and date range | Clarified | PVS-96378, PVS-100756 | 7.1.1; 7.1.2; 6.1.1.3 |
| Analysis files: file retrieved by execution identifier, so renamed alerts still open it | Clarified | PVS-97425 | 7.1.1 |
| Analysis files: all case series cases appear in the PVA file (correct VAERS execution ID) | Clarified | PVS-97435 | n/a |
| Analysis files: review-completed exclusions also apply to the interval PVA case series | Clarified | PVS-99857 | 7.1.2 |
| Analysis files: special characters in case numbers sanitised for the FAERS mart | Changed | PVS-58015 | 6.1 |
| Literature: Embase article attachments retained across executions and in archived runs | Clarified | PVS-100173 | 7.1.1 |
| A transient AWS Lambda 409 ("Lambda is initializing your function") from the EBGM score calculation is retried like a 429 throttle instead of failing the aggregate alert execution. | Clarified | PVS-101288 | 7.6 |
| Alert Configuration shows an italic "Other Configured Parameter(s): ..." line under Alert Criteria listing fields hidden by user preference that still hold values (Background Query, Foreground Query, Datasheet(s) Selection); those values are applied to the alert. | Changed | PVS-105235 | 7.6 |
| Product groups sent through the product group API are created in PV Signal; the PVCC RabbitMQ listener no longer rejects the queued message after the API has returned SUCCESS. | Clarified | PVS-105304 | 7.1.3.2 |

#### Regression hotspots
- Master-child and Import Configuration: child/master linkage, product groups in import files and ownership on import repeatedly broke master or child execution (PVS-81173, PVS-93662, PVS-97524, PVS-98764).
- Integrated alerts on external sources: stale date ranges, version-as-of dates and wrong executed configuration per data source (PVS-52985, PVS-100052, PVS-100610, PVS-100756).
- Alerts stuck in Scheduled: ETL, ETL Adapter, system and FAERS pre-checks, and queue sizes account for many "alert not running" reports (PVS-83356, PVS-87167, PVS-95442, PVS-98194).
- Execution queues and concurrency: ICR thread pool, EVDAS and FAERS queues and scheduler polling (PVS-82814, PVS-90236, PVS-98077, PVS-99205).
- PVA/Spotfire files linked to alerts: status aggregation across interval/cumulative and narrative variants, file lookup and case set consistency with the alert (PVS-84193, PVS-96544, PVS-97425, PVS-99857).
- Sharing, ownership and access: output access after re-assignment, owner presence in PVR and adhoc visibility (PVS-72188, PVS-86419, PVS-89922, PVS-91556).
- Copying alerts: fields or permissions not carried or wrongly carried on copy (PVS-84180, PVS-92857, PVS-98734, PVS-91863).
- Scheduling and date-range computation: timezone conversion, month-end adjustment and hierarchy child ranges (PVS-90209, PVS-97518, PVS-99930).

#### Data, DB & legacy-data notes
- Study drug qualification is implemented in the database: new procedure PKG_PVS_ALERT_EXECUTION.P_RESOLVE_STUDY resolves selected products into studies and case series generation changed in the same package; applies only to latest data (PVS-57932, v7.0).
- Event lock date qualification changed PKG_PVS_ALERT_EXECUTION; it applies only to alerts executed after 7.0 (PVS-63971, v7.0).
- Aggregate case qualification is based on the configured product type and drug role combination for counts and scores; DB impact and risk rated High (PVS-19312, v6.0).
- Multi-ingredient support touches DB code wherever dictionary data is selected (aggregate logic uses col5=1/0 for ingredient display and product link, DSS IME/DME calculation updated) (PVS-26628, v6.1); multi-ingredient alerts from 6.0/6.1 must be recreated after 6.2 (PVS-73376).
- JADER field values are stored as JSON in jaderColumns; JADER is off unless enabled in system-level configuration (PVS-15115, v6.1).
- Alert/signal deletion has High DB impact on previous alerts data, categories and comments (PVS-17451, v5.6).
- Product Assignment tables gain the Alert Group field (PVS-71155, v7.0); secondary assignment and roll-up affect the execution flow and caching mechanism (PVS-65830, v7.0).
- VAERS load start/end dates are recorded in the VAERS database during loading and drive the integrated date range (PVS-67898, v6.2).
- New literature fields (Citation, Publication Year) show '-' or empty for legacy articles (PVS-69125, v7.0).
- w/o Narrative options add new DateRangeEnums for Spotfire generation and apply only to newly generated files (PVS-90231, v6.2.3).
- Legacy product selections lacking the DRUG_RECORD_NUMBER_LEVEL key default Include WHO Drugs to false on upgrade (PVS-82771, v6.2.2).
- Master executions write hidden EX_STATUS rows (IS_MASTER=1), which custom SQL reports must filter out (PVS-95812).
- Pre-check rules (PVS-13711) carry a High risk rating for alert execution when ETL is running or PVR is down; the Product Assignment Category option states no negative impact on import, export or execution performance (PVS-86923, v7.0).

---

### 🔍 ICR / Qualitative Review

**Scope:** Individual Case Review (ICR, also called Qualitative) alerts: how cases qualify, the review grid, Case Details, Compare Versions, categories, comments, review history and the Literature Review screen that shares these mechanics.
**Coverage:** 78 delivered stories · 1 7.6 story · 97 behaviour-relevant bugs · releases 2.0–7.2

#### How it works today
An ICR alert runs a case-level qualification against the safety database (or FAERS/VigiBase) for the configured products, date range type and criteria, and lists each qualifying locked case version as one row in the review grid, shown as case number plus significant follow-up number. Reviewers work the grid much as on other review screens: they change disposition, priority and assignment, add categories and comments, filter, sort, save views and export, and badges mark cases as New, Auto Flagged or Due from Previous Period. Each execution carries forward cases still pending review and pulls in cases missed in the previous period, and a case that re-qualifies with a new follow-up is reset to Requires Review. Clicking a case number opens Case Details, a sectioned and admin-configurable view of the qualifying case version with workflow controls, a locked-version dropdown, Compare Versions, attachments, comments, review history and PDF/Word/Excel export. Literature alerts use a separate Literature Review screen with the same review operations.

#### Capabilities and business rules

**Case qualification**
- Only locked or closed case versions qualify (CDR_DATES_LATEST_LOCKED); open, unlocked cases never qualify (PVS-100248, clarification). The locked version of the case is the one used for signal detection (PVS-8933, v4.6.2).
- A case qualifies on its significant lock date: a version qualifies only if its qualifying date falls in the execution date range and the version is marked significant. Non-significant locked versions (locked with no new follow-up) are excluded when the alert runs on the lock date, and an earlier version then has to meet the alert criteria (e.g. Triple Yes, Report Type) in its own data to qualify (PVS-90207, PVS-91861, PVS-98205, clarifications).
- Qualification evaluates the latest case version at execution time: its product must belong to the alert's product family and its lock date must fall in the period; a version with a non-matching product (e.g. Placebo) does not qualify (PVS-96267, clarification).
- A case qualifies only if it was processed into the PVD mart before the alert executed, and only with the product mapping present at that time; cases with null product_name/prod_id_resolved, or mapped by a later ETL, are not picked up by earlier executions (PVS-86845, PVS-82835, clarifications).
- Product group resolution depends on DICT_GRP_RESOLVE; after schema cloning, product groups must be re-created or refreshed or the output is wrong (PVS-95388, clarification).
- With 'Exclude Non-Valid Case' checked, any case with Characteristic 'Invalid Case' is discarded (PVS-94042, clarification).
- Characteristic criteria are evaluated at case level: a background query excluding 'Tracking Only' does not remove a case that also carries another qualifying characteristic (PVS-104341, clarification).
- With Exclude Follow-Up selected, cases qualify on initial receipt date but the output shows the latest case version, so a follow-up number is displayed (PVS-87015, clarification).
- The output holds one row per case number: when Latest Version and Include Cases Missed in Previous Reporting Period qualify different versions of the same case, the output is deduplicated (PVS-99859, v7.1.2).

**Date range types and Event Receipt Date**
- 'Event Receipt Date' is a Date Range Type in ICR alert configuration; new counts of all types consider events reported in the current reporting period, and for aggregate alerts this applies to Safety DB only (PVS-13254, v5.2.1).
- A backend configuration sets the new-event criterion as Event receipt date, Event seriousness date, Event Death date, or an OR combination; default is Event receipt date (PVS-13254, v5.2.1).
- Significant change includes a new event since the last alert output, a non-serious event becoming serious, and addition of seriousness criterion Death or a fatal outcome (PVS-13254, v5.2.1).
- A further date range type (AE Receipt Date) qualifies a case exclusively on Event Receipt Date: at least one event with receipt date in range, independent of case receipt date; qualification uses the PVR ERD case qualification framework instead of the PVS one (PVS-95629, v6.2.3). Environments below 6.2.3 still use the older case receipt date plus ERD logic (PVS-99277, clarification).
- With AE Receipt Date: 'Include Non-Significant FUP' is disabled/greyed out; the option is shown for Adhoc, Aggregate Report and Case Series configurations; for integrated alerts it applies only to the Safety DB (PVS-95629, v6.2.3).
- With AE Receipt Date, Query level Case prints all adverse events of the case, while Event Level prints only the events whose receipt date is within the date range; Case Details still shows all events of that case version (PVS-95629, v6.2.3).
- 'Include Cases Missed from Previous Reporting Period' under Event Receipt Date qualifies the case on case lock date and then filters by event lock date, so only events locked in the reference period qualify (PVS-95629, v6.2.3). A case qualifies only if it contains the PTs selected in the alert and its Event Lock Date is within the execution date range (PVS-83986, clarification).

**Products, WHO Drugs and drug roles**
- Product Name in the ICR grid shows the alert's product of interest, not the primary product; with several matching products the first match is shown; the same applies on aggregate drilldown (PVS-11170, v5.1).
- For alerts configured with the Study option, Product Name shows the product selected from the product dictionary, or the product(s) linked to the selected study number when the alert was configured by study only (PVS-26549, v6.0; PVS-36066, v7.0).
- For PVCM non-company products, Product Name shows the resolved product name, not <UNCODED> (PVS-32935, v6.0).
- 'Include WHO Drugs' checkbox (Safety source only) sits in the product dictionary beside Multi-Substance, unchecked by default; when checked a 'Drug Record Number' field appears in the selected section (PVS-59129, v6.2).
- The selected product hierarchy (including product groups and multi-ingredient values) is resolved to ingredients and then to WHODD drug record numbers; execution fetches cases by company products and by the resolved drug record numbers, respecting 'Limit to Suspect Products', runs the normal qualification, and outputs the union (PVS-59129, v6.2). Drug-record-number qualification includes a case whether its product is company or non-company (PVS-73182, v6.2).
- A case with both company and non-company products of interest is treated as a company product case; a case qualified solely on a non-company product shows the case product name (or reported name / selected product of interest) and 'U' of SUR = '-' (PVS-59129, v6.2).
- WHO drug fields are included in the export criteria sheet, and reporting and analysis file generation is supported for WHO drugs (PVS-59129, v6.2).
- With 'Limit to Suspect' checked, roles Similar Device, Drug Not Administered and Suspect Drug Interacting are treated as Suspect and qualify, following the PVR case qualification rule (PVS-100740, v7.1.1; this supersedes PVS-72228 in v6.1, which stated only Suspect and Interacting qualified and excluded Similar Device and Drug Not Administered).

**Case version and follow-up number**
- The Case(f/u#) column shows the case number followed by its significant follow-up number (0 for initial); Case Details shows 'Case Number (F/u#n)' and its version dropdown lists follow-up numbers (PVS-2293, v4.0).
- Initial/F-U takes one of two values: Initial when the version is the initial version, otherwise F/U. In ICR and Aggregate case series the determination uses Date_Locked, falling back to Date_Archived when the lock date is empty (NVL(DATE_LOCKED, DATE_ARCHIVED)), so cases closed without locking are handled (PVS-33870, v5.6.3; PVS-37017, v6.0; PVS-2293, v4.0).
- Version labels follow the source system (ARISg: Initial, Version2...; Argus: Initial, Follow-Up1...) (PVS-11523, v5.2), and PVS versioning display on alert details, case details and aggregate drilldown was aligned for ArisG (PVS-13283, v5.4).
- On LSMV sources (IS_SOURCE_LSMV) the mart case number already carries the follow-up, so the ICR shows it once (PVS-104410, v7.1.3.1).
- The follow-up number is included in exported output (PVS-13283, v5.4).

**New, carried-forward and missed cases**
- Badges next to the context menu: 'New' (first appearance, including previously missed cases), 'Auto Flagged' (updated by business rules) and 'Due from Previous Period' (pending review from a prior period); no flag for follow-up cases; New and Auto Flagged use the quantitative alert colours; badges apply to on-demand too and are filterable through a 'Flags' advanced-filter field, comma-separated when several apply (PVS-8933, v4.6.2).
- Cases pending review in previous periods are included in the current output, as are cases missed earlier (initial receipt date in a prior period, locked date in the current period) (PVS-8933, v4.6.2).
- Excel export can include cases from all prior versions of the alert for cumulative review (PVS-8933, v4.6.2).
- Due In for carried-forward cases comes from the last successful execution's case history; data written by a failed execution is ignored, and newly identified cases get a fresh due date (PVS-85184, v6.2.2).
- When an execution fails after archiving, migrated data is rolled back so the next run still finds the previous cases to carry forward; when it fails after business rules, case history IS_LATEST is reverted; the rollback restores the correct latest CaseHistory record (PVS-85201, PVS-93763, clarifications; PVS-99266, v7.1.2).
- When a case returns to Requires Review for a new date range, Due In is reset and recalculated for the new period (PVS-99266, v7.1.2).
- When a case with a new follow-up re-qualifies, its disposition resets to Requires Review with a reset entry in case history; earlier history entries keep their original follow-up number (PVS-99452, v7.1.0.2).

**Review grid columns and fields**
- Columns can be added and removed. Defaults: Alert Name, Case (f/u#), Initial Receipt Date, Product, PT, Listedness, Outcome, Seriousness; optional: Suspect Products, Con Med, Report Type, HCP, Country, Age Group, Gender, +ve Rechallenge, Locked Date, Death (PVS-988, v3.0).
- 'Detailed View' checkbox adds Narratives, All Suspect Products, All PTs and All Conmeds as row-span columns fitted to the screen, with a page break per case (PVS-3407, v4.0). All Suspect Products shows the product name (not the generic name), consistent with Case Details (PVS-15902, v6.0).
- FDA-specific columns: 'Case Type' (Expedited (15-Day), Periodic, Direct, Expedited (5-Day), Periodic (30-Day), Expedited (7-Day)), Completeness Score, Primary IND, Application (NDA/BLA/ANDA), Compounding Flag, Medication Error PTs (also in Detailed View, based on Medication Errors Broad SMQ) and Age; each sortable, searchable in Advanced Filter and exportable (PVS-7364, v4.6).
- 'Submitter' (CSENDERINFO SENDERORGANIZATION) is an optional column on Qualitative review, movable to primary and saveable in a view, sortable, filterable and exportable, and available in on-demand (not default) and Quantitative case series (PVS-7690, v4.6).
- Additional fields such as Indication of product of interest, Event Outcome and Cause of Death are in the grid and Detailed View, with primary fields placed after Serious, and available in filters (PVS-11170, v5.1).
- Optional Safety DB fields: Generic Name (Suspect) (comma-separated suspect names), Case Creation Date and Date Of Birth (DD-Mon-YYYY), Event Onset Date (onset of the first event), Pregnancy and Medically Confirmed (Yes/No per PVD flags), All PTs - Outcome (outcomes of all events concatenated); available in standard ICR, Adhoc alerts, aggregate case series and dashboard with advanced filter, sorting, column filtering and export; populated for old and archived alerts on upgrade (PVS-13283, v5.4).
- 'Event Receipt Date' and 'Event Locked Date' are OOB optional fields in the ICR grid and Case Series with all standard grid features; values follow the primary PT in the ICR grid and the event of interest in case series; Event Receipt Date maps to source C_AE_IDENTIFICATION_FU.DATE_AE_RECEIPT and is not calculated (PVS-65818, v7.0; PVS-94800, v7.0).
- Case Outcome is hidden on the ICR screen only in SIAB environments; in non-SIAB environments it is in field selection and populated (PVS-99168, v7.1.1; narrows PVS-75890 in v7.0, which removed it for PVCM/SIAB setups).
- 'Death Cause - All' shows '-' when no reported or coded cause of death exists (PVS-56998, v6.1).
- 'Unique ... All' fields (Unique Suspect Product All, All Suspect Unique PAIs, Unique Concomitant Product All) show comma-separated values, and 'Unique Reported Product Name All' includes both suspect and concomitant products (PVS-77233, PVS-77234, client patch).
- The Justification column shows the justification together with the associated signal name whether the case is dispositioned to one or several signals (PVS-95795, v7.1.1).
- ICR Field Selection shows all OOB fields by default; client-specific (e.g. EMA) fields stay hidden unless configured for that client (PVS-98120, clarification).
- Additional qualitative fields (All Conmeds, All Suspect/Interacting, Study Type etc.) appear in Case Series only when pvsignal.additional.qualitative.fields is enabled and the RPT fields exist in RPT_FIELD_BASE for the client (PVS-97386, clarification).

**Sorting, filtering and multi-value display**
- Multi-value fields in the ICR grid and Detailed View, including Therapy Dates, list values numbered (1., 2., ...) for ICR and aggregate alerts (PVS-17771, v6.0).
- Sorting is supported on All PTs, +ve rechallenge, Signal, Age Group, All Suspect Product, All PTs (SUR), HCP, Dose Details, Report Type, Primary Suspect Product and Country (PVS-23982, v6.0).
- Indication sorts as a CLOB/large-text column (normalised, case-insensitive on the first 4000 characters), so multi-level sorts order correctly (PVS-101540, v7.1.3).
- Case series sort on Rechallenge / Reaction Recurred is alphabetical on the description text, ignoring the stored numeric code prefix (PVS-96431, v7.1.1).
- The Assigned To column filter accepts a single assigned value, user or user group (PVS-96974, v7.1).
- Narrative in the aggregate alert case series is filterable on its decrypted content although stored encrypted (PVS-96788, v7.1 / v7.0.1.2).

**Advanced filter**
- A pencil icon on Case(f/u) and PT opens a Paste/Import Values popup (manual paste or Excel import), as in PVR Query Configuration; also available on the case series drilldown from Aggregate alerts (PVS-7516, v5.1).
- A 'Case Series' option lists case series from ICR and PVR with owner name and filters the alert by it; a case series copied from a Spotfire report can be filtered through a Temporary View (PVS-7516, v5.1).
- Imported case numbers not present in the alert output raise a validation message, as in PVR (PVS-7516, v5.1).

**Saved views**
- Save and Save As store the current filters, sorting and selected columns; Save prompts for a name only for an unsaved view and otherwise updates silently; Save As always creates a new view; names are unique per page (PVS-2116, v4.0).
- Views are specific to the user and to the screen type (case series, Quantitative, EVDAS); other users' views are not shown (PVS-2116, PVS-2117, v4.0).
- The view dropdown is labelled 'View' (renamed from 'Choose View' by PVS-3587, v4.0) and has an edit icon (PVS-2117, v4.0).
- The edit popup has View Name, Default View checkbox, Delete View, Update and Cancel; the Default View is applied at page load per alert type; deleting the open view reverts to the system default view (PVS-2118, v4.0).

**Listedness and SUR**
- Listedness for a product-event combination follows the configured data sheet; Core data sheet is the default, other data sheets via backend configuration (PVS-11170, v5.1).
- A third listedness configuration derives the 'U' flag of SUR from the datasheet(s) assessed on the case in PVCM, using a system-level datasheet priority and resolving child datasheets through the parent-child link; with a single datasheet selected its listedness is used; it also applies to ARISg/Argus when several datasheets are assessed; options 1 and 2 are unchanged and 'U' stays Y/N/U/- (PVS-19162, v6.0).
- For non-PVCM sources the SUR 'U' calculation does not require an activated datasheet (PVS-38665, v6.0).
- Case Details listedness for a product shows only Listed, Unlisted or blank (PVS-36191, v6.0).
- On LSMV the ICR Listedness column is case-level CASE_LABELNESS_DESC, which LSMV does not populate, so it can be blank by design (PVS-104410, v7.1.3.1).

**Case Details: opening, navigation and actions**
- Clicking a case number opens Case Details; clicking aggregate case counts opens a case list from which a case number opens Case Details (PVS-9, v2.0).
- Every section has a tree-view entry: a click navigates to it, a double-click collapses it; the complete case downloads as PDF, Word or Excel (PVS-2114, v4.0).
- Generate CIOMS is available when PV Reports integration is enabled (PVS-2114, v4.0); when caseInfo.generateCioms.enabled is false it is hidden on both Case Details and Compare Versions (PVS-88588, v7.0).
- Attachments, Workflow Management, Action Management, Comments and History are in the tree view and work as on the Qualitative Review screen (PVS-2143, v4.0).
- Workflow Management sits at the top of Case Details with disposition and priority icons and an Assigned To dropdown for inline changes (PVS-3598, v4.0).
- The version dropdown lists only locked case versions and defaults to the version shown on the review screen; selecting one refreshes the case data, while Attachments, Workflow, Actions, Comments and History always show the latest information (PVS-2144, v4.0).
- A 'Linked Case Series' icon beside the version dropdown opens 'Linked Case Series for <Case Number>', listing Case Series Name (hyperlink), Product, Description, Criteria and Last Executed (PVS-2145, v4.0).
- Next/Previous buttons move through the cases of the originating grid and are enabled only when further cases exist; available from Qualitative Review, Quantitative drilldown, signal management drilldown and dashboard/inbox navigation (PVS-6559, v4.5).
- Case Details shows the data of the case version that qualified in the alert; the narrative comes from C_SUMMARY (CASE_NARRATIVE, SENDER_COMMENTS) of that version (PVS-91016, clarification). Narrative text can be zoomed in and out (PVS-11523, v5.2).
- Case Details opens from ICR alerts even when the alert owner is disabled or in no workflow group (PVS-89164, v7.0; PVS-96253 in v6.2.3 had described the owner's workflow group as a prerequisite).
- Case Details opened from PVA/PVR (outside the alert) shows Workflow and Category Management when enabled and the user has PVS access; Disposition To lists only 'Validation Confirmed' dispositions, multiple signals can be added, an Other Signals section lists linked signals, and PVS-only sections such as Attachments are hidden (PVS-99871, v7.1.1 / v7.1.0.2).
- The Parent-Child Link field supports WWID-based linkage (PVS-65892, v7.0).

**Case Details: sections and configuration**
- Standard sections include Study Information, Literature Information, Pregnancy Information, Case References and Patient Information; FDA-specific sections Additional Case Information, Product Reference Information and Reporter Information are hidden by default and enabled by configuration; a section appears only when at least one of its fields has data; columns that do not fit one table are stacked; sections are collapsible, in the tree menu and available from on-demand, quantitative case series and EVDAS WWID views; exports match the screen (PVS-6824, v4.6).
- The Case References section is shown only for the FDA (regulatory authority) source and its ETL calculations run only for FDA (PVS-55604, v6.1; changed from the standard section of PVS-6824, v4.6).
- The 'Duplicate Case' reference type lists all duplicates of the current case with hyperlinks, marks the master with (M) (no marker when the current case is the master), and opening a duplicate makes it current (PVS-7534, v4.6). Since PVS-55604 (v6.1) the Case References section itself is FDA-only.
- FDA layout: Sender Organization and Compound Outsrc Facility 503B? under Additional Case Information; for FDA configuration the abbreviated narrative shows Reporter Comment and Sender Comment on separate lines; Time to Onset (days) is in Event Information; 'Cross-Reference IND' is labelled 'Cross-Reported IND'; sections follow a fixed order and empty ones are not shown (PVS-7691, v4.6).
- FDA-specific case fields are hidden on Case Details when custom.qualitative.fields.enabled is disabled (PVS-99325, v7.1.1).
- Primary IND appears after the case number in the health authority case detail format only and is not visible OOB (PVS-9439, v5.0).
- Admin configuration can permanently show or hide any section, including PVS-specific Workflow Management, Categories, Action Items, Attachment, Review History and Comments; a disabled section is hidden in the UI and every export format (PVS-79047, v7.0.1).
- Field-level dynamic visibility: when enabled, a field without data is hidden on Case Details and exports, and a section can be hidden when its base fields are not populated; when disabled, current behaviour applies; field width, hyperlink and export layout are configurable; Safety DB only; OOB configuration unchanged; multi-tab case form export still shows cumulative fields (PVS-79047, v7.0.1).
- Free text fields display as plain text, not hyperlinks (PVS-85301, v7.0).
- 'Trimester of Exposure' is hidden from Pregnancy Information because no source mapping exists (PVS-31077, v6.0).
- The Time-to-Onset and Rechallenge matrix section excludes records where both TTO and rechallenge are null, which removes duplicate rows (PVS-97284, v7.0.1.4).
- OOB Frequency maps to C_DRUG_DOSAGE.DOSE_FREQUENCY_UNIT_DESC (unit only); showing dose value with unit needs a client-specific field mapping (PVS-99366, clarification).
- Brand Name maps to C_DEVICE_IDENTIFICATION_FU.BRAND_NAME and Common Device Name to C_DEVICE_IDENTIFICATION_FU.COMMON_DEVICE_NAME, for SIAB and non-SIAB (PVS-55489, v6.1).

**Case Details: field logic**
- Time To Onset is never shown negative: when Dose Start Date is later than AE Start Date, 'Time To Onset (Days)' displays '-' (blank) and null is stored in the backend; this applies on Case Series, Case Details (Product Event Matrix / Product Events Details), the ICR page, Dashboard and all related exports, for standard and hierarchy alerts, Argus and PVCM, and to PVR output and TTO from First/Second Dose (PVCM); only newly generated alerts and case series use it (PVS-64951, v7.0).
- Case Seriousness shows 'Yes' if the case is serious, 'No' otherwise and '-' when no information exists (PVS-56924, v6.1). Where seriousness criteria are listed, only criteria whose flag equals 1 appear, without stray commas (PVS-42048, v6.1).
- Age 0 (newborn) is a valid value shown as 0 in case series and Case Details; '-' only when age is missing (PVS-86093, v6.2.2).
- Cause of Death is blank when the case has no cause-of-death data, with no delimiters (PVS-86200, v6.1.1); Case Details shows reported/coded causes and autopsy causes in separate fields (PVS-56998, v6.1).
- Medical History is empty, with no default text, when both Current Condition and Medical Condition are null (PVS-94864, v7.0).
- Event Receipt Date displays as DD-MON-YYYY like other dates (PVS-96595, v6.2.3).
- Causality fields are labelled 'Company Causality' and 'Reporter Causality' OOB (PVS-9439, v5.0) and display as '<Source> - <Result>'; in PVCM setups Device Association is treated as a company causality on Case Details and PVA (PVS-87959, v7.0).

**Compare Versions**
- Any two case versions can be compared inline from an icon before the follow-up dropdown; the default compares the latest version with the last reviewed one, for ICR alerts and aggregate drilldowns; 'Case Difference' is renamed 'Compare Versions' and the separate narrative difference button is removed (PVS-11523, v5.2; replaces the Case Difference / Narrative Difference of PVS-2114, v4.0).
- Colours: added content green, changed old value red strikethrough with the new value in green, removed content red strikethrough, unchanged black (PVS-11523, v5.2).
- Updated values appear beside the struck-through old value in the same row; unchanged values are shown once; changed multi-row sections (Device Problems, Past Drug History, Tests, Narrative) strike the old value and show the new one in green; Event Receipt Date is DD-MMM-YYYY (PVS-86880, v7.0; PVS-90925, v7.1).
- Free-text sections (IS_FULL_TEXT), such as Case Narrative, show the complete text and highlight only new or changed text, using an LCS-based line diff (PVS-67079, v6.2; PVS-99939, v7.1.1 / v6.2.3.1; PVS-99634, v7.1.1 / v7.0.1.6).
- A PT change on the same event REC_NUM across versions is treated as new information and adds a new row (PVS-95807, clarification).

**Combination and co-packaged products**
- 'Combo Flag' (Yes/No) is the last field of Case Information and a column in the ICR grid; Yes means both drugs and devices are present; when Yes, 'Device Information' (stacked columns) and 'Device Problems' sections appear after Product Information (PVS-7531, v5.0).
- A PVD flag identifies co-packaged product cases alongside the combo flag (SIAB); co-packaged cases involving devices show Device Information and Device Problems like single-entity combo cases (PVS-72132, v7.0).
- 'Co-Packaged Products' appears in the Case Details General section after Combo Flag (included in comparison, case details export and case form export) and as an optional Yes/No field in the ICR grid and case series with column filtering, sorting, CFM label update, advanced filter and export (PVS-72132, v7.0).
- The combination flag covers device pairings beyond Drug-Device, such as Vaccine-Device and Biological-Device, as configured in PV Admin (PVS-72132, v7.0).
- For PVCM data, Product Code in Device Problems is populated from C_PROD_IDENTIFICATION.PRODUCT_ID (PVS-37096, v6.0).

**PVCM-specific labels and free text**
- ICR grid labels for PVCM: Primary Suspect Product is 'Primary Product Name' and Locked Date is 'Case Finalization Date', reflected in advanced filters and existing views; Case Details labels: Name under Study is 'Study Name', Reported Reaction 'Reported Event', Lab Data Result 'Result (Value)', Assessment 'Result (Assessment)' (PVS-26524, v6.0).
- Free-text product strength (up to 1000 characters) displays for coded and uncoded products with Strength Units hidden by default; free-text route (up to 60 characters) or dropdown values display, and free-text route cases group under Not Defined when Route is a data mining variable (PVS-26524, v6.0; PVS-44842, v6.1).
- Company Causality, Reporter Causality, Product Strength, Dosage Form and Route use the standard dropdown value if present, otherwise the free text, displayed in full up to the PVCM-PVD maximum; Generic Name comes from the PV Admin product configuration populated in PVCM; if the Product Event Relatedness Source is free text only, causality is not applicable unless the calculated field supports it (PVS-44842, v6.1).
- ICR grid labels use a '- All' suffix (Case Category - All, Indication - All, etc.) across grid, filters, export, case series and archive/adhoc; Indication shows the coded term, else the reported term; Case Details uses 'Study Medication Type' (PVS-41873, v6.1).
- Case Details 'Case Category - All' uses the same calculated field as the ICR grid (CDR_CLOB_ALL.CHARACTERISTIC_ALL) (PVS-46681, v6.1).
- Case Details labels 'Daily Dose with Units', 'Concomitant Products-All' and 'Event Preferred Term with Outcome-All'; Patient ID no longer falls back to patient initials (PVS-47993, v6.1).
- The positive rechallenge column header is 'Rechallenge' in ICR, Adhoc ICR, Aggregate case series and Adhoc Aggregate case series (PVS-57083, v6.2).
- Pregnancy Information label is 'Gestation Period at Earliest AE Onset' (PVS-58141, v7.0).
- Subject No. is hidden in the Study section (PVS-36967, v6.0); Patient Medical History has a 'Continuing' field (Yes/No/-) next to Medical Condition (PVS-44809, v6.1).

**VigiBase and FAERS**
- VigiBase cases open Case Details on a FAERS-style template with multiple product/event records, tree structure and '-' where a field does not apply; Next/Previous work as for safety DB and the data source name is shown (PVS-15000, v5.5).
- HCP is renamed 'Reporter Type', mapped to Notifier Type for VigiBase and to Occupation for FAERS; Core Listedness and IB Listedness are '-' for FAERS (PVS-15000, v5.5).

**Categories (formerly Tags)**
- Free-text tags, several per case or PEC, can be typed or picked from existing values in Qualitative Review, Case Series and Quantitative review; add/remove is activity-logged; clicking a tag opens all cases across alerts with that tag, where bulk update works; tags can be deleted from the system (PVS-2211, v4.0). Tags became Categories with Sub-categories in v4.7 (PVS-8198).
- Global categories appear on every alert containing the case, marked with a globe icon; alert-specific ones only in the current alert; both are stored centrally and shared with PVR and Spotfire; Qualitative business rules can set Global tags; categories are included in Excel/PDF/Word exports (PVS-3599, v4.0).
- The Categories popup allows adding a category or sub-category not yet configured, has an 'Alert specific' checkbox (unchecked by default), a 'Private' checkbox (unchecked by default, shown only when private categories are enabled in the backend), a cross icon to deselect a sub-category and an edit icon per row (PVS-8198, v4.7).
- Private categories (global or alert-specific) in qualitative, quantitative and literature reviews are visible only to the user who added them, including when the same case, PEC or article appears in another alert; sub-categories work for private categories too (PVS-8337, v4.7).
- Categories are versioned per case version for global, alert-specific and private categories: changes on the latest version do not affect prior versions; a category added to a prior version from another alert propagates to the latest; archived alerts are view-only for categories; PVR case series show categories at case-version level (PVS-10303, v4.7.1).
- Selecting several cases (ICR) or PECs (aggregate) and clicking the Categories icon shows the categories common to all; after saving, an 'Apply to All' popup offers Current Case or Selected Cases; history and activity reflect the change per case; categories can also be viewed and updated from Case Details (PVS-13291, v5.2).
- A success message appears on adding or deleting a single case category; bulk deletion shows 'Categories deleted successfully' (PVS-39018, v6.1).
- Categories are read from the codelist identified by mart.codeValue.tags.value, which must hold the client-specific code value (not the default 1) for pre-upgrade and free-text categories to work (PVS-98646, clarification).

**Comments**
- Case comments are global by default, stored as large text (CLOB, up to 32000 characters); a comment on a case version propagates to the same version in other alerts and from prior versions to the latest, never backwards; comments can be edited from alert detail, Case Details and aggregate case series (archived alerts included) and fully removed from the latest version (PVS-11216, v5.1).
- A Comments History popup shows Alert Name, Case(f/u#), Old and New comment, Modified By and Date in the user's timezone, with an ellipsis after 3 lines; the comment icon shows in every alert containing the case and comments are exported with the alert (PVS-11216, v5.1).
- Case Comment is available in the PVR Query module for filtering alert output, and Signal Case Comment in report templates (PVS-11216, v5.1).
- A flag controls case comments: Yes allows adding comments; No hides the comment option from the context menu, column selector, export, advanced filter and Case Details, without affecting existing views (PVS-63960, v6.2).
- Private comments, enabled from the backend for ICR, aggregate and ad-hoc alerts, add a 'Private' checkbox (unchecked by default) to the comment popup; a private comment is visible only to its author (PVS-71219, v7.0.1).
- Draft comments are saved per user, kept across logout for the alert lifecycle and cleared when the alert is re-executed; they appear only in the comment text area, not on the detail page, export or comment log; the minimize option with amber bubble applies to aggregate alerts (PVS-71219, v7.0.1).
- Propagated comments in grey with an asterisk apply only to aggregate alerts, not to ICR alerts (PVS-99787, clarification).

**Review history and activities**
- Review history is kept per alert and case, never carried to another alert with the same case or product; 'Review History for Current Product' shows the current alert and 'Review History for Other Suspect Products/Alerts' shows other alerts with alert-name hyperlinks opening in a new tab; history covers workflow state, disposition, priority, assignment and tags, and export includes both sections (PVS-3366, v4.0).
- Tag (category) additions and removals on a case or PEC are recorded in its history, under current-product or other-suspect-products history as applicable, for qualitative and quantitative alerts (PVS-2793, v4.0).
- A case history record created for a follow-up or reset carries the actual event time; only case data, disposition and notes are inherited from the previous record (PVS-92694, v7.0).
- The attachment Description is captured in the Activities entry for attachment addition (PVS-59126, v6.1).

**Case series, PVR and Spotfire**
- PV Signal and PV Reports share a case series schema: case series saved in PVS are available in PVR, tags applied in either application are visible in the other, audit logs are common and tagged case series can be exported from PVR (PVS-3409, v4.0).
- PVR and Spotfire case series stay in sync with the qualitative alert case series (PVS-8933, v4.6.2).
- A case series opens whenever New/Cumulative counts exist; comma-delimited Cause of Death values parse regardless of spacing and the value limit was increased (PVS-97296, v7.1.1 / v7.0.1.4).

**Adhoc ICR**
- Every executed ICR alert checked as Adhoc appears on the Individual Case Adhoc Review screen, whether or not a report template or Generate Analysis is configured (PVS-99764, v7.1.2).

**Literature Review**
- 'Literature Review' under Triggered Alerts lists literature results assigned to the logged-in user or their groups; default columns: Priority, Action, Article ID, Tags, Alert Name, Title (hyperlink to PubMed), Authors, Publication Date, Disposition, Signal, Assigned To; Product Name and Event Name are optional (PVS-3607, v4.0).
- An 'Abstract View' checkbox shows the abstract for all articles; disposition, assignment, action items, priority, comments, bulk update, filters, advanced filters, sorting and export work as on qualitative review; Save View, Save Case Series and Add Cases are not available; operations are audited and the assignee is notified (PVS-3607, v4.0).
- The attachment icon is shown only when the attachment was added in the latest alert version, by design for performance (PVS-38938, v6.1).
- Publication Year and Citation on the Literature alert details screen, and Article Count and Date Range on the Literature review screen, are sortable (PVS-83871, PVS-83961, v7.0).
- Comments can be added to articles in archived Embase alert versions as in live alerts (PVS-97928, v7.1.1).
- Articles with certain review-completed dispositions (e.g. Safety Topic) keep that disposition in later Embase runs, per PVS-94578 (PVS-98930, clarification).

**Stories on delivered fixVersions still open in Jira** (not confirmed as live behaviour)
- Back button on the Qualitative Alert screen to return from the tagged-cases view [Open] (PVS-2392, v6.5).
- Highlight pregnancy cases during Qualitative review [Open] (PVS-3219, v6.5); Study Protocol and Indication in the default ICSR view [Open] (PVS-3228, v6.5); submission information (PSURs and other aggregate reports) in the ICSR view [Open] (PVS-3229, v6.5).
- Customer-specific code for case follow-up logic [Open] (PVS-3241, v6.5).
- Save selected cases from Qualitative Review or Quantitative drilldown as a new named case series [Open] (PVS-3376, v6.5).
- Tags column in Product Event Information on Case Details, PE tags always global [Product Owner Reviewed] (PVS-3617, v6.5).
- Reported/Determined Causality Source and Method in the ICSR view [Open] (PVS-4353, v6.5); 'Add from DMS' for Documentum/SharePoint attachments [Open] (PVS-4356, v6.5); combination-product fields in case difference [Open] (PVS-4819, v6.5).
- Age Group column to become Age in Years [Open] (PVS-5819, v4.1.1).
- Categories section in Case Details [Ready for Design Development] (PVS-6131, v6.5); categories per section in Case Details with 'Workflow and Categories Management' label [Open] (PVS-13249, v6.5). Category view/update from Case Details itself is delivered by PVS-13291 (v5.2).
- Drug type 'Interacting' in Case Details [Open] (PVS-6150, v6.5); optional fields Indication(s), Primary Indication, Event listedness, Lot Number, SUSAR [Open] (PVS-6540, v6.5); 'Observed Study Type' column and Report type filter value [Open] (PVS-9477, v6.5); Date of Birth and Event Onset Date on the ICR listing [Open] (PVS-12408, v6.5; both fields are delivered as optional columns by PVS-13283, v5.4).
- Configurable Case Details framework without static SQL [Open] (PVS-8316, v6.5); all E2B (R3) fields in Case Details [Open] (PVS-8652, v6.5).
- Block adding a category already on the case [Open] (PVS-9504, v6.5); restrict manual category addition to business users [Open] (PVS-10806, v6.5).
- Product-event level categories with 'Categorize at Product-Event level' checkbox and separate export tab [Ready For Product Owner's Review] (PVS-11516, v6.5); 'Apply To All Cases' checkbox in the ICR Category popup, applying categories (not subcategories) to all applicable cases [Ready For Product Owner's Review] (PVS-14292, v6.5).
- PVR query fields 'Signal Category Product' and 'Signal Category Event' for ICR alerts [Open] (PVS-12553, v6.5).
- Case scoring in PV Signal [Open] (PVS-15065, v6.5).
- LSMV/ARISg: show case number as stored with AE version instead of the significant counter, backend keeps PVD versions [Open] (PVS-32729, v7.2).
- FAERS case details refactor per mapping sheet [Open] (PVS-50866, v7.2); configurable ICR grid (add, enable/disable fields, update logic) [Open] (PVS-55936, v7.2).

#### 7.6 — in progress (scope may change)
- Flexible Case Series (7.5/7.6, Safety DB): ICR grid and aggregate case series fields come from the PVS Case Series template in PVR; adding, removing or relabelling a template field shows in PVS on page refresh with no restart, across grid headers, filters, views and exports; users can hide fields [BQA Test In-Progress] (PVS-98101).
- Flexible Case Series filtering: Advanced Filter shows only template fields, with filter options by field type (date-range picker for dates; contains, equals, starts with for text); fields removed from the template are dropped from the System View and unlinked from existing views and Advanced Filters without breaking export; Due In, Assigned To and Disposition stay fixed; the 'AI Proposed Disposition' column (PVS-98943) respects the template [BQA Test In-Progress] (PVS-98101).
- Flexible Case Series storage: new nullable jsonb columns CASE_DATA_JSON and FORMATTED_CLOB_DATA_JSON on SINGLE_CASE_ALERT, ARCHIVED_SINGLE_CASE_ALERT and SINGLE_ON_DEMAND_ALERT; grid columns derive from the PVR template via pvrTemplateId [BQA Test In-Progress] (PVS-98101).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- Case Completeness → Backlog (PVS-99799).
- Unable to identify RxL case completeness score in a case series → Backlog (PVS-99870).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| **Qualification:** only locked/closed case versions (CDR_DATES_LATEST_LOCKED) qualify; open cases never do | Clarified | PVS-100248 | n/a (99) |
| **Qualification:** on a lock-date run, non-significant locked versions are excluded; an earlier version qualifies only if it meets the criteria (e.g. Triple Yes, Report Type) itself | Clarified | PVS-90207, PVS-91861 | n/a |
| **Qualification:** a version qualifies only if its follow-up qualifying date is in the execution range AND it is marked significant | Clarified | PVS-98205 | n/a |
| **Qualification:** the latest version at execution must have a product in the alert's product family and a lock date in the period | Clarified | PVS-96267 | n/a |
| **Qualification:** case must be in the PVD mart before execution; product mapping at execution time is used and cases with null product_name/prod_id_resolved do not qualify | Clarified | PVS-86845, PVS-82835 | n/a |
| **Qualification:** product group resolution uses DICT_GRP_RESOLVE; refresh groups after schema cloning | Clarified | PVS-95388 | n/a |
| **Qualification:** 'Exclude Non-Valid Case' discards cases with Characteristic 'Invalid Case' | Clarified | PVS-94042 | n/a |
| **Qualification:** characteristic criteria are evaluated at case level; excluding 'Tracking Only' does not remove a case with another qualifying characteristic | Clarified | PVS-104341 | n/a |
| **Qualification:** with Exclude Follow-Up, cases qualify on initial receipt date but the latest version is displayed | Clarified | PVS-87015 | n/a |
| **Qualification:** case must contain the selected PTs and have its Event Lock Date in the execution range | Clarified | PVS-83986 | n/a |
| **Qualification:** exclusive Event Receipt Date qualification exists from 6.2.3 (PVS-95629); older environments use CRD plus ERD logic | Clarified | PVS-99277 | n/a |
| **Qualification:** one row per case number when Latest Version and missed-period logic qualify different versions | Clarified | PVS-99859 | 7.1.2 |
| **Qualification:** with 'Limit to Suspect', Similar Device, Drug Not Administered and Suspect Drug Interacting count as Suspect (changed by PVS-100740 in v7.1.1; previously PVS-72228 in v6.1 limited it to Suspect and Interacting) | Clarified | PVS-100740, PVS-72228 | 7.1.1, 6.1 |
| **Qualification:** WHO-drug qualification includes cases by drug record number whether the product is company or non-company | Clarified | PVS-73182 | 6.2 |
| **Product display:** Study-configured alerts show the dictionary product, or the product(s) of the selected study number, in Product Name | Clarified | PVS-26549, PVS-36066 | 6.0, 7.0 |
| **Product display:** PVCM non-company products show the resolved name, not <UNCODED> | Clarified | PVS-32935 | 6.0 |
| **Versioning:** Initial/F-U uses NVL(DATE_LOCKED, DATE_ARCHIVED) in ICR and Aggregate case series | Changed | PVS-33870, PVS-37017 | 5.6.3, 6.0 |
| **Versioning:** on LSMV the mart case number already carries the follow-up, shown once; ICR Listedness (CASE_LABELNESS_DESC) can be blank on LSMV | Clarified | PVS-104410 | 7.1.3.1 |
| **Versioning:** since LSDB/LSMV 6.x MART CASE_NUM is 'case_number (follow-up)'; legacy alert records with bare case numbers need migration for Case Details data | Clarified | PVS-99403 | n/a |
| **Carry-forward:** Due In of carried-forward cases comes from the last successful execution; failed-run data is ignored and new cases get a fresh due date | Clarified | PVS-85184 | 6.2.2 |
| **Carry-forward:** failure after archiving rolls back migrated data; failure after business rules reverts case history IS_LATEST | Clarified | PVS-85201, PVS-93763 | n/a (PVS-93763 via 6.1 ICR technical enhancements) |
| **Carry-forward:** a case back in Requires Review for a new date range gets Due In reset; rollback restores the correct latest CaseHistory record | Clarified | PVS-99266 | 7.1.2 |
| **Carry-forward:** re-qualifying follow-up resets disposition to Requires Review with a reset entry; earlier entries keep their follow-up number | Clarified | PVS-99452 | 7.1.0.2 |
| **History:** new history record carries the actual event time; only case data, disposition and notes are inherited | Clarified | PVS-92694 | 7.0 |
| **History:** attachment Description is captured in the Activities entry | Changed | PVS-59126 | 6.1 |
| **Grid:** Detailed View All Suspect Products shows product name, not generic name | Clarified | PVS-15902 | 6.0 |
| **Grid:** multi-value fields (incl. Therapy Dates) are numbered 1., 2., ... in grid and Detailed View | Clarified | PVS-17771 | 6.0 |
| **Grid:** sorting on All PTs, +ve rechallenge, Signal, Age Group, All Suspect Product, All PTs (SUR), HCP, Dose Details, Report Type, Primary Suspect Product, Country | Changed | PVS-23982 | 6.0 |
| **Grid:** Indication sorts as CLOB (normalised, case-insensitive, first 4000 chars) | Clarified | PVS-101540 | 7.1.3 |
| **Grid:** Rechallenge / Reaction Recurred sorts on description text, not the numeric code prefix | Clarified | PVS-96431 | 7.1.1 |
| **Grid:** Assigned To filter supports a single user or user group | Changed | PVS-96974 | 7.1 |
| **Grid:** aggregate case series Narrative filters on decrypted content | Clarified | PVS-96788 | 7.1, 7.0.1.2 |
| **Grid:** 'Death Cause - All' shows '-' when no cause exists; Case Details separates reported/coded and autopsy causes | Changed | PVS-56998 | 6.1 |
| **Grid:** Case Outcome hidden only in SIAB environments; available and populated elsewhere | Changed | PVS-75890, PVS-99168 | 7.0, 7.1.1 |
| **Grid:** 'Unique ... All' fields are comma-separated; 'Unique Reported Product Name All' includes suspects and concomitants | Changed | PVS-77233, PVS-77234 | client patch |
| **Grid:** Event Receipt Date maps to C_AE_IDENTIFICATION_FU.DATE_AE_RECEIPT | Clarified | PVS-94800 | 7.0 |
| **Grid:** Field Selection shows all OOB fields; client-specific (EMA) fields only when configured | Clarified | PVS-98120 | n/a |
| **Grid:** additional qualitative fields need pvsignal.additional.qualitative.fields and matching RPT_FIELD_BASE fields | Clarified | PVS-97386 | n/a |
| **Grid:** Justification shows the associated signal name for one or several signals | Clarified | PVS-95795 | 7.1.1 |
| **Grid (PVCM):** '- All' label suffix across grid, filters, export, case series and archive/adhoc; Indication coded else reported | Changed | PVS-41873 | 6.1 |
| **Grid (PVCM):** positive rechallenge header is 'Rechallenge' in ICR, Adhoc ICR and (Adhoc) Aggregate case series | Changed | PVS-57083 | 6.2 |
| **Comments:** a flag enables or hides case comments everywhere (context menu, column selector, export, advanced filter, Case Details) | Changed | PVS-63960 | 6.2 |
| **Comments:** propagated comments (grey, asterisk) apply to aggregate alerts only | Clarified | PVS-99787 | n/a |
| **Listedness:** SUR 'U' for non-PVCM sources does not need an activated datasheet | Changed | PVS-38665 | 6.0 |
| **Listedness:** Case Details listedness is Listed, Unlisted or blank only | Clarified | PVS-36191 | 6.0 |
| **Case Details:** opens even when the alert owner is disabled or in no workflow group (PVS-96253 in 6.2.3 required the owner to stay in a workflow group) | Clarified | PVS-89164, PVS-96253 | 7.0, 6.2.3 |
| **Case Details:** opened from PVA/PVR shows Workflow and Category Management, Disposition To limited to 'Validation Confirmed', Other Signals section; PVS-only sections hidden | Changed | PVS-99871 | 7.1.1, 7.1.0.2 |
| **Case Details:** shows the qualifying version's data; narrative from C_SUMMARY of that version | Clarified | PVS-91016 | n/a |
| **Case Details:** Generate CIOMS hidden on Case Details and Compare Versions when caseInfo.generateCioms.enabled is false | Clarified | PVS-88588 | 7.0 |
| **Case Details:** Case References section shown only for the FDA source | Changed | PVS-55604 | 6.1 |
| **Case Details:** FDA-specific fields hidden when custom.qualitative.fields.enabled is disabled | Clarified | PVS-99325 | 7.1.1 |
| **Case Details:** 7.x reads columns from PVS MART C_ tables; client configurations using 6.x CDET aliases must be remapped | Clarified | PVS-104837 | n/a |
| **Case Details:** free text fields are plain text, not hyperlinks | Changed | PVS-85301 | 7.0 |
| **Case Details:** Parent-Child Link supports WWID linkage | Changed | PVS-65892 | 7.0 |
| **Case Details:** Case Seriousness is Yes/No/-; listed seriousness criteria include only flags equal to 1 | Changed | PVS-56924, PVS-42048 | 6.1 |
| **Case Details:** Age 0 is shown as 0; '-' only when missing | Clarified | PVS-86093 | 6.2.2 |
| **Case Details:** Cause of Death blank without delimiters when no data | Clarified | PVS-86200 | 6.1.1 |
| **Case Details:** Medical History empty when Current and Medical Condition are both null | Clarified | PVS-94864 | 7.0 |
| **Case Details:** Event Receipt Date in DD-MON-YYYY | Clarified | PVS-96595 | 6.2.3 |
| **Case Details:** causality shown as '<Source> - <Result>'; PVCM Device Association treated as company causality | Changed | PVS-87959 | 7.0 |
| **Case Details:** TTO/Rechallenge matrix excludes rows where both TTO and rechallenge are null | Changed | PVS-97284 | 7.0.1.4 |
| **Case Details:** OOB Frequency is the unit only (DOSE_FREQUENCY_UNIT_DESC) | Clarified | PVS-99366 | n/a |
| **Case Details:** 'Trimester of Exposure' hidden (no source mapping) | Changed | PVS-31077 | 6.0 |
| **Case Details:** Brand Name and Common Device Name map to C_DEVICE_IDENTIFICATION_FU columns for SIAB and non-SIAB | Changed | PVS-55489 | 6.1 |
| **Case Details (PVCM):** Device Problems Product Code from C_PROD_IDENTIFICATION.PRODUCT_ID | Changed | PVS-37096 | 6.0 |
| **Case Details (PVCM):** Subject No. hidden in Study section | Changed | PVS-36967 | 6.0 |
| **Case Details (PVCM):** 'Continuing' field in Patient Medical History | Changed | PVS-44809 | 6.1 |
| **Case Details (PVCM):** 'Case Category - All' uses CDR_CLOB_ALL.CHARACTERISTIC_ALL as in the grid | Changed | PVS-46681 | 6.1 |
| **Case Details (PVCM):** labels 'Daily Dose with Units', 'Concomitant Products-All', 'Event Preferred Term with Outcome-All'; no initials fallback for Patient ID | Changed | PVS-47993 | 6.1 |
| **Case Details (PVCM):** label 'Gestation Period at Earliest AE Onset' | Changed | PVS-58141 | 7.0 |
| **Compare Versions:** full free text shown, only new/changed text highlighted via LCS line diff (PVS-99939 restored LCS after PVS-67079's greedy scan) | Changed / Clarified | PVS-67079, PVS-99939, PVS-99634 | 6.2, 7.1.1 / 6.2.3.1, 7.1.1 / 7.0.1.6 |
| **Compare Versions:** updates shown beside the struck-through old value in the same row; unchanged values once; ERD as DD-MMM-YYYY | Clarified | PVS-86880, PVS-90925 | 7.0, 7.1 |
| **Compare Versions:** PT change on the same event REC_NUM adds a new row | Clarified | PVS-95807 | n/a |
| **Categories:** success message on single add/delete; 'Categories deleted successfully' on bulk delete | Changed | PVS-39018 | 6.1 |
| **Categories:** codelist from mart.codeValue.tags.value must be the client value | Clarified | PVS-98646 | n/a |
| **Case series:** opens whenever New/Cumulative counts exist; Cause of Death parsing tolerant of spacing | Clarified | PVS-97296 | 7.1.1, 7.0.1.4 |
| **Adhoc ICR:** all executed Adhoc-checked ICR alerts appear on the Individual Case Adhoc Review screen | Clarified | PVS-99764 | 7.1.2 |
| **Literature:** attachment icon only for attachments added in the latest alert version | Clarified | PVS-38938 | 6.1 |
| **Literature:** sortable Publication Year, Citation, Article Count, Date Range | Changed | PVS-83871, PVS-83961 | 7.0 |
| **Literature:** comments can be added in archived Embase alert versions | Clarified | PVS-97928 | 7.1.1 |
| **Literature:** review-completed dispositions (e.g. Safety Topic) carry into later Embase runs | Clarified | PVS-98930 | n/a |
| Advanced filters saved before an upgrade that use field-name keys renamed in a later release still load and run on the review screen. | Clarified | PVS-101384 | 7.6 |
| When an ICR execution fails, cleanup restores each case's correct latest history row, so re-run follow-up cases keep the right due date. | Clarified | PVS-105844 | 7.6 |

#### Regression hotspots
- "Case missing from alert" reports cluster on qualification timing and versioning: non-significant locked versions, lock dates outside the period, cases reaching the mart after execution and products unmapped at run time (PVS-90207, PVS-91861, PVS-98205, PVS-86845).
- Carry-forward, Due In and case history after a failed execution recur across releases (PVS-85184, PVS-93763, PVS-99266, PVS-99452).
- Compare Versions rendering of free text and multi-row sections has been reworked several times (PVS-67079, PVS-99939, PVS-99634, PVS-90925).
- Case number and follow-up display differs by source system, especially LSMV/LSDB, and causes duplicate rows, doubled follow-up numbers and empty Case Details (PVS-104410, PVS-99403, PVS-99859).
- PVCM label and mapping alignment in the grid and Case Details generates many small changes (PVS-41873, PVS-47993, PVS-57083, PVS-58141).
- Environment configuration and upgrades drive "missing field/section/category" issues: codelist value, additional-field flag, FDA-field flag and 7.x C_ table remapping (PVS-98646, PVS-97386, PVS-99325, PVS-104837).
- Sorting and filtering on multi-value, CLOB, coded or encrypted columns (PVS-101540, PVS-96431, PVS-96788, PVS-96974).
- Opening Case Details depends on the alert owner's workflow group and on the entry path (PVS-89164, PVS-96253, PVS-99871).

#### Data, DB & legacy-data notes
- SUR unlisted logic uses the PVS datasheet priority for assessed datasheets when DS_SELECTED in pvs_pvd_constants (PVD Mart) is PRIORITY; PVS hook and PVD PVS data load changed; risk rated High (PVS-19162).
- PVCM free text: ID columns and code list views hold dropdown data, DESC columns hold free text; case details and signal management mappings updated (PVS-44842). PVS DB metadata renames/disables fields in case details, ICR grid and aggregate case series drilldown (PVS-26524).
- WHO Drugs: non-company cases get SUR 'U' = '-'; extra qualified cases can lengthen base universe creation; risk rated High (PVS-59129).
- Negative TTO is stored as null; old case series keep their cached data and only new ones pick up the PV Datahub TTO change (PVS-64951).
- The PVS Case Drill Down screen is configured through the PVR Case Listing template (PKG_PVS_CASE_DRILL_DOWN updated; ICR needs a PVR metadata update); drilldown and ICR performance must stay within current SLAs (PVS-65818).
- Case details configuration adds sections in case_details_section and columns FIELD_NULL_HIDE, FIELD_SIZE, FIELD_HYPERLINK and IS_MASTER_FIELD to case_details_field_mapping in the Safety Mart; old records keep default behaviour (PVS-79047).
- Co-packaged products change the Case Details and Case Series packages; legacy cases show '-' for the new fields (PVS-72132).
- New optional ICR fields are populated for old and archived alerts on upgrade (PVS-13283).
- ERD execution uses the PVR ERD case qualification framework instead of the PVS ERD framework, with no change to performance SLAs (PVS-95629).
- In 7.x the PVS hooks are removed and Case Details reads PVS MART C_ tables; since LSDB/LSMV 6.x MART CASE_NUM carries the follow-up suffix, so legacy alert records need migration (PVS-104837, PVS-99403).

---

<!-- KB3-MK · PV Signal Knowledge Base v3 · compiled by Mohammad Kaif · module AGG · id KB3-MK-04Nov2026-0592C5681A12 -->
[kb3-mk-3]: # "Compiled by Mohammad Kaif, module AGG, id KB3-MK-04Nov2026-0592C5681A12"

### 📊 Aggregate / Quantitative Review

**Scope:** Quantitative (aggregate) review of product-event combinations (PECs): case qualification and background logic, interval/cumulative counts and disproportionality scores, drill-down to case series, integrated review across Safety DB and public sources (FAERS, VAERS, VigiBase, JADER, EVDAS), PEC comments and history, grid filters/sorting/views, and ad-hoc and hierarchy-based data mining runs.
**Coverage:** 104 delivered stories (75 Closed, 29 with fixVersion ≤ 7.2 still open in Jira) · 1 7.6 story · 126 behaviour-relevant bugs · releases 2.0–7.2 (patches to 7.1.3, bug fixes to 7.5)

#### How it works today
A user configures an aggregate alert on a product, product group, WHO drug or hierarchy level, optionally restricted to event terms, SMQs or event groups, with a date range, a background query and drug-role/product-type criteria. Execution qualifies cases and writes one row per PEC with interval (New) and cumulative (Cum) counts and PRR/ROR/EBGM scores computed on the Cum Count. The Aggregate Review grid shows these rows with workflow fields (Disposition, Assigned To, Due In, Priority), New/Auto Flagged/Previously Reviewed icons, and, for integrated review, columns from other configured data sources suffixed (F), (E), VA or VB. Clicking a count opens a case series page that reflects the execution-time case set, or is regenerated from the latest data at drill-down time when Dynamic Drilldown is enabled. Each PEC carries its own comments (template-based, propagated from the previous period, viewable across alerts), attachments, history and an Event Details page. Since 7.0 the grid has Excel-like column filters, multi-level sorting, column resizing and column groups, and Adhoc Data Mining and hierarchy-based whole-database runs extend the framework to health-authority use cases.

#### Capabilities and business rules

**Review grid and default columns**
- Default primary view shows New Count and Cum Count; New/Cum Spon and New/Cum Study are optional fields, and export follows the fields in the primary view (PVS-2792, v4.5; previously New/Cum Spon and Study were default columns per PVS-1629, v3.1).
- Base default column order: checkbox, context menu, P, A, Product, SOC (abbreviation), PT, IME/DME/EI icon, Listed, New/Cum Spon (now New/Cum Count, see above), Ser, Fatal, Study, PRR, ROR, EB05/EB95, Workflow, Signal/Topic, Disposition, Assigned To, Due In, +ve Rechallenge; optional +ve Dechallenge, PRR/ROR confidence limits, EBGM, Related, Pregnancy. Score and count headers show the period end date (PVS-1629, v3.1).
- SOC column shows the SOC abbreviation, not the full name (PVS-1604, v3.1; confirmed by design in PVS-99270).
- Grid columns up to and including PT stay frozen during horizontal scroll (PVS-3367, v4.0).
- PEC icons replace the old flag: New (PEC appears for the first time), Auto Flagged (workflow/disposition changed by a business rule), Previously Reviewed (reviewed disposition in a previous execution; the qualifying workflow-state list is configurable in the backend) and Previously Reviewed & Auto Flagged. A PEC can carry several icons, icons are sortable, a legend shows at the bottom, and icons refresh on each execution for a new period (PVS-2227, v4.0).
- Product filter on the review screen is single-select and lists all alert products per the configured dictionary hierarchy; the selection persists on page refresh and after advanced filters, combines with other column filters, and exports reflect it (PVS-7533, v4.6).
- On the review (listing) screens, PEC Count and Closed PEC are sortable for Aggregate, PEC Count/New PEC/Closed PEC for EVDAS, and 'Count of PEC' is relabelled 'PEC Count' (PVS-38024, v6.1).
- Ad-hoc ICR/Aggregate/EVDAS review screens show only the Case Count and PEC Count count columns, and their default sort remains Last Modified (PVS-38024, v6.1).
- Column-level filters on fixed columns: Aggregate SOC, PT, Event Group/SMQ and Categories; the SOC filter matches abbreviation or full text; views can be saved with these filters (PVS-38024, v6.1).
- Integrated review column selector lists fields alphabetically; a field with no data for a data source shows '-' (PVS-9622, v4.8).

**Case qualification and data mining background**
- Safety DB quantitative alerts restrict the data mining background to spontaneous cases by default; New Count/Cum Count then equal the spontaneous counts and scores are computed on Cum Count (PVS-9244, v4.7).
- A selected background query overrides the default spontaneous background (PVS-71148, v7.0).
- Study counts by default include every case with CLINICAL_TRIAL = 1 in the source safety system and are computed over the entire data set; the spontaneous/study split follows the report type mapping (PVS-9244, v4.7).
- PV Admin advanced parameter 'Consider Background Query for Study Cases' (CONFIG_KEY BG_QRY_STUDY_CASES_FLG), default Disabled, audited and exported with the configuration, Safety source SIAB and non-SIAB only, no effect on external sources (PVS-72947, v7.0).
- With that parameter Disabled, New Study/Cum Study qualification ignores the background query. With it Enabled, New Study/Cum Study are limited by the selected background query: a spontaneous+pediatric query yields New/Cum per the query and no study counts, while a spontaneous+study+pediatric query applies the criteria to study counts too (PVS-72947, v7.0).
- The same background, study-count and parameter logic applies to ad-hoc, DMV, data mining runs, integrated alerts and the Include All Study Drugs option (PVS-72947, v7.0).
- Study cases (FLAG_REPORT_TYPE_STUDY = 1) that do not meet the spontaneous/non-interventional background are counted in New Study, not New, so the PVA analysis file count equals New Count + New Study Count (PVS-104337).
- All PRR/ROR/EBGM values, confidence limits, stratification and previous-period scores are calculated on the Cum Count field, not Spon counts, including On-Demand quantitative review (PVS-2792, v4.5).
- Drug role types considered for counts/scores are configurable (Suspect, Concomitant, Interacting) (changed by PVS-26274 in v6.0; previously only Suspect or Concomitant were selectable).
- 'Include WHO Drugs' checkbox (default unchecked, Safety source only): WHO drugs are resolved via drug record number with drug role per the Product Type dropdown, pass the existing qualification, and are unioned with company POI cases for counts and scores; when checked the cumulative count also considers non-company product cases (PVS-59148, v6.2).
- The Product Type check and the foreground query are applied to non-company qualified cases as well as company cases (PVS-59148, v6.2).
- Product group alerts (Safety and FAERS): a case qualifies if any product in the group occurs with the PT; output is grouped by Product Group-PT/SMQ/Event group with counts and scores at group level; families, ingredients or any hierarchy can be configured as a group (PVS-9489, v4.8).
- Event group alerts qualify cases where any event of the group (any MedDRA level) occurs with the selected product(s); the alert details info icon shows the event group name; 'Group by SMQ' is renamed 'Data Mining based on SMQ/Event group' (PVS-9498, v4.8).
- Event restriction: output contains only PECs for configured events; SOC/HLGT/HLT selections resolve to their child PTs, a PT selection shows every SOC containing it, and mixed-level multi-selection is supported (PVS-3399, v4.0).
- SMQ restriction: the MedDRA browser allows multiple SMQs, and selecting an SMQ blocks other event terms. With Group by SMQ only the selected SMQs show; otherwise counts show for all events within them (PVS-3398, v4.0).
- For hierarchy levels below Product (e.g. Product Name-Dosage Form) counts and scores are computed at the selected level and the Product column shows exactly what was selected (PVS-27671, v5.6.1).

**Serious and Fatal: case level vs event level**
- A case counts as Fatal in Quantitative review if any of: death date, autopsy result, cause of death or case-level fatal outcome (case-level data), or an event with fatal outcome or event seriousness code death (event-level data) (PVS-1576, v3.1).
- New/Cum Non-Ser is calculated at event level by default, with a configuration to switch to case level (PVS-9783, v5.0).
- EVDAS New/Tot Ser uses the Reaction List PT seriousness criteria for the event (life threatening, prolonged hospitalisation, incapacitating, congenital anomaly, birth defect, other medically important, results in death); New/Tot Fatal uses event seriousness criteria or outcome like Fatal/Death, or PT = 'Death' (PVS-2076, PVS-2077, v4.0).
- VAERS case series marks Serious if at least one event is death, hospitalization, life-threatening, disability/prolonged hospitalization or congenital anomaly; Death is 'Yes' when death information is present (PVS-14230, v5.3).
- JADER New/Cum Ser counts cases where the event is marked serious; New/Cum Fatal counts cases where the outcome or seriousness criteria of the evaluated event is fatal/death (PVS-55606, v6.1).

**Counts**
- New Count = qualifying cases in the interval; Cum Count = qualifying cases cumulatively. Optional New/Cum Pediatric (Neonate, Infant, Child, Adolescent) and New/Cum Interacting columns are available via Display Columns, with drill-down (PVS-2792, v4.5).
- Optional 'New Geria/Cum Geria' (default age >= 65) and 'New Paed/Cum Paed' (default < 18) for Safety DB and FAERS, with configurable age ranges/groups (PVS-9783, v5.0).
- Optional 'New Non-Ser/Cum Non-Ser'. Geria and Non-Ser counts follow the data mining background, appear in advanced filter and export when in the view, and offer Case Series/Report/Save case series (Save hidden for FAERS) (PVS-9783, v5.0).
- New count fields can be added by system-level configuration (label, table/column mapping criteria, superset field chosen from existing counts); they appear as New/Cum pairs with full drill-down, and admins can relabel or disable old count fields (PVS-29630, v6.1).
- Drill-down can be enabled or disabled per count field in the aggregate output (PVS-29630, v6.1).
- Optional MedDRA fields HLGT and HLT (primary only) and SMQ Narrow (several SMQs for one PT are number-delimited and ordered by name); disabled out of the box and not applicable to alerts executed on SMQ/Event Group (PVS-29630, v6.1).
- The aggregate review OQ validates alert counts and PRR against reference SQL queries (PVS-312, PVS-313, v2.0).

**Trend Flag**
- Trend Flag calculation is enabled by a configuration, disabled by default, and applies to Safety DB aggregate alerts only (PVS-13415, v5.4).
- New Prod Count = cases for the product in the current interval; Cum Prod Count = cases for the product in the cumulative period; Freq Period = New Count / New Prod Count; Cum Freq Period = Cum Count / Cum Prod Count (PVS-13415, v5.4).
- The flag compares with Reviewed Freq Period/Reviewed Cum Freq Period, taken from the PEC last reviewed in previous reporting periods; migrated PEC data is used in subsequent runs (PVS-13415, v5.4).
- Count/period pairs are stacked fields, sortable and column-filterable, with business rule support (PVS-13415, v5.4).

**SMQ output**
- 'Group by SMQ' (default unchecked) groups results by SMQ; Narrow and Broad SMQs are separate SMQs with separate counts; only SMQs with at least one cumulative count are shown; standard broad/narrow/child SMQ rules apply; drill-down is supported (PVS-1565, v4.0).
- In SMQ-grouped output the PT column is labelled 'SMQ' and the SOC column is removed (PVS-3363, v4.0; supersedes the SOC/SMQ Name wording of PVS-1565).
- SMQ output excludes Listed, +ve Rechallenge, +ve Dechallenge, Related, Pregnancy and PRR/ROR/EBGM scores (neither default nor selectable), and views saved on SMQ output are limited to SMQ views (PVS-2209, v4.0).
- The case series column header in SMQ-grouped drill-down shows 'SMQ' (changed by PVS-37091 in v7.0; previously 'PT').

**Scores**
- Optional RR, A, B, C, D and E columns for Safety DB (stored but not shown for FAERS and VAERS; EVDAS out of scope). A/B/C/D are pre-stratification values common to PRR/ROR/EBGM; E and RR are post-stratification values used only for EBGM (PVS-12865, v5.5).
- Columns holding '05'/'95' values are labelled LCI/UCI for all ratios except EB05/EB95, for current and previous period, in Advanced Filters, Business Rules, Trend Charts, the grid and exports (PVS-12865, v5.5).
- Trend Charts in aggregate review include EB05 and EB95, and New Count replaces Spon (PVS-12865, v5.5).
- Each stacked score (e.g. EB05, EB95) is also an individual field for selection, filtering and export (changed by PVS-98931 in v7.1.1/7.0.1.2; previously stacked scores were one composite field).

**Drill-down and case series**
- Clicking a quantitative count opens a case series page identical to the qualitative review screen (not a popup), with case details access; execution-specific columns are excluded (PVS-2315, v4.0).
- A drill-down case series can be saved with a name and then appears in the Qualitative review alert list; unsaved series are not persisted; saved series and operations on them are audit-trailed (PVS-2315, v4.0).
- New and Cum count links offer Case Series, Report and Save case series (PVS-2792, v4.5).
- 'Data Analysis' on an event/SMQ/Event group count (Safety and FAERS) appears only when Spotfire is enabled and an analysis file exists for the alert, follows the generated periods (current, cumulative or both), and opens the analysis filtered to the selected term with a case count equal to the count clicked (PVS-11074, v5.2).
- Dynamic Drilldown: PV Admin flag 'Enable/Disable Dynamic Drilldown' (Advanced section), default No, which keeps the execution-time case series (PVS-57046, v7.0).
- With Dynamic Drilldown on, the case series is generated at drill-down date: a New-count drill-down shows the latest version of the cases that qualified in the New count, a cumulative drill-down fetches cases from 1900 to the current date, all inclusion/exclusion criteria and configurations active at drill-down time apply, and MedDRA PT demotions are reflected (PVS-57046, v7.0).
- With Dynamic Drilldown on, only count drill-downs move to drill-down date; score fields and other detail fields still reflect the execution date (PVS-57046, v7.0).
- FAERS drill-down retrieves all columns without restriction, shows blank where FAERS has no data and loses no rows through joins (PVS-790, v4.0).
- FAERS case series omits Follow Up, Workflow/Disposition, Priority, Similar Events, Assigned To, Action and Due In (PVS-3471, v4.5).
- For VAERS, VigiBase and JADER counts the only count-link option is Case Series (PVS-12409, v5.3; PVS-13642, v5.5; PVS-15117, v6.1).
- VAERS case series primary fields: selection checkbox, context menu, Case, Categories, Receipt Date, Product Name, PT, Outcome, Serious, Death, Time to Onset; optional Age, Gender, Batch/Lot, Comments. 'Case' replaces 'Case(f/u)' because VAERS has no follow-up (PVS-14230, v5.3).
- VAERS case details hide compare versions, Follow Up, linked case series, Generate CIOMS, Export and Workflow and Categories Management; case form generation, analysis, cumulative export and Add Case are not available for VAERS case series (PVS-14230, v5.3).
- VigiBase case series: case number is a hyperlink (UMCReportId) showing the version on hover, Receipt Date maps to DEMO.FirstDateDatabase, the data source name is shown, and menu options are Field Selection, Detailed View, Export To (Excel, PDF, Word incl. case form), Save View and Filters (PVS-14999, v5.5).
- JADER case series primary fields: selection checkbox, context menu, Case(f/u), Product Name, PT, Generic Name, All PTs, All Suspect Products, Gender, Age, Initial Receipt Date, Report Type, Indication, Event Outcome; optional All Conmeds, Death, Dose Details, HCP, Onset Date, Patient Med Hist, Rechallenge, Reporter Qualification, Risk category, Therapy Dates (PVS-15116, v6.1).
- JADER data displays in Japanese with dates as YYYY/MM/DD; Therapy Dates use '-' ('Start-', '-End', 'Start-End', blank when none); drug dosage omits Frequency and the product name when there is no dosage info; Generate analysis is absent (PVS-15116, v6.1).
- JADER case details list each drug as a separate Product Name and each event as a separate Event PT with Next/Previous; Linked case series, Generate CIOMS, Export, Workflow and Categories Management, Attachments, Actions, Comments and History are absent (PVS-15116, v6.1).
- JADER is disabled by default and available only when enabled from system-level configuration (PVS-15116, PVS-15117, PVS-55606, v6.1).

**EVDAS review and drill-down**
- EVDAS counts are driven by the EVDAS mart and matching substance, with New counts restricted to EV Gateway Receipt Date in the reporting period: New/Total EV (all cases), New/Tot Spont (Report Type 'Spontaneous'), New/Tot HCP (Primary Source Qualification 'Healthcare Professional'), New/Tot EEA (Primary Source Country for Regulatory Purposes in the EEA) (PVS-2075, PVS-2110, PVS-2078, PVS-2083, v4.0).
- EVDAS New/Tot Paed: reporter age group Child/Infant/Neonate or Patient Age Group 3-11 Years, 2 Months-2 Years or 0-1 Month; New/Tot Geria: reporter age group Elderly or Patient Age Group 65-85 Years or More than 85 Years (PVS-2081, PVS-2082, v4.0).
- eRMR count drill-down lists cases from EMA case listings loaded for the same substance and shows the company's own cases with links to company case details (PVS-2074, PVS-1713, v4.0).
- EVDAS drill-down popup columns: Case Number (EU Local Number), WWID, HCP, Age Group, Gender, Receipt Date (EV Gateway), Source Country (EEA/Non-EEA), Suspect Drugs, Con-Med, Event Terms, ICSR Form; all columns sortable; case number opens a case detail screen in safety-system format (PVS-2084, v4.0).
- A WWID matching a customer database case becomes a hyperlink to that case in PVS format (PVS-2085, v4.0).
- eRMR hyperlinks for New/Total EVPM are stored, and those counts offer 'Case List' and 'EVDAS Link' (redirect to the EMA website) (PVS-2220, v4.0).
- SDR, Rechallenge, priority and fatal fields are available by default on EVDAS review (PVS-1714, v3.1).
- EVDAS default view: SOC (Abbreviated), PT, IME/DME, New/Total EVPM, New/Total Fatal, New/Total Paed, ROR (-All), SDR, Current Disposition, Signal, Disposition, Assigned To, SDR Paed, Changes, Due In; a 'Listed' field is added; ROR (-) All is not highlighted by default when > 1; all primary and optional fields are usable in advanced filters and exports (PVS-5059, v4.5).
- EVDAS review grid is frozen up to the PT column during horizontal scroll (PVS-3326, v4.0).
- EVDAS case drill-down adds 'Suspect Drugs w/Additional Info', 'ConMed Drugs w/Additional Info' and 'Event Terms w/Additional Info' next to the base columns, sourced from the case line listing; HTML tags such as <BR> become new lines; long text truncates with an ellipsis and shows in full on hover (PVS-14942, v5.5).
- The EVDAS case list can be exported and attached to the PEC attachments; attachments migrate to the latest alert version for all alert types (PVS-14942, v5.5).

**Integrated review across data sources**
- Integrated alerts on cross-source product groups group data by Product Group-PT, or by product group with event group/SMQ (PVS-9620, v4.8).
- When Safety DB is part of the integrated alert it runs on the configured date range while FAERS and EVDAS run on the latest available period; without Safety DB, EVDAS runs on its latest available period (PVS-9620, v4.8).
- The Product column shows the product group name when the product of interest is a product group; fields are suffixed F for FAERS and E for EVDAS; primary and optional field lists per data source are fixed by the story spreadsheet (PVS-9622, v4.8).
- Advanced filters list primary and optional fields of every configured data source; Safety DB fields are unsuffixed, FAERS fields end (F) and EVDAS fields end (E); fields of unconfigured sources are hidden (PVS-9618, v4.8).
- VAERS fields are suffixed VA, VAERS has no default primary fields, and PEC Count and Closed PEC count include VAERS (PVS-12409, v5.3).
- VigiBase fields are suffixed VB (e.g. 'new count (VB)'), all optional, with the last 3 period values for scores and counts; +Ve Rechallenge, +Ve Dechallenge, Related and Pregnancy do not apply; VB advanced filters can be shared, combined with other sources and associated to views (PVS-13640, PVS-13642, v5.5).
- JADER review: JADER primary/optional fields, last 3 period values optional, fields movable between primary and optional and saved in views, export of all grid columns, Detection Summary report available, and Charts, Comments, Attachments and History apply per PEC; Generate Report and Data Analysis do not apply; ad-hoc alerts do (PVS-15117, v6.1).
- JADER New Geria/Cum Geria: patient age decade 60's to 100's or age group Elderly (高齢者); New Paed/Cum Paed: age < 10 or teens, age group Foetus/Neonate/Infant/Child/Adolescent, or any trimester; JADER counts are available in Business Rules with standard operators and percentage increase; Signal Validation shows '-' instead of 0 for the absent New Ser/Cum Ser (PVS-55606, v6.1).
- Alert Criteria shows 'MedDRA Version' as the first field of each data source section (Safety DB, FAERS, VAERS, EVDAS, VigiBase, JADER) for Standalone and Integrated aggregate alerts; exports label it 'MedDRA Version (<Datasource>)' immediately after the data source field (PVS-100739, v7.1.3).
- For EVDAS alerts MedDRA Version is the last Alert Criteria field and follows Date Range in exports; the version is captured at execution, so it appears for legacy alerts only after they are re-run (PVS-100739, v7.1.3).

**Listedness and datasheets**
- For aggregate alerts (all data sources) and EVDAS alerts, the Datasheet(s) Selection dropdown and listedness use the latest active datasheet version; datasheets with no active version cannot be selected (PVS-37977, v6.1).
- When the datasheet version used for listedness in a case version is deactivated (PVCM source), SUR unlisted uses the PVCM listedness assessment from case data for all Unlisted options, and the case details Product Event Matrix shows case-data listedness (PVS-37977, v6.1).

**PEC history and Event Details**
- PEC review history is kept per alert, not per product family and event; changes in one alert are not carried to another; the history popup separates 'Review History for Current Product-Event' from other alerts' history, which carries alert name hyperlinks (PVS-3499, v4.0).
- The PT hyperlink in Quantitative and EVDAS review opens Event Details with sections Event Information, Trend (Counts & Scores), Current & Previous Period, Reporting, Attachment, Workflow Management, Comments, Actions and History; workflow, priority, comments, attachments and actions can be managed there; counts and scores of all data sources show for the last 6 periods (PVS-2720, v4.5).

**PEC comments**
- The PEC Comments popup has a Templates dropdown; templates are maintained under Settings > Comment Template (Name, Template Content, Date Modified, Last Updated By; Add/Edit/Copy with 'Copy of' prefix/Delete with warning; 10 rows per page by default; search); template name is mandatory and unique; templates are visible to all users (PVS-11919, v5.5).
- A template holds Counts and Scores and Other Fields placeholders, with default sentence 'The Product <Product Name> and Event <PT>/<SMQ/Event Group> contain(s) [Counts], with [Scores and Other Fields]'; applying it to a PEC fills the PEC's values ('-' when missing) and the result stays editable; Add becomes Update after adding and Close warns on unsaved changes (PVS-11919, v5.5).
- Comments History section: Period, Comment, Modified By, Date (user time zone), with sort, search, pagination, Excel export and a copy-previous-comment icon; comments from prior runs appear in history with a blank current comment box; migrated comments show Period '-' (PVS-11919, v5.5).
- PEC comments accept 32,000 characters; bulk comment update is disabled when a template-based comment is included; template comments are not available for standalone EVDAS/VigiBase or Adhoc alerts; all actions are audit-logged (PVS-11919, v5.5).
- On execution for a new reference period, the last updated comment of the previous alert version propagates to the latest version for Aggregate Safety and EVDAS alerts and keeps carrying across periods until updated; a user update reverts to normal behaviour (PVS-77943, v7.0.1).
- A propagated comment shows in the grid Comment field prefixed '*' with a grey bubble icon, is not shown in the Comment menu text area, carries no asterisk in comment logs, is marked in exports and works with column filtering; tooltips read 'Previous Period Comment', 'Current Period Comment' and 'Draft Comment' (PVS-77943, v7.0.1).
- Comment history scope dropdown 'Current Alert' / 'All Alerts', default Current Alert, for all aggregate alert types; the scope affects only the history grid, and new comments always go to the current alert (PVS-101369, v7.1.3).
- 'All Alerts' shows, read-only, the most recent comment per PEC per alert from alerts owned by or shared with the user, including integrated and stand-alone reviews; PECs match on product-event ID, product group ID (integrated), event group ID or SMQ ID; propagated (asterisk) comments are excluded (PVS-101369, v7.1.3).
- 'All Alerts' columns are Alert Name (sortable, searchable hyperlink), Period, Comment, Modified By, Date; its export adds 'Alert Name' and the criteria text '(With comment history from all alerts)' (PVS-101369, v7.1.3).

**Advanced filters, views and sharing**
- Advanced filters are user-level by default on Quantitative, Qualitative and EVDAS review screens, can be edited and deleted, cannot be deleted while saved in a view, and deletions are audit-logged (PVS-5183, v4.5).
- Admin-role users can share advanced filters and views with users and user groups, including the auto-populated 'All Users' group, via 'Share With' in filter and Save View/Save as View/Edit View popups; sharing applies only to the alert type (Qualitative, Quantitative, EVDAS) it was created for (PVS-6474, v4.7).
- Sharing a view with groups also shares its advanced filter, and unsharing the view disassociates the filter; review-screen views propagate to dashboard views, but a dashboard view whose advanced filter uses 'alert name' does not propagate to review screens (PVS-6474, v4.7).
- Views are user-specific bookmark hyperlinks on the grid bar (max 5 visible, the rest behind '>>'); the View dropdown is removed and a View Manager with Save/Save As/Edit and a searchable edit option replaces it; Update/Delete are relabelled Save/Delete (PVS-9634, v4.8).

**Column filtering, sorting and grid (7.0 usability)**
- Excel-like column-level filters on every alert detail page for all alert types, including Adhoc, Adhoc Data Mining, My Inbox and alerts opened via hyperlinks: clicking a header opens a filter-and-sort menu with operator dropdown, filter text, suggestion list of all values and Save/Reset Filter/Cancel (PVS-59215, v7.0).
- Save is enabled only when a value is provided or changed; Reset Filter resets the column filter but not its sort; the menu is resizable and returns to default size on reopen (PVS-59215, v7.0).
- Operators such as 'Not 0' and 'Greater than 3' apply to scores and counts; each field of a stacked column (e.g. New Count/Cum Count) filters individually; multiple values (e.g. several PTs) are supported (PVS-59215, v7.0).
- Sorting menu per field: single-field ASC/DESC (replaces the previous sort) and multi-field ASC/DESC (keeps previous sorts); a sort icon marks the field and clicking it again removes the sort; multi-sort shows order numbers and renumbers on removal (PVS-80605, v7.0).
- One icon represents both sort and filter when both apply; large text fields are not sortable; stacked columns have separate icons per field; sort criteria are saved with the view (PVS-80605, v7.0).
- Columns are resizable in all alert grids; widths are saved per user across all views and sessions; the Assigned To/Disposition To field shows as text and turns into a dropdown on click; count fields are limited to two rows (PVS-80607, v7.0).
- Column groups: 'Add Group' under the column selector hamburger icon (name up to 255 characters, unique within the view), drag fields into groups, ungrouped fields sit under Other Fields, deleting a group moves its fields to Other Fields (PVS-71161, v7.0).
- Column groups are collapsed by default, expand/collapse with their linked fields, apply to all alert types including Adhoc, My Inbox counts and archived versions, and do not apply to pinned columns; only owners and admins update the group configuration (PVS-71161, v7.0).
- Archived alert versions support advanced filters and all 7.0 column filter, sort, grouping and resize enhancements; a column resize in an archived version is applied across the application (PVS-80606, v7.0).
- The application is supported at 70% zoom, and the column selector Primary Fields list scrolls (PVS-80606, PVS-80607, v7.0).

**Adhoc Data Mining and hierarchy-based runs**
- Control panel option 'Adhoc Data Mining Configuration' (after Business Rules Migrations), Safety source, SIAB and non-SIAB, for control panel users; criteria page fields: Product Selection, Background Query, Date Range, Product Type (PVS-71148, v7.0).
- In Adhoc Data Mining Configuration, Date Range Type is fixed to Case Receipt Date and Evaluate Case Date On is fixed to Latest Version (greyed out) (PVS-71148, v7.0).
- Screen Adhoc > Data Mining Results returns scores at PT/HLT/HLGT/SOC/SMQ level for any configured product; access requires administrator rights or the new role 'Adhoc Data Mining Results' ('Perform search and review of adhoc data mining results.') (PVS-65828, v7.0).
- The Data Mining Results 'Configuration Name' type-ahead lists Adhoc Data Mining configurations and shows, in italics, 'Latest data mining date range: From to To' or 'No executions available' (PVS-65828, v7.0).
- Data Mining Results product selection allows one product hierarchy at a time (warning 'You can select only one type of product hierarchy at once, in the product browser') and has no Include WHO Drugs or Multi-Substance options (PVS-65828, v7.0).
- Hierarchy-based data mining for health-authority use cases: alerts are generated for all product assignments of the selected product and event hierarchy, with bulk schedule/run from the UI; drugs without a product assignment are not considered (PVS-71156, v7.0).
- Role 'Data Mining Runs (Advanced)' (user and user group level; admins also need it) is required to see and edit 'Data Mining Based on Product Level' and 'Exclude Alert Group(s)'; other users get a read-only view, only 'View' in View Alerts, and no schedule/unschedule of the master configuration (PVS-71156, v7.0).

**Specified with fixVersion ≤ 7.2 but not closed in Jira (not confirmed as live)**
- Literature article counts per PEC in aggregate review with drill-through [Open] (PVS-531, v6.5).
- Workflow change on the Stats Comparison screen moves the PEC in all data sources [Ready for Quality Review] (PVS-775, v3.0).
- EVDAS 'Safety Review Status' column (Reviewed / Not Available / Pending Review) [Open] (PVS-1616, v6.5).
- Auto-update of PEC rechallenge/listedness flags on follow-up without new cases [Open] (PVS-1703, v6.5).
- PRR and ROR stacked in one column when enabled [Ready for Development] (PVS-2770, v6.5).
- N/P/C display (new current, new previous, cumulative) for Spon, Fatal, Serious, Study counts [Open] (PVS-2772, v6.5).
- Default +RC column with positive rechallenge counts as N/P/C [Open] (PVS-2777, v6.5).
- 'Distribution Report' context menu option with Excel/PDF export and 'Add as Attachment' [Open] (PVS-3236, v6.5).
- Primary and secondary SOCs with counts for a PT (MedDRA multi-axiality) [Ready For Product Owner's Review] (PVS-3496, v6.5).
- Sector map view of a product across SOCs [Open] (PVS-4421, v6.5).
- Removal of Disposition and Assigned To from Quantitative (PV and FAERS) case series [Open] (PVS-5401, v6.5).
- Detailed View checkbox saved with Views [Open] (PVS-5821, v7.2).
- 'Current User' field in Advanced Filter [Open] (PVS-6116, v6.5).
- On Demand Quantitative fields Chi-Square, New/Cum count, New/Cumm Paed and Interacting [Open] (PVS-6561, v6.5).
- Remove control for filters applied via 'Filter w/o Saving' [Open] (PVS-6677, v6.5).
- Advanced filters and views in on-demand sections [Open] (PVS-8144, v6.5).
- EBGM (EB05/EB95) in the Event Details scores chart [Code Rejected] (PVS-8824, v6.5).
- 'Event group' advanced filter field for Qualitative, Quantitative and EVDAS alerts [Ready For Product Owner's Review] (PVS-9599, v6.5).
- SMQ drill-down listing SMQ-related events instead of primary PT [Open] (PVS-10655, v6.5).
- Recently reviewed PECs on the Alert Details screen [Open] (PVS-10965, v6.5).
- VigiBase data for integrated review [Open] (PVS-11518, v6.5).
- Per-source columns in Event Details Current and Previous Periods table [Open] (PVS-11693, v6.5).
- Count hyperlinks disabled for data migrated from a source system [Open] (PVS-13046, v6.5).
- EVDAS History 'Alert Name'/'Review Period' columns and exports; badges hidden by default [Open] (PVS-13252, v6.5).
- Indicator and criteria display when an advanced filter is applied without saving [Open] (PVS-13263, v6.5).
- Event Details enhancements (view selector, categories, template comments, Next/Previous PEC) [Open] (PVS-15497, v6.5).
- EVDAS multi-ingredient support [Open] (PVS-17466, v6.5).
- Configurable per-field 'Help' tooltip on aggregate alert detail labels [Open] (PVS-25409, v7.2).
- 'Advanced Search' on hierarchy alert detail pages to switch between shared product outputs [Open] (PVS-74304, v7.2).

#### 7.6 — in progress (scope may change)
- Data Mining Variable (DMV) on standard scheduled aggregate alerts: the DMV dropdown in Advanced Options is enabled whether or not Adhoc Run is checked, the alert runs as a standard aggregate alert with the variable as primary stratification dimension, toggling Adhoc does not clear the DMV, and 'Consider Selected Product as Data Mining Background' stays available [BQA Test In-Progress] (PVS-33907).
- DMV remains disabled for VAERS, other external sources except FAERS, and integrated alerts; existing per-source DMV variable lists and PV Admin configurable variables apply unchanged; views and advanced filters are common across DMV variable combinations; new RCONFIG/EX_RCONFIG column DMV_TYPE with existing DMV alerts backfilled to 'ADHOC' [BQA Test In-Progress] (PVS-33907).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- Few cases are missing in the alert output when alert is configured with Exclude Follow-up checkbox checked. → Backlog (PVS-53954).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| **Qualification:** Aggregate alerts run on the latest case version only; the case series lists each case once and its row count equals the PEC count. | Clarified | PVS-87641 | 7.0 |
| **Qualification:** A case qualifies only if it meets the alert's drug role/product type criteria and its configured latest-date column falls within the alert date range; derived series such as Geriatric follow the same qualification. | Clarified | PVS-92487 | - |
| **Qualification:** Cumulative qualification uses the highest case version whose DATE_LOCKED_CASE falls in the cumulative range, and that version's events must match the alert's Event Group. | Clarified | PVS-93507 | - |
| **Qualification:** The New-count qualification date is driven by pvs_constants FLAG_SIGEVT_EVENT_RECEIPT_DATE; setting it to dcdtEventLockDate qualifies New counts on Event Lock Date (client-specific configuration). | Clarified | PVS-93347 | 6.1.1 |
| **Qualification:** With the symptom filter enabled, aggregate alerts apply NVL(FLAG_SYMPTOM,0)=0 and exclude events flagged as symptoms; ICR alerts do not apply this filter, so ICR and aggregate counts can differ. | Clarified | PVS-91272, PVS-93999 | - |
| **Qualification:** Family-level alerts include a case only if its resolved product has a LICENSE_ID in VW_PROD_LICENSE_LINK (via PVR_CODE_LIST_XREF). | Clarified | PVS-89095 | - |
| **Qualification:** A case whose product has a NULL PRODUCT_TYPE_ID does not qualify. | Clarified | PVS-101886 | - |
| **Qualification:** A background query that excludes a classification value also excludes cases where that field is null, unless the query handles nulls explicitly. | Clarified | PVS-90030 | - |
| **Qualification:** Output reflects case data loaded by ETL before execution; later ETL changes (new cases, deleted PTs) appear only in later executions or reports, so an alert and a later PVR file can differ. | Clarified | PVS-86149, PVS-97362 | - |
| **Qualification:** Alerts must not be executed, and Safety case series must not be opened, while a Bulk ETL is running. | Clarified | PVS-102046 | - |
| **Qualification:** PECs are resolved against the loaded MedDRA version, so PT/HLT combinations absent from it (e.g. new in 28.0 while 27.1 is loaded) do not appear; qualification also depends on lock/date columns at execution, so identical configurations can differ across data states. | Clarified | PVS-90069, PVS-91469 | - |
| **Qualification:** For hierarchy levels below Product (e.g. Product Name-Dosage Form) counts and scores are computed at the selected level and the Product column shows the selection (previously resolved to Product Name before counting). | Changed | PVS-27671 | 5.6.1 |
| **Qualification:** Drug role types for counts/scores are configurable (Suspect, Concomitant, Interacting), so Interacting cases can be counted. | Changed | PVS-26274 | 6.0 |
| **Qualification (FAERS):** New count includes cases with receipt date in the alert window whose products resolve to the selected ingredient via the clean-drug mapping; cases mapped to a different clean drug are excluded. | Clarified | PVS-91966 | - |
| **Qualification (VAERS):** New count qualifies cases by DATE_FIRST_RECEIPT within the alert date range. | Clarified | PVS-90164 | - |
| **Counts:** Study cases (FLAG_REPORT_TYPE_STUDY = 1) not meeting the spontaneous/non-interventional background count in New Study, not New; PVA analysis file count = New Count + New Study Count. | Clarified | PVS-104337 | - |
| **Counts:** New Obs/Cum Obs derive only from cases qualifying in the cumulative (spontaneous) count; study cases (STUDY_FLAG=1, CUMM_FLAG=0) are excluded, so Cum Study can exceed Cum Obs. | Clarified | PVS-89455 | - |
| **Counts:** A case version can fall under several case-completeness (CC) categories, so category counts need not sum to the total. | Clarified | PVS-97328 | - |
| **Counts:** 'New Non-Ser/Cum Non-Ser' can be relabelled via application properties (signal.serious.column.header etc.) to 'New LT/Cum LT' using FLAG_SERIOUS_THREAT; label letters only; available in BR, advanced filter and export with drill-down; old alerts show the configured label. | Changed | PVS-34939 | 5.6.3 |
| **Counts:** The cumulative value of a configurable count is derived from its key even when the key itself contains 'NEW' (e.g. NEW_FATALNEW_COUNT -> CUMM_FATALNEW_COUNT). | Clarified | PVS-96885 | 7.1.3 |
| **Counts (FAERS):** +ve Rechallenge/Dechallenge PEC fields are removed from Aggregate Review because FAERS provides rechallenge only at product level; product-level values remain in Case Details. | Changed | PVS-44013 | 6.1 |
| **Scores:** Sub-group score columns show 0.0 (like ROR/PRR) for PECs with no spontaneous cases; '-' only where subgroup data does not apply (study counts). | Clarified | PVS-44830 | 6.1 |
| **Scores:** Each stacked score (e.g. EB05, EB95) is an individual field for selection, filtering and export. | Changed | PVS-98931 | 7.1.1; 7.0.1.2 |
| **Scores:** On the DSS score drill-down the Export icon appears only on the Network Structure tab (exports network structure details), not on DSS Results or Activities. | Changed | PVS-15897 | 6.0 |
| **Scores (ADMC):** Data mining results sort on the numeric EB05, EB95 and EBGM columns. | Changed | PVS-95638 | 7.0.1 |
| **Listedness:** Case-level listedness (CASE_LABELNESS_DESC) derives from source CASE_LEVEL_EXPECTEDNESS: 1 = Labeled, 2 = Unlabeled, otherwise blank; core-sheet listedness in case details comes from a separate field and may differ. | Clarified | PVS-84181 | - |
| **Listedness:** The aggregate configuration Datasheet dropdown is driven by the product dictionary (a custom dictionary must expose datasheets to list them), while listedness is computed from C_PROD_AE_LABEL_FU regardless. | Clarified | PVS-93950 | 6.1.1 |
| **Listedness:** Higher-level hierarchy alerts resolve listedness only from the alert's own product family datasheet, not datasheets of other families linked to the same product. | Clarified | PVS-97177 | 7.1.1; 7.0.1.4 |
| **Listedness:** In 7.x aggregate listedness uses PVD MedDRA tables directly and VW_PROD_INGRED_LINK built from the Safety view, so EVDAS Listedness is populated; 6.x could leave it empty, so 6.x and 7.x values can differ. | Clarified | PVS-103007 | 7.1.3 |
| **Listedness:** For LSDB (SOURCE_TYPE SRC_IND) listedness population also keys on PRODUCT_FAMILY_ID, since LSDB can hold several datasheets per family; other SRC_IND sources are unchanged. | Clarified | PVS-104296 | 7.1.3.1 |
| **Drill-down (FAERS):** Case series returns every case behind the PEC; the batched fetch (first 50, then the rest) accounts for deduplicated cases, so New/Cum counts equal case series totals. | Changed/Clarified | PVS-30087, PVS-32561 | 6.0; 5.5.0.3; 5.6.3 |
| **Drill-down:** A case series of more than 50 cases loads the remainder in the background; the notification stays visible longer and has a close button. | Changed | PVS-99321 | 7.1.1 |
| **Drill-down:** Initial/F-U uses the correctly calculated lock date with Date_Archived as fallback when Date_Locked is empty; first-time cases show as Initial. | Changed | PVS-34051 | 6.0 |
| **Drill-down:** The follow-up suffix, e.g. CASE(2), is appended even when the case number carries a bracketed system identifier such as 00US0002749(123456). | Clarified | PVS-100412 | 7.1.1 |
| **Drill-down:** Date columns (e.g. Birth Date, Date of Start of Reaction) sort chronologically. | Clarified | PVS-76942 | 7.0 |
| **Drill-down:** The aggregate case series needs the PVS drill-down template loaded in the environment. | Clarified | PVS-98619 | - |
| **Drill-down:** The Positive Rechallenge advanced filter lists the same values as the grid, including 'Unknown'. | Clarified | PVS-57095 | 6.1 |
| **Dynamic drill-down:** Works only for product groups created before the last successful daily data sync; newer groups show no drill-down data until the next sync. | Clarified | PVS-85215 | 7.0 |
| **Dynamic drill-down:** Not supported for multi-ingredient hierarchy alerts (built for the EMA use case). | Clarified | PVS-100719 | 7.1.1 |
| **Drill-down (SMQ):** The SMQ-grouped case series column header shows 'SMQ' (the qualifying term) instead of 'PT'. | Changed | PVS-37091 | 7.0 |
| **Drill-down (DMV):** DMV case series shows the relevant product name even when the alert has no product filter (no <UNCODED>). | Clarified | PVS-33965 | 6.0 |
| **Drill-down (ad-hoc):** Case series from ad-hoc aggregate alerts has no disposition, assignment or Due In columns; those apply only to standard workflow alerts. | Changed | PVS-17868 | 6.0 |
| **Drill-down (ad-hoc):** Advanced filter criteria of Adhoc Aggregate case series list only fields also in the optional fields section; Justification and Due In are excluded. | Changed | PVS-40421 | 6.1 |
| **Drill-down (ADMC):** Assigned To, Performed By, Disposition To, Due In, Current Disposition, Justification and Last Disposition Date hold no data in Adhoc Data Mining case series, and column filtering on them behaves accordingly. | Changed | PVS-84183 | - |
| **Drill-down (ad-hoc FAERS/VAERS):** On adhoc (DMV) FAERS/VAERS alerts, count hyperlinks offer Data Analysis but not Report, matching standard FAERS alerts. | Clarified | PVS-101712 | 7.1.3 |
| **Drill-down (VAERS):** Time to Onset in the case series grid equals the Case Details 'Time to Onset (Days)' value. | Clarified | PVS-56177 | 6.1 |
| **Drill-down (VAERS):** Detailed View excludes fields VAERS lacks; its Case Narrative includes Other Medications, Current Illnesses, Patient History and Prior Vaccine Information. | Changed | PVS-58075 | 6.1 |
| **Drill-down (JADER):** Patient Med History is comma-separated and All PTs is number-separated like All Conmeds. | Changed | PVS-58032 | 6.1 |
| **EVDAS:** Case series uses the latest loaded version of each case, then applies substance/event filters; a case whose latest version belongs to another substance's CLL drops out of the earlier substance's alert. | Clarified | PVS-93007 | 7.0 |
| **EVDAS:** The comment indicator/bubble reflects comments of the latest execution only; earlier comments remain in Activities. | Clarified | PVS-50786, PVS-53015 | 6.1 |
| **EVDAS:** Alert Criteria shows the Adhoc Run setting under Alert Information, as for Aggregate and ICR alerts. | Changed | PVS-50789 | 6.2 |
| **EVDAS:** Alert detail Excel export uses the configured IMP Events labels, same as the UI. | Clarified | PVS-87023 | 7.0 |
| **EVDAS/Literature:** Alert comment fields accept up to 32,000 characters; existing data is unaffected. | Changed | PVS-91470 | 7.0 |
| **Integrated/EVDAS:** Integrated alerts and EVDAS case details pick the latest successfully processed eRMR/CLL upload deterministically, even when several process logs share the same record end date. | Clarified | PVS-99337, PVS-100422 | 7.1.1; 7.1.2; 7.1.0.3 |
| **Integrated/EVDAS:** The EVDAS case list WWID column links to case details in integrated alerts as in standalone EVDAS. | Clarified | PVS-101079 | 7.1.2; 7.1.0.4 |
| **Integrated:** Column filters on custom count columns behave like OOB counts: EVDAS-only PECs are filterable via '-' and only matching values are offered after a filter. | Clarified | PVS-100232 | 7.1.1 |
| **Column filters:** The Data Mining PT quick filter matches 'contains', not only 'starts with'. | Changed | PVS-91834, PVS-91835 | 7.1 |
| **Column filters:** The product name task-bar filter matches partial, case-insensitive text for aggregate and ad hoc aggregate alerts. | Clarified | PVS-97223 | 7.0.1.3 |
| **Column filters:** The suggestion list shows full SOC names, consistent with the advanced filter. | Changed | PVS-92005 | 7.0 |
| **Column filters:** Numeric suggestion lists sort in ascending numeric order. | Changed | PVS-94688 | 7.0 |
| **Column filters:** Pressing Enter applies the filter, as does the check icon. | Changed | PVS-96347 | 7.0.1 |
| **Column filters:** The filter panel's expanded/collapsed state is remembered per alert type (Aggregate, Aggregate Case Series, ICR, Aggregate Adhoc, Adhoc Case Series, ADMC, ADMC Case Series). | Changed | PVS-94861 | 7.0 |
| **Column filters:** The IMP Events filter returns PECs matching the selected value(s), including multi-value entries, and re-applies correctly after a value is removed. | Clarified | PVS-97569, PVS-97570 | 7.0.1.4 |
| **Column filters:** The Comments column filter matches comments of the current execution only, consistent with the grid. | Clarified | PVS-76931 | 6.2.2 |
| **Column filters (ad hoc DMV):** Product/Age Group DMV column filters are text-input filters, not dropdowns. | Changed | PVS-96614 | - |
| **Product filter:** The Product Name quick-filter list reloads with the grid after a disposition change and offers only products in the current result set. | Clarified | PVS-84200 | 7.0 |
| **Product filter (master/child):** Lists products of all child alerts of the common master owned by, assigned to, or shared/auto-shared with the user or their groups; products of unshared alerts are excluded. | Clarified | PVS-81080 | 7.0 |
| **Views:** Switching product via the column-level filter keeps the selected view for the newly loaded child alert. | Clarified | PVS-59256 | 7.0 |
| **Views:** Column-level filters saved with a view are re-applied when returning to that view. | Clarified | PVS-104453 | 7.1.3 |
| **Views:** Save As from an existing view carries over its column sorting. | Clarified | PVS-79533 | 7.0 |
| **Views:** A default view shared with a user group applies to all members, including users added later, instead of the System View. | Clarified | PVS-79148 | 6.2.2 |
| **Views:** The grid shows all selected columns in the column selector's Selected Fields order, including legacy views after upgrade. | Clarified | PVS-72154 | 6.1.0.1; 6.2.2 |
| **Sorting:** Multi-level sorting is limited to 8 columns; at the limit, existing sort icons stay usable but new columns cannot be added. | Clarified | PVS-92506 | 7.0 |
| **Sorting:** Stacked count/score columns (e.g. Freq Period/Cum Freq Period) use the bottom value when top values tie. | Changed | PVS-77915 | 7.0 |
| **Sorting:** Last Disposition Date sorts blanks last, so descending order shows the most recent dates first. | Clarified | PVS-100812 | 7.1.2 |
| **Sorting:** Sort order is kept when switching to Detailed View for aggregate alerts and case series. | Clarified | PVS-97268 | 7.1 |
| **Field selection:** The Secondary Fields column shows only when config.aggregate.secondary.enabled is true for that alert type; when the Secondary View option is disabled for an alert type, Detailed View is not displayed. | Clarified | PVS-99215, PVS-95755 | 7.1.0.2; 7.0 |
| **Charts:** All columns in the PEC Charts pop-up start with 'New' (e.g. New Fatal, New Serious). | Changed | PVS-63092 | 6.1 |
| **Comments:** Comments are tied to the executed configuration (EX_CONFIG_ID) and stay with the run they were entered on; legacy comments without that id are migrated. | Clarified | PVS-100079 | 7.1.2 |
| **Comments:** When a PEC has several comment records, the most recent one is shown in the grid Comment column, field selection and export. | Clarified | PVS-96579 | 7.1 |
| **Comments:** Deleting the latest comment promotes the previous one into the text area; editing updates the text area; deleting the only comment clears it and removes the PEC bubble; a draft in the text area always takes precedence. | Changed | PVS-94044 | 7.0.1 |
| **Comments:** The comment modal shows ALERT_COMMENT plus history across executions (alert config + PT), while export uses ALERT_COMMENT_HISTORY for the current PEC/execution only, so comments migrated to archived executions are not exported. | Clarified | PVS-96663 | - |
| **Due In:** Changing priority recalculates Due In from the original detected date/previous execution date plus the new priority's review days, so carried-forward PECs keep elapsed time (e.g. Due In 12 at 30 days becomes 42 at 60 days). | Clarified | PVS-96870 | 7.1; 6.1.1.1 |
| **Priority:** A PEC that re-alerts after its previous cycle was Review Completed/Closed starts on the configuration's default priority and its review period (previously the prior cycle's priority carried forward). | Changed | PVS-101768 | 7.1.2 |
| **Archival:** On re-execution the previous execution is set non-latest and moved to Archived Alerts even if the owner changed or another user disabled/re-executed it; disabling an alert does not change its owner (Aggregate and EVDAS). | Clarified | PVS-94955, PVS-96568, PVS-98717 | 7.1.1; 6.2.3.1 |
| **History:** PEC history matches on product ID rather than product name, so it still displays after a product name change or remediation. | Changed | PVS-100844 | 7.1.2 |
| **History:** The History pop-up has a column holding the Review Period of records brought in by data migration. | Changed | PVS-91806 | 6.1.1; 6.1.0.3 |
| **Ad-hoc:** Alerts executed as adhoc runs are listed under Adhoc > Aggregate Review, not the scheduled Aggregate Review screen. | Clarified | PVS-102056 | - |
| **Ad-hoc:** A copied Ad-Hoc alert starts with the default disposition (Requires Review) and a freshly calculated Due In. | Clarified | PVS-99973 | 7.1.2 |
| **Ad-hoc:** Editing or renaming an Ad-Hoc alert in Review Completed or Closed does not recalculate its due date; Due In stays '-'. | Clarified | PVS-99993 | 7.1.2; 6.1.1.3 |
| **Ad-hoc:** Adhoc Review/alert details show SMQ event selections with their scope, e.g. 'Acute pancreatitis (SMQ) Broad' / 'Narrow'. | Clarified | PVS-100548 | 7.1.2 |
| **DMV:** DMV label changes are not applied in the Activity tab; Suspect Product keeps its label there and in the export header. | Clarified | PVS-101634 | 7.5 |
| **Categories:** Adding a Category to a PEC in an inactive aggregate alert checks 'Alert-specific' by default. | Changed | PVS-98919 | 7.1.1; 6.1.1.2 |
| **Categories:** When adhoc (non-configured) categories are disabled in PV Admin, no module, including aggregate alert details, allows new category names. | Clarified | PVS-101223 | 7.1.2 |
| **Row grouping:** Grouped rows sort alphabetically (SOC included, replacing the PVS-98749 count-based order), date groups sort chronologically, and the blank/'(Empty)' group is always last. | Changed | PVS-101833, PVS-101842, PVS-101931 | 7.5 |
| **Row grouping:** Select All and group checkboxes at any nesting level select all underlying PECs whether or not the group is expanded; selection persists on expand; export includes only PECs of selected groups. | Changed | PVS-101844 | 7.5 |
| **Row grouping:** Applying row grouping clears Detailed View (child rows collapse, secondary fields hidden). | Changed | PVS-101914 | 7.5 |
| **Alert Level Review:** Opens in a new window/tab when launched from Alert Details. | Changed | PVS-93517 | 7.0 |
| **Alert Level Review:** A PV Admin configuration sets the default communication Type; '+' pre-selects 'Email Notification' (nothing when it is unavailable) and the entry can be saved unchanged. | Changed | PVS-90787 | 7.0 |
| **Adhoc observation:** The edit form shows the previously saved configurable attribute values (e.g. Targeted, Supportive). | Clarified | PVS-99768 | 7.1.1 |
| **Adhoc observation:** Every fresh load applies the default disposition filter (all except Closed/Review Completed) uniformly for all users, matching aggregate alert details. | Clarified | PVS-100017 | 7.1.2 |
| **Literature:** The Citation field links to the actual citation; Embase alerts include Find It @ FDA and a hyperlinked citation title, as PubMed alerts do. | Changed | PVS-93553, PVS-93584 | 7.0 |
| The Field Selection panel labels the Disposition column the same way as the grid header; "Disposition (*-Proposed)" appears only where the grid itself shows it, so My Inbox and Aggregate Review behave alike. | Clarified | PVS-81969 | 7.6 |
| Aggregate alert details open with the same default view from the Dashboard and from Aggregate Review; saving a view from one screen no longer deletes the default-view mapping of the other. | Clarified | PVS-105498 | 7.6 |
| Enabling +DC and +RC counts is controlled by the PV Admin SELECTABLE setting, which is re-applied at start-up (direct DB edits of ENABLED are overwritten); views, export headers and the details tab no longer break on the older two-part rationale row. | Clarified | PVS-105510 | 7.6 |
| Since 7.0 (PVS-94214) the count columns on charts follow the count configuration: a disabled OOB count (e.g. New Study Count) is not charted even if a custom count carries the same label. | Clarified | PVS-105518 | n/a (reported 7.1.3) |
| Standard counts (e.g. New/Cum Serious) are always-on core counts and cannot be switched off through the Aggregate Field Configuration file, so the grid, grouped fields in Field Selection, exports, the signal Safety Observations tab and the signal summary report stay consistent. | Changed | PVS-106173, PVS-106175, PVS-106323, PVS-106324 | 7.6 |

#### Regression hotspots
- Case qualification disputes raised from client environments, mostly closed as by-design data or configuration causes (symptom flag, license link, NULL product type, lock/date columns, MedDRA version): PVS-91272, PVS-89095, PVS-101886, PVS-91469.
- Count vs case series mismatches in drill-down (FAERS batching, duplicate case versions, dynamic drill-down gaps): PVS-32561, PVS-87641, PVS-85215, PVS-100719.
- Study vs spontaneous vs observed count reconciliation against PVA files: PVS-104337, PVS-89455, PVS-97362.
- Listedness after 7.x upgrades and on hierarchy/LSDB alerts: PVS-97177, PVS-103007, PVS-104296, PVS-93950.
- Archival of the previous execution when the owner changed or the alert was disabled: PVS-94955, PVS-96568, PVS-98717.
- 7.0 column filter, sort and view persistence: PVS-92506, PVS-97223, PVS-97569, PVS-104453.
- PEC comments across executions, archived runs and exports: PVS-100079, PVS-96579, PVS-96663, PVS-76931.
- Integrated alerts picking EVDAS eRMR data and links: PVS-99337, PVS-100422, PVS-101079, PVS-100232.
- Due In and priority recalculation on carried-forward, re-alerted or copied PECs/alerts: PVS-96870, PVS-101768, PVS-99973, PVS-99993.
- 7.5 row grouping behaviour on the aggregate grid: PVS-101833, PVS-101844, PVS-101914.
- Switching counts off through the Aggregate Field Configuration file leaving them visible in grouped fields, exports, the Safety Observations tab and the signal summary report (7.6 testing) (PVS-106173, PVS-106175, PVS-106323, PVS-106324).

#### Data, DB & legacy-data notes
- PVS-72947: PKG_PVS_ALERT_EXECUTION gains an extra study-count universe parameter with a slight performance cost; enabling BG_QRY_STUDY_CASES_FLG can exclude study cases that previously qualified; no legacy impact while it stays disabled.
- PVS-59148: PKG_PVS_ALERT_EXECUTION handles company/WHO qualification and PKG_PVS_CASE_DRILL_DOWN computes flags for company and non-company cases; the product dictionary persists the drug record number.
- PVS-29630: configurable counts framework (with/without parallel) in PKG_EBGM_DATA_MINING and PKG_PVS_CASE_DRIL* packages.
- PVS-57046: PVS_CASE_DRILL_DOWN is populated after AWS execution; with Dynamic Drilldown disabled, previously executed alerts are unaffected; when enabled, the latest case series data is fetched per PEC.
- PVS-71148, PVS-71156: Adhoc Data Mining and hierarchy runs execute via python scripts on AWS EMR serverless, with DB-side execution logging.
- PVS-100739: MedDRA version is persisted as JSON per data source in a new nullable MEDDRA_VERSION column on EX_RCONFIG and EX_EVDAS_CONFIG and is not backfilled for already executed alerts.
- PVS-77943: new boolean isPropagated column in AlertComment, defaulting to false for legacy comments.
- PVS-80605, PVS-71161: the sort field in existing views is converted from map to list for multi-sort, and pre-7.0 views are migrated to the new JSON view format.
- PVS-15116, PVS-15117: JADER adds riskCategory and reporterQualification columns to the case series, and JADER field values are stored as JSON in jaderColumns.
- Performance targets: grid filtering under 5 seconds (PVS-59215), filtering and sorting in archived alerts under 5 seconds (PVS-80606), single or multi-level sort under 3 seconds (PVS-80605), group creation under 3 seconds and expand/collapse within 2 seconds (PVS-71161).

---

### 📡 Signal Management

**Scope:** Creation, assessment, tracking and closure of signals (safety topics) in PV Signal, covering the signal record and its fields, observations linked from alerts, Assessment & References, RMMs & Communications, action items and meetings, and signal outputs (PBRER signal summary, Signal Summary Report, Signal Tracker export, Signal Memo).
**Coverage:** 72 delivered stories · 1 7.6 story · 69 behaviour-relevant bugs · releases 3.0–7.2

#### How it works today
A signal is created from the Signal Summary listing or from an alert review flow (ICR, aggregate, EVDAS, literature, ad hoc) by associating cases, PECs, articles or observations with a new or existing signal. The signal opens on a Signal Summary section (Product Selection, Event, Signal Name, Signal Source, Detected Date, with Priority and Assigned To at the top and configurable optional and user-defined fields), and the Signal Workflow Log sits above the tabs. The tabs hold the Safety Observation tab (formerly Validated Observations) with linked and manually added cases, Assessment & References (Assessment Criteria that drive PVR report templates and data analysis files, plus references and attachments), RMMs & Communications, Actions and Workflow (action items, meetings, Activities) and Linked Configurations. Due In runs from a configurable start point over the priority review period and stops when a configured endpoint milestone (default Date Closed) is logged; Date Closed can be auto-populated from configured dispositions or workflow states, and a signal with Date Closed is treated as closed. Signal data feeds the PBRER Appendix C signal summary, the Signal Summary Report, the Signal Tracker export and Signal Memo emails. Several stories tagged 6.5 and 7.2 are still Open in Jira; their bullets below are marked "status Open".

#### Capabilities and business rules

**Signal record and Signal Summary fields**
- Signals were first created and edited from the Signal Management screen with Product, Signal Name, Priority and Assigned To mandatory, Method of Evaluation up to 2000 characters, and every change logged in the signal activity log (PVS-1151, v3.0).
- A Signal Information tab holds the signal data: product and event browsers, Signal Name, topic information, Detected Date/Detected By, Evaluation Method, Priority, Reason for Evaluation & Summary of Key Data, Additional Information/Comments, Assigned To, Signal Source, Risk/Topic Category, Action Taken and Aggregate Report Start/End Date; an Update button saves it (PVS-4389, v4.0).
- The Signal Summary section is the single summary section; mandatory fields are Product, Signal Name, Signal Source and Detected Date, and infrequently used optional fields are shown or hidden by configuration in a fixed order (PVS-9804, v5.0).
- Event Selection is not mandatory: the '*' is removed on the signal configuration screen and the Signal Information tab (changed by PVS-38882 in v6.2; previously mandatory per PVS-5553 v4.5 and PVS-9804 v5.0).
- Priority and Assigned To are shown at the top, the Workflow Management section is removed, and Signal History is renamed Signal Workflow Log and shown above the tabs (PVS-9804, v5.0).
- Description was removed and its content migrated to Additional Information/Comments (PVS-9804, v5.0).
- Detected Date defaults to the signal creation date when the signal is created from alert details (PVS-9804, v5.0).
- The Health Authority Signal Status section (HA Signal Status, Comments on HA Signal Status, HA Date Closed) is shown as its own section when enabled (PVS-4389, v4.0; PVS-5058, v4.5; PVS-9804, v5.0).
- Labels: Signal Configuration is relabelled Signal Summary, HA Signal Status is relabelled Health Authority Signal Status, Source is renamed Signal source and Signal Category is relabelled Risk/Topic Category (PVS-5058, v4.5).
- Last Decision date is removed from Signal Details; in the Signal Summary listing Monitoring Status shows the signal's current disposition and the New/Follow-up column is replaced by the signal's Event (PVS-5058, v4.5).
- Linked Signal(s) is a non-mandatory multi-select listing signals accessible to the user, with an icon that opens each linked signal in a new window (PVS-5058, v4.5).
- Signals can be created based on a Signal Id; Signal Id is an optional field in the Signal Summary listing and the Signal Tracker export (PVS-10752, v5.2).
- Additional Information/Comments has no character limit and is stored as a CLOB (PVS-13345, v5.4; PVS-34940, fix v6.0; PVS-55107, fix v6.1).
- Reason for Evaluation & Summary of Key Data accepts up to 32,000 characters and its character counter reflects that limit (PVS-94187, fix v7.0).
- Regulatory Authority is a checkbox on the signal summary; when checked, a mandatory single-select dropdown appears with values from PV Admin 'Signal Management Codelist Values', and saving with the checkbox checked but no value raises the standard mandatory-field error (PVS-81036, v7.0).
- Regulatory Authority out-of-box values: ANSM (French Agency), Device: EU Competent Authority, EMA/PRAC, Health Canada, MHRA, Other, Saudi FDA, TGA, US FDA, Swissmedic (PVS-81036, v7.0).
- If a signal is open by another user, the second user is informed and offered read-only mode showing 'Read-Only' and 'Signal In Use By [user]' at the top of signal details (PVS-7855, v7.2, status Open).
- Archived/closed signals are accessible in read-only mode only and their detail is printable (PVS-7852, v6.5, status Open).
- Other signal-record stories still Open in Jira: creating a signal from a template (PVS-12430, v6.5), an MSAP assignment field alongside PV Scientist assignment (PVS-6887, v6.5), and adding signal fields by configuration without code change (PVS-7554, v6.5).

**Product and event selection**
- On the Signal Configuration (Create Signal) screen the product browser is labelled 'Product Selection' (PVS-82801, fix v7.0).
- Signal management event browsers include SMQ and are consistent with the rest of the application; users can add PT, HLT, HLGT, SOC or SMQ terms and remove system-added terms (PVS-5553, v4.5).
- Event terms and SMQs from Quantitative or EVDAS review, or from ad hoc conversion, are carried into the new signal's event browser (PVS-5553, v4.5).
- A signal saved without an event shows a warning message, displays '-' for Event on Signal Summary, and shows Event blank in exports, the Signal Tracker and signal reports; signal operation metrics and risk summary reports are not affected (PVS-38882, v6.2; PVS-71111, fix v6.2).
- The signal module Product Dictionary allows other data sources, including company products, to be selected alongside JADER (PVS-62040, fix v6.1).
- When a signal is created from the ICR grid or case details and the Product name shows blinded data (blinded user), the reported product name (unblinded user) or 'Redacted', the signal is created without any product; associating an existing signal is unaffected, and the behaviour matches creating a signal from a Literature alert configured without a product; scoped to PVCM clients in v7.0 (PVS-59266, v7.0).
- When a signal is created by attaching a case from ICR alert detail, the signal product name comes from the product dictionary (name with formulation, e.g. 'DS-8201a Injection'), not the raw case product name (PVS-87163, fix v7.1).

**Codelist-driven fields (Risk/Topic Category, Signal Outcome, Signal Source)**
- Risk/Topic Category ships with default values such as ADR, AEs under Enhanced Surveillance, Anticipated Events and Important Identified/Potential Risks (PVS-5058, v4.5).
- Signal Outcome is a non-mandatory multi-select with defaults Confirmed Signal, Refuted Signal, Continuous Monitoring, Additional Investigations, Missing Information and Labelling Update (PVS-5058, v4.5).
- Signal Outcome values are configurable per signal disposition (PVS-13345, v5.4).
- Topic Category and Signal Outcome default values are maintained in the alert attributes default-values configuration (changed by PVS-89560 in v7.0; previously, from 6.1, driven by separate pvsignal.freshBuild.topicCategory and pvsignal.freshBuild.signalOutcome settings per PVS-72967 and PVS-87034).
- Options disabled via alert.attributes.default.values in PV Admin are disabled consistently on both the Signal Management and Adhoc Alert Configuration screens (PVS-99180, fix v7.1.1).
- Risk/Topic Categories deleted in PV Admin are removed from the PV Signal UI (PVS-93031, fix v6.1.1).
- When a Signal Outcome name exists as both an enabled and a disabled codelist value, updates target the enabled value (PVS-96922, fix v7.1.1).

**User-defined fields**
- Six optional user-defined fields (UD_Dropdown1/2, UD_Date1/2, UD_Text1/2) are available for signal review, disabled by default, with labels editable and sequence configurable in PV Admin (PVS-38023, v6.1).
- UD dropdown values come from PV Admin code lists; UD date fields accept past and future dates (PVS-38023, v6.1).
- UD text fields hold 8000 characters with a configurable size; the small size hides the word counter and extended form but still stores 8000 characters (PVS-38023, v6.1).
- UD field updates are logged in Activities as 'Signal Updated: <Field> changed from <old> to <new> for <Signal>' and in the audit log (PVS-38023, v6.1).
- Thirty further UD fields were added in v7.0: 10 dropdown (UD_Dropdown3 onwards), 10 date (UD_Date3 onwards) and 10 free text (UD_Text3 onwards), enabled by the admin (PVS-81036, v7.0).
- Enabled UD fields appear in the Signal Summary Report (Signal Details sheet) and the Signal Tracker export (PVS-38023, v6.1).

**Priority, Due In and review period**
- The review period for signal assessment and closure can optionally be calculated from the signal priority (PVS-9804, v5.0).
- A priority's default review period is limited so the resulting due date cannot exceed the supported date range; priority changes are retained and visible (PVS-44817, fix v6.1).
- Due In start and end points are configurable; the endpoint is one or more To State values in the Signal Workflow Log (Status column when signal workflow is not configured), default 'Date Closed' (PVS-13345, v5.4).
- When any configured endpoint value exists in the workflow log, Due In is null and displayed as '-', and the backend Due date is null (PVS-13345, v5.4).
- Whenever Due In is calculated, a 'Due Date' entry is added to the Signal Workflow Log (under To State, or Status when workflow is disabled), performed by 'System' and read-only; recalculation after a priority change, validation date change or manual update updates that record (PVS-13345, v5.4).
- When 'Display Due In' is true the system adds Due Date to the Workflow Log dropdown itself, so also configuring it manually produces a duplicate (PVS-72967, fix v6.2.2).
- The Detected Date is synced to the signal validation date (PVS-13345, v5.4).
- Moving a signal to a 'Review Completed' disposition sets Due date to '-' and auto-populates the end of review milestone in the workflow log; moving back to an active disposition recalculates the due date from the base date (PVS-19583, v5.6).
- Auto population of the end of review milestone can be enabled or disabled (PVS-19583, v5.6).
- Control Panel > Signal Configurations has 'Display Due In' (enabled by default, with enable/disable messages); when disabled the Due In flag is hidden (PVS-19583, v5.6).
- Due In Endpoint is a dropdown of the values configured in the Signal Workflow Log section (PVS-19583, v5.6).
- The Due In field can be edited for signals (PVS-10752, v5.2).
- Once a signal review is completed or closed, Due In stays null and a priority change does not restart the due-in clock (PVS-70062, fix v6.2.2).
- On signal creation the Due Date is generated from Date Detected and priority and Due In is shown, even when the default initial disposition is flagged as review-completed (PVS-101104, fix v7.1.2).
- Signal priorities per module, with Prioritization (P) as the signal default, A/B/C for signals and Signal Validation (V) alerts-only, are specified but still Open (PVS-14427, v6.5, status Open); so are Urgency (Critical/High/Medium/Low) and Default Priority dropdowns in the workflow change popup when naming a signal (PVS-712, v6.5, status Open).

**Signal Workflow Log, closure and history**
- Control Panel > Signal Configuration has an optional multi-select 'Date Closed Based on Disposition' parameter, placed after Due In Endpoint, with no default value; it lists all review-completed dispositions (PVS-35208, v6.1).
- When a signal moves to a configured disposition, the Date Closed milestone is auto-populated in the Signal Workflow Log (if not already present) with Performed By set to the user who made the transition, and the signal is considered closed (PVS-35208, v6.1).
- With no value selected, existing behaviour applies; values can be deselected and saved. Saving uses a tick icon (tooltip 'Save') with message 'Date Closed Based on Disposition saved successfully', and an i icon explains the behaviour (PVS-35208, v6.1).
- Date Closed is also auto-populated from the signal workflow configuration and is shown as a Date Closed column in Signal Summary with sorting and filtering (PVS-35208, v6.1).
- A signal is closed when Date Closed is present in the Signal Workflow Log; report Status (ongoing or closed) and Closed date are derived from that entry (PVS-7981, v4.6.1; PVS-19583, v5.6).
- Configurable milestone states (default Date Closed, in To State or in Status when workflow is disabled) that mark a signal as closed, with the PBRER signal summary Status, Date closed and Outcome following them per GVP module 7, are specified in PVS-14785 (v7.2, status Open).
- Auto-generated history entries (disposition change, signal creation) are hidden by default and shown only when a system-level switch is ON; manually added entries are always shown (PVS-7549, v4.5.2).
- The switch is pvsignal.showAutoGeneratedHistory; a change made in PV Admin takes effect only after an application restart (PVS-100415, reported v7.1).
- A Signal Workflow Log status saves without error when the signal has no Due Date (PVS-96922, fix v7.1.1).

**Undo disposition**
- Undoing a transition automatically removes the Signal Workflow Log changes that transition created (PVS-19583, v5.6).
- Undoing a disposition change also removes the Signal Outcome populated by that change (PVS-56142, fix v6.1).
- Undo restores the Detected Date to its pre-validation value along with Due In and Due Date when detected/validated date sync is enabled (PVS-89518, fix v7.0).
- Undo Disposition sends the memo email when the signal is linked to a Signal Memo (PVS-71154, v7.0).

**Signal Summary listing**
- Sorting and filtering on every Signal Summary column, selected and optional, is specified in PVS-13068 (v7.2, status Open); the Date Closed column supports sorting and filtering (PVS-35208, v6.1).
- Product Name sorting is case-insensitive (PVS-91867, fix v6.1.1; PVS-96453, fix v6.2.3).
- The Status filter (Ongoing / Date Closed) matches the status shown on the UI, which is derived from the Date Closed workflow log entry, so legacy signals with a null stored status filter correctly (changed by PVS-94096 in v7.1; in 7.0.x the filter used the stored signal_status, so migrated signals needed it populated, PVS-98334).
- Search matches only visible signal columns; product and event IDs that are not displayed are excluded (PVS-85234, fix v7.0).
- The listing shows only signals shared with the user's user groups (PVS-93591, reported v6.2.2).
- The 'All' option is removed from pagination page-size dropdowns throughout the application (PVS-91896, fix v7.0).
- Showing Share With in the Signal listing and Signal Tracker export when Share With is enabled is specified in PVS-13326 (v6.5, status Open).

**Share With**
- Share With restricts a signal to selected users and user groups; it is a configurable feature, disabled by default, and when disabled the existing UI applies (PVS-9405, v4.7).
- When enabled, both users and groups can be selected; the 'All Users' group is available by default; users in the same workflow group as the logged-in user are listed; admins see all groups and other users with the share-with role see only their own groups (PVS-9405, v4.7).
- Share With can never be NULL: the value must be All Users, a TA or a GSL, so every signal is accessible to at least one user (PVS-27782, fix v7.0).
- When enabled, Share With carries the red mandatory asterisk on signal create and update (PVS-88570, fix v7.0).

**Associating alerts with signals**
- The signal list on a Validated Observation disposition shows signals accessible to the user with their product(s) in parentheses (comma-separated), a tooltip with detected date and current disposition, and an ellipsis for long names; Search Signal matches signal name or any associated product (PVS-10752, v5.2).
- Cases, PECs, articles and safety observations can be attached to a closed signal during disposition, including bulk update, after confirming 'As this is a closed signal, please confirm if you would like to associate the <Case(s)/PEC(s)/Article(s)/Safety Observation(s)> with this signal.' (PVS-38025, v6.1; PVS-42934, fix v6.1). This replaced the v5.2 rule that closed signals were greyed out and not selectable (PVS-10752).
- A new signal with the same name as an existing signal can be created from Alert Details and the case is linked to the new signal; the signal hover on the Disposition column shows Detected Date and Current Disposition for each signal (PVS-32713, fix v5.6.2).
- Article IDs can be attached to a Safety Topic whether or not it was edited after creation and whether it is configured at Product or Product Group level (PVS-99313, fix v7.1.2).
- A PEC or case dissociated from a signal (Signal details > Review tab) reverts to the alert's default disposition (e.g. New), and PEC/Case Review Compliance reports count it as Total Due with that disposition (PVS-31611, fix v6.0).

**Safety Observation tab (formerly Validated Observations)**
- The tab is labelled 'Safety Observation', and reports from the reporting module and from the signal use that label (PVS-64027, fix v7.0).
- Sections are expanded by default, Show entries sits at the bottom of each widget, and the search box is hidden until the Search icon is clicked; Adhoc Review Observations is hidden unless an ad hoc alert is attached to the signal (PVS-9633, v5.0).
- 'Add Case' under Individual Case Review Observations reuses ICR add-case: manual case number or Excel import, with case number and justification mandatory and an error on duplicates (PVS-38025, v6.1).
- Manually added cases get no drug-event check, attach the latest locked case version, show '-' as Alert Name, have history disabled, and support drill down, comment and unlink; each addition creates its own Activities entry and is audited (PVS-38025, v6.1).
- Case details for manually added cases follow Adhoc ICR case details, and category addition is limited to global categories (PVS-38025, v6.1).
- A case number not present in the database returns an 'Invalid Case Number' style message, and adding a case works when PVR is down (PVS-45960, fix v6.1; PVS-42908, fix v6.1).
- Case number hyperlinks show the case version number on mouse hover, as on the ICR alert details page (PVS-42765, fix v6.1).
- Columns follow the Safety data-source field configuration; hiding a column requires disabling it in the safety mart configuration, not the external (FAERS) source configuration (PVS-55131, fix v6.1).
- The case series of a PEC attached to a signal opens even when the PEC comes from an archived alert execution (PVS-70061, fix v5.6.3.6/v6.2.2).

**Assessment & References: Assessment Criteria, reports and data analysis**
- The Assessment tab was renamed Assessment and References; attachments moved there from Actions & Workflow, the Activity Log moved under Actions and Workflow, and a data analysis section generates Spotfire reports (PVS-9703, v5.0).
- Admin, Signal Management Creation and Reviewer roles set up assessment reports; Viewer and View All roles view and download generated files (PVS-79070, v7.0).
- 'Assessment Filter Panel' is renamed 'Assessment Criteria'; advanced field options chosen there are user-specific and persisted per user (PVS-79070, v7.0).
- Assessment Criteria: Product Selection mandatory, Event Selection optional, Date Range Type mandatory (Case Receipt, Event Receipt, Case Locked, Creation, Safety Receipt Date), and Date Range offering the ICR list plus 'Signal Data', default Custom last one year (PVS-79070, v7.0).
- Case series for data analysis files and PVR templates are qualified the same way as the ICR alert, on locked versions (PVS-79070, v7.0).
- Reports & Analysis files from Assessment & References always pass INCLUDE_STUDY_DRUGS, IGNORE_STUDY_MED_TYPE and CONSIDER_POI_FOR_UNBLINDED as true, so counts match the ICR alert output (PVS-90000, fix v7.0).
- A user-selectable 'Include All Study Drugs Cases' parameter (unchecked by default, greyed out when Date Range is 'Signal Data', with sub-options 'Ignore Study Medication Type' and 'Consider only POI for Completed/Unblinded Studies' shown only when it is checked, changes audited) is specified in PVS-65798 (v7.2, status Open).
- Signal Assessment charts are removed; reports are generated through PVR and Spotfire from signal details (PVS-79070, v7.0). The v3.0 drill-down charts by age, seriousness, country, gender and PEC/scores over time (PVS-690, v3.0) and the medical concepts chart and tabulation (removed by PVS-4014, v4.0) are therefore no longer present.
- Generating a data analysis file without a product returns 'Please provide information for all the mandatory fields which are marked with an asterisk (*)' (PVS-85114, fix v7.0). Event is not required (changed by PVS-79070 in v7.0; previously PVS-38882 v6.2 blocked charts and data analysis without an event with 'Please enter the value for Event Selection to generate charts and the data analysis file.').
- The 'Data Analysis' button is disabled for signals originating from external data sources (FAERS, VigiBase, VAERS) (PVS-55895, fix v7.0).
- Data analysis is generated through PVR; the old PVS Data Analysis page is removed (PVS-30705, fix v6.1).
- Timestamps of data analysis files in Assessment & References and in the Analysis File Library use the user's preferred timezone (PVS-50847, fix v6.1).
- Signal Assessment Details labels are Source, Case Country, Patient Route, Medical History and Dosage Form, in sync with PVCM (PVS-59069, fix v6.2).
- Signal Assessment Details resolves Formulation and Route from the coded ID (FORMULATION_ID/ROA_ID) when the description column is blank (PVS-59084, fix v6.1).
- Re-enabling the Signal Assessment report disabled as part of PVS-55031 is specified in PVS-56099 (v7.2, status Open); Spotfire visualisations from the Assessment tab are in PVS-1696 (v6.5, status Open).

**Assessment & References: references and attachments**
- Reference Type is a mandatory dropdown configured in config.validatedSignal.referenceType, with defaults including 'Others' (data-migration default for attachments) and 'Reference' (data-migration default for reference URLs) (PVS-9703, v5.0).
- The Reference Type dropdown is sorted alphabetically regardless of configuration order (PVS-86982, fix v7.0).
- No Reference Type is pre-selected, and both UI and backend reject a reference or attachment saved without one (PVS-101805, fix v7.1.3).
- Attachment link, reference link and their descriptions accept up to 4000 characters; beyond 255 characters the display truncates with three dots and a hover window shows the full text with a scroll bar (PVS-9015, v4.7).
- Success messages read 'Attachment Saved Successfully' and 'Reference Saved Successfully' (PVS-42965, fix v6.1).
- Each reference attachment has one description; the tab shows and updates the latest saved description (PVS-83853, fix v6.2.2).
- HTM/HTML/MHT and JS files cannot be uploaded as signal attachments, regardless of signal.file.accepted.formats (PVS-90104, reported v6.1).
- Removing a reference or attachment asks for confirmation 'Are you sure you want to delete this <Entity Type>?' in a 'Delete <Entity Type>' popup with a red Delete button and Cancel (PVS-52941, v6.1; PVS-38021, v6.1).
- The remove icon in References sections (Alert Level Review and Signal Management) is at row level, as in Communications, not in the section header (PVS-86169, fix v7.0).
- Charts, tabulations and listings can be attached to a signal with one click per PVS-2059 (v6.5, status Open).

**Linked Configurations**
- The Linked Configurations tab lists linked alerts with Alert Name (hyperlink), Alert Criteria, Execution Date and Action (View/New Spotfire Analysis for Qualitative only); '+' icons under the Qualitative and Quantitative review sections open Qualitative, Quantitative, FAERS or EVDAS configuration, and the alert links to the signal after execution (PVS-3403, v4.0).
- 'New Analysis' for ICR alerts in Linked Configuration leads to the PVR case series, or is removed (PVS-30705, fix v6.1).
- VAERS and VigiBase alerts in Linked Configuration, behaving like Safety DB with New/View Analysis not applicable, are specified in PVS-13648 and PVS-13649 (v6.5, status Open).

**PBRER signal summary**
- Default columns per ICH: Signal term, Date detected, Status (new, ongoing or closed), Date closed, Source or trigger, Reason summary, Method of signal evaluation and Outcome if closed (PVS-7470, v4.5.2).
- A signal is included if it was detected in the reporting period, was validated, non-validated or closed in the period, or was detected before the period start and still open at period end; which statuses and dispositions count is configurable in the backend (PVS-7470, v4.5.2).
- Status is 'New' if detected in the period, 'New, Closed' if detected and closed in it, 'Closed' if detected before and closed in it, and 'Ongoing' if detected before and open at period end (PVS-7470, v4.5.2).
- Outcome concatenates Action Taken and Outcome and is filled only for closed signals (PVS-7470, v4.5.2).
- The title is centre-aligned 'Appendix C - Tabular Summary of Safety Signals that were New, Ongoing, or Closed during the Reporting Interval' with the reporting interval and product name (PVS-7470, v4.5.2).
- Only the event terms in the signal's event browser are shown in the PBRER signal summary (PVS-5553, v4.5).

**Signal Summary Report, Signal Tracker export and Signal Memo**
- The Signal Summary Report shows Signal Name, Product Name, Date Detected, Signal Source, Method of evaluation, Status (ongoing or closed), Closed date, Priority and Disposition, for reports from the reporting section and from individual signals, legacy signals included; Due date and Event names are removed (PVS-7981, v4.6.1).
- Signal ID appears before Signal Name in the Signal Summary Report (PVS-38023, v6.1).
- Regulatory Authority Name appears in the Signal Summary Report next to Action Taken and in the Signal Tracker export next to Additional Information/Comments (PVS-81036, v7.0).
- Signal Memo configuration has an optional 'Product' field searched from the product dictionary, shown as '<value> (<hierarchy>)' (PVS-71154, v7.0).
- The three memo email fields are merged into one 'Email' field; its icon opens a pre-drafted template popup (read-only when opened from the envelope icon, Reset restores default content) (PVS-71154, v7.0).
- Only the placeholders [Signal Name], [Signal Link] and [Product Name] (value only) are supported; they are replaced in the sent email and hidden from users (PVS-71154, v7.0).
- The Signal Memo Signal Source list offers only signal sources enabled in PV Admin (PVS-93050, fix v7.0).

**RMMs & Communications**
- The RMMs & Communications tab tracks risk minimisation measures (including local or country-specific RMMs) and partner communications (PVS-9702, v5.0).
- Type is mandatory; choosing LARMM opens a country popup (Save/Cancel) with a searchable list of all countries (PVS-9702, v5.0).
- Emails can be sent to internal or external partners about approved RMMs, and from the Communication section without an approval workflow (PVS-9702, v5.0).
- Deleting an RMM or Communication record asks for confirmation in the standard 'Delete <Entity Type>' popup (PVS-38021, v6.1).
- Automated push of PEC/signal fields to PV DataHub and PV Risk Manager is specified in PVS-2808 (v6.5, status Open).

**Action items**
- Action items can be assigned to a user or a user group; assigning to a group emails all members, reassignment emails the previous group members and the new assignees, and editing can switch between user and group assignment (PVS-2795, v4.0).
- Action items can be assigned to people not configured in PV Signal by typing an email address; an invalid address shows 'Entered email address is not valid', the address applies to that action item only, and those users receive the notification email (PVS-8517, v4.7).
- The action item popup shows what the item belongs to: Qualitative (alert type, alert name link, case number link), Quantitative (alert name, product, SOC, PT link), EVDAS (alert name, substance, SOC, PT link), Literature (alert name, article link), signal (signal name link, product, event) and ad hoc (alert name link) (PVS-7307, v4.6).
- The dashboard action list has an 'Entity' column (case number, event name, article title, signal name or ad hoc alert name) whose values open the entity in a new tab (PVS-7307, v4.6).
- The action list offers My Open Action Items (default: assigned to the user or their group), My All Action Items (open or closed assigned to the user/group plus all created by the user) and All Action Items; after reassignment the owner and all assignees still see the item (PVS-7405, v4.6).
- The Action List is reached from Events > Action Items and the My Inbox drill-down, with column headers 'Alert Name/Signal Name' and 'Type' (PVS-65893, fix v7.0); PVS-7405 (v4.6) first placed it under a 'Tasks and Calendar' menu.
- The Status field is shown by default in the action item popup; Completion Date is mandatory when Status is Closed, auto-populated with the current date and editable, accepts past dates only, and removing it on a Closed item shows 'Completion Date is required' (PVS-32965, v6.1; PVS-72173, fix v6.2).
- The popup shows 'Created by <User> on <timestamp>', and Completion Date is available wherever the popup opens (Alerts, Signals, Action Widget, Events, Calendar) (PVS-32965, v6.1).
- Standalone action items are created via 'Create Action Item' under the Events menu and the Calendar menu, and all operations are audited (PVS-32965, v6.1).
- Past dates are allowed when creating action items and meetings (PVS-32965, v6.1).
- Action item due dates are interpreted in the user's preferred timezone, so the Calendar shows the item on the chosen due date (PVS-91947, fix v6.1.1).
- In the Create Action popup, choosing Meeting fills Action Type with meeting titles followed by the meeting date in parentheses (DD-MON-YYYY), for normal and recurring meetings (PVS-887, v3.0).
- Create Action dropdowns show the placeholders 'Select Action Type' and 'Select Action' with no blank row, everywhere the modal is used (PVS-35227, fix v6.1).
- The Comments column of the Action List cannot be sorted (PVS-44829, fix v6.1).
- An action configured from the Action column applies to that PT only; there is no bulk action creation across selected PECs (PVS-100420, fix v7.1.1).
- Still Open in Jira: a QPVV or privileged role seeing all open actions (PVS-841, v6.5), an approval workflow for action items (PVS-2935, v6.5), action templates creating predefined tasks on signal creation (PVS-11699, v6.5), and central action management with bulk approval by safety leads (PVS-15064, v6.5).

**Meetings and calendar**
- All fields in the Meetings section can be sorted (PVS-1218, v3.0).
- In the Calendar widget, clicking an action opens the Edit Action popup and clicking a meeting opens Add Minutes, where only meeting minutes is editable (PVS-1586, v3.1).
- Meeting attendees can be non-PVS users added by email address (PVS-8517, v4.7).
- An 'Attachments' column listing all attachments of a meeting is specified in PVS-1752 (v6.5, status Open).

**Document Management System (DMS)**
- PV Signal integrates through a configurable API with a DMS to upload signal documents and reports in PDF, Excel and Word (PVS-2222, v4.0).
- An upload-to-DMS icon on Signal Management > Document Management and on PV Reports Integration report library prompts for folder, document name, description and format (PVS-2224, v4.0).
- Users can list documents sent to the DMS, search them and view or download them (PVS-2225, v4.0).
- 'Add from DMS' in Actions & Workflow attachments (PVS-2790) and group-based document archival (PVS-1693) are specified but Open (v6.5, status Open).

**Activities and audit**
- Signal Activities has a search box shown on click of the Search icon, as in Alert Activities and the Actions/Meetings sections (PVS-56015, fix v7.0).
- Spotfire file generation and report generation from Reports & Analysis are logged as signal activities (PVS-86146, fix v7.0).
- Activities entries carry the actual date and time of the change, and editing an associated object (e.g. a reference) also refreshes the signal's Last Updated timestamp (PVS-90096, fix v7.0).
- The Action ID is included in 'Action Created' and update activity entries (PVS-50006, fix v6.1).
- Activities entries for actions show the user assigned to the action at creation or update in the Current Assignment column (PVS-53944, fix v6.1).

**Signal deletion**
- A signal whose only linked cases were added manually is deleted directly; otherwise the message 'The current signal cannot be deleted as there are <Cases/PECs/Articles/Safety Observations> attached... See Details' names the linked entity types (PVS-42173, fix v6.1).
- Deleting one or several signals in a batch with an audit entry is specified in PVS-7864 (v6.5, status Open).

**Follow-up and reassessment of closed signals**
- Notification (application and email) when a case in a closed signal gets a follow-up, a view of the triggering case with case difference, and a reopen popup with reason checkboxes and mandatory justification are specified in PVS-742 (v6.5, status Open).
- Adding a follow-up to an existing signal from topics and signal listing, with closed/archived signals reassessed through a follow-up dialog with justification captured in the activity log, is specified in PVS-842 (v6.5, status Open).

**Ad hoc alerts and observations**
- Ad hoc alert configuration has signal tracking fields: Aggregate Report Start/End date, Last Decision Date (auto-filled from the last disposition change, blank initially), HA Signal Status (dispositions), Comments on HA Signal Status (over 4000 characters), HA Date Closed and Action Taken (multi-select), all shown on Alert Details (PVS-2621, v4.0).
- Ad Hoc Observations have Last Disposition Date ('-' when empty) and Due Date (DD-Mon-YYYY, shown even when the observation is closed and Due In is empty) as default columns at the end of the listing and of the details section (PVS-100010, v7.1.3).
- Both fields support sorting, filtering, the column selector and export, with Due Date exported without time, and apply to legacy observations through back-population after upgrade (PVS-100010, v7.1.3).

**Screen layout and configuration**
- Signal management tabs can be hidden, and Signal Information fields shown, according to system configuration (PVS-9633, v5.0).
- The signals review grid uses a pulldown menu instead of icons, and signal review options can be pinned and unpinned (PVS-9633, v5.0).

#### 7.6 — in progress (scope may change)
- Signal Validation Rules (hard checks): a "Signal Validation Rule" module under the Settings menu after Business Rules, laid out like the Business Rule screen, where admins define checks that must pass before a signal can be closed or routed and can make a signal read-only by rule; the landing screen title is "Signal Validation Rules" and the rule screen title "Signal Validation Rule" [Requirements Accepted] (PVS-41128).
- Signal Validation Rules list: a single flat list with Rule Name, Last Modified, Last Modified By, Status and Action columns, sorted by Last Modified descending, standard pagination, and the empty-state message "No signal validation rules configured. Use the + icon above to create one."; OOB rules are an org+tenant configuration in multi-tenant setups [Requirements Accepted] (PVS-41128).
- Example hard checks: Evaluation Method, Action Taken and Reason for Evaluation & Summary of Key Data required before closure, Signal Outcome linked to the header disposition, a Signal Management Document attachment required before closure, and a Literature Article required for literature-based signals; rules are evaluated on every signal save (action, workflow or disposition change, milestone date, action item, RMM update) within standard save response time [Requirements Accepted] (PVS-41128).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- Standalone Action Items: Add product selection, scheduling, copying, deleting → Backlog (PVS-96638).
- PV Literature - Downstream Signal Assessment → Backlog (PVS-101958).
- Safety Strategy configuration & maintenance → Backlog (PVS-103373).
- Action Item Creation at the time of alert generation → Backlog (PVS-103375).
- Safety Strategy| Detection plan configuration & maintenance → Backlog (PVS-103466).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| Signal Additional Information/Comments is a CLOB with no character limit; more than 8000 characters are accepted and no word counter limit applies (per PVS-13345). | Changed | PVS-34940, PVS-55107 | 6.0; 6.1 |
| Reason for Evaluation & Summary of Key Data accepts up to 32,000 characters and the counter reflects that limit. | Changed | PVS-94187 | 7.0 |
| The product browser on the Signal Configuration (Create Signal) screen is labelled 'Product Selection'. | Changed | PVS-82801 | 7.0 |
| Creating a signal without an event selection shows a warning message. | Changed | PVS-71111 | 6.2 |
| The signal module Product Dictionary allows other data sources, including company products, alongside JADER. | Changed | PVS-62040 | 6.1 |
| A signal created by attaching a case from ICR alert detail takes its product name from the product dictionary (name with formulation), not the raw case product name. | Clarified | PVS-87163 | 7.1 |
| Topic Category and Signal Outcome default values are maintained in the alert attributes default-values configuration (changed by PVS-89560 in v7.0; previously, in 6.x, pvsignal.freshBuild.topicCategory and pvsignal.freshBuild.signalOutcome drove them, outcomes absent from that list were deleted/disabled on startup, and client-specific values had to be added there to survive upgrade). | Changed | PVS-89560, PVS-72967, PVS-87034 | 7.0 (PVS-89560); 6.2.2 (PVS-72967) |
| Options disabled via alert.attributes.default.values in PV Admin are disabled on both the Signal Management and Adhoc Alert Configuration screens. | Clarified | PVS-99180 | 7.1.1 |
| Risk/Topic Categories deleted in PV Admin are removed from the PV Signal UI. | Changed | PVS-93031 | 6.1.1; 6.1.0.3 |
| Signal Outcome updates target the enabled codelist value when an enabled and a disabled value share a name; a Signal Workflow Log status saves without error when the signal has no Due Date. | Clarified | PVS-96922 | 7.1.1; 6.2.3.1 |
| A priority's default review period is limited so the due date cannot overflow the supported date range; priority changes are retained and visible. | Changed | PVS-44817 | 6.1 |
| Once a signal review is completed or closed, Due In is null and a priority change does not restart the due-in clock; in AOM PEC Review Compliance, PECs closed by the system at alert generation are never counted as late. | Clarified | PVS-70062 | 5.6.3.6; 6.2.2 |
| Closed signals have no Due In (DUE_DATE null); Due In on Signal Summary comes from DUE_DATE while Signal Operational Metrics Due Date uses ACTUAL_DUE_DATE. | Clarified | PVS-92449 | none (data migration) |
| On signal creation the Due Date is generated from Date Detected and priority and Due In is shown, even when the default initial disposition is flagged review-completed. | Clarified | PVS-101104 | 7.1.2; 6.1.1.4 |
| Due Date is added by the system to the Workflow Log dropdown when 'Display Due In' is true; configuring it manually as well produces a duplicate. | Clarified | PVS-72967 | 6.2.2 |
| Disposition change entries appear in the Signal Workflow Log only when pvsignal.showAutoGeneratedHistory is true; a change in PV Admin needs an application restart. | Clarified | PVS-100415 | none (configuration) |
| After upgrade every closed validated signal has Date Closed populated (actualDateClosed migrated for legacy signals). | Clarified | PVS-98571 | 7.1.0.2 |
| Undoing a signal disposition change also removes the Signal Outcome populated by that change. | Changed | PVS-56142 | 6.1 |
| Undo disposition restores the Detected Date to its pre-validation value together with Due In and Due Date when detected/validated date sync is enabled. | Clarified | PVS-89518 | 7.0 |
| Signal Summary Product Name sorting is case-insensitive. | Clarified | PVS-91867, PVS-96453 | 6.1.1; 6.1.0.3; 6.2.3 |
| The Signal Summary Status filter (Ongoing / Date Closed) matches the status shown on the UI, derived from the Date Closed workflow log, so legacy signals with a null stored status filter correctly. | Clarified | PVS-94096 | 7.1 |
| Before the PVS-94096 fix, the Status filter treated a signal as Ongoing only when validated_signal.signal_status was ONGOING, so migrated signals needed the status populated. | Clarified | PVS-98334 | none (data migration, reported 7.0.1.1) |
| Signal Summary search matches only visible signal columns; undisplayed product and event IDs are excluded. | Clarified | PVS-85234 | 7.0 |
| Signal Summary shows only signals shared with the user's user groups. | Clarified | PVS-93591 | none (not a defect) |
| The 'All' option is removed from pagination page-size dropdowns throughout the application. | Changed | PVS-91896 | 7.0 |
| Signal Share With is mandatory and never NULL (All Users, a TA or a GSL), and carries the red asterisk on create and update when Share With is enabled. | Changed | PVS-27782, PVS-88570 | 7.0 |
| A new signal with the same name as an existing one can be created from Alert Details and the case links to the new signal; the Disposition column signal hover shows Detected Date and Current Disposition. | Changed | PVS-32713 | 5.6.2 |
| Attaching to a closed signal prompts 'As this is a closed signal, please confirm if you would like to associate the <Case(s)/PEC(s)/Article(s)/Safety Observation(s)> with this signal.' | Clarified | PVS-42934 | 6.1 |
| Article IDs can be attached to a Safety Topic regardless of later edits and of Product or Product Group configuration. | Clarified | PVS-99313 | 7.1.2 |
| A PEC or case dissociated from a signal reverts to the alert's default disposition and is counted as Total Due in PEC/Case Review Compliance reports. | Changed | PVS-31611 | 6.0 |
| The signal tab is labelled 'Safety Observation', and reporting-module and signal reports use that label. | Changed | PVS-64027 | 7.0 |
| Case number hyperlinks in the Safety Observation (Validated Observations) tab show the case version on hover, as on ICR alert details. | Changed | PVS-42765 | 6.1 |
| Adding a case to a signal works when PVR is down, and a case number not in the database returns an 'Invalid Case Number' style message (also in ICR alerts). | Changed | PVS-42908, PVS-45960 | 6.1 |
| Safety Observation columns follow the Safety data-source field configuration; hiding one requires disabling it in the safety mart configuration. | Clarified | PVS-55131 | 6.1 |
| The case series of a PEC attached to a signal opens even when the PEC comes from an archived alert execution. | Clarified | PVS-70061 | 5.6.3.6; 6.2.2 |
| Signal assessment counts each case once (latest version in range), so characteristic counts match assessment details and the Data Analysis file; the assessment charts were later removed in v7.0 (PVS-79070). | Changed | PVS-29616 | 6.1 |
| Data analysis is generated through PVR; the PVS Data Analysis page is removed and 'New Analysis' for ICR alerts in Linked Configuration leads to the PVR case series or is removed. | Changed | PVS-30705 | 6.1 |
| The 'Data Analysis' button in Assessment & References is disabled for signals from external data sources (FAERS, VigiBase, VAERS). | Changed | PVS-55895 | 7.0 |
| Generating a data analysis file without a product returns 'Please provide information for all the mandatory fields which are marked with an asterisk (*)'. | Changed | PVS-85114 | 7.0 |
| Reports & Analysis files from Assessment & References pass INCLUDE_STUDY_DRUGS, IGNORE_STUDY_MED_TYPE and CONSIDER_POI_FOR_UNBLINDED as true, so counts match the ICR alert output. | Clarified | PVS-90000 | 7.0 |
| Data analysis file timestamps in Assessment & References and the Analysis File Library use the user's preferred timezone. | Changed | PVS-50847 | 6.1 |
| Signal Assessment Details labels are Source, Case Country, Patient Route, Medical History and Dosage Form. | Changed | PVS-59069 | 6.2 |
| Signal Assessment Details resolves Formulation and Route from FORMULATION_ID/ROA_ID when the description column is blank. | Changed | PVS-59084 | 6.1 |
| Success messages are 'Attachment Saved Successfully' and 'Reference Saved Successfully'. | Changed | PVS-42965 | 6.1 |
| Each signal reference attachment has one description; the latest saved description is shown and updated. | Clarified | PVS-83853 | 6.2.2 |
| The remove icon in References sections (Alert Level Review and Signal Management) is at row level, as in Communications. | Changed | PVS-86169 | 7.0 |
| The Reference Type dropdown is sorted alphabetically regardless of config.validatedSignal.referenceType order. | Clarified | PVS-86982 | 7.0 |
| Reference Type is mandatory for references and attachments, nothing is pre-selected, and UI and backend both validate it. | Clarified | PVS-101805 | 7.1.3 |
| HTM/HTML/MHT and JS files are blocked from signal attachment upload regardless of signal.file.accepted.formats. | Clarified | PVS-90104 | none (by design) |
| The Signal Memo configuration Signal Source list offers only enabled signal sources. | Clarified | PVS-93050 | 7.0 |
| Create Action dropdowns show 'Select Action Type' and 'Select Action' placeholders with no blank row, everywhere the modal is used. | Changed | PVS-35227 | 6.1 |
| The Comments column of the Action List cannot be sorted. | Changed | PVS-44829 | 6.1 |
| Action List (Events > Action Items and My Inbox drill-down) column headers are 'Alert Name/Signal Name' and 'Type'. | Changed | PVS-65893 | 7.0 |
| Completion Date is required when an action item status is Closed, and removing it shows the existing error message. | Clarified | PVS-72173 | 6.2 (closed as invalid) |
| Action item due dates are interpreted in the user's preferred timezone, so the Calendar shows the item on the chosen date. | Clarified | PVS-91947 | 6.1.1; 6.1.0.3 |
| An action configured via the Action column applies to that PT only; bulk action creation across selected PECs is not supported. | Clarified | PVS-100420 | 7.1.1 |
| Signal Activities has a search box shown on click of the Search icon. | Changed | PVS-56015 | 7.0 |
| Spotfire file and report generation from Reports & Analysis are recorded in signal activities. | Changed | PVS-86146 | 7.0; Lilly Interim Build 3 |
| Signal Activities entries carry the actual time of change, and editing an associated object refreshes the signal's Last Updated timestamp. | Clarified | PVS-90096 | 7.0 |
| The Action ID is included in 'Action Created' and update activity entries. | Changed | PVS-50006 | 6.1 |
| Activities entries for actions show the assignee at creation or update in the Current Assignment column. | Clarified | PVS-53944 | 6.1 |
| A signal with only manually added cases deletes directly; otherwise the deletion message lists the linked entity types dynamically; action status order is New, In Progress, Closed, Re-opened, Deleted. | Changed | PVS-42173 | 6.1 |
| A user with the Signal Management Reviewer role can save edits on the Signal Information screen and the automatic Signal Outcome save; the server no longer accepts only the Signal Management Configuration role for these actions. | Clarified | PVS-100379 | 7.6 |
| Saving a Signal Outcome links the signal to the active outcome row even when soft-deleted rows with the same name exist, so the outcome shows on the Signal Information tab. | Clarified | PVS-102485 | 7.6 |
| Ad-hoc Observation lists (Dashboard widget, Triggered Alerts, main grid) apply the top Search box and the column filters together. | Clarified | PVS-105194 | 7.1.3.2 |

#### Regression hotspots
- Due In and Due Date calculation across priority changes, review-completed dispositions, creation and undo produces repeated fixes (PVS-70062, PVS-101104, PVS-44817, PVS-89518).
- Signal Summary listing sort, filter and search behaviour, especially on Product Name and the derived Status column (PVS-91867, PVS-96453, PVS-94096, PVS-85234).
- Upgrade and migration of legacy signals leaves status, Date Closed or Due In fields inconsistent (PVS-98571, PVS-98334, PVS-92449, PVS-93591).
- Codelist-driven dropdowns (Signal Outcome, Risk/Topic Category, Signal Source) lose values or mishandle enabled/disabled entries across configuration sources and upgrades (PVS-87034, PVS-72967, PVS-96922, PVS-99180).
- Assessment & References references and attachments: Reference Type validation and ordering, description updates, success and remove UI (PVS-101805, PVS-86982, PVS-83853, PVS-42965).
- Assessment report and data analysis case counts or content diverge from ICR alert output or source data (PVS-90000, PVS-29616, PVS-59084, PVS-55895).
- Adding or associating cases, PECs and articles with signals, including closed signals and Safety Topics (PVS-42908, PVS-45960, PVS-99313, PVS-87163).
- Signal Activities entries missing detail or carrying wrong timestamps or assignees (PVS-50006, PVS-53944, PVS-86146, PVS-90096).

#### Data, DB & legacy-data notes
- IBD and Therapeutic Area group mapping import uses a new table IBDTA_GROUP_IMPORT; existing UD dropdown, date and text column data was migrated into dd_value_json, ud_date_json and ud_text_json (PVS-81036, v7.0).
- The legacy Date Closed migration (actualDateClosed) failed until fixed because the changeset referenced dd_value_json before it was created (PVS-98571, fix v7.1.0.2).
- Signal Summary Due In reads DUE_DATE and Signal Operational Metrics reads ACTUAL_DUE_DATE; a migration that populated DUE_DATE for closed signals produced negative Due In (PVS-92449).
- Migrated signals with NULL validated_signal.signal_status were not returned by the 7.0.x Status filter (PVS-98334); the derived-status filter in v7.1 removes that dependency (PVS-94096).
- Assessment Criteria advanced options are stored per user as SignalAssessmentOptions in user preferences; no impact on legacy data or previously generated files (PVS-79070, v7.0).
- Ad Hoc Observations Last Disposition Date is back-populated for existing observations from the last disposition-change activity; changes are application-side with no DB impact (PVS-100010, v7.1.3).
- Signal creation without product for blinded/redacted ICR cases applies only to new data; the recorded risk is exposure of product information in a signal created by a blinded user (PVS-59266, v7.0).
- Signal Memo reports are generated on demand, so memo changes have no legacy-data impact; existing client memo configurations keep working after upgrade (PVS-71154, v7.0).
- Signal Summary Report field changes also apply to legacy signals (PVS-7981, v4.6.1).
- Planned 7.6 Signal Validation Rules must evaluate all active rules on every signal save within standard save response time (PVS-41128).

---

### ⚙️ Business Rules

**Scope:** configuration and execution of product and global business rules that evaluate alert PECs and cases against count, score, case-field and review-history conditions and automatically apply dispositions, signal associations, tags, categories and formatting.
**Coverage:** 39 delivered stories (26 Closed, 13 with fixVersion ≤ 7.2 still open in Jira) · 0 7.6 stories · 19 behaviour-relevant bugs · releases v3.0–v7.2 (last Closed story v7.0, bug fixes to v7.1.2)

#### How it works today
Administrators maintain rules under Settings > Business Rule, either as product rules for selected products, families, ingredients or product groups, or as data-source-specific global rules that run for all products; each rule holds sub-rules that combine conditions (counts, algorithm scores, case attributes, previous periods, review history) with actions. When an alert executes, qualifying rules are evaluated for each PEC or case and their actions are applied: disposition and workflow changes (auto-routing, including association to existing signals), tags, alert-specific categories and colour formatting. An enabled global rule takes priority over product rules for its data source, and since 6.1.1/7.0 every global sub-rule belongs to one or more Business Rule Groups ('Standard Rule' by default) so that an aggregate alert can run only selected global rules or groups. Rules exist for Safety DB, FAERS, EVDAS, VAERS, VigiBase and JADER, with a fixed execution order across sources in integrated alerts, and rule changes and rule-driven actions are audit logged.

#### Capabilities and business rules

**Rule list and administration**
- The menu is 'Business Rule', the listing is titled 'Business Rule List' and the create button is 'New Product Rule' (PVS-3346, v4.0); global rules are created with 'New Global Rule' and show 'Global Rule' in the Product column of the listing (PVS-1475, v4.0).
- Rules and their sub-rules can be enabled or disabled from the rule list page, and all such activity is audit logged (PVS-1078, v3.0).
- The Custom SQL Query text box is not present on Add Business Rule (PVS-3345, v4.0).
- The Settings > Business Rules search box matches sub-rules as well as top-level rules (PVS-92059, v7.0).
- The sub-rule listing for global rules (aggregate alerts across all data sources and EVDAS alerts) shows a 'Rule Groups' column after Rule Name, with linked rule groups comma-separated (PVS-85090, v7.0).

**Global and product rules, rule selection**
- Global rules are data-source specific, carry sub-rules and run for all products (Product, Family or Ingredient); when a global rule is enabled only the global rule is applied, even if product rules exist; the applied global rule is recorded in the PEC/Case History popup and in the audit log (PVS-1475, v4.0).
- For product rules, evaluation first selects every product rule whose product selection (product group or families) qualifies for the alert and then applies its sub-rules that match the alert type, so several product rules can apply to one alert (PVS-91307).
- A rule cannot be saved with products selected from different dictionary hierarchies, and rules apply only where their hierarchy level directly matches the alert's hierarchy (PVS-95847, v7.1.1).
- Product groups can be combined in one rule only if they share the same Multiple Ingredient setting; legacy groups without the flag count as non-multi-ingredient (PVS-100759, v7.1.2).
- EVDAS business rules allow several substances in the Product Dictionary, so PECs can be flagged based on multi-ingredient configuration (PVS-41840, v6.1).

**Alert-level business rules and Business Rule Groups**
- Global sub-rules have a mandatory 'Business Rule Group' field next to Rule Name: a text input with Save-on-Enter that takes several values, allows values to be removed and treats names as case insensitive; it applies to global sub-rules for ICR, aggregate (all data sources) and EVDAS alerts and not to product rules (PVS-94741, v6.1.1; PVS-11316, v7.0).
- A new sub-rule page is pre-populated with 'Standard Rule', the out-of-the-box group on all PVS installations, which can be removed or supplemented with other groups (PVS-94741, v6.1.1; PVS-11316, v7.0).
- On upgrade, existing global rules are populated with 'Standard Rule' (editable), and 'Standard Rule' is selected by default in existing enabled global rules and existing aggregate alerts (PVS-94741, v6.1.1; PVS-11316, v7.0).
- In aggregate alert configuration the user selects the applicable global rules or rule groups, and only those global rules execute for that alert (PVS-11316, v7.0; PVS-94741, v6.1.1).
- Alert-level rules and rule groups can be changed when editing a hierarchy alert, for subsequent runs; template protection does not hide the option (PVS-98933, v7.1.1).

**Conditions: attributes and operators**
- Qualitative sub-rule dropdowns: Category is static per data source; the Query Criteria attribute lists saved queries (PVA only) with operator and value disabled; Review State lists workflow states with operator and value disabled; Last Review Duration enables only operator and value; justification is selected or typed; actions come from a preconfigured list (PVS-1199, v3.0).
- The 'Review State' attribute is labelled 'Last Review Disposition' on the rule screen for both Quantitative and Qualitative rules (PVS-3344, v4.0).
- For qualitative alerts, rule history (e.g. Last Review Disposition) is kept at alert level, so rule-driven changes in one alert do not affect other alerts for the same product (PVS-3368, v4.0).
- Last Review Duration sub-rules read the product, event and review-period end date from the previous execution's ACTIVITIES records (PVS-93043, v6.1.1).
- Quantitative rules offer 'Listedness' (Yes/No, also for EVDAS, Algorithm category), 'DME' (matches the DMEs configured in important events) and 'Positive Re-challenge' (Yes/No, Counts category, from the +ve rechallenge field), all driving auto-routing (PVS-4012, v4.0).
- 'New Event' (Yes/No) under Algorithm for Quantitative and EVDAS product and global rules: Yes applies the rule's actions only to events appearing for the first time for the product in the alert; No targets events that are not new (PVS-8369, v4.7).
- All stratification parameters are selectable under Algorithm for Quantitative and FAERS rules: PRR/ROR/EBGM with 05/95 bounds by Male, Female, Adult, Elderly, Unknown, plus DME and Chi-Square (PVS-4470, v4.5); PRR(MH) and ROR(MH) are no longer listed (PVS-8468, v4.7).
- EBGM subgroup scores (gender and age range) are offered as attributes only when configured in the backend for Safety DB and FAERS (PVS-8468, v4.7).
- Text fields support Is Empty, Is Not Empty, Contains, Does Not Contain, Does Not Start With, End With and Does Not End With for EVDAS (SDR, Changes, IME/DME, SDR Paed, SDR Geriatr, Listed) and Safety DB/FAERS (DME, Listedness); Is Empty and Is Not Empty are available for all numeric count and algorithm fields; for product and global rules on create and edit (PVS-6792, v4.7).
- Conditions on algorithm and score values compare the full decimal value (PVS-92843, v6.1.1).
- A PEC is flagged only when every outer block of a multi-block rule is satisfied (PVS-93614, v6.1.1).

**Previous periods, thresholds and prior categories**
- The '% Increase from Prev Period' operator takes a percentage in the threshold field, and New Counts and Cumm Counts are available under the Counts category for percentage-change rules (PVS-4470, v4.5); rules accept a percentage for % increase from the current or previous period (PVS-10755, v5.0).
- For Algorithm and Counts categories the Threshold field is a single-select, searchable combo box listing other counts and scores (subgroups, previous periods, lower/upper bounds), e.g. 'Previous Period EB05' against current 'EB05', or a typed value that is not stored in the list; only the latest previous period is compared (PVS-9101, v4.7).
- On the first run of an alert, previous-period counts are treated as 0, so current-versus-previous-period rules can qualify PECs on that run (PVS-18736, v6.0).
- 'Previous Period Category' (alert specific) and 'All Periods Category' (global and alert specific) under Algorithm let product and global rules on Safety DB, FAERS and EVDAS (product groups) avoid re-flagging a PEC already categorised; private categories are excluded, manual and auto-tagged categories both count, the threshold lists preconfigured categories (searchable, multi-select, ad-hoc addition per configuration) and operators run from Is Empty to Not Equal To (PVS-10755, v5.0).

**Data sources and integrated alerts**
- EVDAS rules cover all eRMR counts and algorithms plus 'SDR ALL' and 'Changes'; matching PECs are auto-routed and audit logged (PVS-3218, v4.0).
- EVDAS product and global rules offer the eRMR Algorithm attributes IME/DME, Relative ROR - Paed vs Others, SDR Paed, Relative ROR - Geriatr vs Others and SDR Geriatr, and the Counts attributes Tot Spont Europe, N America, Japan, Asia and Rest (PVS-5177, v4.5).
- VAERS is available in New Product Rule and New Global Rule when configured at system level; VAERS sub-rules are of alert type Aggregate, with the safety options restricted to VAERS fields; Aggregate Alert Reviewer, Aggregate Alert Viewer and View All roles cover VAERS, a 'VAERS Alert Configuration' role exists, and email configuration supports VAERS and integrated alerts (PVS-12391, v5.3).
- VigiBase product and global rules (Aggregate sub-rules only) use the VigiBase score and count fields and can compare current with previous period fields; VigiBase fields are hidden when the data source is not configured (PVS-13641, v5.5).
- JADER product and global rules (Aggregate type, JADER-applicable fields only) execute only when JADER is part of the alert; the reviewer, viewer and View All roles cover JADER, a 'JADER Alert Configuration' role exists, admins can perform all JADER activities by default and email configuration supports JADER; available only when JADER is enabled at system level (PVS-15118, v6.1).
- FAERS fields appear in Business Rules only when signal.faers.enabled is true (PVS-101900).
- In integrated alerts rules execute in the order Safety DB, EVDAS, FAERS, VigiBase, or Safety DB, EVDAS, VAERS, VigiBase when VAERS is configured (PVS-13641, v5.5; PVS-12391, v5.3).

**Actions: dispositions, tags, categories and formatting**
- Selecting workflow state 'Validation' with a disposition that has Validated Confirmed checked prompts for Signal name (select or create) and Medical Concept (select), as in the workflow change popup (PVS-1060, v3.0).
- The Action section has an optional, multi-select, type-ahead Tag field (new tags can be created) for Qualitative and Quantitative rules, not EVDAS; when the rule matches, its tags are appended to the case/PEC without duplicating existing tags, and the addition is audit logged (PVS-3353, PVS-3378, v4.0).
- Rule tag values are matched after trimming whitespace, and a missing tag id is caught before save, so a misconfigured tag does not fail the whole aggregate alert (PVS-100015, v7.1.2).
- Rules can assign alert-specific categories and subcategories; auto-tagged categories can be edited or deleted only by admin users (greyed out for others), do not propagate to a new version of the same case, and for quantitative alerts are not carried from a review-completed PEC in the previous alert version to the latest version (PVS-9631, v4.8).
- On every ICR alert run, business rules are re-evaluated per case: categories applied by a rule are refreshed and removed if the rule no longer matches, while manually added categories stay (PVS-18453, v6.0; PVS-33924, v5.6.3).
- Business rule colour formatting applies to New Counts and Scores on Alert Details for ICR and Aggregate global and product rules (PVS-56926, v6.1).
- Business rules cannot create actions (the Action creation option is removed) and cannot create adhoc signals (the Adhoc Signal option is disabled) (PVS-54074, PVS-56126, v6.1).

**Auto-routing to signals**
- A 'Last Signal Review Disposition' category for aggregate alerts (all data sources) and EVDAS alerts lets later runs route PECs back to their earlier signal and disposition, with dispositions selected as for Last Review Disposition (PVS-17284, v5.6).
- The checkboxes 'Split Signals to PT Level', 'Associate PECs to Closed Signals' and 'Associate multiple Signals to PECs' are checked by default and audited (PVS-17284, v5.6).
- When a rule moves a PEC to a validated-confirmed disposition, qualifying signals are associated automatically: those whose product of interest matches the alert and whose SMQ/HLGT/HLT/PT includes the qualified event, or whose events match the events configured in the alert (PVS-17284, v5.6).
- With a validated-observation disposition (e.g. Safety Topic) as the rule action, selecting a signal is optional and no warning appears on save; hovering over a signal linked to a PEC, case or article shows its current disposition (PVS-17284, v5.6).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-1497 · 6.5 · Open · 'Case Field' category for quantitative auto-flagging on case data fields.
- PVS-1687 · 6.5 · Open · Auto-mark PECs with IME/DME events as high priority.
- PVS-3220 · 6.5 · Open · Export all business rules to Excel/PDF/Word.
- PVS-3222 · 6.5 · Open · Activity log entry per alert whenever business rules execute.
- PVS-3226 · 6.5 · Open · Distinct colour per tag.
- PVS-3347 · 6.5 · Product Owner Reviewed · Priority dropdown in the rule Action section.
- PVS-5893 · 6.5 · Open · Rules comparing counts and scores across data sources in one condition.
- PVS-6889 · 6.5 · Open · Operators Not Equal to, Does not Contain, Contains, is Empty, is not Empty.
- PVS-9600 · 6.5 · Open · Multi-select data sources and source-suffixed attributes for integrated review.
- PVS-9628 · 6.5 · Open · Sequential execution of global then product rules.
- PVS-11062 · 6.5 · Open · 'Break After Rule for All Data Sources' checkbox for integrated review.
- PVS-12873 · 6.5 · Open · Enable product-specific and global rules in parallel.
- PVS-34882 · 7.2 · Ready for Design Development · Product rule category applied only to the rule's ingredient cases in multi-ingredient ICR alerts.

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| The Settings > Business Rules search box matches sub-rules as well as top-level rules. | Changed | PVS-92059 | 7.0 |
| The global-rule sub-rule listing (aggregate alerts across all data sources and EVDAS alerts) shows a 'Rule Groups' column after Rule Name, listing linked rule groups comma-separated. | Changed | PVS-85090 | 7.0 |
| Alert-level business rules and rule groups can be updated when editing a hierarchy alert, for subsequent runs; template protection no longer hides the option. | Changed | PVS-98933 | 7.1.1 |
| Product rule evaluation first selects every product rule whose product selection (group or families) qualifies for the alert, then applies its sub-rules matching the alert type; several product rules can apply to one alert. | Clarified | PVS-91307 | - (as designed) |
| Rule configuration cannot be saved with products from different dictionary hierarchies; rules apply only where the hierarchy level directly matches the alert's hierarchy. | Changed | PVS-95847 | 7.1.1 |
| Product groups can be mixed in a rule only if all share the same Multiple Ingredient setting; legacy groups without the flag are treated as non-multi-ingredient. | Clarified | PVS-100759 | 7.1.2 |
| EVDAS business rules allow several substances in the Product Dictionary, so PECs can be flagged based on multi-ingredient configuration. | Changed | PVS-41840 | 6.1 |
| Conditions on algorithm/score values compare the full decimal value; a PEC qualifies whenever its actual score meets the threshold. | Clarified | PVS-92843 | 6.1.1; 6.1.0.3 |
| All outer blocks of a rule are evaluated, and a PEC is flagged only when the complete rule is satisfied. | Clarified | PVS-93614 | 6.1.1; 6.1.0.3 |
| On an alert's first run, previous-period counts are treated as 0 (not null), so current-versus-previous-period rules can qualify PECs. | Changed | PVS-18736 | 6.0 |
| Last Review Duration sub-rules read product, event and review-period end date from the previous execution's ACTIVITIES records; migrated alerts need activity data for previously reviewed PECs or the rule cannot evaluate them. | Clarified | PVS-93043 | 6.1.1; 6.1.0.3 |
| FAERS fields appear in Business Rules only when signal.faers.enabled is true; the flag also controls FAERS field seeding into AGG_RPT_FIELD_MAPPING at startup. | Clarified | PVS-101900 | - |
| After an upgrade, Control Panel > Business Rules Migration > Start Migration (part of IQ) must be run to convert legacy rule fields; until then those fields are blank and not applied in alerts. | Clarified | PVS-94769 | - |
| On every ICR alert run, rules are re-evaluated per case; rule-applied categories are refreshed and removed when the rule no longer matches, and manually added categories are retained. | Changed | PVS-33924, PVS-18453 | 5.6.3; 6.0 |
| Rule tag values are matched after trimming whitespace and a missing tag id is caught before save, so a misconfigured tag does not fail the whole aggregate alert. | Clarified | PVS-100015 | 7.1.2 |
| Business rule colour formatting applies to New Counts and Scores on Alert Details for ICR/Aggregate global and product rules. | Clarified | PVS-56926 | 6.1 |
| The Action creation option is removed from business rule configuration. | Changed | PVS-54074 | 6.1 |
| The Adhoc Signal option in rule actions is disabled; business rules create no adhoc signals. | Changed | PVS-56126 | 6.1 |

#### Regression hotspots
- Rule evaluation of conditions: decimal thresholds, multi-block rules and first-run previous-period values (PVS-92843, PVS-93614, PVS-18736).
- Product selection matching across hierarchies, product groups and multi-ingredient settings (PVS-91307, PVS-95847, PVS-100759, PVS-41840).
- Upgrade, migration and configuration flags leaving rule fields blank or rules unable to evaluate (PVS-94769, PVS-93043, PVS-101900).
- Rule-applied categories carried over between ICR runs instead of being re-assessed (PVS-18453, PVS-33924).
- Rule actions: action templates, adhoc signals and tags (PVS-54074, PVS-56126, PVS-100015).
- Alert-level rule groups in listings and hierarchy alerts (PVS-85090, PVS-98933).

#### Data, DB & legacy-data notes
- Alert-level business rules add a 'Business Rule Groups' field to rule information and an 'alertLevelBusinessRules' field to the configuration and executed configuration; no DB changes (PVS-11316, PVS-94741).
- Legacy data: 'Standard Rule' is selected by default in existing enabled global rules and existing aggregate alerts after upgrade (PVS-11316, PVS-94741).
- JADER rule matching uses RuleDataDTO field values and threshold values from the cache service; app side only, no DB impact (PVS-15118).
- Legacy rule fields need the Control Panel Business Rules Migration step after upgrade (PVS-94769), and migrated alerts need ACTIVITIES data for Last Review Duration rules (PVS-93043).
- Recorded risk: incorrect business rule or alert configuration can mis-flag drug-event combinations and leave potential signals out of review, impacting patient safety (PVS-11316, PVS-94741).

---

### 🔄 Disposition & Workflow

**Scope:** configuration and use of dispositions, workflow rules and workflow groups, justifications, priority and Due In, assignment, bulk and alert-level disposition, undo, e-signature, comments and history, and the signal and alert-level workflow states across the alert review screens and Signal Management.
**Coverage:** 44 delivered stories (31 Closed, 13 tagged 6.5 but still open in Jira) · 1 7.6 story · 33 behaviour-relevant bugs · releases 3.0–7.0 (bug fixes to 7.1.2)

#### How it works today
Since 4.0 the review process is driven by dispositions alone: every case, PEC, observation or article has a current disposition, and the reviewer moves it on by clicking one of the target disposition icons that the workflow rules offer to the user's workflow group, picking a justification from the list linked to that disposition. Administrators configure dispositions (abbreviation, colour, Review Completed and Validated Confirmed flags), workflow rules (incoming to target disposition), justifications, priorities with per-disposition review periods that drive Due In, and workflow groups that hold the default, auto-route and alert-level dispositions per alert type. On the review grids users change disposition, priority, assignment and comments inline without a page reload, run bulk or alert-level disposition updates, undo their own latest disposition change, and see every change in History and the Activities log. Signal Management can optionally run a signal workflow of states and rules, and from 7.0 an alert-level review workflow (State field, Alert Review page, 'Alert Workflow Executor' role) can be enabled from the control panel for Individual Case and Aggregate alerts.

#### Capabilities and business rules

**Disposition configuration**
- Each disposition has a 'Review Completed' checkbox, unchecked by default; dispositions with it checked count as completed review and unchecked ones as pending on Qualitative, Quantitative and EVDAS review (PVS-2393, v4.0).
- Checking Validated Confirmed or Closed on a disposition auto-checks Review Completed, and the user can uncheck it (PVS-2393, v4.0).
- Each disposition has an Abbreviation (1 to 3 characters) and a Color, both shown on the review screens (PVS-3713, v4.0).
- Disposition text is shown in the configured colour both in the grid Disposition column and in the dropdown used to change it (PVS-93619, v7.0).
- The Validated Confirmed flag controls where a disposition can be picked: alert default, Auto Route and Alert Level Disposition lists show only dispositions with Validated Confirmed unchecked, and Signal Disposition(Default) / Signal (Default) shows only dispositions with it checked (PVS-4573, v4.1; PVS-9404, v4.7).

**Disposition-only review (workflow states removed in 4.0)**
- Workflow configuration and all workflow state references are removed from settings and review screens; review is driven by dispositions only (PVS-3713, PVS-3581, v4.0).
- The Workflow State column is removed from the Quantitative, Qualitative, EVDAS and Adhoc review screens, including Add/Remove Columns; 'Current Disposition' is an optional column in Add/Remove Columns (PVS-3581, v4.0).
- 'Workflow State' is replaced by Disposition in Dashboard charts, Inbox notifications and emails, exports from the alert details screen, Stats Comparison and Signal Management, where the 'Workflow State' popup is replaced by the disposition change icon (PVS-3747, v4.0).
- In Business Rules, the rule attribute 'Last Review State' is renamed 'Last Review Disposition' and the 'Workflow State' section is removed from Actions (PVS-3747, v4.0).
- PVS-853 (v3.0) made Signal, Medical Concepts, Product (auto-filled) and Justification mandatory, with the warning 'Please fill the mandatory fields marked with asterisk', when an alert item was moved to workflow state 'Validation' with disposition 'Validated Signal'; the workflow-state popup it applied to was removed in 4.0 (PVS-3581, PVS-3713).

**Workflow rules and workflow groups**
- A workflow rule maps an Incoming Disposition to a single-select Target Disposition; the Allowed Disposition and Action Template fields are removed (PVS-3713, v4.0).
- 'Signal Category' is renamed 'Workflow Group' (multi-select); the target dispositions a user sees depend on the user's workflow groups per rule, filtered by Workflow Group and then Allowed Groups (PVS-3713, v4.0).
- The grid shows the target disposition icons allowed by the configured rules; clicking one changes the disposition without a page refresh, and a justification menu is shown unless the workflow is a simple workflow (PVS-3581, v4.0).
- 'Disposition To' icons/options are shown in the same fixed order for all users (PVS-99531, v7.1.2).
- A Workflow Group in Group Management carries Disposition(Default) (mandatory), Auto Route disposition (optional, excludes the selected default), Signal Disposition(Default) (mandatory), multi-select Alert Level Disposition and a Justification text area (PVS-4573, v4.1).
- Auto Route disposition and Justification are disabled until a default disposition is selected; Justification becomes mandatory once an Auto Route disposition is selected and has the same length restriction as the standard justification field (PVS-4573, v4.1).
- Default dispositions are configured separately per alert type in a Dispositions section: Qualitative (Default), Quantitative (Default), Literature (Default), EVDAS (Default), Adhoc Review (Default) and Signal (Default); AutoRoute disposition and AutoRoute Justification are disabled by default (PVS-9404, v4.7).
- The Group Management listing adds the columns Disposition(Default), Auto Route disposition, Justification, Signal Disposition(Default) and Alert Level Disposition after 'Allowed Products'; opening a Workflow group from its Name link shows only workflow-group columns (PVS-4721, v4.1).
- Product hierarchy alerts respect the workflow group check: alerts generated for the product assignments of one workflow group are not visible to users of another workflow group (PVS-90794, v7.0).

**Default and auto-routed dispositions**
- Qualitative alerts start in the workflow group's default disposition instead of 'New', and new signals get the workflow group's default signal disposition (PVS-4539, v4.1; per alert type from PVS-9404, v4.7).
- Clicking Case(f/u#) in Qualitative alert details moves the case to the configured Auto Route disposition when its current disposition is the group default; the configured justification is attached only when Force Justification is set (PVS-4539, v4.1).
- The automatic change and its justification are recorded in Activities with Performed By = 'System', and the case assignee is notified by email; with no Auto Route disposition or justification configured, the existing behaviour applies (PVS-4539, v4.1).

**Justifications**
- When Alert Workflow or Signal Workflow is checked in the justification popup, a multi-select (non-mandatory) links the justification to one or more of all configured dispositions (PVS-4283, v5.0).
- On disposition change in all alert detail screens and Signal Management, only the justifications linked to the selected disposition are listed, in alphabetical order; a justification with no linked disposition is not available for any disposition (PVS-4283, v5.0).
- In Business Rules actions, the justification dropdown for a selected disposition follows the same linkage (PVS-4283, v5.0).
- Justification text can be edited inline on the grid and saved (PVS-3581, v4.0); justifications longer than 100 characters show a tooltip (PVS-3588, v4.0).
- Justifications of previous disposition and priority changes can be edited in History through a pencil icon (check icon saves, cross cancels) for Qualitative, Quantitative and EVDAS alerts, and from the Case Detail screen for Qualitative alerts; every edit appears in Activities (PVS-4013, v4.0).

**Priority, review period and Due In**
- Priority is changed from a hover context menu on the current priority icon in the Priority column, with a sub-menu of preconfigured justifications, on Qualitative, Quantitative, EVDAS and Adhoc review; justification can be edited inline with Save/Cancel (PVS-3588, v4.0).
- On a priority change, Due In refreshes and the updated row moves to the top (PVS-3588, v4.0).
- In Priority configuration the review period is labelled 'Default Review Period'; clicking it opens rows of Disposition (multi-select of all configured dispositions) and Review period (In days, numeric only), with the + icon only on the latest row (PVS-9456, v4.7).
- A disposition row without a review period is rejected with 'Review period is mandatory for each disposition' (PVS-9456, v4.7).
- The review period is calculated from the priority and disposition combination and can be split between reviewers by disposition, so the due date follows the current disposition rather than only the execution date (PVS-3714, PVS-9456, v4.7).
- For a PEC, Due In counts from the alert execution date and priority; moving a PEC from Review Not Required back to Review Required does not restart the due period (PVS-87884).
- When the priority or due-date configuration is changed, Due In of PECs in the latest alert version is recalculated from the new priority instead of being carried forward from the previous run (PVS-23971, v6.2).
- The Signal Widget shows a 'Due In' field (PVS-79048, v7.0).

**Follow-up and carry-forward of dispositions**
- When a new significant follow-up arrives, a case keeps its disposition from the prior execution if its review is in progress, and moves to the initial/default disposition only if the prior review was complete (Reset Review Process flag, qualitative only) (PVS-3714, v4.7).
- Administrators can define the dispositions from which a case returns to the default system disposition, with due dates reset, when a new significant follow-up is available (PVS-9456, v4.7).
- On the next aggregate run, the carried-forward disposition is taken from the most recent product_event_history row by last_updated (PVS-104249).
- Articles that qualify again in a new Embase run reset to the default 'Require Review' disposition whatever their previous disposition (PVS-94578, v7.0); a previous Validated Confirmed disposition is retained when the article re-qualifies, including when the disposition or signal was updated while the alert was archived (PVS-98940, v7.1.2).

**Bulk update**
- The grid-bar bulk update icon is removed from Adhoc, Qualitative, Quantitative and EVDAS review; a disposition, priority, assignment or comment action on multi-selected rows prompts OK/Cancel with radio options Current vs Selected (Cases/PECs/Observations/Articles) (PVS-3582, v4.0).
- Bulk update applies only to the selected or visible rows and requires them to share one disposition ('Selected PECs/Cases are not in same disposition.' otherwise); it runs without page refresh, shows a notification and is logged in Alert Activity (PVS-3582, v4.0).
- Bulk disposition in Embase alerts works in Abstract View: all selected articles are updated and the 'Apply to All' popup appears (PVS-98330, v7.1.1).
- Bulk disposition across PECs of several products in a grouped alert updates the Requires Review counts, so My Inbox and the alert dashboard summaries agree (PVS-97929, v7.0.1.4).

**Alert Level Disposition**
- An 'Alert Level Disposition' icon appears in the Qualitative, Quantitative, EVDAS and Literature alert details grid bar only when Alert Level Disposition is configured in the user's workflow group; clicking it lists those dispositions as a context menu (PVS-4537, v4.1).
- Selecting a disposition updates all Cases/PECs/Observations of the alert except those whose current disposition has Review Completed enabled (PVS-4537, v4.1).
- The standard disposition change applies, including justification and signal attachment for validated observations, and existing workflow rules for the target dispositions are overridden (PVS-4537, v4.1).
- Every Alert Level Disposition update is captured in the Activities tab, and the feature is also available on archived alerts (PVS-4537, v4.1).

**Undo Disposition Change**
- 'Undo Disposition Change' in the context menu reverts the latest disposition change on current alerts only, for all alert types (aggregate all sources/integrated, EVDAS, ICR, Ad-Hoc but not OnDemand, literature) and on signals (PVS-18257, v5.6).
- The option is enabled only for the user who made the latest disposition change and for admin users (PVS-18257, v5.6).
- A justification is mandatory, up to 8000 characters with a counter; Close cancels without undoing (PVS-18257, v5.6).
- On undo, Justification, Last Disposition Date, Performed by and Current disposition revert to the previous state and History/Activities show the undo; with DSS / auto proposed disposition enabled, Disposition (Proposed) shows the correct value after undo, and due dates and dashboard are affected (PVS-18257, v5.6).
- Undo applies to one case/PEC at a time; with multiple rows selected the warning 'Undo Disposition Change is not applicable when multiple rows are selected' is shown, for all alert types (PVS-37044, v6.0).
- PVS-21700 (v5.6) records the client request to prevent inadvertent disposition selection, with Undo as the proposed remedy (PVS-21700, v5.6).

**E-signature (Approval Required)**
- The Approval Required option is removed from workflow configuration (changed by PVS-54684 in v6.1, see Other / Cross-cutting; previously a workflow rule had an 'Approval Required' checkbox that made every transition under the rule ask for username and password, with an error on a wrong password, superseding PVS-SR-09 of PVS-RS-4.0, PVS-4016, v4.0).
- The approval-required e-signature prompt was clarified to accept valid credentials in SSO environments; the bug's RCA records it as not applicable (PVS-40969, v6.1).

**Assignment and sharing**
- A user or a user group can be the assignee on Qualitative, Quantitative (incl. FAERS) and EVDAS configuration, New Adhoc Review, New Signal and the Assigned To field of all review screens (PVS-2794, v4.0).
- Assigned To is an inline dropdown of users and groups with the current assignee preselected; a change applies without page refresh, shows a notification, is activity-logged and emails the old and new assignees (all group members, common members once) (PVS-3585, v4.0; PVS-2794, v4.0).
- The Assigned To dropdown supports searching for and selecting both users and user groups (PVS-98649).
- On alert execution, PECs/cases are auto-assigned from the current Product Assignment configuration, not from the assignee in the previous alert version's history (PVS-25520, v5.4.1.5/5.6.2).
- When an alert is shared read-only with a user and with full access to a user group containing that user, the user gets full access (PVS-83992, v7.0).
- With secondary assignment disabled, sharing a child hierarchy alert from Aggregate Review does not add the shared user to the Share With list of the grouped (parent) alert (PVS-81142, v7.0).

**Assignment-based filtering**
- A multi-select type-ahead 'Select Users' dropdown is on the ICR, Aggregate, EVDAS, Literature and Ad-hoc Review pages, Signal Summary, Signal Widget and Alert Widget, next to the existing Search field (PVS-36117, v6.1).
- Options, in order: Mine (I'm the owner), Assigned To Me, Shared With Me, Assigned to User Group, Assigned to User; user and group lists are sorted alphabetically, and the default listing stays owner plus shared (PVS-36117, v6.1).
- Assigned To Me includes items assigned to the user or to groups containing the user; the filter covers ad-hoc runs and ad-hoc alerts, and replaces the Signal widget's All Signals/Assigned Signals options (PVS-36117, v6.1).
- In the Alert Widget 'Assigned to Me' is auto-selected, and the user's selection persists for the session (PVS-70335, v7.0).
- The Product Name column filter on the Dashboard/Inbox review screens lists products assigned directly to the user and via the user's groups (PVS-77981, v7.0).

**Disposition filters, Disposition To and display options**
- Quick filters on Qualitative, Quantitative, EVDAS and Adhoc review show the configured disposition display names; only dispositions with at least one observation are listed, and observations in a Closed-flagged disposition are hidden by default (PVS-1587, v3.1).
- The disposition filter stays consistent after disposition changes on PECs of different products in a grouped alert (PVS-98893), and in archived alert versions the filter values and disposition count refresh when a disposition is changed there (PVS-21672, v5.4.1.5/5.6.2).
- The Quick Disposition filter has 'Select All' as its first option (blue checkbox) on all alert types; it auto-checks when all dispositions are checked and unchecks when any are unchecked; it is not part of advanced filter or export (PVS-70335, v7.0).
- A PV Admin configuration, off by default, turns 'Disposition To' into a single-select type-ahead dropdown showing full disposition names per workflow (PVS-70335, v7.0).
- Sorting on the Disposition To column is removed for all alert types (PVS-76985, v7.0); when the Disposition To dropdown is not enabled, the advanced column-level filter does not apply to that column (PVS-92482, v7.0).
- PV Admin 'Show All Dispositions by Default' (Advanced, True/False, default False): when True, Aggregate and Adhoc alert listing and details, including archived, show review-completed and non-review-completed dispositions; the 'Closed PECs' field is removed from the aggregate listing (PVS-79048, v7.0).
- My Inbox counts and 'Requires Review' widget counts stay based on non-review-completed items regardless of that setting (PVS-79048, v7.0).
- A configuration disables automatic retention of previously selected categories in aggregate alerts (PVS-79048, v7.0).

**Grid behaviour on change**
- A disposition change, comment or category update does not reload the grid or move focus or page; the PEC stays visible with updated fields (PVS-96530, v7.1.1/7.0.1.4).
- A pinnable Refresh option reloads the grid, removing only Review Completed PECs and keeping filters, sorting and view settings (PVS-96530, v7.1.1/7.0.1.4).
- On the Case Details screen a case's disposition can be changed any number of times in a session following the workflow transitions, with the justification selector working on every change (PVS-77984, v6.2.2).
- A disposition change updates PEC disposition, product event history, activity, audit log and dashboard counts consistently (PVS-93881).

**Comments**
- Comments opens a popup with a text area and Add button, prefilled with any existing comment; the edit button enables editing and relabels Add to Update; all previous comments show consolidated with last-modified user and timestamp, and updates are activity-logged; the same flow applies in Signal Management Actions and Workflow tab (PVS-2724, v4.0).
- Alert comments are kept at alert level: a comment on a case/product in one Qualitative alert, or on a PEC in one Quantitative alert, is not visible in other alerts with the same combination (PVS-3728, v4.0).
- Selecting a comment template replaces the comment value with the template's text (PVS-38031, v6.0).

**History**
- Literature articles have a History option with header 'Article History: <<Article ID>>' showing Alert Name (current alert), Disposition, editable Justification, Priority and Categories with sub tag, for the current article and other alerts (PVS-8564, v4.7).
- The PEC History pop-up has an expand icon for long justifications (PVS-92011, v6.1.1/6.1.0.3).
- For Event Group / SMQ alerts, history is fetched by Event Group/SMQ ID, so each PEC shows only its own history and justification (PVS-92484, v6.1.1/6.1.0.3).
- The PEC History UI date is created_timestamp (fallback date_created), while the export uses last_updated (PVS-96664).

**Signal workflow**
- Signal workflow is optional: Enable Signal Workflow (default disabled, relabelled Disable Signal Workflow when enabled), Signal Workflow List, Signal Workflow Rules (default landing) and New Signal Workflow Rule; the signal workflow appears in Signal Management only when enabled (PVS-10952, v5.0).
- A signal workflow state has Value, Display Name and an Allowed Dispositions multi-select that controls when a disposition change is permitted; configuration sets the rules, the default workflow state for new signals and the state on which the signal review due date is calculated (PVS-10952, v5.0).
- Signal Workflow rule names must be unique; a duplicate shows 'Name must be unique' (PVS-52926, v6.1).
- 'Enable Signal Workflow' moved to the control panel in 7.0, with no impact on the signal workflow checks or linked entities (PVS-57057, v7.0).

**Alert-level review workflow**
- 'Enable/Disable Alert Workflow' in the control panel is disabled by default; when disabled, the 'State' field is not shown and the system works as before (PVS-57057, PVS-63961, v7.0).
- 'Alert Types' (type-ahead multi-select of Individual Case Alert and Aggregate Alert) decides which alert types show alert-level review; EVDAS, Literature ad-hoc and all Adhoc runs are excluded (PVS-57057, PVS-63961, v7.0).
- 'Alert Review Restrict Disposition' (type-ahead multi-select, with help text): if any PEC/case in the alert output is in a mapped disposition, the alert review cannot be moved to review completed and a warning is shown (PVS-57057, v7.0).
- On archived aggregate alerts, disposition counts are recalculated after PEC disposition updates, so review completion is allowed once no PEC remains in a restricting disposition (PVS-101656, v7.1.2).
- A new role 'Alert Workflow Executor' is required to see the State field; alert workflow events send email notifications; the configuration is included in configuration export (PVS-57057, PVS-63961, v7.0).
- The 'State' field shows the alert's review status in all listings and opens the Alert Review page; it is shown only to users with the role and only for configured alert types, and hidden in review, details and archived pages otherwise (PVS-63961, v7.0).
- The alert widget shows a workflow icon on hover instead of the State field; read-only shared alerts get no workflow state option in the listing and no alert-level review in the widget (PVS-63961, v7.0).
- Alerts grouped by user assignment are reviewed together for all linked alerts (PVS-63961, v7.0).
- The Alert Review page header shows the Alert Name as a hyperlink to that alert version, the Date Range and a pin/unpin icon (PVS-63961, v7.0).
- The assignee of an alert cannot be changed from the Aggregate Review state/disposition dialog (PVS-92544, v7.0).
- In workflow state configuration, 'Calculate Due In' and 'Review Completed' are mutually exclusive: checking one disables the other (PVS-89180, v7.0).
- Saving a workflow state validates both duplicate Display Name/Value and missing mandatory fields and reports all errors together (PVS-89475, v7.0).

**Other 7.0 usability changes**
- Editing an advanced filter offers 'Copy Filter' as the first button, copying the criteria (not the description) into a new filter named 'Copy of <name>' without screen refresh (PVS-70335, v7.0).
- For non-admins a shared advanced filter opens read-only with Copy Filter enabled and the copy does not carry sharing; for admins the Share With values are copied too (PVS-70335, v7.0).
- The signal 'Validated Observations' tab is renamed 'Safety Observations', including exports and reports (PVS-70335, v7.0).
- The Audit Log entity filter uses exact match instead of contains (PVS-70335, v7.0).
- The Calendar widget shows items assigned to the user's groups as well as to the user (PVS-70335, v7.0).
- Case Number is an optional, non-hyperlinked column in the ICR grid and case series for safety data sources, with filtering, sorting and export (PVS-70335, v7.0).
- Dose Details-All shows <Dose> <Units>/<Frequency>/<Route> per dose, with multiple doses delimited (PVS-70335, v7.0).
- Ad-hoc alert is renamed 'Adhoc Observation' in menus, breadcrumbs, widgets, exports, audit log and email subjects (PVS-70335, v7.0).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-493, fixVersion 6.5, Open: restrict the Assigned To dropdown to users with access to the product in context.
- PVS-878, fixVersion 6.5, Open: configurable fields (Name, Control Type, Mandatory, List of Values) on the workflow change popup per workflow state.
- PVS-3349, fixVersion 6.5, Ready For Product Owner's Review: multi-select assignees on a disposition, applied when that disposition is selected.
- PVS-3352, fixVersion 6.5, Ready For Product Owner's Review: multi-select 'Alert Type' on workflow rules so a rule applies only to selected alert types.
- PVS-3404, fixVersion 6.5, Open: one-click icon to mark an entire Qualitative case series reviewed or attach it to a signal.
- PVS-4337, fixVersion 6.5, Open: 'Default' checkbox on Workflow Group configuration, auto-populated when creating a user.
- PVS-6637, fixVersion 6.5, Ready for BQA Testing: 'Apply to All Alerts' / 'Apply to Current Alert' for Qualitative disposition change across alerts.
- PVS-6638, fixVersion 6.5, Open: Version and Previous Disposition columns in Qualitative, Quantitative and EVDAS history sections.
- PVS-9724, fixVersion 6.5, Open: auto-assignment to the user/group who last or first reviewed the case/PEC, else by resource load.
- PVS-10521, fixVersion 6.5, Open: wider scrollbar in the disposition change control.
- PVS-11597, fixVersion 6.5, Open: Alert level disposition 'Apply for current view' vs 'Apply for entire alert'.
- PVS-12866, fixVersion 6.5, Open: a PEC disassociated from a signal returns to its pre-association disposition instead of No Flag.
- PVS-15019, fixVersion 6.5, Open: template-based comments for VigiBase and JADER fields.

#### 7.6 — in progress (scope may change)
- Priority configuration gains type-ahead multi-select User Group and Workflow Group (active tenant only, aligned with Workflow Rules, effective immediately), a mandatory Allowed Area(s) multi-select of alert types and Signal Management areas, a Default Priority per Allowed Area (auto-selected for the first Priority in an area), Priority values widened from 1 to 3 characters and new fields on the Priority listing page [Demo Complete] (PVS-97591).

#### Behaviour changed or clarified by bug fixes

| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| **Disposition configuration:** Disposition text uses the colour configured in Disposition configuration, in the grid Disposition column and in the dropdown used to update it. | Clarified | PVS-93619 | 7.0 |
| **Workflow rules:** 'Disposition To' icons/options are shown in a fixed, consistent order for all users. | Clarified | PVS-99531 | 7.1.2 |
| **Workflow groups:** Product hierarchy alerts apply the workflow group check, so alerts for one workflow group's product assignments are not visible to users of another workflow group. | Clarified | PVS-90794 | 7.0 |
| **Priority & Due In:** When the priority/due-date configuration is updated, Due In of PECs in the latest alert version is recalculated from the new priority rather than carried forward from the previous run. | Changed | PVS-23971 | 6.2 |
| **Priority & Due In:** Due In for a PEC is calculated from the alert execution date and priority; moving a PEC from Review Not Required back to Review Required does not restart the due period. | Clarified | PVS-87884 | - (duplicate, fixed via linked ticket) |
| **Carry-forward:** On the next aggregate run the carried-forward disposition comes from the most recent product_event_history row by last_updated (not created_timestamp); migrated history must set last_updated consistently. | Clarified | PVS-104249 | - (data migration) |
| **Carry-forward:** Articles that qualify again in a new Embase alert run reset to the default 'Require Review' disposition regardless of their disposition in a previous run. | Changed | PVS-94578 | 7.0 |
| **Carry-forward:** A literature article that re-qualifies keeps its previous Validated Confirmed disposition, including when the disposition/signal was updated while the alert was archived. | Clarified | PVS-98940 | 7.1.2 |
| **Bulk update:** Bulk disposition in Embase alerts works in Abstract View; all selected articles are updated and the 'Apply to All' popup appears. | Clarified | PVS-98330 | 7.1.1 |
| **Bulk update:** Bulk disposition across PECs of several products in a grouped alert updates Requires Review counts so Inbox and alert dashboard summaries agree. | Clarified | PVS-97929 | 7.0.1.4 |
| **Undo:** Undo Disposition Change applies to a single case/PEC; with multiple rows selected the warning 'Undo Disposition Change is not applicable when multiple rows are selected' is shown, for all alert types. | Changed | PVS-37044 | 6.0 |
| **E-signature:** Approval-required disposition changes accept valid credentials in SSO environments without error (RCA: not applicable; the Approval Required option was removed from workflow configuration in 6.1 by PVS-54684). | Clarified | PVS-40969 | 6.1 |
| **Assignment:** Auto-assignment of PECs/cases on alert execution uses the current Product Assignment configuration instead of the assignee from the previous alert version's history. | Changed | PVS-25520 | 5.4.1.5; 5.6.2 |
| **Assignment:** The Assigned To dropdown allows searching and selecting both individual users and user groups. | Clarified | PVS-98649 | - (duplicate, fixed in 7.1 build) |
| **Sharing:** An alert shared read-only with a user and full access with a group containing that user gives the user full access. | Changed | PVS-83992 | 7.0 |
| **Sharing:** With secondary assignment disabled, sharing a child hierarchy alert from Aggregate Review does not propagate the shared user into the grouped (parent) alert's Share With list. | Changed | PVS-81142 | 7.0 |
| **Assignment filtering:** The Product Name column filter on Dashboard/Inbox review screens lists products assigned directly and via the user's groups. | Clarified | PVS-77981 | 7.0 |
| **Disposition filters:** The disposition filter lists only dispositions with at least one associated PEC, and dispCounts stay consistent after disposition changes across products in a grouped alert. | Clarified | PVS-98893 | - (duplicate) |
| **Disposition filters:** In archived alert versions the disposition filter values and the disposition count column refresh when a disposition is changed there. | Clarified | PVS-21672 | 5.4.1.5; 5.6.2 |
| **Disposition To:** Sorting on the Disposition To column is removed for all alert types. | Changed | PVS-76985 | 7.0 |
| **Disposition To:** When the Disposition To dropdown is not enabled, the advanced column-level filter does not apply to the Disposition To column. | Changed | PVS-92482 | 7.0 |
| **Grid behaviour:** Disposition change, comment or category update does not refresh the grid or move focus/page; a pinnable Refresh reloads the grid, removing only Review Completed PECs and keeping filters, sorting and view settings. | Changed | PVS-96530 | 7.1.1; 7.0.1.4 |
| **Grid behaviour:** On Case Details a case's disposition can be changed any number of times in a session, with the justification selector working on each change. | Clarified | PVS-77984 | 6.2.2 |
| **Grid behaviour:** A disposition change updates PEC disposition, product event history, activity, audit log and dashboard counts consistently; a DB error in the asynchronous count update no longer leaves counts out of sync. | Clarified | PVS-93881 | - (duplicate) |
| **Comments:** Selecting a comment template replaces the comment value with the selected template's text. | Clarified | PVS-38031 | 6.0 |
| **History:** The PEC History pop-up shows an expand icon for long justifications. | Clarified | PVS-92011 | 6.1.1; 6.1.0.3 |
| **History:** For Event Group / SMQ alerts, product event history is fetched by Event Group/SMQ ID, so each PEC shows only its own history and justification. | Clarified | PVS-92484 | 6.1.1; 6.1.0.3 |
| **History:** PEC History UI shows created_timestamp (fallback date_created) while the export uses last_updated; migrated data must populate all three consistently. | Clarified | PVS-96664 | - (clarification) |
| **Signal workflow:** Signal Workflow rule names must be unique; a duplicate name shows 'Name must be unique'. | Changed | PVS-52926 | 6.1 |
| **Workflow states:** 'Calculate Due In' and 'Review Completed' are mutually exclusive in workflow state configuration; checking one disables the other. | Changed | PVS-89180 | 7.0 |
| **Workflow states:** Saving a workflow state validates duplicate Display Name/Value and missing mandatory fields and reports all errors with user-friendly messages. | Changed | PVS-89475 | 7.0 |
| **Alert-level review:** Users cannot change the assignee of an alert from the Aggregate Review state/disposition dialog. | Changed | PVS-92544 | 7.0 |
| **Alert-level review:** After PEC disposition updates on an archived aggregate alert, cached disposition counts are recalculated from the archived alert table, so review completion is allowed when no PEC is in the restricting disposition. | Clarified | PVS-101656 | 7.1.2 |

#### Regression hotspots
- Cached disposition counts (dispcount / disp_counts, Requires Review) going stale after changes on archived or grouped multi-product alerts, which then breaks filters, Inbox counts or alert-level review completion (PVS-21672, PVS-97929, PVS-98893, PVS-101656).
- Carry-forward of dispositions to the next run for literature and aggregate alerts, especially where history rows were written on archived alerts or by data migration (PVS-94578, PVS-98940, PVS-104249).
- product_event_history timestamps and lookup keys: which date column the UI, export and next-run logic read, and history keyed by Event instead of Event Group/SMQ (PVS-92484, PVS-96664, PVS-104249).
- The Disposition To column and dropdown: sorting, advanced filter applicability and option ordering (PVS-76985, PVS-92482, PVS-99531).
- Due In recalculation when priority configuration or disposition changes (PVS-23971, PVS-87884).
- Assignment, sharing and visibility for hierarchy and grouped alerts (PVS-81142, PVS-83992, PVS-90794, PVS-77981).
- Disposition change mechanics in the grid and Case Details (reload, repeat changes, Abstract View bulk, text colour) (PVS-77984, PVS-96530, PVS-98330, PVS-93619).
- Workflow state and rule configuration validation (uniqueness, mutually exclusive flags, error reporting), reported in 6.1 and 7.0 (PVS-52926, PVS-89180, PVS-89475).

#### Data, DB & legacy-data notes
- Alert-level review adds an 'AlertLevelReview' domain per alert execution linked to the executed configuration and an 'AlertLevelStatusHistory' entity for its history; no DB code changes, and legacy alerts have no alert-level review (PVS-63961, v7.0).
- Introducing workflow types migrated existing signal workflows to the new type system, with workflow state and rule modifications for legacy records (PVS-57057, v7.0).
- The disposition filter menu is built from the dispcount column of the executed configuration, and disposition count refresh for archived alerts must read the archived alert table, not agg_alert (PVS-21672, PVS-101656).
- Retaining an article's disposition across runs depends on a latest (isLatest) history row existing after a disposition or signal update on an archived alert (RCA of PVS-98940, v7.1.2).
- Migrated product_event_history rows must set created_timestamp, date_created and last_updated consistently; migration setting only created_timestamp or setting last_updated to the migration date led to wrong carry-forward and UI/export date mismatch (PVS-96664, PVS-104249).
- Undo, assignment-based filtering and the 7.0 usability and display configurations are application-level only, with no DB impact (PVS-18257, PVS-36117, PVS-70335, PVS-79048).

---

### 📈 Dashboard

**Scope:** the PVS home dashboard and its widgets (My Inbox, Alerts, Triggered Review, Signals, My Links, Calendar, health and pre-check, Case Lookup), dashboard charts, the Product Summary screen, embedded Spotfire outputs and the PVR-like multi-dashboard feature.
**Coverage:** 15 delivered stories · 3 7.6 stories · 24 behaviour-relevant bugs · releases v2.0–v7.6

#### How it works today
Users land on the PVS dashboard, whose top row is a horizontal My Inbox with counts for Qualitative, Quantitative, Adhoc, EVDAS Review, Signals and Action Items; each count drills into the review screen, which then shows the alert name for every case or PEC. Below it sit movable, resizable widgets whose layout is saved per user, including Triggered Review, Alerts (all alerts of all types, latest executed first, with Due In taken from the earliest case or PEC due date and 'Assign to Me' preselected), Signals (closed signals excluded), My Links, Calendar, System Health Check and Pre-checks, and since 7.1.1 a Case Lookup widget. Dashboard charts and counts are based on the latest disposition of each case or PEC. The Alert Operational Metrics (AOM) report is a PV Analytics (Spotfire) report consumed inside PVS. The PVR-like multi-dashboard feature (own dashboards, sharing, default dashboard, widget library) is tagged 7.6 and in BQA testing, but bugs were fixed against 7.5, so a 7.5 build exists; its rules are listed under the 7.6 heading.

#### Capabilities and business rules

**My Inbox, charts and drilldown**
- My Inbox sits horizontally at the top of the dashboard with six items: Qualitative, Quantitative, Adhoc, EVDAS Review, Signals and Action Items (PVS-1841, v3.1).
- The Assigned Topic widget is not part of the default dashboard (PVS-1582, v3.1).
- The dashboard shows a pie chart of single case review by workflow state, in the same style as the other dashboard charts (PVS-6, v2.0).
- All dashboard data, charts and line graphs are based on the latest disposition of the cases or PECs in the alert; chart titles are Qualitative Review By Status, Quantitative Review By Status, Ad-hoc Review By Status, Qualitative Product by Status and Quantitative Product by Status (PVS-3741, v4.0).
- Drilling down from a My Inbox count shows Alert Name per Product-PT combination for Quantitative (only alerts the user can access), per Case Number for Qualitative and per Substance-PT combination for EVDAS, and the View dropdown is available on those screens (PVS-3970, v4.5).
- PEC counts on My Inbox match the PEC count on the Aggregate Review details screen reached from the widget (PVS-32138, v6.1).
- My Inbox and the Calendar widget show ICR alerts, aggregate alerts, action items and meetings assigned to the user directly or through any group the user belongs to (changed by PVS-22121 in v7.0; previously only direct assignments were shown).
- Action items assigned to a user group appear in the Calendar for every group member, so My Inbox > Action Items, the Top 50 Actions widget and the Calendar list the same action items (PVS-27644).
- Column-level filtering on SOC text works on individual aggregate alert details but not on dashboard count grids; this is a documented limitation (PVS-57036, v6.1).

**Widget layout and common controls**
- All dashboard widgets can be moved and resized; the layout is saved for the logged-in user only (PVS-12232, v5.4).
- The Alerts, Signals, My Links and Action widgets have no Refresh icon (changed by PVS-52983 in v6.1; previously PVS-12232 offered Refresh Widget on these widgets).

**Alerts widget**
- 'Top 50 Alerts' is renamed 'Alerts' and lists all alerts shared with the user or with pending review, latest executed first, for all alert types: Aggregate (Safety DB, FAERS, VAERS, VigiBase, Integrated), EVDAS, ICR, Literature and OnDemand (PVS-9042, v5.1).
- Field order is Product, Type, Name, Requires Review, Due In (PVS-9042, v5.1).
- Hovering a row shows an 'x' (tooltip Remove) that removes the alert from that user's widget only; the alert stays in Triggered Review (PVS-9042, v5.1).
- Configuration show.all.alerts.on.widget controls whether fully reviewed alerts are listed: Yes shows all alerts, No hides alerts whose PECs or cases are all reviewed (PVS-59032, v6.1).
- The widget preselects 'Assign to Me' as the signal widget does; the user can change the filter and the choice persists for the session across navigation (PVS-72948, v7.0).
- Due In is the minimum due date among the cases or PECs of the latest alert version, not the alert-priority due date, including for split due dates, for ICR cases, Aggregate PECs and EVDAS PECs; e.g. cases at -10, 90 and 10 days show -10 days (PVS-38012, v6.1).
- The widget's Due In is stored at execution time, so changing a disposition's review-completed or reset properties mid-review changes Alert Details but not the widget's Due In until the next run (PVS-94675).
- A flag can hide Due In on the Alerts widget; it is disabled by default, leaving Due In shown (PVS-75151, v7.0).
- Counts, including 'Requires Review', are recalculated on every disposition change, including Undo Disposition, and equal the PECs actually pending in Alert Details (0 when none) (PVS-91462, v7.0; PVS-97383, v7.1.1).

**Triggered Review widget**
- The Triggered Review widget sits below My Inbox and can be moved; default columns are Type, Name, Product, Total, New, Requires Review (default state or disposition plus pending), Assigned To Me (not closed or validated), Reviewed (validated or closed) and Due In; Priority, Frequency, Last Run Date and Next Run Date are optional (PVS-1578, v3.1).

**Signals widget**
- The Signals widget excludes Closed signals, so its count is lower than the Signal Summary total, which includes them; this is by design (PVS-99368, v7.1.1).

**My Links widget**
- 'My Links' stores external URLs and attachments, which can be shared, edited and deleted; a URL opens in a new tab and an attachment downloads (PVS-12232, v5.4).
- Items are added through the '+' icon with the same Add File popup as File Name in RMMs/Communications; Search and Hide Widget work as on other widgets (PVS-12232, v5.4).
- Items are sorted by created date by default; Pin moves an item to the front and highlights it, and toggles to Unpin (PVS-12232, v5.4).
- When updating a link, the Update button stays disabled until a supported file format is selected (PVS-38032, v6.1).
- The file or reference name is limited to 255 characters, with error 'Reference length should not be more than 255' (PVS-54172, v6.1).
- A link shared with several user groups appears exactly once for each member, and all members of the shared groups can see it (PVS-86208, v7.0).
- No favicon is fetched for user-entered URLs, links are added immediately, and every URL link shows the standard link icon because the content security policy blocks external favicons; uploaded files keep their bundled icons (PVS-101502, v7.1.2; PVS-104919).

**System Health Check and Pre-checks widgets**
- The System Health Check widget shows the status of all integrated modules defined in the CSD document (PVS-94885, v7.0).
- The Pre-checks widget keeps the user's resized dimensions across page refresh, and its column sorting works (PVS-30649, v6.0).

**Case Lookup widget**
- The Case Lookup widget takes one case ID and offers Open Case Details (new tab) or Export Case Details through configurable downstream URLs; it works with or without PVS installed, does no pre-validation and shows downstream errors inline (PVS-99810, v7.1.1 and v7.1.0.2).

**Product Summary**
- Topics & Signal Management > Product Summary filters on Product, Period and Disposition; Period is mandatory and the Current Period is filled from the substance frequency, and the report is blocked when no frequency is set (PVS-2351, v4.0).
- It lists all events for the product from Quantitative, FAERS, EVDAS and signals for the current, previous and cumulative periods, with spontaneous counts New, Previous and Cumulative (cumulative from 01-01-1900) (PVS-2351, v4.0).
- Columns are Event, Alert/Signal Name, Data Source, Spon counts, EB05, EB05/EB95 Previous Period, Requested By/Sources, Comment and Assessment Comments; the statistical scores shown are configurable and assessment notes can be entered (PVS-2351, v4.0).

**Alert Operational Metrics (Spotfire)**
- AOM includes case details, disposition date and product selection information (PVS-22738, v5.6).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-2628 · 6.5 · Open: Triggered Review improvements (drilldown on Reviewed counts, EVDAS alerts included, Data Source column between Type and Name, Due In as 'n Days Overdue' in red or 'n Days' in black).
- PVS-4629 · 6.5 · Open: configurable dashboard showing any line listing or tabulation and any grid, common across applications.
- PVS-9044 · 6.5 · Open: retain per-user dashboard changes (widget size, added, removed or rearranged widgets, widget columns) across sessions.
- PVS-9725 · 6.5 · Ready For Product Owner's Review: 'Signal Dashboard' IFRAME widget with the Spotfire Signal by Time Period tab and its filter panel, only for users with the Signal Operational Metrics or administrator role and not when Spotfire is unconfigured; selections retained across logins; signal ID links to signal management.

#### 7.6 — in progress (scope may change)

**Custom dashboards (PVR-like, 7.5 build exists)**
- "Dashboard" is the first item in the left-side navigation menu and lists all configured dashboards; the navigation dropdown covers the user's own, shared and PVR dashboards plus a New Dashboard option [BQA Test In-Progress] (PVS-99078).
- A dashboard named "PVS Dashboard", matching the PVS dashboard up to 7.1, is created by default and marked as the default dashboard OOB; Delete and Settings (Edit) are not available on it [BQA Test In-Progress] (PVS-99078).
- Users can create multiple dashboards and share them with individual users or user groups through "Share With", implemented as elsewhere in the application, governed by a new share-dashboard role [BQA Test In-Progress] (PVS-99078).
- "+ New Dashboard" opens a blank dashboard without widgets and asks for the dashboard name (Label); names can be up to 255 characters and can be updated later [BQA Test In-Progress] (PVS-99078).
- Delete and Settings (Edit) appear when hovering over the dashboard header; all widgets listed in the story's Widget Changes section can be selected; adding or removing a widget is saved automatically without a manual save [BQA Test In-Progress] (PVS-99078).

**Signals widget: New Cases and Follow-Up Cases**
- Two count fields per signal, New Cases and Follow-Up Cases, shown after Due In in the Signals widget and after Case Count on the Signal Summary page [Development in Progress] (PVS-100255).
- New Cases counts all initial case versions received in the safety database that match the signal's product-event combination, whether or not the case is in any alert; Follow-Up Cases counts all non-initial versions of such cases; a case matching several signals is bucketed under each [Development in Progress] (PVS-100255).
- Bucketing is independent of alerts and runs after ETL, with a scheduler for the job, on newly received cases [Development in Progress] (PVS-100255).
- Only cases pending review are included; both counts are hyperlinks to the case series, where case review actions and alert-level disposition options are available; watchlist add and remove actions are audited [Development in Progress] (PVS-100255).

**Product Profile Dashboard (Spotfire)**
- Analysis > Product Profile Dashboard in the left panel opens the Spotfire Product Profile Dashboard, passing the logged-in user through SSO and the user's assigned products from the PVS user-product assignment configuration as a filter, so it loads pre-filtered with no manual product selection; a user with no product assignments gets no pre-applied filter [BQA Test In-Progress] (PVS-100349).
- The menu item is visible only to users whose profile is mapped to one of the five product centers (Drug & Biologics, Devices, Animal Health, Human Food, Tobacco), limited to Drugs & Biologics in this release [BQA Test In-Progress] (PVS-100349).
- If the Spotfire file is unavailable or the SSO handshake fails, a user-friendly error is shown and the PVS session is not terminated [BQA Test In-Progress] (PVS-100349).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- Integration: A New Option Required in PVS to Access New AOM Report → Backlog (PVS-102767).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| Alerts widget: configuration show.all.alerts.on.widget = Yes lists all alerts including fully reviewed ones; No keeps the previous behaviour of hiding them | Changed | PVS-59032 | 6.1 |
| Alerts widget: 'Assign to Me' is preselected, as on the signal widget; the user may change it and the choice persists for the session across navigation | Changed | PVS-72948 | 7.0 |
| Alerts widget: a flag hides the Due In field; disabled by default, leaving existing behaviour unchanged | Changed | PVS-75151 | 7.0 |
| Alerts widget: counts follow every disposition change including Undo Disposition; the pending count equals the PECs actually pending in Alert Details (0 when none) and no 'Requires Review' status shows when nothing is pending | Clarified | PVS-91462, PVS-97383 | 7.0, 7.1.1 |
| Alerts widget: Due In is the minimum due date across the execution's PECs as stored at execution time; changing a disposition's review-completed or reset properties mid-review does not change it until the next run | Clarified | PVS-94675 | n/a (not a defect) |
| Custom dashboards: a dashboard marked as default and shared with other users is shown as the default dashboard for those users | Changed | PVS-100864 | 7.5 |
| Custom dashboards: dashboard names are unique per owner, enforced by server-side validation; different users may reuse a name | Changed | PVS-101450, PVS-101409 | 7.5 |
| Custom dashboards: widgets are stored as a separate domain object with audit logging in line with PVR, IFRAME URLs are validated, the widget list is hierarchical, hovering '+' shows 'Add Widget', and the configuration widget supports search, sort and pagination | Changed | PVS-101409 | 7.5 |
| AI Prioritized ICR widget: its case series shows the breadcrumb 'AI Prioritized Individual Case Review > AI Prioritized Individual Case Review: (User Full Name)', and clicking it returns to the Dashboard | Changed | PVS-103055 | 7.6 |
| My Inbox and Calendar: ICR alerts, aggregate alerts, action items and meetings assigned to the user directly or through any of the user's groups are shown | Changed | PVS-22121 | 7.0 |
| Calendar and action widgets: group-assigned action items appear for every group member, so My Inbox > Action Items, Top 50 Actions and the Calendar list the same items | Clarified | PVS-27644 | n/a (duplicate) |
| My Inbox: PEC counts match the PEC count on the Aggregate Review details screen reached from the widget | Clarified | PVS-32138 | 6.1 |
| Dashboard count grids: column-level filtering on SOC text is not supported (it is on individual aggregate alert details); documented limitation | Clarified | PVS-57036 | 6.1 |
| Widgets: the Refresh icon is removed from the Alerts, Signals, My Links and Action widgets | Changed | PVS-52983 | 6.1 |
| My Links: the Update button stays disabled until a supported file format is selected | Changed | PVS-38032 | 6.1 |
| My Links: file or reference name limited to 255 characters with error 'Reference length should not be more than 255' | Changed | PVS-54172 | 6.1 |
| My Links: a link shared with several user groups appears once per member and is visible to all members of those groups | Clarified | PVS-86208 | 7.0 |
| My Links: no favicon is fetched for user-entered URLs, links are added immediately, and URL links show the standard link icon because the content security policy blocks external favicons; uploaded files keep bundled icons | Changed | PVS-101502, PVS-104919 | 7.1.2 |
| Signals widget: Closed signals are excluded, so the widget count is lower than the Signal Summary total, which includes them | Clarified | PVS-99368 | 7.1.1 |
| Pre-checks widget: resized dimensions are kept across page refresh and column sorting works | Clarified | PVS-30649 | 6.0 |
| System Health Check widget: shows the status of all integrated modules defined in the CSD document | Clarified | PVS-94885 | 7.0 |
| Case Lookup widget: one case ID, Open Case Details (new tab) or Export Case Details via configurable downstream URLs, works with or without PVS installed, no pre-validation, downstream errors shown inline | Changed | PVS-99810 | 7.1.1, 7.1.0.2 |

#### Regression hotspots
- Alerts widget counts and Due In drifting from Alert Details after disposition changes, undo or workflow reconfiguration: PVS-91462, PVS-97383, PVS-94675, PVS-75151.
- Dashboard counts disagreeing with the screen reached by drilldown or with summary totals: PVS-32138, PVS-99368, PVS-57036.
- Group-based assignment and sharing not reflected in dashboard widgets (My Inbox, Calendar, action widgets, My Links): PVS-22121, PVS-27644, PVS-86208.
- My Links input handling and icons (file format, name length, favicon fetch): PVS-38032, PVS-54172, PVS-101502, PVS-104919.
- The 7.5 custom dashboard build (default sharing, duplicate names, widget storage and IFRAME validation): PVS-100864, PVS-101450, PVS-101409.
- Widget controls and layout (refresh, resize persistence, sorting): PVS-52983, PVS-30649.

#### Data, DB & legacy-data notes
- Custom dashboards add tables DASHBOARD (metadata, ownership, configuration JSON, sharing flags, audit information), DASHBOARD_SHARED_WITHS (shared users) and DASHBOARD_SHARED_W_GRPS (shared groups); the legacy Preference.dashboardConfig stays supported for backward compatibility; DB impact Medium, risk Medium, no performance impact (PVS-99078).
- New Cases and Follow-Up Cases add two fields and a batched watchlist and EDA-count lookup on the Signals list path; low-to-medium system impact, low performance cost; the first job run processes only the latest ETL cases, not historical ones (PVS-100255).
- The Product Profile Dashboard is built on the PV Analytics side with no PVS DB impact (PVS-100349).
- The Alerts widget minimum Due In is computed at application level with no DB change; risk Low (PVS-38012).

---

### 📉 Trend Analysis

**Scope:** trend indicators and trend charts for product-event combinations in aggregate (quantitative) review: Frequency Priority, Trend Type, the trend flag, frequency trend views and the planned automated Trend Calculation and Reporting Rate columns.
**Coverage:** 8 delivered stories · 1 7.6 story · 3 behaviour-relevant bugs · releases v3.1–v7.6

#### How it works today
On Quantitative Alert Details each PEC carries a Trend Type (Continuing Trend, Emerging Trend or No Trend), derived from the Sieve Analysis Frequency Priority of the current run and the immediately previous run; Frequency Priority itself is an optional column from the column selector. A separate trend flag (NEW, YES or NO) follows logic that administrators can configure in PV Admin. Frequency trends are available as tables and graphs for Quantitative alerts, EVDAS alerts and Statistical Comparison, and the trend charts for counts and scores, opened from Alert Details through the 3-dot menu and Charts, show data for every run in the alert history. The Trend screen opens with Show Trend selected and the chart for the first PEC already displayed. Configurable trend charts, EB05/EB95 on trend charts and predictive trend analysis are tagged to 6.5 or 7.2 but are still open in Jira.

#### Capabilities and business rules

**Trend screen and frequency trends**
- The Trend screen shows the Show Trend option by default and displays the trend chart for the first PEC automatically (PVS-1590, v3.1).
- Frequency trends are available in both tabular and graphical form, with all parameters, for Quantitative alerts, EVDAS alerts and Statistical Comparison (PVS-2115, v4.0).
- Trend Charts (Counts and Scores) display data for all alert runs in the alert history, with no cap on the number of runs (changed by PVS-102217 in v7.5; previously only the most recent 6 runs were shown).

**Frequency Priority (Sieve Analysis)**
- Each PEC gets a Frequency Priority from the Sieve Analysis decision tree, based on report counts in the current period compared with the previous period, where a period is the product's review frequency (PVS-2319, v4.0).
- Frequency Priority reflects the new and cumulative counts of the current and previous periods (PVS-2319, v4.0).
- 'Frequency Priority' is a column on Quantitative Alert Details that is not shown by default and is added through the column selector (PVS-2319, v4.0).

**Trend Type**
- 'Trend Type' is Continuing Trend when Frequency Priority is 1-3 in both the current and previous period, Emerging Trend when it is 4-7 in the previous period and 1-3 in the current period, and No Trend otherwise (PVS-2320, v4.0).
- 'Trend Type' is a default column on Quantitative Alert Details, placed before the first statistical score column (PVS-2320, v4.0).
- The previous period is the immediately previous run, not the alert's first run, so an Emerging Trend followed by a qualifying priority in the next period becomes Continuing Trend (PVS-99383, v7.1.1).

**Trend flag**
- The trend flag logic (signal.agg.trend.flag.logic) is configurable in PV Admin (changed by PVS-97566 in v7.1.1; previously PV Admin did not support this closure-type configuration value).
- Default trend flag logic: NEW when, on first encounter, cumulative count >= 3, PRR >= 2 and chi-square >= 4; YES when the period frequency is more than 1.5 times the reviewed frequency; otherwise NO (PVS-97566, v7.1.1).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-9614 · 6.5 · Ready For Product Owner's Review: system-level configurable trend charts with up to 3 counts and 3 scores per data source set from the backend, 12 date ranges by default including the current one, a synchronised table after the graph with Date, Date(F) and Date(E) columns, one counts chart and one scores chart in integrated review, applied wherever trend charts appear.
- PVS-10101 · 6.5 · Open: Predictive Trend Analysis from the Aggregate review 3-dot menu for the current PT and product, using historical Safety and FAERS data, with configurable week, month or quarter horizons and all product hierarchies.
- PVS-10739 · 6.5 · Ready For Product Owner's Review: trend charts (table and graph) show EB05 and EB95 instead of EBGM for quantitative alerts across Safety DB, FAERS and integrated review.
- PVS-25462 · 7.2 · Open: add or remove the count and score fields displayed in Trend charts.

#### 7.6 — in progress (scope may change)

**Trend Calculation (7.5/7.6)**
- Aggregate Review classifies the trend of configured count and score fields automatically for all aggregate alert kinds, including master-child, hierarchy, SMQ and integrated alerts; only Safety DB fields can be trended, and the fields are chosen in PV Admin [BQA Test In-Progress] (PVS-99795).
- The Trend Metric Field configuration defaults to "New Count" OOB and does not apply to subgrouping score fields [BQA Test In-Progress] (PVS-99795).
- Each metric falls into one of four mutually exclusive categories covering increasing, decreasing and stable patterns plus Insufficient Data, shown as a grey "—" when fewer than the minimum required execution periods exist [BQA Test In-Progress] (PVS-99795).
- The Trend field shows three arrows for the last three periods, each classified independently against its own reference period, next to a line chart of the last 12 periods [BQA Test In-Progress] (PVS-99795).
- The classification is recomputed at every alert execution; a reference period with zero reported cases is a valid data point and stays in the lookback window [BQA Test In-Progress] (PVS-99795).
- All rule thresholds are configurable in PV Admin; Increasing/Decreasing Minimum Change % defaults to 10% [BQA Test In-Progress] (PVS-99795).
- Filtering and grouping apply independently per metric when several metrics are shown, and Business Rules cannot flag PECs on the Trend field [BQA Test In-Progress] (PVS-99795).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- SPARK Hypercare: Trend charts for event counts and reporting percentages → Backlog (PVS-99370).
- Trend flag calculation logic update → Backlog (PVS-101752).
- Trend Charts Enhancement → 7.7 (planned) (PVS-103465).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| Trend charts: Counts and Scores trend charts display data for all alert runs in the alert history, with no 6-run cap (previously a hardcoded limit showed only the last 6 executions) | Changed | PVS-102217 | 7.5 |
| Trend Type: computed by comparing the current run's Frequency Priority with the immediately previous run's, not the first run's; Emerging Trend followed by a qualifying priority in the next period yields Continuing Trend | Clarified | PVS-99383 | 7.1.1 |
| Trend flag: signal.agg.trend.flag.logic is configurable in PV Admin; default NEW if cumulative count >= 3, PRR >= 2 and chi-square >= 4 on first encounter, YES if period frequency > 1.5 x reviewed frequency, else NO | Changed | PVS-97566 | 7.1.1 |

#### Regression hotspots
- Run-to-run comparisons and history depth in trend calculations and charts (which run counts as previous, how many runs are shown): PVS-99383, PVS-102217.
- Legacy trend defects fixed in the 7.1.1 patch, covering Trend Type and trend flag configuration: PVS-99383, PVS-97566.
- Trend settings that could not be exposed in PV Admin because of closure-type configuration values: PVS-97566.

#### Data, DB & legacy-data notes
- Trend Calculation adds three nullable columns to AGG_ALERT and ARCHIVED_AGG_ALERT: TREND_CATEGORY (varchar(20)), TREND_CHART_DATA (JSONB) and TREND_ARROW_HISTORY (JSONB); DB impact Medium, risk Medium (PVS-99795).
- Alerts created before Trend Calculation keep NULL in TREND_CATEGORY, TREND_CHART_DATA, TREND_ARROW_HISTORY and TREND_METRIC_FIELD, so the change is backward compatible (PVS-99795).
- Trend values are calculated at alert execution time in AggregateCaseAlertService.groovy, which also fetches previous trend data, and SuggestionService.groovy shows a conditional dash when a value is null (PVS-99795).

---

<!-- KB3-MK · PV Signal Knowledge Base v3 · compiled by Mohammad Kaif · module AI · id KB3-MK-04Nov2026-0592C5681A12 -->

### 🤖 AI & GenAI

**Scope:** rule-based and GenAI assistance in PVS: DSS-based auto-proposed disposition, the PVOne.AI case series summarization, AI Proposed Disposition, conversational assistant and AI dashboard widgets, AI for literature review, and the governance layer around all AI output.
**Coverage:** 4 delivered stories · 9 7.6 stories · 14 behaviour-relevant bugs · releases v5.4–v7.6

#### How it works today
In delivered releases up to 7.2 the only confirmed live capability is Auto Propose Disposition in aggregate review, which proposes a PEC disposition from DSS score thresholds and prior review history held in a backend table, relabels the disposition column and marks the proposed value with an asterisk. On top of this sit the 7.5/7.6 GenAI features: Jira now tags their stories 7.6 and most are in BQA testing, but bugs were raised and fixed against 7.5, so they were released in some form. They cover PVOne.AI Summary (case series summarization from the ICR review screen and from an aggregate PEC's case series), AI Proposed Disposition with rationale, confidence score and narrative summary for ICR alerts, the PVOne.AI conversational assistant opened from the application header, and the Early Detection Intelligence and AI Prioritized Individual Case Review dashboard widgets. All of them sit behind the PV Admin "AI Enabled" configuration, which is off in an out-of-the-box setup, and their detailed rules are listed under the 7.6 heading because the stories carry the detail. Word co-occurrence analysis is tagged to 6.5 but still open in Jira.

#### Capabilities and business rules

**Auto Propose Disposition (DSS and prior review)**
- The system proposes a disposition for a PEC automatically, based on the DSS score and historical reviews of that PEC (PVS-11514, v5.4).
- A backend option turns auto-propose on, and it can be enabled only when DSS is enabled, which is Safety DB only (PVS-11514, v5.4).
- A backend table configures the prior review dispositions, the DSS thresholds and the disposition to propose for each combination (PVS-11514, v5.4).
- With auto-propose on, the 'To Disposition' column is relabelled 'Disposition(-Proposed)' and the proposed value is marked with an asterisk (PVS-11514, v5.4).
- A primary-field column shows the basis of the proposal, labelled 'DSS' when only DSS drives it or 'Rationale (Prior Review/DSS)' when both do, with an (i) icon that opens the DSS detail popup (PVS-11514, v5.4).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-9066 · 6.5 · Ready For Product Owner's Review: word co-occurrence analysis output with occurrence counts, word relationships, configurable thresholds, exclusions, word combinations, synonyms and a network view of associated words.
- PVS-9219 · 6.5 · Ready for Design Development: co-occurrence analysis as an optional module, disabled by default and toggled in system configuration, gated by a 'Co-occurrence Analysis' role (role changes audited), launched from an icon on the Qualitative and Literature review screens over case narratives or abstracts (other Argus fields configurable), with advanced and column filters limiting the text sent.
- PVS-9220 · 6.5 · Open: co-occurrence inputs in txt, xls, xlsx and csv with Unicode (Japanese) support, documented unsupported characters and lemmatisation of inflected word forms.

#### 7.6 — in progress (scope may change)
These are the 7.5/7.6 GenAI features. Statuses are Jira status as of 04-Nov-2026.

**Enablement and AI input fields**
- "AI Enabled" configuration in PV Admin, General section, disabled by default in an OOB setup; once enabled, all AI functionality becomes available in the application [BQA Test In-Progress] (PVS-98943, PVS-97494).
- Users can configure the list of fields the application uses to generate the AI Proposed Disposition [BQA Test In-Progress] (PVS-97494).

**PVOne.AI Summary: case series summarization (ICR and Aggregate)**
- ICR review offers a 'Generate Summary' context-menu option that summarizes only the cases in the current view (manual selection or filters), not the whole alert [BQA Test In-Progress] (PVS-96483).
- Aggregate Alert review offers the same option on a PEC's case series; the popup header is "Generate Summary (<PEC>)" and the AI receives only the product-of-interest and event-of-interest records of the interval case series, not the entire case data [BQA Test In-Progress] (PVS-97494).
- Users can ask natural-language questions on the case data, including common PV queries such as emerging risks and serious case trends [BQA Test In-Progress] (PVS-96483).
- The input area has a text box with microphone voice input (stops automatically, result editable), Suggested Prompts expanded by default and collapsible, and clicking a suggested prompt overwrites the text box; default suggested prompts are configurable [BQA Test In-Progress] (PVS-96483, PVS-97494).
- The Output Format dropdown defaults to 'Narrative Plus Bullet Points'; formats include Narrative, Tabular and PSUR; with no format selected, or for prompts not about summarising the case series, the response format is not restricted [BQA Test In-Progress] (PVS-96483, PVS-97494).
- Follow-up questions are supported; all prompts and responses are kept while the popup is open, and closing it ends the session with no history kept [BQA Test In-Progress] (PVS-96483, PVS-97494).
- AI input is the user prompt, the case series or ICR grid fields allowed by the user's profile, and the product group structure where the alert uses product groups [BQA Test In-Progress] (PVS-96483).
- A fixed anti-hallucination instruction is appended to every prompt: use only the provided case data, write 'Not reported' for missing fields and never infer causality; no external knowledge, speculation or assumptions [BQA Test In-Progress] (PVS-96483, PVS-97494).
- Personal data is de-identified before AI processing using a configurable PII exclusion list [BQA Test In-Progress] (PVS-96483).
- Every response shows the disclaimer 'This is an AI generated draft, requires medical review.' [BQA Test In-Progress] (PVS-96483).
- Response actions are Try Again (at most 3 versions with navigation, disabled after 3 attempts for the same prompt), Copy to Clipboard and Add Comment, which saves the response as structured plain text [BQA Test In-Progress] (PVS-96483, PVS-97494).
- Responses are to carry supporting links and references; access is restricted to authorized users; AI processing must not affect other functionality or ongoing operations on the underlying data [BQA Test In-Progress] (PVS-97494).
- Summarization is limited to 100 cases (disabled above that) and shows 'AI response will take longer time' above 50 cases [BQA Test In-Progress] (PVS-96483, PVS-97494).
- Planned change: remove the 100-case limit and the above-50-case warning for ICR and aggregate summarization and the conversational agent, never truncate or silently drop cases, batch or chunk internally and consolidate batch outputs into one response without duplicated or contradictory statements, apply context rolling, and add a configurable upper processing limit in PV Admin beyond which the user is warned and must filter the case set [BQA Test In-Progress] (PVS-102799).

**PVOne.AI Summary panel UI**
- The 'Generate AI Summary' function at ICR alert and PEC level moves from the popup to a fixed, full-height slide-in panel anchored to the right edge; it overlays the content without reflowing the page, the rest of the application stays interactive, and backend logic is unchanged [BQA Test In-Progress] (PVS-99794).
- In the Aggregate Alert Review table, clicking a count in the New column opens a three-option context menu that includes "PVOne.AI Summary" and closes on an outside click; the panel subtitle then shows the PT context as "Product- Event (<case count>)" [BQA Test In-Progress] (PVS-99794).
- The panel header shows "PVOne.AI Assistant" in bold white by default with a close button (✕) at the far right; the panel slides in from the right and out on close [BQA Test In-Progress] (PVS-99794).
- A "Quick Prompts" section with a chevron toggle is expanded by default; when prompt chips overflow more than 3 rows a ">>" button expands and a "<<" button collapses them [BQA Test In-Progress] (PVS-99794).

**AI Proposed Disposition (ICR alerts)**
- The ICR alert configuration has an "AI Proposed Disposition" checkbox under Options; checked, the system generates AI Proposed Disposition, Proposed Disposition Rationale, Confidence Score and Narrative Summary for that alert; unchecked, none of these fields are generated or shown [BQA Test In-Progress] (PVS-98943).
- Generation is not tied to alert execution and runs asynchronously after it; the fields show "Generation in progress" in the alert output until data is available; generation can be triggered automatically or manually by the user, and a failed generation is to be retried manually later [BQA Test In-Progress] (PVS-98943).
- All AI fields carry an AI icon before the field name [BQA Test In-Progress] (PVS-98943).
- The fields are optional fields in standard ICR alerts, are not available in Adhoc ICR alerts, and in aggregate alert case series the first two of them are not available [BQA Test In-Progress] (PVS-98943).
- Disposition Configuration gets a checkbox "[AI Icon] Proposed Disposition" that marks which dispositions are eligible for AI proposal; dispositions not selected are excluded from the AI proposal logic [BQA Test In-Progress] (PVS-98943).
- Adding or removing the option on an alert configuration is audit logged, and legacy alert configurations are not affected [BQA Test In-Progress] (PVS-98943).

**Early Detection Intelligence and AI Prioritized Individual Case Review widgets**
- Two dashboard tiles, "Early Detection Intelligence" and "AI Prioritized Individual Case Review", are shown only when the AI feature flag is enabled [BQA Test In-Progress] (PVS-99554).
- Early Detection Intelligence lists the cases flagged or prioritized by the AI engine using the rules of PVS-98943, after each incremental ETL; the Early Detection Intelligence Query Name defaults to "Fatal and LT Cases" [BQA Test In-Progress] (PVS-99554).
- AI Prioritized Individual Case Review shows the cases of the "Individual Case Review" widget that match the configured bucketing criterion (an AI proposed disposition) and displays the total, e.g. 100 out of 1,000 cases [BQA Test In-Progress] (PVS-99554).
- The bucketing criterion for both widgets is configured in PV Admin and defaults to the "Safety Topic" proposed disposition [BQA Test In-Progress] (PVS-99554).
- Both widgets accumulate cases dynamically as new cases are identified, show only cases with pending review, and support all existing case series functionality on drilldown [BQA Test In-Progress] (PVS-99554).
- Due In is empty for all Early Detection Intelligence cases [BQA Test In-Progress] (PVS-99554).
- A user assigned to several products receives flagged cases from all assigned products in the notification, and case ownership is re-routed automatically when product assignment changes [BQA Test In-Progress] (PVS-99554).
- Early Detection Alerts are introduced as an alert type alongside Single Case Alerts [BQA Test In-Progress] (PVS-99554).

**PVOne.AI conversational assistant**
- A PVOne.AI option in the top header is visible on every screen (Angular UI screens only) and opens a resizable slide-over or docked panel that preserves the current screen (no data loss, form reset or scroll change) and does not overlap the grid, which adjusts to make room [BQA Test In-Progress] (PVS-99555).
- The panel is conversation-style with query history for the session; starting a new session clears history without affecting the screen [BQA Test In-Progress] (PVS-99555).
- Responses stream while generated and never show code-related information or internal system architecture; all responses are audit logged [BQA Test In-Progress] (PVS-99555).
- Guardrails limit questions to the supported business domain, and context rolling applies when the chat exceeds the token or context window [BQA Test In-Progress] (PVS-99555).
- The assistant uses the current screen or module as context; users can select cases or PECs and ask about those records, with no selection the entire alert output is the context, and for aggregate alerts only interval-period cases can be queried [BQA Test In-Progress] (PVS-99555).
- Screens covered are Aggregate Alert details, ICR (Single Case Alert), Aggregate AdHoc and Early Detection Intelligence [BQA Test In-Progress] (PVS-99555).





**References, export and feedback**
- Each PVOne.AI response has thumbs-up and thumbs-down icons below it, labelled Helpful and Not helpful on hover; feedback is optional, in place, per response and highlighted when selected; like shows "Thanks — your feedback has been recorded.", dislike is recorded at once, with an optional reason [Demo Complete] (PVS-102798).

**PVOne.AI Insights: Distribution tab**
- Note: the Cluster and Outlier detection stories themselves are not 7.6 scope. AI Cluster Detection for Aggregate and ICR alerts is tagged 8.0 (PVS-99558, Open) and AI Outlier Detection for ICR alerts is in Backlog (PVS-99792, Open).


**AI governance**
- All AI output is advisory: no AI output applies a disposition, closes an alert or commits an action without a qualified user's confirmation; every accept and override is recorded with user, reason and timestamp, and auto-actioned outputs must be monitorable as zero for high-risk features [Development in Progress] (PVS-101428).
- Each AI surface shows the basis or source, a confidence indicator and the model version; generated statements are traceable to source data, ungrounded content is withheld or flagged, and generative output is labelled AI-generated [Development in Progress] (PVS-101428).
- Each AI feature is monitored on performance, fairness, content safety and groundedness, drift, operational and override or acceptance dimensions per task type, with a configurable threshold and frozen baseline per metric; a breach sends an email with feature, metric, current, threshold and baseline values and timestamp [Development in Progress] (PVS-101428).
- All AI activity is logged with user, timestamp, action, case reference and model version in dedicated Oracle audit tables with VPD, without raw PII or PHI, and retained for a configurable period, default 365 days [Development in Progress] (PVS-101428).
- PII fields are excluded from AI by default with a PV Admin include/exclude option; field profile security applies, with a permission error when a user asks for PII fields they cannot access; chat history held temporarily in PostgreSQL is encrypted [Development in Progress] (PVS-101428).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- Literature Configuration Screen_ Additional fields including AI assessment prompt Configuration to Literature Alert Setup → Backlog (PVS-96442).
- AI Enhancements for Literature Review → Backlog (PVS-96467).
- UI Enhancements on dashboard and Literature Review Screen → Backlog (PVS-97258).
- AI proposed disposition or assigned category driven highlighting of abstract → Backlog (PVS-97495).
- AI based Category Assignment → Backlog (PVS-97501).
- AI proposed category_Special Population → Backlog (PVS-97502).
- Distribution- Aggregate Alerts → Backlog (PVS-99793).
- PVOne.AI support for Signals, Literature Alerts and FAERS datasource → Backlog (PVS-101232).
- AI Governance and User Interface Updates → Backlog (PVS-101487).
- AI Governance → Backlog (PVS-101802).
- Changes in proposed disposition fields → Backlog (PVS-102293).
- DB scan & field-level context (PVD/PVS) + Custom query criteria → Backlog (PVS-102790).
- Document / external-reference upload → Backlog (PVS-102791).
- Knowledge base for AI → Backlog (PVS-102792).
- Prompt management (per-screen · OOB · create-new) → Backlog (PVS-102793).
- Runtime Querying of External Data Sources → Backlog (PVS-102794).
- Reference traceability per point (AI Governnance) → Backlog (PVS-102796).
- Import and Export capabilities in PvOne.AI → Backlog (PVS-102797).
- AI Governance for 7.6 stories → Backlog (PVS-103374).
- Enhance AI Response Generation based on case details data → 7.7 (planned) (PVS-105213).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| AI Proposed Disposition: the cached result's identity includes the AI inputs (the AI-eligible disposition list with its descriptions, and the field descriptions); changing any of them invalidates the cached results so the AI re-evaluates the case (changed by PVS-102979 in v7.5; previously the AI_DISPOSITION_RESULT cache was keyed only on tenant, case and version, so changed dispositions or descriptions never replaced cached answers) | Changed | PVS-102979 | 7.5 |
| AI Proposed Disposition: a disposition is shown only when it results from the current disposition and field descriptions; when the rationale returns null, no disposition is shown | Clarified | PVS-103034 | 7.6 |
| PVOne.AI Summary: summarization supports one PEC at a time; selecting several PECs returns an explicit not-supported message, and the panel works on the grid's live selection | Changed | PVS-102680 | 7.6 |
| PVOne.AI Summary: default prompts refer generically to the Product and the review period and run against the open alert's date range | Clarified | PVS-103027 | 7.5 |
| PVOne.AI Summary: the alert type is passed to the AI, so ICR summaries use 'Primary PT' and Aggregate summaries use 'Event of Interest' | Changed | PVS-103142 | 7.5 |
| PVOne.AI Summary, Tabular format: case names are not selectively cited per category, every column is labelled, and category breakdowns are presented symmetrically | Changed | PVS-103075 | 7.5 |
| PVOne.AI Summary: Cumulative Paediatric and Geriatric counts match the grid (0 is reported as 0, not Null); in agg_alert -1 means 'not calculated' and 0 means 'calculated, none found', and the two are not conflated | Changed | PVS-103104 | 7.6 |
| PVOne.AI Summary: fields with no data are not tagged [blank], suspect products listed match the case series and backend data, and grouped breakdown tables show a valid percentage for missing or unreported-value rows | Changed | PVS-103545 | 7.6 |
| PVOne.AI panel: only the latest (last) user prompt can be edited | Changed | PVS-103012 | 7.5 |
| PVOne.AI panel: the Thinking display does not show internal API tools | Changed | PVS-103029 | 7.6 |
| The pvsignal.ai.disposition.fieldDescriptions configuration decides which alert fields the AI may use; a field removed from it is no longer sent to the AI (it was only a description overlay before). | Changed | PVS-103515 | 7.6 |
| After Generate AI the Case Narrative Summary appears on the case-series grid opened from an aggregate alert, including for cases answered from the dedup cache; ICR re-runs with a partial cache hit keep their cached results. | Changed | PVS-103533 | 7.6 |
| The case data sent for AI Proposed Disposition carries the IME/DME flag of the case PTs from the Important Events listing, so criteria such as "Case has IME DME" can be met. | Changed | PVS-103709 | 7.6 |
| The Generate AI Proposed Disposition option is not offered on the My Inbox ICR and Aggregate case series pages. | Changed | PVS-105478 | 7.6 |

#### Regression hotspots
- Accuracy of LLM summary content against grid and backend data (null versus zero counts, blank tags, suspect product lists, table layout): PVS-103104, PVS-103545, PVS-103075.
- Context passed from PVS to the AI prompt (alert type, review period, live grid selection): PVS-103142, PVS-103027, PVS-102680.
- AI Proposed Disposition caching after changes to disposition or field descriptions: PVS-102979, PVS-103034.
- PVOne.AI panel interaction and display (prompt editing, Thinking content): PVS-103012, PVS-103029.
- Generate AI results across screens and the dedup cache, and which fields the AI may see (7.6 testing) (PVS-103533, PVS-103515, PVS-103709, PVS-105478).

#### Data, DB & legacy-data notes
- Early Case Detection runs as an asynchronous EMR Serverless PySpark job fired after every incremental ETL run, fire-and-forget, so the existing supmonitor alert job is not delayed; the initial run processes only the latest ETL cases, not historical ones; performance impact Low to None because common ICR components are reused (PVS-99554).
- Early Case Detection adds a standalone Oracle procedure P_PROCESS_EARLY_DETECTION and a dynamic table AI_EARLY_DETECTION_<etl_exec_id> per ETL run with a weekly cleanup job, needs outbound port 9912 opened on the existing LambdaSecurityGroup, adds APP_CONFIG keys additively, and is gated behind pvsignal.ai.disposition.enabled, dormant when absent or false (PVS-99554).
- ICR case series summarization uses a new API that builds the case series for the selected rows as JSON and uploads it to Amazon S3 for the AI service; DB activity is read-only (PVS-96483). Aggregate summarization only reads the mart through the existing stored procedure (PVS-97494).
- PVOne is an internal SDK in a multi-package monorepo (@pvone/core, @pvone/chat, @pvone/state) bundled into the main application rather than lazy loaded; the summary panel change is frontend-only in pvs-ng (PVS-99794).
- AI Proposed Disposition, summarization and the conversational assistant report no DB or legacy-data impact and Medium risk (PVS-98943, PVS-96483, PVS-97494, PVS-99555).

---

<!-- KB3-MK · PV Signal Knowledge Base v3 · compiled by Mohammad Kaif · module USER · id KB3-MK-04Nov2026-0592C5681A12 -->
[kb3-mk-5]: # "Compiled by Mohammad Kaif, module USER, id KB3-MK-04Nov2026-0592C5681A12"

### 🔐 User, Security & Multi-tenancy

**Scope:** User accounts, authentication and sessions, user and workflow groups, roles, alert sharing, product assignment, study-case blinding, field-level and privacy redaction, PII protection, and (from 7.6) multi-tenant isolation and User Profiles.
**Coverage:** 45 delivered stories (18 of them not Closed in Jira) · 25 7.6 stories · 37 behaviour-relevant bugs · releases v1.0–7.6

#### How it works today
Administrators create users manually, by file import or through SCIM, and users sign in with LDAP credentials or SAML 2.0 single sign-on under GDPR session rules: a 30-minute default idle timeout, one concurrent session per user ID and account lockout after 3 failed attempts. Each user is placed in the default 'All Users' group and in a mandatory Workflow Group; User Groups carry product access and roles, while the Workflow Group decides which alerts and workflow rules the user sees and whether justification is forced on disposition or priority change. Roles are granular per module (configuration, reviewer, viewer), and a user's effective permissions are the union of user-level and group-level roles. Alert owners share alerts with users or groups, with full access or (for aggregate alerts) read-only access, and Product Assignment maps products to assignees under a dedicated edit role. For PVCM clients, case data is blinded or redacted dynamically from the PVR field profiles linked to the user's groups plus the PV Admin privacy field profiles, and backend security policies mask PII columns in the database. Multi-tenancy (Org/tenant hierarchy, tenant switching, tenant data isolation) and User Profiles are not live in delivered releases; they are being built in 7.6.

#### Capabilities and business rules

**Authentication and single sign-on**
- Single sign-on is based on SAML 2.0; once logged in to PV Signal, the user reaches sub-systems such as PV Reports without signing on again (PVS-1898, v4.0).
- An in-house RxLogix SSO server lets PV Signal and PV Reports authenticate together for customers without their own SSO: login and logout go through the SSO server, no credentials are requested when navigating to PV Reports and Spotfire, a PV Signal session timeout also times out PV Reports, and it must work behind a web load balancer (PVS-8178, v6.5, Jira status Product Owner Reviewed).
- The application supports HTTPS (PVS-47978, v6.1).
- The account is locked after 3 unsuccessful login attempts, with the message "Sorry, we were not able to find a user with that username and password."; an admin unlocks it (PVS-47978, v6.1). Lockout also applies in SSO-enabled environments (PVS-37808, v6.1).
- All successful and failed login attempts are logged, including attempts from an invalid or expired session (PVS-27757, v6.1).
- Login with system user accounts is restricted, and non-LDAP (unnamed) accounts can be disabled (PVS-81791, v7.0).
- Object IDs in URLs are encoded rather than exposed as-is (IDOR mitigation) (PVS-45996, v6.1).
- Opening PV Admin from PV Signal keeps the PV Signal session active (PVS-93477, v7.0).
- Generating a token for graph requires DEV_ROLE (PVS-85130).

**Session management**
- Before the session times out, a popup asks the user whether to continue the current session, implemented as in PVR (PVS-12961, v5.4; PVS-27757, v6.1).
- The user is logged out after inactivity; the interval is configurable through PV Admin, default 30 minutes (PVS-27757, v6.1). The backend property springsession.timeout.interval is expressed in minutes (for example 25), not seconds (PVS-94174).
- Concurrent logins for the same user ID are restricted to one device; a new login ends the previous session, which shows "User got logged into another window now" (PVS-27757, v6.1).
- Temporary session cookies are cleared on logoff, session expiry and browser close; persistent cookies are not used; the session identifier does not reveal the technology used; logout fully terminates the session (PVS-27757, v6.1).

**Last login banner, policy link and confidential logo**
- A 'Last Login' banner is shown next to the username in the user's configured timezone, e.g. "Last Login: 25-Sep-2023 02:58 PM (GMT +05:30)" (PVS-47980, v6.1).
- The login page shows a 'Security & Privacy Policy' hyperlink at the bottom with the RxLogix copyright text, configured through PV Admin; when no link is configured, the PVS standard page is displayed (PVS-47980, v6.1).
- A confidential logo is added to every export format and type (alert detail, detection summary, case form, activities, signal reports, audit log, case detail, import logs), enabled by default; confidential text is hidden/disabled by default and existing client configuration is not overridden (PVS-47980, v6.1).

**User accounts and provisioning**
- Users can be created and modified, with an audit log of creation and modification (PVS-1922, v3.1).
- User creation, enable/disable, lock/unlock, reset and downsizing of access rights are available only to admins; passwords are never displayed (PVS-47978, v6.1).
- A user can be saved without directly assigned roles, because roles can come from user groups (changed by PVS-64020 in v6.1; previously at least one role was required).
- User Management and Group Management fields enforce their character limits in the UI, e.g. Department max 255 (PVS-44005, v6.1).
- When importing new users, the Upload button stays disabled until a file is attached (PVS-52875, v6.1).
- PV Admin configuration 'Default Workflow Group' (Advanced, default value 'Default') is auto-assigned to every user created manually or via SCIM; existing users and their workflow group assignments are not changed (PVS-79036, v7.0).
- Users created via SCIM get their timezone assigned at creation, and the workflow group and timezone sync runs in real time (PVS-79036, v7.0).
- Users created via SCIM receive the default 'All Users' group and workflow group exactly like users created from the UI (PVS-96163, v7.1), and are added to the user cache so they can open alerts and see shared alerts immediately (PVS-91245, v7.0).
- When a user is onboarded in PVS with the relevant roles, the PVA (Spotfire) account is created automatically (PVS-94794, v7.1.1).
- Every user, regardless of role, can update their timezone in Settings > User Preferences (PVS-81077, v7.0).
- The 'Integrated Review' checkbox is not available under Settings > User Preferences, and navigating to Qualitative review opens the listing page rather than the review screen (PVS-3160, v4.0).
- 'Copy users to PV Reports' copies only the roles common to both applications (ROLE_SHARE_ALL, ROLE_SHARE_GROUP); other PVS roles such as Admin are not transferred and must be assigned in PVR (PVS-92899).

**System and migration users**
- A 'System' user performs all factory-settings seeding (previously done by Signal Dev) and activities such as business-rule flagging only; its account is not enabled, and it does not appear in User Management or in any user dropdown (Share With, Assigned To, Meeting Owner, Meeting Attendees), though it stays in the backend table (PVS-81791, v7.0).
- PV Admin Advanced 'Migration User' configuration (Username, Full Name; blank by default) creates a backend-only, non-enabled migration user; once created, the configuration can no longer be changed; no migration user exists in an OOB setup (PVS-81791, v7.0).
- Upgrade does not update users that are part of the system; with Signaldev disabled before upgrade the application restarts and works without it, and Signaldev is not selectable or used in seeding (PVS-81791, v7.0).
- PV Analytics is not impacted: system-user activities remain visible in alert operational metrics (PVS-81791, v7.0).

**User groups and workflow groups**
- A User Group has User Group name, Description and Display (Yes/No) (PVS-36, v1.0).
- Group Type is mandatory (User Group by default, or Workflow Group); a Workflow Group has no Allowed Products and offers Force Justification (default) or No Justification, controlling whether justification is required on disposition and priority change; user creation has a separate mandatory Workflow Group selection (PVS-3715, v4.0).
- Alerts and workflow rules are visible only to users in the same Workflow Group who also have access to the alert's products through their User Group (PVS-3722, v4.0).
- A user appears in alert sharing and user search only when attached to a workflow group (PVS-97030).
- Group Management offers 'Create Workflow Group' and 'Create User Group' buttons, and 'Copy Groups to PV Reports' is renamed 'Copy User Groups to PV Reports' (PVS-22512, v6.1).
- The Group Management grid shows only Name, Type, Description, Last Updated (user time zone), Date Created, Created By and Action (View read-only, Edit), sortable on all fields; the Name hyperlink opens the read-only view (PVS-22512, v6.1).
- Group Name accepts 255 characters and Description 4000 characters; the 'Max: 4000 characters' text is removed; Create Workflow Group opens in the same tab without a Type option (PVS-22512, v6.1).
- Roles can be assigned at User Group level, and users are assigned at User Group and Workflow Group level (PVS-22512, v6.1).

**Roles and permissions**
- The role model provides view-only, configuration and reviewer access per module (e.g. Individual Case Review Configuration, Individual Case Reviewer), replacing the earlier reviewer roles; the Alert editor role is removed; administrators can perform all activities (PVS-10145, v5.1).
- A user needs the Configuration role for an alert type to see those alerts in View Alerts; only an admin or the owner can modify an alert unless the user holds 'Execute Shared Alerts'; shared users can view and copy (PVS-10145, v5.1).
- Sections and dashboard widgets are hidden when the user lacks the corresponding role (aggregate configuration, signal section, etc.) (PVS-10145, v5.1).
- Effective roles are the union of user-level and group-level roles; User listing, User Configuration and Audit Log display only the roles assigned at user level (PVS-49971, v6.1), while the Control Panel user export lists the union (PVS-97294).
- Aggregate Alert Reviewer, Aggregate Alert Viewer and View All roles extend to VigiBase, and a new VigiBase Alert Configuration role exists; administrators hold these activities by default; role add/remove for users is audited (PVS-13639, v5.5).
- 'Configure Data Mining Variable' role: without it, the Data mining option is greyed out with no variable selected in create and edit. 'Associate Business Rules' role: without it, 'Apply Standard Rule' is selected by default and the section is greyed out for Aggregate, ICR and EVDAS alerts. Role changes are audited (PVS-17114, v6.5, Jira status Ready For Product Owner's Review).
- Data mining options in aggregate alert configuration are shown only to users holding 'Data Mining Runs (Advanced)'; the role is outside any role hierarchy and must be assigned explicitly, even to admins (PVS-88579).
- Configuring a scheduled (non-adhoc) alert requires the Data Mining Run role; without it the Adhoc Run checkbox is forced on and disabled (PVS-94048).
- 'Signal Management Creation(Advanced)' role: only this role can update Date Closed (or the milestone mapped to date closed) once set; the standard Signal Management Creation role can add it but not modify it (PVS-17957, v6.5, Jira status Open).
- Group Manager role lets its holders edit, update and delete alert configurations, signals and queries owned by other group members; members without it get a validation message (PVS-3548, v6.5, Jira status Open).
- Only a safety lead (or a user with the safety lead role) may change alert priority (PVS-354, v2.0); PVS-3738 (v6.5, Jira status Open) plans to remove Safety Lead configuration in favour of user groups.
- The Super administrator role is hidden from Create User, User Groups, User Management and Role Management unless enabled through configuration (PVS-48997, v6.1).
- The 'Show Signal Dashboard' role is removed from Role Management for Argus and PVCM setups (PVS-47987, PVS-48997, v6.1).
- The 'Evdas Auto Download' role appears in user role management only when the EVDAS auto-download utility is installed (PVS-30595, v5.6.3); the EADU module is visible only to users explicitly granted ROLE_EVDAS_AUTO_DOWNLOAD, higher roles do not inherit it, so it is hidden by default after upgrade (PVS-92963, v7.0).
- 'View Only Personal Reports' role (user and group level, default false): holders can download only their own Case Form and Reports Library outputs; it is enforced if any of the user's groups has it, and Admin does not override it (PVS-98590, v7.1.1 and v7.0.1.5).
- The Configuration Viewer role can view Signal Memo Configuration, like the other System Configuration screens (Email Configuration, Substance Frequency Viewer, EVDAS Data Upload) (PVS-99957, v7.1.3).

**Alert sharing and read-only access**
- Aggregate alert output can be shared read-only from alert configuration or from the listing after execution; not applicable to Adhoc aggregate alerts (PVS-64353, v7.0).
- Selecting a user or group in 'Share With' grants full access by default; clicking the name toggles read-only and appends 'R' to it, and clicking again toggles back (PVS-64353, v7.0).
- Read-only users are treated as Aggregate Viewer: they can view configuration and output, generate case series and export, but cannot update Share With, edit/delete/run the configuration or perform alert-level review (state and review icon hidden); a read-only group applies to all its members (PVS-64353, v7.0).
- The alert owner always has full access, and the auto-populated 'Assigned To' user in Share With cannot be removed or changed (PVS-64353, v7.0).
- Admin users in the alert owner's workflow group get default access to all alerts (review, library, executions, Alerts widget, resharing) without explicit sharing (PVS-11540, v6.5, Jira status Open).

**Product Assignment**
- Product Assignment is managed from PV Signal through the 'Product Assignment' option under 'User Preference', shared with PV Reports; all users have read-only access with search, sort, filter and export (PVS-9041, v5.0).
- Editing requires the 'Manage Product Assignments' role, described in Role Management as "Create, Update and Delete Product Assignments" (PVS-9041, v5.0).
- Product uses the standard product dictionary at any level; selecting multiple hierarchies saves them as separate rows; Product Hierarchy is auto-populated from the selected product (PVS-9041, v5.0).
- Import Assignments accepts CSV/Excel, validates the format and shows 'The file format is not correct...' on mismatch; an i icon opens the 'Import Assignment format' popup with the expected columns; Import column blank imports the row, 0 discards it; initial and incremental imports are supported; user names are validated against the customer LDAP directory (PVS-11129, v5.0).
- Bulk upload persists valid rows and reports failures; a row violating the rule that a primary assignee cannot have assignments under a different Alert Group is skipped and reported (PVS-99761, v7.1.2).

**Product-based access (v6.5 stories, Jira status Open)**
- Product security follows the dictionary hierarchy: access at a higher level extends to all lower levels but not upward; assignment is allowed at any level including custom fields; applied to dictionary search, alert creation and alert viewing (PVS-4732, v6.5, Open).
- User Group configuration replaces Available/Selected/Allowed products with 'Primary assignment' (with 'All Other Product Access' checkbox) and 'Other products Assignment'; a product in Primary assignment cannot also be added to Other products Assignment (warning shown) (PVS-4797, v6.5, Open).
- The group listing renames 'Allowed products' to 'Primary products' and adds 'Other Assigned products' and 'All Other Products' (Yes when the checkbox is checked, Other Assigned products then blank); legacy groups show blanks (PVS-4798, v6.5, Open).
- Qualitative and Quantitative review grids get 'My products' (Primary assignment) and 'Other products' radio filters; with no other products configured, no alerts show and the warning 'No Alerts are configured for other products' appears (PVS-4722, v6.5, Open).

**Study-case blinding (PVCM clients)**
- Users in user groups linked to PVR field profiles with fields marked Blinded are blinded users/groups in PVS; groups without blinded fields, and users in groups with no field profile, are unblinded with access to all fields in PVS and PVA. User group configuration in PVS is unchanged (PVS-57014, v7.0).
- Blinded users and groups carry an icon with tooltip 'Blinded' in Share with and Assigned To of all alert types, Action Item Assigned To, Product Assignment, Signal Management Assigned To and Select Users dropdowns (PVS-57014, v7.0), also next to the username in Assigned To on the alert grid, case details and Import Configuration dropdown, and in the Share with modal of the My Links widget (PVS-80245, PVS-91915, v7.0).
- PV Admin 'PVS-PVA Field Profile' (Application Config > PV Signal > Advanced options) accepts exactly one PVR field profile used to blind/redact fields in PVA files (safety DB, vaccines and drugs); none is set by default (PVS-57014, v7.0).
- Blinding is determined at study level, not by case blinding status, using C_IDENTIFICATION.FLAG_UNBLIND: 1 or null = unblinded/complete/eligible for unblinding, 0 = blinded; the logic covers Blinded, Blind Broken, Study Complete and Unblinded; non-study cases are never blinded, so mixed alerts blind only study cases (PVS-59267, v7.0).
- For blinded users, fields marked Blinded in their profile show 'Blinded' dynamically in all sections with case data, including current, archived and adhoc alerts and DMV drilldown; fields not marked Blinded display as for unblinded users (PVS-59153, PVS-59267, v7.0).
- With two blinded profiles through two groups, the union of blinded fields is blinded (PVS-59153, v7.0).
- The Alert Level Review product widget blinds product names like the ICR 'Product Name' field, showing 'Blinded' or 'Redacted' per the PVR field profile (PVS-87990, v7.0).
- Advance filter value dropdowns do not expose values of blinded fields to blinded users (PVS-80844, v7.0).
- Removing a field profile from a user group in PVR is detected and the PVS cache refreshed, so the users become unblinded and see all fields (PVS-79116, v7.0).
- Earlier backend-configured blinding (a PVR query defining qualifying cases plus a field list, 'Blinded' shown across screens and exports, PT shown as 'Blinded' in history/comment headers) is tracked in PVS-14144 (v6.5, Jira status Open).

**Field-level redaction (PVCM clients)**
- Fields are restricted by the field profile assigned to user groups in PVR, harmonised with PVS through Central Field Management, across every section showing case data, including current, archived and adhoc alerts and DMV drilldowns (PVS-59118, v7.0).
- Fields marked Redacted or Hidden in the user's field profile display as 'Redacted' dynamically; the PVR 'Hidden' parameter is treated as Redacted (PVS-59118, v7.0).
- Fields not included in a user's field profile remain visible and are not treated as Redacted (PVS-59118, v7.0). v2 stated the opposite; the story governs.
- A field Redacted/Hidden in one profile and Blinded in another displays as Redacted (PVS-59118, v7.0). v2 said Blinded wins; the story governs.
- A group with an empty field profile, or no field profile, grants access to all fields; with several groups the union of Redacted/Hidden fields is shown as Redacted (PVS-59118, v7.0).
- Aggregate calculated fields configured as Redacted or Hidden display as Redacted (PVS-59118, v7.0).
- Redaction and blinding are not applied to external data source drill-downs (FAERS, JADER, etc.); values display as loaded (PVS-92533, v7.0).

**Auto Redaction of Privacy Fields**
- PV Admin configuration 'Auto Redaction of Privacy Fields' is enabled by default in OOB PVCM setups (PVS-86158, v7.0).
- When enabled, the union of fields in all Privacy Field Profiles in PV Admin is redacted for every user, blinded and unblinded alike, irrespective of PVR field profiles, and on top of the user's PVR redaction/blinding rules; it covers case line listing, case series, case details and all areas of PVS-59118, plus PVA visualizations and filters (PVS-86158, v7.0).
- A field that is both blinded and a privacy field displays as Redacted (privacy profile wins) (PVS-86158, v7.0).
- Updating or deleting a privacy field profile in PV Admin takes effect in real time (PVS-86158, v7.0).
- Privacy fields are used only for auto-redaction, not for user access or hidden-field logic; the field profile "Excluded From Privacy Location" setting does not affect them (PVS-86158, v7.0).
- When the configuration is disabled, only the user's field profile applies and privacy fields are not auto-redacted (PVS-86158, v7.0).

**PII and credential protection**
- All passwords used for authentication (database, email server etc.), whether in externalized configuration files or the database, are stored encrypted (PVS-1229, v5.5; PVS-47978, v6.1).
- PII fields are secured at rest in PVS databases when data security is applied in PVD, using the PVD PII field list; only authorised users can view PII in the database, and the application display of PII is unchanged, with DOB masked as '########' (PVS-47734, v6.1).
- Backend security policies restrict access to configurable application-schema tables/columns at query time with no UI impact; defaults cover DOB for ICR alerts, user Full Name and Email (PVS-69942, v7.0) and all audit log tables (changed by PVS-79071 in v7.0; previously DOB, Full Name and Email only).
- Audit log access is admin-only (PVS-47978, v6.1).

**Regulatory security frameworks (v6.5, Jira status Open)**
- Placeholder compliance stories: FDA Security Authorization process similar to NIST SP800-37 (PVS-1900), NIST SP800-53 security controls (PVS-1901), FISMA/NIST/OMB (PVS-1902), FDA 3250 series SMG and HHS policies (PVS-1903), HHS Information Security Program Contractor Oversight Guide Section 2 (PVS-1904), GDPR guidelines (PVS-8175); no functional rules recorded.

**Multi-tenancy before 7.6**
- Umbrella story: PV Signal to support multi-tenancy with a multi-tenant safety system and PV Reports; new tenants added via ETL without extra configuration and receive OOB configuration unless the admin customises (PVS-75615, v7.2, Jira status Open). Functional delivery is tracked in the 7.6 stories below.

#### 7.6 — in progress (scope may change)

**Tenants, Org Admin and user onboarding**
- Org Admin manages users at Org and tenant level. On the user creation screen the "Create User" header is removed and a mandatory Tenant(s) typeahead multi-select, listing all tenants including the Organization, appears below User Name; several tenants can be associated at onboarding; removing a tenant that is the Default Tenant clears it; selecting a single tenant makes it the default; removing all tenants leaves the user visible at ORG level; a user without a tenant cannot be saved; a new "ORG Admin User" section sits under Roles, and when ORG Admin = Yes the Org tenant is mandatory and cannot be removed [BQA Test In-Progress] (PVS-97117).
- The Org Admin role exists only for multi-tenant clients (no user is Org Admin on single-tenant or existing clients) and applies only at the Organization hierarchy; Org Admin sees all installed applications and org-level configurations, and the Tenant(s), Default Tenant and Organization Roles options on user creation; after switching into a tenant, only that tenant's menus and options show; Org Admin cannot operate in tenant applications without being part of a tenant, and can disable and re-enable tenants (Tenant Management page shows Disabled / Active) [BQA Test In-Progress] (PVS-97118).
- Tenant Admins and Tenant Users are standard application users whose permissions derive entirely from their application roles; a user holding both Org Admin and tenant roles sees Org-level options in the ORG hierarchy and only tenant-role options inside a tenant [BQA Test In-Progress] (PVS-97118).
- SCIM creates users and assigns them to one or several tenants; tenants not named in a request are unaffected; an invalid tenant identifier rejects the whole request, including non-tenant attribute changes, and the user is not created; a request with no tenant identifier (with or without organization name) onboards the user into the organization hierarchy with no roles; the existing SCIM API used by clients is unchanged; SCIM-created users choose their default tenant at login [BQA Test In-Progress] (PVS-97109).

**Default tenant and tenant switching**
- The default tenant is the landing tenant after login. A user onboarded to a single tenant gets it as default automatically (ORG-level and tenant-level users); a user with several tenants must select a default at login before continuing, and the choice is saved; the selection prompt reappears when the default tenant is disabled, removed or offboarded; opening a linked application keeps the same tenant context [BQA Test In-Progress] (PVS-97241).
- When an organisation tenant is assigned to a user, its tenant hierarchy is listed in the first-login Default tenant popup and in the User Preferences Default tenant dropdown, whether or not the user is Org Admin (PVS-104329, 7.6). The PVS-97117 test scenarios state the Default Tenant option is removed from the User Management screen, while PVS-97118 lists Default Tenant among the Org-Admin-only user creation options.
- The current Tenant and/or Organization is shown on the top-left banner; in MT setups the tenant/org name appears in parentheses after the user name (single-tenant display unchanged); Last Login reflects the logged-in tenant [BQA Test In-Progress] (PVS-96611).
- For users with several tenants the tenant name is clickable and opens a switch menu with a search box (immediate filtering with the standard loader), tenants sorted alphabetically ascending, org names suffixed "(Org)", and the active tenant highlighted at the top [Ready for BQA Testing] (PVS-96611). Switching shows a confirmation popup (not a warning) with 'Yes' / 'No' options (PVS-104268, PVS-104275).

**Tenant data isolation by module** (enforced only on multi-tenant installs, flag IS_MT_ENV; single-tenant installs unchanged, PVS-97400, PVS-97402)
- Common rules: backend tables identify each tenant; users cannot view or query another tenant's data; all UI data is filtered by the logged-in tenant; a multi-tenant user must switch tenant to see another tenant's data; Share With, Assigned To and Select Users list only the tenant's users and groups; STATS scores are calculated only on the tenant's dataset; tenant-specific configurations apply only to that tenant [BQA Test In-Progress] (PVS-89959).
- Aggregate module including Adhoc Aggregate alerts, across Safety, FAERS, VAERS, VigiBase and JADER, with X-TENANT-ID header validation; AWS execution is excluded (its isolation story PVS-97405 is descoped) [BQA Test In-Progress] (PVS-89959).
- ICR alerts including Adhoc ICR, Case Details and drilldown; Data Transmission and Blinding work within the active tenant [BQA Test In-Progress] (PVS-97400).
- Adhoc Observations: workflow rules and review operations are tenant-specific, and the same observation name can exist in different tenants [BQA Test In-Progress] (PVS-97401).
- Signal Management including exports and linked modules: workflow rules, workflow states, state values and action status values are per tenant, and report settings such as "PBRER Report – Exclude Signals based on Disposition" and field labels apply per tenant [BQA Test In-Progress] (PVS-97402).
- Dashboard including dashboard user preferences: dashboard and widget counts for alerts, signals and actions reflect only the current tenant [BQA Test In-Progress] (PVS-97403).
- Reporting module: generated reports use the active tenant's data and configuration; the Audit Log shows only operations performed in the logged-in tenant [BQA Test In-Progress] (PVS-97404).
- Product Assignment, User Assignment and miscellaneous: API tokens are tenant-specific (one token per user per tenant) and a token from one tenant fails authorization in another; product groups created via API or UI, batch signaling, batch lot data and batch information updates stay within their tenant [BQA Test In-Progress] (PVS-97549).
- Stratification and Subgrouping: stratification is tenant-isolated and subgrouping configured at ORG level through ten CMT keys in PV Admin, with Safety and FAERS scores computed on tenant-specific parameters; Categories, Comments, DSS and Statistical Algo get Org and tenant level configuration handling [BQA Test In-Progress] (PVS-97576). PVS-93503 states stratification parameters remain uniform across tenants for external sources, so the two stories disagree.
- AI features: every AI record (configuration, AI output fields, confidence scores, prompt and response logs, embeddings, history and audit tables) carries the tenant ID; all AI configuration is tenant-level, including feature toggles such as AI Proposed Disposition, per-disposition prompt text up to 8,000 characters, the PII de-identification exclusion list and the LLM provider with its own API credentials; each new tenant gets an isolated copy of the Gold AI configuration; entitlement and token/cost usage are enforced and metered per tenant; LLM payloads, chatbot and case summary input come only from the logged-in tenant [Ready for BQA Testing] (PVS-101801).

**External data sources**
- FAERS, VAERS, JADER and VigiBase keep one centralized PVD and a common product dictionary; each tenant enables or disables sources independently; product groups and event groups are tenant-specific; one centralized adapter processes all tenants with concurrent executions and complete segregation through ingestion, stratification, scoring and alerting; single-tenant customers are unaffected [BQA Test In-Progress] (PVS-93503).
- Literature: PubMed public APIs and PubMed configuration are shared at ORG level, with a tenant ID check on each request and concurrent PubMed alerts for several tenants; the EMBASE token is stored per user and can be reused in all the user's tenants without extra licensing; all other configuration, including queries, stays tenant-level; Assigned To and Share with list only tenant users and groups; same-name alerts are allowed across tenants [BQA Test In-Progress] (PVS-96662).
- EVDAS upload: configurations, storage paths, directories and naming are tenant-specific; uploaded CLL and eRMR files (including substance frequency) pass a tenant ID check and are accepted only when it matches the logged-in tenant; uploads are invisible across tenants; when several tenants monitor the same ingredient their eRMR files are stored and processed separately [BQA Test In-Progress] (PVS-96608, PVS-97968).
- EVDAS alert execution runs only on the logged-in tenant's CLLs, eRMR files, EVDAS queries, product groups, event groups and schedules; only that tenant's inputs are selectable; counts and scores never use other tenants' data; results can be viewed, filtered and exported only by the owning tenant [BQA Test In-Progress] (PVS-97963).
- EVDAS drill-down, charts data, case details and WWID linking display only the logged-in tenant's data, including when tenants monitor the same ingredient [BQA Test In-Progress] (PVS-97964).

**Authentication**
- One SSO provider per tenant, vendor-agnostic (SAML or OIDC), enrolled, edited and retired by tenant admins through the UI [Open] (PVS-103623).

**User Profile (human or animal health domain by configuration)**
- User Profile configuration in PV Admin > Advanced bundles the case universe (drug/device criteria), Product Browser Type (e.g. Vaccine opens the Vaccine product browser), Event Browser Type (e.g. Vet opens the VedDRA browser), templates configured in PVR and referenced by name, and non-valid queries; it is seeded at install/upgrade, and Animal Health OOB values are defined in PVS-99481 [BQA Test In-Progress] (PVS-97531).
- Only one profile is configured at a time, per domain (animal or human health); changes apply in real time without restart; Profile Name is mandatory, unique within the tenant (duplicates rejected with a validation message), alphanumeric plus spaces, hyphens and underscores, up to 255 characters [BQA Test In-Progress] (PVS-97531).
- Fields newly added to a template show blank values in old and new alerts; fields removed from a template disappear from old and new alerts and are removed from views, advanced filters, business rules and other linked areas [BQA Test In-Progress] (PVS-97531).
- ICR/Case Line Listing fields follow the profile's CLL template; aggregate output columns (counts such as New Spon, Cum Spon, New Serious, Cum Serious, scores and other columns) follow the Aggregate Alert Template, configured in PVS, of the profile under which the alert executed; aggregate and Adhoc Aggregate case series follow the profile's Case Series template, keeping Flexible Case Series features [Demo Complete] (PVS-97534).
- Two independent Non-Valid Queries per profile, configured in PVR: Non Valid Query (ICR) for ICR execution and Non Valid Query (Aggregate) for aggregate execution; template and query changes apply in real time to that profile only; MT setups hold this per Tenant–User Profile; OOB drug/human health behaviour is unchanged [Demo Complete] (PVS-97534).
- Case Details template per User Profile (existing backend configuration): OOB drug template unchanged, VET profile uses the Animal Health Case Details Template; hiding PVS sections and adding or removing fields still work; mappings are tenant-scoped; the template applies at every Case Details entry point (ICR grid, aggregate case series, Adhoc ICR and Adhoc Aggregate, Case Detail side panel, Case Form PDF, Generate CIOMS); with no template mapped, opening Case Details shows an error saying no Case Details template is mapped to the active User Profile [Ready for BQA Testing] (PVS-97535).
- Blinded and Redacted fields keep their rules on Case Details for every profile (the template does not override them), and blinding and redaction are extended to non-SIAB setups by mapping each Case Details and case series field to a common Java variable [Ready for BQA Testing] (PVS-97535).
- Animal Health setups show the Animal Health product dictionary and the VedDRA event dictionary according to profile or system context in every area, driven centrally from PVR/PVCM (PVR-107848); MedDRA stays visible and selectable alongside VedDRA; AH events are coded in VedDRA; the criteria sheet shows the VedDRA version instead of MedDRA; case qualification logic still works on MedDRA; VedDRA upgrades follow the MedDRA recoding process; the Product Group API supports AH [BQA Test In-Progress] (PVS-97920).
- Scope of User Profile in 7.6: it drives the product and event browsers, CLL, aggregate, case series and case details templates, non-valid queries, dictionaries (PVS-97531, PVS-97534, PVS-97535, PVS-97920); Signal Management field mapping (PVS-97863) moved to 7.7 after 30-Sep-2026. It does not govern alert, product group or event group visibility, user group profile selection, dashboard counts, Product Assignment, Business Rules, ADMC, View Alerts, Import Configuration or Reporting in 7.6; v2 statements to that effect relied on the Phase 2 stories below. Dashboard and widget counts in 7.6 are scoped by tenant (PVS-97403), not by profile.

**Descoped from 7.6 (moved to Backlog after 3-Sep-2026)**
- PVS-97405: Data Isolation & Security for AWS Alert Execution, Hierarchy alerts & ADMC for Non-SIAB Setup.
- PVS-97530: User Profiles for Alerts, Product Group, Event Groups (Phase 2).
- PVS-97533: User Group changes for User Profile (Phase 2).
- PVS-97536: Dashboard, Product Assignment, Product Type Config, Business Rules, Important Events for User Profile (Phase 2).
- PVS-97537: ADMC, View Alerts, Import Configuration & Reporting for User Profile (Phase 2).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- Separate roles for updating the user roles → 7.7 (planned) (PVS-77947).
- User Profile Configuration- Signal Management Fields Config → 7.7 (planned) (PVS-97863).
- MFA Support | Support two factor authentication for LDAP based users of PV Reports Application → Backlog (PVS-99532).

#### Behaviour changed or clarified by bug fixes

| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| Authentication: the account is locked after repeated wrong passwords, including in SSO-enabled environments. | Clarified | PVS-37808 | 6.1 |
| Authentication: object IDs in URLs are encoded rather than exposed as-is (IDOR mitigation). | Changed | PVS-45996 | 6.1 |
| Authentication: opening PV Admin from PV Signal keeps the PV Signal session active; PV Admin's user fetch from PVS no longer drops the session. | Clarified | PVS-93477 | 7.0 |
| Authentication: generating a token for graph requires DEV_ROLE. | Clarified | PVS-85130 | n/a (non-issue) |
| Session: springsession.timeout.interval is set in minutes (e.g. 25), not seconds; idle timeout follows that value. | Clarified | PVS-94174 | n/a (configuration) |
| User accounts: User and Group Management fields enforce character limits in the UI (Department max 255). | Changed | PVS-44005 | 6.1 |
| User accounts: when importing new users, the Upload button stays disabled until a file is attached. | Changed | PVS-52875 | 6.1 |
| User accounts: a user can be created without direct roles, because roles can be assigned through user groups. | Changed | PVS-64020 | 6.1 |
| User accounts: every user, regardless of role, can update their timezone in Settings > User Preferences; the OK/save button shows for non-admins. | Changed | PVS-81077 | 7.0 |
| User accounts: SCIM-created users are added to the user cache like UI-created users, so they can open alerts from the dashboard and see shared alerts immediately. | Clarified | PVS-91245 | 7.0 |
| User accounts: SCIM-created users get the default 'All Users' group and workflow group like UI-created users. | Clarified | PVS-96163 | 7.1 |
| User accounts: onboarding a user in PVS with the relevant roles automatically creates their PVA (Spotfire) account. | Clarified | PVS-94794 | 7.1.1 |
| User accounts: Copy users to PV Reports copies only ROLE_SHARE_ALL and ROLE_SHARE_GROUP; other roles such as Admin must be assigned in PVR. | Clarified | PVS-92899 | n/a (by design) |
| Groups and sharing: users appear in alert sharing and user search only when attached to a workflow group. | Clarified | PVS-97030 | n/a (non-issue) |
| Roles: 'Show Signal Dashboard' is removed from Role Management for Argus and PVCM; Super administrator is hidden from Create User, User Groups, User Management and Role Management unless enabled via configuration. | Changed | PVS-47987, PVS-48997 | 6.1 |
| Roles: User listing, User Configuration and Audit Log display only user-level roles; the user still holds the union of user-level and group-level roles. | Changed | PVS-49971 | 6.1 |
| Roles: the Control Panel user export lists the union of directly assigned roles and the roles of the user's groups. | Clarified | PVS-97294 | n/a (by design) |
| Roles: 'Evdas Auto Download' appears in user role management only when the EVDAS auto-download utility is installed. | Changed | PVS-30595 | 5.6.3 |
| Roles: the EADU module is visible only to users explicitly granted ROLE_EVDAS_AUTO_DOWNLOAD; higher roles do not inherit it, so it is hidden by default after upgrade. | Clarified | PVS-92963 | 7.0 |
| Roles: data mining options in aggregate alert configuration require 'Data Mining Runs (Advanced)', assigned explicitly even to admins (no role hierarchy). | Clarified | PVS-88579 | n/a (non-issue) |
| Roles: configuring a scheduled (non-adhoc) alert requires the Data Mining Run role; without it Adhoc Run is forced on and disabled. | Clarified | PVS-94048 | n/a (non-issue) |
| Roles: 'View Only Personal Reports' (user and group level, default false) limits Case Form and Reports Library downloads to the user's own outputs; any group having it enforces it; Admin does not override. | Changed | PVS-98590 | 7.1.1; 7.0.1.5 |
| Roles: Configuration Viewer can open Signal Memo Configuration like other System Configuration screens. | Clarified | PVS-99957 | 7.1.3 |
| Product Assignment: bulk upload saves valid rows and reports failed ones; a row breaking the rule that a primary assignee cannot have assignments under a different Alert Group is skipped and reported, and the log is not marked Success for a discarded batch. | Clarified | PVS-99761 | 7.1.2 |
| Blinding: the blinded (eye) icon shows next to blinded users and groups in Assigned To on the alert grid, case details and Import Configuration dropdown, and persistently in the My Links widget Share with modal. | Clarified | PVS-80245, PVS-91915 | 7.0 |
| Blinding: advance filter value dropdowns do not expose blinded field values to blinded users. | Clarified | PVS-80844 | 7.0 |
| Blinding: the Alert Level Review product widget shows 'Blinded' or 'Redacted' per the PVR field profile, like the ICR 'Product Name' field. | Clarified | PVS-87990 | 7.0 |
| Blinding: removing a field profile from a user group in PVR refreshes the PVS cache, and unblinded users see all field data. | Clarified | PVS-79116 | 7.0 |
| Redaction: redaction and blinding are not applied to external data source (FAERS, JADER, etc.) drill-down data. | Changed | PVS-92533 | 7.0 |
| PII protection: backend VPD policies are pre-configured by default for user Full Name and Email and all audit log tables, in addition to DOB. | Changed | PVS-79071 | 7.0 |
| Multi-tenancy (7.6): switching tenant shows a confirmation popup with 'Yes' / 'No' options, per PVS-96611; no code fix was made. | Clarified | PVS-104268, PVS-104275 | 7.6 (no fix needed) |
| Multi-tenancy (7.6): an assigned organisation tenant's hierarchy appears in the first-login Default tenant popup and the User Preferences Default tenant dropdown, with or without Org Admin. | Changed | PVS-104329 | 7.6 |
| The tenant-switching warning popup has the same styling and layout on Grails and Angular screens. | Changed | PVS-105279 | 7.6 |
| Opening another tenant's case series URL shows the standard 404 page instead of "Database Server Error" or "Access Denied". | Changed | PVS-105515 | 7.6 |

#### Regression hotspots
- Blinding and redaction coverage: individual screens, widgets, filters and caches that missed the field-profile rules, or applied them where they should not (PVS-80245, PVS-87990, PVS-79116, PVS-92533).
- SCIM-created users not receiving what UI-created users get, such as cache entries, default groups and downstream accounts (PVS-91245, PVS-96163, PVS-94794).
- Role visibility driven by role hierarchy or installation state, with roles shown or inherited where they should not be (PVS-92963, PVS-30595, PVS-47987, PVS-48997).
- Reported access defects that turned out to be a missing explicit role or workflow group assignment (PVS-88579, PVS-94048, PVS-85130, PVS-97030).
- Consistency between displayed, exported and enforced roles, and screen-level authorisation checks (PVS-49971, PVS-97294, PVS-98590, PVS-99957).
- Session and login handling across SSO, PV Admin integration and timeout configuration (PVS-37808, PVS-93477, PVS-94174).
- User and assignment import validation and limits (PVS-52875, PVS-99761, PVS-44005).
- 7.6 tenant switching and default tenant popups (PVS-104268, PVS-104275, PVS-104329).

#### Data, DB & legacy-data notes
- Credential encryption: DB impact rated High because passwords are decrypted wherever an initial connection needs them (PVS-1229).
- PII at rest: the case details hook processes PII, a data security policy is applied on CASE_DETAILS_CASE, and the encryption key must be passed when setting the context (PVS-47734).
- Study blinding: PKG_PVS_CASE_DRILL gained two columns identifying a case as blinded or unblinded; the IQ was updated to populate blinded data for legacy single case alerts (PVS-59267). Blinding identification, field-level redaction and privacy auto-redaction were implemented on the application side with no DB code change (PVS-57014, PVS-59118, PVS-86158).
- Read-only sharing: share-with mapping tables for Configuration, Executed Configuration, EVDAS/Literature (executed) configuration, Adhoc Alerts, Validated Signal and Product Assignment gained a read-only status column, blank for legacy configurations (PVS-64353).
- System user: its user type changes from LDAP to System; restricting the user previously used for seeding could prevent the application from starting (PVS-81791). Default workflow group and SCIM timezone apply only to new users (PVS-79036).
- 7.6 tenant model: new TENANT table (assigned IDs) and PVUSER_TENANTS junction; an org-level migration creates the "Organization" tenant from DEFAULT_TENANT_ID and all legacy users map to it (PVS-96611). PVUSER gains nullable DEFAULT_TENANT_ID, backfilled to MIN(TENANT_ID) of the user's mappings; users with no mapping stay NULL and get the selection popup at next login (PVS-97241).
- 7.6 users are global records not stamped with a tenant, so row-level security cannot filter them and tenant scoping uses an explicit EXISTS sub-query; a ROLE_TYPE column is added to the Role table (PVS-97117, PVS-97118).
- 7.6 row-level security auto-discovers tenant-scoped tables by the presence of a tenant_id column, gated on IS_MT_ENV; legacy user_field_mapping and case_form rows are backfilled to DEFAULT_TENANT_ID (PVS-97400). Aggregate and Signal Management tables already carry tenant_id from the base multi-tenancy changelog, so no new schema is needed there (PVS-89959, PVS-97402).
- 7.6 API tokens are stored per tenant in PVUSER_TENANTS; TENANT_ID (backfilled to 1) is added to PVS_BS_APP_BATCH_LOT_STATUS, PVS_BS_APP_BATCH_LOT_DATA, PVS_BS_APP_HIST_SRC_DATA and PVS_BS_STG_SRC_TAB; legacy data is backfilled with the org tenant ID (PVS-97549).
- 7.6 Stratification and Subgrouping: nine configuration tables are backed up, dropped and replaced by same-name read-only views over tenant-scoped CMT keys; previously configured values are not migrated, so after upgrade the views return the shipped defaults until someone configures CMT; risk rated High (PVS-97576).
- 7.6 Literature: rows written before the change by unwrapped worker threads and untagged events (literature_history, literature activity) carry DEFAULT_TENANT_ID rather than the acting tenant; no migration is included (PVS-96662).
- 7.6 EVDAS: domain tables already carry tenant_id and legacy rows map to the default Organization tenant (PVS-96608); the EVDAS upload tables had no tenant column and received schema changes across the stage, mart and app schemas (PVS-97968).

---

### 🌐 Localization & Internationalization

**Scope:** character-set support in PVS for non-English text across data entry, display, code lists, imports, exports, notifications, search and sort.
**Coverage:** 1 delivered story · 0 7.6 stories · 0 behaviour-relevant bugs · release v6.1

#### How it works today
Up to 7.2, localization in PVS means character support rather than a translated interface: since 6.1 the application accepts, stores, displays and exports Unicode characters, with Danish characters named explicitly in the requirement. This covers typing into input fields, UI labels, code list values, imported files, exports in PDF, Word, CSV and Excel, email notifications, and searching and sorting on such text. No delivered story up to 7.2 adds a language preference or translated screens. Japanese localization is planned for 8.0 and is covered in the Planned section.

#### Capabilities and business rules

**Unicode and Danish character support**
- Unicode and Danish characters are supported in all input and UI fields, UI labels and all code list values (PVS-38899, v6.1).
- Unicode and Danish characters are supported in all import files and in all export formats, including PDF, Word, CSV and Excel, and in email notifications (PVS-38899, v6.1).
- Searching and sorting work on Unicode and Danish characters (PVS-38899, v6.1).
- The support applies across the whole application, including the ICR, aggregate and EVDAS review and create screens for export, UI fields, searching and sorting (PVS-38899, v6.1).

#### Behaviour changed or clarified by bug fixes
No behaviour-relevant bug fixes are recorded for this module up to the 04-Nov-2026 cut-off.

#### Regression hotspots
None identified; no behaviour-relevant bugs are recorded for this module.

#### Data, DB & legacy-data notes
- Unicode and Danish character support required no DB changes (PVS-38899).

---

### 🗃️ Data Sources & ETL

**Scope:** how case data reaches PVS from PV DataHub (PVD): the company safety database, the public sources FAERS, VAERS, VigiBase, JADER and EVDAS, batch lot data, and the PubMed and Embase literature feeds, including ETL scheduling, cleaning, de-duplication, versioning and deleted-case handling.
**Coverage:** 49 delivered stories (36 Closed, 13 with fixVersion ≤ 7.2 still open in Jira) · 3 7.6 stories · 47 behaviour-relevant bugs · releases v2.0–v7.2

#### How it works today
PVS reads case data from PV DataHub (PVD), which is loaded by one ETL per source: the company safety database (Argus, PVCM and other safety source systems) and the public datasets FAERS, VAERS, VigiBase with WHODrug, and JADER, while EVDAS data arrives as eRMR and case line listing (CLL) files uploaded under Settings > EVDAS Data Upload or fetched by the EVDAS auto-download utility. Since 7.0 the PVS hooks no longer calculate or store case data during the PVD ETL; the ICR grid, case details, aggregate drilldown, PVA files and PVR reports use calculated fields taken directly from PVD. FAERS data is cleaned (drugs, ingredients, patient, dose and general attributes), MedDRA-encoded, versioned per case and, since 7.1.1, de-duplicated into master and child cases before alerts run on it, and VigiBase cases missing from a new dump are marked deleted and excluded from future counts and scores. For EVDAS, alert counts come from the eRMR file and the drilldown comes from the CLL, and EVDAS listedness follows a conservative approach. Batch lot data pushed through the Batch API is processed by a separate Batch ETL that runs in parallel with the PVD ETL, and literature alerts query PubMed or Embase through their APIs.

#### Capabilities and business rules

**ETL scheduling and control**
- Incremental ETL can be scheduled to recur Monthly, Weekly, Daily or Hourly from the user menu, which is visible only to admin/dev users; the schedule can be disabled, but it cannot be changed and Run Now is unavailable while an ETL is running; ETL status is read from v_pvs_etl_case_table_status (PVS-128, v2.0).
- Admin users can trigger the S3 job manually, independently of ETL execution (PVS-90152, v7.0).

**Safety database integration and PVD fields**
- PVS 4.0 is compatible with PVD 4.1.1 for the Argus, EVDAS and FAERS integrations (PVS-4320, v4.0).
- PVCM/PV Admin (PVIP) integrates with PVS: PVCM case data becomes part of the Safety DB for ICR, ad hoc and aggregate alerts, product groups and the PVR and PVA integrations, and data displayed in PVS follows the PVIP mappings; with the same criteria, ICR and aggregate alerts return the same cases (PVS-14212, v5.4.2).
- The mart Case_flags table carries sig_f_num, which is 1 for version 1 and increments only on versions with a significant follow-up, staying constant otherwise (PVS-584, PVS-715, v2.0).
- The PVS product dictionary is configurable so alerts can run on additional fields across qualitative, quantitative, ad hoc and literature alerts; displayed products, families and ingredients follow the product security of the logged-in user's group, and safety lead can be configured on the configured dictionary (PVS-4394, v4.0).
- PVS hooks are eliminated from the PVD ETL: all hook-calculated fields and complex application-layer calculations are moved to PVD, PVS uses the direct PVD fields, and this applies to all safety source systems, with PVCM and Argus both validated (PVS-56920, v7.0).
- Case data for Case Details is no longer stored in the PVS DB Mart; Case Details uses direct PVD fields with no impact on the flexibility feature, and obsolete code is neither used in the ETL nor moved to PVD (PVS-56921, v7.0).
- Locally calculated PVS fields are replaced by direct PVD fields per the 'Calculated Fields-PVS' sheet, with labels derived from CFM (PVS-60126, v7.0).
- For the PVCM data source, Indication-All, Death Cause-All and Autopsy Determined Cause-All show PT terms (not LLT coded terms) in the ICR grid, case details and case series, falling back to the reported term when no PT is available (PVS-60126, v7.0).

**Batch lot data (Batch API and Batch ETL)**
- A periodic (quarterly) DB procedure normalises the batch data loaded into the PVS schema, maps package batch numbers to manufacturing fill batch numbers and fill batch names, and updates the dose fields for all locked/closed case versions; the mapping logic can be adapted to client needs (PVS-13658, v5.4).
- LM tables and PV Reports metadata exist for Fill Batch Name, Fill Batch Number and Package Batch Number under the Dosage Regimen section, so batch queries and templates can drive PVS alerts and business rules (PVS-14107, v5.4).
- Batch ETL no longer depends on the PVD ETL: the two run in parallel, and batch data is kept in a new table instead of PVD C_Drug_Dosage_fu; this applies to both SIAB and non-SIAB (PVS-86847, v7.0).
- The RUN ETL button is enabled once one or more batches of batch data have been received through the application API (PVS-86847, v7.0).
- Batch ETL does not check the last PVD ETL or case sync-up status before executing (PVS-90150, v7.0).
- Batch Number, Fill Batch Number and Fill Batch Name can be used as data mining variables in aggregate alerts, and case details shows them in the Batch Information section (PVS-86847, v7.0).
- When the Batch API email configuration is set, an email with the Batch Lot Data ETL log is sent on Batch ETL completion (PVS-94825, v7.1.1).
- Triggering the API ETL from the Control Panel requires the triggering user to hold a valid API token; without one the ETL does not start and pushed data is retained (PVS-89297).

**FAERS load, versions and execution**
- Quantitative alerts execute on FAERS data the same way as on Argus data; results appear in Quantitative Review with data source 'FAERS' and the same counts as Argus (New Spon, Cum Spon, Fatal etc.) (PVS-782, v4.0).
- The FAERS ETL creates a version for every case from the public FAERS files; period counts use receipt date, so any case version falling in the reporting period counts, while scores use only the latest case version (PVS-6024, v4.5).
- FAERS events are MedDRA-encoded with the version current when the FAERS files were published, un-coded events are then encoded with the prior MedDRA version, and after each quarter all data is upgraded to the latest MedDRA, with demoted PTs relinked to the new hierarchy (PVS-5372, v4.5).
- Central FAERS product groups store the resolved products for their ingredients and are updated only during a Central FAERS data load, so an environment receiving the dump can hold fewer products until refreshed (PVS-82782).
- FAERS product groups are bound to the FAERS environment in which they were created; groups migrated from another environment (e.g. Production to VAL) do not work and must be recreated (PVS-99549, PVS-99927).
- Data-source product group deletion is scoped by user schema as well as ID, so a shared Central FAERS source does not delete another environment's product groups (PVS-91024, v7.0).
- Case series data migration for public data sources loads only the owning client schema's case series, using PVR_QUERY_INFO (PVS-95402, v7.0).

**FAERS case series fields**
- FAERS Country is the occurred country, falling back to the reporter country when occurred country is absent, matching case details (PVS-18582, v6.0).
- FAERS case series omits fields not available in FAERS: Listedness, Case Classification, Combo Flag, Malfunction, Patient Hist Drugs, Patient Med Hist, Protocol#, TTO and Primary Suspect Product; Case Outcome and Positive Rechallenge are mapped from FAERS data (PVS-21856, v6.1.0.1/v6.2.2).
- Therapy Dates (therapy start and end) are populated from FAERS source data stored in the FAERS mart (PVS-30402, v7.0).

**FAERS cleaning**
- FDA FAERS ASCII files are cleaned before exposure in PV DataHub, as automated as possible: products via WHO Drug, events via MedDRA, and other attributes into list maintenance tables (PVS-1533, v4.0).
- Product cleaning stores corrected names in the FAERS mart with a raw-to-clean mapping (DIRTY_DRUG/CLEAN_DRUG, DIRTY_SUBSTANCE/CLEAN_SUBSTANCE) (PVS-1534, v4.0).
- Patient (AGE_GRP, SEX), general (REPT_COD, AGE_COD, WT_COD, OCCP_COD, ROLE_COD, countries, reporter, dechallenge/rechallenge) and dose (CUM_DOSE_UNIT, RECHAL, DECHAL) values are cleaned into PV DataHub, and clean case counts equal FAERS raw case counts (PVS-1537, PVS-1538, PVS-1540, v4.0).
- Backend procedures pupdatedrugmapping and pupdatesubstancemapping remap FAERS drug and ingredient names to user-specified names; old names/IDs are stored, ISUPDATED in MLCLEANDRUGINGREDDATA is set to 1, all referencing cases are updated and alert counts change accordingly (PVS-5681, v4.5).
- Pre-cleaning removes noise terms (dosages, forms, release types, routes, packaging, marketing words, trademarks and descriptors) and normalises punctuation and spacing; the manufacturer is kept for traceability but removed from the cleansed name (PVS-59023, v7.1.1).
- Abbreviations are expanded through a controlled synonym library (e.g. APAP to Acetaminophen) before dictionary matching (PVS-59023, v7.1.1).
- Salts, esters and hydrates are normalised to the base active substance using WHO-DD canonical forms; salt information is kept as metadata but excluded from primary matching (PVS-59023, v7.1.1).
- Brand and generic names are identified against reference dictionaries with brand-generic cross-validation of ownership and synonyms, and product uniqueness is identified by product name and drug role (PVS-59023, v7.1.1).
- Full cleaning must finish within 72 hours and quarterly incremental cleaning within one day, running unattended without obsolete components (PVS-59023, v7.1.1).

**FAERS de-duplication**
- De-duplication runs first on the entire FAERS data, then quarterly, comparing the current quarter with the last 2 years of data; the 2-year run must complete in under 24 hours (PVS-101112, v7.1.1).
- In a duplicate pair the case with the larger set of Suspect/Interacting ingredients is selected as master; by default the case with the smallest (earliest) Case ID is chosen (PVS-101112, v7.1.1).
- A master case never appears as a linked case in another pair, each linked case belongs to exactly one master, and the master's ingredient count is at least the linked case's (PVS-101112, v7.1.1).
- Concomitant ingredients are excluded from ingredient overlap in rules marked (S/I) (PVS-101112, v7.1.1).
- Rule criteria include: MCN match with both sides populated; Regulatory Authority Number (AUTHNUM) exact match with both sides populated; Sex STRICT and Country STRICT (both populated and equal); ingredient overlap of at least 1 common S/I ingredient, or at least 2 common (or at least 50% both ways when there are more than 2 S/I ingredients), with single-S/I-ingredient cases excluded from that rule (PVS-101112, v7.1.1).
- The lot-based rule requires Lot # at least 1 common, Sex STRICT, Age within 2 years, Country STRICT, S/I ingredients at least 2 common (or all-match if fewer than 2), PT at least 3 common (or all-match if fewer than 3) and event date within 2 months, with event date required on both sides (PVS-101112, v7.1.1).
- Only master cases are counted, so PVS FAERS counts can be lower than FDA AEMS where cases are grouped as children of a master (PVS-100370).

**EVDAS data upload**
- eRMR and case line listing (CLL) files can be imported through a UI (for users with rights) and a background service for automatic load, with duplicate-file handling, format and data type checks, success/failure notification and an import log (PVS-2111, PVS-2112, v4.0).
- The new-count date range is extracted from the eRMR using configurable reference text, 'The selected reference period for defining new cases is' (PVS-2111, v4.0).
- EVDAS alert counts are taken from the uploaded eRMR, and an alert reads only the latest uploaded eRMR file: previously executed alerts keep the data of the file loaded at that time, and re-executing after a reload reflects the new file (PVS-2111, PVS-94339).
- CLL uploads follow the EMA format: the WWID is consumed, a substance dropdown appears in the UI when the file type is case listing, and files go to substance-specific server folders defined in external configuration; new substances need their folders created manually (PVS-2112, v4.0).
- eRMR and CLL files are supported in CSV as well as Excel, with the same drilldown functionality; a file uploaded as CSV downloads as CSV, and EVDAS alerts run on CSV-uploaded data (PVS-8474, v4.7).
- eRMR .csv upload requires .csv to be listed in signal.file.accepted.formats (PVS-90206, v6.1.1).
- EVDAS eRMR fields are held in the configurable Substance_Info table driven by a metadata configuration file; the EVDAS alert UI shows one column per active Substance_Info column, and additional undefined columns hold extra eRMR information (PVS-2130, v4.0).
- The EVDAS query metadata list matches the latest eRMR fields, excluding hyperlink-only columns (PVS-2128, v4.0).
- CLL import requires the substance to be in signal.evdas.case.line.listing.default.substance.list; otherwise no substance directories exist and a failed file is re-imported by every scheduled run (PVS-86057).
- Substances with names longer than 255 characters are stored and shown in the EVDAS Data Upload / case line listing list, and folder naming no longer depends on the full substance name (PVS-59164, v6.2/v7.0).
- Removing an EVDAS substance in PV Admin does not delete its backend directories; out-of-the-box substances must be cleaned up manually at the backend (PVS-95110).
- The EVDAS ETL accepts Suspect/Interacting Drug List values longer than 8000 characters from the CLL (PVS-36162, v6.1).
- CLL upload requires EV Gateway Receipt Date in DD-MM-YYYY format and complete Suspect/Interacting Drug List values; a file containing '[truncated, see ICSR form for full text]' fails (PVS-100197, PVS-97858).
- Upload does not check that a CLL's internal substance matches the selected substance name; users must ensure the file matches (PVS-97956).
- On application startup any eRMR/CLL file still marked In Progress is set to Failed (PVS-17224, v6.1).
- The EVDAS auto-download utility picks records whose next run date is on or before now; a failure on one record does not block the others, and each successful download updates its own next run date and history status (PVS-30641, v7.0).
- Monthly auto-download schedules advance by calendar month (1st to last day), and the CLL file name in Settings > EVDAS Data Upload shows that period (PVS-38043, v7.0).
- EVDAS PECs qualify only when the PT exists, with a matching HLT mapping, in the MedDRA version loaded in the EVDAS schema; eRMR PTs from a newer MedDRA version do not qualify until that version is loaded (PVS-93520, PVS-93626).

**VigiBase and WHODrug**
- VigiBase extract files (main, subsidiary and WHODrug Extract WHODDX files referenced by VigiBase drug records) are loaded into PVD per the mapping document (PVS-11408, PVS-11587, v5.5).
- All VigiBase/WHODrug flat files (Main, WHO and Subsidiary) are loaded as UTF-8 CSV, the only supported format from March 2026, with the CTL files updated for CSV loading (PVS-89091, v7.1.1).
- The VigiBase ETL compares each initial or incremental dump with previously available data and marks missing cases deleted; deleted cases are excluded from counts and scores for future executions on any date range, including a previous quarter (PVS-29737, v6.0).
- Already executed alerts keep access to deleted VigiBase cases through case series and drilldown, deleted cases stay in archived alerts but are absent from current alerts, and a deleted case received again in a later dump is processed with an incremented version (PVS-29737, v6.0).
- The VigiBase delta excludes a case whose latest prior version is marked deleted and which is absent from the new quarter, rather than picking up an older non-deleted version (PVS-101136, v7.1.2).
- The VigiBase ETL accepts alphanumeric drug codes (e.g. 00780601AA1) and a WHO Drug record (Drug Record No., Seq1, Seq2) mapped to several substances (PVS-32969, v6.0; PVS-91014, v7.0).
- The MedDRA version referenced in the VigiBase dump must be installed in the environment before the load (IQ step) (PVS-32877, v6.0).

**VAERS**
- VAERS load data types follow the latest VAERS data user guide (e.g. CAGE_MO, VAX_ROUTE, VAX_SITE, SYMPTOMVERSION1-5), LM codelists include VAX_ROUTE SC and V_ADMINBY SCH, and a codelist value with no match is decoded as Unknown (PVS-12975, v5.3).
- VAERS routine (period) alerts include late-processed cases from previous quarters that first appear in the current data load (PVS-17405, v5.6.1).
- The VAERS ETL handles duplicate VAERS_ID rows in the VAERS_DATA file, so all cases in the period reach the alert (PVS-91515, v7.1.1).

**JADER**
- The JADER ETL loads the four monthly PMDA portal files (Demo, Drug, Medical History, Reaction) into a dedicated JADER PVD: the initial load takes all available data and incremental loads take new and follow-up cases (PVS-15198, v6.1).
- JADER mapping types are Default, Direct, Transformation, Codelist and N/A; the source codelist is extracted on the initial ETL and new values are identified as a delta on each incremental ETL (PVS-15198, v6.1).
- Directly mapped JADER fields stay null in the target when the source value is null (PVS-63121, v6.1).
- JADER data is quartered by Japanese fiscal year (Q1 Apr-Jun, Q2 Jul-Sep, Q3 Oct-Dec, Q4 Jan-Mar), and the last-load date reflects the latest quarter present in the flat file (PVS-83165).

**Literature sources (PubMed and Embase)**
- Literature alerts are configured under Alert Configuration > Literature Configuration with product selection from the Product Dictionary, a free-text search string and a Start Date and End Date limiting the date range; all mandatory fields are needed to save, and alerts can be scheduled like other alerts (PVS-3501, v4.0).
- The qualitative data source offers Safety DB (default) or Literature, and Literature appears only when literature integration is enabled (PVS-3501, v4.0).
- Literature review lists the matching articles with a hyperlink to the article on PubMed or Embase, and the advanced filter offers fields from the literature config file, a search text box, AND/OR/NOT operators and add/remove rows (PVS-3501, v4.0).
- Alert Criteria has PubMed/Embase radio buttons and no Event dictionary box (PVS-69140, v7.0; previously PubMed/Embase checkboxes with event selection, PVS-3501).
- The Search String box sits next to the product dictionary at 1.25x width with a 'Copy to Clipboard' icon for both sources, and for Embase a 'Query' dropdown below the product dictionary selects Embase queries created in PVR (PVS-69140, v7.0).
- Embase articles are fetched through the Embase API, searching on field codes; a missing Embase API token is handled with an error on the configuration and view screens, and Embase applies only to new alerts (PVS-69140, v7.0).
- Author names are comma-separated for both PubMed and Embase alerts, and Embase Publication Type matches the Embase source data (PVS-87028, PVS-92461, v7.0).
- An Embase alert on a parameterized query needs the parameter value; without it the API payload is incomplete and the alert fails on the Embase side, which PVS does not handle (PVS-92425, v7.0).

**MedDRA versions, significance and derived fields**
- The Event Dictionary shown in PVS depends on the MedDRA version loaded in the safety source system (e.g. LSMV); newer PTs appear only once that version is loaded there (PVS-99181).
- A partially loaded MedDRA version must be removed with the cleanup script before the load is re-run, because the loader rejects an existing version (PVS-89087).
- Case versions with version disposition Reportable, Reportable-Drug or Reportable-Device are significant for drug, device and other product types; this is handled in PVD with no change to PVS, PVA or PVR case qualification (PVS-87981, v7.0).
- The significant version flag follows the source case-version significance; the PVS hook and ETL adapter no longer mark every version significant (PVS-97523, v6.1.1.1/v7.1).
- Dose Details-All formats each dose as <Dose> <Units>/<Frequency>/<Route of Administration>, with multiple doses separated by a delimiter (PVS-84161, v7.0).
- SUR, All PTs (SUR), IB Listedness and Core datasheet flags are populated consistently with case details, and PVS_HOOK_PARALLEL_ENABLE=1 is for bulk ETL or MedDRA upgrade only, not normal incremental ETL (PVS-22210, v5.6.2; hook-based setups, see PVS-56920 for 7.0).
- Cross-product and custom PVS hooks run through a hook framework registered in PVD-specified ETL tables; out-of-the-box and custom field behaviour is unchanged (PVS-59057).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-3143 · 6.5 · Open: PV DataHub ETL loading VAERS data, including the NonDomesticVAERSDATA file, per the reference mapping files.
- PVS-3144 · 6.5 · Ready For Product Owner's Review: VAERS-to-PVD mapping with an initial load of domestic cases from 1990 and all non-domestic cases, incremental reloads of the current year and all non-domestic cases, and the VAERS processed date stored at each ETL run.
- PVS-3459 · 6.5 · Product Owner Reviewed: FAERS drug cleaning that prioritises the submitting manufacturer's marketed drugs and ingredients, then confirms with WHO Drug.
- PVS-8656 · 6.5 · Open: support for MedDRA up-versioning.
- PVS-9215 · 6.5 · Open: hover popup on the user name showing Last Login, latest safety data/last ETL time, FAERS data date and MedDRA version.
- PVS-9390 · 6.5 · Open: info icon next to File type in EVDAS Data Upload describing CSV file naming <Filename><start date><end date>.csv with DD-MON-YYYY dates.
- PVS-10575 · 6.5 · Open: FAERS ISR number shown alongside the manufacturer case number in case series and case details.
- PVS-12738 · 6.5 · Open: identifying cases per date type (PVD-6426), using initial or significant locked date only from PVD tables.
- PVS-12874 · 6.5 · Open: IME/DME list loaded from Argus SMQs (IMQ/BMQ) into Important Events at setup and kept in sync by incremental ETL and MedDRA upgrades, with editable records.
- PVS-13650 · 6.5 · Open: reconciliation of VAERS data to the Safety DB.
- PVS-15139 · 6.5 · Open: ATC codes populated during FAERS drug cleaning, with FAERS ad hoc data mining on ATC Level 1-5 shown as ATC level - PT combinations.
- PVS-17027 · 7.2 · Development in Progress: new FAERS drug cleaning approach mimicking FDA dashboard counts, updating and auditing existing alert configurations when product or ingredient IDs change, with an old-vs-new comparison table and ATC codes.
- PVS-17148 · 6.5 · Open: Batch API deletion of wrongly submitted batch data.

#### 7.6 — in progress (scope may change)
- FAERS deleted cases: the ETL marks as deleted the cases in the FAERS Deleted folder, considering all deleted-case lists from 2019 Q1 onwards including the 'All Deleted Cases' file in the 2019 Q1 dataset, so they leave the FAERS alert universe and are excluded from all counts and scores for future executions on any date range; already executed alerts keep them and the archived alert version shows their details, and a deleted case received again is processed with the latest version value; a one-time backfill (P_POP_FAERS_DELETED_FULL) builds C_LATEST_VERSION_DELETED from the full FDA deleted-case history [BQA Test In-Progress] (PVS-49956).
- FAERS ETL data cleansing, FAERS-only and applied on every load plus a one-time backfill of existing mart data: patient sex normalised to Male / Female / Unknown (M to Male, F to Female, UNK, NS, T, I, P and Not Specified to Unknown); OCCURED_COUNTRY / PRIM_SRC_COUNTRY resolved to one canonical id and upper-case description; reporter qualification HP resolved to 'Other health-professional' (code 3) with the cases flagged HCP; Initial/Follow-up sourced from I_F_CODE (I to Initial/1, F to Follow-up/2, U, NULL or other to Unknown/3); Case Type (REPT_COD) decoded to Expedited / Periodic / Direct / 5-Day / 30-Day on C_IDENTIFICATION_FU.UD_TEXT_1; driven by PVS_CLEANUP_MAPPING / PVR_CODE_LIST_MASTER seeds [BQA Test In-Progress] (PVS-102261).
- FAERS cleaning installation package: a standardised deployment of de-duplication and drug cleanup with IQ and release documentation so the deployment team can run future cycles independently [Development in Progress] (PVS-101391).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- PV Lit Tool → PVS Tool: Safety-Relevant Literature Data Flow and assessment → Backlog (PVS-102173).
- Drug Cleaning Improvements → Backlog (PVS-102698).
- Clone- Animal Health | VeDDRA Event Dictionary Support for Veterinary → Backlog (PVS-104449).
- CLONE - Animal Health | VeDDRA Event Coding for Animal Health → Backlog (PVS-104708).
- Argus Data Pipeline | PVS Hook code → no longer a PVS Story (PVS-104802).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| **ETL control:** admin users can trigger the S3 job manually, independent of ETL execution | Changed | PVS-90152 | 7.0 |
| **Safety DB / PVD:** SUR, All PTs (SUR), IB Listedness and Core datasheet flags are populated consistently with case details; PVS_HOOK_PARALLEL_ENABLE=1 only for bulk ETL or MedDRA upgrade | Clarified | PVS-22210 | 5.4.1.5; 5.2.4.5; 5.6.2 |
| **Safety DB / PVD:** cross-product and custom PVS hooks execute through a new framework registered in PVD-specified ETL tables; field behaviour unchanged | Changed | PVS-59057 | - |
| **Safety DB / PVD:** Dose Details-All is <Dose> <Units>/<Frequency>/<Route of Administration>, doses separated by a delimiter | Changed | PVS-84161 | 7.0 |
| **Safety DB / PVD:** versions with disposition Reportable, Reportable-Drug or Reportable-Device are significant for all product types; handled in PVD | Clarified | PVS-87981 | 7.0 |
| **Safety DB / PVD:** significant version flag follows source case-version significance (previously every version was forced significant by the ARIS hook) | Changed | PVS-97523 | 6.1.1.1; 7.1 |
| **Safety DB / PVD:** the PVS Event Dictionary reflects the MedDRA version loaded in the safety source system | Clarified | PVS-99181 | - |
| **Safety DB / PVD:** a partially loaded MedDRA version must be removed with the cleanup script before re-loading | Clarified | PVS-89087 | - |
| **Batch ETL:** Control Panel trigger of the API ETL needs a valid API token for the triggering user; pushed data is retained otherwise | Clarified | PVS-89297 | - |
| **Batch ETL:** no check of last PVD ETL / case sync-up status before execution (requirement from PVS-86847 dropped) | Changed | PVS-90150 | 7.0 |
| **Batch ETL:** Batch Lot Data ETL log email is sent on completion when Batch API email configuration is set | Clarified | PVS-94825 | 7.1.1 |
| **FAERS:** Country in case series is occurred country, else reporter country, matching case details | Changed | PVS-18582 | 6.0 |
| **FAERS:** case series omits fields not available in FAERS (Listedness, Case Classification, Combo Flag, Malfunction, Patient Hist Drugs, Patient Med Hist, Protocol#, TTO, Primary Suspect Product); Case Outcome and Positive Rechallenge mapped from FAERS | Changed | PVS-21856 | 6.1.0.1; 6.2.2 |
| **FAERS:** case series Therapy Dates come from FAERS source data stored in the FAERS mart | Changed | PVS-30402 | 7.0 |
| **FAERS:** product groups keep resolved products per ingredient and refresh only on a Central FAERS data load | Clarified | PVS-82782 | - |
| **FAERS:** product group deletion is scoped by user schema and ID, protecting other environments on a shared Central FAERS | Clarified | PVS-91024 | 7.0 |
| **FAERS:** product groups are environment-bound; groups migrated from another FAERS environment are invalid and must be recreated | Clarified | PVS-99549, PVS-99927 | n/a (99); - |
| **FAERS:** Central FAERS de-duplication counts only master cases, so counts can be lower than FDA AEMS | Clarified | PVS-100370 | - |
| **FAERS:** case series migration from the mart loads only the owning client schema's case series (PVR_QUERY_INFO) | Changed | PVS-95402 | 7.0 |
| **EVDAS:** on startup, eRMR/CLL files still In Progress are set to Failed | Changed | PVS-17224 | 6.1 |
| **EVDAS:** auto-download processes each due record independently; one failure does not block the batch, and each success updates its own next run date and history | Clarified | PVS-30641 | 7.0 |
| **EVDAS:** CLL Suspect/Interacting Drug List values over 8000 characters are accepted | Changed | PVS-36162 | 6.1 |
| **EVDAS:** monthly auto-download periods are calendar months, and the CLL file name shows that period | Clarified | PVS-38043 | 7.0 |
| **EVDAS:** substance names over 255 characters are stored and displayed; folder naming does not depend on the full name | Clarified | PVS-59164 | 6.2; 7.0 |
| **EVDAS:** CLL import needs the substance in signal.evdas.case.line.listing.default.substance.list, otherwise the failed file is re-imported each run | Clarified | PVS-86057 | - |
| **EVDAS:** eRMR .csv upload needs .csv in signal.file.accepted.formats | Clarified | PVS-90206 | 6.1.1 |
| **EVDAS:** PECs qualify only for PTs, with matching HLT mapping, present in the MedDRA version loaded in the EVDAS schema | Clarified | PVS-93520, PVS-93626 | - |
| **EVDAS:** an alert reads only the latest uploaded eRMR; executed alerts keep the data of the file loaded at the time | Clarified | PVS-94339 | - |
| **EVDAS:** removing a substance in PV Admin leaves its backend directories; OOB substances need manual cleanup | Clarified | PVS-95110 | - |
| **EVDAS:** CLL upload fails if the Suspect/Interacting Drug List contains '[truncated, see ICSR form for full text]' | Clarified | PVS-97858 | - |
| **EVDAS:** a CLL whose internal substance differs from the selected substance is accepted; the user must ensure they match | Clarified | PVS-97956 | - |
| **EVDAS:** CLL EV Gateway Receipt Date must be DD-MM-YYYY | Clarified | PVS-100197 | n/a (99) |
| **VigiBase:** the referenced MedDRA version must be installed before a VigiBase load (IQ step) | Clarified | PVS-32877 | 6.0 |
| **VigiBase:** alphanumeric drug codes are accepted | Changed | PVS-32969 | 6.0 |
| **VigiBase:** a WHO Drug record (Drug Record No., Seq1, Seq2) can map to several substances | Changed | PVS-91014 | 7.0 |
| **VigiBase:** delta excludes a case whose latest prior version is deleted and which is absent from the new quarter | Clarified | PVS-101136 | 7.1.2 |
| **VAERS:** routine alerts include late-processed cases from previous quarters first appearing in the current load | Changed | PVS-17405 | 5.6.1 |
| **VAERS:** duplicate VAERS_ID rows in VAERS_DATA are handled so all cases in the period are loaded | Clarified | PVS-91515 | 7.1.1 |
| **JADER:** directly mapped fields stay null when the source is null | Clarified | PVS-63121 | 6.1 |
| **JADER:** data is quartered by Japanese fiscal year; last-load date is the latest quarter in the file | Clarified | PVS-83165 | - |
| **Literature:** author names are comma-separated for both PubMed and Embase | Changed | PVS-87028 | 7.0 |
| **Literature:** Embase parameterized-query alerts need the parameter value; the failure without it is Embase-side | Clarified | PVS-92425 | 7.0 |
| **Literature:** Embase Publication Type matches the Embase source data | Clarified | PVS-92461 | 7.0 |
| The S3 data load status check tolerates a stored EMR Serverless JobRunId that has aged out of EMR history (about 90 days) instead of failing with ResourceNotFoundException. | Clarified | PVS-101388 | 7.6 |
| The PVS hook run at the end of the PVD ETL (P_PVS_HOOK_MAIN, P_POP_PVS_COUNTRY_REGION_EEA) works on multi-tenant environments, so case sync-up completes on 7.6 SIAB. | Changed | PVS-104764 | 7.6 |

#### Regression hotspots
- EVDAS file import validation: file format settings, date formats, oversized or truncated values and substance mismatches (PVS-36162, PVS-90206, PVS-97858, PVS-100197).
- EVDAS substance and folder configuration, where missing or long substance entries break upload or cleanup (PVS-59164, PVS-86057, PVS-95110).
- EVDAS auto-download scheduling and upload status tracking (PVS-17224, PVS-30641, PVS-38043).
- MedDRA version mismatches between source data and the dictionary loaded in the environment, producing missing PECs, missing events or failed loads (PVS-93520, PVS-93626, PVS-99181, PVS-32877).
- FAERS product groups across environments and the shared Central FAERS source (PVS-82782, PVS-91024, PVS-99549, PVS-99927).
- FAERS case series fields that differ from Safety DB mapping (PVS-18582, PVS-21856, PVS-30402).
- VigiBase ETL failures when a new dump changes structure or data shape (PVS-32969, PVS-91014, PVS-101136).
- Case version significance and hook-populated flags (PVS-22210, PVS-87981, PVS-97523).
- Batch ETL triggering, status checks and completion email (PVS-89297, PVS-90150, PVS-94825).

#### Data, DB & legacy-data notes
- Removing the PVS hooks changed the ICR and aggregate frameworks, including PKG_EBGM_DATA_MINING and P_PVS_HOOK_MAIN, and PKG_MODULE_CASE_DETAILS and PKG_PVS_CASE_DETAILS_ETL, to read calculated information from Mart tables directly; case details now come from PVD calculated fields and legacy PVS hook table data is not used (PVS-56920, PVS-56921, PVS-60126).
- Legacy batch signal data is migrated to the new table C_DRUG_DOSAGE_FU_BATCH_SIGNAL (PVS-86847).
- The 7.1.1 FAERS cleaning introduces new cleaned product and ingredient records and refreshed product-ingredient linking, so PEC and case counts, and statistical scores, can change for the same product hierarchy (PVS-59023).
- FAERS de-duplication replaces the legacy in-Oracle de-duplication, reading Oracle sources with targeted writes; the changes sit on the AWS/DB side with no application design impact (PVS-101112).
- VigiBase deleted-case handling was a major ETL change that maintains versions for deleted cases (PVS-29737).
- JADER data is loaded into the PVD STAGE schema, transformed per the mapping and stored in the PVD MART of a separate JADER PVD, with no impact on existing data sources (PVS-15198).
- VigiBase CSV loading validates source files against the data loaded through SQL Loader, and has no legacy-data impact (PVS-89091).

---

### 🧮 Scoring & Statistical Algorithms

**Scope:** the statistical engine behind aggregate (quantitative) alerts: disproportionality scores and their confidence bounds, stratification and subgroup scores, the data mining universe, data mining on other variables and ad-hoc runs, per-data-source score support and the Decision Support System (DSS) score.
**Coverage:** 70 delivered stories (36 Closed, 34 with fixVersion ≤ 7.2 still open in Jira) · 2 7.6 stories · 10 behaviour-relevant bugs · releases v3.0–v7.2 (last Closed story v7.0, bug fixes to v7.1.1)

#### How it works today
When an aggregate alert executes, PVS builds the case series for the configured products and computes, for each product-event combination (PEC), the 2×2 counts a, b, c and d and from them PRR, ROR (or interval ROR, iROR, when the backend switch is set), EBGM with EB05/EB95 and Chi-Square, each with 95% confidence bounds. Scores are supported on Safety DB, FAERS, VAERS, VigiBase and JADER; the statistics module runs on Python (migrated from R), and alert execution stops if the stats service for EBGM is unavailable. The data mining universe is the whole database unless it is narrowed by a background query, a Safety DB foreground query or a separate PV Reports scores query named in PV Admin, and the locked-version, duplicate-exclusion and symptom/co-manifestation settings apply to scores as they do to counts. Stratification (Age/Age Group, Gender, Receipt Year) and optional subgroup scores by age group, gender and region, including relative ROR for paediatric and geriatric patients, are enabled per data source and per field. Where the DSS add-on is enabled, Safety DB PECs also get a DSS Score% derived from a probabilistic network of evidence nodes, usable in filters and business rules.

#### Capabilities and business rules

**Disproportionality scores and formulas**
- PRR is calculated on cumulative data by default; PRR can also be calculated with a data restriction by Gender, Age Group or Country, and the aggregate table stores the restriction parameters (PVS-498, v3.0).
- ROR 95% CI: ROR_LCI = round(ROR/exp(1.96*se), 3) and ROR_UCI = round(ROR*exp(1.96*se), 3), with se = sqrt(1/a + 1/b + 1/c + 1/d) (PVS-503, v3.0; changed by PVS-76104 in v7.0; previously se = sqrt(1/a + 1/b + 1/c - 1/d)).
- PRR 95% CI: PRR_LCI = round(PRR/exp(1.96*se), 3) and PRR_UCI = round(PRR*exp(1.96*se), 3), with se = SQRT(1/A + 1/B - 1/(A+C) - 1/(B+D)) on all data sources, Safety and public (PVS-504, v3.0; PVS-100077 in v7.1.1 reverted the PVS-76104 change for PRR).
- Out-of-the-box division-by-zero results: ROR returns LCI 1.99 / UCI 199.9 when a = 0 or (b = 0 and c ≠ 0), and 0 / 0 when b ≠ 0 and c = 0 (PVS-503, v3.0); PRR returns 0 / 0 when a = 0 and 1.99 / 199.9 when b = 0 (PVS-504, v3.0).
- PV Admin (Advanced) configurations 'Point Estimate Value for Division by Zero', 'LCI Value for Division by Zero' and 'UCI Value for Division by Zero' override that logic for PRR, ROR and EBGM (not Chi-Square) when set; out-of-the-box values are unchanged by default; the settings apply to all alert types and data sources and also when the scores query is used (PVS-69665, v7.0).
- Chi-Square is calculated per PEC from a, b, c, d, shown by default on the Quantitative review screen, and available in advanced filter criteria, in Quantitative business rules under Algorithm and in the export, for PV and FAERS data sources (PVS-5062, v4.5).
- A system-level switch (in CSD) selects Chi-Square with or without Yates correction, (|ad-bc| - N/2)^2 * N / ((a+b)(c+d)(a+c)(b+d)), for Safety DB, FAERS and VAERS (PVS-7796, v5.4).
- Chi-Square uses the interval a, b, c, d when iROR is enabled and the standard values otherwise; FAERS always uses the standard values (PVS-5062, v4.5; PVS-7796, v5.4).
- With 'Group by SMQ' checked, PRR/ROR/EBGM are calculated per SMQ: a = cases with at least one event in the SMQ and the product of interest, and b, c, d are computed with the SMQ treated as one entity; this covers stratified scores, LCI/UCI and previous-period scores, and all score columns are offered as primary/optional fields and in advanced filters, for PV and FAERS (PVS-890, v4.5).
- The ROR shown on the Quantitative Review screen matches the back-end calculation (PVS-1357, v3.0).
- The statistics module was migrated from R to a Python/Django framework with no R code remaining; its scores equal those of the earlier R module (PVS-8823, v5.0).
- Alert execution stops if the stats services responsible for EBGM calculation are not available (PVS-8176, v5.4).

**Interval ROR (iROR)**
- A backend switch calculates ROR either on the interval period (iROR) or cumulatively; only one of the two is produced, and both display under the same ROR field label on Quantitative Alert Details (PVS-5060, v4.5).
- iROR is an interval ROR in which all four 2×2 cells are the drug of interest split by period (current period against the prior cumulative period excluding the current one), counted as distinct cases, with Product Type defaulting to Drug-S; iROR LCI/UCI and iROR stratified scores use the interval values (PVS-5060, v4.5).
- The cumulative ROR calculation is unchanged when iROR is not configured (PVS-5060, v4.5).
- When iROR is enabled, subgroup scores are not calculated (PVS-31618, v6.1); iROR is not applicable to VigiBase (PVS-11520, v5.5) and is not supported for caching (PVS-89924, v7.0).

**Scores by data source**
- FAERS: scores are calculated for all configured statistical algorithms, as for Argus (PVS-784, v4.0).
- FAERS drug classes: data mining on a class of Drugs, Substances, ATC codes or a mixture uses the class cases as the universe for all counts and scores; classification is disabled by default when no class configuration exists for the product; a dropdown selects the class when a product belongs to several; a full ATC code needs an exact WHO ATC match and a partial code with asterisk does a like search (PVS-2050, v4.0).
- VAERS: PRR, ROR, EBGM, PRR05/95, ROR05/95, EB05/95 and Chi-Square are calculated for VAERS alone or in integrated review, with stratification enabled by default on Age, Gender and Receipt Year; DIED = 'Y' defines fatal (PVS-3147, v5.3).
- VAERS counts: New/Cum Count, Fatal, Ser, Geria and Paed are available; +ve Rechallenge/Dechallenge, Listed and Pregnancy are not; resolution defaults to Product of Interest and PT (or POI and SMQ/event group); only case receipt date and latest version are considered and the background query is not applicable (PVS-3147, v5.3).
- VigiBase: PRR, ROR, EBGM, PRR/ROR LCI/UCI, EB05/EB95 and Chi-Square (with or without Yates) are calculated, with stratification per configuration and the last 3 periods as optional fields; iROR and subgrouping are not applicable (PVS-11520, v5.5).
- VigiBase counts: New/Cum Count, Fatal (case level by default via Seriousness = Death, or event outcome Fatal), Ser, Geria and Paed; listedness follows the product/ingredient mapping; duplicates are excluded, with a configuration to include them (PVS-11520, v5.5).
- JADER: PRR, ROR, EBGM, PRR/ROR LCI/UCI, EB05/EB95 and Chi-Square are calculated, available only when JADER is enabled in system-level configuration; score calculation can be switched on or off and score column labels are configurable (PVS-15114, v6.1).
- JADER stratification for PRR, ROR, EBGM and Chi-Square is enabled by default on Age, Gender and Receipt Year, with age strata 00-09 (including foetus, neonate, infant, child), 10-19 (adolescent), 20-29 up to 100+ and UNK, adult treated as 30-39 and elderly as 60-69; stratification parameters are shown on the alert criteria and export criteria pages (PVS-15114, v6.1).
- JADER score fields are available in business rules under Algorithm with all standard operators and % increase, and rules update automatically when field labels change (PVS-15114, v6.1).

**Data mining universe and case selection**
- Score calculation honours the 'Include Locked Versions Only' checkbox, so unlocked versions are included when it is unchecked, matching count behaviour (PVS-3382, v4.0; previously scores always used locked versions only).
- Duplicates identified by de-duplication are excluded from EBGM, PRR and ROR, including stratified scores, and the duplicate flag is also available on the internal safety database (PVS-3408, v4.1).
- Events marked Symptom (Argus) or Co-Manifestation (ARISg) are excluded by default from interval and cumulative counts and from PRR, ROR, iROR, Chi-Square, EBGM, stratified and confidence-interval scores, and are not shown as PECs; a backend configuration includes them; this applies to all product hierarchies and On-Demand, and Spotfire gets a Symptoms/Co-manifestation Yes/No filter (PVS-7535, v4.6).
- For Safety DB quantitative alerts the 'Choose a query' selection defines the data mining background universe instead of the whole database; a PVR template query selected in the report section applies on top of the alert case series, not the universe, and Spotfire reports use the alert case series (PVS-8930, v4.7).
- 'Add Foreground Query' under alert criteria (unchecked by default, parameterized and regular queries) restricts the mined cases for the selected products and changes the a, b, c, d used for PRR/ROR/EBGM, while the background stays the universe or background query (PVS-12527, v5.6).
- In the product dictionary, 'Consider selected filters as the foreground for data mining run' appears when search filters are configured, unchecked by default; with both it and a foreground query configured the two are combined with AND (PVS-12527, v5.6).
- The foreground query applies only to Safety DB (for integrated alerts only the Safety DB part); for other data sources and for data mining variables 'Add Foreground Query' is unchecked and disabled (PVS-12527, v5.6).
- PV Admin 'Disproportionality Scores Query Name' (blank by default, which keeps existing behaviour) names a PV Reports query, which may include study cases, used only for aggregate score calculation; counts are unaffected (PVS-58036, v7.0).
- If the scores query name is set but the query does not exist in PV Reports, the alert fails with an error; at execution all system and alert-level configurations apply except the background query, and the base case series comes from alert inclusion/exclusion criteria, foreground query, product type and the symptom/co-manifestation flag (PVS-58036, v7.0).
- Background and foreground queries honour ingredients configured with multi-ingredient checked or unchecked; for data mining variables with an ingredient as POI, 'Consider selected product as data mining background' checked restricts the background per the multi-ingredient flag, and unchecked computes counts and scores for the selected variable (PVS-46930, v6.1).
- 'Event Receipt Date' date range type (Safety DB only; FAERS/EVDAS unchanged) makes new counts (New Count, Serious, Non-Serious, Paed, Geria, Interacting, Study, Spon, Fatal) follow the event receipt date (PVS-11219, v5.2).
- 'Exclude Follow-Up' under Options is checked by default for Safety DB and FAERS and is unchecked and disabled when Event Receipt Date is selected; with it, only cases whose initial receipt date is in the period count as new, while drilldown still shows the latest/as-of version (PVS-11219, v5.2).
- The AWS data mining framework supports Case Locked Date, As Of Version and Case Creation Date for hierarchy alerts, standard execution, ad hoc alerts and ad hoc data mining runs, with dynamic drilldown on or off (PVS-78387, v7.0).
- When 'Data Mining Based on Product Level' is selected, 'Exclude Follow-Up' is unchecked and disabled; 'Exclude Follow-Up' is not available on the ADMC screen (PVS-78387, v7.0).

**Stratification**
- Aggregate PEC counts support stratification by Age Group, Gender and Country for RR/EBGM calculation (PVS-516, v3.0).
- EBGM, EB05 and EB95 are stratified by default on Age/Age Group, Gender and Receipt Year and their combinations for Safety DB and FAERS; parameters and combinations are configurable from the backend, separately for FAERS and Safety DB (PVS-7471, v4.6.1).
- Default FAERS age ranges run 00_01 to 86_above plus UNK and can be changed before rerunning the FAERS ETL; Safety DB uses the system age groups (PVS-7471, v4.6.1).
- Stratification for PRR, ROR and Chi-Square by Age, Gender and Receipt Year covers Safety DB and FAERS as well as VAERS, sharing the ranges used for EBGM (PVS-3147, v5.3).

**Subgroup and relative scores**
- EBGM/EB05/EB95 subgroup scores by Gender and Age Group are disabled by default and configured separately per data source (Safety DB, FAERS); they appear as extra grid columns labelled by the configured values, e.g. EBGM(Male), EBGM(Female), EBGM (Unknown), with EB05 subgroup fields as primary fields and EBGM/EB95 subgroup fields as optional (PVS-8508, v4.7).
- Subgroup ROR LCI is calculated by Age Group, Gender and Region (Europe, N America, Japan, Asia, Rest; Japan is not part of Asia), and ROR/ROR UCI, PRR with LCI/UCI, EBGM/EB05/EB95 and Chi-Square (with or without Yates) are calculated for every subgroup field (PVS-31618, v6.1).
- Each subgroup field has its own enable flag, default false; enabled fields are optional columns in Standard, Ad-hoc and SMQ/Event Group aggregate alerts, are not calculated for DMV alerts, and have previous-period fields for the last 3 periods (PVS-31618, v6.1).
- Only subgroups enabled in PV Admin for the data source are calculated and shown in alert criteria (PVS-82897, v6.2.2).
- All score column labels, existing and new, are configurable, and new score fields can be used in business rules, advanced filters, views and comment templates (PVS-31618, v6.1).
- Age-group subgroup scores use the standard or custom configuration (VW_LAG_AGE_GROUP or PVS_AGE_GROUP_CONFIG) and gender uses FLAG_CSTM_GENDER or Male/Female/Unknown (PVS-31618, v6.1); the out-of-the-box EBGM age-group setting (APP_CONFIG key EBGM_SUBGROUP_AGE_GROUP) points to PVS_AGE_GROUP_CONFIG (PVS-87160, v6.1.1).
- Relative ROR fields ROR LCI-R(Paed) and ROR LCI-R(Geria) give the lower bound of the 95% CI of the ratio between the subgroup ROR and the ROR for the rest of the population; LCI/UCI of all relative ROR scores follow the EMA formula and are available in business rules with all operators (PVS-31618, v6.1; PVS-69665, v7.0).

**Data mining on other variables, hierarchies and ad-hoc runs**
- Ad-hoc Safety DB aggregate alerts can data-mine on Batch, Indication, Country, Case Outcome, Years, Age Groups, Region, Product Formulation and Patient Medical History; ad-hoc FAERS alerts on Country, Age group, Batch, Indication, Outcome and Years; counts and scores are calculated as for regular alerts (PVS-13660, v5.4).
- The Data Mining Variable dropdown shows the values configured for the selected data source, and data mining on other variables works with SMQ/Event group combinations and all date range types (PVS-13660, v5.4).
- A backend configuration maps each data mining variable to a DB table/column (e.g. Batch Signal Detection to Fill Batch Number or Package Batch Number) and supports custom mapping logic such as Region derived from country; users can update or delete mappings (PVS-13660, v5.4).
- One data mining execution runs per Master Configuration and its counts and scores are reused across products for Safety, FAERS and integrated alerts; an alert can be accessed from another alert executed with the same Master Configuration (PVS-8176, v5.4).
- The import configuration file has a non-mandatory, case-insensitive 'Master Configuration' column for aggregate alerts; rows sharing a name must have the same configuration template, date range attributes and scheduler with different products of the same hierarchy; a 'Master Config Template' tab lists Master Configuration, Configuration Template, Products hierarchy and Date Range (PVS-8176, v5.4).
- Ad-hoc Data Mining Runs execute per Adhoc Data Mining Configuration and saved schedule, on locked case versions only, without workflow group security, mining the selected products across all chosen event hierarchies with counts, scores and subgrouping scores consistent with aggregate alerts, including stratification (PVS-72932, v7.0).
- In Ad-hoc Data Mining Runs, listedness comes from the active Core/Primary datasheet for product-PT combinations only, other event hierarchies show '-', and a PV Admin advanced configuration holds the email notification list (PVS-72932, v7.0).

**Sieve analysis and Trend Type**
- Frequency Priority (sieve analysis) is calculated from new count and cum count for Safety DB and FAERS; the background query applies to sieve analysis by default and a backend configuration allows a separate sieve query (PVS-11059, v5.2).
- Sieve analysis excludes symptom/co-manifestation events when they are excluded from data mining and includes them otherwise (PVS-11059, v5.2).
- 'Trend Type' derives from frequency priority and is available under Algorithm in product and global business rules (Safety DB, FAERS) with text operators from Is Empty to Not Equal To (PVS-11059, v5.2).
- +Ve Rechallenge and +Ve Dechallenge are calculated on new counts (PVS-11059, v5.2).

**Decision Support System (DSS)**
- DSS nodes take inputs from data mining runs: Product, SOC, PT, PRR with CIs, EBGM/EB05/EB95, CHILDREN and ELDERLY special-population counts and positive De-challenge (period or cumulative, configurable), with detail popups showing the values and counts (PVS-800, v5.4).
- A PRR node is flagged Yes when the PRR, PRR05 or PRR95 threshold is met or exceeded, and an EBGM node when the EBGM, EB05 or EB95 threshold is; thresholds are set from the backend, with defaults PRR = 2 and EB05 = 2 under SDR criteria; the ELDERLY and CHILDREN thresholds are case counts configurable from the backend (PVS-800, v5.4).
- DSS IME/DME evidence uses only the important events configured for the product being executed (PVS-49990, v6.1).
- Node weightage is a configurable conditional probability table in a backend network file, not a hard-coded per-node table, so a node such as SDR or +Rechallenge can carry more weight than demographics; the only documented default is (0.5, 0.5) for DME/IME (PVS-8671, PVS-800, PVS-8402, PVS-8403, v5.4; PVS-3051 still open).
- 'DSS Score%' per PEC is calculated for the Safety database only (not FAERS) and the column appears only when the DSS add-on is enabled, with advanced filter, sorting, saved views and export; DSS Score is available under Algorithm in aggregate business rules (PVS-8402, v5.4).
- Clicking the score opens the DSS network structure with the product-event preselected; the DSS screen has a left filter panel with a date range dropdown of alert execution periods and a confirmation checkbox with an assessment comments popup (PVS-8402, PVS-8403, v5.4).
- The DSS screen has two tabs: 'Network Structure' (default; the model with relationships, DSS Score and current event table) and 'DSS Result Table' (Product, Event, Period, DSS Score %, all variables) (PVS-8403, v5.4).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-737 · 6.5 · Development in Progress · DSS variable Strength (Yes when PRR, EBGM, IC or ROR exceeds its threshold).
- PVS-799 · 6.5 · Open · Tables and data creation for causality assessment (FAERS DB).
- PVS-801 · 6.5 · Development in Progress · DSS variable Consistency (cases from several case types and countries).
- PVS-802 · 6.5 · Development in Progress · DSS variable Specificity (Listedness, DME, IME).
- PVS-803 · 6.5 · Development in Progress · DSS variable Temporality (drug and event onset overlap).
- PVS-804 · 6.5 · Development in Progress · DSS variable Biological Gradient (positive Rechallenge/Dechallenge).
- PVS-805 · 6.5 · Development in Progress · DSS variable Plausibility (not implemented, needs expert input).
- PVS-806 · 6.5 · Development in Progress · DSS variable Coherence/Alternative explanations.
- PVS-807 · 6.5 · Development in Progress · DSS variable Experiment.
- PVS-808 · 6.5 · Development in Progress · DSS variable Analogy (class effect).
- PVS-927 · 6.5 · Code Rejected · Design and integration of decision support with PV Signal.
- PVS-3051 · 6.5 · Open · Configurable thresholds per DSS variable.
- PVS-4471 · 6.5 · Ready For Product Owner's Review · Drug-Drug Interaction (DDI) algorithm.
- PVS-6738 · 6.5 · Open · Stratification on Age group, Country and Gender together.
- PVS-7399 · 6.5 · Ready for Design Development · 'Data Mining on MedDRA Hierarchy' (SOC/HLGT/HLT/PT) with caching.
- PVS-7991 · 6.5 · Ready for Code Review · Quantitative screen checkboxes moved to the PVR framework (engineering).
- PVS-8293 · 6.5 · Open · DDI score columns Omega025F (Noren) and Omega025B (Gosho).
- PVS-8398 · 6.5 · Ready for Code Review · Stratified PRR/ROR using the EBGM stratification configuration, off by default.
- PVS-8834 · 6.5 · Open · Quantitative output without statistical scores for configured products.
- PVS-9009 · 6.5 · Product Owner Reviewed · Subgroup PRR/ROR by Gender and Age for Safety, FAERS, VAERS and VigiBase.
- PVS-9057 · 6.5 · Development in Progress · MGPS support including 3D drug-drug interaction scores (INTSS).
- PVS-9251 · 6.5 · Ready For Product Owner's Review · Backend switch to compute EBGM with MGPS instead of GPS.
- PVS-9491 · 6.5 · Ready For Product Owner's Review · Product group as a FAERS drug classification type.
- PVS-10428 · 6.5 · Open · Customer-defined algorithms and configurable counts in alerts and business rules.
- PVS-12793 · 6.5 · Open · Calculate both iROR and ROR in the same alert.
- PVS-12869 · 6.5 · Open · Logistic regression algorithm.
- PVS-13066 · 6.5 · Open · Intra-product PRR (iPRR) by lot number and country of incidence.
- PVS-15002 · 6.5 · Open · VAERS EBGM subgrouping plus KS distance, KS P-Value and TTO Signal fields.
- PVS-15334 · 6.5 · Open · DSS enhancements (DME/IME flags, Severity Increase).
- PVS-15542 · 6.5 · Open · IRIS increased-frequency calculation.
- PVS-15890 · 6.5 · Open · Data mining variables enhancements from client feedback.
- PVS-16043 · 6.5 · Open · 'Stratification Configuration' UI section and per-alert stratification selection.
- PVS-16365 · 6.5 · Open · Data mining on other variables for VigiBase.
- PVS-50865 · 7.2 · Open · Multi-ingredient support for Product Group/Batch API, product assignments, limit to case series and Spotfire.

#### 7.6 — in progress (scope may change)
- Information Component (IC), a BCPNN log2 observed-to-expected score with Bayesian shrinkage, as an out-of-the-box disproportionality score for the Animal Health setup alongside EBGM, PRR and ROR, for scheduled, Adhoc and DMV aggregate alerts; enabled by a PV Admin flag like EBGM and governed at tenant/org level; enabled by default for a Safety data source in the Animal Health setup, disabled by default for human-health Safety, FAERS and other external data sources until enabled in PV Admin [Demo Complete] (PVS-96616).
- IC honours background query, scores query, inclusion/exclusion checkboxes and all stratification parameters including the domain's, with an option to enable or disable stratification for IC; with the flag disabled no IC field appears in alert output, column selector, filters, business rules or export [Demo Complete] (PVS-96616).
- Out-of-the-box Animal Health configuration with subgrouping and stratification parameters: Animal Health age configuration 0–1, 1–5, 6–10 and greater than 10; stratification default Gender and Receipt Year but disabled on a fresh Animal Health installation; subgroup counts and scores follow the configured Age Groups, and Age Group changes apply to later executions; Human Health setups unchanged [Ready for BQA Testing] (PVS-99481).

**Descoped from 7.6 (moved to Backlog after 3-Sep-2026)**
- PVS-101592 · Support Information Component (IC) Scores for Aggregate Alerts (Out of Scope) · now Backlog. IC scores for aggregate alerts in general are not part of 7.6, correcting v2; only the Animal Health out-of-the-box IC story PVS-96616 remains tagged 7.6.

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- AWS Data Mining Framework Support for Event Receipt Date, Product Group and iROR → Backlog (PVS-94051).
- RGPS Calculation → Backlog (PVS-99769).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| Standard error for LCI/UCI uses sqrt(1/a + 1/b + 1/c + 1/d) for all scores other than PRR (previously sqrt(1/a + 1/b + 1/c - 1/d) per PVS-503). | Changed | PVS-76104 | 7.0 |
| PRR LCI/UCI standard error uses SQRT(1/A + 1/B - 1/(A+C) - 1/(B+D)) on all data sources, Safety and public; the PVS-76104 change is reverted for PRR. | Changed | PVS-100077 | 7.1.1 |
| iROR is not supported for caching: iROR calculation queries are excluded from cache log generation, so caching succeeds when the iROR flag is enabled. | Changed | PVS-89924 | 7.0 |
| Only subgroups enabled in PV Admin for the data source (e.g. Age, Gender, Country, Region) are calculated and shown in alert criteria; disabled subgroups are skipped. | Clarified | PVS-82897 | 6.2.2 |
| EBGM age-group subgroup scores are computed from PVS_AGE_GROUP_CONFIG metadata (APP_CONFIG key EBGM_SUBGROUP_AGE_GROUP), and the out-of-the-box configuration points there so EBGM/EB05/EB95 age-group scores populate. | Clarified | PVS-87160 | 6.1.1; 6.1.0.3 |
| Age-group scores use PVS_AGE_GROUP_CONFIG (via ETL_ADAPTER AGE_GROUP_ID) while Paed/Ger counts use APP_CONFIG REPORT_PEDIA_FLG/REPORT_GERIA_FLG; both must use the same age logic (onset years plus age group description) or scores and counts diverge. | Clarified | PVS-96549 | 7.0.1.1 |
| DSS IME/DME evidence considers only important events configured for the product being executed, not those configured for other products. | Changed | PVS-49990 | 6.1 |
| ADMC: 'Data Mining Based on Product Level' is not gated by the Data Mining Runs (Advanced) role; the initial role restriction was removed after a requirement change. | Changed | PVS-78715, PVS-79532 | 7.0 (PVS-78715); no fix version on PVS-79532 |
| ADMC: the data mining Product Dictionary shows 'You can only select one type in the product selection browser' when mixed product types are selected. | Clarified | PVS-78882 | 7.0 |

#### Regression hotspots
- Confidence-interval standard error formulas, changed for all scores in 7.0 and then reverted for PRR in 7.1.1 (PVS-76104, PVS-100077).
- Age-group logic behind subgroup scores and Paed/Ger counts, where configuration keys and age tables drift apart (PVS-87160, PVS-96549, PVS-82897).
- Score inputs wider than configured: all subgroups calculated regardless of PV Admin enablement, and IME/DME events of other products fed into DSS (PVS-82897, PVS-49990).
- ADMC and AWS data mining execution: 'Data Mining Based on Product Level' access, product dictionary validation and iROR on the caching path (PVS-78715, PVS-79532, PVS-78882, PVS-89924).

#### Data, DB & legacy-data notes
- Package PKG_PRR_PVS was updated for subgrouping on PRR, ROR and Chi-Square, with a new configuration table built around the existing stratification feature (PVS-31618).
- With the scores query configured, PKG_PVS_ALERT_EXECUTION creates a CSQ case series for scores, and PKG_EBGM_DATA_MINING and PKG_PRR_PVS_BODY use it to create the universe; applies only to alerts executed after 7.0 (PVS-58036).
- Relative ROR subgrouping formulae changed while the A/B/C/D counts did not; division-by-zero defaults are fetched from PV Admin via CMT for all data sources; applies only to alerts executed after 7.0 (PVS-69665).
- Both scores stories record the risk that incorrect scores may flag drug-event combinations incorrectly, a patient safety concern (PVS-58036, PVS-69665).
- The foreground option is stored via the PVS search attributes table, and PVR queries are applied at product level for aggregate alerts (PVS-12527).
- DB code considers the multi-ingredient checkbox wherever product dictionary data is selected (col_5 = 1) (PVS-46930).
- For AWS execution, PKG_PVS_ALERT_EXECUTION logs SQL and converts UPDATEs to CREATE TABLE in PVS_LOGGING, and PKG_CACHE_ALERT_DATA.F_GET_FILTER_KEY_VALUES_SQL returns the Product Dictionary; applies to new executions only, with the same performance benchmarks as Case Receipt Date (PVS-78387).
- Ad-hoc Data Mining Runs are a new framework with no legacy impact; the aggregate execution, drilldown and common public data source code were changed for cloud execution (PVS-72932).

---

### 📄 Export & Reporting

**Scope:** exports from PVS review, listing and configuration screens in Excel, Word and PDF with their criteria sheets and export framework, Case Form and Case Details exports, signal reports (Signal Summary, Signal Tracker, PBRER, Memo), report generation through PV Reports, and Data Analysis files (Spotfire) generated from alerts.
**Coverage:** 51 delivered stories (30 Closed, 21 with fixVersion ≤ 7.2 still open in Jira) · 0 7.6 stories · 72 behaviour-relevant bugs · releases 3.1–7.2 (patches 7.0.1, 7.1.1; bug fixes to 7.5)

#### How it works today
Users export from alert review, activity, listing and configuration screens through the Export To menu in Excel, Word or PDF, and every export starts with a criteria sheet naming the exporting user, the export date in the user's time zone and the alert criteria and filters in force. Excel output is plain tabular data with true date and number types so it can be sorted and filtered, and aggregate alert exports carry every PEC record with no row cap. Since 7.0 exports run on a rewritten framework with size-based time benchmarks, and since 7.1.1 an export whose alert output exceeds a configurable row threshold (default 5000) runs asynchronously and downloads automatically when ready. From ICR and aggregate case series, users generate a Case Form (full case details of all or selected cases) in PDF, Word or multi-tab Excel in portrait or landscape, or run PV Reports templates on the same case versions through the Reports option. Signal-level output comes from the Signal Tracker Export on the signal summary listing and from the Reporting module (Signal Summary Report, PBRER Signal Summary, Memo report). Where Spotfire is integrated, alert configuration can generate a Data Analysis file for the Interval and/or Cumulative period on each execution, and users open or generate these files from the alert details screen.

#### Capabilities and business rules

**Export formats and screen coverage**
- Alert, signal and topic list screens can be exported to Word, PDF or Excel (PVS-1921, v3.1).
- All PVS reports, including signal summary and signal actions, are generated in landscape with headers styled like the signal summary report (PVS-1591, v3.1).
- Ad-hoc alerts: an export icon on the Ad-hoc Alerts screen and in the Activity Log and Action Items sections of the ad-hoc alert detail screen produces Excel, PDF or Word output; the alert criteria sheet shows alert name, product name, event name and topic name (PVS-1928, v4.0).
- The ad-hoc alert details export includes Aggregate Report Start/End date, Last Decision Date, HA Signal Status, Comments on HA Signal Status, HA Date Closed and Action Taken as name/value pairs (PVS-2622, v4.0).
- Qualitative, Quantitative, EVDAS, Adhoc and Literature alert detail exports carry a 'Comments' field in Excel, PDF and Word (PVS-5044, v4.5). Aggregate alert exports include the Comments column by default (changed by PVS-95578 in v7.1.1; previously PVS-36188, v7.0, exported Comment only when the column was in the view).
- ICR alert details exports populate the Justification column with the disposition justification as displayed in the application, as aggregate exports do (PVS-101477, v7.1.2).
- Aggregate alert exports include all PEC records with no fixed row cap (changed by PVS-95176 in v7.1.1; previously capped at 10,000 rows for Details and 5,000 for Dashboard since 6.2).
- The audit log export has no 50k-row limit; the full audit log can be exported (PVS-36188, v7.0).
- The Product Assignments export honours the grid search filter and exports only the rows displayed, as Signal Summary does (PVS-32829, v6.0).
- The PEC comment export includes reference information such as product and event name, plus a criteria sheet (PVS-60893, v6.2).
- Multi-value Signal Source is comma-separated in the activities export and in audit log export entries (PVS-46920, v6.1).
- The Literature review Activities tab export uses its default ordering and does not carry the on-screen sort (PVS-89393, v7.0).
- 'Cumulative Export' is not offered in the Export To menu of the aggregate alert Case Series page (PVS-94657, v7.0).
- In ADMC, Export To shows a loader as soon as a file format is clicked, as on the aggregate screen (PVS-86855, v7.0).
- EVDAS alert export takes its date range from the EV-DAS configuration whose name matches the executed configuration; migrated records with a mismatched name cannot be exported until the name is corrected (PVS-99942, reported 7.0.1.1).

**Quantitative and EVDAS Excel layout**
- Excel export of Quantitative and EVDAS alerts is unstacked: every count and score visible in the grid gets its own column, including previous-period columns when visible, for FAERS and PV data and for SMQs; alert criteria go on a separate sheet, the flags column is excluded, on-demand and archived alerts are covered, and other formats are unchanged (PVS-3956, v4.8).

**Excel output formatting**
- Excel exports start at the first row and column, have no blank rows and do not repeat headers per page, so they can be sorted and filtered (PVS-3390, v4.0).
- In Excel exports the company logo appears only on the criteria page (PVS-6124, v6.1); Reporting module Excel reports carry no RxLogix logo and allow filters (PVS-9492, v5.0).
- Date-type fields are exported as Excel dates and Number-type fields as numbers instead of text, for aggregate, signal management, ICR/case series, EVDAS, adhoc, product assignment and literature exports (PVS-80608, v7.0).
- The first 3 header lines are removed from the Details sheet of all Excel exports, and Case narrative and Comment fields in ICR/Case Series exports are limited to a maximum of 3 cell values (PVS-80608, v7.0).
- The Signal Tracker export handles Additional Information/Comments longer than Excel's 32,767-character cell limit without silent truncation (PVS-55962, v6.1).

**Criteria sheet**
- A criteria sheet is attached to exports from the alert details screen and activity logs, showing alert configuration criteria, quick disposition filters, View, advanced filter and screen filters with column names as in PVS (PVS-4319, v5.1).
- It is present for Individual Case Review, Aggregate Review (standalone and integrated Argus/FAERS/EVDAS), EVDAS Review and Adhoc Review exports and their activity logs, the Signal Management activity log and the Detection Summary report; the aggregate Case Series Drilldown export adds SOC and PT name (PVS-4319, v5.1).
- Every export's criteria page shows 'Report Generated By' (the exporting user) before 'Exported Date' (date and time in the user's time zone), and 'Filters' listing the applied filters or 'N/A', in Excel, Word and PDF, for alert details, detection summary, cumulative ICR export, activities, history, comments, signal reports, audit log, import config, product assignment, signal meeting/activities, case detail and case form exports (PVS-6124, v6.1).
- 'Filters' is omitted from the criteria sheet of signal reports (individual and Reporting module), Import Configuration, Product Assignment, Signal Activities and Case Detail exports (changed by PVS-53068 in v6.2; previously shown on all exports per PVS-6124).
- The criteria sheet shows the export's record count above Execution Date: Case Count (ICR), PEC Count (Aggregate/EVDAS), Article Count (Literature), Row Count (DMV), for Alert Details and Detection Summary exports in PDF, Excel and Word (PVS-39930, v6.1).
- Aggregate alert criteria pages show 'Alert Level New Case Count', 'Alert Level Cumulative Case Count', 'Alert Level New Study Case Count' and 'Alert Level Cumulative Study Case Count' after 'Column Level Filter', computed from the New/Cum Count and New/Cum Study case series (excluding study cases where applicable), applying the alert query when one is used, across all selected product hierarchies (PVS-39930, PVS-55166, v6.1).
- 'Multi-Substance: Yes/No' appears in Alert Criteria Alert Information and in the criteria sheet, Detection Summary, case series criteria, Cumulative and Activities exports for Aggregate and ICR (PVS-54039, v6.1).
- The ICR export criteria sheet includes the 'Limit to Case Series' selection (PVS-54206, v6.1); the Aggregate export criteria sheet does not show 'Limit to Suspect Product' (PVS-56095, v6.1).
- Case series and case-series Activities criteria sheets omit alert properties that do not apply to the data source, e.g. JADER (PVS-58019, v6.1).
- Literature alert exports include the criteria sheet in the Activities export in all formats (PVS-51475, v6.1) and list applied column-level filters (PVS-60216, v6.2).
- The Aggregate Alert Product Type Configuration export includes the criteria sheet (PVS-47713, PVS-36040, v6.1).
- The Import Configuration criteria sheet carries the note 'The Criteria Sheet should be removed if the Excel is being used for importing purposes.' (PVS-55065, v6.1).

**Branding and confidentiality**
- A confidential logo is added to all export outputs (alert details, case details, detection summary, signal management exports, activities, adhoc alerts, audit logs) in all formats (PVS-52859, v6.1); logos on criteria sheets render at their actual size, independent of cell dimensions (PVS-55065, v6.1).

**Export framework, performance and asynchronous export**
- Benchmarks: Small (1-10k records, under 10MB) within 10s; Medium (10k-100k, 10-100MB) within 30s; Large (100k-1M, 100-150MB) within 60s; Very Large (over 150MB) 1-3 minutes (PVS-36188, v7.0).
- The export framework was rewritten to cut export time for all modules and formats (PDF, Excel, Word, PPT), with P1 modules Aggregate, Archived and Adhoc aggregate exports, ICR/case series export with or without narrative, adhoc ICR, Case Form, Case Details, Cumulative export and Adhoc Observation export (PVS-36188, v7.0), and optimised again across all areas (PVS-94961, v7.1.1).
- An export runs asynchronously when the alert output exceeds a configurable row threshold, default 5000 rows; below the threshold the export is direct as before (PVS-94961, v7.1.1).
- On an asynchronous export the user sees the green info message "Export is in progress and will download automatically. Please do not update the alert output during this time." (PVS-94961, v7.1.1).
- The system handles many concurrent export requests without failure, and running exports must not degrade other operations such as alert review, case operations and searches (PVS-94961, v7.1.1).

**Case narrative in exports**
- A Control Panel flag controls Case Narrative export with two mutually exclusive options, 'Export Always' and 'Prompt User', both disabled by default; enabling both shows 'Enabling more than one option concurrently is not allowed'; 'Prompt User' shows the popup 'Do you want to include the case narrative as part of the export?' with Include / Don't Include; with both options off, 6.0 behaviour applies (PVS-39929, v6.1).
- The Case Narrative column sits next to Comments and text over 15k characters continues in another column; scope is ICR, Ad-hoc ICR and Aggregate case series exports for Safety DB, plus Cumulative Export, Excel format only; enabling or disabling shows a success message and is audited (PVS-39929, v6.1).

**Case Form and Case Details exports**
- 'Case Form' sits under Export To > Export with Generate and View submenus; Generate asks for a mandatory file name of up to 240 characters; Generate exports full case details of the case series sequentially in the PVR case form format and emails the file to the user, or a download link when it exceeds the size limit; View downloads the case form generated for the current alert (PVS-8649, v5.1).
- Case Form is available from aggregate case series, ICR and ad-hoc alerts in PDF, Word and Excel; the Excel output has one worksheet per case detail section, and in every format the Criteria Sheet comes first (PVS-13651, v5.5).
- The Case Form uses the same case versions as the case series or alert output, exports all cases by default and only the selected or filtered cases when a selection or filter is applied, and is also available for FAERS case series in PDF and Excel (PVS-13651, v5.5).
- When no records match, the Case Form export contains a no-data information sheet in addition to the criteria sheet, like the alert details export (PVS-56224, v6.1).
- The user chooses Portrait or Landscape when generating the Case Form from ICR or Case Series and when exporting from the Case Detail page to PDF or Word; the output follows the selection for existing and new alerts, and changes are audited; the default comes from the system-level PV Admin configuration 'Enable Landscape Layout for Case Form' (True/False, Advanced): True preselects Landscape, False preselects Portrait (PVS-93882, v7.0.1).
- Admins or users with the appropriate access can set the width of individual Case Details fields; with no configuration the existing widths apply, and a reset reverts the field to its default width (PVS-93882, v7.0.1).
- Case Form and Case Details exports use an optimised portrait and landscape layout; sections can be rendered row-wise through the IS_ROW_LEVEL flag in the Case Details section table configuration, with exported data unchanged (PVS-99312, v7.1.1).
- Case Form Excel tabs map to Case Details sections even when section names contain '/'; tab names longer than 31 characters are truncated to fit Excel's sheet-name limit (PVS-99305, v7.1.2).
- The PVS Case Details PDF export can be called from PV Reports without an alert context; alertID is not mandatory for external callers (PVS-99565, v7.1.1).
- Display of the 'Generate CIOMS' option on Case Details is configuration-driven and is disabled for data sources such as LSMV that do not support CIOMS generation (PVS-55958, v6.1).

**Signal Tracker Export**
- A 'Signal Tracker Export' icon with tooltip on the signal summary listing, with a checkbox against each signal, exports all Signal Information tab fields and the current disposition of the selected signals to Excel; with no selection it exports all signals; the earlier Signal listing report is removed from the signal summary grid (PVS-4586, v4.1).
- Column order matches the on-screen signal summary order, with Validated Determination Date/comment before Confirmed Determination Date/comment (PVS-41001, v6.1).
- Date-status headers carry no appended 'Date' suffix; Due Date/Comment columns are added automatically when Display Due In and Signal Workflow are enabled and must not also be configured manually in alert.attributes.default.values (PVS-94284, v7.1.3).

**Signal Summary Report**
- The report has a centred 'Signal Summary Report' header with a configurable logo, followed by Product and Generated on, plus Date Range when run from the reporting interface (PVS-10927, v5.0).
- Sections are tabular and ordered: Signal Information, with Signal Summary (Name, Product, Event, Detected Date, Status, Date Closed, Signal Source, Signal Outcome, Action Taken) and Signal Details (Linked Signal, Evaluation Method, Risk/Topic Category, Reason for Evaluation, Additional Information), then Workflow Log (Priority, Disposition, Assigned To, milestone dates) (PVS-10927, v5.0).
- The report includes Country information from RMM & Communication entries such as LARMM (PVS-55920, v6.1).
- Generated via Analysis > Reporting, it includes the Validated Observations tab when the signal has linked PECs/cases, including those from archived alert executions (PVS-71985, v6.2.2).
- Signal Name is displayed for ICR (single case) and literature case observations as for aggregate and adhoc observations (PVS-99274, v7.1.1); when no signal data exists for the selected product-hierarchy combination (e.g. Family), the export succeeds with a report that has no records (PVS-96450, v7.1).

**PBRER Signal Summary and Memo reports**
- The Reporting module and the PBRER signal summary support product groups (PVS-9492, v5.0); the PBRER report can be generated with a Product Group as the product criterion and its report history is saved with the group as product name (PVS-80141, v6.2.2).
- The PBRER report lists only signals under the signal's own name; ad hoc observations qualified via topic are not listed and topic names are not substituted for signal names (PVS-94748, v6.1.1; PVS-91303, v6.1.0.3).
- Signals whose disposition is listed in the pbrerReport excludedDispositions configuration are excluded from the PBRER report (PVS-94748, v6.1.1; PVS-81838, v6.2.2).
- Signals in the PBRER report are sorted by Detected Date by default (PVS-57896, v6.1); when no signal qualifies for the reporting period, the Tabular Summary of Safety Signals prints 'No Signals during the Reporting Period' instead of an empty table (PVS-18126, v6.0; PVS-34938, v5.6.3).
- The Signal Memo Report supports a 'Date Closed' field, disabled by default and enabled by an admin through a backend flag; the cell is blank when Date Closed is not populated (PVS-34929, v5.6.3; PVS-37016, v6.0).
- Memo Report justification matches Case History / Product Event History for each case version and run; justification is never copied across versions sharing a config ID (PVS-97503, v7.1.2).
- The Memo report matches PECs/cases for product groups correctly (PVS-81838, v6.2.2).

**Reporting module**
- Reports run on configured product groups show the product group name in the product name field and list signals with at least one product matching the report selection, otherwise following existing inclusion criteria (PVS-9492, v5.0).
- Report product selection treats Product Group separately from other hierarchies: a report runs either on a product group or on product hierarchy levels, not on a combination (PVS-84069, 6.2 behaviour).
- Report history in the Reporting section and the audit log distinguishes product from product group (PVS-63079, v6.2).
- The Generated Reports list refreshes only when the user refreshes it, with no timed auto-refresh (PVS-92978, v6.2.3).
- The ICSR by Case Characteristics report is supported only for the EVDAS data source; other data sources show an explicit error message (PVS-10570, v6.2), and its case-count axes show whole numbers only (PVS-58072, v6.1).
- Temporary case series clean-up (ClearTempCaseSeriesJob) also removes references in report configurations, so previously generated reports stay openable (PVS-93661, v7.0).

**Reports through PV Reports**
- Where generated reports are listed, each shows Report Name, Generated by, Timestamp, PEC and Count type, filtered to the current PEC, for Qualitative and Quantitative alerts (PVS-2007, PVS-2093, v4.0).
- A 'Report Section' in Qualitative and Quantitative configuration holds an optional Report Template, an optional Query (using the alert product/event/date range), Query Level and Date Range (Interval or Cumulative), with Add Another Section and Copy Section; generated reports are named after the alert with version and date range (PVS-3406, v4.0).
- A 'Reports' option on the ICR screen and the Aggregate Review Case Series screen, also on adhoc, linked configuration, dashboard aggregate counts and archived alerts, opens the PV Reports template library to run templates on the alert cases, including an OOB Case Detail template showing the complete Case Detail set and configurable per client (PVS-15861, v5.5).
- Template reports use the same case versions as the case series or alert output, honour case selection and filters (all cases by default), export in all formats with multi-tab Excel whose first page is the criteria sheet listing the exported cases, export dates as dates, and notify the user when ready (PVS-15861, v5.5).
- If PV Reports cannot produce the Word file for an alert report, PVS still lists the report and offers its Excel and PDF files (PVS-31639, v5.6.1).
- Reports generated from PVS show the logged-in user who generated them as Owner, not the alert owner (PVS-98798, v7.1.1), and PEC report output is named '<Alert Name>: <Count Type e.g. New Count>-<PT Name>:<Template Name>' (PVS-99308, v7.1.1).
- 'Include All Study Drug Cases' in the generated report mirrors the alert criteria setting (PVS-79000, v7.0).
- CIOMS I Template reports generated from PVS (ICR, case series, aggregate counts, Spotfire case line listing) are always Blind Protected and Privacy Protected; when the template is selected in ICR, Aggregate or Signal Management configuration or Import Configuration, both checkboxes are checked and disabled (PVS-87903, PVS-92897, v7.0).
- For case-series bucketing, deleted cases are treated as locked (NVL(date_archived, date_locked)) in both the PVS alert output and the PV Reports framework, so alert and report counts match (PVS-85134, v7.1).
- Groups an alert is shared with must also exist in the PV Reports web app schema; otherwise only explicitly shared users can open generated reports (PVS-96470, reported 6.2.3).
- PVS-specific fields (Due In, Disposition, Signals, etc.) can be selected in the PV Reports Case Line Listing template, matching the ICR grid System View (PVS-101021, v7.5).

**Third-party reporting URL**
- When a reporting URL is configured, an 'Analysis' option (label configurable) appears on Quantitative case count click and opens the URL in a new tab with parameters; it is not offered for FAERS/EVDAS columns; on the qualitative review grid bar the analysis icon opens the configured URL when a reporting URL is configured and Spotfire is unavailable (PVS-7914, v4.8).

**Data Analysis files (Spotfire)**
- With Spotfire integrated, the Analysis File Library lists visualisations and New Analysis File configures a new one with 'Limit to Case Series' listing all case series; 'New Analysis' under Action on Qualitative review opens Generate File (PVS-2244, v4.0).
- A 'Generate Analysis' checkbox in the Report Section of Qualitative and Quantitative configuration appears only when Spotfire is integrated and is unchecked by default; File Type is single-select Drugs or Vaccines (Drugs by default) and Date Range is multi-select Interval or Cumulative, where Interval files use the alert configuration date range and Cumulative files use cumulative data up to the alert 'To Date' (PVS-3528, v4.1).
- Files are named '<Alert Name>_<file type>_<Alert Date Range>_<Run times>'; Data Analysis files for FAERS and VAERS carry no U_/B_ blinding prefix (PVS-3528, v4.1; PVS-92599, v7.0).
- The 'Data Analysis' icon on the review screen offers Current and Cumulative Period Analysis when several files exist and opens Spotfire directly when there is one; separate notifications go out for alert execution and for interval and cumulative file generation (PVS-3528, v4.1).
- From the alert details screen, ICR and Aggregate alerts in triggered and on-demand sections can generate Data Analysis files after successful execution; Data Analysis is always enabled when Spotfire is configured and existing files open via hyperlink (PVS-11595, v5.1).
- Missing files are offered as 'Generate Current/Cumulative Period Analysis' and their '(FAERS)' variants; standalone FAERS alerts show only the FAERS options and Safety plus FAERS alerts show all four (PVS-11595, v5.1).
- ICR alerts configured with the Study option generate Data Analysis files when Generate Analysis is checked, with study parameters sent to Spotfire (PVS-26345, v6.0).
- Spotfire execution status for a configuration shows Completed only after both Interval and Cumulative files are generated (PVS-94238, v6.1.1).
- When separate Spotfire templates exist for Interval and Cumulative Safety DB files, each file uses its own template (from alert configuration or alert output); with one template it serves both; all alert types (PVS-99166, v7.1.0.2).
- Copy to Clipboard in the Data Analysis file warns when the case selection exceeds the supported limit of about 1000 cases (PVS-101073, v7.1.2).
- An alert's Data Analysis file reflects the alert's background query, date range and configuration, so it is not comparable with a PV Reports case-series Data Analysis file (PVS-90671, reported 5.6.3.1).
- Data Analysis 'serious events' counts events with C_AE_IDENTIFICATION.FLAG_SERIOUS=1, whereas PV Reports counts all events of serious cases (C_IDENTIFICATION.FLAG_SERIOUS=1) (PVS-95372, reported 6.2.2).

**Spotfire operational and risk reports**
- An 'Operational Reports' subsection under Data analysis opens a Spotfire tab with Signal by Time Period, Signal by Data Source, Signal by Action Taken and Signal by Outcome; the visualisation is refreshed daily by a backend service, and Signal by Time Period defaults to cumulative quarterly data with Show Signal By Month/Quarter (default)/Year and a date range option; selecting a bar refreshes the detail view and pie chart (PVS-5024, v4.5).
- A Spotfire risk screen groups signals by configured Risk/Topic Category, with filters Product (multi-select), Risk/Topic Category (default All), Current Period (default last 1 year) and an auto-populated, overridable Previous Period; per category it shows Event, Current Disposition, Current/Prev/Cumm period counts, Decision Date and Risk Rationale, with export, sorting on all columns and standard Spotfire filtering (PVS-5537, v4.5).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-1688, 6.5, Open: export of signal meeting information including minutes, one meeting per page.
- PVS-2711, 6.5, Open: template-based reporting framework on non-case PVS tables.
- PVS-2972, 6.5, Open: OOB PVR-framework reports (meeting minutes, PBRER signal summary, open actions, product memo, signal by state, adhoc alert and case details exports, auto-flagged items).
- PVS-3098, 6.5, Open: distribution-count reports on tagged cases and events with drill-down.
- PVS-3239, 6.5, Open: case series tags exported to Spotfire and Spotfire tags visible in case series review.
- PVS-3242, 6.5, Open: default case series analysis reports (Demographics, Medication Errors, Overdose, Drug abuse, Indication, Batch/Lot Number).
- PVS-3883, 6.5, Open: Signal Information tab exported in the signal summary report.
- PVS-4988, 6.5, BQA Test In-Progress: configurable confidentiality statement in the footer and company logo in the header of exported documents.
- PVS-5535, 6.5, Open: reports honouring Blind Protected, Privacy Protected and header display flags from alert configuration.
- PVS-7314, 6.5, Open: Spotfire Geographical Repartition map and Time to Onset chart.
- PVS-7406, 6.5, Open: Export to Case Series from Qualitative review and Quantitative drilldown into PV Reports.
- PVS-7568, 6.5, BQA Test In-Progress: PVS Case Details export formatting aligned with PVR (logo, headers, 'Page x of y', Run Date and Time).
- PVS-14929, 6.5, Open: alert export honouring unsaved filters and sorting, plus cumulative Alert History export.
- PVS-15010, 6.5, Open: Memo report for VAERS.
- PVS-15011, 6.5, Open: Memo report for VigiBase.
- PVS-15225, 7.2, Ready For Product Owner's Review: Case Form option on the FAERS case series screen with Word, PDF and multi-tab Excel.
- PVS-15864, 6.5, Open: Control Panel 'Report Configuration' page for memo report templates and scheduling.
- PVS-16346, 6.5, Open: AER schedule report extended to VigiBase, VAERS and JADER.
- PVS-17350, 6.5, Open: PV Signal metadata exposed in PV Reports for templates, queries and scheduled reports.
- PVS-19537, 6.5, Open: OOB system usage report.
- PVS-40910, 7.2, Open: 'Select Template' for a specific Spotfire template per aggregate/ICR alert (Safety datasource only, disabled by default, shown only when more than one template is configured).

#### 7.6 — in progress (scope may change)

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- Generation of Signal Assessment Report in PVS via PV Publisher → Backlog (PVS-99289).
- Export option in all the PV Signal Grids → Backlog (PVS-100537).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| Aggregate alert exports include all PEC records; the hardcoded 10,000 (Details) and 5,000 (Dashboard) caps added in 6.2 are removed. | Changed | PVS-95176 | 7.1.1 |
| The Comments column is included by default in aggregate alert exports, as it was through 6.2. | Clarified | PVS-95578 | 7.1.1 |
| ICR alert details exports populate the Justification column with the disposition justification shown in the application. | Clarified | PVS-101477 | 7.1.2 |
| Product Assignments export honours the grid search filter and exports only displayed rows. | Changed | PVS-32829 | 6.0 |
| PEC comment export includes product and event name and a criteria sheet. | Changed | PVS-60893 | 6.2 |
| Multi-value Signal Source is comma-separated in the activities export and audit log export entries. | Clarified | PVS-46920 | 6.1 |
| Literature Activities tab export uses its default ordering, not the UI sort (ruled invalid). | Clarified | PVS-89393 | 7.0 |
| 'Cumulative Export' is not offered in Export To on the aggregate alert Case Series page. | Changed | PVS-94657 | 7.0 |
| ADMC Export To shows a loader once a file format is clicked, as on the aggregate screen. | Changed | PVS-86855 | 7.0 |
| EVDAS export resolves the date range from the EV-DAS configuration matched by name to the executed configuration; migrated records with mismatched names cannot be exported until corrected. | Clarified | PVS-99942 | n/a (reported 7.0.1.1) |
| Signal Tracker export handles Additional Information/Comments beyond 32,767 characters without silent truncation. | Changed | PVS-55962 | 6.1 |
| Aggregate Alert Product Type Configuration export includes the criteria sheet. | Changed | PVS-47713, PVS-36040 | 6.1 |
| Literature Activities export includes the criteria sheet in all formats. | Clarified | PVS-51475 | 6.1 |
| Literature alert export criteria sheet lists applied column-level filters. | Changed | PVS-60216 | 6.2 |
| 'Filters' is omitted from the criteria sheet of signal reports, Import Configuration, Product Assignment, Signal Activities and Case Detail exports. | Changed | PVS-53068 | 6.2 |
| 'Multi-Substance: Yes/No' is shown in Alert Criteria and all related Aggregate and ICR exports. | Changed | PVS-54039 | 6.1 |
| ICR export criteria sheet includes 'Limit to Case Series'. | Changed | PVS-54206 | 6.1 |
| Aggregate export criteria sheet does not show 'Limit to Suspect Product'. | Changed | PVS-56095 | 6.1 |
| Aggregate export labels read 'Alert Level New Case Count', 'Alert Level Cumulative Case Count', 'Alert Level New Study Case Count', 'Alert Level Cumulative Study Case Count'. | Changed | PVS-55166 | 6.1 |
| Case series and case-series Activities criteria sheets omit properties not applicable to the data source (e.g. JADER). | Changed | PVS-58019 | 6.1 |
| Import Configuration criteria sheet shows the note on removing the Criteria Sheet before re-import; the logo renders at actual size. | Changed | PVS-55065 | 6.1 |
| A confidential logo is added to all export outputs in all formats. | Changed | PVS-52859 | 6.1 |
| Case Form export with no matching records includes a no-data information sheet besides the criteria sheet. | Changed | PVS-56224 | 6.1 |
| Case Form Excel tabs map to Case Details sections even when names contain '/'; names over 31 characters are truncated (Excel limit). | Clarified | PVS-99305 | 7.1.2 |
| Case Form/Case Details exports use an optimised layout; sections can render row-wise via IS_ROW_LEVEL in the Case Details section table configuration. | Changed | PVS-99312 | 7.1.1 |
| In 7.0 the Case Form PDF (case series export) was landscape and the Case Details PDF portrait by design; orientation became user-selectable in 7.0.1 (PVS-93882). | Clarified | PVS-92903 | n/a (reported 7.0) |
| Case Details PDF export can be invoked from PV Reports without an alert context; alertID is not mandatory. | Clarified | PVS-99565 | 7.1.1 |
| Display of 'Generate CIOMS' on Case Details is controlled by a configuration and disabled for data sources such as LSMV. | Changed | PVS-55958 | 6.1, 5.6.3.4 |
| Signal Tracker export column order matches the screen, with Validated Determination Date/comment before Confirmed Determination Date/comment. | Clarified | PVS-41001 | 6.1 |
| Signal Tracker date-status headers have no appended 'Date'; Due Date/Comment columns come automatically with Display Due In + Signal Workflow and must not be configured manually as well. | Clarified | PVS-94284 | 7.1.3, 7.5 |
| Signal Summary Report includes Country information from RMM & Communication entries. | Changed | PVS-55920 | 6.1 |
| Signal Summary Report from Analysis > Reporting includes the Validated Observations tab, counting PECs/cases linked from archived executions. | Clarified | PVS-71985 | 6.2.2 |
| Signal Summary Report shows the Signal Name for ICR and literature case observations. | Clarified | PVS-99274 | 7.1.1 |
| Signal Summary Report export succeeds with no records when the product-hierarchy combination has no signal data. | Clarified | PVS-96450 | 7.1 |
| PBRER Tabular Summary of Safety Signals prints 'No Signals during the Reporting Period' when no signal qualifies. | Changed | PVS-18126, PVS-34938 | 6.0, 5.6.3 |
| Signals in the PBRER report are sorted by Detected Date by default. | Changed | PVS-57896 | 6.1 |
| PBRER report lists only signals under their own names; topic names from ad hoc observations are not substituted and excluded dispositions are honoured. | Changed | PVS-94748, PVS-91303 | 6.1.1, 6.1.0.3 |
| PBRER Signal Summary excludes signals whose disposition is in the pbrerReport excludedDispositions configuration. | Clarified | PVS-81838 | 6.2.2 |
| PBRER Signal Summary can be generated with a Product Group as the product criterion; history is saved with the group as product name. | Clarified | PVS-80141 | 6.2.2 |
| Signal Memo Report 'Date Closed' field is off by default, enabled via backend flag, blank when not populated. | Changed | PVS-34929, PVS-37016 | 5.6.3, 6.0 |
| Memo Report justification is taken per case version and run, never copied across versions with the same config ID. | Clarified | PVS-97503 | 6.2.3.1, 7.1.2 |
| Memo report matches PECs/cases for product groups correctly after the 6.1 product-hierarchy change. | Clarified | PVS-81838 | 6.2.2 |
| Report product selection runs on either a product group or product hierarchy levels; combining them is not supported. | Changed | PVS-84069 | n/a (6.2 behaviour) |
| Report history distinguishes product from product group in the Reporting section and audit log. | Changed | PVS-63079 | 6.2 |
| Generated Reports list refreshes only on explicit user refresh, with no timed polling. | Changed | PVS-92978 | 6.2.3 |
| ICSR by Case Characteristics report is EVDAS only; other data sources show an explicit error instead of an empty report. | Changed | PVS-10570 | 6.2 |
| Case-count axes in the ICSRs by Case Characteristics report show whole numbers only. | Clarified | PVS-58072 | 6.1 |
| Temporary case series clean-up removes report configuration references, so earlier reports remain openable. | Clarified | PVS-93661 | 7.0 |
| When PV Reports cannot generate the Word file, PVS still lists the report and offers Excel and PDF. | Changed | PVS-31639 | 5.6.1 |
| Reports generated from PVS show the generating logged-in user as Owner. | Clarified | PVS-98798 | 7.1.1 |
| PEC report filename is '<Alert Name>: <Count Type e.g. New Count>-<PT Name>:<Template Name>'. | Changed | PVS-99308 | 7.1.1, 6.1.1.2 |
| 'Include All Study Drug Cases' in the generated PVR report mirrors the alert criteria. | Clarified | PVS-79000 | 7.0 |
| CIOMS I Template reports from PVS are always Blind Protected and Privacy Protected; selecting the template checks and disables both checkboxes. | Changed | PVS-87903, PVS-92897 | 7.0 |
| Deleted cases are treated as locked for case-series bucketing in both PVS and PV Reports, so counts match. | Clarified | PVS-85134 | 7.1 |
| Alert-shared groups must exist in the PV Reports schema for group members to open generated reports. | Clarified | PVS-96470 | n/a (reported 6.2.3) |
| PVS-specific fields (Due In, Disposition, Signals, etc.) are selectable in the PVR Case Line Listing template. | Changed | PVS-101021 | 7.5 |
| ICR alerts with the Study option generate Data Analysis files when Generate Analysis is checked, with study parameters sent to Spotfire. | Clarified | PVS-26345 | 6.0 |
| Spotfire status shows Completed only after both Interval and Cumulative files are generated. | Clarified | PVS-94238 | 6.1.1 |
| FAERS and VAERS Data Analysis files carry no U_/B_ blinding prefix. | Changed | PVS-92599 | 7.0 |
| Separate Interval and Cumulative Spotfire templates for Safety DB files are each applied to their own file; a single template serves both. | Changed | PVS-99166 | 7.1.0.2 |
| Copy to Clipboard in the Data Analysis file warns when more than about 1000 cases are selected. | Changed | PVS-101073 | 7.1.2, 7.1.0.4 |
| An alert Data Analysis file reflects the alert's query, date range and configuration and is not comparable with a PVR case-series file. | Clarified | PVS-90671 | n/a (reported 5.6.3.1) |
| Data Analysis 'serious events' is event-level (C_AE_IDENTIFICATION.FLAG_SERIOUS=1), unlike the case-level PVR count. | Clarified | PVS-95372 | n/a (reported 6.2.2) |
| Retrying a Data Analysis (PVA) file after a failed submit is no longer rejected as a duplicate file name. | Clarified | PVS-103943 | 7.1.3.2 |
| In the Data Mining Analysis report Details Table the event column is headed "SMQ/Event Group" when the alert ran on SMQ/Event Group, and "Preferred Term" when it ran on PT, HLT, HLGT or SOC. | Changed | PVS-104614 | 7.6 |
| The Analysis File Library lists only the files the logged-in user has access to, not every file in the library. | Clarified | PVS-105380 | n/a (reported 7.1.3) |
| Exporting an aggregate alert whose view includes the DSS/Rationale column works on databases that still carry the older two-part rationale seed row. | Clarified | PVS-105415 | 7.6 |

#### Regression hotspots
- Criteria sheet content varying by alert type, data source and export screen (PVS-47713, PVS-51475, PVS-58019, PVS-60216).
- Fields missing or mis-handled after the 7.0 move from fixed to dynamic export columns (PVS-95578, PVS-95176, PVS-101477).
- PBRER Signal Summary inclusion logic for ad hoc observations, excluded dispositions and product groups (PVS-91303, PVS-94748, PVS-81838, PVS-80141).
- Product group and product hierarchy handling in the Reporting module (PVS-84069, PVS-63079, PVS-96450, PVS-81838).
- Signal Tracker export columns, order and cell size (PVS-41001, PVS-55962, PVS-94284).
- Case Form and Case Details layout, tabs and callers (PVS-99305, PVS-99312, PVS-56224, PVS-99565).
- Parameters not passed correctly from PVS to PV Reports (PVS-79000, PVS-87903, PVS-98798, PVS-99274).
- Data Analysis file generation, templates and status (PVS-26345, PVS-94238, PVS-99166, PVS-92599).

#### Data, DB & legacy-data notes
- The 7.0 and 7.1.1 export framework work changed a few queries but no table structures and has no legacy-data impact; the stated risk is degraded performance, corrupted output or missing data across formats and modules (PVS-36188, PVS-94961).
- Excel date/number typing needs no DB change: stored data is parsed into the correct type at export (PVS-80608).
- Case Details export configurability added new sections to the case_details_section table for section-level visibility; old records without the new values keep the default behaviour (PVS-93882); row-wise rendering is driven by the IS_ROW_LEVEL flag in the same section table configuration (PVS-99312).
- Case Narrative export, criteria-sheet record counts and the user/timestamp criteria page are application-level with no DB impact (PVS-39929, PVS-39930, PVS-6124); alert-level counts for the criteria page are fetched during aggregate alert execution (PVS-39930).
- Case-series bucketing decides locked/open by NVL(date_archived, date_locked), with deleted cases treated as locked (PVS-85134).

---

### 📧 Notifications & Email

**Scope:** the emails and in-app Inbox notifications PVS sends on alert execution, assignment, workflow and disposition changes, action items, due and overdue reminders, signal memo auto-notification and Data Analysis file (Spotfire) or Case Form generation, plus the admin Email Configuration screen and mail token setup.
**Coverage:** 17 delivered stories (8 Closed, 9 with fixVersion ≤ 7.2 still open in Jira) · 3 7.6 stories · 29 behaviour-relevant bugs · releases v1.0–7.1.3 (bug fixes 6.0–7.1.3)

#### How it works today
PVS emails the responsible user when work reaches them: every alert execution, successful or failed, goes to the alert's assigned user or group, and assignment, topic addition, signal/topic creation, workflow and disposition changes and action items go to the assignee. Alert execution, adhoc alert and signal creation, meeting, action, workflow change and assignment notifications also appear in the Notification Inbox behind the bell icon, which shows only the logged-in user's own notifications and links through to the alert, case series or Data Analysis file. Administrators switch each email type on or off per module on the Email Configuration screen under System Configuration, and a workflow rule's own notify option takes priority over the system-level setting. Reminder emails start a configurable number of days before an action item, case/PEC, signal or alert-level review falls due, and signals can auto-send a configured signal memo report on milestone dates, outcome or action taken. Outbound mail through Microsoft Graph uses an OAuth token generated from the Control Panel.

#### Capabilities and business rules

**Alert execution and system emails**
- The assigned user or group is emailed each time an alert configuration execution succeeds or fails (PVS-6597, v4.5).
- Subject: '<alert type> Alert for Product <product/ingredient name> executed successfully or failed to execute'; the case count sentence applies only to qualitative alerts (PVS-6597, v4.5).
- The body lists Alert Name, Alert Type, Description, Product Name (for literature: product, event and search string), Selected Event(s), Date Range, Query Criteria, Assigned To, Priority and a PV Signal hyperlink (PVS-6597, v4.5).
- The completion notification of a hierarchy alert does not open an empty detail screen; it takes the owner to Aggregate Review or is not a hyperlink (PVS-82932, v7.0).
- When alerts are paused by a System Health Check failure, the email has subject 'PV Signal System Health Check failure', lists the failed checks and states that action is needed for successful alert execution (PVS-33851, v6.0).

**Assignment, topic, workflow and disposition emails**
- When the assignee of an existing alert changes, the newly assigned user is emailed with product/generic, topic, detected date, description and a link to the alert detail (PVS-266, v1.0).
- Adhoc Observation notifications (assignment change, action-due reminder, validation/assessment completion) say 'Adhoc Observation' in subject and body in both supported languages (changed by PVS-100550 in v7.1.1; previously 'Safety Observation', e.g. 'A Safety Observation has been assigned to you' per PVS-266).
- Adding a topic to a case (qualitative) or PEC (quantitative) emails the assignee with alert name, product, SOC/PT or case number, priority, workflow state, topic, assignee and a PV Signal hyperlink (PVS-1016, v3.0).
- The current signal/topic assignee is emailed on creation ('New Signal/Topic Created'), assignee change ('Assignment Changed for Signal/Topic') and workflow change ('Signal/Topic Workflow State Changed'), with name, product, workflow state, assignee and review hyperlink (PVS-1193, v3.0).
- Assignment emails carry an additional link that opens the case review directly; a user not shared on the alert gets an access-denied message (PVS-33878, v6.1).
- Signal disposition emails go to the signal's Assigned To user, or to the users of the assigned group when no user is assigned; migrated signals assigned to the migration user mail only that user (PVS-83925, reported 6.2).
- Disposition-change emails for a product-group-based signal show the product group name in the Product Name field (PVS-83897, v7.0).

**Action item emails**
- New, updated, overdue and all other system-generated Action Item emails show, in this order: Id, Assigned User, Action Type, Action, Due Date, Action Details, Alert Name/Signal Name, Entity, Type, Status; empty values show '-' (PVS-99165, v7.1.3).
- Alert Name/Signal Name is a hyperlink to the Alert or Signal, opened only if the recipient has the application permissions for it (PVS-99165, v7.1.3).
- The Entity row below Alert/Signal Name shows the event name (aggregate/EVDAS), case number (ICR), article ID (literature) or signal name (signals), or '-' when null (PVS-103213, v7.1.3).
- Status is populated only for Signal Management actions (PVS-99165, v7.1.3).
- A standalone action item email uses subject 'New Action item assigned with below information' and omits Product Name and Alert Name from the body (PVS-42747, v6.1).
- Action emails go to the action creator and the assigned user/group; for adhoc observations based on a product group, the product name comes from the product group selection (PVS-101296, v7.1.3).

**Reminders and overdue notifications**
- The reminder threshold in days is configurable; reminder emails start when an action item, case/PEC, signal or alert-level review has only the configured number of days (e.g. 4) left before its due date, for all overdue types (changed by PVS-75152 in v7.1 and PVS-97160 in v7.0.1.3; previously reminders were sent only after the due date).
- Due and overdue action-item emails are sent only for actions that are not Closed (PVS-87897, v7.0).
- A grouped alert produces a single overdue email covering all its assigned products, since review is done at grouped-alert level (PVS-97485, reported 7.0.1.2).
- Marking a grouped alert Review Completed also completes its child product alerts, so overdue emails go only for alerts still pending review (PVS-97497, v7.1.1).
- Alert Workflow reminder and overdue notifications are not sent to disabled users, whether assigned directly or through a user group (PVS-100790, v7.1.1).

**Signal memo auto-notification**
- A signal memo report is generated automatically and sent to configured users or distribution lists on signal milestones such as validation, confirmation or closure, with configurable fields and labels, in PDF, Excel or Word (PVS-11126, v5.2).
- Trigger points are configurable per signal source and can be the Detected, Validation, Assessment, Confirmation or Closed date, Signal Outcome or Action Taken (PVS-11126, v5.2).
- The trigger count is a day offset: 0 sends the memo on the day the validation/assessment date is set, 1 the next day (PVS-98761, reported 7.0.1.1).
- Only signals created after signal.autoNotification.validated.signal.config.date are eligible; after refreshing a non-production environment with production data this date must be set so migrated signals are not picked up (PVS-94750, PVS-90165, reported 6.2.2).
- Closed signals are excluded; memo notifications are sent only for active signals meeting the configured threshold (PVS-100636, v7.1.2).
- The signal memo PDF shows the signal name together with the product name whatever the length of the signal text fields (PVS-80271, v7.0).

**Notification Inbox**
- A bell icon opens the Inbox with all system notifications for the current user only, filterable by Today, Last Week, Last Month and All; notifications can be deleted and marked read/unread, and alert execution notifications open alert details (PVS-2318, v4.0).
- The Inbox notification for a signal's Data Analysis file generation goes to the logged-in user who generated the file, not the signal assignee (PVS-33932, v6.2).
- Data Analysis file generation completion and failure notifications go only to the Assigned To user or user group, not to Share With users (PVS-93260, v7.0).
- Clicking a Data Analysis file generation notification opens the file (PVS-84074, v7.0); clicking a Case Form generation notification opens the corresponding case series (PVS-101114, v7.1.2).

**Email Configuration**
- An admin-only 'Email Configuration' link under System Configuration lists module email options with defaults and Save/Cancel: alert trigger, disposition change, action assignment/update, case/PEC assignment, meetings, action due date, bulk update, signal creation/disposition, auto-route dispositions and Spotfire file generation (PVS-7537, v4.6).
- A disabled option sends no email; enabled options keep existing behaviour, including alert success and failure emails; enable/disable actions are audited (PVS-7537, v4.6).
- When a workflow rule's notify option is unchecked but the system-level email option is checked, the workflow-level setting wins (PVS-7537, v4.6).
- JADER has its own options: 'Alert Trigger Email for Aggregate Review Alert for JADER' and 'Disposition Change Notification for Aggregate Review Alerts for JADER' (PVS-60088, v6.1).

**Mail delivery and OAuth token**
- Test Email in the Control Panel (Email OAuth Token) does not require Super Admin; admins with control panel access can send it (PVS-77749, v7.0).
- Mail through Microsoft Graph uses the credentials of whoever last generated the OAuth token, so the token must be generated by the intended mail service account; generating it requires the Dev role (PVS-85310, reported 5.6.3.1; PVS-94946, reported 6.2.2).
- In multi-node setups the OAuth token generation must complete on a single node (PVS-96720, reported 6.2.2).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-1709, 6.5, Open: business rule notifying a user or group when EVDAS threshold values are exceeded in a reporting period.
- PVS-3141, 6.5, Open: alert configuration checkboxes 'Notify When Alert is Triggered' and 'Notify on Workflow Changes'.
- PVS-3230, 6.5, Open: reminder emails for overdue safety observations per priority review due dates.
- PVS-4587, 6.5, Open: one consolidated email per assignee for bulk assignment/disposition changes and consolidated daily past-due reminders.
- PVS-12792, 6.5, Open: optional group email id on user groups, receiving alert emails instead of individual members.
- PVS-13067, 6.5, Open: signal due-date and overdue email notifications.
- PVS-13401, 6.5, Open: different email templates per recipient for auto-triggered signal memo emails.
- PVS-14517, 6.5, Open: Product as a trigger parameter in signal memo configuration.
- PVS-51933, 7.2, Open: admin auto emails for alert, report and Data Analysis file failures, application down (30-minute reminders), health-check failures, critical log errors, long-running jobs and un-executed unscheduled alerts, defaulting to globalsupport@rxlogix.com.

#### 7.6 — in progress (scope may change)
Statuses are Jira status as of 04-Nov-2026. These three stories were added to 7.6 after 30-Sep-2026.

**Outbound mail channels and authentication**
- Microsoft Graph mail can authenticate with a certificate instead of the client secret, set per Org and per tenant; it is off by default (useCertAuth = false) and certificate mode needs daemon = true; four APP_CONFIG rows are added (grails.mail.oAuth.useCertAuth, certificateBase64, certificatePassword, certificateAlias). Certificate storage in AWS Secrets Manager, rotation, expiry alerts and retiring the secret are still open on the story [Demo Complete] (PVS-101688).
- AWS SES v2 API (SendRawEmail) is added as a mail channel alongside SMTP and Microsoft Graph; when grails.mail.ses.enabled = true all outbound mail (alert notifications, report deliveries, etc.) goes through SES using the EC2 IAM role, so no SMTP password is stored; disabled by default; grails.mail.ses.enabled and grails.mail.ses.region need a restart and are not tenant-overridable [Demo Complete] (PVS-103662).

**Mail failure alerts and secret-expiry reminders**
- PVS alerts admins when outgoing mail stops working, separately for the Org and for each tenant, across SMTP, SMTP with OAuth and Microsoft Graph, and for the OAuth token refresh job (MailOAuthTokenRefreshJob); mail sending and token refresh keep separate failure counters [Demo Complete] (PVS-103658).
- Three consecutive failures (pvs.mail.failureThreshold, default 3) send one alert showing the tenant name and error; after an alert no new alert is sent for 6 hours (pvs.mail.coolOffMinutes = 360); one recovery notice is sent when mail works again [Demo Complete] (PVS-103658).
- A tenant failure alert goes through the Org email to the tenant's pvs.mail.alert.recipients (falling back to the Org list); an Org failure, a failing Org email or missing recipients publishes the alert to the AWS SNS topic pvs.mail.sns.topicArn [Demo Complete] (PVS-103658).
- When grails.mail.oAuth.secret_expiry_date (yyyy-MM-dd, Org or tenant) is set, admins get one reminder a day from 7 days before that date until the date itself; normal emails keep being attempted while mail is failing, and an invalid recipient or bad content does not count as a failure [Demo Complete] (PVS-103658).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| System Health Check failure email: subject 'PV Signal System Health Check failure', lists failed checks, says action is needed for alert execution. | Changed | PVS-33851 | 6.0 |
| Hierarchy alert completion notification goes to Aggregate Review (or is not a hyperlink) instead of an empty detail screen. | Changed | PVS-82932 | 7.0 |
| Assignment emails include a direct link to the case review; alerts not shared with the user show access denied. | Changed | PVS-33878 | 6.1 |
| Adhoc Observation emails say 'Adhoc Observation' in subject and body in both supported languages. | Clarified | PVS-100550 | 7.1.1 |
| Signal disposition emails go to the Assigned To user, else the assigned group's users; migrated signals mail the migration user. | Clarified | PVS-83925 | n/a (reported 6.2) |
| Disposition-change emails show the product group name for product-group-based signals. | Clarified | PVS-83897 | 7.0 |
| Action Item emails include an Entity row (event name, case number, article ID or signal name; '-' when null). | Changed | PVS-103213 | 7.1.3 |
| Standalone action item email subject is 'New Action item assigned with below information', without Product Name and Alert Name. | Changed | PVS-42747 | 6.1 |
| Adhoc observation action emails take the product name from the product group selection; recipients are the creator and the assigned user/group. | Clarified | PVS-101296 | 7.1.3 |
| Reminders start within a configurable number of days before due for action items, cases/PECs, signals and alert-level reviews. | Changed | PVS-75152, PVS-97160 | 7.1, 7.0.1.3 |
| Due/overdue action emails are never sent for Closed actions. | Clarified | PVS-87897 | 7.0 |
| A grouped alert sends one overdue email covering all assigned products. | Clarified | PVS-97485 | n/a (reported 7.0.1.2) |
| Review Completed on a grouped alert completes its child product alerts, stopping overdue emails for reviewed alerts. | Clarified | PVS-97497 | 7.1.1 |
| Alert Workflow reminder/overdue emails skip disabled users, direct or via group. | Clarified | PVS-100790 | 7.1.1 |
| Signal memo trigger count is a day offset (0 same day, 1 next day). | Clarified | PVS-98761 | n/a (reported 7.0.1.1) |
| Only signals created after signal.autoNotification.validated.signal.config.date get memos; set it after refreshing non-prod with prod data. | Clarified | PVS-94750, PVS-90165 | n/a (reported 6.2.2) |
| Signal memo notification selection excludes closed signals. | Clarified | PVS-100636 | 7.1.2 |
| Signal memo PDF shows signal name and product name regardless of text length. | Clarified | PVS-80271 | 7.0 |
| Signal Data Analysis file Inbox notification goes to the logged-in user who generated it. | Changed | PVS-33932 | 6.2 |
| Data Analysis file completion/failure notifications go only to the Assigned To user/group, not Share With users. | Changed | PVS-93260 | 7.0 |
| Data Analysis file opens from its Inbox notification. | Clarified | PVS-84074 | 7.0 |
| Case Form generation notification opens the corresponding case series. | Clarified | PVS-101114 | 7.1.2 |
| Email Configuration has JADER Alert Trigger and Disposition Change options. | Changed | PVS-60088 | 6.1 |
| Control Panel Test Email needs control panel access, not Super Admin. | Changed | PVS-77749 | 7.0 |
| Graph OAuth token must be generated by the intended service account, by a user with the Dev role; the last generator's credentials are used. | Clarified | PVS-85310, PVS-94946 | n/a (reported 5.6.3.1, 6.2.2) |
| OAuth token generation must complete on a single node in multi-node setups. | Clarified | PVS-96720 | n/a (reported 6.2.2) |

#### Regression hotspots
- Reminder and overdue timing and eligibility (PVS-75152, PVS-97160, PVS-87897, PVS-100790).
- Grouped alert overdue emails (PVS-97485, PVS-97497).
- Signal memo eligibility and trigger timing (PVS-90165, PVS-94750, PVS-98761, PVS-100636).
- Product name resolution for product groups in emails and memos (PVS-83897, PVS-101296, PVS-80271).
- Recipient selection for notifications (PVS-33932, PVS-93260, PVS-83925).
- Inbox and email link navigation (PVS-82932, PVS-84074, PVS-101114, PVS-33878).
- Mail OAuth token setup and delivery (PVS-85310, PVS-94946, PVS-96720, PVS-77749).
- Email template wording and fields (PVS-42747, PVS-100550, PVS-103213, PVS-33851).

#### Data, DB & legacy-data notes
- The Action Item email change has no DB or legacy-data impact, since content is derived from stored data; a single builder (EmailService.buildActionItemFieldMap) produces the fixed field set for all action item emails (PVS-99165).
- Stated risk for action item emails: missing or wrong fields, or links opening alerts/signals without access, could cause missed safety surveillance or unauthorised access to alert data (PVS-99165).

---

### 🛠️ System Configuration & Codelist

**Scope:** PV Admin technical and business configuration, codelists, configurable field labels, product/event dictionaries and groups, Important Events, alert configuration import and the Configuration Management Tool (CMT) export/compare.
**Coverage:** 42 delivered stories · 7 7.6 stories · 58 behaviour-relevant bugs · releases v1.0–v7.2

#### How it works today
Administrators maintain PVS technical configuration in PV Admin, backed by the APP_CONFIG table; most changes apply in real time and a flagged subset needs an application restart. Business configuration (dispositions, workflow rules, business rules, Important Events, views, advanced filters, categories, templates and similar) ships out of the box from the CSD and can be exported from PV Admin as a "PVS Configuration Snapshot" Excel file and compared between environments. Field labels are configurable: aggregate alert output labels through a system-level configuration, and ICR grid and Case Details labels for PVCM clients through the PV Admin Field Management console. Product and event groups are created and shared from inside the product and event dictionaries and can span data sources, subject to the supported data source configuration in PVR. Several optional features (Alert Stop List, DMS Configuration, Spotfire-based analysis, JADER, DSS scores, extra data sources) stay hidden until the matching system flag is enabled.

#### Capabilities and business rules

**Technical configuration (PV Admin / APP_CONFIG)**
- PVS technical configuration is moved from config files (config.groovy) to the APP_CONFIG table and managed through a PV Admin UI; configs flagged Is_Display appear on the landing page, Is_Advanced ones under the advanced option, all others are hidden (PVS-46979, v6.1).
- Mandatory technical configurations cannot be saved blank (an error is shown); labels and descriptions follow the App Configs Excel (PVS-46979, v6.1).
- Changes apply in PVS in real time, except star-marked configurations, which require a restart; an upgrade does not override existing configuration values (PVS-46979, v6.1).
- Disproportionality score default keys in PV Admin are numeric-typed, so character values cannot be configured (PVS-76960, v7.0).
- The DSS score config (config.statistics.enable.dssScores) is hidden in the admin screen by default (is_display=0); DSS scores are inserted only when it is true, so it must be enabled at DB/config level (PVS-101832).
- A custom count APP_CONFIG entry must use CATEGORY 'PVS-DB' (not 'ADHOC') to be processed in aggregate alerts (PVS-103917).
- Receipt Years EBGM stratification appears for a data source only when FLAG_CSTM_LATEST_YEAR_GRP is enabled in APP_CONFIG for that source; FAERS has it enabled by default (PVS-94191).
- For OOB FLAG_SIGEVT_* constants only the enable/disable setting survives a PVS-DB upgrade; other edited parameters revert to OOB, so client-specific qualification dates must be added as a new field (e.g. FLAG_SIGEVT_EVENT_LOCK_DATE) or re-applied after upgrade (PVS-94967).
- The CMT Excel carries 7.0 OOB values; for upgrades from pre-6.1 and fresh 6.1+ installs, admins receive update statements to fix legacy keys and datatypes after installer migration (PVS-87922, v7.0).
- New Fatal / Cum Fatal fields are managed in CMT for all data sources (since 6.1 phase II), not in technical configuration (PVS-51898, v7.0).

**Feature flags and optional features**
- Out of the box, Alert Stop List, DMS Configuration and 'Trigger Alert at Threshold of' are disabled and are enabled via a system flag (PVS-38101, v6.0).
- Alert Stop List is hidden by default for PVCM and Argus (Business Configuration entry, 'Apply Alert Stop List' in ICR configuration and Alert Criteria); when enabled it works as before and its product search supports product and trade name (PVS-18095, v6.0).
- The Product/Ingredient Mapping option is hidden out of the box from the configuration list; when enabled, its product dictionary behaves like the Aggregate/ICR/EVDAS configuration tabs (PVS-38052, v6.0).
- signal.spotfire.enabled=false hides every Spotfire-dependent option: Data Analysis file generation in alert configuration, Alert Operational Metrics, Signal Operational Metrics and Risk Summary (PVS-87822).
- pvsignal.multiple.datasource=true exposes the data source selector and per-source optional fields; unused data source properties must be disabled to hide them (PVS-96165).
- ICR optional fields need pvsignal.additional.qualitative.fields enabled (PVS-100958).
- When icr.comments.enable is false, the Comments field is hidden from case series field selection and from the case action menu (PVS-96415, v7.0.1).
- JADER is not enabled by default and is available only when enabled from system-level configuration (PVS-15199, v6.1).
- Administrators can hide any tab or chart through configuration settings (PVS-285, v1.0).

**Settings menu, Help and Control Panel**
- Settings has a 'Help' option, visible to all users including non-admin roles, that opens a client-configured hyperlink (SharePoint, PDF, HTML or website link) in a new tab (PVS-6955, v4.7).
- No default Help URL ships; clicking Help without a configured URL shows 'It appears that a Help URL has not been configured at the moment.' (changed by PVS-38101 in v6.0; previously the Help URL default was enabled in the OOB setup).
- The Control Panel link under Settings can be opened in a new browser tab (PVS-85161, v7.0).
- Settings offers a DMS configuration for root folder location, access details, document category and DMS URL (PVS-2223, v4.0); it is disabled out of the box since v6.0 (PVS-38101).

**OOB / CSD baseline**
- The Fast Track CSD configurations are shipped as part of the OOB setup for fresh installs (PVS-9382, v4.7).
- Current disposition is the primary field for all alert types, and PECs are auto-flagged by the default business rules defined in the CSD (PVS-9382, v4.7).
- A backend configuration defines which report types feed the New/Cum Spontaneous, Serious, Fatal and Study counts; PRR, ROR and EBGM are computed on the configured spontaneous counts (PVS-3729, v4.0).

**Codelists**
- Codelist values can be set as Disabled from backend configuration: a disabled value stays displayed where already selected, appears greyed out and unselectable in dropdowns, and the field can be changed to an active value; re-enabling makes it selectable again (PVS-9099, v4.7).
- Country of incidence dropdown values come from the Country codelist (VW_LCO_COUNTRY), not from the field's configured dropdown values; country names are changed via the Admin codelist (PVS-99184).
- Topic Category values removed in the PV Admin configuration are removed from PVS dropdowns on restart (PVS-71188, v6.2).
- A 'Codelist and Configuration Maintenance' admin-only UI under Settings > System Configuration (Code List Name dropdown, [+] to add a row, 'Please fill all the fields before saving', 'Saved successfully') is specified (PVS-6475, v6.5, Jira status Ready for Development), with Import Configuration, Export to Excel, Import Log and Compare Configurations options from Excel/CSV mirroring the CSD (PVS-9006, v6.5, Jira status Product Owner Reviewed).

**Configurable labels and central Field Management**
- The Date Range Type labels in Qualitative and Quantitative alert configuration (OOB: Case Receipt Date, Case Locked Date, Safety Receipt Date, Creation Date) are configurable via the externalised config file and apply after restart; backend date behaviour is unchanged and the selected type shows in the review screen information icon (PVS-6891, v4.6).
- 'PVA' is renamed 'Safety DB' across grid labels, dropdown values, listings and exports, with the label configurable per customer (PVS-8609, v4.7).
- Labels in the ICR grid, case series drilldown, aggregate case series and Case Details follow a per-data-source mapping: Argus/ARISg keep OOB labels, PVCM shows PVCM labels and section names; views, advanced filters, exports and case form export use the configured labels (PVS-18626, v5.6). For PVCM clients, label management moved to the Field Management console in v7.0 (PVS-48009).
- In PVCM, the Pregnancy field is derived from the Parent/Child Case field (PVS-18626, v5.6).
- Aggregate alert output labels are defined in a system-level configuration where each field can also be enabled or disabled; disabled fields are not displayed, including in Validated Observations; this covers ad-hoc, SMQ and DMV alerts and Safety, FAERS, VAERS and VigiBase, and previous period columns follow the updated labels (PVS-35049, v6.1).
- Aggregate label changes flow automatically to alert output, business rules, advanced filters, views, column selector, comment templates and notifications/emails (PVS-35049, v6.1).
- Drill-down hyperlinks can be disabled per count, in which case the count shows as plain text; Assigned To, Disposition, Priority and Category are not part of the aggregate label configuration (PVS-35049, v6.1).
- Changes made directly to AGG_RPT_FIELD_MAPPING require an application restart before fields appear on Alert Details (PVS-96437).
- For PVCM clients, ICR grid and Case Details labels are managed only via the PV Admin Field Management (FM) console, where fields are searchable; label updates reach ICR grid, Case Details, linked screens, exports, advanced filters and views (including saved ones) and detailed views without restart (PVS-48009, v7.0).
- Hiding a field on the FM console removes it from ICR grid, Case Details, linked screens and exports after re-login, and from advanced filters and views except saved ones (PVS-48009, v7.0).
- Label type (Field Label, Long Field Label, etc.) can be switched on the FM console and the UI accommodates all label lengths; backend ICR_RPT_FIELD_MAPPING label updates no longer have any effect (PVS-48009, v7.0).
- Field label changes made in PV Admin take effect on page refresh, without logout/login (PVS-76173, v7.0).
- OOB user-defined fields from PV Admin FM become available in PVS Case Details only once enabled on the FM console (PVCM clients); their label, enable/disable and label type changes reflect without restart (PVS-48021, v7.0).
- Upgrades must not lose OOB or custom fields and labels (PVS-48009, PVS-48021, v7.0).
- Validation and warning messages for configurable fields (e.g. Number of ICSRs in Adhoc Config) use the label configured in PV Admin (PVS-99182, v7.1.1).
- Configurable alert-type labels apply consistently on Execution Status, Import Configuration export and Analysis/Reporting outputs such as the Memo report (PVS-100873, v7.5).
- A generic no-code field framework (unique field id, configurable label, control type, mandatory flag, LOV table with where clause, rule/SQL default value, hover help text) is specified (PVS-2733, PVS-2735, PVS-2736, v6.5, Jira status Open).
- A system-level configurable field list for the Qualitative Review screen (defaults include Indication, Primary Indication, Event listedness, NME Product list, SMQ-Lack of Efficacy, Medication Error PT, Lot Number, SUSAR) is specified (PVS-4628, v6.5, Jira status Open).

**Flexible Case Details**
- Case Details is metadata-driven per data source (Safety DB, FAERS, VAERS): sections, fields, labels, mapping logic and order can be changed without code changes; separate mappings are kept for Safety DB and FAERS (PVS-14015, v5.4).
- Field mapping supports concatenation, group by and case-when; a field with no value displays '-'; free-text fields get more space and Zoom In/Out by default; section header changes update the tree hierarchy labels (PVS-14015, v5.4).
- Case Details configuration is available for both health authority and OOB setups (PVS-14015, v5.4).

**Ad-Hoc alert field configuration**
- All Ad-Hoc alert fields are configured in PV Admin 'Ad-Hoc Alert Field Configuration' (Advanced): label, visibility, mandatory flag, dropdown values and sequence; the remaining fields re-sequence automatically (PVS-73937, v7.0).
- Disabled fields are hidden from the configuration page, review screen, column selector, listing and detail page; label changes appear everywhere including export (PVS-73937, v7.0).
- Labels are limited to 100 characters (auto-trimmed); dropdown values are configurable for all dropdowns except Share With; the Generic Name and Study radio buttons are configurable (PVS-73937, v7.0).
- 'Evaluation Date' is renamed 'Detected Date'; the View Alert page is removed and saving an ad-hoc configuration opens the ad-hoc alert listing page (PVS-73937, v7.0).
- In adhoc.alert.configuration.dynamic.fields a field with enabled=false must also have mandatory=false; a disabled but mandatory field blocks saving with a null value error (PVS-99228).

**Product dictionary and product groups**
- Product groups are created, updated, copied, deleted and shared from within the product dictionary on any hierarchy; business-configuration product grouping is removed (PVS-9417, v4.8).
- A product group can be private or shared with specific users or user groups; group names are unique per user, a same-user duplicate shows 'Product group name exists, please enter different product group name', and another user may reuse the name (PVS-9417, v4.8).
- Product group entries in the dropdown are appended with Owner (full user name) and Data source, while Selected Fields shows only the group name; the single-select data source dropdown appears only in quantitative configuration, signal management and business rule configuration (PVS-9417, v4.8).
- Alerts can be created from one or more product groups, and products or ingredients can be added or removed around a group before execution (PVS-9417, v4.8).
- The product dictionary lists products from all data sources per data source selection to build cross-source product groups for integrated review; for EVDAS only one ingredient can be added and a warning is shown for multiple EVDAS ingredients (PVS-9592, v4.8).
- A product group spanning several data sources saves its products only when every data source it uses is listed in PVR's Supported Datasources (supported.datasource) configuration; products from unsupported sources are dropped (PVS-80140, PVS-89251).
- A product group can be updated only by its owner or by users holding the Admin/Super Admin role in PV Reports; the PVS admin role alone is not enough (PVS-96367).
- Adding a non-multi-substance product together with a Multi-Substance Product Group is rejected with a warning (PVS-56982, v6.1).
- Foreground attributes are not selectable in the product dictionary when an external data source is selected (PVS-58893, v6.1).
- Product/Event Group Description is limited to 4000 characters, validated in the UI (PVS-67834, v6.2).
- The Product Group API treats an empty-string entry in shareWithUsersAndGroups as an empty list, so the group is saved without sharing (PVS-77989, v6.2.2 / v6.1.0.2).
- 'Device Model Number' is a PVCM-only product hierarchy placed after 'Trade Name', with all hierarchy capabilities including product groups; it is disabled for data sources other than safety (PVS-72124, v7.0).
- Device Model Number is usable in ICR, aggregate and ad-hoc alerts, datasheet selection, product-specific business rules, signals, foreground query, bulk import configuration, reports and analysis files; case qualification matches the device model number in case data instead of resolving to product, and scores are unaffected (PVS-72124, v7.0).
- With JADER as the alert data source, the product dictionary defaults to and locks JADER, only JADER product groups are listed and can be created/modified/deleted, Family and Trade Name filters are disabled, and Ingredient/Product Name map to JADER Generic/Trade Name with Japanese search (PVS-15199, v6.1).
- JADER products use colour code 6793C5 and VigiBase products ECA5B0 (PVS-15199, v6.1).
- Multi-select of SMQs, event groups or product groups in one go, with Excel or delimited paste import (name plus optional Owner), is specified (PVS-16934, v6.5, Jira status Open).

**Event dictionary and event groups**
- Event groups are created, updated, copied, deleted and shared from within the event dictionary on all MedDRA levels including SMQ; with an SMQ selected, other MedDRA hierarchies can be added to the same group (PVS-9418, v4.8).
- Event group names are unique per user ('Event group name exists, please enter different event group name'); the dropdown shows the group with its owner (e.g. 'Overdose -Owner:Signaldev') while Selected Fields shows the name only (PVS-9418, v4.8).
- For JADER the event browser uses MedDRA J with Japanese search and only JADER event groups are selectable (PVS-15199, v6.1).
- A separate 'Event Grouping' entry under Business configuration (PVS-8080, v6.5, Jira status Open) is superseded by dictionary-based event groups (PVS-9418).

**Important Events**
- Important Events configuration uses a MedDRA multi-select with IME, DME, Emerging Issue and Special Monitoring checkboxes; the list shows event hierarchy, last modified date/by, flags and Edit/Delete actions (PVS-1263, v3.0).
- A non-mandatory product dictionary (including product groups) precedes event selection, a Product column precedes Event Name (product groups appended with data source, comma separated), and flagging evaluates each configured product-event combination (PVS-11396, v5.2).
- IME and Special Monitoring are available as Business Rules algorithm options supporting product-specific rules, and Important Events labels are configurable (PVS-11396, v5.2).
- Extension of Important Events to VAERS and VigiBase (flag 'IMP Events' in PECs, products suffixed e.g. PG1(VAERS)) is specified (PVS-13643, PVS-13644, v6.5, Jira status Open), as is Excel import with Import Log (PVS-12688, v6.5, Jira status Ready for Design Development).

**Alert configuration import (bulk)**
- ICR and Aggregate alerts have a 'Template Alert' checkbox under Alert Details (default unchecked, audited), visible to admins and the 'Configure Template Alert' role (PVS-11524, v5.1).
- 'Import Configuration' in Alert Setup opens a bulk screen with Alert Type (ICR default, or Aggregate), Setup From Template and Ok, and creates alerts from a template alert using Excel (PVS-11524, v5.1).
- Import file dates must be DD-MMM-YYYY (e.g. 01-Apr-2025) and date range values are case-sensitive (e.g. CUSTOM); an Import Log 'Success' means the file was processed without runtime error, not that every alert imported, and alerts failing import validation are not scheduled (PVS-95473, PVS-96414).
- The product dictionary opened from Import Configuration uses the alert's own data source (e.g. VAERS) (PVS-15097, v6.0).

**Configuration export and compare (CMT)**
- PV Admin > Import/Export > Configuration exports all PVS business configuration as module 'PVS Configuration Snapshot', Excel only; export runs asynchronously and the user is notified of success or failure and downloads from the notification (PVS-42972, v6.2).
- The file is named <Environment>_<YYYY-MON-DD_HHMM>GMT.xlsx, opens with a criteria sheet (Application Name, Export Time, Exported By) and can be used directly as input to Configuration Compare (PVS-42972, v6.2).
- The export covers the CSD configurations: Users, User Groups, Workflow Groups, Priority, Dispositions, Workflow Rules, Signal Workflow List/Rules, Justification/Comment Templates, Advanced Filters, Views, Business Rules, Category, DMV, Important Events, Action Type/Configuration/Status, Datasource, PBRER Signal Report, Statistical Algorithm, Optional Aggregate Fields, DSS, Auto Propose Disposition, Signal Memo Notification and Signal Management Fields; Signal Outcome and Topic Category are separate sheets (PVS-42972, v6.2).
- In 6.2.x the export sheets were renamed (Business Configuration to Business Rule, Business Rule to Sub Rule, Topic Category to Risk Topic Category), so snapshots from either side of the rename cannot be compared directly (PVS-99573).
- Sheet content rules: Views excludes system views (PVS-71220, v6.2); Categories holds only code list values and Business Rule (View Only) and Advance Filter show UI display names (PVS-72167, v6.2); Business Rule (View Only) shows data source UI labels Safety DB, FAERS, EVDAS, VAERS, VigiBase (PVS-73247, v7.0); Sub-Rule includes a Signal column (PVS-73293, v6.2); signal field tabs such as Signal Outcome and Risk Topic Category carry Disabled and Deleted columns (PVS-73248, v7.0).
- Further sheet rules: Business Rule has Include WHO Drugs (Yes for flagged product groups), the workflow sheet has no Approval Required column, multiple event groups are comma-separated, Owner/Shared With show the username and the IME label is 'IME_Updated' as on the UI (PVS-73052, v7.0); alert type values are 'Aggregate Alert' and 'Individual Case Alert', SIAB exports label the column 'Multi-Substance', and Date Closed reads 'Based On Disposition/Workflow' when signal workflow is enabled, else 'Based On Disposition' (PVS-73244, v7.0); the Miscellaneous tab groups properties under section headings (PVS-72199, v7.0).
- Multi-value columns are sorted in the export so comparison matches regardless of original order (PVS-73068, v6.2).
- Export fails validation if any View Instance has an empty View Name; such legacy views must be corrected (PVS-102919).
- CMT support for adding new configurations such as a new aggregate alert field, and simplification of the three-table aggregate field setup, is specified (PVS-55935, v7.2, Jira status Open). The earlier copy-configuration-between-environments utility is marked 'Not required' in Jira (PVS-7865, v6.5).

**Other business configuration screens**
- Settings > Drug Classification defines classes per product by ATC Code, Ingredient or Product (Class Name free text up to 255 characters, ATC wildcards), listed in an editable grid, for data mining comparison (PVS-2354, v4.0).
- UD dropdown fields are multi-select (like Signal Outcome/Source), UD text box size is configurable (small/large) and the action item Completion Date rejects future dates (PVS-55106, v6.1); with largeText=true a UD text field renders as a large text area on the Signal Info tab (PVS-91256, v6.1.1 / v6.1.0.3).
- On the Product Assignment dialog, Product and Assignment are mandatory and saving without them shows a warning (PVS-56064, v6.1); Product Assignment export returns the rows shown under the active column filters (PVS-97973, v7.1.1).
- Patient exposure entry per product and period (PVS-3223), a Substance Frequency Viewer Action column (PVS-3943), per-review-screen applicability checkboxes for Tags (PVS-4504) and CSD default filters and views (PVS-5045) are specified (v6.5, Jira status Open).

#### 7.6 — in progress (scope may change)
- Org and tenant level configuration: each configuration is classed Org-Level (inherited by all tenants, non-editable at tenant, tenant may only disable), Org + Tenant (inherited, tenant may disable and add its own) or Tenant-Level (copied to each tenant at onboarding and editable there); e.g. UI application configuration is Tenant, alert/signal priority, justification templates and Default Fields in Signal Information are Org + Tenant, and the PVCM field-profile configuration for blinding/redaction is Tenant; tenant admins cannot edit system-level technical configuration; the layer is gated on IS_MT_ENV and is a no-op on single-tenant installs [BQA Test In-Progress] (PVS-97133)
- Tenant-level handling extended to Data Mining Variables and configurable aggregate counts (counts apply to standard, hierarchy and master-child alerts) [Product Owner Reviewed] (PVS-97960, PVS-97961), and to Categories, Comments, DSS and Statistical Algorithm configuration [BQA Test In-Progress] (PVS-97962)
- Gold Configuration: an ORG is set up with factory/OOB configuration at creation; ORG Admin cannot edit or delete OOB entries but can disable them, add, modify or delete custom business configuration and update technical configuration; new tenants are always onboarded from the latest Gold Configuration [BQA Test In-Progress] (PVS-97247)
- Important Events 'Resolve to PT' checkbox below event selection: disabled by default, enabled and checked when a term above PT is selected; flags all PTs under the selected terms (all hierarchies incl. SMQs and event groups), a PT reached through several terms is flagged once; new 'Resolve To PT' Yes/No column after event name, included in exports; legacy records set to No [BQA Test In-Progress] (PVS-77942)

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- Product Maintenance & Event Group Maintainence → Backlog (PVS-77944).
- CLONE - OOB Configuration Management → Backlog (PVS-104445).
- CLONE - Animal Health | Out of the box Report Fields for Animal Health based on PVCM Vet Case Form → Backlog (PVS-104644).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| Disproportionality score default keys in PV Admin are numeric-typed; character values cannot be configured. | Changed | PVS-76960 | 7.0 |
| DSS scores are inserted only when config.statistics.enable.dssScores is true; the config is hidden (is_display=0) in the admin screen by default. | Clarified | PVS-101832 | n/a (config) |
| A custom count APP_CONFIG row must use CATEGORY 'PVS-DB', not 'ADHOC', to be processed in aggregate alerts. | Clarified | PVS-103917 | n/a (config) |
| Receipt Years EBGM stratification shows per data source only when FLAG_CSTM_LATEST_YEAR_GRP is enabled for that source; FAERS has it on by default. | Clarified | PVS-94191 | n/a (config) |
| For OOB FLAG_SIGEVT_* constants only enable/disable survives a PVS-DB upgrade; client-specific qualification dates go in a new field or are re-applied. | Clarified | PVS-94967 | n/a |
| CMT Excel carries 7.0 OOB values; admins get update statements for legacy keys and datatypes after installer migration. | Changed | PVS-87922 | 7.0 |
| New Fatal / Cum Fatal fields are managed in CMT for all data sources, not in technical configuration. | Clarified | PVS-51898 | 7.0 |
| JADER PRR/ROR visibility follows the HIDE flag in JADER config; PV Admin changes saved in the Safety DB sync to the JADER DB on restart only when VW_CMT_SOURCE_HASH hash codes match. | Clarified | PVS-99999 | n/a |
| OOB, Alert Stop List, DMS Configuration and 'Trigger Alert at Threshold of' are disabled until enabled by system flag; no default Help URL, and Help without a URL shows 'It appears that a Help URL has not been configured at the moment.' | Changed | PVS-38101 | 6.0 |
| Alert Stop List is hidden by default for PVCM and Argus; when enabled it works as before and its product search supports product/trade name. | Changed | PVS-18095 | 6.0 |
| Product/Ingredient Mapping is hidden OOB; when enabled its product dictionary matches the Aggregate/ICR/EVDAS tabs. | Changed | PVS-38052 | 6.0 |
| signal.spotfire.enabled=false hides Data Analysis file generation, Alert Operational Metrics, Signal Operational Metrics and Risk Summary. | Clarified | PVS-87822 | n/a (config) |
| pvsignal.multiple.datasource=true exposes the data source selector and per-source optional fields; unused sources must be disabled. | Clarified | PVS-96165 | n/a (config) |
| ICR optional fields need pvsignal.additional.qualitative.fields; after field config changes all cluster nodes are stopped together then started one by one so the Hazelcast view cache refreshes. | Clarified | PVS-100958 | n/a (config) |
| With icr.comments.enable=false, Comments is hidden from case series field selection and the case action menu. | Clarified | PVS-96415 | 7.0.1 |
| The Control Panel link under Settings opens in a new browser tab. | Changed | PVS-85161 | 7.0 |
| Country of incidence values come from the Country codelist (VW_LCO_COUNTRY), not the field's dropdown configuration. | Clarified | PVS-99184 | n/a |
| Topic Category values removed in PV Admin disappear from PVS dropdowns on restart. | Changed | PVS-71188 | 6.2 |
| Field label changes in PV Admin take effect on page refresh without logout. | Changed | PVS-76173 | 7.0 |
| Changes to AGG_RPT_FIELD_MAPPING need an application restart before fields appear on Alert Details. | Clarified | PVS-96437 | n/a |
| Validation/warning messages for configurable fields use the label configured in PV Admin, not the OOB name. | Clarified | PVS-99182 | 7.1.1 |
| Configurable alert-type labels also apply on Execution Status, Import Configuration export and Analysis/Reporting outputs (e.g. Memo report). | Clarified | PVS-100873 | 7.5 |
| In adhoc.alert.configuration.dynamic.fields a disabled field must also be non-mandatory, otherwise saving fails with a null value error. | Clarified | PVS-99228 | n/a (config) |
| A multi-source product group saves its products only when each data source is in PVR's Supported Datasources (supported.datasource); unsupported-source products are dropped. | Clarified | PVS-80140, PVS-89251 | 7.0 |
| Only the owner or a PVR Admin/Super Admin can update a product group; PVS admin role alone is insufficient. | Clarified | PVS-96367 | n/a |
| A non-multi-substance product cannot be added together with a Multi-Substance Product Group; a warning is shown. | Changed | PVS-56982 | 6.1 |
| Foreground attributes are not selectable in the product dictionary when an external data source is selected. | Changed | PVS-58893 | 6.1 |
| Product/Event Group Description is limited to 4000 characters with UI validation; audit stores the full permitted text. | Changed | PVS-67834 | 6.2 |
| Product Group API normalises [""] in shareWithUsersAndGroups to an empty list, so the group saves without sharing. | Clarified | PVS-77989 | 6.2.2, 6.1.0.2 |
| Alert import: dates DD-MMM-YYYY, date range values case-sensitive (e.g. CUSTOM); Import Log 'Success' means processed without runtime error; alerts failing validation are not scheduled. | Clarified | PVS-95473, PVS-96414 | n/a |
| The product dictionary opened from Import Configuration uses the alert's own data source (e.g. VAERS). | Clarified | PVS-15097 | 6.0 |
| The Views sheet of the configuration snapshot excludes system views. | Changed | PVS-71220 | 6.2 |
| Categories sheet holds only code list values; Business Rule (View Only) and Advance Filter sheets show UI display names. | Changed | PVS-72167 | 6.2 |
| Business Rule (View Only) sheet shows data source UI labels (Safety DB, FAERS, EVDAS, VAERS, VigiBase). | Changed | PVS-73247 | 7.0 |
| Business Rule sheet has Include WHO Drugs; workflow sheet has no Approval Required column; multi event groups comma-separated; Owner/Shared With show username; IME label 'IME_Updated'. | Changed | PVS-73052 | 7.0 |
| Alert type values 'Aggregate Alert' / 'Individual Case Alert' on all sheets; SIAB column 'Multi-Substance'; Date Closed 'Based On Disposition/Workflow' with signal workflow enabled, else 'Based On Disposition'. | Changed | PVS-73244 | 7.0 |
| Signal field tabs (e.g. Signal Outcome, Risk Topic Category) include Disabled and Deleted columns. | Changed | PVS-73248 | 7.0 |
| Sub-Rule sheet includes a Signal column. | Changed | PVS-73293 | 6.2 |
| Miscellaneous tab groups properties under section headings. | Changed | PVS-72199 | 7.0 |
| Multi-value export columns are sorted so comparison matches regardless of original order. | Changed | PVS-73068 | 6.2 |
| 6.2.x renamed export sheets (Business Configuration to Business Rule, Business Rule to Sub Rule, Topic Category to Risk Topic Category); snapshots across the rename cannot be compared directly. | Changed | PVS-99573 | n/a (documentation) |
| Configuration export fails validation if any View Instance has an empty View Name. | Clarified | PVS-102919 | n/a |
| UD dropdowns are multi-select, UD text box size is configurable (small/large), action item Completion Date rejects future dates. | Changed | PVS-55106 | 6.1 |
| UD text fields with largeText=true render as a large text area on the Signal Info tab. | Clarified | PVS-91256 | 6.1.1, 6.1.0.3 |
| Product and Assignment are mandatory on the Product Assignment dialog; saving without them warns. | Changed | PVS-56064 | 6.1 |
| Product Assignment export honours active column filters and returns the rows shown in the UI. | Clarified | PVS-97973 | 7.1.1 |
| An upgrade must not change which Case Details fields are enabled; a client-disabled field (FLAG_ENABLE = 0 in CASE_DETAILS_FIELD_MAPPING, e.g. Pregnancy) stays disabled after the PVS-DB build runs. | Clarified | PVS-101796 | 7.6 |
| The PV Admin configuration export fills Category, Select Attribute, Select Operator and Threshold for every criterion on the Business Rule (View Only) tab. | Clarified | PVS-101932 | 7.1.3.2 |
| Advanced-filter value lists (e.g. Case Country) are read from the possible-values cache; with prepare.possible.values.cache = false the lists came up empty until the 7.1.4 fix. | Clarified | PVS-104289 | 7.1.4 |
| Import Configuration > Aggregate Review > Export To Excel works for legacy configurations whose Version As Of Date is stored with a 2-digit year. | Clarified | PVS-104686 | 7.6 |
| Under multi-tenancy the Priority screen marks only the priority the tenant actually uses as default (the latest copied default), not also the Org priority it was copied from. | Changed | PVS-104871 | 7.6 |
| On Important Events the hamburger icon is replaced by an Export icon offering "Export as Configured" and "Export with PT Details". | Changed | PVS-105229 | 7.6 |
| The configuration export heads the new status column "Enabled"; the configuration screens keep the label "Status". | Changed | PVS-105268 | 7.6 |
| The Aggregate Field Configuration export from Control Panel uses the standard report name with no tenant ID in the file name. | Changed | PVS-105872 | 7.6 |
| In the Aggregate Field Configuration file, default fields (Actions, Product Name, SOC, PT, Categories and other workflow and text columns) cannot be switched off or renamed; an upload changing them is rejected with a message naming the field and column, and the Read Me lists what each field type allows. | Changed | PVS-105940 | 7.6 |
| PV Admin (CMT) carries 10 placeholder data mining variable configurations at Org and tenant level, so a tenant can add an OOB DMV variable without a DB insert (CMT can only edit existing APP_CONFIG rows). | Changed | PVS-106335 | 7.6 |

#### Regression hotspots
- CMT configuration snapshot sheet content and labels, where raw values, missing columns or non-UI labels recur across sheets (PVS-72167, PVS-73052, PVS-73244, PVS-73247).
- Configuration comparison and export robustness across versions and legacy data (PVS-73068, PVS-99573, PVS-102919).
- Product group save, update and sharing, especially across data sources and in the API (PVS-77989, PVS-80140, PVS-89251, PVS-96367).
- Features appearing missing because a system flag or APP_CONFIG entry was off or wrongly set (PVS-87822, PVS-94191, PVS-101832, PVS-103917).
- Configured labels not reaching secondary screens, messages or reports (PVS-99182, PVS-100873, PVS-96437).
- Cache or restart dependencies after configuration changes (PVS-96437, PVS-100958, PVS-99999, PVS-71188).
- Ad-Hoc dynamic field configuration (PVS-99228, PVS-99184, PVS-99182).
- Alert configuration import validation and scheduling (PVS-95473, PVS-96414, PVS-15097).
- Upgrade handling of OOB configuration values (PVS-94967, PVS-87922).
- Configuration export content and labels after upgrades, including business-rule criteria and legacy date formats (PVS-101932, PVS-104686, PVS-105268).

#### Data, DB & legacy-data notes
- Technical configuration lives in the APP_CONFIG table (PVD), replacing config.groovy and legacy tables; PVS code refreshes configs on PV Admin notification (PVS-46979). APP_CONFIG also holds PVS, PVR and PVCM application configs, replacing direct PVS Mart reads (PVS-42972).
- A new table in the PVS DB user makes ICR and drilldown UI labels configurable (PVS-18626); AGG_RPT_FIELD_MAPPING was created as a blank table for aggregate labels (PVS-35049).
- VW_ICR_RPT_FIELD_MAPPING fetches UI labels from PV Admin and PKG_MODULE_CASE_DETAILS reads labels via VW_CASE_DETAILS_FIELD_MAPPING; labels are resolved at run time so old alert data is unchanged (PVS-48009, PVS-48021).
- Device Model Number has no PVS DB or application-side changes and does not affect previously executed alerts (PVS-72124).
- Ad-Hoc field configuration has no DB or legacy impact, with a minor performance cost from dynamic page rendering (PVS-73937).
- Risk noted for label configuration: incorrect labels can lead to misreading field definitions and incorrect safety surveillance (PVS-48009, PVS-48021).
- 7.6 multi-tenancy adds tenant_id (default DEFAULT_TENANT_ID) with an index to about 120 tenant-scoped tables and makes unique constraints tenant-scoped; existing rows backfill to the default tenant (PVS-97133). OOB configuration management adds twelve overlay tables and columns on sixteen existing tables, additive only (PVS-97248).

---

### 📝 Audit & Activity Log

**Scope:** the admin Audit Log (listing, detail page, filters and export) that records every create, update, delete, login, export and email in PVS, and the per-alert and per-signal Activities log.
**Coverage:** 16 delivered stories · 0 7.6 stories · 57 behaviour-relevant bugs · releases v3.0–v7.2

#### How it works today
Every user and system action in PVS is written automatically to the Audit Log, which is always on, cannot be edited or deleted from the UI, and since 7.0 is protected against changes from the database backend as well. Administrators open the Audit Log listing, where each row shows Category, Entity, Entity Value, 'User Name (Full Name)' and 'Log Entry Date (<User Timezone>)', latest first, and filter by category, entity, entity value, date range and user. The Entity Value hyperlink opens the detail page, which lists only changed fields section by section with Old Value and New Value in UI labels and plain text. Changes made by the application without human intervention are logged under SYSTEM, while automated updates triggered by a user's action are grouped into that user's entry. Separately, each alert and signal keeps an Activities log of lifecycle changes, kept consistent with the Audit Log's user names; the Audit Log can be exported to Excel or PDF with a criteria page.

#### Capabilities and business rules

**Scope, access and immutability**
- The audit trail records all data modifications with timestamp, before/after values, user and function, logs failed authentications, is retained securely, cannot be edited and can be viewed and printed by administrators (PVS-1920, v3.1).
- All actions are audited automatically with date/time; audit logging is always enabled and there is no mechanism to disable, edit or delete it, including for administrators (PVS-32903, v6.1).
- Access to the Audit Log is restricted to administrators (PVS-32903, v6.1).
- The audit tables are immutable from the backend: role-based security on AUDIT_LOG and AUDIT_CHILD_LOG gives backend users view-only access and blocks UPDATE, INSERT, DELETE and TRUNCATE, for both fresh setups and upgrades and for legacy as well as new data (PVS-82248, v7.0).

**Listing, categories and entities**
- Each record carries a Category: Record Created, Record Updated, Record Deleted, Login Success or Login Failed (PVS-32903, v6.1); exports use Category 'Data Export' (PVS-43969, v6.1).
- The user column is labelled 'User Name (Full Name)' on the listing and detail pages, and exports show the user name exactly as displayed on the UI, including the full name (PVS-32903, PVS-46897, v6.1).
- Entity and Entity Value columns replace the Description field: Entity is a logical module group (e.g. Individual Case Alert, Aggregate Alert) and a filter dropdown, and Entity Value names the record and change (e.g. 'Signal: RMM') and links to the detail page (PVS-32903, v6.1).
- Entries are sorted latest first, and the same information appears on the detail page and in the export (PVS-32903, v6.1).
- All login attempts, successful and failed, are logged with IP address; the i icon on a login entry shows time zone, browser and operating system (PVS-32903, v6.1).
- The Application Name field and filter are removed; the detail header no longer shows ID, Entity (Module), Entity Id or Persisted Object Version (PVS-43967, v6.1).
- The Entity list excludes Default View and the generic Pin-Unpin and AdHoc entries, uses uppercase EVDAS and standard 'Adhoc' casing, and entity names follow '<Name>: <Value>' punctuation (PVS-53141, v6.1).
- There is no separate masterConfiguration entity; child alert audit entries carry a 'Template Configuration' section naming the Master Configuration and Configuration Template (PVS-46911, v6.1).
- Enabling or disabling Signal Workflow is logged under entity 'Signal Workflow', with workflow UI labels (Status, From State, Date without timestamp) in the details (PVS-50859, v6.1).
- Audit Log operations, like all loading operations in the application, are disabled while data is processing or loading (PVS-64947, v7.0).

**Detail page content and readability**
- The detail header shows User Name (Full Name), Entity, Entity Value, Category and Log Entry Date (<User Timezone>); the body shows Sub-Entity (section name, for alert configuration), Field Name (as shown in the application), Old Value (blank for a new entry) and New Value (PVS-43967, v6.1).
- Records are shown section-wise as on the configuration screen; multi-record sections appear as one record per section, and sections not configured (e.g. Reports, advanced) are not shown (PVS-43967, v6.1).
- Only fields whose value actually changed are displayed (PVS-43975, v6.1).
- JSON, XML, boolean, flag and list values are converted to plain text, no IDs are displayed, true/false and 1/0 are shown consistently, field names are the UI labels rather than backend variable names, and only labels enabled in the UI are used (PVS-43974, v6.1).
- Large text is displayed without ellipsis (PVS-43975, v6.1); values longer than 30 characters get a text-difference icon highlighting changes in green and the original in red (PVS-57935, v6.1).
- When user or group roles are added or modified, Old Value lists all roles held before the update (PVS-43974, v6.1).
- In SIAB environments the multi-substance field is labelled 'Is Multi-Substance' for signals and alert configurations (PVS-52006, v6.1).
- Email fields are labelled 'Email (PVS_USER)' for internal users and 'Email (External User address)' for external addresses, with no 'Null' on deletion, including for Actions and Meetings (PVS-49808, v6.1).
- Aggregate alert configuration details show a 'Data Mining Based on PT' field column reflecting the 'Data Mining Based on' dropdown (PVS-85971, v7.0).
- For product-assignment based hierarchy alerts, the master configuration audit shows 'Auto Assign' as the value of Assigned To and Share With (PVS-86764, v7.0).
- Adhoc observation audit entries show configurable fields once, under their configured labels as in Signal Management, without duplicate raw attribute JSON (PVS-100254, v7.1.2).
- The Schedule entry shows the alert's actual recurrence (e.g. Daily, End = Never); 'Run Once' appears only for a schedule saved with Repeat = None (PVS-102153, v7.6).
- ICR alert configuration details show 'Generate AI Proposed Disposition' and omit aggregate-only properties (Pvr Template Id, Three D Mining Runs, Ai Trend Analysis, Enable Distribution Data) (PVS-103001, v7.6).

**Dates, time zones and timestamps**
- All system-generated timestamps are stored in GMT and displayed in 12-hour AM/PM format with time zone, e.g. '09-Aug-2023 03:56 PM (GMT)'; the time zone is shown for every date field on the detail page (PVS-43975, v6.1).
- Log entry dates are shown in the user-preference time zone under the label 'Log Entry Date (<User Timezone>)', e.g. 'Log Entry Date (GMT -3:00)', on the listing column, detail page and export (PVS-19627, v5.6; PVS-32903, PVS-46947, PVS-37011, v6.1).
- Dates chosen by a user in the application (e.g. alert start date) are shown in the format selected there (e.g. 01-Jan-2020) without timestamp or time zone (PVS-43975, v6.1).
- Deletion entries show '(GMT)' next to Date Created wherever applicable (PVS-51952, v6.1).

**System versus user attribution**
- Changes made by the application without human intervention (e.g. scheduled alerts) are logged under the system user; auto-validation detected-date sync, undo-disposition field resets and signal memo auto-generation appear as System (PVS-43968, v6.1).
- Automated updates directly triggered by a user's update are logged under that user and grouped in the same entry; disposition, workflow state, due date and priority-driven due date updates each give a single entry under the performing user (PVS-43968, v6.1).
- System-generated Due Date entries are not shown separately for signal priority, due date or workflow changes (PVS-47005, v6.1).
- Auto Route disposition changes are logged against SYSTEM, consistent with the Activities tab and Review History (changed by PVS-47700 in v6.1; previously PVS-43968 listed auto-route among updates logged under the performing user).
- Alert configurations created by import carry the owner from the import file; their later scheduled runs show SYSTEM, as for normally scheduled alerts (PVS-59137, v6.1).
- Signal and alert Activities show the same system or user name as the Audit Log (PVS-43968, PVS-43970, v6.1).

**What is audited**
- All alert operations are audited: system flagging, category addition, action items, disposition (including bulk and undo) and assignment changes, workflow changes, comments, attachments, filters, exports, data analysis and report generation, attach/delink to signal, case reset and addition (PVS-43972, v6.1).
- Signal management activity is audited, including signal information updates, references, milestones, meetings, RMM, communications and Due In, as are all system configuration updates and all imports (PVS-43972, v6.1).
- Disposition changes on cases (ICR details, Case Details) and on PECs (Aggregate details) are captured (PVS-40944, v6.1).
- Actions applied by Business Rules (Disposition, Action, Justification, Auto Text for Routing, Categories) are captured, consistent with alert activity history (PVS-44903, v6.1).
- A mandatory reason for change is recorded for disposition change in signal or alert, priority change, signal due date update, undo disposition, case addition, alert deletion, signal deletion and unlinking cases/PECs from a signal (PVS-43971, v6.1).
- Justification is captured for every disposition change, even when it matches the previous one, for all alert types (PVS-47080, v6.1).
- Pin/unpin, adding or removing dashboard widgets and changing the default view are captured (PVS-43974, v6.1).
- Each imported record creates its own entry (e.g. 10 imported alerts give 10 alert configuration entries), with no special import entry (PVS-48086, v6.1).
- A failed report generation creates an entry recording the failure, and report generation entries show 'Generated By' (PVS-49047, PVS-44909, v6.1).
- Updating an advanced filter on an EVDAS alert creates an entry (PVS-89494, v7.0).
- Product Assignment records the Primary Assignee on creation and logs a change of primary assignee (PVS-87026, v7.0); Product Assignment import entries show a business Entity Value (no internal ID) in the header and user-friendly status values (PVS-49911, v6.1).
- Product Group updates are not logged in the PVS Audit Log because product groups are handled on the PVR side (PVS-44902, v6.1).
- Generating Assessment Charts from the Signal module does not create an Audit Log entry (PVS-60094, v6.1).
- Exporting PVS business configuration from PV Admin is read-only and writes no audit entries (PVS-94615, v7.1).

**Deletion entries**
- Deleting a signal creates one entry for the signal deletion, with no separate entries for its attached actions (PVS-48034, v6.1).
- Deleting an alert logs only deletion entries (no scheduler 'Record Updated'); the deleted entry shows the 'Date Range:' label, Owner, Share With User/Group and Assigned To (PVS-53090, v6.1).
- Deleting an adhoc alert, automatically or manually, is logged and sets the configuration's last-updated date (PVS-78983, v6.2.2).
- RMM and Communication deletion entries show Type, Country (if applicable), Description, File Name, Attachment/Reference link, Resp, Status, Due Date, Owner and Date Created, without the signal name (PVS-49822, v6.1).
- Attachment and reference updates show Old and New values for every edited field (Reference link, type, name), including RMM references, and deletions show the record data (PVS-48032, v6.1).
- Deleting an End of Review Milestone logs 'Record Deleted'; creating one logs 'Record Created' under Control Panel with the Disposition End of Review Milestone Configuration details (PVS-47719, v6.1).
- Dashboard 'Record Deleted' entries include Owner, Default Dashboard and Share With, as for Views (PVS-101902, v7.5).

**Export and email entries**
- Every export is audited with Category 'Data Export', Entity '<entity>: Export' (e.g. 'Individual Case Review: Export') and Entity Value '<source>: <report type>'; when the export has a criteria page all criteria appear on the detail page (PVS-43969, v6.1).
- This covers alert details, detection summary, case form, cumulative, activities, history, comments, signal reports, audit log, import configuration, product assignment, meetings, case detail, import logs, attachments and eRMR/line listing exports (PVS-43969, v6.1), plus Product Assignment export and import-log downloads (PVS-51355, v6.1) and Control Panel exports (PVS-51960, v6.1).
- Export entries include Filename where applicable, Format in lowercase and the file type (PDF, Excel or Word), and show both date and time of export (PVS-53135, PVS-44919, PVS-44910, v6.1); case History export entries include the export type (PVS-47075, v6.1).
- EVDAS Case Line Listing and eRMR export entries display the export data (PVS-55964, v6.1).
- Import logs for Product Group, Batch Lot and Import Configuration record File Name and Export Time (PVS-43969, v6.1).
- Emails sent from RMM/Communication and system-triggered signal memo emails (as System) are captured with the action and a delimited recipient list (PVS-43969, v6.1).

**Filtering**
- Filters appear in the order Category, Entity, Entity Value, From Date, To Date, User Name/Full Name; From/To Date use the user's time zone and User Name/Full Name matches either the username or the full name (PVS-43973, v6.1).
- Filters persist when navigating to other screens until manually reset; a Clear button resets all filters and refreshes the grid (PVS-43973, PVS-57935, v6.1).
- The Entity filter matches the exact value (PVS-87381, v7.0).
- Column-level filter values recorded in the Audit Log are comma separated (PVS-56013, v6.1).

**Audit Log export**
- Export has no entry limit; the export icon offers Excel 'Audit Log Details' (listing plus drill-down details and header information), Excel 'Audit Log Listing' and PDF 'Audit Log Listing' (PVS-43976, v6.1).
- The export reflects UI data at export time, honours the filters applied on screen, includes a criteria page before the log sheet, and uses non-merged cells to allow filtering and sorting (PVS-43976, PVS-43973, v6.1; PVS-19627, v5.6).
- The file is named Audit_Log_<YYYY-MON-DD_HHMM>GMT.xlsx (changed by PVS-43976 in v6.1; previously 'Audit log YYYY-MM-DD-HH-MM-SEC', PVS-19627).
- Login hover details (IP address, time zone, browser, OS) are exported in Entity Value (PVS-43976, PVS-49934, v6.1).
- The export carries the configured company logo (PVS-60896, v6.1) and a time zone description besides Run Date and Time (PVS-19627, v5.6).
- Time zone descriptions also appear in exports from ICR, Aggregate, Ad-hoc, EVDAS and Literature alert detail pages, Signal Tracker, signal reports, Meetings, Activities and Product Assignment (PVS-19627, v5.6).
- Export of a single audit record from the detail page to PDF, Excel or Word, named <Entity>_<timestamp GMT>(GMT) with a criteria page showing Report Generated By and Run Date and Time, is specified (PVS-47747, v7.2, Jira status Open).

**Alert and signal Activities log**
- The Activities log captures every change in an alert's life cycle: action type (reassignment, priority, workflow state, disposition, user group), action performed with comments or case numbers, performed by, triggering action and date/time, with a checkbox per action for multi-select (PVS-4, v3.0).
- An Undo records every reverted field (disposition, Due In/Due Date, Justification, Performed By, Last Disposition Date) in chronological order with Activity Type 'Undo Action'; the audit log holds the same undo details (PVS-43970, v6.1).
- When the system fills a signal's empty Share With field with the default 'All Users', the activity log records that change (PVS-27646, v6.1).
- All field updates made through the adhoc observation edit form are recorded in the Activity Log (PVS-99756, v7.1.3).
- Disposition changes in archived literature (Embase) alerts are recorded in the Activities tab, as for archived aggregate alerts (PVS-99991, v7.1.1).
- Every Assigned To change on an Embase alert article creates an Activities entry, including the first change with no prior history (PVS-101414, v7.1.2).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| Audit log exports and the Log Details screen show User Name exactly as on the UI, including the full name. | Clarified | PVS-46897 | 6.1 |
| Entity list excludes Default View and generic Pin-Unpin/AdHoc entries; EVDAS uppercase, 'Adhoc' casing standardised, '<Name>: <Value>' punctuation. | Changed | PVS-53141 | 6.1 |
| No separate masterConfiguration entity; child alert entries have a 'Template Configuration' section naming the Master Configuration and Configuration Template. | Changed | PVS-46911 | 6.1 |
| Signal Workflow enable/disable is logged under entity 'Signal Workflow' with workflow UI labels. | Changed | PVS-50859 | 6.1 |
| Operations on Audit Log data, and loading operations across the application, are disabled while data is processing/loading. | Changed | PVS-64947 | 7.0 |
| Values over 30 characters get a text-difference icon (changes green, original red); a Clear button resets all filters and refreshes the grid. | Changed | PVS-57935 | 6.1 |
| In SIAB environments the field is labelled 'Is Multi-Substance' for signals and alert configurations. | Changed | PVS-52006 | 6.1 |
| Email fields are labelled 'Email (PVS_USER)' for internal users and 'Email (External User address)' for external ones; no 'Null' on deletion. | Changed | PVS-49808 | 6.1 |
| Aggregate alert configuration details show a 'Data Mining Based on PT' column. | Changed | PVS-85971 | 7.0 |
| Product-assignment based hierarchy alerts show 'Auto Assign' for Assigned To and Share With in the master configuration audit. | Changed | PVS-86764 | 7.0 |
| Adhoc observation audit shows configurable fields once under their configured labels, without duplicate raw attribute JSON. | Clarified | PVS-100254 | 7.1.2 |
| The Schedule entry shows the actual recurrence (e.g. Daily, End = Never); 'Run Once' only for Repeat = None. Execution always followed the real recurrence. | Clarified | PVS-102153 | 7.6 |
| ICR alert configuration audit shows 'Generate AI Proposed Disposition' and omits aggregate-only properties. | Clarified | PVS-103001 | 7.6 |
| Entry timestamps are shown in the logged-in user's time zone in 12-hour AM/PM format, labelled 'Log Entry Date (<User Timezone>)' on column, detail page and export. | Changed | PVS-37011, PVS-46947 | 6.1 |
| Deletion entries show '(GMT)' next to Date Created wherever applicable. | Clarified | PVS-51952 | 6.1 |
| Auto Route disposition changes are recorded against SYSTEM, consistent with the Activities tab and Review History. | Clarified | PVS-47700 | 6.1 |
| System-generated Due Date entries are not shown for signal priority, due date or workflow changes. | Changed | PVS-47005 | 6.1 |
| Import-created alert configuration entries carry the owner from the import file; later scheduled runs show SYSTEM. | Clarified | PVS-59137 | 6.1 (no code change) |
| Exporting business configuration from PV Admin is read-only and writes no audit entries or disposition reordering. | Clarified | PVS-94615 | 7.1 |
| Disposition changes on cases (ICR details, Case Details) and PECs (Aggregate details) are captured. | Changed | PVS-40944 | 6.1 |
| Actions applied by Business Rules (Disposition, Action, Justification, Auto Text for Routing, Categories) are captured. | Changed | PVS-44903 | 6.1 |
| Justification is captured for every disposition change, even when unchanged from the previous one. | Changed | PVS-47080 | 6.1 |
| Each imported record creates its own audit entry; there is no special import entry. | Changed | PVS-48086 | 6.1 |
| A report generation failure creates an audit entry recording the failure. | Changed | PVS-49047 | 6.1 |
| Report generation entries show 'Generated By' and detail entries appear in logical sequence. | Changed | PVS-44909 | 6.1 |
| Updating an advanced filter on an EVDAS alert creates an audit entry. | Changed | PVS-89494 | 7.0 |
| Product Assignment records the Primary Assignee on creation and logs primary assignee changes. | Changed | PVS-87026 | 7.0 |
| Product Assignment import entries show a business Entity Value (no ID) in the header and user-friendly status. | Changed | PVS-49911 | 6.1 |
| Product Group updates are not logged in the PVS Audit Log (handled on the PVR side). | Changed | PVS-44902 | 6.1 |
| Generating Assessment Charts from the Signal module creates no Audit Log entry. | Changed | PVS-60094 | 6.1 |
| Deleting a signal creates a single entry, with no separate entries for its attached actions. | Changed | PVS-48034 | 6.1 |
| Deleting an alert logs only deletion entries; the entry shows 'Date Range:', Owner, Share With User/Group and Assigned To. | Changed | PVS-53090 | 6.1 |
| Deleting an adhoc alert (automatic or manual) is logged and updates the configuration's last-updated date. | Clarified | PVS-78983 | 6.2.2 |
| RMM/Communication deletion entries show Type, Country, Description, File Name, Attachment/Reference link, Resp, Status, Due Date, Owner, Date Created; no signal name. | Changed | PVS-49822 | 6.1 |
| Attachment/reference updates show Old and New values for all edited fields, including RMM references; deletions show the record data. | Changed | PVS-48032 | 6.1 |
| Deleting an End of Review Milestone logs 'Record Deleted'; creation logs 'Record Created' under Control Panel with the milestone configuration. | Changed | PVS-47719 | 6.1 |
| Dashboard 'Record Deleted' entries include Owner, Default Dashboard and Share With. | Changed | PVS-101902 | 7.5 |
| Export entries include the file type (PDF, Excel or Word) for all alert type exports. | Changed | PVS-44919 | 6.1 |
| Export entries show both date and time of export. | Changed | PVS-44910 | 6.1 |
| Export entries include Filename where applicable, Format in lowercase and criteria sheet information. | Changed | PVS-53135 | 6.1 |
| Case History export entries include the export type. | Changed | PVS-47075 | 6.1 |
| EVDAS Case Line Listing and eRMR export entries display the export data. | Changed | PVS-55964 | 6.1 |
| Product Assignment exports and import-log downloads are audited. | Changed | PVS-51355 | 6.1 |
| Control Panel exports are audited. | Changed | PVS-51960 | 6.1 |
| The Entity filter uses exact-value matching (ruled intended in 7.0). | Changed | PVS-87381 | 7.0 |
| Column-level filter values in the Audit Log are comma separated. | Changed | PVS-56013 | 6.1 |
| Audit Log details export for Login entries includes IP address and browser information. | Changed | PVS-49934 | 6.1 |
| Audit Log export uses the configured company logo. | Changed | PVS-60896 | 6.1 |
| When the system sets a signal's empty Share With to 'All Users', the activity log records it. | Changed | PVS-27646 | 6.1 |
| All adhoc observation edit-form field updates are recorded in the Activity Log. | Clarified | PVS-99756 | 7.1.3 |
| Disposition changes in archived Embase alerts are recorded in the Activities tab. | Clarified | PVS-99991 | 7.1.1 |
| Every Assigned To change on an Embase alert article creates an Activities entry, including the first. | Clarified | PVS-101414 | 7.1.2 |
| Generate AI actions are audited under the entities "Individual Case Review: AI Proposed Disposition" and "Aggregate Review: AI Narrative Summary", which show in the Audit Log Entity column and filter. | Changed | PVS-104154 | 7.6 |
| Switching tenant creates an Audit Log entry. | Changed | PVS-104288 | 7.6 |
| "Login Success" is recorded in the Audit Log of the tenant the user logged into, and tenant-switch entries carry browser, IP address and device details. | Changed | PVS-105497 | 7.6 |
| Export and re-upload of the Aggregate Field Configuration file are audited under "Control Panel: Aggregate Field Configuration", which is available in the Audit Log Entity dropdown. | Changed | PVS-105873 | 7.6 |

#### Regression hotspots
- Export audit entries missing file type, format, time, criteria or export data (PVS-44919, PVS-44910, PVS-53135, PVS-55964).
- Exports and imports from particular screens not producing entries or showing internal IDs (PVS-51355, PVS-51960, PVS-48086, PVS-49911).
- Deletion entries that were duplicated, extra or incomplete (PVS-48034, PVS-53090, PVS-49822, PVS-101902).
- SYSTEM versus user attribution of automated changes (PVS-47700, PVS-47005, PVS-59137, PVS-94615).
- Detail page field labels and raw or non-applicable properties (PVS-52006, PVS-100254, PVS-103001, PVS-85971).
- Activities log gaps for adhoc and literature (Embase) alerts (PVS-99756, PVS-99991, PVS-101414, PVS-27646).
- Time zone and timestamp display (PVS-37011, PVS-46947, PVS-51952, PVS-102153).
- Entity list and filter behaviour (PVS-53141, PVS-87381, PVS-46911, PVS-50859).
- Multi-tenant audit entries for login and tenant switching, and entity names for new AI and configuration actions (7.6 testing) (PVS-104288, PVS-105497, PVS-104154, PVS-105873).

#### Data, DB & legacy-data notes
- Audit immutability is enforced by role-based security on AUDIT_LOG and AUDIT_CHILD_LOG in the PVS WEBAPP schema and applies to legacy as well as new rows (PVS-82248).
- All system-generated timestamps are stored in GMT; audit entries are grouped by transaction and created in the same transaction as the DB save, so an audit failure affects the functional save (PVS-43975).
- The 6.1 audit overhaul was delivered through a redesigned audit log plugin with no DB changes (PVS-32903, PVS-43967, PVS-43974); filter values persist through session storage (PVS-43973).
- Audit Log export has no entry limit and is verified beyond 50,000 entries (PVS-43976).

---

### ⚡ Performance & Technical Infra

**Scope:** the non-functional side of PVS: supported platforms and databases, load balancing and scalability, timestamp storage, the alert execution framework with system health prechecks, performance benchmarks, and the 7.0 technical upgrade.
**Coverage:** 16 delivered stories (11 Closed, 5 with fixVersion ≤ 7.2 still open in Jira) · 4 7.6 stories · 7 behaviour-relevant bugs · releases v1.0–v7.2

#### How it works today
PVS runs as a web application on one or more application servers behind a load balancer, so a server going down does not interrupt users, and capacity grows by adding servers. The 7.0 technical upgrade moved the web application database from Oracle to AWS Aurora PostgreSQL, moved the aggregate framework to S3 and upgraded the Grails, Java, JavaScript and Angular layers without functional change. All timestamps are stored in GMT and converted to the user's time zone only when displayed. Alert execution is protected by a pre-check service whose results appear on the System Health widget, failed alerts can resume from the point of failure, and re-executed alerts move their previous results into archive tables. Each major release is benchmarked for review with 500 rows per page, parallel and hierarchy alert execution, page loads and exports.

#### Capabilities and business rules

**Platforms, database and deployment**
- The application supports Windows and Mac OS (PVS-284, v1.0).
- PVS is compatible with an Oracle 19c backend across the System Dashboard, alert configuration and review (Qualitative, Quantitative, EVDAS, Literature, FAERS), alert execution, case drilldown, ICSR view and business rule auto flagging (PVS-11828, v5.4).
- The 7.0 upgrades (Grails, JavaScript, jQuery, common CSS, Angular for aggregate details, ICR, ad hoc aggregate, ADMC and case series, FAERS alert architecture, PVR-PVS consolidation, Oracle to AWS Aurora/PostgreSQL, aggregate framework on S3, dynamic drilldown) carry no functional change (PVS-79044, v7.0).
- Every table in the PVS schema has a primary key enforcing uniqueness (PVS-79044, v7.0).
- Cloud data mining data in S3 is encrypted at rest, including backups; keys are auto-generated at installation, held in AWS Secrets Manager and retrieved in real time, and access is controlled by IAM roles and KMS policies (PVS-79044, v7.0).
- The PVS and PVR base URLs redirect automatically to the application welcome page (/signal, /reports) instead of exposing a Tomcat default 404 (PVS-97422, v7.0.1.4/v7.1.1).

**Load balancing and scalability**
- PVS runs behind a load balancer with more than one backend server, covering session management, alert execution on multiple servers, output file access, user distribution, caching, notifications and failover, without sticky sessions; a server going down does not affect application behaviour or the user's work (PVS-2798, v4.0).
- The system scales to more users through additional servers, and user activity history is kept for both enabled and disabled users (PVS-49092, v6.1).

**Timestamps**
- All timestamps are captured and stored in GMT in a standard format, consistently across all backend tables and synchronised with official GMT; conversion to the user's time zone happens dynamically at the application layer without altering stored values (PVS-49091, v6.2).

**Alert execution framework and system health**
- A System Health widget, available only to users with the System Health Check Widget role, shows prechecks with Entity/Module, Status and Status Description, grouped by DB connections, DB checks/memory, Safety/FAERS/EVDAS/VigiBase/VAERS DB, URLs, directories and integrated modules (PVS-26488, v6.0).
- The pre-check service runs every 5 minutes (configurable), and its checks can be used as alert precheck criteria (PVS-26488, v6.0).
- When a pre-check fails an email goes to the distribution list and is not repeated until a new pre-check fails; no success email is sent (PVS-26488, v6.0).
- Alert failures log component-level error detail, alert progress shows a detailed breakdown, a resumed alert uses persisted data to continue from the point of failure, and a notification is raised when a dependent service is down (PVS-26488, v6.0).
- On re-execution, the previous Qualitative, Quantitative and EVDAS alert data moves from the base alert execution result tables to separate archived tables (PVS-8174, v4.7).
- Backend DB connection problems (expired password, locked user) show a user-friendly error message, and pooled and new connections are pre-checked (PVS-17239, v6.1).
- Write operations (comments, attachments, categories) are blocked when the Web App schema account is locked or its password has expired (PVS-56902, v6.1).
- Alerts must not be executed while the PVD initial ETL is running, because the ETL can enable parallel mode on tables and concurrent alert queries then exhaust CPU (PVS-87156).

**Performance benchmarks**
- All review activities work with 'Show 500 entries' without crashes, large exports complete in reasonable time, and alert execution is optimised including cases with very large CLOB data such as batch and narrative (PVS-27630, v6.0).
- Response time is optimised for view alert, alert review, alert detail, import configuration and archived alert pages, import assignments and case series generation (PVS-27630, v6.0).
- Alert execution stays within acceptable time with multi-ingredient products, with all additional score and count fields enabled, and with multiple simultaneous executions, standalone or master-child (PVS-49016, v6.1).
- The alert detail page loads acceptably with substantial attachments, comments, action items and categories, as does a signal summary with extensive linked data; grid sorting, Select Users filtering, all exports including narrative export, and case addition stay within acceptable time (PVS-49016, v6.1).
- Benchmark, load, stress, endurance and breakpoint tests are part of the test strategy, and 'Show 500 Entries' has no negative impact on pagination, export, sorting, column filtering, quick disposition filter, product filtering, view switching, or single and bulk disposition, comment, category and assignment updates (PVS-65831, v7.0).
- Whole-database hierarchy alert execution with product roll-up, and caching of counts and scores from overall data mining, complete within acceptable time; benchmarks cover an FDA use case (hierarchy alerts with product rollup, secondary assignment, alert groups) and an EMA use case (alert groups, alert grouping, custom columns, dynamic drill-down) (PVS-65831, v7.0).

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-1899 · 6.5 · Open: compliance with the FDA approved technologies list.
- PVS-5216 · 5.4.2 · Ready for BQA Testing: page-load benchmarks of login 3s, dashboard 5s, listing, Qualitative, EVDAS, Signal Summary and Adhoc 3s, Quantitative, Literature and FAERS 5s, case drilldown 8-20s by case count, ICSR open 3s and filtering 5-7s.
- PVS-5217 · 6.5 · Open: alert execution time benchmarks by DB size (<50K, <200K, <900K cases) for Qualitative, Quantitative and EVDAS alerts with and without business rules.
- PVS-8296 · 6.5 · Ready for Code Review: Internet Explorer 11+ support for all features without extra configuration, with performance equivalent to Chrome.
- PVS-48943 · 7.2 · Open: moving case/PII data out of the PVS web app schema into PVS DB/PVD to ease PII encryption maintenance.

#### 7.6 — in progress (scope may change)
- Multi-tenant platform performance to comply with the RxLogix Safety Platform (RSP) 7.5 System Performance Benchmark Report, including a baseline run and validation with multiple tenants and 300 concurrent users [Development in Progress] (PVS-97345).
- Investigation of production server memory utilisation above 85% that triggered memory saturation alerts, tagged fixVersion 7.x [Open] (PVS-102546).
- Grails framework upgrade from 6.2.3 to 7.2.3 (Spring Boot 3.x, Spring Framework 6.x, Jakarta EE 10, javax.* to jakarta.* migration) across all apps including PVS; all REST APIs, GSP views, controllers and GORM queries are to behave identically, SAML auto-provisioning is enabled (autoCreate.active=true) so SSO users are created on first login, and there is no schema change [Ready for Code Review] (PVS-99687).
- Java runtime upgrade to Java 21 for PVS and its associated services, with no end-user functional change; outbound TLS is pinned to TLSv1.3 and TLSv1.2 [Ready for Code Review] (PVS-99809).
- Aurora PostgreSQL engine upgrade to 17.9, transparent to the application; custom RDS parameter groups and extensions (pg_trgm, pgcrypto) are to be checked for PG 17, and existing Liquibase changelogs run unchanged [Demo Complete] (PVS-103718).

#### Behaviour changed or clarified by bug fixes
| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| **Deployment:** PVS/PVR base URLs redirect to /signal and /reports; no Tomcat default 404 | Changed | PVS-97422 | 7.0.1.4; 7.1.1 |
| **DB connectivity:** expired DB password or locked user produces a user-friendly error; pooled and new connections are pre-checked | Changed | PVS-17239 | 6.1 |
| **DB connectivity:** comments, attachments and categories cannot be written while the Web App schema account is locked or its password expired | Changed | PVS-56902 | 6.1 |
| **Execution and ETL:** alerts must not run during the PVD initial ETL, whose parallel table mode makes concurrent alert queries exhaust CPU | Clarified | PVS-87156 | - |
| Hierarchy alert execution keeps EBGM scores in memory only for the child alert being processed and releases them afterwards; the earlier hierarchy-wide cache could hold about 12 to 13 GB of heap and slowed the application. | Clarified | PVS-101657 | 7.1.4 |
| Aggregate alerts that use the PRR_ROR module need port 6365 open between PVS and the PRR_ROR service; the requirement was missing from the SCMP document. | Clarified | PVS-102020 | 7.6 |
| From 7.x the Case Details table is no longer populated (hook removal); slow Case Details opening is addressed by enabling "Enable Hints for Case Details Queries" at the Safety Source level. | Clarified | PVS-105362 | n/a (reported 7.1.1) |

#### Regression hotspots
- Backend DB account state (expired password, locked account) reaching the UI or still allowing writes (PVS-17239, PVS-56902).
- Server load when alerts run concurrently with the PVD initial ETL (PVS-87156).
- Deployment context configuration of the PVS and PVR URLs (PVS-97422).
- Heap memory under large workloads: hierarchy alerts holding EBGM scores for the whole hierarchy, and very large ad hoc ICR runs loading full result sets (PVS-101657, PVS-105768).

#### Data, DB & legacy-data notes
- The web application DB was migrated from Oracle to Postgres, changing datatypes, with booleans stored as TRUE/FALSE instead of 1/0; DB code in every component changed to support AWS execution, and cloud-executed alert times are standardised regardless of volume (PVS-79044).
- Aggregate drilldown stores display data in a table instead of returning a cursor (PVS-27630).
- Execution progress, error logging and resumption use pvs_alert_metadata_master and pvs_alert_exec_status, and prechecks are stored in pvs_system_prechecks and pvs_tablespace_prechecks (PVS-26488).
- With DBTIMEZONE set to UTC no storage changes are needed for GMT, and conversion happens at fetch time (PVS-49091).
- PVS-103658 (7.6) adds TENANT_ID to MAIL_OAUTH_TOKEN through MT_INITIAL_CHANGELOG (existing rows get the Org tenant, unique key moves from NAME to TENANT_ID) and five APP_CONFIG rows; PVS-99687 and PVS-99809 state no schema change (PVS-103658, PVS-99687, PVS-99809).

---

### 🔗 Other / Cross-cutting

**Scope:** application-wide UI and behaviour conventions that are not owned by one functional module: grids and columns, advanced filters and dropdowns, naming and navigation, date and time formats, validation and error messages, buttons and notifications, policy links, and the 6.1 removal of unused features.
**Coverage:** 27 delivered stories (19 Closed or otherwise completed, 8 tagged to a delivered release but still open in Jira) · 3 7.6 stories · 9 behaviour-relevant bugs · releases 1.0–7.0 (bug fixes to 7.1.1)

#### How it works today
Review grids across PVS share one set of behaviours: users re-arrange and pick columns into a saved view, the leading columns stay frozen while scrolling horizontally, a row can be expanded into a Secondary View of extra fields, saved advanced filters combine criteria with AND/OR, and the Show Entries control pages lists in steps from 25 to 500. Screen names follow the 5.0 terminology (Aggregate Review, Individual Case Review, Alert Setup, Alerts, Signal, Analysis, Events), dropdown values are sorted alphabetically, and column and advanced filter searches are case-insensitive. Dates show as DD-MMM-YYYY and timestamps use a 12-hour AM/PM format on every screen. Invalid input is rejected with a standard set of user-friendly messages, a clicked button freezes the page until its operation finishes, and warning and failure notifications stay visible for 10 seconds with a close icon. In 6.1 a set of unused features was removed from the application, and the Settings menu has carried a 'Privacy & Security' section with policy links since 7.0.

#### Capabilities and business rules

**UI conventions, naming and navigation**
- Screens follow common UI guidelines: consistent fonts, colour scheme and line spacing, with pagination on all tables (PVS-264, v1.0).
- 5.0 terminology: Quantitative is 'Aggregate Review', Qualitative is 'Individual Case Review', On Demand is 'Adhoc', Alert Configuration is 'Alert Setup', Triggered Alerts is 'Alerts', Signal Management is 'Signal', Data Analysis is 'Analysis' (including Reporting) and Tasks & Calendar is 'Events', across the application and reports (PVS-10924, v5.0).
- The ad-hoc alert was renamed again in 7.0 to 'Adhoc Observation' in menus, breadcrumbs, widgets, exports, audit log and email subjects (PVS-70335, v7.0).
- The Dashboard menu option is removed and the dashboard is opened from the PV Signal logo; inner pages carry breadcrumbs; 'Choose a Query' is 'Query' and 'Choose a Report Template' is 'Report Template' (PVS-10924, v5.0).
- The alert details grid uses a pulldown menu with pin/unpin options instead of icons (PVS-10924, v5.0).
- When iROR is enabled, ROR is labelled iROR everywhere it appears, including previous periods, trend chart, advanced filters, business rules, reports and validated observations (PVS-10924, v5.0).
- Aggregate alerts show a tooltip with the full SOC name on abbreviated SOC values; alert details give more grid space, with dates removed from quantitative column headers and a narrower category column (PVS-10924, v5.0).
- Archived alerts show a breadcrumb 'Alert type : Archived alert : Alert Name: Date Range' for all alert types (PVS-14930, v5.5).
- Case series drilldown is titled 'Data Source Name - Case Series (POI: EOI)' and case details 'Data Source Name - Case Number: XX' (PVS-14930, v5.5).
- Hovering a label in the alert details section of aggregate (all data sources), ICR, EVDAS, Literature and Ad-hoc alerts shows an info icon; clicking it opens a help popup whose text the client can update (PVS-14930, v5.5).
- Settings has a 'Privacy & Security' section, available to all roles, with Privacy Policy (opens the RxLogix website in a new tab), End User Data Management Policy and Cookie Policy (open in the same tab), with no re-authentication (PVS-77946, v7.0).
- Leaving a page with modified form values triggers the browser's unsaved-changes confirmation, by design (PVS-77072, v7.0).
- Data Analysis 'New file analysis' was corrected to open without a server error (PVS-1445, v3.0).

**Date and time formats**
- Dates on all screens other than Activities and Audit Log use DD-MMM-YYYY (PVS-5285, v4.1).
- Timestamps use one 12-hour format with AM/PM on all screens (changed by PVS-32766 in v6.1; previously Activities used DD-MMM-YYYY HH24:MM:SS and Audit Log DD-MMM-YYYY HH:MM:SS AM/PM, PVS-5285, v4.1).

**Grids and columns**
- The grid bar shows actions as icons with hover help; headers are frozen, column widths are not fixed, and grids avoid borders, shading, extra whitespace and word breaks, with consistent CSS fonts and a stable row height on hover (PVS-1631, v3.1). The bulk update icon among them was later removed (PVS-3582, v4.0).
- Leading columns stay frozen on horizontal scroll: up to Case Number on Qualitative, up to PT on Quantitative and EVDAS, and up to the Event/Name column on Adhoc alert details; browser zoom and scroll cause no distortion (PVS-1930, v4.0).
- Con Med, Suspect Products and PT List on Qualitative have a maximum column width with an icon to show the long text (PVS-1930, v4.0).
- Review grid padding on Qualitative, Quantitative, EVDAS and Ad-Hoc alert details is reduced so more rows fit on screen (PVS-3597, v4.0).
- Columns can be re-arranged on the Qualitative, Quantitative, EVDAS, Literature, Signal Management listing and Adhoc review grids; users pick any columns from the predefined list as the Primary/Default view, drag them anywhere, and save and retrieve the view; sorting, filtering and export follow the arranged layout (PVS-2023, v4.0).
- Show Entries offers 25, 50, 100, 200 and 500 only (no 'All') on ICR, Aggregate, EVDAS and Literature review screens (standard and adhoc), Signal Summary and Import Configuration (PVS-44894, v6.1/5.6.3.2).
- The product browser widens dynamically with the number of dictionary columns (standard size for ingredient, family, product and trade name) wherever it is used, including Safety DB, FAERS and EVDAS (PVS-9055, v4.7).

**Secondary View**
- Secondary View (from PVCM) is available for all alert types: it appears in the column selector next to Selected Fields, any column can be added to it, and clicking a row on the alert detail page expands it to show the Secondary View fields (PVS-85350, v7.0).
- The Secondary View definition is saved with the view and refreshes by that definition when moving between alerts and views (PVS-85350, v7.0).
- Drilldown and column re-arranging work for Secondary View columns; sorting and filtering do not, and Secondary View data is not included in exports (PVS-85350, v7.0).
- Secondary View can be disabled per alert type, which hides it from that type's column selector; field orientation (row-wise or column-wise) for the expanded row is configurable (PVS-85350, v7.0).

**Advanced filters and dropdowns**
- A grid-bar dropdown lists the configured predefined filters alphabetically, and Add Filter opens a popup with Filter Name (mandatory), Description, a field dropdown of all grid columns, an operator dropdown and a multi-select of distinct values (PVS-3593, v4.0).
- Operators: Equals, Not Equals, Contains, Does not contain, Starts with, Does not Start With, Ends With, Does not End with, Is Empty, Is not Empty (PVS-3593, v4.0).
- Multiple criteria combine with AND/OR; a filter can be saved or applied without saving and edited with the pencil icon; creating or modifying a filter is audit-logged (PVS-3593, v4.0).
- Dropdown values are sorted alphabetically in signal management, ad-hoc alert, alert configuration, alert review, user and role management and configuration screens (PVS-12526, v5.2).
- Column-level and advanced filter searches are case-insensitive, and column-level filters use the contains operator except Listedness, Serious and numeric fields (PVS-12526, v5.2).

**Validation, errors and notifications**
- Every validation failure rejects the input with a user-friendly message from a defined table (PVS-47979, v6.1).
- Login failure shows 'Sorry, we were not able to find a user with that username and password.' ('Invalid username or password.' under SSO) (PVS-47979, v6.1).
- Missing mandatory fields show 'Please provide information for all the mandatory fields which are marked with an asterisk (*)' on every screen (PVS-47979, PVS-52892, v6.1).
- Length limits: reference name and signal name up to 255 characters; reference link fields (My Links, Signal References, RMM & Communication) up to 4000 characters (PVS-47979, PVS-52861, v6.1).
- Other standard messages: 'Justification is mandatory' for a missing justification on disposition change or undo, 'Fill in the View Name correctly', 'File Name field is mandatory' on Case Form, 'Entered email address is not valid.' (PVS-47979, v6.1).
- Upload buttons (Add Users, attachments) stay disabled until a file is selected; the login page shows the Security and Privacy Policy link only when a URL is configured; page errors have a close icon (PVS-52861, v6.1).
- After a button is clicked it is disabled and the page is frozen, with other buttons disabled, until the operation completes (PVS-60189, v6.1).
- Warning and Failure notifications stay visible for 10 seconds by default and have a close (x) icon; a loading indicator shows while case series data is processed (PVS-97142, v7.1.1).
- Delete buttons are labelled 'Delete' (or 'Unscheduled & Delete'), red, with a trash-can icon on alert, signal and import screens (PVS-41863, v6.1).

**Features removed in 6.1**
- Calendar widget options Create Individual Alert, Create Aggregate Alert, Create Signal, Create Action and Save as iCalendar are removed (PVS-54684, v6.1).
- 'Include Medically Confirmed Cases' is removed from ICR configuration, the alert criteria page and alert export, without impact on existing schedules, configurations or import alert (PVS-54684, v6.1).
- The '% Increase from Prev Period' operator is removed from business rule configuration, and first-time rule and action creation are removed from business rules (PVS-54684, PVS-57996, v6.1).
- New signals cannot be created from business rules; only existing signals can be attached (PVS-54684, v6.1).
- The Dev user and Signal Dashboard roles are removed from user, group and role management and import user (PVS-54684, v6.1).
- 'ICSR by Case Characteristics' is supported only for EVDAS; other data sources show 'ICSRs by Case Characteristics report is supported only for the EVDAS data source.' (PVS-54684, v6.1).
- Flags are removed from the review screen but kept as an advanced filter option (PVS-54684, v6.1).
- Save Case Series is removed from drill-down, aggregate alert case series and the signal Validated Observation tab, and Report / New Analysis / View All Analysis from the alert listing (changed by PVS-54684 in v6.1; previously Save Case Series on count click could be disabled by configuration and was enabled by default, PVS-14930, v5.5).
- Checkbox columns are removed from the Action Item list (PVS-54684, v6.1).
- Ad-hoc alerts have no Priority: with Adhoc Run checked, priority is disabled with '--Select One--' auto-selected, and the criteria page and export do not show it (PVS-54684, v6.1).
- The Approval Required option is removed from workflow configuration, and Add Case is removed from Archived Alerts for all alert types (PVS-54684, v6.1).
- Safety and FAERS sub-options under the Aggregate Alert menu in the signal Linked Configuration section are removed (PVS-54684, v6.1).
- Status widgets (Aggregate Products By Status, Individual Case Products By Status, Individual Case Review by Status, Ad-hoc Review By Status, Aggregate Review By Status, Alert By Due Date) move to the optional widget section and are hidden by default; upgrades keep existing widget placement (PVS-57996, v6.1).
- Default dashboard order: Alerts, My Links, Signals, Top 50 Actions, System Health Widget (if enabled), Calendar (PVS-57996, v6.1).
- The Event Details hyperlink is removed from PT/SMQ/Event Group names for all alert types including Adhoc, and from Action item and Signal screens (PVS-57996, v6.1).
- Drug Classification is removed from alert configuration and the settings menu, and Action Template configuration from settings (PVS-57996, v6.1).
- Signal assessment charts are off by default in an OOB setup and can be enabled from the control panel (PVS-57996, v6.1).
- The alert deletion option in alert administration is disabled (PVS-57996, v6.1).
- Existing schedules, imports and configurations are unaffected, and the removed options are not logged in the audit log (PVS-57996, v6.1).

**Other delivered usability items**
- Using 'Share' from the review screen Action column does not change the alert configuration's 'Share With' option (PVS-14930, v5.5).
- Signals linked to each other are linked bi-directionally: if Signal 1 links Signal 2, Signal 2 lists Signal 1 under linked signals (PVS-14930, v5.5).
- Locked date and Receipt date can be sorted in ICR alerts, and meeting owner and attendees can be updated after the meeting has taken place (PVS-14930, v5.5).
- PVS-21103 (v5.5, TS Post-Approved and Archival) carries the PV Signal standard IQ for installation and post-installation validation; PVS-74426 (v7.0, Done) is the container story for 7.0 bug fixes.

**Tagged to a delivered release but still open in Jira (not confirmed live)**
- PVS-1905, fixVersion 6.5, Development in Progress: Section 508 (1194.21 a/c/d) keyboard operation of all functions with logical tab order, visible focus and text alternatives.
- PVS-2218, fixVersion 6.5, Open: pages free of W3C F70 markup errors; assistive-technology content must not rely on display:none or aria-hidden.
- PVS-2718, fixVersion 6.5, Open: grids use full screen height for rows and truncate long-text columns with an icon to show the rest.
- PVS-3221, fixVersion 6.5, Open: sorting grids by colour.
- PVS-7545, fixVersion 6.5, Open: full-text tooltips for abbreviated column headers (SOC, PT, New Count/Cum Count), abbreviated SOC values and all icons on Alert Review screens.
- PVS-8553, fixVersion 6.5, Open: easier Date Selection box (client request CEL-28).
- PVS-19496, fixVersion v1.0, Open: placeholder titled 'Test' with no content.
- PVS-54193, fixVersion 6.5, Open: warning before delete operations (alert widget removal, attachments in ICR/case series/case details, PEC/Event details, ad-hoc and literature alerts, product assignment).

#### 7.6 — in progress (scope may change)
- Row-level grouping on all Angular grids for latest and archived alerts: Sorting renamed 'Sort & Group', up to two grouping levels, a fixed grey first column headed 'Group', a highlighted grouping icon and a cross icon to remove grouping; group counts respect active filters [BQA Test In-Progress] (PVS-98749).
- Health Authority Product Browser clean-up ('OTC?' becomes 'OTC', consistent spacing), and product and event dictionaries show the 'Selected' section only for hierarchies with a selection [BQA Test In-Progress] (PVS-98944).
- Adhoc ICR Alerts screen re-implemented in Angular with full functional parity (grid, columns, sorting, filters, Saved Views, case navigation, RBAC), replacing the GSP SingleOnDemandAlertController with the SingleOnDemandAlertRestController JSON API [BQA Test In-Progress] (PVS-101413).

**Descoped from 7.6 (moved to Backlog after 3-Sep-2026)**
- PVS Self Guided Tour on the Live UI, now Backlog; not 7.6 scope (PVS-101311).

**Moved out of 7.6 after 30-Sep-2026** (no longer 7.6 scope; kept here for traceability)
- Pending Review Articles & Comments Enhancements for Literature Alerts → Backlog (PVS-97500).
- Literature Alerts Migration to Angular → Backlog (PVS-101803).
- Signal Management Screens Migration to Angular for supporting PVOne.AI → Backlog (PVS-103299).

#### Behaviour changed or clarified by bug fixes

| Current behaviour (rule) | Type | Bug | Fixed in |
|---|---|---|---|
| **UI conventions:** Leaving a page with modified form values shows the browser's unsaved-changes confirmation; this is by design. | Clarified | PVS-77072 | 7.0 (no change) |
| **Date and time:** Timestamps are displayed in one 12-hour format with AM/PM on all PV Signal screens. | Changed | PVS-32766 | 6.1 |
| **Grids:** Show Entries offers 25, 50, 100, 200 and 500 only (no 'All') on ICR, Aggregate, EVDAS and Literature review screens (standard and adhoc), Signal Summary and Import Configuration. | Changed | PVS-44894 | 6.1; 5.6.3.2 |
| **Validation:** The mandatory-field error is 'Please provide information for all the mandatory fields which are marked with an asterisk (*)' on every screen. | Changed | PVS-52892 | 6.1 |
| **Validation:** Reference link fields (My Links, Signal References, RMM & Communication) accept up to 4000 characters; Upload buttons stay disabled until a file is selected; the login page shows the Security and Privacy Policy link only when a URL is configured; page errors have a close icon. | Changed | PVS-52861 | 6.1 |
| **Buttons:** A clicked button is disabled and the page frozen, with other buttons disabled, until the operation completes. | Changed | PVS-60189 | 6.1 |
| **Buttons:** Delete buttons read 'Delete' (or 'Unscheduled & Delete'), are red and carry a trash-can icon on alert, signal and import screens. | Changed | PVS-41863 | 6.1 |
| **Notifications:** Warning and Failure notifications stay 10 seconds by default with a close (x) icon, and a loading indicator shows while case series data is processed. | Changed | PVS-97142 | 7.1.1 |
| The page-load buffering icon on Angular screens shows as soon as loading starts, not after Angular finishes bootstrapping. | Changed | PVS-104722 | 7.6 |

#### Regression hotspots
- Screens formatting the same element independently, leaving timestamps, delete buttons and mandatory-field messages inconsistent across the application (PVS-32766, PVS-41863, PVS-52892).
- Input validation, control-state and paging rules raised as 6.1 requirement bugs: length limits, Upload button state, double submit and Show Entries options (PVS-52861, PVS-60189, PVS-44894).
- Transient UI feedback: notifications disappearing too fast and navigation prompts raised as defects (PVS-97142, PVS-77072).

#### Data, DB & legacy-data notes
- The NOT NULL constraint was removed from PRIORITY_ID on RCONFIG and EVDASCONFIG so ad-hoc runs can save a null priority (PVS-54684, v6.1).
- The 6.1 feature clean-up was delivered by a migration in the Web-App schema, with no DB code impact (PVS-57996, v6.1).
- Views created before 7.0 are migrated to a new JSON structure that supports dynamic containers, secondary fields and field orientation; the legacy upgrade is expected to take 30 minutes to 1 hour per client (PVS-85350, v7.0).
- The policy pages are static and have no legacy-data impact (PVS-77946, v7.0).

---

<!-- KB3-MK · PV Signal Knowledge Base v3 · compiled by Mohammad Kaif · section 4 · id KB3-MK-04Nov2026-0592C5681A12 -->

## 4. Key Business Logic Rules

These are cross-module rules: each one governs behaviour in more than one screen or module. Part A re-checks the 34 rules v2 carried against the Jira data as of 04-Nov-2026. Part B adds rules that v2 did not have, taken from delivered stories and from bug fixes that changed or settled behaviour. Module sections hold the detail; the keys here point to the governing story or bug.

**Status values used in Part A**

- **Holds**: confirmed by a Closed story or a fixed bug on a delivered release.
- **Holds, corrected**: the rule is live, but v2 worded it wrongly; the corrected wording is given.
- **Not confirmed live**: the governing story carries 6.5 or 7.2, which are parking versions (marked released in Jira, but none of their stories is closed), so the behaviour is specified, not confirmed in a delivered build.
- **7.6 in progress**: the governing story is tagged 7.6, which is not released; scope can still change.
- **Planned**: the story carries 7.7, 8.0 or 9.0.
- **Descoped / wrong**: the stories v2 relied on moved to Backlog or never carried the version v2 gave.

### Part A: v2 rules re-checked

| # | Rule (v3 wording) | Status | Keys |
|---|---|---|---|
| 1 | Disposition is the only review state on alert review screens since 4.0. Workflow States were removed from ICR, aggregate and EVDAS review, and Dashboard charts, Inbox, emails, exports and Signal Management use disposition. Signal Management keeps its own signal workflow states where signal workflow is enabled. E-signature applies to dispositions configured as Approval Required. | Holds, corrected (signal workflow states remain) | PVS-3747, PVS-3713, PVS-73244 |
| 2 | Review history is kept per alert: PEC and case history in one alert is not carried to another alert with the same product, event or case, and the history popup separates the current alert from other alerts. | Holds | PVS-3499, PVS-63961 |
| 3 | The v2 "signal lifecycle gate" (Validation state plus Validated Signal disposition requires Signal Name and Medical Concept) belonged to the workflow-state popup removed in 4.0, and Medical Concepts were removed from the Assessment tab in 4.0. It is no longer a live rule. | Obsolete since 4.0 | PVS-853, PVS-3581, PVS-4014 |
| 4 | PRR is calculated on cumulative data by default. The optional restriction is by Gender, Age Group or Country, not by date as v2 said. With "Include Locked Versions Only" hidden (the default), only locked versions are used. | Holds, corrected | PVS-498, PVS-10147 |
| 5 | EBGM is calculated for safety and public sources, and alert execution stops if the EBGM stats service is unavailable. The backend switch between GPS and MGPS and the MGPS 3D interaction score (INTSS) are 6.5 stories, so v2's "GPS default, MGPS via backend" and the INTSS formula are not confirmed live. | Not confirmed live (GPS/MGPS switch, INTSS) | PVS-8176, PVS-9251, PVS-9057 |
| 6 | "Group by SMQ" was renamed "Data Mining based on SMQ/Event group" in 4.8. With it checked, scores are computed per SMQ or event group as one entity. In the Data Mining Analysis report the event column is headed "SMQ/Event Group" for such alerts and "Preferred Term" otherwise (7.6 fix). | Holds, corrected | PVS-9498, PVS-3398, PVS-104614 |
| 7 | Showing primary and secondary SOCs with counts for a PT (multi-axiality) is a 6.5 story. | Not confirmed live | PVS-3496 |
| 8 | Including an event newly added in a follow-up when Exclude Follow-up is checked is a 6.5 story. What is live: Exclude Follow-up qualifies on the initial version and outputs latest or as-of-date data. A story about cases missing under Exclude Follow-up moved from 7.6 to Backlog in October 2026. | Not confirmed live | PVS-2164, PVS-82927, PVS-53954 |
| 9 | Read-only access for archived or closed signals is a 6.5 story. v2 extended it to archived alerts; no story supports that. | Not confirmed live | PVS-7852 |
| 10 | For ICR alerts, business-rule history (e.g. Last Review Disposition) is kept at alert level, so rule-driven changes in one alert do not affect other alerts for the same product. | Holds | PVS-3368 |
| 11 | Since 7.0, Case Details reads PVD fields directly and case data is no longer stored in the PVS DB mart; hook-calculated fields moved to PVD. The hook entry point is not gone entirely: P_PVS_HOOK_MAIN still runs at the end of the PVD ETL (for example to seed the EEA country-region mapping), and 7.6 made it multi-tenant aware. | Holds, corrected | PVS-56920, PVS-56921, PVS-104764, PVS-105362 |
| 12 | Blinded users and groups do not see blinded product information. Signals can be created from ICR alerts on blinded data. | Holds | PVS-57014, PVS-59266, PVS-59267 |
| 13 | FAERS product cleaning (7.1.1) removes noise terms, expands abbreviations and identifies product uniqueness by name and drug role. The manufacturer name is kept for traceability but removed from the cleaned name. v2's "manufacturer name given higher priority" comes from a 6.5 story. | Holds, corrected | PVS-59023, PVS-3459 |
| 14 | Tenant-level data isolation in every module (aggregate, ICR, ad-hoc observations, signals, dashboard, reporting, stratification, EVDAS, external sources). | 7.6 in progress | PVS-89959, PVS-97400, PVS-97401, PVS-97402, PVS-97403, PVS-97404, PVS-97576, PVS-93503 |
| 15 | The audit log is immutable from the backend: users with backend access have view-only permission on the audit tables. | Holds | PVS-82248 |
| 16 | Deciding signal Closed or Ongoing from configured milestone dates (v2's "GVP Module 7" rule) is a 7.2 story. | Not confirmed live | PVS-14785 |
| 17 | Database timestamps are stored in GMT; the UI converts to the user's timezone. | Holds | PVS-49091, PVS-81077 |
| 18 | Integrated alerts reusing the previous external-source result when that source is not refreshed is a 7.2 story. | Not confirmed live | PVS-44861 |
| 19 | Excluding FDA-deleted cases from FAERS counts and scores is tagged 7.6, not 7.2 as v2 said. VigiBase deleted-case versions are handled since 6.0. | 7.6 in progress (FAERS); Holds (VigiBase) | PVS-49956, PVS-29737 |
| 20 | Applying the background query to New/Cum Study counts is an option, not a fixed rule: PV Admin "Consider Background Query for Study Cases" (BG_QRY_STUDY_CASES_FLG) is Disabled by default, and when disabled study counts qualify as before. | Holds, corrected | PVS-72947 |
| 21 | AI Proposed Disposition is generated asynchronously after alert execution, per alert via an Options checkbox, only for dispositions marked eligible. Its cache key includes the eligible disposition list, their descriptions and the field descriptions; changing any of them invalidates cached results. | 7.6 in progress (v2 said 7.5) | PVS-98943, PVS-102979, PVS-103034 |
| 22 | Case series summarization is grounded in the supplied case data only, with Try Again capped at 3 versions per prompt. The 100-case limit v2 stated is being removed by a 7.6 story (batching, with a configurable upper limit). | 7.6 in progress | PVS-96483, PVS-97494, PVS-102799 |
| 23 | PVOne.AI uses the current screen as context on Angular screens (aggregate details, ICR, aggregate ad hoc, Early Detection). No 7.6 story supports v2's claim that it queries VigiBase and EVDAS; extension to signals, literature and FAERS moved to Backlog. | 7.6 in progress, scope narrowed | PVS-99555, PVS-101232 |
| 24 | The fields sent to the AI are configured centrally, and since a 7.6 fix the pvsignal.ai.disposition.fieldDescriptions list decides which fields the AI may use. The planned move to Case Details fields as AI input (PVS-102293) went to Backlog. | 7.6 in progress | PVS-98943, PVS-103515, PVS-102293 |
| 25 | User Profile drives product and event browsers, CLL, aggregate, case series and case details templates, non-valid queries and dictionaries. It does not govern alert or group visibility, dashboard counts, Product Assignment, Business Rules, ADMC or Reporting in 7.6, and its Signal Management field mapping moved to 7.7. | 7.6 in progress, scope narrowed | PVS-97531, PVS-97534, PVS-97535, PVS-97920, PVS-97863 |
| 26 | Removal of source-type-specific handling (unified packages for Case Details, drilldown, score mining, app_config, prechecks, ICR field mapping) is 8.0 work, not 7.6. | Planned (8.0) | PVS-96006, PVS-96225, PVS-96324 |
| 27 | Gold configuration: the Org is seeded with OOB configuration that Org Admin cannot modify but can extend or disable; tenants inherit it. | 7.6 in progress | PVS-97247, PVS-97248, PVS-97133 |
| 28 | Users switch between their tenants and orgs; the banner shows the current tenant or org, and Last Login follows the selected tenant. Tenant switches are audited (7.6 fix). | 7.6 in progress | PVS-96611, PVS-97241, PVS-104288, PVS-105497 |
| 29 | Device and IMDRF signalling and the MAUDE source. | Planned (8.0) | see section 10 |
| 30 | v2's "advanced statistical methods (v7.6)" no longer holds: IC scores for aggregate alerts were descoped (only the Animal Health IC algorithm remains in 7.6), rolling average and cluster detection are 8.0, and outlier and distribution detection are Backlog. | Descoped / wrong | PVS-101592, PVS-96616, PVS-101593, PVS-99558, PVS-99792, PVS-99793 |
| 31 | Trend Calculation per counts/score field, configured in PV Admin with "New Count" as the OOB trend metric and recomputed at every execution. Longitudinal analysis is 8.0. | 7.6 in progress | PVS-99795 |
| 32 | Advanced auto-listedness. | Planned (9.0) | PVS-72145 |
| 33 | Global Tracking Configuration and per-category tracking workflow. | Planned (9.0) | see section 10 |
| 34 | Per-user language and localized exports (Japanese). | Planned (8.0) | PVS-2734, PVS-101436 |

### Part B: rules v2 did not carry

| # | Rule | Since | Keys |
|---|---|---|---|
| N1 | Ad-hoc ICR, Aggregate and EVDAS review (listing) screens sort by Last Modified by default, not Last Execution. | 6.1 | PVS-38024 |
| N2 | When an alert is shared with a user as read-only and with a group containing that user as full access, the higher permission wins. A user or group auto-assigned through product assignment gets full access even if marked read-only in Share With. | 7.0 | PVS-83992, PVS-89200 |
| N3 | Signal Share With is mandatory (All Users, a TA or a GSL) and cannot be left empty, so every signal is visible to at least one user. | 7.0 | PVS-27782 |
| N4 | Count columns follow the count configuration everywhere: a disabled OOB count is not shown or charted even if a custom count carries the same label (in place since the 7.0 change PVS-94214, per the bug's RCA). | 7.0 | PVS-105518 |
| N5 | Standard counts (e.g. New/Cum Serious) and default aggregate fields (Actions, Product Name, SOC, PT, Categories) cannot be switched off or renamed through the Aggregate Field Configuration file; an upload that tries is rejected. Enabling +DC/+RC follows the PV Admin SELECTABLE setting, re-applied at start-up. | 7.6 (fix) | PVS-105940, PVS-106173, PVS-106175, PVS-106323, PVS-106324, PVS-105510 |
| N6 | PRR confidence limits use the standard error SQRT(1/A + 1/B − 1/(A+C) − 1/(B+D)) for all data sources; the 7.0 change to sqrt(1/a+1/b+1/c+1/d) was reverted for PRR and still applies to the other scores' LCI/UCI. | 7.1.1 | PVS-100077, PVS-76104 |
| N7 | Division-by-zero defaults for PRR, ROR and EBGM come from PV Admin (Point Estimate, LCI and UCI Value for Division by Zero) for all data sources; they do not apply to Chi-Square. | 7.0 | PVS-69665 |
| N8 | A PEC that re-alerts after its previous cycle was Review Completed or Closed starts the new cycle on the configuration's default priority and its review period. | 7.1.2 | PVS-101768 |
| N9 | A disposition change, comment or category update does not refresh the grid or move focus or page; the PEC stays visible with the updated fields until the user refreshes. | 7.1.1 | PVS-96530 |
| N10 | Business rules block saving when products come from different dictionary hierarchies, and a rule applies only where its hierarchy level matches the alert's hierarchy. | 7.1.1 | PVS-95847 |
| N11 | Aggregate alert exports include all PEC records; the 10,000 (Details) and 5,000 (Dashboard) caps added in 6.2 are gone. | 7.1.1 | PVS-95176 |
| N12 | CIOMS I reports generated from PVS are always Blind Protected and Privacy Protected. | 7.0 | PVS-87903, PVS-92897 |
| N13 | VPD (blinding) policies cover user account fields (Full Name, Email) and all audit log tables in addition to DOB. | 7.0 | PVS-79071 |
| N14 | Every user can change their own timezone in Settings > User Preferences, whatever their role. | 7.0 | PVS-81077 |
| N15 | The 'All' page-size option is removed from pagination dropdowns across the application. | 7.0 | PVS-91896 |
| N16 | Reminder emails start when an action item, case/PEC, signal or alert-level review has the configured number of days left before it is due. | 7.1 | PVS-75152, PVS-97160 |
| N17 | Only the Assigned To user or group receives Spotfire file generation completion and failure notifications; Share With users do not. | 7.0 | PVS-93260 |
| N18 | Embase articles that qualify again in a new run reset to the default 'Require Review' disposition. | 7.0 | PVS-94578 |
| N19 | The trend flag logic is a PV Admin setting (signal.agg.trend.flag.logic). Default: NEW when cum count ≥ 3, PRR ≥ 2 and chi-square ≥ 4 on first encounter; YES when period frequency is above 1.5 times the reviewed frequency; otherwise NO. Trend charts show all runs in the alert history (no 6-run cap). | 7.1.1, 7.5 | PVS-97566, PVS-102217 |
| N20 | The significant-version flag follows the source case version; the hook and ETL adapter no longer mark every version significant. | 7.1 | PVS-97523 |
| N21 | In grouped grids, rows sort alphabetically with the blank group last, and Select All or a group checkbox selects every underlying PEC whether or not the group is expanded. | 7.5 | PVS-101833, PVS-101844 |
| N22 | A dashboard marked default and shared is the default dashboard for the users it is shared with. | 7.5 | PVS-100864 |
| N23 | Upgrades must keep client field settings: a Case Details field disabled by the client stays disabled after the DB build, and saved advanced filters keep working when field keys are renamed. | 7.6 (fix) | PVS-101796, PVS-101384 |
| N24 | A user with only the Signal Management Reviewer role can save Signal Information edits and the automatic Signal Outcome save. | 7.6 (fix) | PVS-100379 |
| N25 | Transient AWS Lambda errors (429 throttling and 409 "initializing") from the EBGM calculation are retried and do not fail the aggregate execution. | 7.6 (fix) | PVS-101288 |
| N26 | Under multi-tenancy, a URL from another tenant shows the standard 404 page, the Priority screen marks only the default the tenant actually uses, and Login Success and tenant switches are audited in the tenant's own log. | 7.6 in progress (fixes) | PVS-105515, PVS-104871, PVS-105497 |
| N27 | Hidden-but-populated alert configuration fields (Background Query, Foreground Query, Datasheet(s) Selection) are still applied, and the screen lists them in an "Other Configured Parameter(s)" line. | 7.6 (fix) | PVS-105235 |
| N28 | Outgoing mail failures raise one alert per failure burst (threshold 3, 6-hour cool-off), to tenant recipients through the Org mail or to an SNS topic, with a recovery notice; new SES and Graph-certificate channels are off by default. | 7.6 in progress | PVS-103658, PVS-103662, PVS-101688 |

---

## 5. Deprecated & Removed Features

| Feature | Removed or changed in | Status | Notes and keys |
|---|---|---|---|
| Workflow States on alert review | 4.0 | Removed | Replaced by Dispositions (PVS-3747). The workflow-state popup and its mandatory Signal/Medical Concept fields went with it (PVS-853, PVS-3581). |
| Case Review Status in qualitative alert configuration | 4.0 | Removed | Carried from v2. |
| Custom SQL Query in Business Rule configuration | 4.0 | Hidden | Carried from v2. |
| Medical Concepts on the Signal Assessment tab | 4.0 | Removed | PVS-4014. |
| Frequency restriction for quantitative products | 4.0 | Removed | Carried from v2. |
| 'Business Configuration' menu label | 4.0 | Renamed 'Business Rules' | Carried from v2. |
| 'Review State' label | 4.0 | Renamed 'Last Review Disposition' | Carried from v2. |
| Integrated Review checkbox in user preferences | 4.0 | Hidden | Carried from v2. |
| RxLogix logo in Excel exports | 4.0 | Removed | Output starts at row 1, column 1. |
| 'Group by SMQ' label | 4.8 | Renamed | Now 'Data Mining based on SMQ/Event group' (PVS-9498). |
| PVS case data storage in the PVS DB mart; Case Details table population | 7.0 | Removed | Case Details reads PVD directly (PVS-56921); slow Case Details is handled by "Enable Hints for Case Details Queries" at Safety Source level (PVS-105362). |
| PVS hook calculations in the PVD ETL | 7.0 | Moved to PVD | Hook-calculated fields moved to PVD (PVS-56920). The P_PVS_HOOK_MAIN entry point still runs (PVS-104764). |
| `signaldev` seeding user | 7.0 | Replaced by 'System' user | Carried from v2. |
| Charts in signal assessment reports | 7.0 | Removed | PVS-85114. |
| Sorting on the Disposition To column | 7.0 | Removed for all alert types | PVS-76985. |
| 'All' option in pagination page size | 7.0 | Removed | PVS-91896. |
| Export caps of 10,000 (Details) and 5,000 (Dashboard) PECs | 7.1.1 | Removed | PVS-95176. |
| 7.0 PRR standard-error formula | 7.1.1 | Reverted for PRR | PVS-100077 reverts PVS-76104 for PRR only. |
| 6-run cap on trend charts | 7.5 | Removed | PVS-102217. |
| Safety Lead Configuration (replaced by User Groups) | 6.5 | Not confirmed live | PVS-3738 is a 6.5 story, still Open. |
| Disposition/Assigned To on quantitative case series | 6.5 | Not confirmed live | v2 entry; 6.5 parking version. |
| Signal Assessment report re-enabled | 7.2 | Not confirmed live | PVS-56099 is a 7.2 story, still Open; generation via PV Publisher (PVS-99289) moved to Backlog in October 2026. v2 placed both in delivered releases. |
| Source-type-specific handling in DB packages and application code | 8.0 | Planned | PVS-96006, PVS-96324 and related; v2 said 7.6. |
| ADDL tables, V_J and DV views in PVD | 8.0 | Planned | PVS-96960, PVS-97545; v2 said 7.6. |
| DB password in configuration files (AWS Secrets Manager) | 8.0 | Planned | PVS-97434; v2 said 7.6. |
| Tablespace segregation | 8.0 | Planned | PVS-96671. |
| Separate PVD/PVS database build | Backlog | Not scheduled | PVS-90026; v2 said 7.6. |
| Client-secret-only Microsoft Graph mail authentication | 7.6 | In progress | Certificate authentication added as an option, off by default (PVS-101688). |

---

<!-- KB3-MK · PV Signal Knowledge Base v3 · compiled by Mohammad Kaif · section 6 · id KB3-MK-04Nov2026-0592C5681A12 -->
[kb3-mk-7]: # "Compiled by Mohammad Kaif, section 6, id KB3-MK-04Nov2026-0592C5681A12"

## 6. Version-Wise Evolution

Story counts are PVS Stories by release line (highest fixVersion, first two digits; patch versions such as 7.1.3 count under 7.1), as of 04-Nov-2026. "Closed" counts Closed or Done. Bug columns count the behaviour-relevant resolved bugs whose fix version falls on that line.

| Line | Stories | Closed | Behaviour-relevant bugs fixed | Main content |
|---|---|---|---|---|
| 1.0 | 7 | 6 | – | Foundation: user groups, ad hoc alert review with mandatory fields, UI guidelines, OS support, hiding tabs and charts, assignment email. |
| 2.0 | 11 | 10 | – | Incremental ETL on recurring schedules, quantitative drill-down, system dashboard charts, threshold-based single case alerts, query management. |
| 3.0 | 24 | 23 | – | Signal management (create, edit, link), topics, meetings, business rules with enable/disable, configurable qualitative columns, PRR/ROR/EBGM with confidence intervals, stratification, activity log, email notifications. |
| 3.1 | 16 | 16 | – | Fatal count criteria for quantitative review, SOC abbreviations, trend screen and report formatting. |
| 4.0 | 120 | 120 | – | Redesign around dispositions: workflow states removed from alert review, workflow groups, e-signature, alert-level PEC and case history, SMQ search, multi-product execution, literature search, common case series schema with PVR, advanced filters, tags, 'Business Rules' rename. |
| 4.1–4.8 | 92 | 91 | – | Configurable columns and custom fields, PVCM integration, audit log improvements, export fields, shared filters and views, event-group alerts ('Data Mining based on SMQ/Event group'). |
| 5.0–5.6 | 101 | 99 | 33 (5.2–5.6) | Alert criteria sheet in exports, read-only roles, global case comments, import alert configuration, alert-level datasheets, Datasheet(s) Selection, VAERS and VigiBase as data sources, Spotfire visualisations, alert deletion and admin, execution framework prechecks, Include Locked Versions Only. |
| 6.0 | 6 | 6 | 43 | Alert execution framework (progress, error logging, resumption, prechecks), product-type data mining, listedness by selected datasheet, VigiBase deleted-case versions. |
| 6.1 | 52 | 52 | 182 | JADER as a data source, configurable aggregate counts, subgroup and relative scores, multiple-ingredient products, PV Admin technical configuration (APP_CONFIG), PII handling and GDPR access control, audit log overhaul, case narrative export, timeline notifications. |
| 6.2 | 8 | 8 | 122 | WHO Drug data mining for ICR and aggregate, GMT storage of timestamps, configuration export and comparison, signal creation without an event. |
| 6.5 | 249 | 0 | – | **Parking version.** Marked released in Jira (26-Jun-2026) but none of its stories is closed and almost no bugs were fixed or reported against it. Contents (Word co-occurrence, DSS, MGPS, multi-axiality, Safety Lead removal, manufacturer-based FAERS cleaning and more) are specified, not confirmed live. v2 called it the largest release. |
| 7.0 | 64 | 64 | 192 | Study alerts and all-study-drug qualification, blinding and unblinding, auto-redaction, alert-level review, read-only sharing, dynamic case series, AWS data mining framework (ad hoc, health authority hierarchy, other date types), alert bursting and product-assignment roll-up, Central Field Management, hook removal and Case Details from PVD, Embase, audit log immutability, export performance, usability (filters, sorting, grouping, secondary view). |
| 7.1 | 8 | 8 | 166 | FAERS product cleaning and de-duplication, CSV WHODrug files, async export, action item due email, MedDRA version for FAERS/VigiBase in alert criteria, comment history across alert types, ad hoc field selection additions. Patches 7.1.1 to 7.1.4 carry most of the bug fixes. |
| 7.2 | 25 | 0 | – | **Parking version.** Marked released (31-Dec-2024), no story closed. Holds integrated-alert reuse of unrefreshed external data, signal closure from milestone dates, Signal Assessment report re-enablement and others; not confirmed live. |
| 7.5 | 0 | – | 22 | No story carries 7.5. The line exists for bug fixes and OQs; the GenAI stories v2 dated 7.5 carry 7.6. |
| 7.6 | 67 | 0 | 49 | **In progress.** Multi-tenancy (org and tenant configuration, gold and OOB configuration, tenant switching, data isolation per module, EVDAS and external sources, SCIM), User Profile (templates, non-valid queries, case details, Animal Health dictionaries), GenAI (case series summarization, AI Proposed Disposition, PVOne.AI, Early Detection and AI-prioritized widgets, AI governance), Trend Calculation, Flexible Case Series, row-level grouping, DMV adjudication, FAERS deleted cases and cleansing, dashboard changes, platform upgrades (Grails 7.2.3, Java 21, Aurora PostgreSQL 17.9) and mail channel hardening. The line had 112 stories on 30-Sep-2026; by 04-Nov, 46 had moved to Backlog, 4 to 7.7 and 1 had become a Task, and 6 new stories had joined. |
| 7.7 | 7 | 0 | – | **Planned**, Jira release date 31-Mar-2027: first-time-occurrence qualification, AI Early Case Detection (re-raised), AI answers from Case Details fields, trend charts, User Profile for Signal Management fields, separate role-update roles, ad hoc alert deletion. |
| 8.0 | 114 | 0 | – | **Planned.** Japanese localization, device signalling (IMDRF, MAUDE), PVOne.AI clusters and agent features, AWS data mining expansion, longitudinal analysis, removal of source-type handling, PVD model alignment (ADDL tables, views), AWS Secrets Manager, tablespace segregation. |
| 9.0 | 11 | 0 | – | **Planned.** Global tracking configuration, multi-database signal detection, advanced auto-listedness, PVCM reference subtypes, VigiBase case details, PVA full-screen view. |

**Release-line notes**

- 7.6 lost 51 stories between 30-Sep and 04-Nov-2026 and gained 6. Most of the AI expansion moved to Backlog: literature AI, AI category assignment, AI governance UI updates, prompt management, AI knowledge base, PVOne.AI for signals and literature, Distribution, RGPS and the trend flag logic update. So did the Signal Assessment report via PV Publisher, Safety Strategy configuration, the Animal Health VeDDRA clones and export from all grids. Each module's 7.6 heading lists what left.
- Patch releases (6.1.1.x, 6.2.3.x, 7.0.1.x, 7.1.0.x to 7.1.4) carry fixes back-ported to client lines. Their stories are counted under their parent line.
- 1,435 PVS Stories carry a fixVersion. 452 of them are Backlog only and are not described in this KB, beyond the "moved out" notes.

---

## 7. Cross-Module Risk Register

From the Risk Assessment field (cf[12031]) of delivered and 7.6 stories, plus the regression patterns in the bug data. Risk wording is condensed; keys point to the stories that state it.

| Area | Risk | Consequence | Keys |
|---|---|---|---|
| Alert execution timing | Alerts run while ETL is running or PVR is down; cases processed after the alert run are not in that run. | Missing cases in alert output; reviewed as "missing case" tickets. | PVS-13711, PVS-105893 |
| Case qualification | Wrong product type and drug role, study drug, event receipt date or lock date qualification. | Cases missed or wrongly included; inaccurate review. | PVS-19312, PVS-57932, PVS-63971 |
| Study counts | Applying the background query to New/Cum Study counts excludes previously qualified study cases. | Incomplete study signal detection if switched on without review. | PVS-72947 |
| Score calculation | Configurable score criteria, subgrouping formulae, division-by-zero defaults. | Drug-event combinations flagged wrongly; patient safety concern. | PVS-58036, PVS-69665, PVS-31618 |
| AWS data mining | Cloud execution changes touch every DB component; mis-configuration of ad hoc or hierarchy runs. | Incorrect PECs and scores; transient cloud errors failing runs (handled by retries since 7.6). | PVS-71148, PVS-72932, PVS-79044, PVS-101288 |
| Product assignment and bursting | Wrong product group, roll-up hierarchy or alert group. | Wrong data on review screens; flawed signal identification. | PVS-65830, PVS-71155, PVS-86923 |
| Hook removal and PVD fields | Data populated from PVD instead of PVS calculations. | Incorrect review screen data; performance change. | PVS-56920, PVS-56921, PVS-60126 |
| FAERS cleaning and de-duplication | Inaccurate cleaning, ingredient mapping or duplicate detection. | Wrong or inflated scores for some products. | PVS-59023, PVS-101112 |
| Blinding and redaction | Wrong field access identification or field profile. | Clinical trial product or case data exposed to unauthorised users. | PVS-57014, PVS-59153, PVS-59267 |
| Field labels and case details configuration | Wrong labels from Central Field Management; hidden or exposed sections. | Misread field definitions; critical data hidden. | PVS-48009, PVS-79047, PVS-93882 |
| Audit log | Partial immutability or missing entries. | Regulatory non-compliance. | PVS-43968, PVS-82248 |
| Comment and history visibility | Comment history shown across alert types. | Comments exposed to users without access to the source alert. | PVS-101369 |
| Upgrades | Upgrade scripts overwrite client settings or assume the validated upgrade path; field keys renamed under saved filters. | Client-disabled fields re-enabled; saved filters fail; upgrade failures on non-standard paths. | PVS-101796, PVS-101384, PVS-105333, PVS-105376 |
| Multi-tenancy (7.6) | Isolation failure in aggregate, ICR, signals, EVDAS upload, stratification (nine configuration tables replaced by views). | Cross-tenant data exposure. | PVS-89959, PVS-97400, PVS-97576, PVS-97968 |
| Gold and OOB configuration (7.6) | Errors in Org-level configuration. | Propagates to every tenant. | PVS-97247, PVS-97248 |
| GenAI (7.6) | Ungrounded output, stale cache after configuration change, fields the AI should not see. | Misleading dispositions or summaries. Mitigated by grounding rules, cache invalidation and the field-description list. | PVS-98943, PVS-102979, PVS-103515 |
| Platform upgrades (7.6) | Grails 7, Java 21 and Aurora PostgreSQL 17.9 change the whole stack. | Full regression needed; query plans and GC behaviour may change. | PVS-99687, PVS-99809, PVS-103718 |
| Outgoing mail (7.6) | Mail failure goes unnoticed; secret expiry. | Missed notifications; addressed by failure alerts and expiry reminders. | PVS-103658 |

---

## 8. DB Impact Summary

From the DB Impact field (cf[11978]) of delivered and 7.6 stories. Delivered items first, then 7.6 (not released).

| Area | Change | Line | Keys |
|---|---|---|---|
| Alert execution framework | Progress, error logging and resumption through PVS_ALERT_METADATA_MASTER and PVS_ALERT_EXEC_STATUS; prechecks in PVS_SYSTEM_PRECHECKS and PVS_TABLESPACE_PRECHECKS. | 6.0 | PVS-26488 |
| Configuration | Legacy configuration tables replaced by APP_CONFIG, managed in PV Admin. | 6.1 | PVS-46979 |
| Configurable counts | Counts framework and PKG_EBGM_DATA_MINING / case drilldown packages extended for configurable counts. | 6.1 | PVS-29630 |
| Subgrouping | PKG_PRR_PVS updated for subgrouping on PRR, ROR and chi-square, with a new configuration table. | 6.1 | PVS-31618 |
| PII | Case details hook processes PII; security policy on CASE_DETAILS_CASE. | 6.1 | PVS-47734 |
| WHO Drug | PKG_PVS_ALERT_EXECUTION and PKG_PVS_CASE_DRILL_DOWN handle company and non-company cases. | 6.2 | PVS-59148, PVS-59129 |
| Hook removal and Case Details | PKG_MODULE_CASE_DETAILS and PKG_PVS_CASE_DETAILS_ETL read mart tables directly; PKG_EBGM_DATA_MINING and P_PVS_HOOK_MAIN populate calculated data from mart tables. | 7.0 | PVS-56920, PVS-56921, PVS-60126 |
| Field labels | VW_ICR_RPT_FIELD_MAPPING and VW_CASE_DETAILS_FIELD_MAPPING take UI labels from PV Admin. | 7.0 | PVS-48009, PVS-48021 |
| Study drugs | PKG_PVS_ALERT_EXECUTION.P_RESOLVE_STUDY resolves products into studies; study count universe gains a background-query parameter. | 7.0 | PVS-57932, PVS-72947 |
| Score criteria | CSQ case series for score universes in PKG_EBGM_DATA_MINING and PKG_PRR_PVS_BODY. | 7.0 | PVS-58036 |
| AWS execution | SQL logged and UPDATEs converted to CREATE TABLE in PVS_LOGGING; PKG_CACHE_ALERT_DATA returns the product dictionary for AWS runs; PVS_CASE_DRILL_DOWN populated after AWS execution. | 7.0 | PVS-78387, PVS-71148, PVS-57046 |
| Product assignment | New field in Product Assignment tables for alert groups. | 7.0 | PVS-71155 |
| Case details layout | New sections in CASE_DETAILS_SECTION; FIELD_NULL_HIDE, FIELD_SIZE, FIELD_HYPERLINK, IS_MASTER_FIELD in CASE_DETAILS_FIELD_MAPPING. | 7.0.1 | PVS-79047, PVS-93882 |
| Audit log | Audit tables view-only for backend users. | 7.0 | PVS-82248 |
| FAERS | New cleaned product and ingredient records; de-duplication reads sources with targeted writes. | 7.1.1 | PVS-59023, PVS-101112 |
| WHODrug | VigiBase flat files moved to CSV with updated CTL files. | 7.1.1 | PVS-89091 |
| Multi-tenancy (7.6) | TENANT_ID BIGINT NOT NULL with index on about 120 tenant-scoped tables via MT_INITIAL_CHANGELOG, tenant-scoped unique constraints, row-level security policy applied at boot; ROLE_TYPE on Role; TENANT_ID on batch-lot tables; EVDAS upload schemas gain tenant columns. | 7.6 | PVS-97133, PVS-97400, PVS-97117, PVS-97549, PVS-97968 |
| OOB configuration (7.6) | Additive: twelve new tables and columns on sixteen existing tables. | 7.6 | PVS-97248 |
| Stratification (7.6) | Nine stratification and subgrouping configuration tables dropped and replaced by views over tenant-scoped CMT keys. | 7.6 | PVS-97576 |
| Flexible Case Series (7.6) | JSONB columns CASE_DATA_JSON and FORMATTED_CLOB_DATA_JSON on SINGLE_CASE_ALERT, ARCHIVED_SINGLE_CASE_ALERT and SINGLE_ON_DEMAND_ALERT. | 7.6 | PVS-98101 |
| Trend Calculation (7.6) | TREND_CATEGORY, TREND_CHART_DATA and TREND_ARROW_HISTORY on AGG_ALERT and ARCHIVED_AGG_ALERT. | 7.6 | PVS-99795 |
| DMV adjudication (7.6) | DMV_TYPE on RCONFIG and EX_RCONFIG. | 7.6 | PVS-33907 |
| Dashboard (7.6) | DASHBOARD, DASHBOARD_SHARED_WITHS and DASHBOARD_SHARED_W_GRPS tables. | 7.6 | PVS-99078 |
| FAERS deleted cases (7.6) | Deleted-case external tables (cumulative and per quarter), staging tables and mart C_LATEST_VERSION_DELETED. | 7.6 | PVS-49956 |
| FAERS cleansing (7.6) | Updates to C_PATIENT_CHARACTERISTICS, C_IDENTIFICATION, C_IDENTIFICATION_FU and C_SOURCE. | 7.6 | PVS-102261 |
| AI Early Detection (7.6) | Asynchronous EMR Serverless job after each incremental ETL; no change to the existing pipeline. | 7.6 | PVS-99554 |
| Mail (7.6) | MAIL_OAUTH_TOKEN becomes tenant-scoped; new APP_CONFIG rows for mail alerts, SES and Graph certificate settings. | 7.6 | PVS-103658, PVS-103662, PVS-101688 |
| Platform (7.6) | Aurora PostgreSQL 17.9; Grails 7 and Java 21 state no schema change. | 7.6 | PVS-103718, PVS-99687, PVS-99809 |

v2 listed ADDL table and view removal, AWS Secrets Manager passwords, tablespace segregation and unified source packages as 7.6 DB changes. Those stories carry 8.0 (see section 5).

---

## 9. Performance & NFR Summary

From the Performance Requirement field (cf[12406]) and performance stories. Many 7.6 multi-tenancy stories point to the RxLogix Safety Platform (RSP) 7.5 System Performance Benchmark Report rather than stating figures.

| Area | Requirement | Line | Keys |
|---|---|---|---|
| Grid filtering | All grid filtering returns results in under 5 seconds; filtering and sorting in archived alerts under 5 seconds. | 7.0 | PVS-59215, PVS-80606 |
| Grid sorting | Single or multi-level sorting completes in under 3 seconds. | 7.0 | PVS-80605 |
| Column groups | Group creation under 3 seconds; expand or collapse within 2 seconds. | 7.0 | PVS-71161 |
| Secondary view | Legacy data upgrade completes within 30 minutes to 1 hour for every client. | 7.0 | PVS-85350 |
| Exports | Export performance benchmarks across formats; async export option. | 7.0, 7.1.1 | PVS-36188, PVS-94961, PVS-80608 |
| AWS data mining | Other date types meet the same benchmarks as Case Receipt Date. | 7.0 | PVS-78387 |
| Drilldown and ICR | No degradation from current SLAs when the PVR case listing template drives the drilldown. | 7.0 | PVS-65818 |
| FAERS cleaning | Full cleaning within 72 hours; quarterly incremental cleaning within one day; unattended. | 7.1.1 | PVS-59023 |
| FAERS de-duplication | De-duplication on the last 2 years of data in under 24 hours. | 7.1.1 | PVS-101112 |
| Benchmarks per release | Performance benchmark stories for 6.1 and 7.0; scalability NFR. | 6.1, 7.0 | PVS-49016, PVS-65831, PVS-49092 |
| Multi-tenancy (7.6) | Platform performance per the RSP 7.5 benchmark report, including a multi-tenant run with 300 concurrent users. | 7.6 | PVS-97345 |
| DMV alerts (7.6) | Standard DMV alert execution within the standard aggregate alert SLA for equivalent volumes. | 7.6 | PVS-33907 |
| User Profile (7.6) | Profile resolution adds no measurable overhead to login, page load or alert execution; templates resolved once per execution; Case Details load time unchanged. | 7.6 | PVS-97531, PVS-97534, PVS-97535 |
| Animal Health (7.6) | IC-enabled execution and AH subgrouping/stratification within the agreed baseline; VeDDRA and AH product browsers within current browser benchmarks. | 7.6 | PVS-96616, PVS-99481, PVS-97920 |
| Signal hard check (7.6) | All active Signal Validation Rules are evaluated on every signal save; the story sets a performance requirement for that. | 7.6 | PVS-41128 |
| Priority dropdown (7.6) | Filtering priorities by user groups, workflow group and Allowed Area does not slow the dropdown. | 7.6 | PVS-97591 |
| Memory | Hierarchy alerts no longer keep EBGM scores for the whole hierarchy in memory (fix 7.1.4); very large ad hoc ICR runs exhausted heap on a client node (fix 7.1.3.2); an open 7.x investigation covers memory above 85% in production. | 7.1.x | PVS-101657, PVS-105768, PVS-102546 |

---

<!-- KB3-MK · PV Signal Knowledge Base v3 · compiled by Mohammad Kaif · section 10 · id KB3-MK-04Nov2026-0592C5681A12 -->

## 10. Planned — v7.7, v8.0 and v9.0 (not implemented)

> Nothing in this section is live behaviour. These stories carry fixVersion 7.7, 8.0 or 9.0 in Jira as of 04-Nov-2026 (7 + 114 + 11 = 132). Version 7.7 (Jira release date 31-Mar-2027) was not in the 30-Sep-2026 pull; its stories are all Open or still in requirement review. Scope, design and version can change. Do not use this section to answer "what does PVS do today".

### v7.7 — 7 stories (release date 31-Mar-2027)

Five of these were tagged 7.6 or Backlog on 30-Sep-2026 and moved to 7.7 by 04-Nov-2026; two are new.

- First-time-occurrence qualification for alerts: an optional "first occurrence only" setting in alert setup, checked at a configurable level (product, event, product-event combination by default, or PE plus DME/EVOI criterion type). The system keeps a per-case, per-configuration history of combinations that already qualified; a case version qualifies only when it brings a new qualifying combination, and the output shows only the new combination as the trigger. A combination removed and later re-added does not qualify again by default. With the setting off, current behaviour is unchanged. Raised for a client's MRSP DME/EVOI daily notification (PVS-106336, Open).
- AI Early Case Detection, re-raised as a 7.7 story: an "Early Detection Intelligence" dashboard tile listing cases flagged by the AI engine under the PVS-98943 rules, bucketed by an AI proposed disposition configured in PV Admin (default "Safety Topic", query name default "Fatal and LT Cases"). Design notes: an asynchronous EMR Serverless job after each incremental ETL, Oracle procedure P_PROCESS_EARLY_DETECTION with a per-run AI_EARLY_DETECTION_<etl_exec_id> table and weekly cleanup, a new PostgreSQL table early_detection_alert, and the whole feature gated by pvsignal.ai.disposition.enabled. The 7.6 story PVS-99554 for the two AI dashboard widgets is still tagged 7.6 (PVS-106083, Open).
- PVOne.AI and AI Proposed Disposition answer from Case Details fields; product-event (case count) questions fetch only the rows of the selected POI/EOI, with follow-up questions supported (PVS-105213, Open).
- Trend charts: users configure and save their own trend charts in user preferences; FREQ_PERIOD and FREQ_CUMUL become separate Aggregate Review columns labelled "Reporting Rate (Int)" and "Reporting Rate (Cum)" (PVS-103465, Product Owner Reviewed).
- User Profile mapping for Signal Management UD and optional fields, with per-profile label and sequence, and PVR fields with metadata usable as UD fields (PVS-97863, Requirements Groomed).
- Separate roles for updating user roles (PVS-77947, Open).
- Option to delete wrongly created ad hoc review alerts from the UI, a client request; not available as of 6.2.3.1 (PVS-104655, Open).

### v8.0 — 114 stories

v8.0 carries most of the planned work. The largest block is Japanese localization (PVS-J), at 31 stories. Two related device programmes follow: IMDRF-code signalling on the Safety DB and a new FDA MAUDE data source. Other themes are PVOne.AI features (clusters, outliers, an agent builder, narrative extraction), wider coverage of the AWS data mining framework, longitudinal trend analysis, and a tech-debt programme that removes source-type-specific handling across data sources and stops the PVS build from depending on or modifying PVD schemas. Smaller items touch aggregate alert operations, business rules, literature alerts, signal management, notifications and access.

**Japanese localization (PVS-J)**

- Parent story: all user-visible text follows the language in the user's profile, English display stays exactly as today, translations come from a Japan SME-approved file, structured data uses the PVD language variant with field-level English fallback, free text and comments are never translated, and there is no machine translation (PVS-2734, Open).
- Japanese added to the Language dropdown under Settings > User Management > Preferences. Language is set per user by an administrator, applied at login and kept for the session, a change takes effect at next login, English is the default, and English and Japanese users logged in at the same time each see their own language (PVS-101436, Open).
- Tooltips, in-app help, notes, validation, error, success, warning and confirmation messages, and dialog buttons (OK, Cancel, Stay Logged In and so on) inventoried from every source and translated after Japan SME approval (PVS-101442, Open).
- Static labels translated screen by screen, with one Japanese translation per English label everywhere it appears:
  - Alert Configuration and Alert Review screens for ICR, Aggregate, EVDAS and Literature, including data source options and scheduler frequencies. Whether PRR, ROR, EBGM, Chi-Square and source acronyms (FAERS, VAERS, JADER, EVDAS, VigiBase) stay as acronyms is to be agreed with the Japan SME (PVS-101445, PVS-101448, Open).
  - Dashboard: sidebar navigation, all 13 widgets, calendar day and view labels, chart axes and legends, empty-state messages (PVS-101464, Open).
  - Alert Execution Status and Import Configuration screens, including status filters and icons, action labels, and the content of downloaded Import Log files (PVS-101481, Open).
  - Reporting screens: Signal Reports, Generated Reports and Analysis File Library (PVS-101484, Open).
  - Settings and admin screens under User Management, Workflow Management, Business Configuration, Action Template, Control Panel, System Configuration and PV Admin (parent PVS-101485, Open).
- Settings sub-stories, each Open: User Preferences (PVS-102034), Group Management for user and workflow groups (PVS-102035), Role Management with User Management list and Create/Copy User (PVS-102036), Product Assignment (PVS-102038), Disposition (PVS-102245), Workflow Configuration rules and states (PVS-102247), Priority and Justification (PVS-102250), Business Rule Configuration (PVS-102399), Important Events (PVS-102402), Comment Template including the auto-inserted sentence template (PVS-102404), Action Type (PVS-102406) and Action Configuration (PVS-102407).
- Out-of-the-box content in those screens (role names and descriptions, dispositions, priorities, justifications, rule types, workflow states, the three action types and nine actions) is translated; anything an administrator creates or edits displays as entered (PVS-102036, PVS-102245, PVS-102247, PVS-102250, PVS-102406, PVS-102407, Open).
- Code list and dropdown values stored with at least one translation per language per value: Signal Management code lists (PVS-101376, Open) and Alert Configuration/Review code lists, which reuse the Signal Management Disposition and Priority translations (PVS-101452, Open). A missing translation falls back to English and is logged, and administrators supply the Japanese value when adding a new one.
- Alert output data shown in the user's language where PVD holds a localized value (gender, age group, country, product, event, narrative), otherwise English; never blank and never machine-translated; user comments stay as written (PVS-101702, Open).
- JADER alerts viewable in English as well as the current Japanese: MedDRA labels looked up by code, INN product names and coded fields (report type, reporter type, outcome, causality, gender, age group) in English, with the original Japanese still available, for example as a tooltip (PVS-95181, PVS-101746, Open).
- Product Browser and Event Browser work in Japanese everywhere they appear, with Kanji, Hiragana and Katakana search on ingredient and trade name backed by WHO Drug Global Japanese entries. A product group keeps the name it was given, while its member products show in each viewer's language (PVS-101374, Open). The parent story makes WHO Drug Global the Product Browser default for PVS-J (PVS-2734, Open).
- Japanese IME support in Signal Management inputs: no search, save or validation while text is still being composed, Enter that confirms an IME candidate does not submit, and long-text fields such as Reason for Evaluation and Meeting Minutes are covered (PVS-101418, Open).
- Dates displayed and entered as YYYY/MM/DD for Japanese users, including date pickers and exports, while storage stays ISO 8601 (PVS-101680, Open).
- PDF, Excel and Word exports render Kanji, Hiragana and Katakana, with a Japanese-capable font embedded in PDFs; font choice to be confirmed by the Solution Architect, and English exports unchanged (PVS-101378, Open).
- PV Analytics field labels translated to Japanese, consistent with PVR and PVS naming (PVS-101771, Open).

**Device signalling on the Safety DB (IMDRF codes)**

- Umbrella story titled "Device surveillance" with no further detail (PVS-76191, Open).
- Aggregate alert configuration: 'Data mining Based on' gains device-specific IMDRF parameters, available only for the Safety data source (not other sources, not integrated alerts that include Safety) and only when the product type is Device. Product-level options add a 'Product IMDRF Category' multi-select defaulting to All; datasheet selection is greyed out and listedness does not apply (PVS-94345, Open).
- Mining levels: Event Level IMDRF Terms, Event Level IMDRF and PT Terms, Product Level IMDRF Terms, Product and Event Level IMDRF Terms, and PT-term variants of the combined levels. Choosing PT or SMQ/Event Group for a device product keeps existing behaviour (PVS-94371, Open).
- IMDRF codes, or event groups built from IMDRF codes, selected in the event dictionary drive the run; choosing IMDRF codes locks 'Data mining Based on' to 'Product and Event Level IMDRF Terms' (PVS-94388, Open).
- Event groups can be built from IMDRF codes with all existing event group features; a group mixing IMDRF codes with other hierarchies is rejected with a message (PVS-94379, Open).
- Alert details grouped by device product and IMDRF code, shown as term with code in brackets (for example Aborted Charge (A070601)), with the PT column renamed 'PT/IMDRF Term'. Grid operations, categories, signal creation from product-IMDRF rows, Spotfire and PVR reports, and case series per product-IMDRF combination all apply (PVS-94367, Open).
- Counts and scores for product-IMDRF combinations on the same basis as product-event combinations, including case series, data analysis, reports and product hierarchy-based alerts (PVS-94445, Open).
- Global, product-specific and alert-level business rules flag product-IMDRF combinations (PVS-94446, Open). Important Events can be configured with IMDRF codes or product-IMDRF combinations, flagged in aggregate alerts, with Export to Excel and search (PVS-94453, Open).
- ICR alerts qualify cases for a device product against selected IMDRF codes or IMDRF-based event groups, in standard and adhoc alerts (PVS-94449, Open).
- Case Details adds a 'Product IMDRF Codes' section after Product (SIAB and non-SIAB, with the SIAB label from CFM) and an 'IMDRF Code - All' column next to LLT in the Event section; both are included in comparison, export and case form export (PVS-94587, Open).

**MAUDE data source**

- Monthly FDA MAUDE files (current month, prior year, year to date, and changes) loaded into PVD for signalling (PVS-94627, Open).
- MAUDE event dictionary built on Device Problem and Patient Problem terms with codes (for example Mechanical Problem (A05)) instead of the MedDRA hierarchy (PVS-94629, Open). Event groups from these terms (PVS-94637, Open) and product groups on MAUDE-specific product hierarchies (PVS-94638, Open) are supported.
- MAUDE added to the aggregate alert Data Source dropdown as a standalone source that cannot be combined in an integrated alert, with FAERS-equivalent alert criteria. Date Range Type is fixed to case receipt date and Evaluate Case Date On to latest version (PVS-94678, Open).
- Alert details grouped by product and Device/Patient Problem term, or by event group. The PT column is renamed 'Device/Patient Problem Terms' with IMDRF and NCIT codes on hover, and dispositions, assignments, actions, categories and signal creation are supported (PVS-94674, Open).
- Counts and scores for product and Device/Patient Problem term combinations, with stratification, Chi-Square with or without Yates correction, product and event group mining, and the last three previous periods in alert details (PVS-94631, Open).
- MAUDE support in product-specific, global and alert-level business rules (PVS-94630, Open), in Important Events keyed on Device/Patient Problem terms (PVS-94676, Open), and in Import Configuration including master-child alerts, Excel import and export, and import logs (PVS-94679, Open).

**PVOne.AI features**

- Automatic classification of PECs by AI instead of waiting for user input; story created 29-Oct-2026 with no requirement text yet (PVS-106450, Open).
- Automatic signal validation and assessment; story created 29-Oct-2026 with no requirement text yet (PVS-106451, Open).
- Cluster detection: product-level clusters for aggregate and ICR alerts in the PVOne.AI Insights panel. Generation starts after alert execution completes and runs independently of it, showing "Generation In Progress" meanwhile. Aggregate alerts use the new-count (interval) case series and ICR alerts the full case series. Applies to grouped, ungrouped, master-child, SMQ-based and adhoc alerts, with a product switch when the alert has more than one product (PVS-99558, Open).
- Outlier detection in the Cluster & Outlier tab below the clusters: needs at least three prior executions for a baseline (reference-period data is generated on a first run), shows at most three outliers with an ellipsis for more, does not group by PT, and opens the case series in a separate view (PVS-99796, Open).
- AI Studio (Agent Builder): a Studio mode in the PVOne.AI panel where reviewers create and activate monitoring agents that notify or act on signal events. Example agents: notify on a new fatal or serious unexpected case, alert when a PT's cumulative count crosses a threshold, flag DME or SDR tagging, auto-assign cases with a special population flag, reassign PECs when the primary reviewer is inactive. Hidden from users with only Viewer access (PVS-99588, Open).
- Structured extraction from narrative text into reviewable, exportable fields, citing the source narrative for each value and showing "-" where a value cannot be extracted with confidence (PVS-102795, Open).

**AWS data mining framework expansion**

- Master-child alerts imported via Import Configuration, for all aggregate alert types, without changing existing master-child execution options (PVS-90042, Open).
- Standard (unscheduled) execution, with dynamic drilldown enabled or disabled: Foreground Query and Foreground Search Attribute (PVS-90043, Open); DMV, Sieve Analysis and iROR (PVS-90044, Open); Include Study Drugs, WHO Drug, Multi-Ingredient and Include Locked Versions (PVS-90045, Open); DSS (PVS-101781, Open).
- SIAB setup for standard execution (PVS-90046, Open).

**Longitudinal analysis and statistics**

- Longitudinal trending of cases or events over time: yearly reporting rates for a product-event combination compared with a configurable statistical threshold (the story's example is EB95 over a multi-year baseline), with Trend = Yes when the average reporting rate exceeds the threshold. Variables include SMQ, event group, PT, HLGT, HLT, SOC, age groups and IMDRF codes (PVS-94455, Open).
- Subgroup scores (EBGM, PRR, ROR, Chi-Square) by Gender and Age Range extended to VAERS, each subgroup enabled independently and disabled by default, plus Chi-Square with Yates correction for VAERS (PVS-31626, Open).
- Story titled "System shall support rolling average" whose description reads "System shall support IC Algorithm for aggregate alerts"; the intended scope is not clear from Jira (PVS-101593, Open).

**Aggregate alerts and alert operations**

- Self-healing case series: a failed or partial aggregate case series is regenerated when the user drills down to the PEC, and the page shows 'An issue has occurred while generating the case series. Please contact your administrator or try again later.' until it succeeds. Covers all aggregate alert types and external data sources (PVS-44889, Open).
- Adhoc data mining additions: break a SOC or other higher-level selection down to PT results, select all HLT/HLGT/SOC/SMQ values at once, show the count type on drill-down, month/quarter/year trend for weekly FDA runs, multi-select product and event filters, new or cumulative count filters, alert-level disposition, and conversion of adhoc alerts to safety topics (PVS-78993, Open).
- Scheduling for adhoc runs of aggregate, ICR and EVDAS alerts, which is disabled today, with an 'Archived Alerts' tab for earlier adhoc executions (PVS-33889, Open).
- Control Panel screen 'External Sources - Integrated Alert Date Ranges' to set the integrated-alert date range for FAERS, VAERS, EVDAS and VigiBase and choose whether to refresh or reuse each source's data; VAERS moves to the latest-loaded-data logic used by other sources. Standalone external alerts are unaffected (PVS-22541, Open).
- Bulk actions in Alert Administration: update Owner, Priority, Assigned To and Share With at configuration level for the next execution, regenerate failed data analysis files, and bulk unschedule, all audited (PVS-74168, Open).
- ADMC for SIAB/PVCM clients, with field-profile-based blinding and redaction on case series and case details reached from ADMC counts (PVS-90186, Open).
- Excel import of product and event groups from Control Panel, with a downloadable template, file validation, and support for Multi-Substance and Include WHO Drugs (PVS-101480, Open).
- Important Events: a 'Resolve to PT' option so a higher-level term, SMQ or event group flags each PT beneath it once; Excel/CSV import with 'Add to Current List' or 'Clear All and Import Fresh'; and bulk delete (PVS-104310, Open).

**Business rules**

- Alert-level business rules extended to ICR alerts and to EVDAS, individual and integrated. Global sub-rules gain a mandatory 'Business Rule Group' field, defaulting to 'Standard Rule' on upgrade (PVS-77959, Open).
- Out-of-the-box setup ships Global Business Rules for all external data sources, not only Safety, FAERS and EVDAS (PVS-90003, Open).
- Missing fields such as New Paed, New Geria and some count fields added to the Edit Format Target Column dropdown (PVS-89481, Open).

**Literature and Embase alerts**

- Loaded Date column in executed Embase alerts, since retrieval is based on loaded date rather than publication date (PVS-94438, Open).
- Require Review articles from an Embase run carried forward into the next run (PVS-94577, Open).
- Due In calculated and shown for Literature alerts that have a priority (PVS-92436, Open).
- Abstract View becomes a configurable secondary view that shows AI fields from case details (PVS-99800, Open).
- Comment history in Literature Review alerts showing who added or changed a comment and when (PVS-102869, Open).

**Signal management, reporting and notifications**

- Split due dates per disposition, based on the review period for each disposition and priority, with actual completion and due dates stored per transition. An optional 'Auto Adjustment of Due Dates' setting under Control Panel > Signal Configurations, disabled by default and audited, carries remaining days into the next disposition (PVS-14878, Open).
- Signal ID shown with name and product in the Linked Signal dropdown, so same-named signals can be told apart (PVS-50801, Open).
- DSUR Signal Summary generation from PVS; today only the PBRER Signal Summary is available (PVS-82951, Open).
- CIOMS I template (SIAB only): Privacy Protected and Blind Protected are auto-checked and locked when the user's field profiles contain redacted or blinded fields, in ICR and aggregate alerts and in signal Assessment and References. Applies to new alerts only (PVS-90654, Open).
- Email reminders for approaching or passed due dates on safety observations, signals, alerts and action items, with a configurable offset in minutes, hours, days or months before or after the due date, and a time zone (PVS-82826, Open).
- One collective ICR execution email per user group, as for aggregate alerts (PVS-90170, Open), and a configurable alert execution email template (PVS-100908, Open).

**Configuration, access and UI**

- Blinded or unblinded display of study data for other safety sources, based on user access rights and study status (PVS-82866, Open).
- Dual LDAP authentication with a client LDAP user set and an RxLogix LDAP user set, RxLogix users disabled by default, so internal users do not need client IDs (PVS-77284, Open).
- UI changes: expand option in the Search Users dropdown, theme selection aligned with PVCM and PVR, and the search bar moved to the header on all pages (PVS-93620, Open).

**Data source synchronization (tech debt)**

- Removal of source-type-specific handling so that one code path serves every data source:
  - Alert execution packages (PKG_PVS_CASE_DRILL_DOWN, PKG_EBGM_DATA_MINING, PKG_PRR_PVS, PKG_PVS_ALERT_EXECUTION) consolidated for universe, scores and counts (PVS-96271, Open), with the application changes for PKG_PVS_ALERT_EXECUTION as a sub-story (PVS-97587, Open).
  - One case drilldown procedure for all sources, EVENT_HIERARCHY added to PVS_CASE_DRILL_DOWN for FAERS, VAERS, VigiBase and JADER, and GTT_EVDAS_DRILL_DOWN removed (PVS-96225, Open). The application passes p_add_case for public sources (PVS-97075, Open), and new public-source views let a single drilldown template serve them all (PVS-97254, Open).
  - Case details handled uniformly in PKG_MODULE_CASE_DETAILS (PVS-96004, Open), and one package populates CDR tables, including CLOB tables, for all public sources (PVS-96088, Open).
  - System prechecks identical across sources, with DB free-space check parity for EVDAS still under discussion (PVS-96324, Open).
  - ICR_RPT_FIELD_MAPPING unified across ARGUS, PVCM, SRC_IND, ARIS, FDA and LSMV with SOURCE_TYPE and CUSTOM_EXPRESSION columns. Rated high DB impact: client environments are reconfigured and existing custom UI_LABEL and RPT_FIELD changes are affected (PVS-96537, Open).
  - Remaining source-type branches in the PVS DB build removed (PVS-96006, Open).
  - Source checks removed from PVS application code; SIAB-dependent features such as dynamic field labels and CFM blinding become feature-flag driven or fixed at DB level (PVS-97421, Open).
- Configurable and fixed constants consolidated into APP_CONFIG and legacy constants tables dropped (PVS-96268, PVS-97097, Open). PVR_APP_SOURCE_INFO content also moves to APP_CONFIG, leaving only IDs in that table; the story text refers to 7.6 although the fixVersion is 8.0 (PVS-102215, Open).
- The product mapping table used for ETL performance, today VigiBase only, enabled for all data sources (PVS-101918, Open).

**PVD alignment, infrastructure and security**

- Signal pipelines, aggregation logic and loaders updated for the removal of ADDL tables from PVD (PVS-96960, Open).
- Impact assessment of the PVD data model rollout through the Schema Creation Utility: ADDL objects not included, VJ and DV views removed, CL views driven by PVDCLVIEWMAPPING (PVS-97545, Open).
- Impact assessment of PVCM-PVD being decommissioned from the Service/Transaction schema, listing the objects PVS consumes (PVS-103453, Open).
- SAFETY PVS build no longer creates, alters, drops or seeds objects in the PVD MART (USERTX) and STAGE (USERSTX) schemas and reads them through synonyms only (PVS-102239, Open).
- Dedicated data, index and LOB tablespaces for the PVS schema, with DDL, provisioning templates and existing objects migrated (PVS-96671, Open).
- PVS, PVS DB, PVCC and PVS ML read database passwords from AWS Secrets Manager at startup instead of configuration files (PVS-97434, Open).

### v9.0 — 11 stories

v9.0 is small and made up mostly of older backlog items. The themes are a configurable risk and commitment tracking framework, multi-database signal detection with FAERS as the background, data mining and trending refinements, fuller support for external sources, and PVCM integration items.

**Risk and commitment tracking**

- Global Tracking Configuration: administrators define tracking categories (for example ARMM or commitments) and, per category, the fields, sections, datatypes and code list values captured. Alerts, signals and other tracking categories can be linked in as sections, and fields can be added later (PVS-36141, Open).
- Workflow per tracking category under a new 'Risk Tracking Workflow' setting: multi-level rules that combine the category with any configured field (for example Commitment plus a sub-classification), current and new workflow states that behave like 'Disposition To', and justification templates extended to risk tracking (PVS-36142, Open).

**Multi-database signal detection**

- 'Use FAERS as Background' option on aggregate alerts when Safety DB is a data source and FAERS is configured, including the Safety DB part of integrated alerts. Cells a and b of the 2x2 matrix come from the company database and c and d from FAERS, and all scores use this matrix (PVS-53663, Open).
- Product/Ingredient Mapping under Settings maps FAERS products to Safety products at drug level; mapped drugs are excluded from the FAERS background as products of interest, and with no mapping the whole FAERS background is used (PVS-53663, Open).
- The option is disabled when Hierarchy is selected, is not supported with Foreground Query or iROR, applies to standard, adhoc, SMQ/event group and DMV alerts, and adds a Yes/No column to the import configuration templates. Execution time must not get worse (PVS-53663, Open).

**Data mining and trending**

- Data mining on PTs, SMQs and event groups picked manually from the event dictionary, for integrated Safety alerts and individual Safety, FAERS, VAERS, VigiBase and JADER alerts. Combining PT/HLT/HLGT/LLT with SMQ/Event Group runs at PT level only, with warnings about the options that were not applied (PVS-15433, Open).
- Quarterly or monthly trend for aggregate review at row (PEC) level (PVS-72129, Open).
- Batch size consideration for scores calculation; the story has no further detail (PVS-76190, Open).

**External data sources**

- PV Reports queries on VAERS and VigiBase, usable to restrict the aggregate alert background as already possible for FAERS; FAERS analysis files apply the same background query as the alert (PVS-33839, Open).
- VigiBase case details show only the fields that apply to VigiBase, in a defined section order (PVS-57827, Open).

**PVCM integration and PV Analytics**

- Support for PVCM advanced auto listedness. Aggregate listedness for safety sources and for FAERS, EVDAS, JADER and VigiBase stays as is, the assessed datasheet keeps setting the SUR Unlisted flag through datasheet priorities, and the effect of PVCM child datasheets is still to be assessed (PVS-72145, Open).
- 'Parent-Child Link Sub Type' field next to Parent-Child Link in Case Details Pregnancy Information, showing the PVCM reference subtype; PVCM integration only (PVS-38701, Open).
- Full-screen toggle for the embedded PVA analysis file that hides the PVS header and menu, with a resize button to return to normal view (PVS-64910, Open).

---

<!-- KB3-MK · PV Signal Knowledge Base v3 · compiled by Mohammad Kaif · section 11 · id KB3-MK-04Nov2026-0592C5681A12 -->
[kb3-mk-9]: # "Compiled by Mohammad Kaif, section 11, id KB3-MK-04Nov2026-0592C5681A12"

## 11. Appendix: sources and JQL

All queries ran on rxlogixdev.atlassian.net (cloud ID 23b26e19-adf2-4b8b-b929-4bc372a9f44c).

**Stories (base pull 03-Sep-2026, delta pulls 30-Sep and 04-Nov-2026)**

```
project = PVS AND issuetype = Story AND fixVersion is not EMPTY
-- 04-Nov delta: ... AND updated >= "2026-09-30"   (142 stories, compared field by field with the 30-Sep set)
```

Count on 04-Nov-2026: 1,435. Reconciliation against 30-Sep (1,426): +12 new stories, −3 (PVS-31598 and PVS-98287 lost their fixVersion, PVS-104802 became a Task).

**Bugs**

```
A: project = PVS AND issuetype = Bug AND statusCategory = Done
   AND cf[11786] in (Enhancement, Requirement, "Requirement Bug") AND resolved >= 2023-01-01
B: project = PVS AND issuetype = Bug AND statusCategory = Done
   AND "Bug Source[Dropdown]" in ("Client - Non-Production", "Client - Production")
   AND resolved >= 2025-01-01
   (excluding A's classifications and Not a Bug, Duplicate, Client Config Specific, Data Issue, Environment Issue)
04-Nov delta: A or B with resolved >= "2026-09-30"   (63 bugs; 46 behaviour-relevant)
```

Each bug was reduced to the behaviour after the fix (from Expected Result, RCA and Business/Functional Impact), a rule type (Changed, Clarified or fix-only) and a primary module. Configuration, environment, duplicate and invalid tickets were kept out of the module tables unless they explain how the product works (for example PVS-105380 and PVS-105518).

**Module taxonomy:** each story and bug has exactly one primary module (codes ALERT, ICR, AGG, SIGNAL, BR, DISP, DASH, TREND, AI, USER, L10N, ETL, STAT, EXPORT, NOTIF, CONFIG, AUDIT, PERF, OTHER).

**Release line:** the highest fixVersion cut to two digits (7.1.3 → 7.1). Backlog-only stories are excluded from module text.

---

*PV Signal Functional Knowledge Base v3 | Compiled by Mohammad Kaif | Jira data as of 04-Nov-2026 | RxLogix internal use only*

---

## Appendix B — PVS & PVA EPICs Reference

> **Source:** `PVS___PVA_EPICs_8_-_Copy.xlsx`  
> **Total EPICs:** 43 PVS + 31 PVA = **74 EPICs**  
> **Jira Instance:** `rxlogixdev.atlassian.net`

---

### PV Signal (PVS) EPICs

_43 EPICs across signal detection, alert configuration, integrations, system config, and engineering._

| Jira ID | EPIC Title |
|---|---|
| PVS-1 | ICR/Aggregate Alert Configuration |
| PVS-14 | Aggregate Review for Signal Detection and Management |
| PVS-105 | Ability to enter adhoc alerts/safety observations into the system |
| PVS-294 | Integration of PVS and PV Reports |
| PVS-305 | Vigibase support from PVS application |
| PVS-322 | Audit Log |
| PVS-500 | Various Statistical Algorithms for Aggregate Review |
| PVS-522 | Signal Management and assessment Process |
| PVS-525 | System Dashboards and Action Items |
| PVS-616 | Email Notifications |
| PVS-685 | Decision Support System |
| PVS-781 | Integration of FAERS with PVS Application |
| PVS-798 | EVDAS (eRMR and Line Listing) integration and review |
| PVS-809 | Business rules for auto routing of Cases/PEC |
| PVS-944 | Integration and Review of Literature Data |
| PVS-961 | PVS System Configuration |
| PVS-1630 | User interface improvements and updates |
| PVS-1719 | Reporting Interface of PV Signal |
| PVS-2113 | Case Series/Qualitative review |
| PVS-2458 | User Interface/Configurable UI for additional fields |
| PVS-2460 | Access & Assignments based on groups |
| PVS-2461 | Support for Load Balancer and SSO in PV Signal |
| PVS-2469 | Support for VAERS Data |
| PVS-4581 | System Configuration changes and product assignments |
| PVS-5215 | Performance Improvements in PV Signal |
| PVS-5364 | GDPR Requirements for PV Signal |
| PVS-5954 | JADER Integration |
| PVS-8145 | Product and Event groups support for reports/alerts |
| PVS-8228 | Case Details |
| PVS-8386 | Engineering enhancements |
| PVS-9541 | Advanced filters and views |
| PVS-11045 | Product Assignment and Alert Execution |
| PVS-18344 | PVS Integration with PVCM |
| PVS-51975 | PVS - FAERS Re-Design (Continuous ETL, Alert Execution Framework) |
| PVS-59119 | Blinding Feature in PVS |
| PVS-59158 | Study Cases Qualification |
| PVS-64338 | EMA/FDA Alert Re-Design |
| PVS-69099 | PVS Technology Transformation |
| PVS-69129 | Embase Integration with Literature Alerts |
| PVS-72130 | Adhoc Data Mining Result on Large Database using Instant Search |
| PVS-84199 | PV Signal Installation/Deployment |
| PVS-88825 | Vulnerability Requirements |
| PVA-283 | Integrating Spotfire into PV Signal _(cross-listed)_ |

---

### PV Analytics (PVA) EPICs

_31 EPICs covering Spotfire visualizations, system requirements, integrations, and enhancements._

#### Core Visualizations

| Jira ID | EPIC Title |
|---|---|
| PVA-3 | Main tab Visualizations |
| PVA-4 | Demographic Visualizations |
| PVA-5 | Adverse Event Visualizations |
| PVA-6 | Medical Condition Visualizations |
| PVA-7 | Therapies Visualizations |
| PVA-8 | SOC Visualization |
| PVA-9 | Preferred Term by SOC visualizations |
| PVA-10 | Case Line Listing Visualization |
| PVA-11 | Dosing and Time to Onset (TTO) Visualizations |
| PVA-12 | Pregnancy Visualizations |
| PVA-13 | Lab Data Visualizations |
| PVA-14 | Study Cases Visualizations |
| PVA-15 | Death Cases Visualizations |

#### System & Analysis Features

| Jira ID | EPIC Title |
|---|---|
| PVA-1 | Generate an analysis file |
| PVA-2 | Filters for Analysis File Visualizations |
| PVA-16 | Restrict and Save Case Series |
| PVA-17 | General System Requirements |
| PVA-243 | Spotfire operational reports for Signal/Topics and Productivity/Compliance |
| PVA-283 | Spotfire Visualization on Safety Data |
| PVA-22311 | Product-Event Details and Summary |
| PVA-24245 | Performance Requirements |
| PVA-24645 | Dynamic Summary visualization |

#### Integrations & Enhancements

| Jira ID | EPIC Title |
|---|---|
| PVA-451 | PV Analytics Enhancements |
| PVA-665 | PVA Integration with external plugins/APIs |
| PVA-1193 | FAERS Spotfire Data Analysis |
| PVA-1319 | Integration with PVCM |
| PVA-1674 | Version upgrade for Spotfire and Technical enhancements |

#### Security & Compliance

| Jira ID | EPIC Title |
|---|---|
| PVA-22591 | PII Handling in PVA |
| PVA-23663 | Blinded Security in PVA |
| PVA-24506 | Security Team findings for PVA |
| PVA-24523 | User unable to receive emails - Corcept Production |

---

### Quick Lookup by Theme

#### Alert & Detection
- PVS-1 · PVS-105 · PVS-11045 · PVS-64338 · PVS-51975 · PVS-72130

#### Signal Management
- PVS-14 · PVS-522 · PVS-525 · PVS-685

#### Integrations
- PVS-781 (FAERS) · PVS-798 (EVDAS) · PVS-944 (Literature) · PVS-5954 (JADER) · PVS-69129 (Embase) · PVS-305 (Vigibase) · PVS-18344 (PVCM) · PVS-2469 (VAERS) · PVA-1319 (PVCM) · PVA-1193 (FAERS Spotfire)

#### Performance
- PVS-5215 · PVA-24245

#### Security & Compliance
- PVS-5364 (GDPR) · PVS-88825 (Vulnerability) · PVA-22591 (PII) · PVA-23663 (Blinded Security) · PVA-24506

#### UI / Configuration
- PVS-1630 · PVS-2458 · PVS-9541 · PVS-4581 · PVS-961

#### Spotfire / PVA Visualizations
- PVA-283 · PVA-1674 · PVA-3 through PVA-15 (core viz suite)

---

*Last updated from source file. For live status, query Jira with `project in (PVS, PVA) AND issuetype = Epic`.*

---

## Appendix C — Screen terminology notes

- **Due date on screen.** PV Signal does not display or store "Due Date" on the UI. Alert listings show
  **Due In (Days)**; PVS Aggregate Overdue Management shows **Late By**. `dueDate` / `detectedDate` exist only in
  Product Event History (developer-verification fields). A bug or document written in "Due Date" language must be
  translated to these screen terms before it is tested. *(From the Release 6.1.1.5 test-area analysis,
  21-Aug-2026.)*
