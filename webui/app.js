"use strict";
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
// The product chosen in the top bar travels with every request (X-BF-Product); PV Signal by default.
// Starts in Settings → Default product; a top-bar switch holds for this browser session only.
let PRODUCT = (() => { try { return sessionStorage.getItem("bf_product") || ""; } catch(e) { return ""; } })();
let PRODUCTS = [];
const api = (p, o = {}) => fetch(p, {...o, headers: {...(o.headers || {}), "X-BF-Product": PRODUCT}}).then(r => r.json());
const prodInfo = (id = PRODUCT) => PRODUCTS.find(p => p.id === id) || {id, name: "PV Signal", project: "PVS", features: {}};
const hasFeature = f => (prodInfo().features || {})[f] !== false;
const fmt = n => n == null ? "—" : n >= 1e6 ? (n/1e6).toFixed(1)+"M" : n >= 1e3 ? (n/1e3).toFixed(1)+"k" : ""+n;
const ago = ts => { const s = Date.now()/1000 - ts; return s<60?Math.round(s)+"s":s<3600?Math.round(s/60)+"m":s<86400?Math.round(s/3600)+"h":Math.round(s/86400)+"d"; };
const esc = s => String(s??"").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

let TICKETS = [], KB = null, es = null, JIRA_BASE = "";
const tlink = k => JIRA_BASE
  ? `<a class="tlink" href="${JIRA_BASE}/browse/${encodeURIComponent(k)}" target="_blank" rel="noopener" title="Open ${esc(k)} in Jira">${esc(k)}</a>`
  : esc(k);
const VIEWS = {
  dashboard:{title:"Overview", sub:"Summary of ticket outcomes and token usage", load:loadDashboard},
  run:      {title:"Resolve Tickets", sub:"Start a run for a single ticket or a batch of tickets", load:loadRun},
  snyk:     {title:"Security Remediation", sub:"Scan a release, remediate vulnerabilities, validate the changes and open a PR", load:loadSnyk},
  test:     {title:"Verification", sub:"Verify tickets on an environment, post the evidence and remediate failures", load:loadTest},
  issues:   {title:"Issue Intake", sub:"Report a problem that has no Jira ticket for the agent to investigate", load:loadIssues},
  runs:     {title:"Activity", sub:"All runs, in progress and completed, with their logs", load:loadRuns},
  history:  {title:"Ticket History", sub:"All tickets processed by the agent", load:loadHistory},
  kb:       {title:"Knowledge Base", sub:"Patterns the agent has learned from previous tickets", load:loadKB},
  environments:{title:"Environments", sub:"Environment evidence sources: databases, SSH and logs", load:loadEnvs},
  settings: {title:"Settings", sub:"Defaults, budget and pipeline configuration", load:loadSettings},
  ticket:   {title:"Ticket Assistant", sub:"Ask questions about a ticket and its fix", load:()=>loadTicket(ROUTE_ARG)},
};

// Display labels for codes the server returns. The raw codes stay in logic and in badge class names.
const DECISION_LABEL = {OPEN_PR:"PR opened", RCA_ONLY:"Analysis only", FAILED:"Failed", RUNNING:"In progress",
  PARSE_ERR:"Unreadable result", VERIFIED:"Passed", "NOT VERIFIED":"Failed", INCOMPLETE:"Incomplete",
  PENDING:"Queued", "NOT RUN":"Not run"};
const decisionLabel = d => (!d || d === "?") ? "Unknown" : (DECISION_LABEL[d] || d);
// The gates passed (OPEN_PR) but no PR exists, e.g. the product runs with safety.open_prs: false or
// `gh pr create` failed. prs undefined = not known here, keep the plain label.
const noPr = (d, prs) => d === "OPEN_PR" && Array.isArray(prs) && !prs.length;
const outcomeBadge = (d, prs) => noPr(d, prs)
  ? `<span class="badge b-RCA_ONLY" title="The checks passed, but no pull request was opened. Run Finalize (needs pull requests switched on for this product) or open one from the Assistant.">Fix ready, no PR</span>`
  : `<span class="badge b-${esc(d||"?")}">${esc(decisionLabel(d))}</span>`;
// Root-cause verdicts as reported by the agent (snake_case codes) → display wording.
const VERDICT_LABEL = {code_bug:"Code defect", already_fixed:"Already fixed", non_reproducible:"Not reproducible",
  environment_issue:"Environment issue", configuration_issue:"Configuration issue", data_issue:"Data issue",
  external_dependency:"External dependency", duplicate:"Duplicate", not_a_bug:"Not a defect"};
const verdictLabel = v => !v ? "—" : (VERDICT_LABEL[v] || (v.charAt(0).toUpperCase() + v.slice(1).replace(/_/g, " ")));
// Product ids (e.g. "pvs, pvr") → names, for the scheduler line.
const productNames = ids => String(ids || "").split(",").map(x => x.trim()).filter(Boolean)
  .map(id => (PRODUCTS.find(p => p.id === id) || {name: id}).name).join(", ");
const RUN_STATUS_LABEL = {running:"In progress", done:"Completed", killed:"Stopped", failed:"Failed"};
const statusLabel = s => !s ? "Unknown" : (RUN_STATUS_LABEL[s] || (s.charAt(0).toUpperCase() + s.slice(1)));
const MODE_LABEL = {live:"Live", dry:"Preview (no changes)", "dry-run":"Preview (no changes)"};
const modeLabel = m => !m ? "" : (MODE_LABEL[m] || (m.charAt(0).toUpperCase() + m.slice(1)));

// Every SSH node of an env: the multi-node `hosts` list and/or the single `host`.
function sshHosts(ssh){ssh=ssh||{};const h=[].concat(ssh.host?[ssh.host]:[],ssh.hosts||[]);return h.filter((x,i)=>x&&h.indexOf(x)===i);}

/* ── modal / toast (replaces native confirm/alert/prompt) ── */
function modal({title, msg, choices}){
  return new Promise(res => {
    $("#modal-title").textContent = title || "";
    $("#modal-msg").textContent = msg || "";
    const box = $("#modal-choices"); box.innerHTML = "";
    (choices||[{label:"OK",value:true,primary:true}]).forEach(c => {
      const b = document.createElement("button");
      b.className = "btn" + (c.primary ? " btn--primary" : c.danger ? " btn--danger" : " btn--ghost");
      b.textContent = c.label;
      b.onclick = () => { $("#modal").hidden = true; res(c.value); };
      box.appendChild(b);
    });
    $("#modal").hidden = false;
  });
}
function promptModal(title, msg, def=""){
  return new Promise(res => {
    $("#modal-title").textContent = title;
    $("#modal-msg").textContent = msg || "";
    const box = $("#modal-choices"); box.innerHTML = "";
    const inp = document.createElement("input"); inp.value = def;
    $("#modal-msg").after(inp);
    const ok = document.createElement("button"); ok.className="btn btn--primary"; ok.textContent="Save";
    const no = document.createElement("button"); no.className="btn btn--ghost"; no.textContent="Cancel";
    ok.onclick = () => { $("#modal").hidden=true; inp.remove(); res(inp.value); };
    no.onclick = () => { $("#modal").hidden=true; inp.remove(); res(null); };
    box.append(no, ok); $("#modal").hidden=false; inp.focus();
  });
}
let toastT;
function toast(m){ const t=$("#toast"); t.textContent=m; t.hidden=false; clearTimeout(toastT); toastT=setTimeout(()=>t.hidden=true,3800); }

/* ── router ── */
let ROUTE_ARG = "";
function route(){
  const [v, arg] = (location.hash.slice(1) || "dashboard").split("?")[0].split("/");
  const view = VIEWS[v] ? v : "dashboard";
  ROUTE_ARG = decodeURIComponent(arg || "");
  $$(".view").forEach(s => s.hidden = s.dataset.view !== view);
  const navFor = view==="ticket" ? (/^ISSUE-\d+$/.test(ROUTE_ARG) ? "issues" : "history") : view;
  $$(".nav a").forEach(a => a.classList.toggle("active", a.dataset.nav === navFor));
  $("#view-title").textContent = view==="ticket" && ROUTE_ARG ? ROUTE_ARG+" — Assistant" : VIEWS[view].title;
  $("#view-sub").textContent = VIEWS[view].sub;
  // Pages a product does not support yet say so instead of failing on use.
  const need = {test: "test", snyk: "snyk", run: "fix"}[view];
  const banner = $("#banner");
  if (need && !hasFeature(need)) {
    banner.textContent = prodInfo().status === "planned"
      ? `${prodInfo().name} is planned. Its product pack is prepared but is not yet configured to run on this computer. Select another product to continue.`
      : `${VIEWS[view].title} is not yet available for ${prodInfo().name}. It currently supports PV Signal only.`;
    banner.hidden = false;
  } else banner.hidden = true;
  VIEWS[view].load();
}

/* ── product switch (top bar) ── */
async function initProducts(){
  let def = "pvs";
  try { const r = await fetch("/api/products").then(r => r.json()); PRODUCTS = r.products || []; def = r.default || "pvs"; }
  catch(e) { PRODUCTS = []; }
  if (!PRODUCTS.find(p => p.id === PRODUCT)) PRODUCT = def;
  const sel = $("#product-switch");
  sel.innerHTML = PRODUCTS.map(p => `<option value="${esc(p.id)}">${esc(p.name)} (${esc(p.project)})${p.status && p.status !== "live" ? " (" + esc(p.status.charAt(0).toUpperCase() + p.status.slice(1)) + ")" : ""}</option>`).join("")
    || '<option value="pvs">PV Signal (PVS)</option>';
  sel.value = PRODUCT;
  paintProduct();
  sel.onchange = () => {
    PRODUCT = sel.value;
    try { sessionStorage.setItem("bf_product", PRODUCT); } catch(e) {}
    paintProduct();
    toast(`Switched to ${prodInfo().name}`);
    route();
  };
}
const IS_PVR = () => PRODUCT === "pvr";
// PV Reports additions (Incident time, evidence files, log layout, PVR wording) appear only with PV Reports selected.
function applyPvrUi(){
  const on = IS_PVR();
  $$(".pvr-only").forEach(e => { e.hidden = !on; });
  $$("[data-pvr-placeholder]").forEach(e => {
    if (e.dataset.basePlaceholder === undefined) e.dataset.basePlaceholder = e.getAttribute("placeholder") || "";
    e.setAttribute("placeholder", on ? e.dataset.pvrPlaceholder : e.dataset.basePlaceholder);
  });
  $$("[data-pvr-text]").forEach(e => {
    if (e.dataset.baseText === undefined) e.dataset.baseText = e.textContent;
    e.textContent = on ? e.dataset.pvrText : e.dataset.baseText;
  });
}
function paintProduct(){
  applyPvrUi();
  const p = prodInfo();
  document.documentElement.style.setProperty("--product-color", p.color || "#0d6e74");
  document.title = `Bug Factory · ${p.name}`;
}
// Ticket keys typed for another product: offer to switch before running.
async function productForKeys(text){
  const keys = (text.match(/\b[A-Z][A-Z0-9]+-\d+\b/g) || []);
  const other = PRODUCTS.find(p => p.id !== PRODUCT && keys.some(k => k.startsWith(p.project + "-")));
  if (!other) return true;
  const go = await modal({title: `These tickets belong to ${other.name}`,
    msg: `The current product is ${prodInfo().name}, but ${keys.filter(k => k.startsWith(other.project + "-")).join(", ")} belong to ${other.name}. Switch to ${other.name} and start the run there?`,
    choices: [{label: "Cancel"}, {label: `Switch to ${other.name}`, value: true, primary: true}]});
  if (!go) return false;
  $("#product-switch").value = other.id; $("#product-switch").onchange();
  return true;
}
window.addEventListener("hashchange", route);

/* ── shared data ── */
async function refreshTokens(){
  const t = await api("/api/tokens");
  $("#s-consumed").textContent = fmt(t.consumed);
  $("#s-left").textContent = t.left==null ? "—" : fmt(t.left);
  return t;
}
let STATS = null;
async function refreshTickets(){ const r = await api("/api/tickets"); TICKETS = r.tickets; STATS = r.stats || null; return TICKETS; }

/* ── dashboard ── */
async function loadDashboard(){
  const [t, tk] = [await refreshTokens(), await refreshTickets()];
  // Counts come from the server over ALL tickets (the list is capped at 150). Fallback: the list.
  const s = STATS || {tickets:tk.length, pr_raised:tk.filter(x=>x.pr_urls&&x.pr_urls.length).length,
                      rca_only:tk.filter(x=>x.decision==="RCA_ONLY"&&!(x.pr_urls||[]).length).length,
                      failed:tk.filter(x=>x.decision==="FAILED").length, gates_passed_no_pr:[]};
  const noPr = s.gates_passed_no_pr || [];
  const tiles = [
    {label:"Tickets", value:s.tickets},
    {label:"PRs opened", value:s.pr_raised, cls:"tile--good",
     title: noPr.length ? `Tickets with a linked PR. ${noPr.length} additional tickets passed all quality gates but have no PR: ${noPr.join(", ")}` : "Tickets with a linked PR"},
    {label:"Analysis only", value:s.rca_only, cls:"tile--warn"},
    {label:"Failed", value:s.failed, cls:"tile--bad"},
    {label:"Tokens used", value:fmt(t.consumed)},
  ];
  $("#tiles").innerHTML = tiles.map(x=>`<div class="tile ${x.cls||''}"${x.title?` title="${esc(x.title)}"`:''}><div class="tile__label">${x.label}</div><div class="tile__value">${x.value}</div></div>`).join("");
  // token gauge
  const pct = t.budget ? Math.min(100, Math.round(t.consumed/t.budget*100)) : 0;
  const fill = $("#tok-fill"); fill.style.width = (t.budget?pct:6)+"%"; fill.classList.toggle("over", t.budget && t.consumed>t.budget);
  $("#tok-hint").textContent = t.budget ? `${pct}% of budget used` : "No budget set";
  $("#tok-legend").innerHTML = `<span>Tokens used <b>${fmt(t.consumed)}</b></span><span>Budget <b>${t.budget?fmt(t.budget):'—'}</b></span><span>Remaining <b>${t.left==null?'—':fmt(t.left)}</b></span><span title="Cached context that is re-read; not counted against the budget">Cache reads ${fmt(t.cache_read)}</span>`;
  $("#recent").innerHTML = tk.length
    ? `<div class="table-scroll"><table class="grid"><thead><tr><th>Ticket</th><th>Outcome</th><th>Verdict</th><th title="The agent's confidence in its root cause">Confidence</th><th>Tokens</th><th>Updated</th><th></th></tr></thead><tbody>${rowsHTML(tk.slice(0,8))}</tbody></table></div>`
    : '<span class="muted">No runs yet.</span>';
  wireRowButtons();
}

