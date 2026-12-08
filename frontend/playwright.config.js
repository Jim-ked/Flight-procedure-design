import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  workers: 1,
  retries: 0,
  use: {
    baseURL: process.env.FPD_UI_URL || 'http://127.0.0.1:5173',
    channel: 'msedge',
    headless: true,
    viewport: { width: 1280, height: 640 },
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
})
