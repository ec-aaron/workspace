/*! coi-serviceworker v0.1.7 — MIT License — https://github.com/nickytonline/coi-serviceworker */
// Simplified shim: injects COOP/COEP headers via service worker when the host
// doesn't set them. Required for SharedArrayBuffer (Rapier physics worker).
(function () {
  if (typeof window === 'undefined') return;

  if (window.crossOriginIsolated) return; // already isolated, nothing to do

  const swName = 'coi-sw.js';
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register(swName).then(
      (reg) => {
        console.log('[COI] Service worker registered:', reg.scope);
        if (reg.active && !window.crossOriginIsolated) {
          window.location.reload();
        }
      },
      (err) => console.warn('[COI] SW registration failed:', err),
    );
  }
})();