/* ── run ── */
async function loadRun(){
  $("#product").innerHTML = PRODUCTS.map(p=>`<option value="${esc(p.id)}">${esc(p.id)}</option>`).join("");
  $("#product").value = PRODUCT;
  const pj = prodInfo().project || "PVS";
  $("#input").placeholder = `${pj}-12345, or a JQL query such as: project = ${pj} AND fixVersion = 7.6 AND type = Bug`;
  $("#base").value = localStorage.getItem("def_base") || "";
  $("#env_url").value = localStorage.getItem("def_env") || "";
  refreshRuns();
  refreshNightly();
}
async function refreshNightly(){
  let n; try { n = await api("/api/nightly"); } catch(e){ return; }
  const tonight = (n.tonight||[]).map(x => `${tlink(x.ticket)} <a href="#runs/${x.run}" class="muted">#${x.run}</a>`).join(", ") || "None yet";
  $("#nightly-body").innerHTML = `
    <div><span class="badge ${n.enabled?"b-OPEN_PR":"b-RCA_ONLY"}">${n.enabled?"Enabled":"Disabled"}</span>
      Products: <b>${esc(productNames(n.products))}</b> · Window: <b>${esc(n.window)}</b> · Fix versions: <b>${esc(n.fix_versions)}</b> · Mode: <b>${esc(modeLabel(n.mode))}</b> · Limit: <b>${esc(n.max)}</b> per window · Jira analysis fields: <b>${n.jira_fields?"On":"Off"}</b></div>
    <div style="margin-top:6px">Status: ${esc(n.message||"Not yet checked")}${n.error?` <span class="tile--bad">${esc(n.error)}</span>`:""}</div>
    <div style="margin-top:6px">Started in the current window: ${tonight}</div>
    <div class="muted" style="margin-top:6px;overflow-wrap:anywhere">JQL: ${esc(n.jql)}</div>
    <div class="muted" style="margin-top:6px">Runs only while Bug Factory is running and this computer is awake.</div>`;
}
async function doRun(){
  const body = {input:$("#input").value.trim(), mode:$("#mode").value, base:$("#base").value,
                env_url:$("#env_url").value, product:PRODUCT, force_pr:$("#force_pr").checked,
                jira_fields:$("#jira_fields").checked, auto_audit:!$("#skip_audit").checked,
                include_processed:$("#include_processed").checked,
                incident_at:(()=>{ const v=IS_PVR() && $("#incident_at")?.value; if(!v) return "";
                  const d=new Date(v); return isNaN(d) ? "" : d.toISOString().slice(0,19)+"Z"; })()};
  if(!body.input) return toast("Enter a ticket key or a JQL query.");
  const evFiles = IS_PVR() ? [...($("#run-evidence")?.files||[])] : [];
  if(evFiles.length){
    if(!(await uploadEvidence(body.input, evFiles))) return;
    $("#run-evidence").value = "";
  }
  if(!(await productForKeys(body.input))) return;
  body.product = PRODUCT;
  if(body.mode==="live"){
    const ok = await modal({title:"Start a live run?", msg:"In Live mode, Bug Factory opens GitHub PRs and posts root cause analysis comments to Jira for verified fixes.",
      choices:[{label:"Cancel"},{label:"Start live run",value:true,primary:true}]});
    if(!ok) return;
  }
  const r = await api("/api/run",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  if(!r.ok) return toast("The run could not be started: "+(r.error||"unknown error"));
  toast("Run #"+r.run+" started."); openRun(r.run);
}
let WATCH_RUN=null;
const LOG_MAX = 4000;                       // lines kept on screen; the full log is one click away
let LOG_LINES = [], LOG_DROPPED = 0, LOG_PENDING = false;

function openRun(id){ location.hash = "#runs/" + id; }

// stream-json (chat, audit, self-heal) → readable lines; plain pipeline logs pass through.
function fmtLog(line, raw){
  if(raw || line[0] !== "{") return [line];
  let d; try { d = JSON.parse(line); } catch(e) { return [line]; }
  if(d.type === "system" && d.subtype === "init") return [`Session started · ${d.model||""} · ${d.cwd||""}`];
  if(d.type === "assistant"){
    const out = [];
    for(const b of (d.message?.content || [])){
      if(b.type === "text" && b.text?.trim()) out.push(b.text.trim());
      else if(b.type === "tool_use"){
        const i = b.input || {};
        const v = i.command || i.file_path || i.pattern || i.path || i.description || i.prompt || JSON.stringify(i);
        out.push(`Tool ${b.name}: ${String(v).replace(/\s+/g," ").slice(0,300)}`);
      }
    }
    return out;
  }
  if(d.type === "result")
    return [`Finished (${d.subtype||"done"}) · $${(d.total_cost_usd||0).toFixed(2)} · ${Math.round((d.duration_ms||0)/1000)}s`];
  return [];                                // tool results and other events: in "raw" / the full log
}
function pushLog(line){
  LOG_LINES.push(line);
  if(LOG_LINES.length > LOG_MAX){ LOG_DROPPED += LOG_LINES.length - LOG_MAX; LOG_LINES.splice(0, LOG_LINES.length - LOG_MAX); }
  if(!LOG_PENDING){ LOG_PENDING = true; requestAnimationFrame(renderLog); }
}
function renderLog(){
  LOG_PENDING = false;
  const l = $("#log"); if(!l) return;
  l.textContent = LOG_LINES.join("\n");
  const note = $("#log-note");
  note.hidden = !LOG_DROPPED;
  note.textContent = LOG_DROPPED ? `Showing the last ${LOG_MAX} lines; ${fmt(LOG_DROPPED)} earlier lines are hidden. Open the full log to view all lines.` : "";
  if($("#log-follow").checked) l.scrollTop = l.scrollHeight;
}
function watch(id){
  id = String(id); WATCH_RUN = id;
  $("#live-panel").hidden = false; $("#live-run").textContent = "Run #" + id;
  $("#live-full").href = "/api/log?run=" + id;
  LOG_LINES = []; LOG_DROPPED = 0; renderLog();
  if(es) es.close();
  const raw = $("#log-raw").checked;
  es = new EventSource("/api/stream?run=" + id);
  es.onmessage = e => { for(const l of fmtLog(e.data, raw)) pushLog(l); };
  es.addEventListener("end", () => { es.close(); refreshRuns(); });   // run exited: no reconnect + replay
  es.onerror = () => { if(es.readyState === EventSource.CLOSED) pushLog("[Log stream closed. The run may no longer exist.]"); };
  updateLiveStatus(); renderRuns();
}
function closeLog(){
  if(es) es.close();
  WATCH_RUN = null; $("#live-panel").hidden = true;
  if(location.hash.startsWith("#runs/")) location.hash = "#runs"; else renderRuns();
}

/* ── issues (no Jira ticket) ── */
let ISSUES = [], ISSUE_IMGS = [];
async function loadIssues(){
  const [r, envs] = await Promise.all([api("/api/issues"), api("/api/envs").catch(()=>({envs:[]}))]);
  ISSUES = r.issues || [];
  $("#is-repo").innerHTML = (r.repos||[]).map(x=>`<option>${esc(x)}</option>`).join("");
  $("#is-env-list").innerHTML = (envs.envs||[]).flatMap(e => (e.dns_urls||[]).map(u => `<option value="${esc(u)}">${esc(e.name)}</option>`)).join("");
  if(!$("#is-env").value) $("#is-env").value = localStorage.getItem("def_env") || "";
  if(!$("#is-reported").value){ const d=new Date(Date.now()-new Date().getTimezoneOffset()*6e4); $("#is-reported").value = d.toISOString().slice(0,16); }
  renderIssues();
}
function renderIssues(){
  const q = ($("#is-filter")?.value||"").toLowerCase();
  const rows = ISSUES.filter(i => !q || `${i.key} ${i.title} ${i.env_url||""}`.toLowerCase().includes(q));
  $("#is-body").innerHTML = rows.length ? rows.map(i => `<tr>
      <td><a href="#ticket/${esc(i.key)}">${esc(i.key)}</a></td>
      <td class="run-what">${esc(i.title||"")}</td>
      <td class="muted run-what">${esc((i.env_url||"—").replace(/^https?:\/\//,""))}</td>
      <td class="muted">${esc(i.base || (i.version ? "v"+i.version : "—"))}</td>
      <td class="muted">${esc((i.created||"").replace("T"," ").slice(0,16))}</td>
      <td>${i.turns||0}</td>
      <td class="muted">${i.last ? ago(i.last)+" ago" : "—"}</td>
      <td><a class="btn btn--sm" href="#ticket/${esc(i.key)}">Open assistant</a></td></tr>`).join("")
    : `<tr><td colspan="8" class="muted">No issues have been reported.</td></tr>`;
}
function addIssueImages(files){
  [...files].filter(f=>/^image\/(png|jpeg|gif|webp)$/.test(f.type)).forEach(f=>{
    if(f.size>8e6) return toast(f.name+" exceeds the 8 MB limit and was not attached.");
    const rd=new FileReader();
    rd.onload=()=>{ ISSUE_IMGS.push({name:f.name||"pasted.png", url:rd.result, b64:String(rd.result).split(",")[1]}); renderIssueImgs(); };
    rd.readAsDataURL(f);
  });
}
function renderIssueImgs(){
  $("#is-thumbs").innerHTML = ISSUE_IMGS.map((i,n)=>`<span class="chat-thumb"><img src="${i.url}" alt=""><button data-is-rm="${n}" title="Remove screenshot" aria-label="Remove screenshot">✕</button></span>`).join("");
  $$("[data-is-rm]").forEach(b=>b.onclick=()=>{ ISSUE_IMGS.splice(+b.dataset.isRm,1); renderIssueImgs(); });
}
async function createIssue(){
  const body = {title:$("#is-title").value.trim(), description:$("#is-desc").value.trim(), env_url:$("#is-env").value.trim(),
    version:$("#is-version").value.trim(), repo:$("#is-repo").value, reported:$("#is-reported").value,
    images:ISSUE_IMGS.map(i=>({name:i.name, b64:i.b64}))};
  if(!body.title) return toast("Enter a title for the issue.");
  if(!body.description) return toast("Enter a description of the problem.");
  const evFiles = IS_PVR() ? [...($("#is-evidence")?.files||[])] : [];
  if(evFiles.length) body.start = false;          // upload the evidence first, then investigate
  const btn=$("#is-create"); btn.disabled=true;
  let r; try { r = await post("/api/issues", body); } finally { btn.disabled=false; }
  if(!r.ok) return toast("The issue could not be created: "+(r.error||"unknown error"));
  if(evFiles.length){
    btn.disabled=true;
    try {
      if(!(await uploadEvidence(r.key, evFiles))) toast(`${r.key} created, but an evidence file failed. Attach it in the assistant and ask again.`);
      const s = await post("/api/chat/send", {ticket:r.key, mode:"ask", images:[], text:
        "Investigate this issue: find what fails, where and why, from the attached evidence files (read their summaries; " +
        "grep the raw logs for the time window and stack traces), the live evidence and the code. " +
        "Tell me the root cause and what the fix should be."});
      if(!s.ok) r.start_error = s.error || "the investigation could not be started";
    } finally { btn.disabled=false; }
    $("#is-evidence").value = "";
  }
  ISSUE_IMGS=[]; renderIssueImgs(); $("#is-title").value=""; $("#is-desc").value=""; $("#is-version").value="";
  toast(r.start_error ? `${r.key} created. The investigation could not be started: ${r.start_error}` : `${r.key} created. The agent is investigating.`);
  location.hash = "#ticket/"+encodeURIComponent(r.key);
}

/* ── screenshots: paste (⌘V / Ctrl+V) or drop anywhere on the Issues and chat pages ── */
function clipboardImages(dt){
  if(!dt) return [];
  const fromItems = [...(dt.items||[])].filter(i => i.kind === "file" && /^image\//.test(i.type)).map(i => i.getAsFile()).filter(Boolean);
  return fromItems.length ? fromItems : [...(dt.files||[])].filter(f => /^image\//.test(f.type));
}
/* ── performance evidence (HAR / AWR): summarized on this computer, the raw HAR is never kept ── */
const EVIDENCE_RE = /\.(har|html?|log|txt|out|gz)$/i;
async function uploadEvidence(ticket, files){
  files = [...files].filter(f => EVIDENCE_RE.test(f.name));
  if(!files.length) return true;
  if(!/^[A-Z][A-Z0-9]+-\d+$/.test(ticket||"")){ toast("Evidence files need a single ticket key, not a JQL query."); return false; }
  for(const f of files){
    const max = /\.har$/i.test(f.name) ? 100 : /\.html?$/i.test(f.name) ? 20 : 1024;
    if(f.size > max*1024*1024){ toast(`${f.name} is larger than ${max} MB.`); return false; }
    toast(`Uploading and summarizing ${f.name} (${(f.size/1048576).toFixed(1)} MB)…`);
    let r;
    try {   // the file is the raw body: streamed to disk, never base64 or JSON
      r = await fetch(`/api/evidence/raw?ticket=${encodeURIComponent(ticket)}&name=${encodeURIComponent(f.name)}`,
                      {method:"POST", body:f, headers:{"Content-Type":"application/octet-stream", "X-BF-Product": PRODUCT}}).then(x => x.json());
    } catch(e){ r = {ok:false, error:String(e)}; }
    if(!r.ok){ toast(`${f.name} could not be summarized: ${r.error||"unknown error"}`); return false; }
    toast(r.kind === "har" ? `HAR summarized (captured from ${r.started||"an unknown time"}). The raw file was deleted.`
        : r.kind === "awr" ? `AWR report summarized (${r.window||"window unknown"}).`
        : `Log summarized: ${(r.lines||0).toLocaleString()} lines, ${(r.errors||0).toLocaleString()} errors, ${r.first||"?"} → ${r.last||"?"}.`);
  }
  return true;
}
function imageSink(){
  const v = (location.hash.slice(1) || "").split("/")[0];
  return v === "issues" ? addIssueImages : v === "ticket" ? addImages : null;
}
function takeImages(files, sink){
  const ok = files.filter(f => /^image\/(png|jpeg|gif|webp)$/.test(f.type));
  if(files.length && !ok.length) return toast("Only PNG, JPEG, GIF and WebP images can be attached.");
  sink(ok); toast(ok.length === 1 ? "Screenshot attached." : ok.length + " screenshots attached.");
}
document.addEventListener("paste", e => {
  const sink = imageSink(); if(!sink) return;
  const imgs = clipboardImages(e.clipboardData);
  if(!imgs.length) return;                    // plain text pastes as usual
  e.preventDefault(); takeImages(imgs, sink);
});
document.addEventListener("dragover", e => { if(imageSink() && [...(e.dataTransfer?.types||[])].includes("Files")){ e.preventDefault(); document.body.classList.add("drop-on"); } });
document.addEventListener("dragleave", e => { if(!e.relatedTarget) document.body.classList.remove("drop-on"); });
document.addEventListener("drop", e => {
  document.body.classList.remove("drop-on");
  const sink = imageSink(); if(!sink) return;
  const ev = [...(e.dataTransfer?.files||[])].filter(f => EVIDENCE_RE.test(f.name));
  if(IS_PVR() && ev.length && CHAT.ticket && location.hash.startsWith("#ticket")){ e.preventDefault(); uploadEvidence(CHAT.ticket, ev); return; }
  const imgs = clipboardImages(e.dataTransfer);
  if(!imgs.length) return;
  e.preventDefault(); takeImages(imgs, sink);
});

/* ── runs ── */
let RUNS = [], RUNS_T = null;
async function refreshRuns(){
  try { RUNS = (await api("/api/runs?limit=200")).runs || []; } catch(e) { return; }
  updateRunningBadge(); renderRuns(); updateLiveStatus(); renderActiveRuns();
}
async function loadRuns(){
  const id = /^\d+$/.test(ROUTE_ARG) ? ROUTE_ARG : "";
  if(id && id !== WATCH_RUN) watch(id);
  if(!id && WATCH_RUN) { if(es) es.close(); WATCH_RUN = null; $("#live-panel").hidden = true; }
  await refreshRuns();
  clearInterval(RUNS_T);
  RUNS_T = setInterval(() => { if(location.hash.startsWith("#runs")) refreshRuns(); else clearInterval(RUNS_T); }, 5000);
}
function runWhat(r){
  const t = r.ticket || ((r.input||"").match(/[A-Z][A-Z0-9]+-\d+/)||[])[0];
  const txt = esc(r.input || "");
  return t ? txt.replace(esc(t), tlink(t)) : txt;
}
function renderRuns(){
  const body = $("#runs-body"); if(!body) return;
  const q = ($("#runs-filter")?.value||"").toLowerCase(), st = $("#runs-status")?.value||"";
  const rows = RUNS.filter(r => (!st || r.status === st)
    && (!q || `${r.id} ${r.input||""} ${r.mode||""} ${r.ticket||""}`.toLowerCase().includes(q)));
  body.innerHTML = rows.length ? rows.map(r => `<tr class="${String(r.id)===WATCH_RUN?"sel":""}">
      <td><a href="#runs/${r.id}">#${r.id}</a></td>
      <td><span class="badge b-${esc(r.status||"")}">${esc(statusLabel(r.status))}</span></td>
      <td>${esc(modeLabel(r.mode))}</td>
      <td class="run-what" title="${esc(r.input||"")}">${runWhat(r)}</td>
      <td class="muted" title="${new Date(r.created*1000).toLocaleString()}">${ago(r.created)} ago</td>
      <td class="muted">${r.updated ? ago(r.updated)+" ago" : "—"}</td>
      <td class="muted">${r.log_bytes ? (r.log_bytes >= 1048576 ? (r.log_bytes/1048576).toFixed(1)+" MB" : Math.max(1, Math.round(r.log_bytes/1024))+" KB") : "—"}</td>
      <td><div class="rowbtns"><a class="btn btn--sm" href="#runs/${r.id}">${r.status==="running"?"View progress":"View log"}</a>
        ${r.status==="running"?`<button class="btn btn--danger btn--sm" data-kill="${r.id}">Stop run</button>`:""}</div></td>
    </tr>`).join("") : `<tr><td colspan="8" class="muted">No runs match the current filter.</td></tr>`;
  $$("[data-kill]").forEach(b => b.onclick = () => killRun(b.dataset.kill));
}
function updateRunningBadge(){
  const n = RUNS.filter(r => r.status === "running").length, b = $("#nav-running");
  if(b){ b.hidden = !n; b.textContent = n; }
}
function updateLiveStatus(){
  if(!WATCH_RUN) return;
  const r = RUNS.find(x => String(x.id) === WATCH_RUN);
  const s = $("#live-status");
  s.textContent = r ? statusLabel(r.status) : ""; s.className = "badge" + (r ? " b-" + r.status : "");
  $("#live-kill").hidden = !(r && r.status === "running");
  if(r) $("#live-run").textContent = `Run #${r.id} · ${modeLabel(r.mode)} · ${r.input||""}`.slice(0, 120);
}
function renderActiveRuns(){
  const box = $("#run-active"); if(!box) return;
  const act = RUNS.filter(r => r.status === "running");
  box.innerHTML = act.length
    ? `<div class="run-active-list">${act.map(r => `<a href="#runs/${r.id}"><span class="badge b-running">In progress</span> #${r.id} · ${esc(modeLabel(r.mode))} · ${esc((r.input||"").slice(0,90))} <span class="muted">Started ${ago(r.created)} ago</span></a>`).join("")}</div>`
    : '<span class="muted">No runs in progress.</span>';
}
async function killRun(id){
  if(!id) return;
  const ok=await modal({title:"Stop run #"+id+"?",
    msg:"All processes belonging to this run are terminated, and its worktrees and temporary files are removed. This action cannot be undone.",
    choices:[{label:"Cancel"},{label:"Stop run",value:true,danger:true}]});
  if(!ok) return;
  const r=await api("/api/kill",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({run:id})});
  toast(r.ok ? `Run stopped. Processes terminated: ${(r.killed_pids||[]).join(", ")||"none"}. Tickets cleaned up: ${(r.tickets||[]).length}.` : "The run could not be stopped: "+(r.error||"unknown error"));
  refreshRuns();
}
async function doKillTicket(t){
  const ok=await modal({title:"Stop the run for "+t+"?",
    msg:"All processes of the active run that includes "+t+" are terminated, and its worktrees and temporary files are removed. This action cannot be undone.",
    choices:[{label:"Cancel"},{label:"Stop run",value:true,danger:true}]});
  if(!ok) return;
  const r=await api("/api/kill",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ticket:t})});
  toast(r.ok ? `Run stopped. Processes terminated: ${(r.killed_pids||[]).join(", ")||"none"}.` : "The run could not be stopped: "+(r.error||"unknown error"));
  refreshRuns(); if(location.hash.startsWith("#history")) loadHistory();
}

