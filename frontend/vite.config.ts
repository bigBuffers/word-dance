// Local API traffic goes only to the Unix socket created for this launch. Port 8000
// may be an unrelated personal site, even when the developer backend is stopped.
import { lstatSync } from 'node:fs';
import { fileURLToPath, URL } from 'node:url';
import react from '@vitejs/plugin-react';
import type { ProxyOptions } from 'vite';
import { defineConfig } from 'vitest/config';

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
