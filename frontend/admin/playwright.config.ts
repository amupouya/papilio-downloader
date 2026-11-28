import { defineConfig } from '@playwright/test'

const url = 'http://127.0.0.1:4179'
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE

export default defineConfig({
  testDir: './tests',
  testIgnore: process.env.PAPILIO_LIVE_E2E === '1' ? [] : '**/*.live.spec.ts',
  use: {
    baseURL: url,
    launchOptions: executablePath ? { executablePath } : {},
  },
  webServer: {
    command: 'pnpm exec vite build && pnpm exec vite preview --host 127.0.0.1 --port 4179 --strictPort',
    url,
  },
})
