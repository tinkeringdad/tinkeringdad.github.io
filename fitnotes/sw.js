// Lets the page install as an app, and always asks the site for the newest
// version of its own files so updates show up on the next open.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  e.respondWith(fetch(url.href, { cache: "no-cache", credentials: "same-origin" }).catch(() => fetch(e.request)));
});
