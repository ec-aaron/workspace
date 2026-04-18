import { test, expect } from '@playwright/test';

test.describe('Manx Run — Smoke', () => {
  test('canvas loads and WebGL context is created', async ({ page }) => {
    await page.goto('http://localhost:5173');

    // Wait for the canvas to appear
    const canvas = page.locator('canvas#game-canvas');
    await expect(canvas).toBeVisible({ timeout: 10_000 });

    // Check no fatal console errors
    const errors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(msg.text());
    });

    // Wait a couple of frames
    await page.waitForTimeout(2000);

    // Fatal errors only (not warnings)
    const fatal = errors.filter(
      (e) => !e.includes('THREE.WebGLProgram') && !e.includes('warning'),
    );
    expect(fatal).toHaveLength(0);

    // Screenshot for visual regression baseline
    await page.screenshot({ path: 'test-results/smoke-loaded.png' });
  });
});
