/**
 * StatsOverlay — Toggleable on-screen readout of FPS, draw calls, triangles, heap, tile count.
 * Toggled with F3 key.
 */
import * as THREE from 'three';

export class StatsOverlay {
  private renderer: THREE.WebGLRenderer;
  private panel: HTMLDivElement;
  private lines: Record<string, HTMLSpanElement> = {};
  private visible = false;
  private frameTimes: number[] = [];
  private lastTime = performance.now();

  constructor(renderer: THREE.WebGLRenderer, _canvas: HTMLCanvasElement) {
    this.renderer = renderer;

    this.panel = document.createElement('div');
    this.panel.id = 'stats-overlay';
    Object.assign(this.panel.style, {
      position: 'fixed',
      top: '8px',
      left: '8px',
      padding: '8px 12px',
      background: 'rgba(0,0,0,0.75)',
      color: '#0f0',
      fontFamily: 'monospace',
      fontSize: '12px',
      lineHeight: '1.6',
      borderRadius: '4px',
      pointerEvents: 'none',
      zIndex: '9999',
      display: 'none',
    } satisfies Partial<CSSStyleDeclaration>);

    const fields = ['FPS', 'Draw Calls', 'Triangles', 'Heap (MB)', 'Tiles'];
    for (const name of fields) {
      const row = document.createElement('div');
      const label = document.createElement('span');
      label.textContent = `${name}: `;
      label.style.color = '#888';
      const value = document.createElement('span');
      value.textContent = '—';
      row.appendChild(label);
      row.appendChild(value);
      this.panel.appendChild(row);
      this.lines[name] = value;
    }

    document.body.appendChild(this.panel);

    window.addEventListener('keydown', (e) => {
      if (e.code === 'F3') {
        e.preventDefault();
        this.visible = !this.visible;
        this.panel.style.display = this.visible ? 'block' : 'none';
      }
    });
  }

  update(tileCount = 0): void {
    if (!this.visible) return;

    const now = performance.now();
    this.frameTimes.push(now - this.lastTime);
    this.lastTime = now;
    if (this.frameTimes.length > 60) this.frameTimes.shift();

    const avgFrame = this.frameTimes.reduce((a, b) => a + b, 0) / this.frameTimes.length;
    const fps = avgFrame > 0 ? Math.round(1000 / avgFrame) : 0;
    const info = this.renderer.info;
    const mem = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;

    this.lines['FPS'].textContent = String(fps);
    this.lines['Draw Calls'].textContent = String(info.render.calls);
    this.lines['Triangles'].textContent = info.render.triangles.toLocaleString();
    this.lines['Heap (MB)'].textContent = mem
      ? (mem.usedJSHeapSize / 1048576).toFixed(1)
      : 'N/A';
    this.lines['Tiles'].textContent = String(tileCount);
  }
}
