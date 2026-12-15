// node render.js <in.html> <out.pdf> <cover|body>
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [inp, out, mode] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.resolve(inp), { waitUntil: 'networkidle' });
  await page.addStyleTag({ content: mode === 'cover'
    ? 'body > section:not(.cover){display:none !important}'
    : '.cover{display:none !important}' });
  await page.evaluate(() => document.fonts.ready);
  const footer = `<div style="width:100%;font-family:Inter,sans-serif;font-size:7.5pt;color:#8a929c;padding:0 0.8in;display:flex;justify-content:space-between">
    <span>The Home AI Data Center Blueprint</span><span class="pageNumber"></span></div>`;
  await page.pdf({ path: out, format: 'Letter', printBackground: true, preferCSSPageSize: true,
    displayHeaderFooter: mode !== 'cover', headerTemplate: '<span></span>', footerTemplate: footer });
  await browser.close();
})();
