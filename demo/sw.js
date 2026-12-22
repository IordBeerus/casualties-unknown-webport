// Service worker for the demo copy (Beta Build).
// It serves the demo HTML file at a real URL (scope + "demo.html") by streaming
// the split parts from the repo. The demo HTML file itself is not changed.

self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (event) { event.waitUntil(self.clients.claim()); });

self.addEventListener("fetch", function (event) {
  var url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname !== new URL("demo.html", self.registration.scope).pathname) return;
  event.respondWith(streamDemo());
});

async function streamDemo() {
  // The repo root is one folder above this service worker (demo/parts.json lists paths from the root).
  var root = new URL("../", self.registration.scope);
  var channel = new BroadcastChannel("casualties-demo-load");
  var info;
  try {
    var infoRes = await fetch(new URL("parts.json", self.registration.scope), { cache: "no-store" });
    if (!infoRes.ok) throw new Error("Could not read parts.json (HTTP " + infoRes.status + ").");
    info = await infoRes.json();
  } catch (error) {
    channel.postMessage({ error: error.message || String(error) });
    throw error;
  }
  var index = 0;
  var reader = null;
  var loaded = 0;
  var stream = new ReadableStream({
    pull: async function (controller) {
      try {
        for (;;) {
          if (reader) {
            var result = await reader.read();
            if (!result.done) {
              loaded += result.value.length;
              channel.postMessage({ loaded: loaded, size: info.size });
              controller.enqueue(result.value);
              return;
            }
            reader = null;
          }
          if (index >= info.parts.length) {
            channel.postMessage({ loaded: loaded, size: info.size, done: true });
            controller.close();
            return;
          }
          var partUrl = new URL(info.parts[index++], root);
          var res = await fetch(partUrl, { cache: "no-store" });
          if (!res.ok) throw new Error("Could not load " + partUrl.pathname + " (HTTP " + res.status + ").");
          reader = res.body.getReader();
        }
      } catch (error) {
        channel.postMessage({ error: error.message || String(error) });
        controller.error(error);
      }
    }
  });
  return new Response(stream, { headers: { "Content-Type": "text/html; charset=utf-8" } });
}
