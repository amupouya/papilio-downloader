import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

const proxy = {
  '^/api/telegram/': {
    target: process.env.PAPILIO_API_ORIGIN ?? 'http://127.0.0.1:8080',
    rewrite: (path: string) => path.replace(/^\/api/, ''),
  },
}

export default defineConfig({
  base: '/mini-app/',
  plugins: [vue()],
  server: { port: 5174, proxy },
  preview: { proxy },
})
