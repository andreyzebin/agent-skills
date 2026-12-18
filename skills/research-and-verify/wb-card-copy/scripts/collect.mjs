#!/usr/bin/env node
import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { chromium } from 'playwright';

const [pageUrl, selector, outputDirectory] = process.argv.slice(2);
if (!pageUrl || !selector || !outputDirectory || process.argv.length !== 5) {
  console.error('Usage: node scripts/collect.mjs <http(s)-url> <image-selector> <new-directory>');
  process.exit(2);
}

try {
  const url = new URL(pageUrl);
  if (!['http:', 'https:'].includes(url.protocol)) {
    throw new Error('Expected an HTTP or HTTPS page.');
  }

  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    const navigation = await page.goto(url.href, { waitUntil: 'domcontentloaded', timeout: 15_000 });
    if (!navigation?.ok()) throw new Error(`Page HTTP status: ${navigation?.status()}`);

    const gallery = page.locator(selector);
    await gallery.first().waitFor({ state: 'attached', timeout: 10_000 });
    const sources = await gallery.evaluateAll(nodes => nodes.map(node =>
      node instanceof HTMLImageElement ? node.currentSrc || node.src : null));
    const galleryUrls = [...new Set(sources.filter(source => {
      if (!source) return false;
      return ['http:', 'https:'].includes(new URL(source).protocol);
    }))];
    if (!galleryUrls.length) throw new Error('Selector matched no images with an HTTP(S) source.');
    if (galleryUrls.length > 30) throw new Error('Selector matched more than 30 images. Narrow it to one gallery.');

    const files = [];
    for (const [index, source] of galleryUrls.entries()) {
      const response = await page.request.get(source, { timeout: 10_000 });
      const type = response.headers()['content-type'] ?? '';
      if (!response.ok() || !type.startsWith('image/')) {
        throw new Error(`Image ${index + 1} could not be collected (HTTP ${response.status()}).`);
      }
      files.push(await response.body());
      await response.dispose();
    }

    await mkdir(outputDirectory);
    for (const [index, data] of files.entries()) {
      const name = `${String(index + 1).padStart(2, '0')}.image`;
      await writeFile(join(outputDirectory, name), data, { flag: 'wx' });
    }
    console.log(`Collected ${files.length} images in ${outputDirectory}.`);
  } finally {
    await browser.close();
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
