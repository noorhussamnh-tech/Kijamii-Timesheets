const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 680, height: 1400 }, deviceScaleFactor: 2 });
  await p.goto('file://' + process.cwd() + '/daily.html');
  await p.waitForTimeout(300);
  await p.screenshot({ path: 'daily.png', fullPage: true });
  const m = await p.evaluate(() => document.body.scrollWidth);
  console.log('body scrollWidth', m);
  // phone width check
  const p2 = await b.newPage({ viewport: { width: 380, height: 900 }, deviceScaleFactor: 2 });
  await p2.goto('file://' + process.cwd() + '/daily.html');
  await p2.waitForTimeout(200);
  console.log('phone scrollWidth', await p2.evaluate(() => document.body.scrollWidth));
  await p2.screenshot({ path: 'daily-phone.png', fullPage: true });
  await b.close();
})();
