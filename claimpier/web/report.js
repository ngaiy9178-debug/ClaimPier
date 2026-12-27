import { t } from './i18n.js';
import { icon } from './icons.js';
import { $, esc, openDialog } from './utils.js';

const differences = ['misattributed', 'unknown', 'uncited', 'partial'];
const verdicts = ['supported', 'contradicted', 'insufficient', 'disputed'];
const percentage = (part) => `${Math.round(part * 100)}%`;
const cited = (refs) => refs.map((id) => `<span class="ref">[${esc(id)}]</span>`).join('');
const issue = (row) => differences.includes(row.attribution);

export function badge(name) {
  const status = verdicts.includes(name) ? name : 'citation';
  return `<span class="badge ${status}">${icon(status, 15)}${t(name)}</span>`;
}

function overview(summary) {
  // Draw segments with SVG attributes to keep the workbench free of inline styles.
  let offset = 0;
  const segments = verdicts
    .map((key) => {
      const size = (100 * summary[key]) / summary.total;
      if (!size) return '';
      const arc = `<circle class="${key}" cx="44" cy="44" r="36" pathLength="100"
      stroke="currentColor" stroke-dasharray="${size === 100 ? 100 : Math.max(0.4, size - 1.35)} 100"
      stroke-dashoffset="${-offset}"/>`;
      offset += size;
      return arc;
    })
    .join('');
  const groups = verdicts.filter((key) => key !== 'disputed' || summary[key] > 0);
  return `<div class="overview">
    <div class="ring" title="${t('coverageHint')}">
      <svg width="88" height="88" viewBox="0 0 88 88" stroke-width="7.8" fill="none" aria-hidden="true">${segments}</svg>
      <div><b>${percentage(summary.supported / summary.total)}</b><small>${t('coverage')}</small></div>
    </div>
    <div class="metrics">
      ${groups
        .map(
          (key) => `<button class="metric" data-filter="${key}">
          <strong>${summary[key]}</strong>
          <span><span class="dot ${key}"></span>${t(key)}</span>
        </button>`,
        )
        .join('')}
    </div>
  </div>`;
}

function scoreDetails(item) {
  const { scores } = item;
  const bars = scores
    ? ['entailment', 'neutral', 'contradiction']
        .map(
          (key) => `
    <div class="score-line ${key}"><span>${t(key)}</span>
    <progress max="1" value="${scores[key]}" aria-label="${t(key)}"></progress>
    <span>${(scores[key] * 100).toFixed(1)}%</span></div>`,
        )
        .join('')
    : '';
  return `<details class="scores"><summary>${t('scores')} ${icon('down', 14)}</summary>
    <div class="score-box">
      ${bars}
      <div>BM25 ${t('retrieval')} ${item.bm25.toFixed(2)} · ${t('offset')} ${item.span.join('–')}</div>
      <div>${t(scores ? 'scoreNote' : 'noScore')}</div>
    </div></details>`;
}

function markNumber(text) {
  const match = /[+−-]?\d+(?:,\d{3})*(?:\.\d+)?%?/u.exec(text);
  if (!match) return esc(text);
  const end = match.index + match[0].length;
  return esc(text.slice(0, match.index)) + `<mark>${esc(match[0])}</mark>` + esc(text.slice(end));
}

function passage(item, index, row) {
  const numeric = item.reason === 'numeric_change';
  const displayQuote = numeric ? markNumber(item.quote) : esc(item.quote);
  const citedNote = item.cited && issue(row) ? `<small class="original-ref">${t('checked')}</small>` : '';
  return `<div class="passage ${item.relation}">
    <div class="passage-top">
      <span class="passage-title">${icon('file', 15)}[${esc(item.source_id)}] ${esc(item.title)} ${citedNote}</span>
      <button class="text-btn" data-locate="${row.id}:${index}">${icon('locate', 15)}${t('original')}</button>
    </div>
    <blockquote>${displayQuote}</blockquote>
    <div class="passage-meta">
      <span class="reason">${icon(item.relation, 15)} ${t(item.reason)}${numeric ? ` · ${t('stateInput')} ${esc(item.new_numbers[0])}` : ''}</span>
      ${scoreDetails(item)}
    </div>
  </div>`;
}

function claimDetails(row) {
  const candidates = row.evidence;
  const main = [0];
  if (row.verdict === 'disputed') {
    const other = candidates.findIndex(
      (item) => item.relation !== candidates[0].relation && item.relation !== 'insufficient',
    );
    if (other >= 0) main.push(other);
  }
  if (['misattributed', 'partial'].includes(row.attribution)) {
    const citedPassage = candidates.findIndex((item) => row.unsupported_refs.includes(item.source_id));
    if (citedPassage > 0) main.push(citedPassage);
  }
  const rest = candidates.map((_, i) => i).filter((i) => !main.includes(i));
  let info = '';
  if (row.attribution === 'unknown') info = `${t('unknown')} ${cited(row.unknown_refs)}`;
  if (row.attribution === 'partial') info = `${t('partialHint')} ${cited(row.unsupported_refs)}`;
  if (row.verdict === 'disputed') info += ' ' + t('disputedHint');
  if (row.verdict === 'insufficient') info += ' ' + t('uncovered');
  return `<div class="claim-body" id="detail-${row.id}">
    ${info ? `<div class="advice">${info}</div>` : ''}
    ${
      row.suggestion
        ? `<div class="suggestion"><span>${icon('citation', 16)} ${t('suggestion')} ${cited([row.suggestion])}</span>
        <button class="text-btn" data-apply="${row.id}">${t('apply')} ${icon('arrow', 15)}</button></div>`
        : ''
    }
    ${candidates.length ? main.map((i) => passage(candidates[i], i, row)).join('') : t('noEvidence')}
    ${
      rest.length
        ? `<details class="others"><summary>${t('evidenceMore')} (${rest.length}) ${icon('down', 14)}</summary>
      ${rest.map((i) => passage(candidates[i], i, row)).join('')}</details>`
        : ''
    }
  </div>`;
}

