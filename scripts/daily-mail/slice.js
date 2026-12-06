const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 640, height: 1200 }, deviceScaleFactor: 3 });
  await p.goto('file://' + process.cwd() + '/weekly.html');
  await p.waitForTimeout(400);
  const ids = await p.evaluate(() =>
    [...document.querySelectorAll('[id^="sec-"]')].map(e => e.id));
  // everything above the first section = masthead + hero
  const first = await p.locator('#' + ids[0]).boundingBox();
  await p.screenshot({ path: 'sec-top.png', clip: { x: 0, y: 0, width: 640, height: Math.round(first.y) } });
  const out = [{ id: 'top', file: 'sec-top.png' }];
  for (const id of ids) {
    const f = id + '.png';
    await p.locator('#' + id).screenshot({ path: f });
    out.push({ id: id.replace(/^sec-/, '').replace(/-/g, ' '), file: f });
  }
  fs.writeFileSync('slices.json', JSON.stringify(out, null, 1));
  console.log(out.map(o => o.file).join(' '));
  await b.close();
})();
