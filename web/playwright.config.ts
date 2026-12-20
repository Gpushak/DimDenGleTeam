import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests/browser',
  use: { baseURL: 'http://127.0.0.1:15173', viewport: { width: 1440, height: 900 } },
  webServer: [
    { command: 'python ../scripts/test_server.py', url: 'http://127.0.0.1:18000/health' },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 15173 --strictPort',
      url: 'http://127.0.0.1:15173',
      env: { VITE_API_BASE_URL: 'http://127.0.0.1:18000' },
    },
  ],
})
