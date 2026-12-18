# sales7 — PVS 7.6 (upgraded from 7.1.2) triage runbook

High-priority sales env. Built 2026-11-21 from a live read-only check plus a sweep of
release_7.6 git history and PVS Jira (env/config/upgrade tickets). Verify cited code on the
current branch before fixing from a pattern.

## Env facts (verified 2026-11-21)
- Host 10.101.0.81 (ec2-user, ~/Downloads/sales.pem). Containers: `pvs`, `pvs-angular` (nginx),
  `pvcc`, `ror_prr`. PVR is NOT on this host (`pvreports.url = https://pvr-sales7.sales.rxlogix.com`).
- Config: `~/apps/.signal/config.groovy` (mounted at /opt/prod/conf/.signal). Pre-upgrade 7.1.2
  backup: `config_191126.groovy`. server.xml: `~/apps/.signal/server.xml`.
- App log: `~/apps/.signal/pvsignal-<containerId>-<dd-Mon-yyyy>.log` (UTC). Tomcat: `~/Logs/`
  (catalina.<date>.log, localhost_access_log.<date>.txt).
- JDK 21.0.13. Image tag `pvs`. Valkey `master.valkey-sales7-sales...usw1` (rediss).
- **`IS_MT_ENV = false`, `DEFAULT_TENANT_ID = 1`** → single-tenant 7.6 (envs.yml says is_mt:true —
  wrong). Consequences: no FORCE RLS, the PVS-106079 bigint boot conversion does NOT run, all data
  is tenant 1. Logs still print "[MT]" lines; ignore that.
- Postgres `pvsdb-sales7`, schema `pvs_web_app`. Oracle marts on `pvdh01-sales7` service pvitest;
  schemas are a clone named `PVCM_*_51_FORMAL` (pva user = PVCM_PVR_DB_51_FORMAL). Oracle tables
  showing 2025 dates may be clone leftovers, not live data.
- Integrated datasources: pva, faers, eudra (EVDAS = same DSN as pva), vaers, vigibase, jader, spotfire.

## Evidence commands (read-only)
```
cd ~/projects
E="pvs_bug_factory/.venv/bin/python -m pvs_bug_factory.products.pvs.environments.evidence"
$E pg     --env https://pvs-sales7.sales.rxlogix.com --tenant -99999 --sql "..."   # --env takes a URL, not 'sales7'
$E oracle --env https://pvs-sales7.sales.rxlogix.com --source pva  --sql "..."
$E scheduler --env https://pvs-sales7.sales.rxlogix.com                         # Quartz alive / OOM
```
Table names: Configuration = `rconfig`, ExecutedConfiguration = `ex_rconfig`, prechecks =
`system_pre_config`, profile = `user_profile`. `vw_admin_app_config` is NOT in pvs_web_app.

## Boot history 2026-11-21 (what already went wrong here)
1. 06:47 boot fail: Redis pointed at **devmt** Valkey (copied config) → `RedisConnectionException ...
   devmt-valkey` → `BeanCreationException 'cacheRedissonClient'`. Fixed by switching `grails.redis.host`.
2. 07:30 boot fail: Liquibase `PVS-99795-008` → `Driver oracle.jdbc.OracleDriver returned null for URL:
   jdbc-secretsmanager:oracle:...` (Secrets Manager JDBC wrapper not registered / secret unresolved).
3. 07:53 / 08:46 boot OK ("Booting the PVS application completed").

