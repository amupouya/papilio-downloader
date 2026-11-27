import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

const proxy = {
  '/api': {
    target: process.env.PAPILIO_API_ORIGIN ?? 'http://127.0.0.1:8080',
    rewrite: (path: string) => path.replace(/^\/api(?=\/|$)/, ''),
  },
}

export default defineConfig(({ mode }) => ({
  plugins: [vue()],
  cacheDir: mode === 'test' ? 'node_modules/.vite-test' : 'node_modules/.vite',
  optimizeDeps: { include: ['lottie-web/build/player/lottie_light.min.js'] },
  server: { proxy },
  preview: { proxy },
}))
