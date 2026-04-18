/**
 * HUD — Heads-up display for drive mode.
 * Shows speed, gear hint, and current mode.
 */
export class HUD {
  private panel: HTMLDivElement;
  private speedEl: HTMLSpanElement;
  private modeEl: HTMLSpanElement;
  private container: HTMLDivElement;

  constructor() {
    this.container = document.createElement('div');
    this.container.id = 'hud';
    Object.assign(this.container.style, {
      position: 'fixed',
      bottom: '24px',
      right: '24px',
      pointerEvents: 'none',
      zIndex: '100',
      display: 'none',
    } as Partial<CSSStyleDeclaration>);

    this.panel = document.createElement('div');
    Object.assign(this.panel.style, {
      background: 'rgba(0,0,0,0.7)',
      borderRadius: '8px',
      padding: '12px 20px',
      fontFamily: 'monospace',
      color: '#0f0',
      minWidth: '160px',
    } as Partial<CSSStyleDeclaration>);

    const speedRow = document.createElement('div');
    speedRow.style.fontSize = '28px';
    speedRow.style.fontWeight = 'bold';
    this.speedEl = document.createElement('span');
    this.speedEl.textContent = '0';
    speedRow.appendChild(this.speedEl);
    const unit = document.createElement('span');
    unit.textContent = ' km/h';
    unit.style.fontSize = '14px';
    unit.style.color = '#888';
    speedRow.appendChild(unit);
    this.panel.appendChild(speedRow);

    this.modeEl = document.createElement('div');
    this.modeEl.style.fontSize = '12px';
    this.modeEl.style.color = '#888';
    this.modeEl.style.marginTop = '4px';
    this.modeEl.textContent = 'DRIVE';
    this.panel.appendChild(this.modeEl);

    this.container.appendChild(this.panel);
    document.body.appendChild(this.container);
  }

  show(): void {
    this.container.style.display = 'block';
  }

  hide(): void {
    this.container.style.display = 'none';
  }

  update(speedMs: number, mode: 'orbit' | 'drive'): void {
    const kmh = Math.abs(speedMs) * 3.6;
    this.speedEl.textContent = kmh.toFixed(0);
    this.modeEl.textContent = mode === 'drive' ? '🚗 DRIVE' : '👁 ORBIT';
  }
}
