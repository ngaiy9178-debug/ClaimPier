import { expect, test } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const axe = await readFile(require.resolve('axe-core/axe.min.js'), 'utf8');
const model = process.env.CLAIMPIER_TEST_MODEL || 'rules';

async function open(page, lang = 'zh') {
  const problems = [];
  page.on('pageerror', (e) => problems.push(e.message));
  page.on('request', (r) => {
    if (!r.url().startsWith(process.env.CLAIMPIER_TEST_URL)) problems.push(r.url());
  });
  await page.goto('/?lang=' + lang);
  await expect(page.locator('.claim')).toHaveCount(5);
  return problems;
}

async function checkSize(page) {
  const widths = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  expect(widths[0]).toBeLessThanOrEqual(widths[1]);
}

async function download(page, selector) {
  const pending = page.waitForEvent('download');
  await page.click(selector);
  const item = await pending;
  return readFile(await item.path(), 'utf8');
}

async function sendCase(page, obj) {
  await page.locator('#input-file').setInputFiles({
    name: 'case.json',
    mimeType: 'application/json',
    buffer: Buffer.from(JSON.stringify(obj)),
  });
}

test('audits locally, filters rows and opens exact source text', async ({ page }) => {
  const problems = await open(page);
  await expect(page.locator('.claim.open .badge')).toContainText('与原文矛盾');
  await expect(page.locator('.claim.open blockquote mark').first()).toContainText('5000');
  await page.locator('.claim.open .scores summary').first().click();
  await expect(page.locator('.scores[open] .score-line')).toHaveCount(model === 'rules' ? 0 : 3);
  await page.locator('.claim.open [data-locate]').first().click();
  await expect(page.locator('.original mark')).toHaveText('免费版每月包含 5000 次查询。');
  await page.keyboard.press('Escape');
  await page.locator('.filters [data-filter="citations"]').click();
  await expect(page.locator('.claim')).toHaveCount(1);
  await expect(page.locator('.claim')).toHaveText(/引用错位/);
  await page.locator('.metric[data-filter="contradicted"]').click();
  await expect(page.locator('.claim')).toHaveCount(1);
  await page.locator('.filters [data-filter="all"]').click();
  await expect(page.locator('.claim')).toHaveCount(5);
  expect(problems).toEqual([]);
});

test('applies only one reference and supports undo and invalidation', async ({ page }) => {
  const problems = await open(page, 'en');
  const original = await page.locator('#answer').inputValue();
  await page.locator('[data-claim="3"]').click();
  await page.locator('[data-apply="3"]').click();
  await expect(page.locator('#answer')).toHaveValue(original.replace('license [2]', 'license [3]'));
  await expect(page.locator('[data-claim="3"] .badge')).toHaveText('Supported');
  await page.locator('#undo').click();
  await expect(page.locator('#answer')).toHaveValue(original);
  await expect(page.locator('[data-claim="3"] .badge')).toHaveText('Wrong citation');
  await page.locator('#answer').fill('The project uses the Apache 2.0 license [3].');
  await expect(page.locator('.claim')).toHaveCount(0);
  await expect(page.locator('#save-report')).toBeDisabled();
  await page.locator('#answer').press('Control+Enter');
  await expect(page.locator('.claim .badge')).toHaveText('Supported');
  expect(problems).toEqual([]);
});

test('source creation, duplicate validation and deletion', async ({ page }) => {
  const problems = await open(page);
  await page.click('#new');
  await page.fill('#answer', '地图支持打印 [1]。');
  await expect(page.locator('#run')).toBeDisabled();
  await page.click('[data-menu="add-menu"]');
  await page.click('#add');
  await page.fill('#source-title', '地图指南');
  await page.fill('#source-text', '地图支持打印。');
  await page.click('[form="source-form"]');
  await page.click('#run');
  await expect(page.locator('.claim .badge')).toHaveText('有据支持');
  await page.click('[data-menu="add-menu"]');
  await page.click('#add');
  await page.fill('#source-id', '1');
  await page.fill('#source-title', '重复');
  await page.fill('#source-text', '重复。');
  await page.click('[form="source-form"]');
  await expect(page.locator('#form-error')).toHaveText(/编号重复/);
  await page.keyboard.press('Escape');
  await page.click('.source-item');
  await page.click('#remove');
  await page.click('#confirm');
  await expect(page.locator('.source-item')).toHaveCount(0);
  await expect(page.locator('#run')).toBeDisabled();
  expect(problems).toEqual([]);
});