/* ── history ── */
async function loadHistory(){ await refreshTickets(); renderHistory(); }
function renderHistory(){
  const q = ($("#filter")?.value||"").toLowerCase();
  const dec = $("#filter-dec")?.value||"";
  const rows = TICKETS.filter(t => (!q || t.ticket.toLowerCase().includes(q)) && (!dec || t.decision===dec));
  $("#tick-body").innerHTML = rows.length ? rowsHTML(rows) : `<tr><td colspan="7" class="muted">No tickets match the current filter.</td></tr>`;
  wireRowButtons();
}
function rowsHTML(rows){
  return rows.map(t=>{
    const d=t.decision||"?"; const conf=t.confidence!=null?Math.round(t.confidence*100)+"%":"—";
    const tok=t.tokens?fmt(t.tokens.consumed):"—"; const draft=t.draft?'<span class="draft">Draft</span>':'';
    const heal=(d==="FAILED"||d==="RCA_ONLY"||d==="PARSE_ERR");
    return `<tr>
      <td>${tlink(t.ticket)}</td>
      <td>${outcomeBadge(d, t.pr_urls)}${draft}</td>
      <td>${esc(verdictLabel(t.verdict))}</td><td>${conf}</td><td>${tok}</td>
      <td class="muted">${t.mtime?ago(t.mtime):""}</td>
      <td><div class="rowbtns">
        <a class="btn btn--sm" href="#ticket/${encodeURIComponent(t.ticket)}" title="Ask questions about this ticket's fix, attach screenshots and request follow-up changes">Assistant</a>
        ${d==="RUNNING"?`<button class="btn btn--danger btn--sm" data-act="kill" data-t="${t.ticket}" title="Stop this run and remove its temporary files">Stop run</button>`:""}
        <div class="rowmenu"><button class="btn btn--sm btn--ghost rowmenu__btn" type="button" aria-haspopup="menu" aria-expanded="false" aria-label="More actions for ${esc(t.ticket)}" title="More actions"><svg class="nav__ic"><use href="#i-more"/></svg></button>
        <div class="rowmenu__pop" role="menu" hidden>
        <button class="btn btn--ghost btn--sm" role="menuitem" data-act="resume" data-t="${t.ticket}" title="Resume processing this ticket from where it stopped">Resume</button>
        <button class="btn btn--ghost btn--sm" role="menuitem" data-act="heal" data-t="${t.ticket}" ${heal?"":"disabled"} title="Retry the ticket or diagnose a pipeline failure">Recover</button>
        <button class="btn btn--ghost btn--sm" role="menuitem" data-act="audit" data-t="${t.ticket}" ${d==="OPEN_PR"&&hasFeature("audit")?"":"disabled"} title="${hasFeature("audit")?"":"Not available for "+esc(prodInfo().name)+": the review skills are PV Signal specific. "}Detailed line-by-line review of this ticket's PR (the diff-checker review)">Review PR</button>
        <button class="btn btn--ghost btn--sm" role="menuitem" data-act="finalise" data-t="${t.ticket}" ${d==="RUNNING"||!hasFeature("finalise")?"disabled":""} title="${hasFeature("finalise")?"":"Not yet available for "+esc(prodInfo().name)+". "}Validate or rebuild the fix, confirm it with a control run, apply the diff-checker review findings, complete the PR and update the Jira analysis comment and fields. The Jira ticket status is not changed.">Finalize</button>
        </div></div>
      </div></td></tr>`;
  }).join("");
}
function wireRowButtons(){
  $$('[data-act="resume"]').forEach(b=>b.onclick=()=>doResume(b.dataset.t));
  $$('[data-act="heal"]').forEach(b=>b.onclick=()=>doHeal(b.dataset.t));
  $$('[data-act="audit"]').forEach(b=>b.onclick=()=>doAudit(b.dataset.t));
  $$('[data-act="finalise"]').forEach(b=>b.onclick=()=>doFinalise(b.dataset.t));
  $$('[data-act="kill"]').forEach(b=>b.onclick=()=>doKillTicket(b.dataset.t));
}
async function doFinalise(t){
  const choice=await modal({title:"Finalize "+t+"?",
    msg:"Bug Factory validates or rebuilds the fix, confirms it with a control run, runs the diff-checker review and applies its findings, completes the PR (labels, reviewers and assignee) and writes the root cause analysis comment and fields in Jira. The Jira ticket is not transitioned or reassigned.",
    choices:[{label:"Cancel"},{label:"Finalize",value:"go",primary:true}]});
  if(!choice) return;
  const r=await api("/api/finalise",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ticket:t})});
  if(!r.ok) return toast(r.error||"Finalization could not be started.");
  toast("Finalizing "+t+".");
  if(r.run) openRun(r.run);
}
async function doAudit(t){
  const choice=await modal({title:"Review the PR for "+t+"?",
    msg:"Performs a detailed line-by-line review of this ticket's PR (the diff-checker review). Review and remediate also corrects code-level findings and pushes the changes to the PR.",
    choices:[{label:"Cancel"},{label:"Review and remediate",value:"fix"},{label:"Review only",value:"audit",primary:true}]});
  if(!choice) return;
  const r=await api("/api/audit",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ticket:t, fix: choice==="fix"})});
  if(!r.ok) return toast(r.error||"This ticket has no PR to review.");
  toast(choice==="fix" ? "Reviewing and remediating "+t+". The PR will be updated." : "Reviewing "+t+". The review will be posted as a PR comment.");
  openRun(r.run);
}
async function doResume(t){
  const r = await api("/api/resume",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({ticket:t, mode:"live", base:$("#base")?.value||localStorage.getItem("def_base")||"",
      env_url:$("#env_url")?.value||localStorage.getItem("def_env")||""})});
  if(r.ok){ toast("Resuming "+t+" in run #"+r.run+"."); openRun(r.run); }
}
async function doHeal(t){
  const kind = await modal({title:"Recover "+t+"?", msg:"Retry the ticket, or diagnose a pipeline failure and propose a correction for review. Diagnosis makes no changes.",
    choices:[{label:"Cancel"},{label:"Diagnose pipeline",value:"pipeline"},{label:"Retry ticket",value:"retry",primary:true}]});
  if(!kind) return;
  const r = await api("/api/selfheal",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({ticket:t, kind, base:localStorage.getItem("def_base")||"", env_url:localStorage.getItem("def_env")||""})});
  toast(r.message||"Recovery started.");
  if(r.run) openRun(r.run);
}

