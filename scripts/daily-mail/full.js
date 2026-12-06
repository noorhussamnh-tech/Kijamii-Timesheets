const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 640, height: 1200 }, deviceScaleFactor: 2 });
  await p.goto('file://' + process.cwd() + '/weekly.html');
  await p.waitForTimeout(400);
  await p.screenshot({ path: 'weekly.png', fullPage: true });
  const p2 = await b.newPage({ viewport: { width: 380, height: 900 }, deviceScaleFactor: 2 });
  await p2.goto('file://' + process.cwd() + '/weekly.html');
  console.log('phone scrollWidth', await p2.evaluate(() => document.body.scrollWidth));
  await b.close();
})();
