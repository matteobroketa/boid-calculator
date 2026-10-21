import assert from 'node:assert/strict';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright';

const browser = await chromium.launch({headless: true});
const artifact = pathToFileURL(path.resolve(process.argv[2] || 'site/index.html')).href;
async function fixture() {
  const page = await browser.newPage({viewport: {width: 1000, height: 700}});
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.addInitScript(() => {
    // Advance animation frames explicitly, without real-time scheduling races.
    window.requestAnimationFrame = callback => {window.fixtureFrame = callback; return 1;};
    window.fixtureArcs = [];
    const arc = CanvasRenderingContext2D.prototype.arc;
    CanvasRenderingContext2D.prototype.arc = function(...args) {
      if (this.canvas.id === 'scene') window.fixtureArcs.push(args.slice(0, 3));
      return arc.apply(this, args);
    };
    const blobs = new Map();
    const createObjectURL = URL.createObjectURL.bind(URL);
    URL.createObjectURL = blob => {const url = createObjectURL(blob); blobs.set(url, blob); return url;};
    window.fixtureDownloads = [];
    HTMLAnchorElement.prototype.click = function() {
      if (this.download) window.fixtureDownloads.push({name: this.download, blob: blobs.get(this.href)});
    };
  });
  await page.goto(artifact);
  await page.waitForFunction(() => !!window.boidCalculator);
  return {page, errors};
}
try {
  {
    const {page, errors} = await fixture();
    const rendered = await page.evaluate(() => {
      document.querySelector('#stepButton').click();
      const engine = window.boidCalculator.engine;
      const expected = [engine.x[0], engine.y[0]];
      window.fixtureArcs = [];
      window.fixtureFrame(performance.now());
      return {expected, actual: window.fixtureArcs[0].slice(0, 2)};
    });
    assert.deepEqual(rendered.actual, rendered.expected, 'A paused animation frame must retain the completed single step');
    assert.deepEqual(errors, []);
    await page.close();
  }
  {
    const {page, errors} = await fixture();
    for (const mode of ['soft', 'contain', 'bounce', 'wrap']) {
      const rendered = await page.evaluate(mode => {
        const boundary = document.querySelector('#control-boundary');
        boundary.value = mode; boundary.dispatchEvent(new Event('input', {bubbles: true}));
        if (document.querySelector('#statusEngine').textContent !== 'Paused') {
          document.querySelector('#playButton').click();
        }
        const engine = window.boidCalculator.engine;
        engine.x[0] = engine.px[0] = -5;
        engine.y[0] = engine.py[0] = 50;
        window.fixtureArcs = [];
        window.fixtureFrame(performance.now());
        return window.fixtureArcs[0].slice(0, 2);
      }, mode);
      assert.deepEqual(rendered, [mode === 'wrap' ? 995 : -5, 50], mode + ': only wrapping boundaries may wrap displayed positions');
    }
    assert.deepEqual(errors, []);
    await page.close();
  }
  for (const reset of ['button', 'seed', 'preset', 'api']) {
    const {page, errors} = await fixture();
    const exported = await page.evaluate(async reset => {
      const step = document.querySelector('#stepButton');
      step.click(); step.click(); step.click();
      if (reset === 'button') document.querySelector('#resetButton').click();
      else if (reset === 'seed') {
        const seed = document.querySelector('#control-seed');
        seed.value = '42'; seed.dispatchEvent(new Event('input', {bubbles: true}));
      } else if (reset === 'preset') document.querySelector('[data-preset="migration"]').click();
      else window.boidCalculator.reset();
      step.click();
      [...document.querySelectorAll('button')].find(button => button.textContent === 'Metrics CSV').click();
      return {csv: await window.fixtureDownloads.at(-1).blob.text(), hz: window.boidCalculator.config.physics_hz};
    }, reset);
    const rows = exported.csv.trim().split('\n');
    assert.equal(rows.length, 3, reset + ': Metrics CSV must contain only the new initial state and step');
    assert.equal(Number(rows[1].split(',')[0]), 0);
    assert.ok(Math.abs(Number(rows[2].split(',')[0]) - 1 / exported.hz) < 1e-6);
    assert.deepEqual(errors, []);
    await page.close();
  }
} finally {
  await browser.close();
}
console.log('Browser rendering and metrics regressions passed for ' + artifact);
