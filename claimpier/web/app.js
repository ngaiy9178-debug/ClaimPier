import { lang, switchLanguage, t, translate } from './i18n.js';
import { icon } from './icons.js';
import {
  $,
  $$,
  audit,
  chars,
  checkLimits,
  confirmAction,
  esc,
  notify,
  openDialog,
  parseCase,
  readText,
  saveFile,
} from './utils.js';
import { fixReference, locate, markdown, renderReport } from './report.js';
import { batchBusy, renderBatch, renderGuide } from './batch.js';

const state = {
  sources: [],
  phase: 'empty',
  report: null,
  filter: 'all',
  open: new Set(),
  dirty: false,
  failure: '',
  undo: null,
  page: 'workbench',
  elapsed: 0,
  sampleId: null,
};
const answer = $('#answer');
const input = () => ({ answer: answer.value, sources: state.sources });
const busy = () => state.phase === 'working';
let samples = {},
  health;

function closeMenus() {
  $$('.menu').forEach((menu) => (menu.hidden = true));
  $$('[data-menu]').forEach((el) => el.setAttribute('aria-expanded', 'false'));
}

function switchPage(page) {
  closeMenus();
  state.page = page;
  $$('.page').forEach((el) => (el.hidden = el.id !== page));
  $$('[data-page]').forEach((el) => {
    if (el.dataset.page === page) el.setAttribute('aria-current', 'page');
    else el.removeAttribute('aria-current');
  });
  window.scrollTo(0, 0);
}

function controls() {
  const locked = busy() || batchBusy();
  $('#run').disabled = locked || !answer.value.trim() || !state.sources.length;
  $('#run span').textContent = t(busy() ? 'working' : 'run');
  $('#run .icon').outerHTML = icon(busy() ? 'spinner' : 'scan', 20);
  $('#length').textContent = `${chars(answer.value).toLocaleString('en')} ${t('chars')}`;
  $('#new').disabled = $('#import').disabled = $('[data-menu="sample-menu"]').disabled = locked;
  $('[data-menu="add-menu"]').disabled = busy();
  $('#language').disabled = locked;
  answer.readOnly = busy();
  $$('.source-item, [data-apply], #undo').forEach((btn) => (btn.disabled = locked));
}

function renderSources() {
  $('#source-count').textContent = state.sources.length;
  $('#source-list').innerHTML = state.sources.length
    ? state.sources
        .map(
          (source, index) => `
    <button class="source-item" data-source="${index}" title="${t('edit')}">
      <span class="source-tag">[${esc(source.id)}]</span>
      <span class="source-meta"><strong>${esc(source.title)}</strong>
        <span>${esc(source.text.slice(0, 130))}</span></span>
      ${icon('edit', 16)}
    </button>`,
        )
        .join('')
    : `<p class="no-sources">${t('emptySources')}</p>`;
}

function render() {
  renderSources();
  renderReport(state);
  $('#undo')?.remove();
  if (state.undo !== null) {
    $('#length').insertAdjacentHTML(
      'beforebegin',
      `<button class="text-btn" id="undo">${icon('undo', 16)}${t('undo')}</button>`,
    );
    $('#undo').onclick = () => {
      answer.value = state.undo;
      invalidate();
      run();
    };
  }
  controls();
}

function invalidate() {
  state.dirty = true;
  state.undo = null;
  state.failure = '';
  state.phase = state.report || state.phase === 'stale' ? 'stale' : 'empty';
  state.report = null;
  state.open.clear();
  render();
}

function showReport(result) {
  state.report = result.report;
  state.elapsed = result.elapsed;
  state.phase = 'ready';
  state.failure = '';
  state.filter = 'all';
  const first =
    state.report.claims.find((c) => ['contradicted', 'disputed'].includes(c.verdict)) ||
    state.report.claims.find((c) => c.attribution !== 'verified') ||
    state.report.claims[0];
  state.open = new Set([first.id]);
  render();
}

async function run({ initial = false } = {}) {
  if (busy() || batchBusy() || !answer.value.trim() || !state.sources.length) return;
  state.phase = 'working';
  state.report = null;
  state.failure = '';
  render();
  $('#announce').textContent = t('working');
  try {
    checkLimits(answer.value, state.sources);
    showReport(await audit(input()));
    $('#announce').textContent = t('completed');
  } catch (error) {
    state.phase = 'empty';
    state.failure = error.message;
    render();
    $('#announce').textContent = t('checkFailed');
  }
  if (!initial && state.page === 'workbench' && window.matchMedia('(max-width: 900px)').matches) {
    $('#report-title').focus({ preventScroll: true });
    $('#report').scrollIntoView({ block: 'start' });
  }
}

