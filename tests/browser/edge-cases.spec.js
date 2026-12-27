import { expect, test } from '@playwright/test';

test.beforeEach(async ({ page }) => {
  await page.goto('/?lang=zh');
  await expect(page.locator('.claim')).toHaveCount(5);
});

test('uses Traditional Chinese for a zh-TW browser and honors an explicit language', async ({
  browser,
}) => {
  const localized = await browser.newPage({ locale: 'zh-TW', baseURL: process.env.CLAIMPIER_TEST_URL });
  try {
    await localized.goto('/');
    await expect(localized.locator('h1:visible')).toHaveText('回答查核');
    await expect(localized.locator('.claim.open blockquote:visible')).toContainText(
      '免費版每月可查詢 5000 次',
    );
    await expect(localized.locator('[data-claim="3"]')).toContainText('引用錯誤');
    await localized.goto('/?lang=en');
    await expect(localized.locator('h1:visible')).toHaveText('Answer audit');
    await expect(localized.locator('.claim')).toHaveCount(5);
  } finally {
    await localized.close();
  }
});

test('pure demo changes language, edited input does not', async ({ page }) => {
  await page.click('#language');
  await page.click('[data-locale="en"]');
  await expect(page.locator('#answer')).toHaveValue(/can run vector/);
  await expect(page.locator('.claim')).toHaveCount(5);
  await page.fill('#answer', 'My own text.');
  await page.click('#language');
  await page.click('[data-locale="zh"]');
  await expect(page.locator('#answer')).toHaveValue('My own text.');
  await expect(page.locator('#result')).toContainText('输入已更改');
});

test('a mistaken reference shows both the claimed and recovered source', async ({ page }) => {
  await page.click('[data-claim="3"]');
  const excerpts = page.locator('#detail-3 > .passage');
  await expect(excerpts).toHaveCount(2);
  await expect(excerpts.first()).toContainText('[3]');
  await expect(excerpts.last()).toContainText('[2]');
  await expect(excerpts.last()).toContainText('已引用');
});

test('imported source files get distinct IDs and display safe text', async ({ page }) => {
  await page.click('#new');
  await page.fill('#answer', '山谷有桥 [2]。');
  await page.locator('#doc-files').setInputFiles([
    { name: 'notes.md', mimeType: 'text/markdown', buffer: Buffer.from('## 路线\n沿河前行。') },
    { name: '<b>guide</b>.txt', mimeType: 'text/plain', buffer: Buffer.from('山谷有桥。') },
  ]);
  await expect(page.locator('.source-item')).toHaveCount(2);
  await expect(page.locator('.source-item b')).toHaveCount(0);
  await page.click('#run');
  await expect(page.locator('.claim .badge')).toHaveText('有据支持');
});

test('a server rejection cannot be exported as an old audit', async ({ page }) => {
  await page.fill('#answer', '[1]');
  await page.click('#run');
  await expect(page.locator('#result')).toContainText('核查未完成');
  await expect(page.locator('.claim')).toHaveCount(0);
  await expect(page.locator('#save-report')).toBeDisabled();
  await page.fill('#answer', '项目采用 Apache 2.0 许可证 [3]。');
  await page.click('#run');
  await expect(page.locator('.claim .badge')).toHaveText('有据支持');
});

test('a Windows batch answer keeps its punctuation when a reference is corrected', async ({ page }) => {
  await page.click('[data-page="batch"]');
  const data = {
    answer: '使用手冊 [a]。\r\n📦 支援匯出地圖 [missing]。',
    sources: [{ id: 'a', text: '使用手冊。📦 支援匯出地圖。' }],
  };
  await page.fill('#batch-input', JSON.stringify(data));
  await page.click('#batch-run');
  await page.click('.batch-row');
  await page.click('[data-apply="2"]');
  await expect(page.locator('#answer')).toHaveValue('使用手冊 [a]。\n📦 支援匯出地圖 [a]。');
  await expect(page.locator('[data-claim="2"] .badge')).toHaveText('有据支持');
  await page.click('#undo');
  await expect(page.locator('#answer')).toHaveValue(data.answer.replace('\r\n', '\n'));
  await expect(page.locator('[data-apply="2"]')).toBeVisible();
});