/* ── test (developer retest with the BQA bug tester) ── */
let TEST_T = null, TEST_ENVS = [];
async function loadTest(){
  if(!$("#ts-env").value) $("#ts-env").value = localStorage.getItem("ts_env") || "";
  $("#ts-hard").checked = localStorage.getItem("ts_hard") === "1";
  await refreshTest();
  clearInterval(TEST_T);
  TEST_T = setInterval(() => { if(location.hash.startsWith("#test")) refreshTest(); else clearInterval(TEST_T); }, 8000);
}
function tsEnvNote(){
  const v = $("#ts-env").value.trim(), e = TEST_ENVS.find(x => x.name === v);
  $("#ts-env-url").textContent = e ? e.url + (e.hard_ok ? "" : "  (No SSH access: extended verification cannot restart this environment)") : (v ? "Custom URL: used as entered" : "");
}
async function refreshTest(){
  let d;
  try { d = await api("/api/tests"); } catch(e){ $("#ts-batches").textContent = "Verification data could not be loaded. Refresh the page to try again."; return; }
  TEST_ENVS = d.envs || [];
  $("#ts-env-list").innerHTML = TEST_ENVS.map(e => `<option value="${esc(e.name)}">${esc(e.url)}</option>`).join("");
  tsEnvNote();
  $("#ts-chrome").innerHTML = d.tester_problem ? `<span class="tile--bad">${esc(d.tester_problem)}</span>`
    : d.chrome ? "The verification browser is running. The signed-in session will be reused." : "The verification browser is not running. Select Sign in first.";
  $("#ts-autopost").textContent = d.auto_post ? "Passed results are posted to Jira automatically. Failed results are posted only when you select Post to Jira." : "Results are posted to Jira only when you select Post to Jira.";
  renderApprovals(d.approvals || []);
  $("#ts-go").disabled = !!(d.running && d.running.run) || !d.chrome || !hasFeature("test");
  $("#ts-go").title = d.running && d.running.run ? `Batch #${d.running.run} is in progress. Only one batch can run at a time.`
    : !d.chrome ? "Select Sign in first. The verification browser is not running." : "";
  const bs = d.batches || [];
  $("#ts-batches").innerHTML = bs.length ? bs.map(batchHTML).join("") : '<span class="muted">No verification batches yet.</span>';
  wireTestButtons();
}
function renderApprovals(list){
  $("#ts-approvals").hidden = !list.length;
  const b = $("#nav-approvals"); if(b){ b.hidden = !list.length; b.textContent = list.length; }
  $("#ts-approval-list").innerHTML = list.map(a => `<div class="ts-approval">
    <div><b>${esc(a.action)}</b> on <b>${esc(a.env)}</b> for ${tlink(a.ticket||"?")} <span class="muted">(Batch #${a.run}, requested ${ago(a.created)} ago)</span>
      <div class="muted">${esc(a.detail)}</div><div>Reason: ${esc(a.reason)}</div></div>
    <div class="rowbtns"><button class="btn btn--ghost btn--sm" data-appr="denied" data-id="${a.id}">Decline</button>
      <button class="btn btn--danger btn--sm" data-appr="approved" data-id="${a.id}" title="Restarts the shared environment for all of its users">Approve restart</button></div></div>`).join("");
}
function batchHTML(b){
  const dep = b.deployed && b.deployed.sha ? `Build ${esc(b.deployed.sha.slice(0,10))} (${esc(b.deployed.branch||"unknown branch")})` : "Build not identified";
  const rows = (b.results||[]).map(r => {
    const v = r.verdict || "?", cls = "b-" + v.replace(/ /g,"_");
    const fx = r.fix_on_env && r.fix_on_env.state ? `<span class="muted" title="${esc(r.fix_on_env.detail||"")}">${esc((s => s.charAt(0).toUpperCase() + s.slice(1))(r.fix_on_env.state.replace(/_/g," ")))}</span>` : "—";
    const done = ["VERIFIED","NOT VERIFIED","INCOMPLETE"].includes(v);
    const canPost = (v==="VERIFIED"||v==="NOT VERIFIED") && !r.posted;
    return `<tr>
      <td>${tlink(r.key)}</td>
      <td><span class="badge ${cls}">${esc(decisionLabel(v))}</span></td>
      <td class="ts-sum">${r.reason?`<b>${esc(r.reason)}</b> `:""}<span class="muted">${esc((r.summary||"").slice(0,300))}</span></td>
      <td>${fx}</td>
      <td>${r.posted?'<span class="badge b-OPEN_PR">Posted</span>':(done?'<span class="muted">Not posted</span>':"—")}</td>
      <td><div class="rowbtns">
        <button class="btn btn--ghost btn--sm" data-ts="doc" data-t="${r.key}" data-run="${b.run}" ${r.evidence?"":"disabled"} title="Open the Word evidence document">Evidence</button>
        <button class="btn btn--ghost btn--sm" data-ts="folder" data-t="${r.key}" data-run="${b.run}" ${r.run_dir?"":"disabled"} title="Open the run folder, which contains screenshots and steps">Run folder</button>
        <button class="btn btn--ghost btn--sm" data-ts="post" data-t="${r.key}" data-run="${b.run}" data-v="${esc(v)}" ${canPost?"":"disabled"} title="Post the developer verification comment and screenshots to Jira. No label or status change is made.">Post to Jira</button>
        <button class="btn btn--ghost btn--sm" data-ts="retest" data-t="${r.key}" data-run="${b.run}" ${b.running?"disabled":""}>Re-verify</button>
        <button class="btn btn--sm ${v==="NOT VERIFIED"?"btn--primary":"btn--ghost"}" data-ts="fix" data-t="${r.key}" ${done?"":"disabled"} title="Correct the follow-up issue or incomplete fix shown in this evidence and raise a PR: a follow-up commit on the open PR, or otherwise a new bug/${esc(r.key)}_2 PR">Fix and raise PR</button>
        <a class="btn btn--ghost btn--sm" href="#ticket/${encodeURIComponent(r.key)}">Assistant</a>
      </div></td></tr>`;
  }).join("");
  return `<div class="ts-batch">
    <div class="ts-batch__head"><b>#${b.run}</b> <span>${esc(b.env||"?")}</span> <span class="muted">${esc(b.url||"")}</span>
      <span class="badge ${b.hard?"b-RCA_ONLY":"b-PENDING"}">${b.hard?"Extended verification":"UI only"}</span>
      <span class="muted">${dep}</span> <span class="muted">${ago(b.created)} ago</span>
      ${b.running?'<span class="badge b-RUNNING">In progress</span>':""}
      <span class="rowbtns"><button class="btn btn--ghost btn--sm" data-ts="log" data-run="${b.run}">View log</button>
      ${b.running?`<button class="btn btn--ghost btn--sm" data-ts="stop" data-run="${b.run}" title="Stop after the current ticket completes">Stop</button>`:""}
      ${b.hard?`<button class="btn btn--ghost btn--sm" data-ts="restore" data-run="${b.run}" title="Restore every configuration value that this batch changed">Restore configuration</button>`:""}</span></div>
    ${rows?`<div class="table-scroll"><table class="grid"><thead><tr><th>Ticket</th><th>Result</th><th>Observed behavior</th><th>Fix on environment</th><th>Jira</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>`
         :(b.error==="not signed in"?'<span class="tile--bad">Not signed in to this environment, so no tickets were verified. Select Sign in, complete sign-in in the verification browser, and then start verification again.</span>'
         :'<span class="muted">Preparing. Open the log for details.</span>')}</div>`;
}
function wireTestButtons(){
  $$("[data-appr]").forEach(x => x.onclick = async () => {
    const approve = x.dataset.appr === "approved";
    if(approve){
      const ok = await modal({title:"Approve the restart?", msg:"PV Signal will be restarted on a shared environment. All users of that environment will lose access for approximately 10 minutes.",
        choices:[{label:"Cancel"},{label:"Approve restart",value:true,primary:true}]});
      if(!ok) return;
    }
    const r = await post("/api/approvals", {id:x.dataset.id, decision:x.dataset.appr});
    toast(r.ok ? (approve ? "Restart approved. The verification session will restart the server." : "Restart declined.") : (r.error||"The decision could not be recorded.")); refreshTest();
  });
  $$("[data-ts]").forEach(x => x.onclick = () => testAct(x.dataset.ts, x.dataset.t, x.dataset.run, x.dataset.v));
}
async function testAct(act, t, run, v){
  if(act==="log") return openRun(run);
  if(act==="stop"){ const r = await post("/api/test/stop", {}); return toast(r.message||r.error); }
  if(act==="restore"){ const r = await post("/api/test/restore", {run}); toast(r.ok ? `Configuration restored: ${(r.restored||[]).length} value(s).` : (r.error||"The configuration could not be restored.")); return; }
  if(act==="doc"||act==="folder"){ const r = await post("/api/test/open", {ticket:t, run, what:act}); if(!r.ok) toast(r.error); return; }
  if(act==="post"){
    const ok = await modal({title:"Post the result to "+t+"?", msg:`The developer verification result (${v==="VERIFIED"?"working as expected":"not working as expected"}) and its screenshots are posted as a Jira comment. No label or status change is made.`,
      choices:[{label:"Cancel"},{label:"Post to Jira",value:true,primary:true}]});
    if(!ok) return;
    const r = await post("/api/test/post", {ticket:t, run}); toast(r.ok ? "Posted to Jira (comment "+r.comment_id+")." : (r.error||"The result could not be posted.")); return refreshTest();
  }
  if(act==="retest"){
    const b = await api("/api/tests"); const bt = (b.batches||[]).find(x => String(x.run)===String(run)) || {};
    const r = await post("/api/test", {input:t, env:bt.env||$("#ts-env").value, hard:!!bt.hard, model:$("#ts-model").value, include_not_deployed:true});
    if(!r.ok) return toast(r.error||"Re-verification could not be started."); toast("Re-verifying "+t+" in batch #"+r.run+"."); return refreshTest();
  }
  if(act==="fix"){
    const ok = await modal({title:"Fix "+t+" and raise a PR?", msg:"The verification evidence is passed to the finalization stage. It reproduces the observed behavior, corrects the follow-up issue or incomplete fix, and confirms the change with specs and a control run. It then pushes a follow-up commit to the open PR, or opens a new bug/"+t+"_2 PR if the original PR has been merged. The Jira ticket status is not changed.",
      choices:[{label:"Cancel"},{label:"Fix and raise PR",value:true,primary:true}]});
    if(!ok) return;
    const r = await post("/api/test/fix", {ticket:t}); if(!r.ok) return toast(r.error||"The fix could not be started.");
    toast("Fixing "+t+" in run #"+r.run+"."); return openRun(r.run);
  }
}
async function testGo(){
  const body = {input:$("#ts-input").value.trim(), env:$("#ts-env").value.trim(), hard:$("#ts-hard").checked,
                model:$("#ts-model").value, include_not_deployed:$("#ts-notdep").checked};
  if(!body.input) return toast("Enter ticket keys or a JQL query.");
  if(!body.env) return toast("Select or enter an environment.");
  if(body.hard){
    const ok = await modal({title:"Start extended verification on "+body.env+"?", msg:"Verification sessions may run screened Groovy Console scripts and change configuration values one at a time. Each value is restored at the end. Any restart requires your approval on this page. Database scripts and class patches are never run.",
      choices:[{label:"Cancel"},{label:"Start verification",value:true,primary:true}]});
    if(!ok) return;
  }
  localStorage.setItem("ts_env", body.env); localStorage.setItem("ts_hard", body.hard ? "1" : "0");
  const r = await post("/api/test", body);
  if(!r.ok) return toast("Verification could not be started: "+(r.error||"unknown error"));
  toast(`Verification started on ${r.env} (batch #${r.run}).`); refreshTest();
}
async function testSignin(){
  const env = $("#ts-env").value.trim(); if(!env) return toast("Select or enter an environment first.");
  const r = await post("/api/test/signin", {env}); toast(r.message||r.error); setTimeout(refreshTest, 3000);
}

