import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

const proxy = {
  '/mini-app/': {
    target: process.env.PAPILIO_MINIAPP_ORIGIN ?? 'http://127.0.0.1:5174',
  },
  '/api': {
    target: process.env.PAPILIO_API_ORIGIN ?? 'http://127.0.0.1:8080',
    rewrite: (path: string) => path.replace(/^\/api(?=\/|$)/, ''),
  },
}

export default defineConfig({
  plugins: [vue()],
  optimizeDeps: {
    // Discover lazy editor dependencies before sign-in so Vite never reloads the authenticated screen.
    include: [
      '@codemirror/commands',
      '@codemirror/lang-markdown',
      '@codemirror/language',
      '@codemirror/state',
      '@codemirror/view',
      'lottie-web/build/player/lottie_light.min.js',
      'markdown-it',
    ],
  },
  server: { proxy },
  preview: { proxy },
})
