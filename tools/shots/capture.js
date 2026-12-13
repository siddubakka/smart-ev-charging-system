/**
 * Screenshot pipeline for VoltSlot (report Chapter 7 figures + README).
 *
 *   node capture.js            -> captures every scenario
 *   node capture.js home       -> captures only the matching scenario key
 *
 * Requires: Flask running on 127.0.0.1:5000, Chrome installed.
 * Output:   docs/screenshots/*.png  (deviceScaleFactor 2, 1440x900)
 */
const { chromium } = require('playwright-core');
const path = require('path');
const fs = require('fs');

const BASE = 'http://127.0.0.1:5000';
const OUT = path.resolve(__dirname, '..', '..', 'docs', 'screenshots');
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const ONLY = process.argv[2] || null;

const consoleErrors = [];

async function login(page, email, password) {
  await page.goto(BASE + '/login', { waitUntil: 'networkidle' });
  await page.fill('#email', email);
  await page.fill('#password', password);
  await Promise.all([
    page.waitForNavigation({ waitUntil: 'networkidle' }),
    page.click('button[type="submit"]'),
  ]);
}

async function logout(page) {
  await page.goto(BASE + '/logout', { waitUntil: 'networkidle' });
}

const scenarios = {
  /* ---- report Fig 7.1 ---- */
  async home(page) {
    await page.goto(BASE + '/', { waitUntil: 'networkidle' });
    await page.waitForTimeout(900);
    await page.screenshot({ path: path.join(OUT, '01-home-page.png') });
    await page.screenshot({ path: path.join(OUT, '01-home-page-full.png'), fullPage: true });
  },

  /* ---- report Fig 7.2 ---- */
  async login(page) {
    await page.goto(BASE + '/login', { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(OUT, '02-login-page.png') });
  },

  /* ---- report Fig 7.3 ---- */
  async booking(page) {
    await login(page, 'aarav@example.com', 'user@123');
    await page.goto(BASE + '/stations?city=Bengaluru', { waitUntil: 'networkidle' });
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(OUT, '03-station-search.png') });
    await page.click('[data-book]');
    await page.waitForSelector('#bookModal.show', { timeout: 5000 });
    await page.waitForTimeout(500);
    await page.screenshot({ path: path.join(OUT, '03-station-search-slot-booking.png') });
  },

  /* ---- report Fig 7.4 ---- */
  async admin(page) {
    await logout(page);
    await login(page, 'admin@evcharge.in', 'admin@123');
    await page.waitForTimeout(1100); // Chart.js paint
    await page.screenshot({ path: path.join(OUT, '04-admin-dashboard-revenue.png'), fullPage: true });
  },

  /* ---- report Fig 7.5 (duplicate email alert) ---- */
  async error(page) {
    await logout(page);
    await page.goto(BASE + '/register', { waitUntil: 'networkidle' });
    await page.fill('#full_name', 'Aarav Sharma');
    await page.fill('#email', 'aarav@example.com');
    await page.fill('#phone', '9876543210');
    await page.fill('#password', 'duplicate123');
    await Promise.all([
      page.waitForNavigation({ waitUntil: 'networkidle' }),
      page.click('button[type="submit"]'),
    ]);
    await page.waitForSelector('.alert-app--danger', { timeout: 5000 });
    await page.waitForTimeout(450);
    await page.screenshot({ path: path.join(OUT, '05-error-handling-alert.png') });
  },

  /* ---- report Fig 7.6 support: Query Lab executing report SQL ---- */
  async querylab(page) {
    await login(page, 'admin@evcharge.in', 'admin@123');
    await page.goto(BASE + '/admin/queries', { waitUntil: 'networkidle' });
    await Promise.all([
      page.waitForNavigation({ waitUntil: 'networkidle' }),
      page.click('form.query-card button[type="submit"]'),
    ]);
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(OUT, '06-query-lab-join.png'), fullPage: true });
  },

  /* ---- extras for README ---- */
  async bookings(page) {
    await logout(page);
    await login(page, 'aarav@example.com', 'user@123');
    await page.goto(BASE + '/bookings', { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(OUT, '07-my-bookings.png') });
  },

  async vehicles(page) {
    await page.goto(BASE + '/vehicles', { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(OUT, '08-my-vehicles.png') });
  },

  async audit(page) {
    await logout(page);
    await login(page, 'admin@evcharge.in', 'admin@123');
    await page.goto(BASE + '/admin/audit', { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(OUT, '09-audit-log.png') });
  },

  async register(page) {
    await logout(page);
    await page.goto(BASE + '/register', { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(OUT, '10-register-page.png') });
  },

  async stationsadmin(page) {
    await logout(page);
    await login(page, 'admin@evcharge.in', 'admin@123');
    await page.goto(BASE + '/admin/chargers', { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(OUT, '11-admin-chargers.png'), fullPage: true });
  },
};

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const ctx = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 2,
  });
  const page = await ctx.newPage();
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => consoleErrors.push('pageerror: ' + err.message));

  try {
    for (const [key, fn] of Object.entries(scenarios)) {
      if (ONLY && key !== ONLY) continue;
      process.stdout.write(`capturing ${key} ... `);
      await fn(page);
      console.log('ok');
    }
  } finally {
    await browser.close();
  }

  console.log('\nconsole errors:', consoleErrors.length);
  consoleErrors.forEach((e) => console.log('  ! ' + e));
  console.log('output ->', OUT);
})();
