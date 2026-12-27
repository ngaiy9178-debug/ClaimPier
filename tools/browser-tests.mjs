import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createRequire } from 'node:module';
import { withServer } from './local-server.mjs';

const require = createRequire(import.meta.url);
const model = process.env.CLAIMPIER_TEST_MODEL || 'rules';
await withServer(model, async (url) => {
  const child = spawn(
    process.execPath,
    [require.resolve('@playwright/test/cli'), 'test', ...process.argv.slice(2)],
    { stdio: 'inherit', windowsHide: true, env: { ...process.env, CLAIMPIER_TEST_URL: url } },
  );
  const [status] = await once(child, 'exit');
  process.exitCode = status ?? 1;
});
