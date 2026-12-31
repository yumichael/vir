// Optional end-to-end WebGL test: run with Playwright and Chromium installed.
// CHROMIUM_PATH can select an existing Chromium executable.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const zlib = require('node:zlib');

(async () => {
  const browser = await chromium.launch({
    ...(process.env.CHROMIUM_PATH ? {executablePath: process.env.CHROMIUM_PATH} : {}),
    headless: true,
    args: ['--enable-unsafe-swiftshader']
  });
  try {
    const page = await browser.newPage({acceptDownloads: true});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(pathToFileURL(path.join(__dirname, 'index.html')).href);
    await page.waitForFunction(() => hasImage, null, {timeout: 120000});
    const results = await page.evaluate(() => {
      clearTimeout(pending);
      function grab(s) {
        render(s);
        if (!hasImage) throw Error($('error').textContent);
        const pixels = new Uint8Array(s.resolution ** 2 * 4);
        gl.readPixels(0, 0, s.resolution, s.resolution, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
        return pixels;
      }
      function tiled(s, m, cap, fm = floatMode) {
        const r = makeExportRenderer(s, m, fm, {tileCap: cap}), n = r.plan.size;
        const out = new Uint8Array(n * n * 4);
        try {
          for (let y = 0; y < n; y += r.plan.core) for (let x = 0; x < n; x += r.plan.core) {
            const w = Math.min(r.plan.core, n - x), h = Math.min(r.plan.core, n - y);
            const tile = r.renderTile(x, y, w, h);
            for (let row = 0; row < h; row++)
              out.set(tile.subarray(row * w * 4, (row + 1) * w * 4), ((y + row) * n + x) * 4);
          }
        } finally { r.close(); }
        return out;
      }
      function maxDiff(a, b) {
        let max = 0;
        for (let i = 0; i < a.length; i++) max = Math.max(max, Math.abs(a[i] - b[i]));
        return max;
      }
      const base = {
        ...defaults, resolution: 16, zoom: 1, panX: 0, panY: 0, field: 12, freqNum: 11,
        rotation: 36, accurate: true, depth: 2, layer: 2, offset: 3, ratio: 1.5,
        stencilPattern: 3, combinePattern: 1, gain: .9, wrap: false, feedback: .1,
        coupling: 2, couplingAmount: .35, companion: 13, tensorRadius: 2
      };
      const results = [];
      // Compact references exercise asymmetric stencils, reflected coupling,
      // Clamp at even factors, and odd-factor shared sample centers.
      for (const boundary of [0, 1, 2, 3]) for (const colorMode of [1, 2, 3, 7, 8]) {
        const s = {...base, boundary, colorMode};
        const ref = grab(s), n = s.resolution;
        const t1 = tiled(s, 1, 11), t3 = tiled(s, 3, 48);
        const shared = new Uint8Array(ref.length);
        for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
          const i = ((3 * y + 1) * n * 3 + 3 * x + 1) * 4;
          shared.set(t3.subarray(i, i + 4), (y * n + x) * 4);
        }
        const t2 = tiled(s, 2, 13), wide = tiled(s, 2, 32);
        results.push({boundary, colorMode, ref1: maxDiff(ref, t1), ref3: maxDiff(ref, shared), seam: maxDiff(t2, wide)});
      }
      return results;
    });
    for (const result of results) {
      assert.ok(result.ref1 <= 1 && result.ref3 <= 1, JSON.stringify(result));
      assert.equal(result.seam, 0, JSON.stringify(result));
    }
    // Drive the actual controls and download flow at a valid UI resolution.
    await page.evaluate(() => {
      load({...defaults, resolution: 256, field: 12, freqNum: 11, colorMode: 7, boundary: 2, layer: 1, depth: 1, offset: 3});
    });
    await page.waitForFunction(() => hasImage && lastDisplay.resolution === 256 && lastDisplay.boundary === 2);
    const before = await page.evaluate(() => JSON.stringify(exportState()));
    await page.locator('#exportMultiplier').fill('2');
    const downloaded = page.waitForEvent('download', {timeout: 120000});
    await page.locator('#export').click();
    const png = await downloaded;
    const stream = await png.createReadStream(), parts = [];
    for await (const part of stream) parts.push(part);
    const bytes = Buffer.concat(parts);
    assert.equal(bytes.readUInt32BE(16), 512);
    assert.equal(bytes.readUInt32BE(20), 512);
    const chunks = [];
    for (let offset = 8; offset < bytes.length;) {
      const length = bytes.readUInt32BE(offset), type = bytes.toString('ascii', offset + 4, offset + 8);
      chunks.push({type, data: bytes.subarray(offset + 8, offset + 8 + length)});
      offset += 12 + length;
      if (type === 'IEND') break;
    }
    assert.equal(zlib.inflateSync(Buffer.concat(chunks.filter(c => c.type === 'IDAT').map(c => c.data))).length, 512 * (1 + 512 * 3));
    const metadata = chunks.find(c => c.type === 'iTXt').data;
    const start = metadata.indexOf(0) + 5, envelope = JSON.parse(metadata.subarray(start).toString('utf8'));
    assert.equal(envelope.exportMultiplier, 2);
    assert.equal(JSON.stringify(envelope.settings), before);
    assert.equal(await page.evaluate(() => JSON.stringify(exportState())), before);
    // Loading the export restores the reference experiment, not the PNG size.
    await page.locator('#exportMultiplier').fill('1');
    await page.locator('#settingsFile').setInputFiles({name: 'export.png', mimeType: 'image/png', buffer: bytes});
    await page.waitForFunction(() => !exporting && pendingExportChoice === null && hasImage && $('settingsFile').value === '' && $('exportMultiplier').value === '2');
    assert.equal(await page.locator('#exportMultiplier').inputValue(), '2');
    await page.locator('#colorMode').selectOption('9');
    await page.waitForFunction(() => hasImage && lastDisplay.colorMode === 9);
    assert.equal(await page.locator('#exportMultiplier').isDisabled(), true);
    assert.equal(await page.locator('#exportMultiplier').inputValue(), '1');
    assert.deepEqual(errors, []);
    console.log('Browser export checks passed:', results.length, 'boundary/color cases, download, reference settings and graph restriction.');
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
