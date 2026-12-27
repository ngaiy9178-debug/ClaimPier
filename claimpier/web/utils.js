import { t } from './i18n.js';
import { icon } from './icons.js';

export const $ = (selector) => document.querySelector(selector);
export const $$ = (selector) => [...document.querySelectorAll(selector)];
export const esc = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
      })[c],
  );
export const chars = (value) => Array.from(value).length;

let toastTimer;
export function notify(message) {
  const el = $('#toast');
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.hidden = true;
  }, 4000);
}

export function saveFile(name, text, type = 'application/json') {
  const url = URL.createObjectURL(new Blob([text], { type: type + ';charset=utf-8' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

export async function readText(file, maxBytes = 1500000) {
  if (file.size > maxBytes) throw new Error(t('sizeLimit'));
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer());
  } catch {
    throw new Error(t('badInput'));
  }
}

export function parseCase(raw) {
  const err = () => {
    throw new Error(t('badInput'));
  };
  let data;
  try {
    data = JSON.parse(raw);
  } catch {
    err();
  }
  if (
    !data ||
    typeof data.answer !== 'string' ||
    !data.answer.trim() ||
    !Array.isArray(data.sources) ||
    !data.sources.length
  )
    err();
  const ids = new Set();
  const sources = data.sources.map((source) => {
    if (
      !source ||
      typeof source.id !== 'string' ||
      !/^[a-z0-9][a-z0-9_.:-]{0,39}$/i.test(source.id) ||
      ids.has(source.id) ||
      typeof source.text !== 'string' ||
      !source.text.trim()
    )
      err();
    ids.add(source.id);
    const title = source.title === undefined ? source.id : source.title;
    if (typeof title !== 'string' || !title.trim() || chars(title) > 160) err();
    return { id: source.id, title, text: source.text };
  });
  checkLimits(data.answer, sources);
  return { answer: data.answer, sources };
}

export function checkLimits(answer, sources) {
  if (
    chars(answer) > 12000 ||
    sources.length > 40 ||
    sources.reduce((sum, s) => sum + chars(s.text), 0) > 150000
  ) {
    throw new Error(t('limits'));
  }
}

export async function audit(data) {
  let response;
  const start = performance.now();
  try {
    response = await fetch('/api/audit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  } catch {
    throw new Error(t('serverError'));
  }
  const report = await response.json();
  if (!response.ok) throw new Error(report.error || t('checkFailed'));
  return { report, elapsed: (performance.now() - start) / 1000 };
}

export function openDialog(title, body, footer = '') {
  const dialog = $('#dialog');
  dialog.innerHTML = `<div class="dialog-head"><h2 id="dialog-title">${esc(title)}</h2>
    <button class="icon-btn" data-close aria-label="${t('close')}">${icon('close', 21)}</button></div>
    <div class="dialog-content">${body}</div>
    ${footer ? `<div class="dialog-actions">${footer}</div>` : ''}`;
  dialog.querySelectorAll('[data-close]').forEach((btn) => (btn.onclick = () => dialog.close()));
  dialog.showModal();
  return dialog;
}

export function confirmAction(title, message) {
  return new Promise((resolve) => {
    const dialog = openDialog(
      title,
      `<p>${esc(message)}</p>`,
      `<button class="btn" data-close>${t('cancel')}</button>
       <button class="btn primary" id="confirm">${t('continue')}</button>`,
    );
    $('#confirm').onclick = () => dialog.close('yes');
    dialog.returnValue = '';
    // A prior editor can still have a queued close event on this shared dialog.
    function settle() {
      if (dialog.open) return;
      dialog.removeEventListener('close', settle);
      resolve(dialog.returnValue === 'yes');
    }
    dialog.addEventListener('close', settle);
  });
}
