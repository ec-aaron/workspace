/*! coi-serviceworker — MIT License — https://github.com/nickytonline/coi-serviceworker */
// Service worker that adds Cross-Origin headers to every response
// so SharedArrayBuffer is available when the host cannot set them.

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', () => self.clients.claim());

self.addEventListener('fetch', (event) => {
  event.respondWith(
    fetch(event.request)
      .then((response) => {
        if (response.status === 0) return response;
        const headers = new Headers(response.headers);
        headers.set('Cross-Origin-Embedder-Policy', 'require-corp');
        headers.set('Cross-Origin-Opener-Policy', 'same-origin');
        return new Response(response.body, {
          status: response.status,
          statusText: response.statusText,
          headers,
        });
      })
      .catch(() => new Response('Network error', { status: 503 })),
  );
});
