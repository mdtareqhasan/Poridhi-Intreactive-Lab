import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Vite injects `define`d env through import.meta; keep a plain literal fallback for dev.
const BACKEND = 'http://127.0.0.1:18081';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 15174,
    proxy: {
      '/api': { target: BACKEND, changeOrigin: true },
      '/ws': { target: BACKEND, ws: true, changeOrigin: true },
    },
  },
  build: { outDir: 'dist', sourcemap: false },
  test: {
    environment: 'jsdom',
    globals: true,
    include: ['src/**/*.test.ts', 'src/**/*.test.tsx'],
  },
});
