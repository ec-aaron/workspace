import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  timeout: 60_000,
  retries: 0,
  use: {
    headless: true,
    viewport: { width: 1280, height: 720 },
    // Software GL for headless environments
    launchOptions: {
      args: [
        '--use-gl=swiftshader',
        '--no-sandbox',
        '--disable-gpu-compositing',
      ],
    },
  },
  webServer: {
    command: 'npm run dev --workspace=manx-run-client',
    port: 5173,
    reuseExistingServer: true,
  },
  reporter: 'html',
});