/* ── kb ── */
function fmtAgo(t){
  if(!t) return "never"; const s=Math.round(Date.now()/1000-t);
  return s<60?"just now":s<3600?Math.round(s/60)+" min ago":s<86400?Math.round(s/3600)+" h ago":Math.round(s/86400)+" d ago";
}
async function loadKBShared(){
  const st=await api("/api/kb/shared").catch(()=>null); if(!st) return;
  $("#kbs-open").href=st.url; const btn=$("#kbs-sync"); btn.disabled=!!st.running||!st.enabled;
  btn.textContent=st.running?"Syncing…":"Sync now";
  const team=st.team_counts||{}, tc=team[PRODUCT];
  $("#kbs-status").innerHTML = !st.enabled
    ? 'Sharing is turned off in Settings (Knowledge Base).'
    : `<div>Branch <code>${esc(st.repo)}@${esc(st.branch)}</code> · last sync ${esc(fmtAgo(st.last_at))}`
      + (st.last_at? (st.last_ok?' · <span class="ok">succeeded</span>':' · <span class="bad">failed</span>'):"")
      + (tc!=null?` · ${tc} team pattern(s) for this product`:"")+`</div>`
      + (st.last_ok===false&&st.last_error?`<div class="bad" style="margin-top:4px">${esc(st.last_error)}</div>`:"")
      + (st.last_summary?`<div style="margin-top:4px">${esc(st.last_summary)}</div>`:"");
  if(st.running) setTimeout(()=>{ if(!$('[data-view="kb"]').hidden) loadKBShared().then(()=>{ if(!$("#kbs-sync").disabled) loadKB(); }); },2000);
}
async function syncKB(){
  $("#kbs-sync").disabled=true; $("#kbs-sync").textContent="Syncing…";
  const r=await api("/api/kb/sync",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
  if(!r.ok) toast("The sync could not start."); setTimeout(loadKBShared,1500);
}
async function loadKB(){
  loadKBShared();
  KB = await api("/api/kb");
  const withTicket = KB.entries.filter(e=>e.ticket).length;
  $("#kb-tiles").innerHTML = [
    {label:"Learned patterns", value:KB.count},
    {label:"With ticket provenance", value:withTicket},
    {label:"Source knowledge files", value:KB.origin_files.length},
  ].map(x=>`<div class="tile"><div class="tile__label">${x.label}</div><div class="tile__value">${x.value}</div></div>`).join("");
  const months=Object.keys(KB.by_month).sort(), max=Math.max(1,...Object.values(KB.by_month));
  $("#kb-bars").innerHTML = months.map(m=>`<div style="height:${Math.round(KB.by_month[m]/max*100)}%" title="${m}: ${KB.by_month[m]}"><span>${m.slice(2)}</span></div>`).join("") || '<span class="muted">No dated entries.</span>';
  renderKB();
}
function renderKB(){
  const q=($("#kb-filter")?.value||"").toLowerCase();
  const list=KB.entries.filter(e=>!q||(e.title+" "+(e.ticket||"")).toLowerCase().includes(q));
  $("#kb-list").innerHTML = list.slice(0,60).map(e=>`<div class="kbentry"><b>${esc(e.title)}</b><div class="m">${e.ticket?tlink(e.ticket):"—"} · ${e.date||""} ${e.confidence?("· Confidence "+e.confidence):""}</div></div>`).join("") || '<span class="muted">The Knowledge Base is empty. Entries are added as the agent learns from tickets.</span>';
}

/* ── environments ── */
let ENV_LIST = [];
async function loadEnvs(){
  ENV_LIST = (await api("/api/envs")).envs;
  $("#env-form-panel").hidden = true;
  $("#env-list").innerHTML = ENV_LIST.length ? ENV_LIST.map(envCard).join("") : '<span class="muted">No environments are configured.</span>';
  $$('[data-env-edit]').forEach(b => b.onclick = () => showEnvForm(ENV_LIST.find(e=>e.name===b.dataset.envEdit)));
  $$('[data-env-test]').forEach(b => b.onclick = () => testEnv(b.dataset.envTest, b));
}
function envCard(e){
  const pg=e.postgres||{}, auth=pg.secret_id?"Secrets Manager":"Password";
  const srcs=Object.keys(e.oracle_sources||{});
  return `<div class="env-card"><b>${esc(e.name)}</b>
    <div class="env-meta">
      ${sshHosts(e.ssh).length?`<span>SSH: ${esc(sshHosts(e.ssh).join(", "))}</span>`:""}
      ${pg.host?`<span>PostgreSQL: ${esc(pg.dbname||"")}/${esc(pg.schema||"")} · ${auth}</span>`:""}
      ${srcs.length?`<span>Oracle: ${esc(srcs.join(", "))}</span>`:""}
    </div>
    <div class="env-act">
      <button class="btn btn--ghost btn--sm" data-env-edit="${esc(e.name)}">Edit</button>
      <button class="btn btn--sm" data-env-test="${esc(e.name)}">Test connection</button></div>
    <div class="test-res" id="tr-${esc(e.name)}"></div></div>`;
}
const G = id => document.getElementById(id);
function showEnvForm(env, proposal){
  // proposal: {notes:[...]} when the entry comes from onboarding (a new entry, name editable)
  $("#env-form-title").textContent = proposal ? "Review the proposed environment" : env ? "Edit "+env.name : "Add environment";
  $("#env-form-panel").hidden = false;
  const notes=(proposal&&proposal.notes)||[];
  G("e-notes").hidden=!proposal;
  G("e-notes").innerHTML = proposal ? `<h4>Check before saving</h4>${notes.length?`<ul>${notes.map(n=>`<li>${esc(n)}</li>`).join("")}</ul>`
    :'<p class="muted" style="margin:0">No issues were found. Review the values and save.</p>'}` : "";
  const pg=(env&&env.postgres)||{}, ssh=(env&&env.ssh)||{}, dns=(env&&env.dns_urls)||[];
  G("e-name").value=env?env.name:""; G("e-name").disabled=!!env && !proposal;
  G("e-mt").checked=!!(env&&env.is_mt); G("e-siab").checked=!!(env&&env.is_siab);
  G("e-ssh-shared").checked=!!ssh.shared_logs;
  G("e-type").value=env?(env.env_type||""):"";
  G("e-signal").value=dns.find(u=>u.includes("/signal"))||dns.find(u=>u.includes("pvs-"))
    ||(IS_PVR() ? (dns.find(u=>u.includes("/reports"))||dns[0]||"") : "");
  G("e-angular").value=dns.find(u=>u.includes("pvsng"))||"";
  G("e-ssh-host").value=sshHosts(ssh).join(", "); G("e-ssh-user").value=ssh.user||"ec2-user";
  G("e-ssh-key").value=ssh.key_path||""; G("e-ssh-cont").value=(ssh.containers||[]).join(",");
  G("e-ssh-logdir").value=ssh.log_dir||""; G("e-ssh-globs").value=[].concat(ssh.log_file_globs||[]).join(", ");
  G("e-pg-host").value=pg.host||""; G("e-pg-port").value=pg.port||"5432";
  G("e-pg-db").value=pg.dbname||""; G("e-pg-schema").value=pg.schema||"";
  G("e-pg-auth").value=pg.secret_id?"secret":"password"; toggleAuth("pg");
  G("e-pg-user").value=pg.user||""; G("e-pg-pass").value=""; G("e-pg-secret").value=pg.secret_id||"";
  $("#e-sources").innerHTML="";
  Object.entries((env&&env.oracle_sources)||{}).forEach(([n,s])=>addSourceRow(n,s));
  $("#env-form-panel").scrollIntoView({behavior:"smooth"});
}
function toggleAuth(which){
  const v=G("e-"+which+"-auth").value;
  $$("."+which+"-password").forEach(x=>x.hidden = v!=="password");
  $$("."+which+"-secret").forEach(x=>x.hidden = v!=="secret");
}
function addSourceRow(name="", s={}){
  const auth=s.secret_id?"secret":"password";
  const row=document.createElement("div"); row.className="src-row";
  row.innerHTML=`
    <div class="field"><label>Source</label><input class="s-name" value="${esc(name)}" placeholder="faers"></div>
    <div class="field"><label>DSN</label><input class="s-dsn" value="${esc(s.dsn||"")}" placeholder="host:1521/SERVICE"></div>
    <div class="field"><label>Auth</label><select class="s-auth"><option value="password"${auth==="password"?" selected":""}>Password</option><option value="secret"${auth==="secret"?" selected":""}>Secret</option></select></div>
    <div class="field s-cred"></div>
    <div class="field"><label>TLS certificate</label><input class="s-tls" value="${esc(s.tls_ca||"")}" placeholder="Only for TCPS"></div>
    <div class="field"><button class="btn btn--ghost btn--sm s-del" type="button" title="Remove this source">Remove</button></div>`;
  $("#e-sources").appendChild(row);
  const cred=row.querySelector(".s-cred"), sel=row.querySelector(".s-auth");
  const paint=()=> cred.innerHTML = sel.value==="secret"
    ? `<label>Secret ID</label><input class="s-secret" value="${esc(s.secret_id||"")}" placeholder="dv/env/faers">`
    : `<label>User&nbsp;/&nbsp;Password</label><div style="display:flex;gap:6px"><input class="s-user" value="${esc(s.user||"")}" placeholder="User"><input class="s-pass" type="password" placeholder="••••"></div>`;
  sel.onchange=paint; paint();
  row.querySelector(".s-del").onclick=()=>row.remove();
}
function collectEnv(){
  const v=id=>G(id).value.trim();
  return { name:v("e-name"), env_type:v("e-type"), signal_url:v("e-signal"), angular_url:v("e-angular"),
    is_mt:G("e-mt").checked, is_siab:G("e-siab").checked,
    ssh:{host:v("e-ssh-host"),user:v("e-ssh-user"),key_path:v("e-ssh-key"),containers:v("e-ssh-cont"),
         shared_logs:G("e-ssh-shared").checked, ...(IS_PVR() ? {log_dir:v("e-ssh-logdir"), log_file_globs:v("e-ssh-globs")} : {})},
    postgres:{host:v("e-pg-host"),port:v("e-pg-port"),dbname:v("e-pg-db"),schema:v("e-pg-schema"),
      auth:G("e-pg-auth").value,user:v("e-pg-user"),password:G("e-pg-pass").value,secret_id:v("e-pg-secret")},
    oracle_sources:[...$$("#e-sources .src-row")].map(r=>{
      const auth=r.querySelector(".s-auth").value;
      const o={name:r.querySelector(".s-name").value.trim(),dsn:r.querySelector(".s-dsn").value.trim(),auth,
               tls_ca:(r.querySelector(".s-tls")?.value||"").trim()};
      if(auth==="secret") o.secret_id=(r.querySelector(".s-secret")?.value||"").trim();
      else{o.user=(r.querySelector(".s-user")?.value||"").trim(); o.password=r.querySelector(".s-pass")?.value||"";}
      return o;
    }).filter(o=>o.name&&o.dsn) };
}
async function saveEnv(){
  const p=collectEnv();
  if(!p.name) return toast("Enter a name for the environment.");
  const r=await api("/api/envs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(p)});
  if(r.ok){ toast("Environment "+r.name+(r.updated?" updated.":" added.")); G("e-notes").hidden=true; loadEnvs(); }
  else toast("The environment could not be saved: "+(r.error||"unknown error"));
}
// ---- Onboarding: IP(s) + user + PEM → proposed entry ----
function showOnboard(){
  $("#env-onboard-panel").hidden=false; $("#env-form-panel").hidden=true;
  $("#env-onboard-panel").scrollIntoView({behavior:"smooth"}); G("ob-hosts").focus();
}
function readFileText(f){
  return new Promise((ok,bad)=>{ const r=new FileReader(); r.onload=()=>ok(String(r.result||"")); r.onerror=()=>bad(r.error); r.readAsText(f); });
}
async function runOnboard(){
  const hosts=G("ob-hosts").value.trim(), user=G("ob-user").value.trim()||"ec2-user";
  if(!hosts) return toast("Enter the host IP address.");
  const body={hosts,user,key_path:G("ob-key").value.trim(),use_claude:G("ob-claude").checked};
  const f=G("ob-keyfile").files[0];
  if(f){
    if(f.size>16384) return toast("That file is too large to be a PEM key.");
    body.key_name=f.name; body.key_content=await readFileText(f);
  } else if(!body.key_path) return toast("Give the PEM file path or upload the file.");
  const btn=G("ob-go"), log=G("ob-log");
  btn.disabled=true; log.hidden=false; log.textContent="Starting…";
  const r=await api("/api/envs/discover",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  if(!r.ok){ btn.disabled=false; log.textContent=r.error||"Could not start."; return; }
  if(r.key_path){ G("ob-key").value=r.key_path; G("ob-keyfile").value=""; }
  const job=r.job;
  for(;;){
    await new Promise(res=>setTimeout(res,1500));
    let st; try{ st=await api("/api/envs/discover?job="+encodeURIComponent(job)); }catch(e){ continue; }
    log.textContent=(st.log||[]).join("\n"); log.scrollTop=log.scrollHeight;
    if(st.status==="running") continue;
    btn.disabled=false;
    if(st.status==="error"){ log.textContent+="\n\nFailed: "+(st.error||"unknown error"); return; }
    const res=st.result, known=ENV_LIST.some(e=>e.name===res.entry.name);
    if(known) res.notes.unshift(`An environment named "${res.entry.name}" already exists; saving replaces it (passwords already stored are kept). Rename it to add a new one.`);
    if(res.build && (res.build["git.build.version"]||res.build["git.commit.id.abbrev"]))
      res.notes.push(`Deployed build: ${res.build["git.build.version"]||"?"} (${res.build["git.branch"]||"?"}, ${res.build["git.commit.id.abbrev"]||"?"}).`);
    $("#env-onboard-panel").hidden=true;
    showEnvForm(res.entry,{notes:res.notes});
    return;
  }
}

async function testEnv(name, btn){
  const tr=$("#tr-"+name); tr.innerHTML='<span class="muted">Testing SSH and database connections. This may take approximately 15 seconds.</span>';
  if(btn) btn.disabled=true;
  const r=await api("/api/envs/test",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name})});
  if(btn) btn.disabled=false;
  if(!r.ok) return void(tr.innerHTML=`<span class="bad">Failed: ${esc(r.error||"unknown error")}</span>`);
  tr.innerHTML=Object.entries(r.results).map(([k,val])=>{
    if(!IS_PVR()){ const ok=val==="ok"; return `<span class="${ok?"ok":"bad"}" title="${esc(val)}">${esc(k)}: ${ok?"Passed":"Failed"}</span>`; }
    const ok=String(val).startsWith("ok"), more=val!=="ok" ? ` <span class="muted">${esc(String(val).replace(/^(ok|fail:?) ?/,""))}</span>` : "";
    return `<span class="${ok?"ok":"bad"}" title="${esc(val)}">${esc(k)}: ${ok?"Passed":"Failed"}${more}</span> `;
  }).join("") || '<span class="muted">No connections are configured for testing.</span>';
}

/* ── settings ── */
async function loadSettings(){
  $("#set-base").value = localStorage.getItem("def_base")||"";
  $("#set-env").value = localStorage.getItem("def_env")||"";
  const t = await api("/api/tokens"); $("#set-budget").value = t.budget||0;
  loadCfg();
}
const CFG_GROUP_DESC = {
  "Quality gates": "Criteria a fix must meet before a pull request is opened.",
  "AI engine": "Model and session limits for the analysis agent.",
  "Knowledge Base": "How reusable patterns are learned from completed runs.",
  "Repositories and analysis": "Repositories in scope and additional analysis posted with results.",
  "Run defaults": "Defaults applied to every run, including the product Bug Factory opens in.",
  "Scheduler": "Processes assigned tickets automatically within a scheduled window.",
};
const slug = g => "sg-" + g.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
const cfgOpenState = () => { try { return JSON.parse(localStorage.getItem("bf_cfg_open") || "{}"); } catch(e) { return {}; } };
let CFG_SNAPSHOT = "";
const cfgSerialize = () => JSON.stringify($$('#cfg-groups [data-key]').map(el => [el.dataset.key, el.dataset.type === "bool" ? el.checked : el.value]));
function cfgDirtyCheck(){ setTimeout(() => { $("#cfg-savebar").hidden = !CFG_SNAPSHOT || cfgSerialize() === CFG_SNAPSHOT; }, 0); }
async function loadCfg(){
  const {groups} = await api("/api/settings");
  const open = cfgOpenState();
  $("#cfg-groups").innerHTML = Object.entries(groups).map(([g, items], i) => {
    const id = slug(g), isOpen = open[id] ?? (i < 2 || g === "Scheduler");
    return `<details class="sgroup" id="${id}" data-title="${esc(g)}" ${isOpen ? "open" : ""}>
      <summary><svg class="sgroup__chev"><use href="#i-chev"/></svg><div class="sgroup__t"><b>${esc(g)}</b><span>${esc(CFG_GROUP_DESC[g] || "")}</span></div>
        <span class="sgroup__count">${items.length}</span></summary>
      <div class="sgroup__body"><div class="cfg-grid">${items.map(cfgField).join("")}</div></div></details>`;
  }).join("");
  wireCfgWidgets();
  // the index lists the pipeline groups plus the static cards below them
  const all = $$("#settings-index ~ .settings-main .sgroup");
  $("#settings-index").innerHTML = '<div class="settings-index__title">Settings</div>' + all.map(d =>
    `<a href="#settings" data-sg="${d.id}">${esc(d.dataset.title)}${d.querySelector(".sgroup__count") ? `<small>${d.querySelector(".sgroup__count").textContent}</small>` : ""}</a>`).join("");
  $$("#settings-index a").forEach(a => a.onclick = e => {
    e.preventDefault();
    const d = document.getElementById(a.dataset.sg); d.open = true;
    d.scrollIntoView({behavior: "smooth", block: "start"});
    $$("#settings-index a").forEach(x => x.classList.toggle("on", x === a));
  });
  all.forEach(d => d.addEventListener("toggle", () => {
    const st = cfgOpenState(); st[d.id] = d.open;
    try { localStorage.setItem("bf_cfg_open", JSON.stringify(st)); } catch(e) {}
  }));
  // snapshot once Jira-driven controls have filled their hidden values
  setTimeout(() => { CFG_SNAPSHOT = cfgSerialize(); cfgDirtyCheck(); }, 600);
  cfgFilter();
}
function cfgFilter(){
  const q = ($("#cfg-search")?.value || "").trim().toLowerCase();
  $$("#settings-index ~ .settings-main .sgroup").forEach(d => {
    let hits = 0;
    const items = [...d.querySelectorAll(".cfg-item")];
    items.forEach(it => {
      const hit = !q || it.textContent.toLowerCase().includes(q) || (it.title || "").toLowerCase().includes(q);
      it.classList.toggle("dim", !hit); it.classList.toggle("hit", !!q && hit);
      if (hit) hits++;
    });
    const titleHit = !q || d.dataset.title.toLowerCase().includes(q);
    if (q && titleHit) items.forEach(it => it.classList.remove("dim"));
    d.hidden = !!q && !hits && !titleHit;
    if (q && (hits || titleHit)) d.open = true;
  });
}

