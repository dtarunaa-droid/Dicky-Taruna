// Pakai: node md2pdf.js laporan.md  -> laporan.pdf (pandoc + Chromium)
const { execFileSync } = require('child_process');
const { chromium } = require('playwright');
const path = require('path');
const md = path.resolve(process.argv[2]);
const out = md.replace(/\.md$/, '.pdf');
const body = execFileSync('pandoc', ['-f', 'gfm', '-t', 'html', md]).toString();
const css = `body{font-family:'DejaVu Sans',Arial,sans-serif;font-size:10.5px;color:#2b2b2b;line-height:1.45}
h1{color:#8a5a44;border-bottom:3px solid #d9b8a3;padding-bottom:6px;font-size:22px}
h2{color:#8a5a44;margin-top:22px;font-size:15px;background:#f8efe9;padding:6px 10px;border-radius:6px}
table{border-collapse:collapse;width:100%;margin:8px 0;page-break-inside:auto}
th{background:#8a5a44;color:#fff;text-align:left;padding:5px}
td{border-bottom:1px solid #e6d6cc;padding:5px;vertical-align:top}
tr:nth-child(even) td{background:#fcf8f5}
a{color:#5b6fb0;word-break:break-all}`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.setContent(`<html><head><meta charset="utf-8"><style>${css}</style></head><body>${body}</body></html>`);
  await p.pdf({ path: out, format: 'A4', landscape: true, printBackground: true,
    margin: { top: '14mm', bottom: '14mm', left: '12mm', right: '12mm' } });
  await b.close();
  console.log(out);
})();
