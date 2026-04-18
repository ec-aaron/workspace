/**
 * Manx Run — Entry point
 * Initializes the app and kicks off the game loop.
 */
import { App } from './core/App';

async function main(): Promise<void> {
  const canvas = document.getElementById('game-canvas') as HTMLCanvasElement;
  if (!canvas) throw new Error('Canvas element #game-canvas not found');

  const loading = document.getElementById('loading');
  const app = new App(canvas);

  await app.init();

  if (loading) loading.classList.add('hidden');

  app.run();
}

main().catch((err) => {
  console.error('Manx Run failed to start:', err);
  const loading = document.getElementById('loading');
  if (loading) loading.textContent = `Fatal error: ${(err as Error).message}`;
});
