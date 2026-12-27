async page => {
  const base = 'http://127.0.0.1:8766';
  const localTools = 'http://127.0.0.1:8767';
  const shots = 'site/assets/screenshots';
  const projects = [
    ['project-01', 'histogram-equalization-clahe.html', 'low-light-synthetic.png'],
    ['project-02', 'contours-connected-components.html', 'part-inspection-input.png'],
    ['project-03', 'camera-calibration-distortion.html', 'document-perspective.png'],
    ['project-04', 'optical-flow-motion-estimation.html', 'motion-frame.png'],
    ['project-05', 'stereo-vision-depth-estimation.html', 'stereo-left.png'],
    ['project-09', 'multi-object-tracking.html', 'tracking-overlay.png'],
    ['project-10', 'slam-3d-reconstruction.html', 'vo-map.png']
  ];
  const checks = [];
  const consoleErrors = [];
  page.on('console', msg => { if (msg.type() === 'error') consoleErrors.push(msg.text()); });
  page.on('pageerror', err => consoleErrors.push(String(err)));
  await page.setViewportSize({ width: 1440, height: 960 });
  // Always load fresh site assets during verification.
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });

  await page.goto(base + '/project-walkthroughs.html', { waitUntil: 'networkidle' });
  await page.screenshot({ path: shots + '/walkthrough-overview.png' });
  checks.push({ id: 'walkthrough-overview', ok: (await page.title()).includes('Project Walkthroughs') });

  for (const [anchor, explainer, sample] of projects) {
    await page.goto(base + '/project-walkthroughs.html', { waitUntil: 'networkidle' });
    const section = page.locator('#' + anchor);
    await section.scrollIntoViewIfNeeded();
    const loaded = await section.evaluate(el => {
      const images = Array.from(el.querySelectorAll('img'));
      return images.length > 0 && images.every(img => img.complete && img.naturalWidth > 0);
    });
    await section.screenshot({ path: shots + '/' + anchor + '-walkthrough.png' });
    checks.push({ id: anchor + '-section', ok: loaded, sample });

    await page.goto(base + '/visual-explainers/' + explainer, { waitUntil: 'networkidle' });
    const guideOk = await page.evaluate(() => {
      const panel = Array.from(document.querySelectorAll('h2')).some(h => h.textContent.includes('Verified walkthrough'));
      const diagram = document.querySelector('img.diagram');
      return panel && diagram && diagram.complete && diagram.naturalWidth > 0;
    });
    checks.push({ id: anchor + '-visual-guide', ok: guideOk, explainer });
  }

  // Real OpenCV.js playground: upload a committed sample and run every operation.
  await page.goto(base + '/visual-explainers/image-processing-playground.html', { waitUntil: 'networkidle' });
  await page.waitForFunction(() => {
    const el = document.querySelector('#engine-status');
    return el && el.textContent.includes('ready');
  }, { timeout: 30000 });
  await page.locator('#image-file').setInputFiles('site/assets/samples/low-light-synthetic.png');
  await page.waitForFunction(() => document.querySelector('#engine-status').textContent.includes('Image loaded'), { timeout: 15000 });
  checks.push({ id: 'playground-upload', ok: true });

  const ops = ['grayscale', 'hsv', 'hist-eq', 'clahe', 'gaussian', 'median', 'threshold', 'adaptive', 'canny', 'sobel'];
  for (const op of ops) {
    await page.locator('#operation').selectOption(op);
    await page.locator('#apply-operation').click();
    await page.waitForTimeout(250);
    const status = await page.locator('#engine-status').innerText();
    checks.push({ id: 'playground-' + op, ok: status.includes('Applied'), status });
  }
  await page.locator('#operation').selectOption('clahe');
  await page.locator('#apply-operation').click();
  await page.waitForTimeout(300);
  await page.screenshot({ path: shots + '/playground-walkthrough.png', fullPage: true });

  // Real loopback local media tools UI: upload a sample and run a tool via the page.
  await page.goto(localTools + '/', { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(
    () => document.querySelector('#health').textContent.includes('max_workers'),
    { timeout: 15000 }
  );
  await page.locator('#operation').selectOption('enhance');
  await page.locator('#file').setInputFiles('site/assets/samples/low-light-synthetic.png');
  await page.locator('#run').click();
  await page.waitForFunction(() => {
    const img = document.querySelector('#image-preview');
    return img && !img.hidden && img.src.startsWith('blob:');
  }, { timeout: 20000 });
  const toolStatus = await page.locator('#status').innerText();
  checks.push({ id: 'local-tools-ui', ok: toolStatus.length > 0, status: toolStatus });
  await page.screenshot({ path: shots + '/local-tools-walkthrough.png', fullPage: true });

  // Final clean reload after all screenshots exist: verify zero broken assets.
  consoleErrors.length = 0;
  await page.goto(base + '/project-walkthroughs.html', { waitUntil: 'networkidle' });
  await page.waitForTimeout(300);
  const passed = checks.filter(c => c.ok).length;
  const filteredErrors = consoleErrors.filter(e => !e.includes('favicon.ico'));
  const report = {
    suite: 'CVE1 Playwright browser walkthrough',
    passed,
    total: checks.length,
    status: passed === checks.length && filteredErrors.length === 0 ? 'ok' : 'failed',
    console_errors: filteredErrors,
    checks
  };
  // Save report via browser download-free file write using page.screenshot is not possible;
  // the caller captures this JSON string into site/assets/screenshots/browser-test-report.json.
  return JSON.stringify(report);
}
