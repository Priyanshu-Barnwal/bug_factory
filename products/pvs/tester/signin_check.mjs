// Is the BQA tester's hosted Chrome (CDP 9222) signed in to this PV Signal? Opens the URL in a new tab, waits for
// redirects to settle, prints {"signed_in": bool, "landed": "<url without query>"} and closes only that tab.
// Usage: node signin_check.mjs <playwright-core dir> <pvs url>
import { createRequire } from 'module';
const [pwDir, pvsUrl] = process.argv.slice(2);
const { chromium } = createRequire(import.meta.url)(pwDir);
let page;
try {
  const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
  page = await browser.contexts()[0].newPage();
  await page.goto(pvsUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForTimeout(4000);
  const url = page.url().split('?')[0];
  const login = /microsoftonline|saml2|login\/auth|\/login\b|okta|adfs/i.test(url);
  console.log(JSON.stringify({ signed_in: !login, landed: url }));
} catch (e) {
  console.log(JSON.stringify({ signed_in: false, error: String(e.message).slice(0, 300) }));
} finally {
  try { if (page) await page.close(); } catch { /* ignore */ }
  process.exit(0);   // never browser.close(): the hosted Chrome keeps running
}
