import { defineConfig } from '@playwright/test';

const baseURL = process.env.CLAIMPIER_TEST_URL;
if (!/^http:\/\/127\.0\.0\.1:\d+\/$/.test(baseURL)) throw new Error('Start tests with npm test');

export default defineConfig({
  testDir: './tests/browser',
  timeout: 60000,
  expect: { timeout: 15000 },
  workers: 1,
  forbidOnly: true,
  reporter: 'list',
  use: { baseURL, viewport: { width: 1366, height: 900 }, screenshot: 'only-on-failure' },
});