/* ── settings: Scheduler controls driven by the products and by Jira ── */
const csvList = v => String(v || "").split(",").map(x => x.trim()).filter(Boolean);
function cfgHidden(s, value){ return `<input type="hidden" id="cfg-${s.key}" data-key="${s.key}" data-type="str" value="${esc(String(value ?? ""))}">`; }
function cfgNote(s){ return s.help ? `<div class="field__note">${esc(s.help)}</div>` : ""; }
function cfgMulti(s){
  return `<div class="cfg-item cfg-wide"><label>${esc(s.label)}</label>
    <div class="msel" data-msel="${s.key}" data-source="${esc(s.source || "")}">
      <div class="msel__box" tabindex="0" role="button" aria-haspopup="listbox" aria-label="${esc(s.label)}">
        <span class="msel__chips"></span><span class="msel__ph">Select…</span></div>
      <div class="msel__pop" hidden>
        <input class="msel__q" type="search" placeholder="Search" aria-label="Search ${esc(s.label)}">
        <div class="msel__list" role="listbox" aria-multiselectable="true"></div>
        <div class="msel__foot muted"></div></div>
      ${cfgHidden(s, s.value)}</div>${cfgNote(s)}</div>`;
}
function cfgWindow(s){
  const [a, b] = String(s.value || "20:00-08:00").split("-").map(x => x.trim());
  const times = []; for (let h = 0; h < 24; h++) for (const m of ["00", "30"]) times.push(String(h).padStart(2, "0") + ":" + m);
  const opts = v => [...new Set([...times, v])].sort().map(t => `<option ${t === v ? "selected" : ""}>${esc(t)}</option>`).join("");
  return `<div class="cfg-item"><label>${esc(s.label)}</label>
    <div class="tw" data-tw="${s.key}"><select class="tw__a" aria-label="Window start">${opts(a)}</select>
      <span class="tw__to">to</span><select class="tw__b" aria-label="Window end">${opts(b)}</select></div>
    ${cfgHidden(s, `${a}-${b}`)}${cfgNote(s)}</div>`;
}
function cfgUser(s){
  const me = !s.value || s.value === "currentUser()";
  return `<div class="cfg-item"><label>${esc(s.label)}</label>
    <div class="ju" data-ju="${s.key}">
      <select class="ju__mode" aria-label="Assignee"><option value="me" ${me ? "selected" : ""}>Me (the Jira account of this installation)</option>
        <option value="other" ${me ? "" : "selected"}>A specific person</option></select>
      <div class="ju__pick" ${me ? "hidden" : ""}>
        <input class="ju__q" type="search" placeholder="Search by name" aria-label="Search for a person in Jira">
        <div class="ju__list"></div><div class="ju__sel muted"></div></div></div>
    ${cfgHidden(s, s.value || "currentUser()")}${cfgNote(s)}</div>`;
}
function wireMulti(w){
  const hid = w.querySelector('input[type="hidden"]'), pop = w.querySelector(".msel__pop"), list = w.querySelector(".msel__list"),
        q = w.querySelector(".msel__q"), chips = w.querySelector(".msel__chips"), ph = w.querySelector(".msel__ph"),
        foot = w.querySelector(".msel__foot"), box = w.querySelector(".msel__box");
  let options = [], sel = csvList(hid.value);
  const all = () => {
    const known = new Set(options.map(o => o.value));
    return [...options, ...sel.filter(v => !known.has(v)).map(v => ({value: v, label: `${v} (no longer offered)`}))];
  };
  const order = () => { const idx = new Map(all().map((o, i) => [o.value, i])); sel.sort((x, y) => (idx.get(x) ?? 1e9) - (idx.get(y) ?? 1e9)); };
  const paint = () => {
    hid.value = sel.join(", ");
    const chipText = v => (options.find(o => o.value === v) || {}).chip || v;
    chips.innerHTML = sel.map(v => `<span class="chip">${esc(chipText(v))}<button type="button" class="chip__x" data-rm="${esc(v)}" aria-label="Remove ${esc(v)}">×</button></span>`).join("");
    ph.hidden = sel.length > 0;
    const f = q.value.trim().toLowerCase();
    const rows = all().filter(o => !f || o.label.toLowerCase().includes(f));
    list.innerHTML = rows.map(o => `<label class="msel__opt"><input type="checkbox" value="${esc(o.value)}" ${sel.includes(o.value) ? "checked" : ""}> <span>${esc(o.label)}</span></label>`).join("")
      || '<div class="msel__empty muted">No matching options</div>';
  };
  const changed = () => { order(); paint(); w.dispatchEvent(new CustomEvent("msel-change")); };
  box.onclick = () => { const open = pop.hidden; $$(".msel__pop").forEach(x => x.hidden = true); pop.hidden = !open; if (open) q.focus(); };
  box.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); box.onclick(); } };
  chips.onclick = e => { const v = e.target.closest("[data-rm]")?.dataset.rm; if (v == null) return; e.stopPropagation(); sel = sel.filter(x => x !== v); changed(); };
  list.onchange = e => { const cb = e.target; if (cb.type !== "checkbox") return; sel = cb.checked ? [...sel, cb.value] : sel.filter(x => x !== cb.value); changed(); };
  q.oninput = paint;
  w._setOptions = (opts, note) => { options = opts || []; foot.textContent = note || ""; order(); paint(); };
  w._setOptions([], "Loading options…");
}
async function loadMultiOptions(w){
  const src = w.dataset.source;
  if (src === "products") {
    w._setOptions(PRODUCTS.filter(p => (p.features || {}).fix && (p.features || {}).nightly !== false)
      .map(p => ({value: p.id, label: `${p.name} (${p.project})`, chip: p.name})), "");
    return;
  }
  const prods = $('#cfg-groups [data-msel="PVS_NIGHTLY_PRODUCTS"] input[type="hidden"]')?.value || "pvs";
  w._setOptions([], "Loading options from Jira…");
  const r = await api(`/api/jira/options?source=${encodeURIComponent(src)}&products=${encodeURIComponent(prods)}`).catch(() => ({options: [], error: "Jira could not be reached."}));
  w._setOptions(r.options || [], r.error || `${(r.options || []).length} options from Jira (${(r.projects || []).join(", ")})`);
}
function wireWindow(w){
  const hid = w.parentElement.querySelector('input[type="hidden"]');
  const sync = () => { hid.value = `${w.querySelector(".tw__a").value}-${w.querySelector(".tw__b").value}`; };
  w.querySelector(".tw__a").onchange = sync; w.querySelector(".tw__b").onchange = sync;
}
function wireUser(w){
  const hid = w.parentElement.querySelector('input[type="hidden"]'), mode = w.querySelector(".ju__mode"),
        pick = w.querySelector(".ju__pick"), q = w.querySelector(".ju__q"), list = w.querySelector(".ju__list"), selEl = w.querySelector(".ju__sel");
  const prods = () => $('#cfg-groups [data-msel="PVS_NIGHTLY_PRODUCTS"] input[type="hidden"]')?.value || "pvs";
  const show = name => { selEl.textContent = name ? `Selected: ${name}` : "No person selected yet."; };
  if (hid.value && hid.value !== "currentUser()")
    api(`/api/jira/users?account=${encodeURIComponent(hid.value)}`).then(r => show((r.users || [])[0]?.name || hid.value)).catch(() => show(hid.value));
  else show("");
  mode.onchange = () => {
    if (mode.value === "me") { hid.value = "currentUser()"; pick.hidden = true; }
    else { pick.hidden = false; if (hid.value === "currentUser()") show(""); q.focus(); }
  };
  let t = null;
  q.oninput = () => { clearTimeout(t); t = setTimeout(async () => {
    const term = q.value.trim();
    if (term.length < 2) { list.innerHTML = ""; return; }
    const r = await api(`/api/jira/users?q=${encodeURIComponent(term)}&products=${encodeURIComponent(prods())}`).catch(() => ({users: [], error: "Jira could not be reached."}));
    list.innerHTML = (r.users || []).map(u => `<button type="button" class="ju__opt" data-id="${esc(u.accountId)}">${esc(u.name)}</button>`).join("")
      || `<div class="muted">${esc(r.error || "No matching people.")}</div>`;
  }, 300); };
  list.onclick = e => { const b = e.target.closest(".ju__opt"); if (!b) return; hid.value = b.dataset.id; show(b.textContent); list.innerHTML = ""; q.value = ""; };
}
function wireCfgWidgets(){
  $$("#cfg-groups .msel").forEach(wireMulti);
  $$("#cfg-groups .tw").forEach(wireWindow);
  $$("#cfg-groups .ju").forEach(wireUser);
  $$("#cfg-groups .msel").forEach(loadMultiOptions);
  const prodW = $('#cfg-groups [data-msel="PVS_NIGHTLY_PRODUCTS"]');
  if (prodW) prodW.addEventListener("msel-change", () => $$('#cfg-groups .msel[data-source^="jira_"]').forEach(loadMultiOptions));
}
document.addEventListener("click", e => { if (!e.target.closest(".msel")) $$(".msel__pop").forEach(x => x.hidden = true); });
function cfgField(s){
  if (s.widget === "multi") return cfgMulti(s);
  if (s.widget === "time_window") return cfgWindow(s);
  if (s.widget === "jira_user") return cfgUser(s);
  const id="cfg-"+s.key, help=esc(s.help||"");
  if(s.type==="bool"){
    const on=(s.value===true||String(s.value).toLowerCase()==="true");
    return `<div class="cfg-item cfg-bool" title="${help}"><label class="check"><input type="checkbox" id="${id}" data-key="${s.key}" data-type="bool" ${on?"checked":""}> ${esc(s.label)}</label></div>`;
  }
  let input;
  if(s.type==="enum"){
    const lbl = s.option_labels || {};   // display names; the stored value stays the option id
    input=`<select id="${id}" data-key="${s.key}" data-type="enum">${(s.options||[]).map(o=>`<option value="${esc(o)}" ${o===s.value?"selected":""}>${esc(lbl[o]||o)}</option>`).join("")}</select>`;
  } else {
    const t=(s.type==="int"||s.type==="float")?"number":"text";
    const step=s.type==="float"?' step="0.01"':(s.type==="int"?' step="1"':'');
    input=`<input type="${t}"${step} id="${id}" data-key="${s.key}" data-type="${s.type}" value="${esc(String(s.value))}">`;
  }
  return `<div class="cfg-item" title="${help}"><label>${esc(s.label)}</label>${input}</div>`;
}
async function saveCfg(){
  const settings={};
  $$('#cfg-groups [data-key]').forEach(el=>{ settings[el.dataset.key] = el.dataset.type==="bool" ? el.checked : el.value; });
  const r=await api("/api/settings",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({settings})});
  if (r.ok) { CFG_SNAPSHOT = cfgSerialize(); cfgDirtyCheck(); }
  toast(r.ok ? "Settings saved. They apply from the next run; no restart is required." : "Settings could not be saved. Try again.");
}
async function resetCfg(){
  const ok=await modal({title:"Reset pipeline configuration?",msg:"All pipeline settings are restored to their default values.",choices:[{label:"Cancel"},{label:"Reset to defaults",value:true,primary:true}]});
  if(!ok) return;
  await api("/api/settings/reset",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
  loadCfg(); toast("Pipeline configuration reset to defaults.");
}

/* ── ticket chat ── */
let CHAT = {ticket:"", state:null, es:null, imgs:[]};
const post = (p, b) => api(p, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(b)});
const BLOCK_RE = /```(proposal|action|draft:jira|draft:pr|draft:kb)[ \t]*\n([\s\S]*?)\n```/g;
const DRAFT_LABEL = {"draft:jira":"Post to Jira", "draft:pr":"Post to PR", "draft:kb":"Save to Knowledge Base"};
const ACTION_SPECS = {};   // card id -> parsed action JSON
const prName = u => u ? "PR #"+String(u).replace(/\/$/,"").split("/").pop() : "the PR";
function describeAction(a){
  const pr = prName(a.pr), b = "bug/"+CHAT.ticket;
  return ({
    push:        {label:"Push", text:`Push the assistant's local commits to ${b} as a fast-forward. Reviewers see them on the PR immediately.`},
    force_push:  {label:"Replace branch", danger:true, text:`Force-push the assistant's worktree to ${b}, replacing its current history. Commits that exist only on the remote branch will be removed from it.`},
    open_pr:     {label:"Raise PR", text:`Push ${b} if required and open a ${a.draft?"draft ":""}PR into ${a.base||"the ticket's base branch"}: “${a.title||CHAT.ticket}”.`},
    close_pr:    {label:"Close PR", danger:true, text:`Close ${pr}${a.comment?" with the comment: “"+a.comment+"”":""}. The branch is retained and the PR can be reopened.`},
    reopen_pr:   {label:"Reopen PR", text:`Reopen ${pr}.`},
    retarget_pr: {label:"Change PR base", text:`Change the base branch of ${pr} to ${a.base}. If the branch was built on a different release line, the PR will show the full difference between the two lines.`},
    ready_pr:    {label:"Mark ready for review", text:`Mark ${pr} as ready for review.`},
    draft_pr:    {label:"Convert to draft", text:`Convert ${pr} to a draft.`},
  })[a.action] || {label:"Run action", text:JSON.stringify(a)};
}
const DRAFT_TITLE = {"proposal":"Proposed change", "action":"Action", "draft:jira":"Draft Jira comment", "draft:pr":"Draft PR comment", "draft:kb":"Draft Knowledge Base entry"};

function md(text){        // small, safe markdown: escape first, then fences / code / bold / links
  const parts = esc(text).split(/```[\w:-]*\n?/);
  return parts.map((p,i) => i%2 ? `<pre class="chat-code">${p}</pre>` :
    p.replace(/`([^`\n]+)`/g,"<code>$1</code>").replace(/\*\*([^*\n]+)\*\*/g,"<b>$1</b>")
     .replace(/(https:\/\/[^\s<)]+)/g,'<a href="$1" target="_blank" rel="noopener">$1</a>')
     .replace(/\n/g,"<br>")).join("");
}
function toolLine(b){
  const i=b.input||{}; const arg=i.command||i.file_path||i.pattern||i.path||"";
  return `<div class="chat-tool">Tool ${esc(b.name)} <span>${esc(String(arg).slice(0,160))}</span></div>`;
}

async function loadTicket(key){
  if(!key){ location.hash="#history"; return; }
  if(CHAT.ticket!==key){ if(CHAT.es) CHAT.es.close(); CHAT={ticket:key, state:null, es:null, imgs:[]}; renderImgs(); $("#chat-text").value=""; }
  $("#tk-head").innerHTML='<span class="muted">Loading ticket details…</span>';
  let st;
  try { st = await api("/api/chat?ticket="+encodeURIComponent(key)); }
  catch(e){ st = {ok:false, error:"The Bug Factory server did not respond to the assistant request. Restart the server and reload this page."}; }
  if(!st.ok){ $("#tk-head").innerHTML=`<span class="bad">${esc(st.error||"The ticket could not be loaded.")}</span>`; return; }
  CHAT.state=st; renderTicket();
  const live = st.turns.find(t=>t.running);
  if(live) streamTurn(live.run_id);
}

function renderTicket(){
  const st=CHAT.state, m=st.meta, conf=m.confidence!=null?Math.round(m.confidence*100)+"%":"—";
  $("#view-sub").textContent = m.issue ? "Investigate an issue reported without a Jira ticket" : VIEWS.ticket.sub;
  $("#chat-text").placeholder = m.issue ? "Ask about this issue or describe what you observe. Paste screenshots here. Press Cmd+Enter or Ctrl+Enter to send."
                                        : "Ask about this ticket's fix. Paste screenshots here. Press Cmd+Enter or Ctrl+Enter to send.";
  $("#tk-head").innerHTML = `
    <div class="tk-title">${m.issue ? esc(m.ticket) : tlink(m.ticket)} <span class="muted">${esc(m.summary||"")}</span></div>
    <div class="tk-meta">${m.issue
      ? `<span class="badge tk-issue">No Jira ticket</span>${m.env_url?`<span>Environment <b>${esc(m.env_url)}</b></span>`:'<span class="muted">No environment provided</span>'}<span class="muted">Observed ${esc((m.reported||m.created||"").replace("T"," ").slice(0,16))}</span>`
      : `${outcomeBadge(m.decision, m.pr_urls)}${m.draft?'<span class="draft">Draft</span>':''}
      <span>Verdict <b>${esc(verdictLabel(m.verdict))}</b></span><span>Confidence <b>${conf}</b></span>`}
      ${m.base?`<span>Base branch <b>${esc(m.base)}</b></span>`:""}
      ${(st.prs||[]).map(x=>`<a href="${esc(x.url)}" target="_blank" rel="noopener" title="${esc(x.title)}">${esc(x.repo)} #${x.number}</a> <span class="muted">${esc(x.state.charAt(0) + x.state.slice(1).toLowerCase())}${x.draft?" draft":""} → ${esc(x.base)}</span>`).join(" · ") || '<span class="muted">No PR yet</span>'}
      ${m.run_at?`<span class="muted">Last run ${esc(m.run_at)}</span>`:""}</div>
    ${(m.reasons||[]).length?`<details class="tk-reasons"><summary>Reasons for this decision</summary><ul>${m.reasons.map(r=>`<li>${esc(r)}</li>`).join("")}</ul></details>`:""}`;
  const published = new Set((st.published||[]).map(p=> p.kind==="action" ? "action\u0000"+p.action+"\u0000"+(p.pr||"") : p.kind+"\u0000"+p.text));
  const turns = st.turns||[];
  $("#chat-log").innerHTML = turns.length ? turns.map((t,ti)=>turnHTML(t, ti===turns.length-1, published)).join("")
    : m.issue ? `<div class="muted chat-empty">Ask the agent to investigate ${esc(m.ticket)}. It has your report and screenshots, and retrieves the environment's logs and data as needed.</div>`
    : `<div class="muted chat-empty">Ask any question about ${esc(m.ticket)}, for example “Is this fix complete for the ICR screen?” or “Explain the request path.” You can also paste a screenshot. The agent already has the ticket, root cause analysis, PR diff, review comments and server errors.</div>`;
  wireTurns();
  const busy = turns.some(t=>t.running);
  $("#chat-send").disabled = busy; $("#chat-stop").hidden = !busy;
  const last = turns[turns.length-1];
  const hasProposal = last && !last.running && (last.blocks||[]).some(b=>b.kind==="proposal");
  $("#chat-apply").hidden = !hasProposal; $("#chat-apply").disabled = busy;
  renderPending();
  const l=$("#chat-log"); l.scrollTop=l.scrollHeight;
}

