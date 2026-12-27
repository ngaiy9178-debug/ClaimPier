import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createInterface } from 'node:readline';

// Own the actual Python process, including on Windows. Never attach to someone
// else's server or share a fixed test port with another checkout.
export async function withServer(model, callback) {
  const child = spawn(
    process.env.CLAIMPIER_PYTHON || 'python',
    ['-m', 'claimpier', 'serve', '--port', '0', '--model', model],
    { windowsHide: true, stdio: ['ignore', 'pipe', 'inherit'] },
  );
  const lines = createInterface({ input: child.stdout });
  const end = () => {
    if (child.exitCode === null) child.kill();
  };
  process.once('exit', end);
  const timeout = setTimeout(end, 90000);
  try {
    const url = await new Promise((resolve, reject) => {
      child.once('error', reject);
      child.once('exit', (code) => reject(new Error('Local service failed to start: ' + code)));
      lines.on('line', (line) => {
        const address = line.match(/http:\/\/127\.0\.0\.1:\d+\//);
        if (address) resolve(address[0]);
      });
    });
    clearTimeout(timeout);
    return await callback(url);
  } finally {
    clearTimeout(timeout);
    process.off('exit', end);
    lines.close();
    if (child.pid && child.exitCode === null && child.signalCode === null) {
      const exited = once(child, 'exit');
      end();
      await exited;
    }
  }
}
