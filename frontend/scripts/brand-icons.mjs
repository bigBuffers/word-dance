// Generate the web icons from the same React vector artwork as the login demo.
// Run on macOS with: node scripts/brand-icons.mjs
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

const args = process.argv.slice(2);
const syncOnly = args.length === 1 && args[0] === '--sync-urls';
if (args.length && !syncOnly && !(args.length === 2 && args[0] === '--kit' && args[1])) {
  throw new Error('Usage: node scripts/brand-icons.mjs [--kit <new folder> | --sync-urls]');
}
const kit = args[0] === '--kit' ? resolve(args[1]) : null;

function png(source, output, size) {
  execFileSync('/usr/bin/sips', ['-s', 'format', 'png', '-z', String(size), String(size), source, '--out', output]);
}

const root = fileURLToPath(new URL('../', import.meta.url));
const target = join(root, 'public');

// An installed app can keep its original icon until the icon URL itself changes.
// Keep the manifest URL and app id stable, and keep serving the unversioned files.
function syncIconUrls() {
  const index = join(root, 'index.html');
  const manifest = join(target, 'manifest.webmanifest');
  const files = [
    [index, ['favicon.svg', 'apple-touch-icon.png']],
    [manifest, ['icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable-192.png', 'icons/icon-maskable-512.png']],
  ];
  const hash = createHash('sha256');
  for (const [, icons] of files) {
    for (const icon of icons) hash.update(readFileSync(join(target, icon)));
  }
  const version = hash.digest('hex').slice(0, 12);
  for (const [path, icons] of files) {
    const before = readFileSync(path, 'utf8');
    let after = before;
    for (const icon of icons) {
      const url = new RegExp(`"/${icon.replace('.', '\\.')}(?:\\?v=[a-f0-9]+)?"`);
      if (!url.test(after)) throw new Error(`Missing /${icon} in ${path}`);
      after = after.replace(url, `"/${icon}?v=${version}"`);
    }
    if (after !== before) writeFileSync(path, after);
  }
  console.log('Web icon version', version);
}

if (syncOnly) {
  syncIconUrls();
  process.exit(0);
}

const server = await createServer({
  root, configFile: false, server: { middlewareMode: true, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: true },
});
const stage = mkdtempSync(join(tmpdir(), 'wd-icons-'));
try {
  const { BrandIcon } = await server.ssrLoadModule('/src/components/brand/BrandIcon.tsx');
  mkdirSync(join(stage, 'icons'));
  const outputs = [];
  for (const [variant, stem] of [['web', 'favicon'], ['maskable', 'icon-maskable'], ['touch', 'apple-touch-icon']]) {
    const svg = renderToStaticMarkup(createElement(BrandIcon, { variant }));
    const source = join(stage, stem + '.svg');
    writeFileSync(source, svg + '\n');
    if (variant !== 'touch') outputs.push(stem + '.svg');
    for (const size of variant === 'touch' ? [180] : [192, 512]) {
      const path = variant === 'touch' ? stem + '.png' : `icons/${variant === 'web' ? 'icon' : stem}-${size}.png`;
      png(source, join(stage, path), size);
      outputs.push(path);
    }
  }
  if (kit) {
    const { Rabbit } = await server.ssrLoadModule('/src/components/brand/Rabbit.tsx');
    const { BalloonRide } = await server.ssrLoadModule('/src/components/brand/BalloonRide.tsx');
    mkdirSync(kit);
    mkdirSync(join(kit, 'icons'));
    copyFileSync(join(root, 'scripts/mascot-preview.html'), join(kit, 'index.html'));
    for (const path of outputs) copyFileSync(join(stage, path), join(kit, 'icons', path.split('/').at(-1)));
    png(join(stage, 'favicon.svg'), join(kit, 'icons', 'icon-1024.png'), 1024);
    for (const scene of ['wave', 'up', 'jump', 'cold', 'cheer']) {
      const art = scene === 'up' ? createElement(BalloonRide) : createElement(Rabbit, { scene });
      const viewBox = scene === 'up' ? '190 -1 216 216' : '-99 -89 180 180';
      const svg = createElement('svg', { xmlns: 'http://www.w3.org/2000/svg', width: 1024, height: 1024, viewBox }, art);
      const source = join(kit, scene + '.svg');
      writeFileSync(source, renderToStaticMarkup(svg) + '\n');
      png(source, join(kit, scene + '.png'), 1024);
    }
    console.log('Exported to', kit);
  } else {
    for (const path of outputs) copyFileSync(join(stage, path), join(target, path));
    syncIconUrls();
    console.log('Updated', outputs.join(', '));
  }
} finally {
  await server.close();
  rmSync(stage, { recursive: true, force: true });
}
