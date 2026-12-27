// Render a GitHub social preview from the project's own mark and fictional demo.
import { readFile, mkdir } from 'node:fs/promises';
import { chromium } from 'playwright';

const mark = await readFile('claimpier/web/mark.svg', 'utf8');
const browser = await chromium.launch({ args: ['--disable-lcd-text'] });
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 640 } });
  await page.setContent(`<!DOCTYPE html>
  <html lang="en"><meta charset="utf-8"><title>ClaimPier</title>
  <style>
    * { box-sizing:border-box; }
    body {margin:0; width:1280px; height:640px; overflow:hidden;
      font-family: Inter, "Segoe UI", Arial, sans-serif; color:#142039;
      background:linear-gradient(108deg,#f7f9ff 4%,#f3f7ff 47%,#e2ebff 100%)}
    main {height:100%; position:relative; padding:73px 80px;}
    .brand {display:flex; align-items:center; gap:14px; font-size:40px; font-weight:740; letter-spacing:-1.8px}
    .brand svg {width:55px; height:55px;}
    h1 {font-size:72px; line-height:1.065; letter-spacing:-3.3px; font-weight:740; margin:68px 0 35px}
    h1 span {color:#305be2;}
    p {font-size:26px; color:#435777; margin:0; line-height:1.5; font-weight:450;}
    .card {position:absolute; padding:25px 28px; right:82px; width:510px; background:white;
        border:1px solid #ccd9f5;box-shadow:0 22px 44px #3151a015,0 3px 6px #2c56ae09; border-radius:20px;}
    .eyebrow, .eyebrow b {font:600 16px/1.4 Consolas,monospace; letter-spacing:1.6px;}
    .eyebrow {color:#546580; display:flex; align-items:center; gap:10px;}
    .eyebrow b { color:#2d54cb; }
    .top {top:91px;}
    .bottom {top:363px; border-color:#8fd5bf;}
    .card h2 {margin:12px 0 5px; line-height:1.45; font-size:26px; font-weight:600; letter-spacing:-.5px}
    em {display:inline-block; padding:1px 6px 3px; border-radius:7px; font:600 22px/1.25 Consolas,monospace;}
    .top em {background:#ffefd0; color:#a75904}
    .bottom em {background:#dff9ed; color:#067357}
    .flow {position:absolute; top:252px; right:135px; width:408px; height:116px; display:flex; align-items:center; gap:22px;}
    .flow div {border-radius:30px; background:#315ae4; color:#fff; padding:12px 22px; font-size:19px; font-weight:600; box-shadow:0 6px 12px #315ae42b;}
    .flow svg {width:66px; height:116px;}
    .bottom .eyebrow {color:#087256}
    .footer {position:absolute; bottom:63px; left:81px; font:600 17px/1.4 Consolas,monospace;
      color:#536989;letter-spacing:1.1px;}
    .footer i {display:inline-block; width:7px; height:7px; margin:0 10px 3px; background:#5480fa; border-radius:50%;}
    .grid {position:absolute; top:0; right:0; bottom:0; width:700px; background-image:radial-gradient(#aabce3 1.2px,transparent 1.4px); background-size:24px 24px; mask-image:linear-gradient(to right,transparent,black 46%); opacity:.63}
  </style>
  <main>
    <div class="grid"></div>
    <div class="brand">${mark}ClaimPier</div>
    <h1>Right answer.<br><span>Wrong source?</span></h1>
    <p>Trace AI claims to their evidence.<br>Check citations on your own CPU.</p>
    <div class="footer">LOCAL NLI <i></i> PYTHON <i></i> CLI <i></i> HTTP</div>
    <div class="card top"><div class="eyebrow"><b>01</b> AI ANSWER</div>
      <h2>The project uses the Apache 2.0 license. <em>[2]</em></h2>
    </div>
    <div class="flow">
      <svg viewBox="0 0 66 116" fill="none" stroke="#3562eb" stroke-width="3" stroke-linecap="round">
        <path d="M13 11 V37 Q13 58 33 58 Q53 58 53 79 V106"/>
        <path d="m44 97 9 9 9-9"/><circle cx="13" cy="9" r="6" fill="#fff"/>
      </svg>
      <div>Suggested citation &nbsp;[2] → [3]</div>
    </div>
    <div class="card bottom"><div class="eyebrow">✓ &nbsp;MATCHING PASSAGE</div>
      <h2>The project uses the Apache 2.0 license. <em>[3]</em></h2>
    </div>
  </main></html>`);
  await mkdir('docs/images', { recursive: true });
  await page.screenshot({ path: 'docs/images/social-preview.png' });
} finally {
  await browser.close();
}
