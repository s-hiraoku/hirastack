#!/usr/bin/env node
// Render a deterministic HTML animation to MP4 + GIF.
// Usage: node render.mjs <index.html> <out-prefix> [seconds] [fps]
// The page must expose window.render(tSeconds) and be sized 1080x1350
// (override with WIDTH/HEIGHT env). THEME=light|dark overrides the page's theme (default light). Requires puppeteer-core and a
// Chromium binary (CHROME_PATH env, else playwright cache lookup).
import puppeteer from 'puppeteer-core';
import { execFileSync } from 'node:child_process';
import { mkdirSync, readdirSync, existsSync, rmSync } from 'node:fs';
import { homedir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [htmlArg, outPrefix, secArg = '12', fpsArg = '30'] = process.argv.slice(2);
if (!htmlArg || !outPrefix) { console.error('usage: render.mjs <index.html> <out-prefix> [seconds] [fps]'); process.exit(1); }
const seconds = Number(secArg), fps = Number(fpsArg);
const width = Number(process.env.WIDTH || 1080), height = Number(process.env.HEIGHT || 1350);

function findChrome() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const base = path.join(homedir(), '.cache/ms-playwright');
  if (existsSync(base)) {
    for (const dir of readdirSync(base).filter(d => d.startsWith('chromium-')).sort().reverse()) {
      const p = path.join(base, dir, 'chrome-linux64/chrome');
      if (existsSync(p)) return p;
    }
  }
  throw new Error('Chromium not found; set CHROME_PATH');
}

const framesDir = outPrefix + '-frames';
rmSync(framesDir, { recursive: true, force: true });
mkdirSync(framesDir, { recursive: true });
// THEME unset leaves the page's own choice (data-theme, else light) alone.
const theme = process.env.THEME;
if (theme && !['light', 'dark'].includes(theme)) { console.error('THEME must be light or dark'); process.exit(1); }
const browser = await puppeteer.launch({ executablePath: findChrome(), args: ['--no-sandbox', '--disable-gpu', '--font-render-hinting=none'] });
const page = await browser.newPage();
await page.setViewport({ width, height, deviceScaleFactor: 1 });
const url = pathToFileURL(path.resolve(htmlArg));
if (theme) url.searchParams.set('theme', theme);
await page.goto(url.href, { waitUntil: 'networkidle0' });
const total = Math.round(seconds * fps);
for (let f = 0; f < total; f++) {
  await page.evaluate(t => window.render(t), f / fps);
  await page.screenshot({ path: path.join(framesDir, `f${String(f).padStart(4, '0')}.png`) });
  if (f % 60 === 0) console.log(`frame ${f}/${total}`);
}
await browser.close();

execFileSync('ffmpeg', ['-y', '-v', 'error', '-framerate', String(fps), '-i', path.join(framesDir, 'f%04d.png'),
  '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-r', String(fps), '-movflags', '+faststart', outPrefix + '.mp4']);
execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', outPrefix + '.mp4',
  '-vf', `fps=15,scale=540:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse`, outPrefix + '.gif']);
console.log('done:', outPrefix + '.mp4', outPrefix + '.gif');
