const copy = {
  nav: ['主导航', 'Main navigation', '主選單'],
  workbench: ['核查台', 'Workbench', '查核工作台'],
  batch: ['批量评测', 'Batch', '批次評測'],
  guide: ['接入指南', 'Integration', '整合指南'],
  title: ['回答核查', 'Answer audit', '回答查核'],
  intro: [
    '逐句对照 AI 回答与参考资料，找出矛盾、缺失的证据和错引。',
    'Check each claim against your sources and trace misplaced citations.',
    '逐句比對 AI 回答與參考資料，找出矛盾、缺少佐證與引用錯誤。',
  ],
  samples: ['加载示例', 'Examples', '載入範例'],
  sampleDB: ['向量数据库 · 引用错位', 'Vector database · Wrong citation', '向量資料庫 · 引用錯誤'],
  sampleHours: ['开放时间 · 资料分歧', 'Opening hours · Conflicting sources', '開館時間 · 資料不一致'],
  sampleNote: ['以下均为虚构示例', 'Fictional examples', '以下皆為虛構範例'],
  import: ['导入 JSON', 'Import JSON', '匯入 JSON'],
  new: ['新建', 'New', '新增'],
  answer: ['AI 回答', 'AI answer', 'AI 回答'],
  typeAnswer: ['粘贴需要核查的回答…', 'Paste an AI-generated answer…', '貼上要查核的回答…'],
  citeHint: [
    '用 [1]、[2] 标注来源，也可核查没有引用的回答。',
    'Use [1] or [2] to cite a source. Uncited claims also work.',
    '用 [1]、[2] 標註來源。未標註引用的回答也能查核。',
  ],
  sources: ['参考资料', 'Sources', '參考資料'],
  add: ['添加资料', 'Add source', '新增資料'],
  paste: ['粘贴文本', 'Paste text', '貼上文字'],
  readDocs: ['导入 TXT / MD', 'Import TXT / MD', '匯入 TXT / MD'],
  run: ['开始核查', 'Run audit', '開始查核'],
  working: ['正在核查…', 'Checking…', '查核中…'],
  local: [
    '仅在本机处理，不保留输入记录',
    'Processed locally. No input history saved.',
    '只在本機處理，不保留輸入紀錄',
  ],
  report: ['核查报告', 'Audit report', '查核報告'],
  export: ['导出', 'Export', '匯出'],
  saveReport: ['报告 · JSON', 'Report · JSON', '報告 · JSON'],
  saveMd: ['报告 · Markdown', 'Report · Markdown', '報告 · Markdown'],
  saveInput: ['输入数据 · JSON', 'Input case · JSON', '輸入資料 · JSON'],
  disclaimer: [
    '判断仅依据所选资料。模型可能漏判，请复核关键原文。',
    'Checks use only the supplied sources. Review important passages yourself.',
    '判斷僅依據所選資料。模型可能漏判，請核對關鍵原文。',
  ],
  modelLoading: ['正在连接本地模型', 'Connecting to local model', '正在連接本機模型'],
  rules: ['规则模式', 'Rules only', '規則模式'],
  notModel: [
    '当前没有运行 AI，仅检查原文匹配和简单的数值变化。',
    'No AI is running. Only exact matches and simple number changes are checked.',
    '目前沒有執行 AI，僅比對文字和簡單的數值差異。',
  ],
  language: ['切换语言', 'Switch language', '切換語言'],
  chars: ['字', 'chars', '字'],
  cancel: ['取消', 'Cancel', '取消'],
  close: ['关闭', 'Close', '關閉'],
  confirm: ['确认', 'Confirm', '確認'],
  continue: ['继续', 'Continue', '繼續'],
  save: ['保存', 'Save', '儲存'],
  edit: ['编辑资料', 'Edit source', '編輯資料'],
  remove: ['删除', 'Delete', '刪除'],
  removeAsk: [
    '确定删除这份资料？回答里的引用会保留。',
    'Remove this source? Its references in your answer will remain.',
    '確定要刪除這份資料嗎？回答中的引用會保留。',
  ],
  replace: ['替换当前输入？', 'Replace current input?', '取代目前的輸入？'],
  replaceHint: [
    '当前回答和资料会被替换。如需保留，可先导出输入数据。',
    'This will replace the current answer and sources. Export the input first to keep a copy.',
    '這會取代目前的回答與資料。如需保留，請先匯出輸入資料。',
  ],
  sourceId: ['编号', 'ID', '編號'],
  sourceName: ['资料名称', 'Source title', '資料名稱'],
  sourceText: ['资料原文', 'Source text', '資料原文'],
  sourceExample: ['例如：产品说明', 'e.g. Product guide', '例如產品手冊'],
  sourcePlaceholder: [
    '粘贴可用作证据的原文…',
    'Paste the source text to use as evidence…',
    '貼上可作為佐證的原文…',
  ],
  idHint: [
    '编号须以字母或数字开头，最多 40 位，可包含 _ . : -',
    'Use up to 40 letters, numbers or _ . : - starting with a letter or number.',
    '編號須以英文字母或數字開頭，最多 40 個字元，可含 _ . : -',
  ],
  duplicate: ['编号重复，请更换。', 'Choose a unique source ID.', '編號重複，請改用其他編號。'],
  needContent: ['请填写名称和原文。', 'Provide a title and source text.', '請填寫名稱及原文。'],
  emptySources: [
    '添加参考资料后即可核查。',
    'Add source text to start checking.',
    '新增參考資料後即可查核。',
  ],
  noDocs: [
    '请加入非空的 UTF-8 TXT 或 Markdown 文件。',
    'Add non-empty UTF-8 TXT or Markdown files.',
    '請選擇有內容的 UTF-8 TXT 或 Markdown 檔案。',
  ],
  badInput: [
    '输入格式有误，请参照接入指南中的 JSON 示例。',
    'Invalid input. See the JSON example under Integration.',
    '輸入格式有誤，請參考整合指南的 JSON 範例。',
  ],
  limits: [
    '最多 40 份资料，原文共 150,000 字，回答最多 12,000 字。',
    'Limit: 40 sources, 150,000 source characters, 12,000 answer characters.',
    '最多 40 份資料，原文合計 150,000 字，回答最多 12,000 字。',
  ],
  sizeLimit: [
    '文件过大，请拆分后重试。',
    'File too large. Split the file and try again.',
    '檔案太大，請分割後再試。',
  ],
  serverError: [
    '本机服务没有响应。请确认 ClaimPier 仍在运行。',
    'No response from the local server. Check that ClaimPier is running.',
    '本機服務沒有回應，請確認 ClaimPier 還在執行。',
  ],
  completed: ['核查完成', 'Audit complete', '查核完成'],
  empty: ['等待核查', 'Ready for an audit', '等待查核'],
  emptyHint: [
    '填写回答和参考资料，开始逐句核查。',
    'Add an answer and sources, then run the audit.',
    '填入回答與參考資料，開始逐句查核。',
  ],
  stale: ['输入已更改', 'Input changed', '輸入已變更'],
  staleHint: [
    '请重新核查以查看最新结果。',
    'Run the audit again for current results.',
    '請重新查核以查看最新結果。',
  ],
  workingHint: [
    '正在检索证据，逐句比对原文。',
    'Retrieving evidence and checking each claim.',
    '正在搜尋佐證並逐句比對原文。',
  ],
  retry: ['重试', 'Retry', '重試'],
  review: ['待复核', 'Needs review', '待複核'],
  all: ['全部', 'All', '全部'],
  citations: ['引用问题', 'Citation issues', '引用問題'],
  supported: ['有据支持', 'Supported', '有原文支持'],
  contradicted: ['与原文矛盾', 'Contradicted', '與原文矛盾'],
  insufficient: ['证据不足', 'Insufficient', '佐證不足'],
  disputed: ['资料分歧', 'Disputed', '資料分歧'],
  verified: ['引用匹配', 'Correct citation', '引用相符'],
  misattributed: ['引用错位', 'Wrong citation', '引用錯誤'],
  partial: ['部分引用无据', 'Partial citation', '部分引用無據'],
  unknown: ['引用不存在', 'Unknown source', '引用不存在'],
  uncited: ['缺少引用', 'No citation', '缺少引用'],
  unverified: ['引用未获验证', 'Unverified', '引用尚未驗證'],
  coverage: ['原文支持率', 'Supported', '原文支持率'],
  coverageHint: [
    '被资料支持且未发现矛盾的句子占比，包含错引。',
    'Share of claims supported without a detected contradiction, including miscited claims.',
    '原文支持且未發現矛盾的句子占比，包含引用錯誤的句子。',
  ],
  filters: ['筛选结果', 'Filter results', '篩選結果'],
  clearFilters: ['查看全部', 'Show all', '查看全部'],
  filterEmpty: ['这个分类下没有结果。', 'No claims match this filter.', '這個分類沒有結果。'],
  original: ['定位原文', 'Show in source', '查看原文'],
  refs: ['引用', 'Citations', '引用'],
  evidence: ['候选证据', 'Evidence', '候選佐證'],
  evidenceMore: ['查看其他证据', 'Other passages', '查看其他段落'],
  noEvidence: ['资料中没有可以比较的文本。', 'No comparable text was found.', '資料中沒有可比對的文字。'],
  checked: ['已引用', 'Cited', '已引用'],
  uncovered: [
    '未找到支持这句话的原文。',
    'No supporting passage found for this claim.',
    '找不到支持這句話的原文。',
  ],
  disputedHint: [
    '不同原文给出了冲突的信息，请比较来源。',
    'Retrieved evidence disagrees. Compare the passages.',
    '不同資料的說法有衝突，請比較各個來源。',
  ],
  partialHint: ['以下引用没有提供支持', 'Unsupported references', '以下引用未提供佐證'],
  suggestion: ['建议改引', 'Suggested citation', '建議改引'],
  apply: ['应用并核查', 'Apply and check', '套用並查核'],
  undo: ['撤销改引', 'Undo edit', '復原改引'],
  stateInput: ['回答', 'Answer', '回答'],
  stateSource: ['原文', 'Source', '原文'],
  exact: ['原文匹配', 'Text match', '原文相符'],
  numeric_change: ['数值不一致', 'Number changed', '數值不一致'],
  frequency_change: ['明确写出的频率不一致', 'Different stated frequencies', '明確列出的頻率不一致'],
  changed_operation: [
    '操作不同，请核对权限',
    'Different operations. Check permissions.',
    '操作不同，請核對權限',
  ],
  new_number: ['回答中出现了原文没有的数字', 'New number in answer', '回答加入原文沒有的數字'],
  changed_anchor: ['关键用词不同，请核对', 'Key term changed. Check wording.', '關鍵用詞不同，請核對'],
  too_long: [
    '超过 512 个词元，未作模型判断',
    'Over 512 tokens, model skipped',
    '超過 512 個詞元，模型略過此組文字',
  ],
  low_overlap: ['主题重合度低', 'Low topical overlap', '主題重疊度低'],
  uncertain: ['模型证据不足', 'Inconclusive model output', '模型無法判定'],
  rules_only: ['规则未匹配', 'No rule matched', '規則未匹配'],
  nli: ['模型推断', 'Model inference', '模型推論'],
  scores: ['模型详情', 'Model details', '模型詳情'],
  scoreNote: [
    '分数是模型对这组文本的输出，不代表事实为真的概率。',
    'Scores describe this text pair. They are not probabilities of factual truth.',
    '分數是模型針對這組文字的輸出，無法代表事實為真的機率。',
  ],
  entailment: ['支持', 'Entailment', '支持'],
  neutral: ['中立', 'Neutral', '中立'],
  contradiction: ['矛盾', 'Contradiction', '矛盾'],
  retrieval: ['检索分', 'Retrieval', '檢索分數'],
  offset: ['字符位置', 'Offsets', '字元位置'],
  noScore: ['该证据未调用模型。', 'No model scores for this passage.', '這段原文沒有模型分數。'],
  batchTitle: ['批量评测', 'Batch evaluation', '批次評測'],
  batchIntro: [
    '每行放一条 JSON 样本，逐条核查。可导出 JSONL 供后续分析。',
    'One JSON case per line. Audit each case and download a JSONL report.',
    '每行放一筆 JSON 樣本，逐筆查核。可匯出 JSONL 供後續分析。',
  ],
  batchPlaceholder: [
    '粘贴 JSONL，或载入示例…',
    'Paste JSONL or load examples…',
    '貼上 JSONL 或載入範例…',
  ],
  batchFile: ['导入 JSONL', 'Import JSONL', '匯入 JSONL'],
  batchRun: ['运行评测', 'Run batch', '執行評測'],
  batchStop: ['完成当前条后停止', 'Stop after current case', '完成這筆後停止'],
  batchStart: ['输入样本', 'Input cases', '輸入樣本'],
  batchHead: ['评测结果', 'Batch results', '評測結果'],
  batchEmpty: [
    '运行评测后，点选任意一行即可在核查台查看。',
    'Once evaluated, open any row in the workbench to inspect its evidence.',
    '評測完成後，點選任一列即可在工作台檢視。',
  ],
  batchLimit: [
    '网页每批最多 50 条。更大文件请用命令行处理。',
    'Up to 50 cases here. Use the CLI for larger files.',
    '網頁每批最多 50 筆。檔案較大時請使用命令列。',
  ],
  line: ['行', 'Line', '行'],
  cases: ['样本', 'Cases', '樣本'],
  countClaims: ['句子', 'Claims', '句子'],
  errors: ['出错', 'Errors', '錯誤'],
  inputCount: ['非空行', 'Non-empty lines', '非空白行'],
  guideTitle: ['接入指南', 'Integration guide', '整合指南'],
  guideIntro: [
    '用同一份输入连接 Python、命令行和本地 HTTP 接口。',
    'One input format for Python, the CLI and the local HTTP API.',
    '用相同的輸入格式串接 Python、命令列和本機 HTTP 介面。',
  ],
  format: ['输入格式', 'Input format', '輸入格式'],
  formatHint: [
    '每份资料需要唯一的字符串编号和原文。引用可写为 [1]、[A, B] 或【1】。报告采用从零开始、右端不含的 Unicode 码点位置。',
    'Each source needs a unique string ID and text. Cite with [1], [A, B] or 【1】. Offsets are zero-based, end-exclusive Unicode code points.',
    '每份資料需要唯一的字串編號和原文。可使用 [1]、[A, B] 或【1】。字元位置以 Unicode 碼位計算，從零起算，包含起點、不含終點。',
  ],
  pythonNote: [
    '多次调用时复用同一个 Auditor，避免反复加载模型。',
    'Reuse the same Auditor across calls to load the model only once.',
    '多次查核時可重複使用同一個 Auditor，避免重複載入模型。',
  ],
  cli: ['命令行', 'Command line', '命令列'],
  cliNote: [
    '严格模式下，全部句子和引用通过时返回 0，有待复核项时返回 1，输入或运行错误返回 2。',
    'Strict mode returns 0 if every claim and citation passes, 1 for review items, or 2 for input and runtime errors.',
    '嚴格模式下，全部句子和引用通過時回傳 0，有待複核項目時回傳 1，輸入或執行錯誤時回傳 2。',
  ],
  http: ['本机 HTTP', 'Local HTTP', '本機 HTTP'],
  httpNote: [
    '使用 JSON 发送到当前服务。只有本机地址可访问。',
    'Post JSON to this server. The service binds to loopback only.',
    '將 JSON 傳送至目前的服務，僅允許從本機存取。',
  ],
  copy: ['复制', 'Copy', '複製'],
  copied: ['已复制', 'Copied', '已複製'],
  copyFailed: [
    '无法复制，请手动选择代码。',
    'Could not copy. Select the text manually.',
    '無法複製，請手動選取程式碼。',
  ],
  emptyBatch: ['请至少添加一条样本。', 'Add at least one case.', '請至少新增一筆樣本。'],
  checkFailed: ['核查未完成', 'Audit failed', '查核未完成'],
};