function claimRow(row, open) {
  const mark = issue(row) ? badge(row.attribution) : '';
  const verdict = row.verdict === 'supported' && issue(row) ? '' : badge(row.verdict);
  const numeric = open && row.evidence.some((item) => item.reason === 'numeric_change');
  return `<article class="claim ${open ? 'open' : ''}">
    <button class="claim-toggle" data-claim="${row.id}" aria-expanded="${open}">
      <span class="sequence">${String(row.id).padStart(2, '0')}</span>
      <span class="claim-text">${numeric ? markNumber(row.text) : esc(row.text)} ${cited(row.citations)}</span>
      <span class="badges">${verdict}${mark}</span>
      ${icon('down', 17)}
    </button>
    ${open ? claimDetails(row) : ''}
  </article>`;
}

export function renderReport(state) {
  const { report, filter, open, phase, failure, elapsed } = state;
  const target = $('#result');
  $('#report').setAttribute('aria-busy', phase === 'working');
  $('#elapsed').innerHTML = report ? `${icon('time', 14)} ${elapsed.toFixed(2)} s` : '';
  $('#save-report').disabled = $('#save-markdown').disabled = !report;
  $('#export').disabled = !report && (!state.sources.length || !$('#answer').value.trim());
  if (!report) {
    const name = failure ? 'error' : phase === 'working' ? 'spinner' : 'scan';
    target.innerHTML = `<div class="empty"><div>${icon(name, 34)}</div>
      <h3>${t(failure ? 'checkFailed' : phase)}</h3>
      <p>${failure ? esc(failure) : t(phase + 'Hint')}</p></div>`;
    return;
  }
  const { summary, claims } = report;
  const filtered = claims.filter(
    (row) =>
      filter === 'all' ||
      row.verdict === filter ||
      (filter === 'review' && row.attribution !== 'verified') ||
      (filter === 'citations' && issue(row)),
  );
  const filters = {
    all: summary.total,
    review: summary.needs_review,
    citations: summary.citation_issues,
  };
  if (verdicts.includes(filter)) filters[filter] = summary[filter];
  target.innerHTML = `${overview(summary)}
    <div class="filters" role="group" aria-label="${t('filters')}">
      ${Object.entries(filters)
        .map(
          ([name, count]) =>
            `<button data-filter="${name}" aria-pressed="${filter === name}">${t(name)} <span>${count}</span></button>`,
        )
        .join('')}
    </div>
    ${report.engine.name === 'rules' ? `<div class="notice">${t('notModel')}</div>` : ''}
    <div class="claims">${
      filtered.length
        ? filtered.map((row) => claimRow(row, open.has(row.id))).join('')
        : `<p class="no-claims">${t('filterEmpty')} <button class="text-btn" data-filter="all">${t('clearFilters')}</button></p>`
    }
    </div>`;
}

export function locate(state, ref) {
  const [cid, index] = ref.split(':').map(Number);
  const item = state.report.claims[cid - 1].evidence[index];
  const source = state.sources.find((s) => s.id === item.source_id);
  // Python offsets count Unicode code points. JS String.slice counts UTF-16 units.
  const text = Array.from(source.text);
  const [start, end] = item.span;
  const excerpt =
    esc(text.slice(0, start).join('')) +
    `<mark>${esc(text.slice(start, end).join(''))}</mark>` +
    esc(text.slice(end).join(''));
  openDialog(
    `[${source.id}] ${source.title}`,
    `<p class="fine">${t('offset')} ${start}–${end}</p><div class="original">${excerpt}</div>`,
  );
  $('.original mark').scrollIntoView({ block: 'center' });
}

export function fixReference(answer, row) {
  if (!row.suggestion) return answer;
  const text = Array.from(answer);
  const token = `[${row.suggestion}]`;
  if (row.markers.length) {
    const [start, end] = row.markers[0];
    text.splice(start, end - start, token);
  } else {
    let at = row.span[1];
    while (at > row.span[0] && /[。！？;；.!?"”’]/u.test(text[at - 1])) at--;
    text.splice(at, 0, ' ' + token);
  }
  return text.join('');
}

export function markdown(report) {
  const plain = (txt) =>
    esc(txt)
      .replace(/\s+/g, ' ')
      .replace(/([\\\x60*_{}\[\]()#+.!|~>-])/g, '\\$1');
  const lines = [
    '# ClaimPier · ' + t('report'),
    '',
    t('disclaimer'),
    '',
    report.engine.name +
      ' · ' +
      t('all') +
      ' ' +
      report.summary.total +
      ' · ' +
      t('review') +
      ' ' +
      report.summary.needs_review,
  ];
  for (const row of report.claims) {
    lines.push(
      '',
      `## ${row.id}. ${t(row.verdict)} · ${t(row.attribution)}`,
      '',
      plain(row.text),
      '',
      t('refs') + ' · ' + (plain(row.citations.join(', ')) || '—'),
    );
    if (row.suggestion) lines.push('', t('suggestion') + ' · ' + plain(row.suggestion));
    for (const [i, item] of row.evidence.entries()) {
      if (i && !item.cited && item.relation === 'insufficient') continue;
      lines.push(
        '',
        `- ${plain(item.source_id)} · ${plain(item.title)} · ${t(item.relation)} (${t(item.reason)})`,
        '',
        '  > ' + plain(item.quote),
      );
    }
  }
  return lines.join('\n') + '\n';
}
