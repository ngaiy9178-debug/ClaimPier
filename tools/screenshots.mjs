import { chromium } from 'playwright';
import { mkdir } from 'node:fs/promises';
import { withServer } from './local-server.mjs';

await mkdir('docs/images', { recursive: true });
await withServer('deberta', async (baseURL) => {
  const browser = await chromium.launch({ args: ['--disable-lcd-text'] });
  try {
    for (const locale of ['zh', 'en', 'zh-TW']) {
      const page = await browser.newPage({
        viewport: { width: 1440, height: 920 },
        locale: locale === 'zh' ? 'zh-CN' : locale === 'en' ? 'en-US' : 'zh-TW',
        deviceScaleFactor: 1.25,
      });
      await page.goto(baseURL + '?lang=' + locale);
      await page.waitForSelector('.claim.open', { timeout: 60000 });
      await page.screenshot({ path: `docs/images/audit-${locale}.png`, fullPage: true });
      await page.locator('.filters [data-filter="citations"]').click();
      await page.locator('[data-claim="3"]').click();
      await page.locator('.claim.open .scores summary').first().click();
      await page.locator('#report').screenshot({ path: `docs/images/citation-${locale}.png` });
      await page.close();
    }
  } finally {
    await browser.close();
  }
});
