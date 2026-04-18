import { defineConfig } from 'vite';
import wasm from 'vite-plugin-wasm';
import topLevelAwait from 'vite-plugin-top-level-await';
import path from 'path';

export default defineConfig({
  plugins: [wasm(), topLevelAwait()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  assetsInclude: ['**/*.bin', '**/*.ktx2', '**/*.glb'],
  server: {
    host: '0.0.0.0',
  },
  build: {
    target: 'esnext',
  },
  worker: {
    format: 'es',
  },
});
