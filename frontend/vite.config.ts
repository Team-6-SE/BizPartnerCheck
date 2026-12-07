/// <reference types="vitest/config" />
import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname, './src'),
    },
  },
    server: {
    // During development, API calls go to the FastAPI backend on port 8000.
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
  build: {
    // three.js (the glass cube of the landing page) is one chunk of about 500 kB (130 kB gzip). It is
    // loaded only when the landing page shows, so it does not slow down the app (docs/landing-page.md).
    chunkSizeWarningLimit: 520,
  },
  test: {
    // Unit tests next to the code (*.test.ts). The Playwright tests in e2e/ run separately.
    include: ['src/**/*.test.{ts,tsx}'],
    // Tests expect the English texts, whatever the language of the machine.
    setupFiles: ['src/test-setup.ts'],
  },
})