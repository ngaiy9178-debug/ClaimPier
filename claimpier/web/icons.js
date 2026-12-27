// Hand-drawn line icons sharing a 24-unit grid. Only literal paths belong here.
const paths = {
  panels: 'M4 3h16a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1ZM3 9h18M10 9v12',
  layers: 'm12 3 10 5-10 5L2 8Zm-10 9 10 5 10-5M2 16l10 5 10-5',
  code: 'm7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16',
  globe:
    'M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM2 12h20M12 2C6.8 7.1 6.8 16.9 12 22c5.2-5.1 5.2-14.9 0-20Z',
  book: 'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1Zm0 0v14',
  down: 'm6 9 6 6 6-6',
  right: 'm9 6 6 6-6 6',
  plus: 'M12 5v14M5 12h14',
  upload: 'M3 15v4a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-4M12 3v12M6 9l6-6 6 6',
  download: 'M3 15v4a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-4M12 3v12M6 9l6 6 6-6',
  message: 'M21 6a3 3 0 0 0-3-3H6a3 3 0 0 0-3 3v15l5-4h10a3 3 0 0 0 3-3ZM7 8h10M7 12h6',
  info: 'M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM12 11v5M12 7.5v.1',
  folder: 'M3 5a1 1 0 0 1 1-1h5l3 3h8a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1ZM3 10h18',
  edit: 'M14 5l5 5M5 14 16 3q1.5-1.5 3 0l2 2q1.5 1.5 0 3L10 19l-7 2Z',
  file: 'M5 2h9l5 5v15H5ZM14 2v6h5M9 12h6m-6 4h5',
  report: 'M5 3h14a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1ZM8 16v-4m4 4V7m4 9v-6',
  scan: 'M3 9V6a3 3 0 0 1 3-3h3m6 0h3a3 3 0 0 1 3 3v3M3 15v3a3 3 0 0 0 3 3h3m6 0h3a3 3 0 0 0 3-3v-3M7.5 12l3 3 6-6',
  lock: 'M5 10h14v11H5ZM8 10V7a4 4 0 0 1 8 0v3m-4 5v2',
  save: 'M4 3h12l5 5v13H3V3Zm3 17v-7h10v7M8 3v5h7V3',
  braces:
    'M8 3H7a2 2 0 0 0-2 2v4q0 3-3 3 3 0 3 3v4a2 2 0 0 0 2 2h1M16 3h1a2 2 0 0 1 2 2v4q0 3 3 3-3 0-3 3v4a2 2 0 0 1-2 2h-1',
  check: 'm5 12 4 4 10-10',
  supported: 'M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM7.5 12l3 3 6-6',
  contradicted: 'M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM9 9l6 6M15 9l-6 6',
  insufficient: 'M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM9 9a3 3 0 1 1 4.5 2.6q-1.5.9-1.5 2.3M12 17h.1',
  disputed: 'M7 3v16m-4-4 4 4 4-4M17 21V5m-4 4 4-4 4 4',
  citation: 'm10 13.5 4-4m-6 1-3 3a4 4 0 1 0 5.5 5.5l3-3m-3-8 3-3A4 4 0 1 1 19 10.5l-3 3',
  error: 'm12 3 10 17H2Zm0 6v4m0 3v.1',
  close: 'M6 6l12 12M18 6 6 18',
  trash: 'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15m-8 4v7m4-7v7',
  arrow: 'M4 12h16m-6-6 6 6-6 6',
  locate: 'M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6M9 12h6',
  copy: 'M9 8h12v13H9ZM5 16H3V3h12v2',
  time: 'M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0ZM12 6v6l4 2',
  spinner: 'M22 12A10 10 0 1 1 12 2',
  undo: 'M4 10h11a6 6 0 0 1 0 12h-3M9 5l-5 5 5 5',
  play: 'M6 4v16l14-8Z',
  terminal: 'M3 5h18v14H3Zm4 4 3 3-3 3m6 0h4',
};

export function icon(name, size = 18) {
  return `<svg class="icon i-${name}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name]}"/></svg>`;
}
