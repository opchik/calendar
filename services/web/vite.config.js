import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

/**
 * SvelteKit 3: конфигурация передаётся в Vite-плагин (svelte.config.js больше не нужен).
 *
 * Сборка — в чистую статику (static/): приложение одноэкранное и работает
 * в браузере Telegram, поэтому готовые файлы раздаёт nginx из образа web.
 * prerender нужен, чтобы в index.html попал стартовый HTML и загрузился клиент;
 * router.resolution: 'client' — SvelteKit не ходит на сервер за маршрутами.
 */
export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapter({
        pages: 'static',
        assets: 'static',
        strict: false,
      }),
      // Source assets live in public/, the adapter writes the built site to static/.
      files: { assets: 'public' },
      paths: { relative: false },
      router: { resolution: 'client' },
      prerender: { entries: ['*'] },
    }),
  ],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8000',
      '/uploads': 'http://localhost:8000',
    },
  },
});