test('JSON import, non-BMP offsets, safe text and downloads', async ({ page }) => {
  const problems = await open(page, 'en');
  const data = {
    answer: '📦 The archive is public [wrong].',
    sources: [{ id: 'doc', title: '<b>Manual</b>', text: '🚲 Welcome. 📦 The archive is public.' }],
  };
  await sendCase(page, data);
  await expect(page.locator('.claim')).toHaveCount(1);
  await expect(page.locator('.source-meta strong')).toHaveText('<b>Manual</b>');
  await expect(page.locator('.source-meta strong b')).toHaveCount(0);
  await page.locator('[data-locate]').first().click();
  await expect(page.locator('.original mark')).toHaveText('📦 The archive is public.');
  await page.keyboard.press('Escape');
  await page.click('#export');
  expect(JSON.parse(await download(page, '#save-case'))).toEqual(data);
  await page.click('#export');
  expect(JSON.parse(await download(page, '#save-report')).claims[0].suggestion).toEqual('doc');
  await page.click('#export');
  const md = await download(page, '#save-markdown');
  expect(md).toContain('ClaimPier');
  expect(md).not.toContain('<b>Manual');
  await page.locator('[data-apply="1"]').click();
  await expect(page.locator('#answer')).toHaveValue('📦 The archive is public [doc].');
  await expect(page.locator('.claim .badge')).toHaveText('Supported');
  expect(problems).toEqual([]);
});

test('invalid input leaves user text intact, language switch preserves it', async ({ page }) => {
  const problems = await open(page);
  await page.fill('#answer', '暂存我的内容。');
  await sendCase(page, { answer: 'x', sources: [] });
  await expect(page.locator('#toast')).toHaveText(/输入格式/);
  await page.click('#language');
  await page.click('[data-locale="en"]');
  await expect(page.locator('h1:visible')).toHaveText('Answer audit');
  await expect(page.locator('#answer')).toHaveValue('暂存我的内容。');
  await page.click('#new');
  await page.keyboard.press('Escape');
  await expect(page.locator('#answer')).toHaveValue('暂存我的内容。');
  await page.click('[data-page="guide"]');
  await expect(page.locator('pre')).toHaveCount(4);
  expect(problems).toEqual([]);
});

test('shows contradictory sources and can insert a missing citation', async ({ page }) => {
  const problems = await open(page);
  await page.click('[data-menu="sample-menu"]');
  await page.click('[data-sample="1"]');
  await expect(page.locator('.claim')).toHaveCount(3);
  await expect(page.locator('.claim.open .badge')).toHaveText('资料分歧');
  await expect(page.locator('.claim.open .claim-body > .passage')).toHaveCount(2);
  await page.locator('[data-claim="3"]').click();
  await page.locator('[data-apply="3"]').click();
  await expect(page.locator('#answer')).toHaveValue(/自习室 \[A\]。/);
  await expect(page.locator('[data-claim="3"] .badge')).toHaveText('有据支持');
  expect(problems).toEqual([]);
});

test('batch preserves line numbers, reports errors and opens individual reports', async ({ page }) => {
  const problems = await open(page);
  await page.click('[data-page="batch"]');
  const single = { answer: 'One seat [b].', sources: [{ id: 'b', text: 'One seat.' }] };
  await page.fill('#batch-input', JSON.stringify(single) + '\n\nnot-json');
  await page.click('#batch-run');
  await expect(page.locator('.batch-row')).toHaveCount(2);
  await expect(page.locator('.batch-row').last()).toBeDisabled();
  const rows = (await download(page, '#batch-export')).trim().split('\n').map(JSON.parse);
  expect(rows[0].summary.verified).toBe(1);
  expect(rows[1].line).toBe(3);
  expect(rows[1].error).toBeTruthy();
  await page.locator('.batch-row').first().click();
  await expect(page.locator('#answer')).toHaveValue(single.answer);
  await expect(page.locator('.claim')).toHaveCount(1);
  expect(problems).toEqual([]);
});

test('phone, tablet and desktop stay inside viewport in all locales', async ({ page }) => {
  const problems = await open(page);
  for (const lang of ['zh', 'en', 'zh-TW']) {
    if (lang !== 'zh') {
      await page.click('[data-page="workbench"]');
      await page.click('#language');
      await page.click(`[data-locale="${lang}"]`);
      await expect(page.locator('.claim')).toHaveCount(5);
    }
    for (const width of [320, 360, 390, 420, 540, 768, 920, 1024, 1440]) {
      await page.setViewportSize({ width, height: 820 });
      for (const tab of ['workbench', 'batch', 'guide']) {
        await page.click(`[data-page="${tab}"]`);
        await checkSize(page);
      }
    }
  }
  expect(problems).toEqual([]);
});

test('automated accessibility checks for primary views', async ({ page }) => {
  await open(page, 'en');
  await page.evaluate(axe);
  for (const name of ['workbench', 'batch', 'guide']) {
    await page.click(`[data-page="${name}"]`);
    const issues = await page.evaluate(async () => {
      const result = await window.axe.run(document, {
        runOnly: {
          type: 'tag',
          values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'],
        },
      });
      return result.violations.map((v) => [v.id, v.nodes.map((n) => [n.target, n.failureSummary])]);
    });
    expect(issues, name).toEqual([]);
  }
});
