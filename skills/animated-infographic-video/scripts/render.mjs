#!/usr/bin/env node
// Render a deterministic HTML animation to MP4 + GIF, or run a fast --preview layout check.
// Usage: node render.mjs [--preview] <index.html> <out-prefix> [seconds] [fps]
// The page must expose window.render(tSeconds). Viewport defaults to 1080x1350
// (override with WIDTH/HEIGHT env; both must be even integers for yuv420p).
// THEME=light|dark overrides the page's theme (default leaves data-theme / light).
// Requires puppeteer-core (resolved from CWD or script path) and a Chromium binary
// (CHROME_PATH env, else Playwright cache or system browser).
import { execFileSync } from 'node:child_process';
import { mkdirSync, readdirSync, existsSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { homedir, platform } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const rawArgs = process.argv.slice(2);
const previewOnly = rawArgs.includes('--preview') || rawArgs.includes('--check');
const posArgs = rawArgs.filter(a => a !== '--preview' && a !== '--check');
const [htmlArg, outPrefix, secArg = '12', fpsArg = '30'] = posArgs;
if (!htmlArg || !outPrefix) {
  console.error('usage: render.mjs [--preview] <index.html> <out-prefix> [seconds] [fps]');
  process.exit(1);
}

const seconds = Number(secArg);
const fps = Number(fpsArg);
const width = Number(process.env.WIDTH || 1080);
const height = Number(process.env.HEIGHT || 1350);
if (!Number.isFinite(seconds) || seconds <= 0 || !Number.isFinite(fps) || fps <= 0) {
  console.error('seconds and fps must be positive numbers');
  process.exit(1);
}
if (!Number.isInteger(width) || !Number.isInteger(height) || width <= 0 || height <= 0 || width % 2 !== 0 || height % 2 !== 0) {
  console.error('WIDTH and HEIGHT must be positive even integers (required by yuv420p)');
  process.exit(1);
}

// THEME unset leaves the page's own choice (data-theme, else light) alone.
const theme = process.env.THEME;
if (theme && !['light', 'dark'].includes(theme)) {
  console.error('THEME must be light or dark');
  process.exit(1);
}

async function loadPuppeteer() {
  try {
    const cwdRequire = createRequire(path.join(process.cwd(), 'package.json'));
    const mod = cwdRequire('puppeteer-core');
    return mod.default || mod;
  } catch {
    try {
      const mod = await import('puppeteer-core');
      return mod.default || mod;
    } catch {
      throw new Error('puppeteer-core not found; run `npm install puppeteer-core` in your working directory');
    }
  }
}

function findChrome() {
  if (process.env.CHROME_PATH) {
    if (!existsSync(process.env.CHROME_PATH)) {
      throw new Error(`CHROME_PATH does not exist: ${process.env.CHROME_PATH}`);
    }
    return process.env.CHROME_PATH;
  }
  const home = homedir();
  const playwrightBases = platform() === 'darwin'
    ? [path.join(home, 'Library/Caches/ms-playwright'), path.join(home, '.cache/ms-playwright')]
    : [path.join(home, '.cache/ms-playwright')];
  const relCandidates = [
    'chrome-linux64/chrome',
    'chrome-linux/chrome',
    'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
    'chrome-mac-arm64/Chromium.app/Contents/MacOS/Chromium',
    'chrome-mac/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
    'chrome-mac/Chromium.app/Contents/MacOS/Chromium',
  ];
  for (const base of playwrightBases) {
    if (!existsSync(base)) continue;
    for (const dir of readdirSync(base).filter(d => d.startsWith('chromium-')).sort().reverse()) {
      for (const rel of relCandidates) {
        const p = path.join(base, dir, rel);
        if (existsSync(p)) return p;
      }
    }
  }
  const systemCandidates = platform() === 'darwin'
    ? [
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/Applications/Chromium.app/Contents/MacOS/Chromium',
      ]
    : [
        '/usr/bin/chromium',
        '/usr/bin/chromium-browser',
        '/usr/bin/google-chrome',
        '/usr/bin/google-chrome-stable',
      ];
  for (const p of systemCandidates) {
    if (existsSync(p)) return p;
  }
  throw new Error('Chromium not found; install Playwright Chromium, a system Chrome/Chromium, or set CHROME_PATH');
}

const puppeteer = await loadPuppeteer();
const browser = await puppeteer.launch({
  executablePath: findChrome(),
  args: ['--no-sandbox', '--disable-gpu', '--font-render-hinting=none'],
});

try {
  const page = await browser.newPage();
  const pageErrors = [];
  page.on('pageerror', err => pageErrors.push(err.message || String(err)));
  await page.setViewport({ width, height, deviceScaleFactor: 1 });
  const url = pathToFileURL(path.resolve(htmlArg));
  if (theme) url.searchParams.set('theme', theme);
  await page.goto(url.href, { waitUntil: 'networkidle0' });
  await page.evaluate(() => document.fonts?.ready);

  const hasRender = await page.evaluate(() => typeof window.render === 'function');
  if (!hasRender) {
    throw new Error('page does not expose window.render(tSeconds)');
  }

  // Preflight layout check at mid-video to catch clipping before full render.
  const layoutIssues = await page.evaluate((tMid, vpW, vpH) => {
    window.render(tMid);
    const issues = [];
    document.querySelectorAll('.card').forEach((card, i) => {
      const h2 = card.querySelector('h2');
      if (h2 && h2.scrollWidth > h2.clientWidth + 1) {
        issues.push(`card ${i + 1}: title overflows (${h2.textContent})`);
      }
      const cap = card.querySelector('.cap');
      const cardRect = card.getBoundingClientRect();
      if (cap && cap.getBoundingClientRect().bottom > cardRect.bottom - 2) {
        issues.push(`card ${i + 1}: caption clips past card bottom`);
      }
    });
    const foot = document.querySelector('.foot');
    if (foot && foot.getBoundingClientRect().bottom > vpH + 1) {
      issues.push(`footer clips past viewport height (${Math.round(foot.getBoundingClientRect().bottom)} > ${vpH})`);
    }
    if (document.documentElement.scrollWidth > vpW + 1) {
      issues.push(`page overflows viewport width (${document.documentElement.scrollWidth} > ${vpW})`);
    }
    return issues;
  }, seconds * 0.25, width, height);

  if (pageErrors.length) {
    throw new Error('page errors:\n' + pageErrors.join('\n'));
  }
  if (layoutIssues.length) {
    console.warn('layout warnings:\n- ' + layoutIssues.join('\n- '));
  }

  if (previewOnly) {
    const samples = [0, seconds * 0.25, seconds * 0.6];
    const outs = [];
    for (let i = 0; i < samples.length; i++) {
      await page.evaluate(t => window.render(t), samples[i]);
      const p = `${outPrefix}-preview-${i}.png`;
      await page.screenshot({ path: p });
      outs.push(`${p} (t=${samples[i].toFixed(2)}s)`);
    }
    console.log('preview:', outs.join(', '));
    // exitCode, not process.exit(), so finally still closes the browser.
    process.exitCode = layoutIssues.length ? 2 : 0;
  } else {
    const framesDir = outPrefix + '-frames';
    rmSync(framesDir, { recursive: true, force: true });
    mkdirSync(framesDir, { recursive: true });

    const total = Math.round(seconds * fps);
    const pad = Math.max(4, String(total).length);
    for (let f = 0; f < total; f++) {
      await page.evaluate(t => window.render(t), f / fps);
      await page.screenshot({ path: path.join(framesDir, `f${String(f).padStart(pad, '0')}.png`) });
      if (f % 60 === 0) console.log(`frame ${f}/${total}`);
    }
    if (pageErrors.length) {
      throw new Error('page errors during render:\n' + pageErrors.join('\n'));
    }

    const pattern = path.join(framesDir, `f%0${pad}d.png`);
    const gifWidth = Number(process.env.GIF_WIDTH || Math.min(540, width));
    execFileSync('ffmpeg', [
      '-y', '-v', 'error',
      '-framerate', String(fps), '-i', pattern,
      '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p',
      '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
      '-r', String(fps), '-movflags', '+faststart',
      outPrefix + '.mp4',
    ]);
    execFileSync('ffmpeg', [
      '-y', '-v', 'error',
      '-framerate', String(fps), '-i', pattern,
      '-vf', `fps=15,scale=${gifWidth}:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff:reserve_transparent=0[p];[b][p]paletteuse=dither=bayer:bayer_scale=3`,
      outPrefix + '.gif',
    ]);
    console.log('done:', outPrefix + '.mp4', outPrefix + '.gif');
  }
} finally {
  await browser.close();
}
