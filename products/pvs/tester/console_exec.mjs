// Runs one Groovy snippet in the PVS web console through the BQA tester's hosted, signed-in Chrome (CDP 9222).
// Called only by products/pvs/tester/hardtest.py, which screens the script first. Based on bqa-bug-tester-mac/tools/console_exec.mjs,
// with the console key read from a per-environment file. The key is never printed.
// Usage: node console_exec.mjs <playwright-core dir> <pvs url> <groovy file> <key file> [privileged]
import { createRequire } from 'module';
import { readFileSync } from 'fs';
const [pwDir, pvsUrl, codeFile, keyFile, mode] = process.argv.slice(2);
const require = createRequire(import.meta.url);
const { chromium } = require(pwDir);
let key = readFileSync(keyFile, 'utf8').split('\n')[0].trim();
key = key.replace(/^PVS_CONSOLE_KEY=/, '').replace(/#.*$/, '').trim();
const scrub = s => String(s ?? '').split(key).join('<key>').replace(/accessKey=[^&\s"]+/g, 'accessKey=<key>');
const code = readFileSync(codeFile, 'utf8');
const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
const ctx = browser.contexts()[0];
const page = await ctx.newPage();
try {
  const resp = await page.goto(`${pvsUrl}/console?accessKey=${encodeURIComponent(key)}`);
  if (!resp || resp.status() >= 400 || /saml2|microsoftonline|login\/auth/.test(page.url())) {
    console.log(JSON.stringify({ error: `console page not available (HTTP ${resp && resp.status()}, landed on ${scrub(page.url().split('?')[0])}); sign in to this environment in the tester's Chrome` }));
  } else {
    const out = await page.evaluate(async ({ base, code, key, privileged }) => {
      let execToken = null;
      if (privileged) {   // the parameter the page's own Ctrl+Shift+F6 handler adds, read from the page
        const m = document.documentElement.innerHTML.match(/executeCode=(executeCode_[A-Za-z0-9]+)/);
        if (!m) return { error: 'privileged execute token not found on the console page' };
        execToken = m[1];
      }
      const csrf = document.querySelector('meta[name="_csrf"]')?.content;
      const csrfHeader = document.querySelector('meta[name="_csrf_header"]')?.content || 'X-CSRF-TOKEN';
      const body = new URLSearchParams({ code, captureStdout: 'true', autoImportDomains: 'true' });
      if (execToken) body.set('executeCode', execToken);
      const headers = { 'Content-Type': 'application/x-www-form-urlencoded', 'X-Requested-With': 'XMLHttpRequest' };
      if (csrf) headers[csrfHeader] = csrf;
      const r = await fetch(`${base}/console/execute?accessKey=${encodeURIComponent(key)}`,
                            { method: 'POST', headers, body, credentials: 'include' });
      const t = await r.text();
      try { const j = JSON.parse(t); return { status: r.status, result: j.result, output: j.output, exception: j.exception }; }
      catch { return { status: r.status, text: t.slice(0, 500) }; }
    }, { base: pvsUrl, code, key, privileged: mode === 'privileged' });
    console.log(scrub(JSON.stringify(out, null, 1)));
  }
} catch (e) {
  console.log(JSON.stringify({ error: scrub(e.message).slice(0, 400) }));
} finally {
  await page.close();
  process.exit(0);   // drop the CDP connection only; never browser.close(), the hosted Chrome keeps running
}