## Open issues found live (2026-11-21 ~10:10 UTC)
| # | Symptom | Cause | Fix |
|---|---|---|---|
| 1 **BLOCKER** | All scheduled aggregate alerts for tenant 1 never run; log repeats `[MT] precheck held aggregate configuration 3350 of tenant 1 (pva,faers,eudra)` (276x since boot). 3 due configs, oldest due 2026-11-15. | Mandatory `USER_PROFILE` precheck `running=false`: `Non Valid Query (ICR) 'PVS-Qual-Exclude-Non-Valid-Query' does not exist in PVR` + same for `'PVS-Quan-Exclude-Non-Valid-Query'`. 7.1.2 had these in `pvreports.nonValidQueryName.qual/.quan`; upgrade changeset (PVS-97534) copied them onto User Profile "Drug" (id 397242). PVR (pvr-sales7) returns empty for those names. 7.1.2 never validated them. | Create both queries in PVR (tenant 1) **or** edit PVS User Profile "Drug" → pick existing Non-Valid queries. Precheck job reruns every 5 min (`system.precheck.configuration.job.interval`), then alerts pick up. Code: `PreCheckService.applyUserProfilePrecheckStatus`, `AlertService.isPreCheckVerified`. |
| 2 | Spotfire health pings `sf-app-sales5` | `spotfire.server = 'sf-app-sales5.sales.rxlogix.com'` copied from sales5 | Point to sales7 Spotfire; check `spotfire.libraryRoot/libraryFolder` (no literal `{TENANT_ID}`, PVS-106927) and that `dataSources.spotfire.username` ≠ pva user (PVS-105466). |
| 3 | `Lambda Health Check Failed: ... FunctionName cannot be empty` (every cycle) | An empty `*.aws.lambda.arn` (likely `pvs.ml.stats` / `pvs.ml.dss`) in config | Fill ARN or leave if EBGM/DSS unused (both prechecks disabled here). Noise unless ML stats needed. |
| 4 | `Failed to set tenant context for tenantId=1 — PLS-00306 wrong number or types of arguments in call to 'SET_CONTEXT'` | App calls `{ call PKG_MART_SET_CONTEXT.SET_CONTEXT(?) }` on Oracle marts. pva's package takes 1 NUMBER (OK), so another datasource (suspect eudra/EVDAS user or spotfire) resolves a different SET_CONTEXT. PVS-106082: `MASTER_SCRIPT_EVDAS.XML` lacked MT/VPD steps. | Check `all_arguments` for SET_CONTEXT as each datasource user; run the 7.6 EVDAS MT/VPD delta. Non-fatal (proceeds without context). |
| 5 | `Reading EVDAS alert fields from VW_AGG_RPT_FIELD_MAPPING failed for tenant 1` → ORA-00942 | View missing on EVDAS schema (same incomplete EVDAS delta as #4) | Falls back to AGG_RPT_FIELD_MAPPING; fix with EVDAS DB delta. |
| 6 | System views 7547/7548/7555/7556 refresh: `NullPointerException: Cannot invoke method split() on null object`; DMV views: `HibernateOptimisticLockingFailureException` at boot | NPE cause unknown (a null field in view config); optimistic lock = concurrent boot refresh (benign) | Investigate if users report broken views. Compare with rationale-label AIOOBE pattern. |
| 8 (2026-11-23, reported by Abhay Goel) | "User Groups could not be added to PVR"; `GET /signal/group/addGroupsToReports` 500; log: `412 on POST .../reports/public/api/userRest/copyBulkUserGroups: "Tenant Id is missing in incoming request"` | Deployed build `82e630f` (PV Signal 7.6 24_02_20261116, 16-Nov 11:16 UTC) predates PVS-106540 (PR #21278, merged to release_7.6 17-Nov, commits cbdee213d5 + 33abd71db9): `ReportIntegrationService.postFormIdempotent` sends no `X-TENANT-ID` / public token; PVR 7.6 `TenantInterceptor` requires it. Verified via javap on the deployed class. "Copy Users to PVR" (copyBulkUsers) uses the same method → same failure. | Code fix only (no config workaround): deploy a release_7.6 build ≥ e0729e9b0d. **PATCHED 2026-11-23 10:04 UTC** (user-approved): cherry-picked cbdee213d5+33abd71db9 onto 82e630f, swapped `ReportIntegrationService` family (29→30 classes, md5 3b63a0d3…) into `pvs`, restarted; boot OK 10:10:36. Backup + patch tar on host: `~/sales7_patch_backup_82e630f/`. A redeploy wipes the patch — use a build ≥ e0729e9b0d. |
| 9 (2026-11-23, Abhay Goel) | No email for any alert/review action. Log: `AppTenantMailService Sending email failed for tenant 1 via 1` + `GrailsMailException: mail message builder was constructed without a message content render so cannot render views` (EmailService.groovy:181 body(view:)). Since ≥21-Nov. | PVS-106920: mail-oauth 7.6.0-M4 registers graph/oauth builder factories without `mailMessageContentRenderer`; fix 3a96f4d18a (PR #21547, 17-Nov) not in 82e630f. Ticket is "Code Rejected" only because BQA then hit AADSTS7000215 (bad secret) — the code fix works. Also: `grails.mail.oAuth.client_id` had a leading U+200B (len 37) in PV Admin DB (VW_ADMIN_APP_CONFIG tenant 1) AND config.groovy:306. Mail token (mail_oauth_token id 399665) expired 21-Nov 14:38, never refreshed (sends died before token step). | **PATCHED 10:23 UTC**: `WEB-INF/classes/spring/resources.groovy` (loaded as script, no .class) replaced with 82e630f + fix (md5 3c95796a…); config.groovy:306 ZWSP removed (backup `config.groovy.bak_20261123_PVS-106920`); restart, boot OK 10:29:24. PV Admin client_id still needs re-typing by admin. If refresh fails → re-authorize mail in Control Panel. Grep tip: filter by line number, not `awk $2>=time` (stack lines have no timestamp). |
| 9b (2026-11-23 10:32) | After the code patch, the mail now builds and fails at the token step: `OAuth2AccessTokenErrorResponse invalid_grant AADSTS70000: Provided grant is invalid or malformed` (MailOAuthService.refreshAccessToken) | PVS mail OAuth config was copied from another env: client_id `​2b5eeb0f-…` + tenant_id `common` + literal `${grails.serverURL}` callback, while PV-ADMIN/PVR/PV-INTAKE (same secret hash) use client `2c305ce8-c9c5-45d6-8b81-40021206b7b5`, tenant `2a1885d2-f228-4b47-b166-5d873029a13d` | **FIXED 10:40 UTC** (user-approved SQL): `PVCM_PVR_DB_51_FORMAL.APP_CONFIG` ids 11353/11354/11361 (PVS) updated; backup JSON `~/sales7_patch_backup_82e630f/app_config_pvs_mail_backup_20261123.json`; config.groovy lines 306/312/561 mirrored (backup `config.groovy.bak2_20261123_mail_oauth`); restart, boot 10:45:58. Next: re-authorize mail (Control Panel) if refresh still fails; Azure app 2c305ce8 must list redirect URI `https://pvs-sales7.sales.rxlogix.com/signal/mailOAuth/callback`. |
| 11 (2026-11-23) | Dashboard shows two "Case Lookup" widgets | 7.1.2 kept Case Lookup at `pvWidgetChart-14`; 7.5/7.6 (a7214cc8cd) moved it to `-15` and made `-14` "Configuration Library". Upgraded `dashboard.config_json` still has `-14` = caseLookup; 7.6 never remaps `-14` (DashboardController.buildDashboardWidgetConfig only rewrites 7/13/15), and `-15` comes from the catalogue → two lookups, no Config Library. 7/11 dashboards affected, 5 show both. No migration remaps. Cf. PVS-105921 (closed, no RCA). | Data fix: replace `-14` entry with the catalogue's Configuration Library entry where `-14.content.type='pvCaseLookup'`; product fix: upgrade migration/remap. Users can close the extra widget meanwhile. RCA only — not applied. |
| 12 (2026-11-23) | FAERS EB05/EB95/EBGM missing from field-config sheet and FAERS business rules (VAERS/VigiBase same) | Boot log `Alert fields saved ... FAERS:9, VIGIBASE:5, VAERS:5`. DB package `INSERT_AGG_RPT_FIELD_MAPPING_FAERS.SQL` (empty-table only) seeds 9 count fields; app's full seed `defaultAggregateField_FAERS.sql` (25 rows incl. eb05/eb95/ebgmFaers) also runs only `if (count <= 0)` → skipped. Same for VAERS/VIGIBASE (DB 6 vs app 15). Flags `statistics.faers.enable.ebgm=true` are fine. Bug-factory mart creds (PVS_FAERS_SALES7 etc.) give ORA-01017 — can't read marts directly. | Insert missing rows (by NAME not exists) from the app seed into each mart's AGG_RPT_FIELD_MAPPING, then rebuild field cache (restart). Product fix: seed must merge missing rows, not skip non-empty table. RCA only — not applied. |
| 13 (2026-11-23 15:30Z) | **Env redeployed by someone else**: new PVS WAR `Local-76fee31` (commit 76fee31, release_7.6, 23-Nov 10:44) booted 14:19/14:28Z. It natively contains PVS-106540 + PVS-106920, so the 82e630f class-swap patches are superseded. Dashboards -14/-15 data fixed by someone (between 12:56 and 15:22Z). EB05/EB95/EBGM rows were added to all 3 marts (FAERS ids 10-12, VAERS 21-23, VB 7-9) and are loaded: `FAERS:12, VIGIBASE:8, VAERS:8`. | Marts are NOT on pvdh01: FAERS `faers-bqacommon.dv.rxlogix.com:1521/FAERSDB` (PVS_FAERS_SALES7), VAERS+JADER `vaers-bqacommon...:1521/PVSQADB2` (PVS_VAERS_SALES7), VB `vigibase-bqacommon...:1521/pvsvgval` (PVS_VB_SALES7). envs.yml DSNs are wrong, hence ORA-01017; use scratchpad faersfix/mart.py pattern. |
| 14 (2026-11-23) | Drill-down to case series / case line listing fail (Safety SMQ and others) | App 76fee31 includes PVS-106771 (d7912ce98c): `p_case_drill_down` has 23 args (+`p_non_valid_query_id`). PVA `PKG_PVS_CASE_DRILL_DOWN` spec still has 22 → `PLS-00306 wrong number or types of arguments` (10× after 14:28 boot). At 15:28:24Z someone recompiled the package: body INVALID (lines wrapped mid-token, e.g. `gn_inc`/`lude_who_drugs` line 1876-1877, `E`/`ND`, ORA-00911 line 718): script mangled by line wrapping. | Deploy PVS-106771 DB spec+body (pvs_app_db SAFETY_SOURCE/REDEPLOYABLE/PACKAGES) from an unwrapped file; verify spec has 23 args and body VALID. Someone was mid-deploy at 15:28; coordinate. |
| 15 (2026-11-23) | Email not received (all alert types: SMQ, external-data-source) | My 10:39 APP_CONFIG fix was overwritten at 14:13:15Z by a bulk rewrite of all mail rows (modified_by 11754038); config.groovy rewritten 12:15Z. PVS client_id is back to `2b5eeb0f…`, while PV-ADMIN/PVR/INTAKE use `2c305ce8…`. Every send fails with `AADSTS70000 invalid_grant` at token refresh. | Proof that the fix works: after the 10:43Z boot, 22 sends ran with 0 failures until the 12:19Z boot reloaded the reverted value; the mail_oauth_token row was refreshed OK at 10:47:21Z. **No sign-in needed**: the stored refresh token was issued to 2c305ce8. 15:5xZ: re-applied APP_CONFIG id 11354 + config.groovy:306 → 2c305ce8 (backups `app_config_pvs_mail_backup_20261123_r2.json`, `config.groovy.bak3_20261123_mail_client_id_r2`). secret_val matches PV-ADMIN/PVR/INTAKE. PVS restarted 15:55Z (boot OK 15:59:50, 76fee31). Source of the reverts: `PVCM_SERVICE_51_FORMAL.APP_CONFIG` (PV Admin's master copy) had PVS client_id 2b5eeb0f, saved 12:15:20Z. Fixed there too at 16:01Z (row 11354; backup `app_config_SERVICE_pvs_mail_backup_20261123.json`; login = secret `sales/sales7/service`, since the PVA user has only SELECT). |
| 16 (2026-11-24) | CIOMS report empty | PVS only links to PVR `report/exportSingleCIOMS`. PVR checks existence in mart `DV_C_IDENTIFICATION`, but the report reads `V_SAFETY_IDENTIFICATION` → `PVCM_SERVICE_51_FORMAL.c_identification`, where CASE_NUM is NULL for 19,782 of 21,357 rows (e.g. case_id 90058 = 20220800250). caseInfo is null → silent empty PDF. Works for cases that have CASE_NUM (20260400012). | Backfill CASE_NUM from the mart on (tenant_id, case_id, version_num): about 10,269 fillable, needs PVCM/DB owner approval. PVR defect: check and query use different tables. |
| 17 (2026-11-24) | No case data when opening case details from an email | Assigned-To email link has `version=null&alertId=null`. `SingleCaseAlertController.getAlertEmailData` builds a map with keys version/alertId; `SingleCaseAlertService.sendMailOfAssignedToAction` reads alert.caseVersion/alert.id (domain names) → null → ORA-01722 on GTT_INP_CASE_DETAILS. Since 495c035df7 (PVS-94698); not fixed on release_7.6. Some clicks also arrive with `&amp;`. | Code fix (read version/alertId). |
| 18 (2026-11-24) | Tenant name on the CMT export Criteria Sheet | PV Admin builds the workbook and Criteria Sheet; PVS only adds business-config sheets (BusinessConfigController.exportBusinessConfig). PVS exportCriteriaSheet has no tenant row. | Route to the PV Admin team (show tenant only on MT). |
| 19 (2026-11-24) | Extra space next to Patient in compare versions | Not pinned down. Either the plugin CSS `.wikEdDiffDelete{margin-right:5px}` plus the Date.parse branch in case_diff.js:185, or an extra unmatched Patient row (fixed by PVS-107381 aed475a3e9). | Need a screenshot or case number. |
| 10 | `ScimUserController Unknown exception ... username patch <uuid>` → `DuplicateKeyException ... User#23818` (hundreds/day since 21-Nov 10:23) | Azure SCIM PATCH user sync failing; pre-existing, unrelated to patches | Not yet investigated. |
| 7 | `S3 ... ai_reference/db_schema/tenant_1/... Forbidden` | Instance IAM role lacks S3 put/head on AI bucket | IAM fix (PCDP), only matters for AI features (cf. PVS-105013 "status 403" on sales6). |

## Known 7.6 env/config issues — check by symptom
**Boot / startup**
- Redis unreachable → boot fails (Redis mandatory since PVS-97133; old `pvs.cache.redis.enabled` ignored).
- `No bean named 'contextSource'` with SAML-only (`ldap.active=false`) → PVS-106030 (PR #21123).
- `MethodTooLargeException` → huge config block (PVS-104475). Typographic quotes in external config → compile fail (PVS-107235).
- `NoClassDefFoundError org/bouncycastle/...` with saml.active → 8b9480b4dd.
- Startup hangs loading settings → EBGM/PRR country subgroup enabled without PV Admin country list (PVS-105730).
- RLS reset changeset `1751788800-1` waits behind long queries → boot hangs (memory: rls-reset-blocks-boot).
- `No Session found for current thread` on deploy → PVS-107416.
- Liquibase `Validation Failed: 1 changesets check sum` `2022-11-15-alert-deletion-changes::1723016844-0021` → pre-req checksum refresh (PVS-105972, **7.1.x upgrade path**).
- `bigint conversion stopped ... set pvsignal.bigint.bootConvertMaxBytes` → only when IS_MT_ENV=true (not sales7 today; will bite if MT is switched on).

**DB / upgrade path (7.1.2 → 7.6)**
- Start the 7.1.2 app once before upgrading, or APP_CONFIG mart sync never ran → ORA-01403 in `F_PVS_CONFIG` during DB upgrade (PVS-107216).
- JADER/VAERS/FAERS alerts fail at 11% with ORA-01403 `F_PVS_CONFIG` → 7.6 APP_CONFIG workbook not loaded (IC keys `PQR_IC`, `IC_STR_*`, `IC_SUBGROUP_*`); upload in PV Admin + restart (PVS-106918/29/37).
- `operator does not exist: character varying = boolean` (Operational Metrics) → web-app Postgres pre-req not run, `evdas_history.is_undo` varchar (PVS-105284, Sales5).
- `SIGNAL_RMMS.STATUS` NOT NULL violation in Liquibase / MARK_RAN on unqualified information_schema → multi-schema Postgres (PVS-105972, PVS-105418).
- `tenant_id::bigint` cast fails on `AI_DISPOSITION_RESULT` (`'1.0000000000'`) → PVS-98943.
- Alert criteria layouts reset after upgrade → PVS-105919 backfill. Empty priority lists → PVS-106802 copy script.
- `create_partition_for_alert_config(numeric) does not exist` → `rconfig.id` numeric on upgraded DB; `::bigint` cast fix (5af57dbb5e).
- INVALID `P_EXEC_JSON_TO_TXN_BQ` / `P_PVD_DROP_UPDT_MIG_OBJECTS` after upgrade → drop (PVS-107331).
- PVS DB upgrade fails on `CODE_VALUE` / `PRODUCT_ASSIGNMENT_*` in both PVD and PVS marts → rename PVD copies `*_BKP` (PVS-106473/68).
- FAERS deleted cases empty → external tables never created; `METADATA_CREATION.SQL` + proc 1306 (PVS-106560).
- Installer: `required config-key is mismatched ... PVS_LDAP_CONTEXT_MANGER_DN` → use latest 7.6 build (PVS-107316).
- RabbitMQ replaced by SQS: 7.1.2 `rabbitmq.*` keys are dead; need `sqs.enabled`, `grails.aws.*`.

**Alerts stuck in Scheduled / not running**
- Precheck held → query `system_pre_config where enabled and not optional and not running` (see issue #1).
- `caseDetailsTemplate = "Drug"` in usergroup.profiles not a valid template (PVS-106579).
- FAERS waits while `PVS_PVD_SYNC = -1` / `FAERS_PROCESSED_QUARTER ≠ S3_FAERS_PROCESSED_QUARTER` → run AWS Data Load (PVS-107014).
- Duplicate stale `system_pre_config` rows → restart reseeds (PVS-105986/106354).
- No PVCC → `system.precheck.configuration.enable=false` (PVS-104396).
- After restart alerts stuck "In progress" → boot cleanup missing (PVS-106951).
- Integrated Safety+FAERS product-group alert returns 0 Safety rows → PVR `supported.datasource` lists jader/vaers/vigibase on pva login; PVR sets `DICT_GRP_DATA.IS_DELETED=1` (PVS-106447, sales6).
- Quartz job failures invisible in logs (memory: quartz-job-errors-invisible).

**Auth / SAML / session**
- Azure 403 "Invalid CORS request" on `/login/saml2/sso/{id}` → add `https://login.microsoftonline.com` to `grails.cors.allowedOrigins` (already set on sales7).
- IdP posts to old `/saml/...` URLs → 7.6 ACS `/login/saml2/sso/{registrationId}`, metadata `/saml2/service-provider-metadata/{registrationId}`; update IdP app.
- SAML ACS 403 → APP_CONFIG `excludeURLPatterns` with literal `${provider.name}` (memory: csrf-exclude-placeholder).
- `provider.name` must be set above its `${}` uses (memory: external-config-saml-provider-name-order).
- Cookie domain: sales7 uses `.rxlogix.com`; two envs in one browser clash on `current-tenant-id` (PVS-106018). Cookie `secure=true, sameSite=None` defaults.
- Angular logout 401 / JWT overwrites SAML session (PVS-105480). Keep-alive single failure logged users out (PVS-106376, pvs-ng #1482).
- "Tenant List" error on PVS NG, or PV Admin link loops → `pvs` and `pvs-angular`/PV Admin from different builds (PVS-104839 sales6, PVS-107111, PVS-105754).
- SSO user case mismatch can't log in (PVS-104913).

**Integrations**
- Spotfire: Data Analysis menu hidden (spotfire user = pva user, PVS-105466); `Property 'MI' not found` (double quotes in spotfire SQL keys, PVS-106772); `javax/xml/ws/Service` NoClassDefFound (PVS-106094); ORA-04061 PKG_PVR_APP_UTIL invalid (PVS-106593).
- Mail: Graph token gone = Azure secret expired `AADSTS7000215` (PVS-107343); "sent email to" = queued only (memory: graph-mail-outcome-invisible).
- ORA-20053 "PII not unmasked" in mining/EMR → `P_SET_PII_CONTEXT` / `is_job=0` workaround (PVS-106338/106716).
- Data load trigger needs `VW_PVS_ETL_LAST_SUCCESS` on PVA (PVS-105496).

**Performance / container**
- Slow + old-gen full: leaked `AWSSecretsManager*Driver` (PVS-105959 / PR #21179) → `jcmd 1 GC.class_histogram -all`.
- PVA pool on Tomcat defaults despite `dataSources.pva.properties` (PVS-106527).
- 502 via ALB → `keepAliveTimeout=75000` in server.xml (PVS-106376); gzip limited to JSON (memory: tomcat-compressible-mimetype).
- Tablespace/disk full (ORA-01652) common on sales/BQA envs — check `DB_FREE_SPACE_*` prechecks.
- JavaMelody kill_thread wedges Tomcat → 504 with healthy logs.

## Triage order for any new sales7 report
1. Reported time (UTC) → today's `pvsignal-*.log` around it; grep `ERROR|Caused by|ORA-|precheck held`.
2. Is it a recent boot? `grep "Booting the PVS application completed"`; container `StartedAt`.
3. Alert not running → `system_pre_config` blockers, then `rconfig.executing`, `ex_status`.
4. Screen error → access log status + matching stack; check build parity pvs vs pvs-angular.
5. Config diff vs `config_191126.groovy` (7.1.2) for keys renamed/moved in 7.6, and copied-env leftovers (sales5/devmt hostnames).
