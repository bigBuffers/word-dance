// Local API traffic goes only to the Unix socket created for this launch. Port 8000
// may be an unrelated personal site, even when the developer backend is stopped.
import { createHash } from 'node:crypto';
import { lstatSync, readFileSync } from 'node:fs';
import { fileURLToPath, URL } from 'node:url';
import react from '@vitejs/plugin-react';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import type { Plugin, ProxyOptions } from 'vite';
import { defineConfig } from 'vitest/config';
import { StartupScreen } from './src/startup/StartupScreen.tsx';

function localProxy() {
  const path = process.env.DEV_API_SOCKET;
  const initial = path ? lstatSync(path) : undefined;
  const proxy: ProxyOptions = {
    // No TCP fallback, including for a Vite process orphaned by a crashed launcher.
    target: { protocol: 'http:', host: '127.0.0.1', port: 1, socketPath: path },
    changeOrigin: false,
    bypass() {
      if (!path || !initial?.isSocket()) return false;
      const current = lstatSync(path, { throwIfNoEntry: false });
      if (!current?.isSocket() || current.dev !== initial.dev || current.ino !== initial.ino) return false;
    },
  };
  return { '^/(api|media)(/|$)': proxy };
}

function listen(defaultPort: number) {
  return { host: '127.0.0.1', port: Number(process.env.DEV_WEB_PORT ?? defaultPort), strictPort: true };
}

// Follow static imports, including CSS and fonts, but never the router's full
// dynamic import table. The offline view may itself be a lazy component.
function offlineShell(): Plugin {
  return {
    name: 'word-dance-offline-shell',
    apply: 'build',
    enforce: 'post',
    generateBundle: {
      order: 'post',
      handler(_, bundle) {
        const paths = new Set<string>();
        function include(file: string) {
          if (paths.has(file)) return;
          const item = bundle[file];
          if (!item || !/^assets\/[\w.-]+-[\w-]{6,64}\.(?:js|css|woff2?|png|svg)$/.test(file)) {
            throw new Error('Invalid shell dependency: ' + file);
          }
          paths.add(file);
          if (item.type === 'chunk') item.imports.forEach(include);
          item.viteMetadata?.importedCss.forEach(include);
          item.viteMetadata?.importedAssets.forEach(include);
        }
        const index = bundle['index.html'];
        if (!index || index.type !== 'asset') this.error('Missing shell HTML');
        const html = Buffer.from(index.source).toString('utf8');
        for (const match of html.matchAll(/(?:src|href)="\/(assets\/[^"]+)"/g)) include(match[1]);
        for (const item of Object.values(bundle)) {
          if (item.type === 'chunk' && item.moduleIds.some((id) => id.endsWith('/src/study/LocalStudy.tsx'))) include(item.fileName);
        }
        if (![...paths].some((file) => /^assets\/index-.*\.js$/.test(file))) this.error('Missing shell script');
        const files = ['index.html', ...[...paths].sort()].map((file) => {
          const item = bundle[file];
          const digest = createHash('sha256').update(item.type === 'chunk' ? item.code : item.source).digest('base64');
          return [file === 'index.html' ? '/' : '/' + file, 'sha256-' + digest];
        });
        const worker = readFileSync(new URL('./src/pwa/shell-worker.js', import.meta.url), 'utf8');
        const version = createHash('sha256').update(JSON.stringify(files)).update(worker).digest('hex').slice(0, 24);
        this.emitFile({ type: 'asset', fileName: 'sw.js',
          source: `const VERSION = '${version}';\nconst FILES = new Map(${JSON.stringify(files)});\n` + worker });
      },
    },
  };
}

export default defineConfig(({ command }) => {
  const local = command === 'serve' && !process.env.VITEST;
  if (local && !process.env.DEV_API_SOCKET) {
    throw new Error('请从仓库根目录运行 make dev 或 scripts/dev.sh --preview，使用隔离开发库。');
  }
  const routes = local ? localProxy() : undefined;
  return {
    base: '/',
    plugins: [
      react(),
      offlineShell(),
      {
        // First paint is self-contained, even before the entry bundle has downloaded.
        name: 'word-dance-startup',
        transformIndexHtml(html) {
          const css = readFileSync(new URL('./src/startup/startup.css', import.meta.url), 'utf8');
          const screen = renderToStaticMarkup(createElement(StartupScreen), { identifierPrefix: 'startup' });
          // A stylesheet in <head> blocks even the fully inlined splash. Keep
          // the entry styles in order, immediately after the initial screen.
          const entryStyles = /<link rel="stylesheet"[^>]*>/g;
          const styles = html.match(entryStyles) ?? [];
          return html.replace(entryStyles, '')
            .replace('<!-- startup-style -->', () => `<style>\n${css}</style>`)
            .replace('<!-- startup-screen -->', () => screen)
            .replace('</body>', () => `${styles.join('\n    ')}\n  </body>`);
        },
      },
      local && {
        name: 'word-dance-local-badge',
        transformIndexHtml: () => [{
          tag: 'span',
          attrs: {
            style: 'position:fixed;top:0;left:0;z-index:9999;pointer-events:none;background:#774510;color:white;padding:2px 7px;font:12px system-ui;border-radius:0 0 6px 0',
          },
          children: '本地开发',
          injectTo: 'body' as const,
        }],
      },
    ],
    resolve: {
      alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
    },
    ...(local ? {
      server: { ...listen(5173), proxy: routes },
      preview: { ...listen(4173), proxy: routes },
      envDir: false,
    } : {}),
    build: {
      outDir: 'dist',
      emptyOutDir: true,
      sourcemap: false,
      // Hashed assets live under dist/assets and are mounted immutable by FastAPI (FRONTEND §1).
      assetsDir: 'assets',
      // Keep the shared, lazy card UI together. Otherwise a cold tap has to
      // load ~20 tiny chunks in successive waves on a phone connection.
      rolldownOptions: {
        output: {
          codeSplitting: {
            includeDependenciesRecursively: false,
            groups: [
              { name: 'study-card', test: /\/src\/components\/(study|word)\// },
              // queue is also used by the offline entry and auth outbox. Grouping
              // it with lazy UI modules creates a cycle during initialisation.
              { name: 'study-tools', test: /\/src\/(study\/(media|streak)|media\/pictures|hooks\/use(Speech|FitWord|LargeWords|TapLock|Keyboard|BottomBarOffset)|utils\/(pos|highlight)|components\/ui\/ConfirmDialog)\./ },
            ],
          },
        },
      },
    },
    test: {
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.ts'],
      include: ['src/**/*.test.{ts,tsx}'],
      css: false,
      clearMocks: true,
      restoreMocks: true,
    },
  };
});
