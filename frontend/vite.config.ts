import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const BACKEND_URL = process.env.CLIPSTWITCH_BACKEND_URL ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    port: 5173,
    // The backend serves the API and the fonts; the dev server forwards those calls to it.
    proxy: {
      '/api': BACKEND_URL,
      '/assets/fonts': BACKEND_URL,
    },
  },
  test: {
    environment: 'jsdom',
  },
})