async function loadCase(data, { initial = false, sampleId = null, result = null } = {}) {
  if (busy() || batchBusy()) return;
  if (
    state.dirty &&
    (answer.value.trim() || state.sources.length) &&
    !(await confirmAction(t('replace'), t('replaceHint')))
  )
    return;
  if (state.page !== 'workbench') switchPage('workbench');
  answer.value = data.answer;
  state.sources = data.sources.map((s) => ({ ...s }));
  state.sampleId = sampleId;
  state.dirty = sampleId === null;
  state.undo = null;
  state.report = null;
  state.phase = 'empty';
  state.failure = '';
  render();
  // A textarea normalizes CRLF to LF. Recompute spans if the editable copy changed.
  if (result && answer.value === data.answer) showReport(result);
  else if (data.answer) await run({ initial });
  else answer.focus();
}

function nextId(sources) {
  const used = new Set(sources.map((s) => s.id));
  let i = 1;
  while (used.has(String(i))) i++;
  return String(i);
}

function sourceEditor(index = -1) {
  const existing = state.sources[index];
  const item = existing || { id: nextId(state.sources), title: '', text: '' };
  const dialog = openDialog(
    existing ? t('edit') : t('add'),
    `
    <form id="source-form" autocomplete="off">
      <div class="form-line">
        <label>${t('sourceId')}<input id="source-id" required maxlength="40" value="${esc(item.id)}"></label>
        <label>${t('sourceName')}<input id="source-title" required maxlength="160" value="${esc(item.title)}" placeholder="${t('sourceExample')}"></label>
      </div>
      <label>${t('sourceText')}<textarea spellcheck="false" id="source-text" required placeholder="${t('sourcePlaceholder')}"></textarea></label>
      <div role="alert" class="form-error" id="form-error"></div>
    </form>`,
    `
      ${existing ? `<button class="btn danger" id="remove">${icon('trash', 16)}${t('remove')}</button>` : ''}
      <button class="btn" data-close>${t('cancel')}</button>
      <button type="submit" class="btn primary" form="source-form">${t('save')}</button>`,
  );
  $('#source-text').value = item.text;
  $(existing ? '#source-text' : '#source-title').focus();
  $('#source-form').onsubmit = (event) => {
    event.preventDefault();
    const id = $('#source-id').value.trim();
    const title = $('#source-title').value.trim();
    const text = $('#source-text').value;
    const error = $('#form-error');
    if (!/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,39}$/.test(id)) return (error.textContent = t('idHint'));
    if (state.sources.some((s, i) => i !== index && s.id === id))
      return (error.textContent = t('duplicate'));
    if (!title || !text.trim()) return (error.textContent = t('needContent'));
    const updated = state.sources.slice();
    updated[existing ? index : updated.length] = { id, title, text };
    try {
      checkLimits('', updated);
    } catch (e) {
      return (error.textContent = e.message);
    }
    state.sources = updated;
    dialog.close();
    invalidate();
  };
  if (existing)
    $('#remove').onclick = async () => {
      dialog.close();
      if (await confirmAction(t('remove'), t('removeAsk'))) {
        state.sources.splice(index, 1);
        invalidate();
      }
    };
}

function renderLanguage() {
  translate();
  $('#engine span').textContent = (health.model === 'rules' ? t('rules') : health.model) + ' · CPU';
  $('#engine').classList.toggle('baseline', health.model === 'rules');
  $('#version').textContent = 'ClaimPier v' + health.version;
  $('#sample-menu').innerHTML =
    `<span>${t('sampleNote')}</span>` +
    ['sampleDB', 'sampleHours'].map((key, i) => `<button data-sample="${i}">${t(key)}</button>`).join('');
  renderBatch(samples[lang], (result) => loadCase(result.data, { result }), busy, controls);
  renderGuide();
  render();
}