function turnHTML(t, isLast, published){
  const who = t.mode==="apply" ? "You · Apply" : t.mode==="act" ? "You · Act" : "You";
  const imgs = (t.images||[]).length ? `<div class="muted chat-att">Attached: ${t.images.length} screenshot(s)</div>` : "";
  const user = (t.text||t.mode==="apply"||imgs) ? `<div class="chat-msg chat-msg--user"><div class="chat-who">${who}</div>${md(t.text|| (t.mode==="apply"?"Apply the proposed change.":""))}${imgs}</div>` : "";
  if(t.running) return user + `<div class="chat-msg chat-msg--bot" id="live-${t.run_id}"><div class="chat-who">Agent <span class="pill">Working…</span></div><div class="chat-stream"></div></div>`;
  const reply = (t.reply||"").replace(BLOCK_RE, "").trim();
  const cards = (t.blocks||[]).map((b,i)=>blockHTML(t.run_id, i, b, isLast, published)).join("");
  const denied = (t.denied||[]).length ? `<div class="chat-denied">Blocked by the assistant's tool permissions: ${t.denied.map(d=>esc(d.tool)).join(", ")}</div>` : "";
  const cost = t.cost!=null ? `<span class="muted"> · $${Number(t.cost).toFixed(2)}</span>` : "";
  return user + `<div class="chat-msg chat-msg--bot"><div class="chat-who">Agent${cost}</div>${reply?md(reply):'<span class="muted">No reply was received because the request was stopped or failed. See run #'+t.run_id+' for details.</span>'}${cards}${denied}</div>`;
}

function blockHTML(rid, i, b, isLast, published){
  const id=`blk-${rid}-${i}`;
  if(b.kind==="proposal")
    return `<div class="chat-card chat-card--proposal"><div class="chat-card__h">${DRAFT_TITLE.proposal}${isLast?'. Select <b>Apply proposal</b> below to have the agent make this change.':''}</div><div>${md(b.text)}</div></div>`;
  if(b.kind==="action"){
    let a; try{ a=JSON.parse(b.text); }catch(_){
      // not JSON: accept a bare action name ("push", "close_pr …") with a PR URL if one is given
      const name=(b.text.match(/\b(force_push|push|open_pr|close_pr|reopen_pr|retarget_pr|ready_pr|draft_pr)\b/)||[])[1];
      const url=(b.text.match(/https:\/\/github\.com\/\S+\/pull\/\d+/)||[])[0];
      a = name && !["open_pr","retarget_pr"].includes(name) ? {action:name, ...(url?{pr:url}:{}), why:b.text} : null;
    }
    if(!a || !a.action) return `<div class="chat-card"><div class="chat-card__h">Action could not be read. Ask the agent to send it again.</div><pre class="chat-code">${esc(b.text)}</pre></div>`;
    ACTION_SPECS[id]=a; const d=describeAction(a);
    const did = published.has("action\u0000"+a.action+"\u0000"+(a.pr||""));
    return `<div class="chat-card chat-card--action${d.danger?" chat-card--danger":""}"><div class="chat-card__h">${esc(d.label)}${did?' <span class="pill">Completed</span>':''}</div>
      <div>${esc(d.text)}</div>${a.why?`<div class="muted" style="margin-top:4px">${esc(a.why)}</div>`:""}
      <div class="chat-card__a"><button class="btn btn--sm ${d.danger?"btn--danger":"btn--primary"}" data-action="${id}" ${isLast?"":'title="From an earlier response"'}>${esc(d.label)}</button></div></div>`;
  }
  const done = published.has(b.kind.slice(6)+"\u0000"+b.text);
  return `<div class="chat-card"><div class="chat-card__h">${DRAFT_TITLE[b.kind]}${done?' <span class="pill">Published</span>':''}</div>
    <textarea id="${id}" rows="${Math.min(14, b.text.split("\n").length+2)}">${esc(b.text)}</textarea>
    <div class="chat-card__a">${b.kind==="draft:jira" && CHAT.state?.meta?.issue
      ? `<button class="btn btn--sm btn--primary" data-copy="${id}" title="This issue has no Jira ticket. Copy the text to use in a new ticket.">Copy text</button>`
      : `<button class="btn btn--sm btn--primary" data-publish="${b.kind.slice(6)}" data-src="${id}">${DRAFT_LABEL[b.kind]}</button>`}</div></div>`;
}

async function doAction(a){
  const d=describeAction(a);
  const ok=await modal({title:d.label+"?", msg:d.text+"\n\nThis action is applied on GitHub immediately after you confirm.",
    choices:[{label:"Cancel"},{label:d.label,value:true,primary:!d.danger,danger:!!d.danger}]});
  if(!ok) return;
  const r=await post("/api/chat/action",{ticket:CHAT.ticket, spec:a});
  toast(r.ok ? d.label+" completed"+(r.pr?": "+prName(r.pr):"")+(r.sha?" ("+r.sha+")":"")+"." : d.label+" failed: "+(r.error||"unknown error"));
  loadTicket(CHAT.ticket);
}
function wireTurns(){
  $$("[data-action]").forEach(btn => btn.onclick = () => doAction(ACTION_SPECS[btn.dataset.action]));
  $$("[data-copy]").forEach(btn => btn.onclick = async () => {
    try { await navigator.clipboard.writeText(G(btn.dataset.copy).value); toast("Copied to clipboard."); }
    catch(e) { G(btn.dataset.copy).select(); toast("The text is selected. Press Cmd+C or Ctrl+C to copy it."); }
  });
  $$("[data-publish]").forEach(btn => btn.onclick = async () => {
    const kind=btn.dataset.publish, text=G(btn.dataset.src).value;
    const where = {jira:"as a comment on "+CHAT.ticket+" in Jira", pr:"as a comment on the PR", kb:"to the Bug Factory Knowledge Base, where all future runs will use it"}[kind];
    const ok = await modal({title:DRAFT_LABEL["draft:"+kind]+"?", msg:"The text is published exactly as shown "+where+". Review it before continuing; it cannot be withdrawn after publishing.",
      choices:[{label:"Cancel"},{label:DRAFT_LABEL["draft:"+kind],value:true,primary:true}]});
    if(!ok) return;
    btn.disabled=true;
    const r = await post("/api/chat/publish", {ticket:CHAT.ticket, kind, text});
    btn.disabled=false;
    toast(r.ok ? "Published"+(r.id?" ("+r.id+")":"")+"." : "The text could not be published: "+(r.error||"unknown error"));
    if(r.ok) loadTicket(CHAT.ticket);
  });
}

function renderPending(){
  const p=(CHAT.state||{}).pending||{commits:[]}, box=$("#chat-pending");
  if(!(p.commits||[]).length && !p.dirty){ box.hidden=true; return; }
  box.hidden=false;
  $("#pending-list").innerHTML = (p.commits||[]).map(c=>`<div class="mono">${esc(c)}</div>`).join("")
    + (p.dirty?`<div class="bad">Uncommitted changes in the worktree:<pre>${esc(p.dirty)}</pre></div>`:"");
  $("#pending-diff").textContent = p.diff||"";
  const n=(p.commits||[]).length, openPr=(CHAT.state.prs||[]).some(x=>x.state==="OPEN" && x.repo===p.repo);
  $("#chat-push").hidden = !!p.diverged; $("#chat-push").disabled = !n || !!p.dirty;
  $("#chat-force").hidden = !p.diverged; $("#chat-force").disabled = !!p.dirty;
  $("#chat-openpr").hidden = openPr || (!n && !p.branch_exists);
  $("#pending-note").textContent = p.diverged
    ? `These commits are based on ${p.base}, not on the current bug/${CHAT.ticket}. Pushing them replaces the branch.`
    : (p.branch_exists ? "" : `bug/${CHAT.ticket} does not exist on GitHub yet. Raise PR pushes the branch and opens a PR into ${p.base}.`);
}

function streamTurn(rid){
  if(CHAT.es) CHAT.es.close();
  const es = CHAT.es = new EventSource("/api/stream?run="+rid);
  es.onmessage = e => {
    let ev; try{ ev=JSON.parse(e.data); }catch(_){ return; }
    const box=document.querySelector(`#live-${rid} .chat-stream`); if(!box) return;
    if(ev.type==="assistant") (ev.message?.content||[]).forEach(b=>{
      if(b.type==="text" && b.text.trim()) box.insertAdjacentHTML("beforeend", `<div>${md(b.text)}</div>`);
      else if(b.type==="tool_use") box.insertAdjacentHTML("beforeend", toolLine(b));
    });
    const l=$("#chat-log"); l.scrollTop=l.scrollHeight;
  };
  es.addEventListener("end", () => { es.close(); if(CHAT.es===es) CHAT.es=null; loadTicket(CHAT.ticket); });
}

async function chatSend(mode){
  mode = mode || $("#chat-mode").value;
  const text=$("#chat-text").value.trim();
  if(mode!=="apply" && !text && !CHAT.imgs.length) return toast("Enter a message or attach a screenshot.");
  if(mode==="apply"){
    const ok=await modal({title:"Apply the proposed change?", msg:"The agent edits a worktree of bug/"+CHAT.ticket+", runs the affected specs and commits the change locally. Nothing is pushed until you review the diff and select Push.",
      choices:[{label:"Cancel"},{label:"Apply",value:true,primary:true}]});
    if(!ok) return;
  }
  $("#chat-send").disabled=true; $("#chat-apply").disabled=true;
  const r = await post("/api/chat/send", {ticket:CHAT.ticket, text, mode, images:CHAT.imgs.map(i=>({name:i.name,b64:i.b64}))});
  if(!r.ok){ $("#chat-send").disabled=false; $("#chat-apply").disabled=false; return toast(r.error||"The message could not be sent."); }
  $("#chat-text").value=""; CHAT.imgs=[]; renderImgs();
  await loadTicket(CHAT.ticket);
}

function addImages(files){
  [...files].filter(f=>/^image\/(png|jpeg|gif|webp)$/.test(f.type)).forEach(f=>{
    if(f.size>8e6) return toast(f.name+" exceeds the 8 MB limit and was not attached.");
    const rd=new FileReader();
    rd.onload=()=>{ CHAT.imgs.push({name:f.name||"pasted.png", url:rd.result, b64:String(rd.result).split(",")[1]}); renderImgs(); };
    rd.readAsDataURL(f);
  });
}
function renderImgs(){
  const box=$("#chat-imgs"); if(!box) return;
  box.innerHTML = CHAT.imgs.map((i,n)=>`<span class="chat-thumb"><img src="${i.url}" alt=""><button data-rm="${n}" title="Remove screenshot" aria-label="Remove screenshot">✕</button></span>`).join("");
  $$("[data-rm]").forEach(b=>b.onclick=()=>{ CHAT.imgs.splice(+b.dataset.rm,1); renderImgs(); });
}

const chatPush = () => doAction({action:"push"});
const chatForce = () => doAction({action:"force_push"});
function chatOpenPr(){
  const p=CHAT.state.pending, first=((p.commits||[])[0]||"").replace(/^\S+\s+/,"");
  doAction({action:"open_pr", base:p.base, title:first||CHAT.ticket,
            body:"Commits:\n"+(p.commits||[]).map(c=>"- "+c).join("\n")});
}
async function chatReset(){
  const ok=await modal({title:"Start a new conversation for "+CHAT.ticket+"?", msg:"The agent will no longer use this conversation, and the assistant's worktree will be removed. Unpushed commits in the worktree will be lost. The previous transcript is retained on disk.",
    choices:[{label:"Cancel"},{label:"Start new conversation",value:true,danger:true}]});
  if(!ok) return;
  const r=await post("/api/chat/reset",{ticket:CHAT.ticket});
  toast(r.ok?"New conversation started.":(r.error||"A new conversation could not be started.")); loadTicket(CHAT.ticket);
}
async function chatStop(){
  const t=(CHAT.state.turns||[]).find(x=>x.running); if(!t) return;
  const r=await post("/api/kill",{run:t.run_id});
  toast(r.ok?"Request stopped.":"The request could not be stopped: "+(r.error||"unknown error")); loadTicket(CHAT.ticket);
}

