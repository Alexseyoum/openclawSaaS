const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

async function main() {
  const url = process.argv[2];
  if (!url) {
    console.error('usage: node smoke_test.js <url>');
    process.exit(1);
  }

  const outDir = path.join(
    process.env.HOME,
    'openclaw-instances',
    'tesfa-dashboard-investor',
    '.state',
    'browser-smoke'
  );

  fs.mkdirSync(outDir, { recursive: true });

  const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
  const screenshotPath = path.join(outDir, `smoke-${timestamp}.png`);

  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

  let result = {
    status: 'ok',
    url,
    title: null,
    finalUrl: null,
    screenshotPath,
  };

  try {
    await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 });
    await page.screenshot({ path: screenshotPath, fullPage: true });
    result.title = await page.title();
    result.finalUrl = page.url();
    console.log(JSON.stringify(result, null, 2));
  } catch (error) {
    result.status = 'error';
    result.error = error instanceof Error ? error.message : String(error);
    console.log(JSON.stringify(result, null, 2));
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
}

main();