function events() {
  document.addEventListener('click', (e) => {
    const toggle = e.target.closest('[data-menu]');
    const menu = toggle ? document.getElementById(toggle.dataset.menu) : null;
    const shouldOpen = menu?.hidden;
    closeMenus();
    if (shouldOpen) {
      menu.hidden = false;
      toggle.setAttribute('aria-expanded', 'true');
    }
  });
  document.addEventListener('keydown', (event) => {
    if ($('#dialog').open) return;
    if (event.key === 'Escape') {
      $('[data-menu][aria-expanded="true"]')?.focus();
      closeMenus();
    }
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter' && state.page === 'workbench') {
      event.preventDefault();
      run();
    }
  });
  $$('[data-page]').forEach((el) => (el.onclick = () => switchPage(el.dataset.page)));
  $('#languages').onclick = (event) => {
    const selected = event.target.closest('[data-locale]')?.dataset.locale;
    if (!selected || selected === lang || busy() || batchBusy()) return;
    switchLanguage(selected);
    renderLanguage();
    if (!state.dirty && state.sampleId !== null && state.page === 'workbench') {
      loadCase(samples[lang][state.sampleId], { initial: true, sampleId: state.sampleId });
    }
  };
  $('#sample-menu').onclick = (event) => {
    const button = event.target.closest('[data-sample]');
    if (button)
      loadCase(samples[lang][button.dataset.sample], { sampleId: Number(button.dataset.sample) });
  };
  $('#run').onclick = () => run();
  $('#new').onclick = () => loadCase({ answer: '', sources: [] });
  answer.oninput = invalidate;
  $('#add').onclick = () => sourceEditor();
  $('#source-list').onclick = (event) => {
    const button = event.target.closest('[data-source]');
    if (button) sourceEditor(Number(button.dataset.source));
  };
  $('#import').onclick = () => $('#input-file').click();
  $('#input-file').onchange = async (event) => {
    const [file] = event.target.files;
    event.target.value = '';
    if (!file) return;
    try {
      await loadCase(parseCase(await readText(file)));
    } catch (e) {
      notify(e.message);
    }
  };
  $('#add-files').onclick = () => $('#doc-files').click();
  $('#doc-files').onchange = async (event) => {
    const incoming = [...event.target.files];
    event.target.value = '';
    if (!incoming.length) return;
    const sources = state.sources.slice();
    try {
      if (sources.length + incoming.length > 40) throw new Error(t('limits'));
      for (const file of incoming) {
        const text = await readText(file, 600000);
        if (!/\.(md|txt)$/i.test(file.name) || !text.trim()) throw new Error(t('noDocs'));
        sources.push({ id: nextId(sources), title: Array.from(file.name).slice(0, 160).join(''), text });
        checkLimits('', sources);
      }
      state.sources = sources;
      invalidate();
    } catch (error) {
      notify(error.message);
    }
  };
  $('#result').onclick = (event) => {
    const button = event.target.closest('button');
    if (!button || !state.report) return;
    const { filter, claim, locate: ref, apply } = button.dataset;
    if (filter) {
      state.filter = filter;
      renderReport(state);
      $('#result [data-filter="' + filter + '"]').focus({ preventScroll: true });
    } else if (claim) {
      const id = Number(claim);
      if (state.open.has(id)) state.open.delete(id);
      else state.open.add(id);
      renderReport(state);
      $('[data-claim="' + id + '"]').focus({ preventScroll: true });
    } else if (ref) {
      locate(state, ref);
    } else if (apply && !batchBusy()) {
      const row = state.report.claims[Number(apply) - 1];
      state.undo = answer.value;
      answer.value = fixReference(answer.value, row);
      state.dirty = true;
      run();
    }
  };
  $('#save-report').onclick = () =>
    saveFile('claimpier-report.json', JSON.stringify(state.report, null, 2));
  $('#save-markdown').onclick = () =>
    saveFile('claimpier-report.md', markdown(state.report), 'text/markdown');
  $('#save-case').onclick = () => saveFile('claimpier-input.json', JSON.stringify(input(), null, 2));
}

async function start() {
  $$('[data-icon]').forEach((el) => (el.outerHTML = icon(el.dataset.icon)));
  translate();
  switchPage('workbench');
  try {
    [health, samples] = await Promise.all(
      ['/api/health', '/samples.json'].map(async (url) => {
        const response = await fetch(url);
        if (!response.ok) throw new Error('unavailable');
        return response.json();
      }),
    );
    events();
    renderLanguage();
    await loadCase(samples[lang][0], { sampleId: 0, initial: true });
  } catch (error) {
    console.error(error);
    state.failure = t('serverError');
    renderReport(state);
  }
}
start();