/* ── snyk remediation ── */
let SNYK_T=null;
async function loadSnyk(){
  await refreshSnyk(true);
  clearInterval(SNYK_T);
  SNYK_T = setInterval(() => { if(location.hash.startsWith("#snyk")) refreshSnyk(false); else clearInterval(SNYK_T); }, 10000);
}
async function refreshSnyk(first){
  let d; try { d = await api("/api/snyk/runs"); } catch(e) { return; }
  SNYK_EPIC = d.epic || SNYK_EPIC;
  if(first){
    const cur = $("#snyk-product").value || localStorage.getItem("snyk_product") || "pvs";
    $("#snyk-product").innerHTML = Object.entries(d.products).map(([k,v])=>`<option value="${esc(k)}" ${k===cur?"selected":""}>${esc(v)}</option>`).join("");
    if(!$("#snyk-release").value) $("#snyk-release").value = localStorage.getItem("snyk_release") || "";
  }
  $("#snyk-body").innerHTML = d.runs.length ? d.runs.map(r => {
    const res = r.result || {};
    const what = res.status==="pr" ? `Unfixed issues: ${res.before_unfixed ?? "unknown"} before, ${res.after_unfixed ?? "unknown"} after · <a href="${esc(res.pr_url)}" target="_blank" rel="noopener">View PR</a>${res.audit?` · Review: ${esc(res.audit)}`:""}`
      : res.status==="clean" ? "No vulnerabilities to remediate" : res.status==="stopped" ? "Stopped: "+esc((res.reason||"").slice(0,80)) : "—";
    return `<tr><td><a href="#runs/${r.id}">#${r.id}</a></td>
      <td><span class="badge b-${esc(r.status||"")}">${esc(statusLabel(r.status))}</span></td>
      <td>${esc(r.product||"")}</td><td>${esc(r.base||"")}</td>
      <td>${r.ticket?tlink(r.ticket):"—"}</td><td>${what}</td>
      <td class="muted">${ago(r.created)} ago</td>
      <td><div class="rowbtns"><a class="btn btn--sm" href="#runs/${r.id}">${r.status==="running"?"View progress":"View log"}</a>
        <button class="btn btn--ghost btn--sm" data-snyk-report="${r.id}" ${r.has_report?"":"disabled"}>View report</button>
        ${r.status==="running"?`<button class="btn btn--danger btn--sm" data-kill="${r.id}">Stop run</button>`:""}</div></td></tr>`;
  }).join("") : `<tr><td colspan="8" class="muted">No security remediation runs yet.</td></tr>`;
  $$("[data-snyk-report]").forEach(b => b.onclick = () => showSnykReport(b.dataset.snykReport));
  $$("#snyk-body [data-kill]").forEach(b => b.onclick = () => killRun(b.dataset.kill));
}
async function showSnykReport(id){
  const r = await fetch("/api/snyk/report?run="+encodeURIComponent(id));
  $("#snyk-report").textContent = r.ok ? await r.text() : "No report is available for this run yet.";
  $("#snyk-report-title").textContent = "Report for run #"+id;
  $("#snyk-report-panel").hidden = false;
  $("#snyk-report-panel").scrollIntoView({behavior:"smooth"});
}
let SNYK_EPIC = "the Snyk epic";
async function doSnyk(){
  const body = {product:$("#snyk-product").value, release:$("#snyk-release").value.trim(),
                ticket:$("#snyk-ticket").value.trim(), full_suite:$("#snyk-full").checked, auto_audit:$("#snyk-audit").checked};
  if(!/^\d+(\.\d+){1,3}$/.test(body.release)) return toast("Enter a release version, for example 7.6 or 7.1.3.");
  const ok = await modal({title:`Start security remediation for ${body.product} release_${body.release}?`,
    msg:`Bug Factory scans release_${body.release}, ${body.ticket?`posts the findings on ${body.ticket}`:`creates a Jira bug under ${SNYK_EPIC}`}, pushes a branch and opens a PR`+
        `${body.auto_audit?", and then runs Review and remediate on the PR":""}.${body.full_suite?" The full test suite is included, which takes approximately one hour.":""}`,
    choices:[{label:"Cancel"},{label:"Start remediation",value:true,primary:true}]});
  if(!ok) return;
  localStorage.setItem("snyk_product", body.product); localStorage.setItem("snyk_release", body.release);
  const r = await api("/api/snyk",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  if(!r.ok) return toast("Security remediation could not be started: "+(r.error||"unknown error"));
  toast("Security remediation run #"+r.run+" started."); openRun(r.run);
}

/* ── wiring ── */
/* ── row "More" menus ── */
document.addEventListener("click", e => {
  const btn = e.target.closest(".rowmenu__btn");
  const openPops = $$(".rowmenu__pop:not([hidden])");
  if (btn) {
    const pop = btn.nextElementSibling, wasOpen = !pop.hidden;
    openPops.forEach(p => { p.hidden = true; p.previousElementSibling.setAttribute("aria-expanded", "false"); });
    if (!wasOpen) {
      pop.hidden = false; btn.setAttribute("aria-expanded", "true");
      pop.classList.toggle("up", btn.getBoundingClientRect().bottom + pop.offsetHeight + 12 > window.innerHeight);
      pop.querySelector(".btn:not(:disabled)")?.focus();
    }
    return;
  }
  if (!e.target.closest(".rowmenu__pop") || e.target.closest(".rowmenu__pop .btn"))
    openPops.forEach(p => { p.hidden = true; p.previousElementSibling.setAttribute("aria-expanded", "false"); });
});
document.addEventListener("keydown", e => {
  if (e.key === "Escape") $$(".rowmenu__pop:not([hidden])").forEach(p => { p.hidden = true; p.previousElementSibling.focus(); });
});

/* ── command palette (⌘K / Ctrl+K) ── */
const CMDK = {items: [], idx: 0};
function cmdkItems(){
  const pages = Object.entries(VIEWS).filter(([k]) => k !== "ticket").map(([k, v]) => ({group: "Pages", label: v.title, hint: v.sub,
    icon: ({dashboard:"overview", run:"resolve", test:"verify", issues:"intake", snyk:"shield", runs:"activity", history:"history",
            kb:"knowledge", environments:"env", settings:"settings"})[k] || "overview", go: () => { location.hash = "#" + k; }}));
  const actions = [
    {group: "Actions", label: "Start a run", icon: "bolt", go: () => { location.hash = "#run"; setTimeout(() => $("#input")?.focus(), 120); }},
    {group: "Actions", label: "Report an issue", icon: "intake", go: () => { location.hash = "#issues"; setTimeout(() => $("#is-title")?.focus(), 120); }},
    {group: "Actions", label: "Open scheduler settings", icon: "settings", go: () => { location.hash = "#settings"; setTimeout(() => { const d = document.getElementById("sg-scheduler"); if (d) { d.open = true; d.scrollIntoView({block: "start"}); } }, 400); }},
    {group: "Actions", label: "Switch light / dark appearance", icon: "settings", go: () => $("#theme-toggle").click()},
    {group: "Actions", label: "Collapse or expand navigation", icon: "settings", go: () => $("#sb-toggle").click()},
  ];
  const prods = PRODUCTS.filter(p => p.id !== PRODUCT).map(p => ({group: "Products", label: `Switch to ${p.name}`, hint: p.project, icon: "env",
    go: () => { $("#product-switch").value = p.id; $("#product-switch").onchange(); }}));
  const tickets = (TICKETS || []).slice(0, 150).map(t => ({group: "Tickets", label: t.ticket, hint: `${noPr(t.decision, t.pr_urls) ? "Fix ready, no PR" : decisionLabel(t.decision)} · ${verdictLabel(t.verdict)}`,
    icon: "ticket", go: () => { location.hash = "#ticket/" + encodeURIComponent(t.ticket); }}));
  return [...pages, ...actions, ...prods, ...tickets];
}
function cmdkRender(){
  const q = $("#cmdk-q").value.trim().toLowerCase();
  const all = cmdkItems().filter(it => !q || `${it.label} ${it.hint || ""} ${it.group}`.toLowerCase().includes(q));
  CMDK.items = all.slice(0, 60); CMDK.idx = Math.min(CMDK.idx, Math.max(0, CMDK.items.length - 1));
  let last = "";
  $("#cmdk-list").innerHTML = CMDK.items.map((it, i) => {
    const head = it.group !== last ? `<div class="cmdk__group">${esc(it.group)}</div>` : ""; last = it.group;
    return head + `<div class="cmdk__item ${i === CMDK.idx ? "on" : ""}" role="option" data-i="${i}" aria-selected="${i === CMDK.idx}">
      <svg class="nav__ic"><use href="#i-${it.icon}"/></svg><span>${esc(it.label)}</span>${it.hint ? `<small>${esc(it.hint)}</small>` : ""}</div>`;
  }).join("") || '<div class="cmdk__empty">No results</div>';
  $("#cmdk-list .cmdk__item.on")?.scrollIntoView({block: "nearest"});
}
async function cmdkOpen(){
  if (!TICKETS || !TICKETS.length) { try { await refreshTickets(); } catch(e) {} }
  $("#cmdk").hidden = false; $("#cmdk-q").value = ""; CMDK.idx = 0; cmdkRender(); $("#cmdk-q").focus();
}
function cmdkClose(){ $("#cmdk").hidden = true; }
function cmdkRun(i){ const it = CMDK.items[i]; if (!it) return; cmdkClose(); it.go(); }
function initCmdk(){
  $("#cmdk-open").onclick = cmdkOpen;
  $("#cmdk-q").oninput = () => { CMDK.idx = 0; cmdkRender(); };
  $("#cmdk-q").onkeydown = e => {
    if (e.key === "ArrowDown") { e.preventDefault(); CMDK.idx = Math.min(CMDK.idx + 1, CMDK.items.length - 1); cmdkRender(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); CMDK.idx = Math.max(CMDK.idx - 1, 0); cmdkRender(); }
    else if (e.key === "Enter") { e.preventDefault(); cmdkRun(CMDK.idx); }
    else if (e.key === "Escape") { e.preventDefault(); cmdkClose(); }
  };
  $("#cmdk-list").onclick = e => { const it = e.target.closest(".cmdk__item"); if (it) cmdkRun(+it.dataset.i); };
  $("#cmdk").onclick = e => { if (e.target.id === "cmdk") cmdkClose(); };
  document.addEventListener("keydown", e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); $("#cmdk").hidden ? cmdkOpen() : cmdkClose(); }
  });
}

/* ── Resolve Tickets: Live / Preview segmented control (the hidden select stays the source of truth) ── */
function initModeSeg(){
  const seg = $("#mode-seg"), sel = $("#mode");
  if (!seg) return;
  const paint = () => [...seg.querySelectorAll("button")].forEach(b => b.setAttribute("aria-pressed", String(b.dataset.v === sel.value)));
  seg.onclick = e => { const b = e.target.closest("button[data-v]"); if (!b) return; sel.value = b.dataset.v; paint(); };
  paint();
}

/* ── settings page controls ── */
function initSettingsUi(){
  $("#cfg-search").oninput = cfgFilter;
  $("#cfg-expand").onclick = () => $$("#settings-index ~ .settings-main .sgroup").forEach(d => d.open = true);
  $("#cfg-collapse").onclick = () => $$("#settings-index ~ .settings-main .sgroup").forEach(d => d.open = false);
  $("#cfg-discard").onclick = () => { loadCfg(); toast("Changes discarded."); };
  ["input", "change", "click"].forEach(ev => $("#cfg-groups").addEventListener(ev, cfgDirtyCheck));
}

/* ── collapsible sidebar ── remembered per browser; starts collapsed on narrow windows */
function initSidebar(){
  const app = $(".app"), btn = $("#sb-toggle");
  let pref = null; try { pref = localStorage.getItem("bf_sidebar"); } catch(e) {}
  const apply = collapsed => {
    app.classList.toggle("is-collapsed", collapsed);
    btn.setAttribute("aria-expanded", String(!collapsed));
    const label = collapsed ? "Expand navigation" : "Collapse navigation";
    btn.title = label; btn.setAttribute("aria-label", label);
  };
  apply(pref ? pref === "collapsed" : window.innerWidth < 1280);
  btn.onclick = () => {
    const collapsed = !app.classList.contains("is-collapsed");
    apply(collapsed);
    try { localStorage.setItem("bf_sidebar", collapsed ? "collapsed" : "expanded"); } catch(e) {}
  };
}
function initTheme(){
  const saved = localStorage.getItem("theme");
  if(saved) document.documentElement.dataset.theme = saved;
  $("#theme-toggle").onclick = () => {
    const cur = document.documentElement.dataset.theme;
    const next = cur==="dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next; localStorage.setItem("theme", next);
  };
}
document.addEventListener("DOMContentLoaded", async () => {
  initTheme();
  initSidebar();
  initCmdk();
  initModeSeg();
  initSettingsUi();
  await initProducts();
  try { JIRA_BASE = (await api("/api/config")).jira_base || ""; } catch(e) {}
  $("#run-btn").onclick = doRun;
  $("#ts-go").onclick = testGo;
  $("#ts-signin").onclick = testSignin;
  $("#ts-env").addEventListener("input", tsEnvNote);
  $("#snyk-btn").onclick = doSnyk;
  $("#snyk-report-close").onclick = () => { $("#snyk-report-panel").hidden = true; };
  $("#live-close").onclick = closeLog;
  $("#is-create").onclick = createIssue; $("#is-filter").oninput = renderIssues;
  $("#is-file").onchange = e => { addIssueImages(e.target.files); e.target.value=""; };
  $("#log-raw").onchange = () => WATCH_RUN && watch(WATCH_RUN);
  $("#log-follow").onchange = () => renderLog();
  $("#runs-filter").oninput = renderRuns; $("#runs-status").onchange = renderRuns;
  $("#live-kill").onclick = () => killRun(WATCH_RUN);
  $("#refresh").onclick = () => route();
  $("#filter").oninput = renderHistory; $("#filter-dec").onchange = renderHistory;
  $("#kb-filter").oninput = () => KB && renderKB();
  $("#env-new").onclick = () => { $("#env-onboard-panel").hidden=true; showEnvForm(null); };
  $("#env-onboard").onclick = showOnboard;
  $("#ob-cancel").onclick = () => { $("#env-onboard-panel").hidden=true; };
  $("#kbs-sync").onclick = syncKB;
  $("#ob-go").onclick = runOnboard;
  $("#env-cancel").onclick = () => { $("#env-form-panel").hidden = true; };
  $("#e-add-src").onclick = () => addSourceRow();
  $("#e-save").onclick = saveEnv;
  $("#e-pg-auth").onchange = () => toggleAuth("pg");
  $("#cfg-save").onclick = saveCfg;
  $("#cfg-reset").onclick = resetCfg;
  $("#save-defaults").onclick = () => { localStorage.setItem("def_base",$("#set-base").value); localStorage.setItem("def_env",$("#set-env").value); toast("Defaults saved."); };
  $("#save-budget").onclick = async () => {
    await api("/api/budget",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({budget:parseInt($("#set-budget").value)||0})});
    toast("Budget saved."); refreshTokens();
  };
  $("#chat-send").onclick = () => chatSend();
  $("#chat-mode").onchange = () => { const act=$("#chat-mode").value==="act"; $("#chat-send").textContent = act ? "Send and act" : "Ask"; $("#chat-send").classList.toggle("btn--act", act); };
  $("#chat-force").onclick = chatForce;
  $("#chat-openpr").onclick = chatOpenPr;
  $("#chat-apply").onclick = () => chatSend("apply");
  $("#chat-push").onclick = chatPush;
  $("#chat-reset").onclick = chatReset;
  $("#chat-stop").onclick = chatStop;
  $("#chat-file").onchange = e => { addImages(e.target.files); e.target.value=""; };
  $("#chat-evfile").onchange = async e => { const fs=[...e.target.files]; e.target.value=""; await uploadEvidence(CHAT.ticket, fs); };
  $("#chat-text").addEventListener("keydown", e => { if(e.key==="Enter" && (e.metaKey||e.ctrlKey)) chatSend(); });
  route();
  setInterval(refreshTokens, 15000);
  refreshRuns(); setInterval(() => { if(!location.hash.startsWith("#runs")) refreshRuns(); }, 15000);
  setInterval(async () => { if(location.hash.startsWith("#test")) return;
    try { renderApprovals((await api("/api/approvals")).approvals || []); } catch(e){} }, 15000);
});