const locales = ['zh', 'en', 'zh-TW'];
const query = new URLSearchParams(location.search).get('lang');
function browserLanguage(tag) {
  if (/^zh-(?:Hant|TW|HK|MO)(?:-|$)/i.test(tag)) return 'zh-TW';
  return /^zh(?:-|$)/i.test(tag) ? 'zh' : 'en';
}
export let lang = locales.includes(query) ? query : browserLanguage(navigator.language);
export const t = (key) => copy[key]?.[locales.indexOf(lang)] ?? key;

export function switchLanguage(next) {
  if (!locales.includes(next)) return;
  lang = next;
  history.replaceState(null, '', `?lang=${lang}`);
}

export function translate() {
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang;
  document.title = `ClaimPier · ${t('title')}`;
  for (const el of document.querySelectorAll('[data-t]')) el.textContent = t(el.dataset.t);
  for (const el of document.querySelectorAll('[data-label]')) el.ariaLabel = t(el.dataset.label);
  for (const el of document.querySelectorAll('[data-placeholder]'))
    el.placeholder = t(el.dataset.placeholder);
  const language = document.getElementById('language');
  language.title = t('language');
  language.querySelector('span').textContent = { zh: '简中', 'zh-TW': '繁中', en: 'EN' }[lang];
  for (const option of document.querySelectorAll('[data-locale]')) {
    option.setAttribute('aria-pressed', String(option.dataset.locale === lang));
  }
}
