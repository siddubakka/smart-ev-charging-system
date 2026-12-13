/** Find elements wider than the viewport (horizontal-overflow QA). */
const { chromium } = require('playwright-core');
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const BASE = 'http://127.0.0.1:5000';

(async () => {
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();

  async function login(email, pass) {
    await page.goto(BASE + '/login', { waitUntil: 'networkidle' });
    await page.fill('#email', email);
    await page.fill('#password', pass);
    await Promise.all([
      page.waitForNavigation({ waitUntil: 'networkidle' }),
      page.click('button[type="submit"]'),
    ]);
  }

  async function probe(label) {
    const info = await page.evaluate(() => {
      const cw = document.documentElement.clientWidth;
      const bad = [];
      document.querySelectorAll('*').forEach((el) => {
        const r = el.getBoundingClientRect();
        if (r.right > cw + 1 && r.width > 0) {
          bad.push({
            tag: el.tagName.toLowerCase(),
            cls: (el.className && el.className.toString().slice(0, 60)) || '',
            right: Math.round(r.right),
            w: Math.round(r.width),
          });
        }
      });
      return { scrollW: document.documentElement.scrollWidth, cw, bad: bad.slice(0, 12) };
    });
    console.log(`\n== ${label} == scrollWidth=${info.scrollW} client=${info.cw}`);
    info.bad.forEach((b) => console.log(`   ${b.tag}.${b.cls}  right=${b.right} w=${b.w}`));
  }

  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  await probe('home');
  await page.goto(BASE + '/stations', { waitUntil: 'networkidle' });
  await probe('stations');
  await login('admin@evcharge.in', 'admin@123');
  await probe('admin dashboard');
  await page.goto(BASE + '/admin/queries', { waitUntil: 'networkidle' });
  await probe('query lab');
  await page.goto(BASE + '/admin/chargers', { waitUntil: 'networkidle' });
  await probe('admin chargers');

  // phone-width pass (390x844, iPhone-ish)
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  await probe('MOBILE home');
  await page.goto(BASE + '/stations', { waitUntil: 'networkidle' });
  await probe('MOBILE stations');
  await page.goto(BASE + '/admin/', { waitUntil: 'networkidle' });
  await probe('MOBILE admin dashboard');
  await page.goto(BASE + '/admin/queries', { waitUntil: 'networkidle' });
  // run a query first so the result table exists in the mobile probe too
  await Promise.all([
    page.waitForNavigation({ waitUntil: 'networkidle' }),
    page.click('form.query-card button[type="submit"]'),
  ]);
  await probe('MOBILE query lab (with result)');
  await page.goto(BASE + '/logout', { waitUntil: 'networkidle' });
  await page.goto(BASE + '/login', { waitUntil: 'networkidle' });
  await probe('MOBILE login');

  await browser.close();
})();
