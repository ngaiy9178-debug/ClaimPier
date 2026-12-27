import { $, audit, esc, notify, parseCase, readText, saveFile } from './utils.js';
import { t } from './i18n.js';
import { icon } from './icons.js';

const batch = { rows: [], busy: false, cancel: false, input: '' };

export const batchBusy = () => batch.busy;

function nonempty() {
  return batch.input
    .split(/\r?\n/)
    .map((text, index) => ({ text, line: index + 1 }))
    .filter((item) => item.text.trim());
}

function refresh() {
  const lines = nonempty().length;
  $('#batch-count').textContent = `${lines} ${t('inputCount')}`;
  $('#batch-input').disabled = $('#batch-load').disabled = $('#batch-sample').disabled = batch.busy;
  $('#batch-export').disabled = !batch.rows.length || batch.busy;
  $('#batch-run').disabled = batch.busy && batch.cancel;
  $('#batch-run').innerHTML = batch.busy
    ? `${icon('spinner')} ${t('batchStop')} (${batch.rows.length}/${lines})`
    : `${icon('play')} ${t('batchRun')}`;
  if (!batch.rows.length) {
    $('#batch-results').innerHTML =
      `<div class="empty"><div>${icon('layers', 34)}</div><p>${t(batch.busy ? 'workingHint' : 'batchEmpty')}</p></div>`;
    return;
  }
  const total = (key) => batch.rows.reduce((sum, row) => sum + (row.report?.summary[key] || 0), 0);
  const labels = {
    cases: batch.rows.length,
    countClaims: total('total'),
    review: total('needs_review'),
    errors: batch.rows.filter((item) => item.error).length,
  };
  $('#batch-results').innerHTML = `<div class="batch-stats">${Object.entries(labels)
    .map(([k, v]) => `<div><strong>${v}</strong>${t(k)}</div>`)
    .join('')}</div>
    ${batch.rows
      .map((row, i) => {
        const s = row.report?.summary;
        return `<button class="batch-row" data-case="${i}" ${row.error || batch.busy ? 'disabled' : ''}>
        <span class="sequence">${row.line}</span>
        <span class="batch-text">${esc(row.error || row.data.answer)}</span>
        ${s ? `<span>${t('review')} ${s.needs_review}/${s.total}</span>${icon('right', 16)}` : icon('error')}
      </button>`;
      })
      .join('')}`;
}

async function runBatch(blocked, onBusy) {
  if (batch.busy) {
    batch.cancel = true;
    refresh();
    return;
  }
  if (blocked()) return notify(t('working'));
  const lines = nonempty();
  if (!lines.length) return notify(t('emptyBatch'));
  if (lines.length > 50) return notify(t('batchLimit'));
  batch.rows = [];
  batch.cancel = false;
  batch.busy = true;
  onBusy();
  refresh();
  try {
    for (const { text, line } of lines) {
      if (batch.cancel) break;
      try {
        const data = parseCase(text);
        batch.rows.push({ line, data, ...(await audit(data)) });
      } catch (error) {
        batch.rows.push({ line, error: error.message });
      }
      refresh();
    }
  } finally {
    batch.busy = false;
    refresh();
    onBusy();
  }
}

export function renderBatch(samples, openCase, blocked, onBusy) {
  $('#batch').innerHTML = `<div class="page-title">
    <div><h1>${t('batchTitle')}</h1><p>${t('batchIntro')}</p></div>
    <div class="actions">
      <button id="batch-sample" class="btn">${icon('book')}${t('samples')}</button>
      <button id="batch-load" class="btn">${icon('upload')}${t('batchFile')}</button>
      <input type="file" accept=".jsonl,.ndjson" id="batch-file" hidden>
    </div>
  </div>
  <div class="workspace">
    <section class="panel input-panel">
      <div class="input-head"><h2>${icon('layers')}<label for="batch-input">${t('batchStart')}</label></h2>
        <span class="counter" id="batch-count"></span>
      </div>
      <textarea id="batch-input" spellcheck="false" placeholder="${t('batchPlaceholder')}"></textarea>
      <div class="input-note">${icon('info')} <span>${t('batchLimit')}</span></div>
      <button class="btn primary" id="batch-run"></button>
    </section>
    <section class="panel report">
      <div class="result-head"><h2>${icon('report')} ${t('batchHead')}</h2>
        <button id="batch-export" class="btn small">${icon('download')} JSONL</button>
      </div>
      <div id="batch-results"></div>
    </section>
  </div>`;
  const field = $('#batch-input');
  field.value = batch.input;
  field.oninput = () => {
    batch.input = field.value;
    batch.rows = [];
    refresh();
  };
  $('#batch-sample').onclick = () => {
    field.value = samples.map((s) => JSON.stringify(s)).join('\n');
    field.oninput();
  };
  $('#batch-run').onclick = () => runBatch(blocked, onBusy);
  $('#batch-load').onclick = () => $('#batch-file').click();
  $('#batch-file').onchange = async (event) => {
    const file = event.target.files[0];
    event.target.value = '';
    if (!file) return;
    try {
      field.value = await readText(file, 10000000);
      field.oninput();
    } catch (error) {
      notify(error.message);
    }
  };
  $('#batch-export').onclick = () => {
    const output = batch.rows
      .map(({ line, report, error }) => JSON.stringify(error ? { line, error } : { line, ...report }))
      .join('\n');
    saveFile('claimpier-batch.jsonl', output + '\n', 'application/x-ndjson');
  };
  $('#batch-results').onclick = (event) => {
    const button = event.target.closest('[data-case]');
    if (button && !button.disabled) openCase(batch.rows[Number(button.dataset.case)]);
  };
  refresh();
}

export function renderGuide() {
  const format = JSON.stringify(
    {
      answer: 'Maps can be exported [1].',
      sources: [{ id: '1', title: 'Manual', text: 'Maps can be exported.' }],
    },
    null,
    2,
  );
  const snippets = [
    ['format', 'formatHint', format, 'file'],
    [
      'Python',
      'pythonNote',
      'import json\nfrom pathlib import Path\nfrom claimpier import Auditor\n\n' +
        'case = json.loads(Path("case.json").read_text(encoding="utf-8"))\n' +
        'auditor = Auditor()\nreport = auditor.audit(case)\nprint(report["summary"])',
      'code',
    ],
    [
      'cli',
      'cliNote',
      'claimpier fetch\nclaimpier audit case.json --strict\nclaimpier batch cases.jsonl > reports.jsonl',
      'terminal',
    ],
    [
      'http',
      'httpNote',
      `curl -H "Content-Type: application/json" --data-binary @case.json ${location.origin}/api/audit`,
      'globe',
    ],
  ];
  $('#guide').innerHTML =
    `<div class="page-title"><div><h1>${t('guideTitle')}</h1><p>${t('guideIntro')}</p></div></div>
    <div class="guide-grid">${snippets
      .map(
        ([title, note, code, name], index) =>
          `<section class="panel guide-card">
      <div class="input-head"><h2>${icon(name)}${t(title)}</h2>
        <button class="text-btn" data-copy="${index}">${icon('copy', 16)}${t('copy')}</button>
      </div><p>${t(note)}</p><pre><code>${esc(code)}</code></pre>
    </section>`,
      )
      .join('')}</div>`;
  $('#guide').onclick = async (event) => {
    const btn = event.target.closest('[data-copy]');
    if (!btn) return;
    try {
      await navigator.clipboard.writeText(snippets[Number(btn.dataset.copy)][2]);
      notify(t('copied'));
    } catch {
      notify(t('copyFailed'));
    }
  };
}
