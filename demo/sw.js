// Service worker for the demo copy (Beta Build).
// It serves the demo HTML file at a real URL (scope + "demo.html") by streaming
// the split parts from the repo. One change is made on the way: a style and a
// script are added at the end of the demo page so the game fills the whole window.

self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (event) { event.waitUntil(self.clients.claim()); });

self.addEventListener("fetch", function (event) {
  var url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname !== new URL("demo.html", self.registration.scope).pathname) return;
  event.respondWith(streamDemo());
});

// The demo shows the game in a 960x600 box in the middle of the page.
// This style and script make the canvas fill the whole window.
var FULLSCREEN = [
  "<style>",
  "  html, body { width: 100%; height: 100%; background: #000 !important; overflow: hidden; }",
  "  #unity-container { position: fixed !important; inset: 0 !important; left: 0 !important; top: 0 !important; width: 100% !important; height: 100% !important; transform: none !important; }",
  "  #unity-canvas { display: block; width: 100% !important; height: 100% !important; background: #000; }",
  "  #unity-footer { position: fixed !important; right: 10px; bottom: 10px; z-index: 5; width: auto; height: auto; }",
  "  #unity-fullscreen-button { float: none !important; }",
  "</style>",
  "<script>",
  "  (function () {",
  "    var canvas = document.querySelector('#unity-canvas');",
  "    function fillCanvas() {",
  "      canvas.style.setProperty('width', '100%', 'important');",
  "      canvas.style.setProperty('height', '100%', 'important');",
  "    }",
  "    fillCanvas();",
  "    window.addEventListener('resize', fillCanvas);",
  "  })();",
  "<" + "/script>"
].join("\n");

function bytesOf(text) {
  var out = new Uint8Array(text.length);
  for (var i = 0; i < text.length; i++) out[i] = text.charCodeAt(i);
  return out;
}
function findLastBytes(hay, needle) {
  outer: for (var i = hay.length - needle.length; i >= 0; i--) {
    for (var j = 0; j < needle.length; j++) if (hay[i + j] !== needle[j]) continue outer;
    return i;
  }
  return -1;
}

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
  var fullBytes = bytesOf(FULLSCREEN);
  var bodyClose = bytesOf("</body>");
  var total = info.size + fullBytes.length;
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
              channel.postMessage({ loaded: loaded, size: total });
              controller.enqueue(result.value);
              return;
            }
            reader = null;
          }
          if (index >= info.parts.length) {
            channel.postMessage({ loaded: loaded, size: total, done: true });
            controller.close();
            return;
          }
          var isLast = index === info.parts.length - 1;
          var partUrl = new URL(info.parts[index++], root);
          var res = await fetch(partUrl, { cache: "no-store" });
          if (!res.ok) throw new Error("Could not load " + partUrl.pathname + " (HTTP " + res.status + ").");
          if (!isLast) {
            reader = res.body.getReader();
            continue;
          }
          // Last part: add the full-screen style and script just before </body>.
          var buf = new Uint8Array(await res.arrayBuffer());
          var at = findLastBytes(buf, bodyClose);
          if (at < 0) throw new Error("Could not prepare the demo file.");
          loaded += buf.length + fullBytes.length;
          controller.enqueue(buf.subarray(0, at));
          controller.enqueue(fullBytes);
          controller.enqueue(buf.subarray(at));
          channel.postMessage({ loaded: loaded, size: total });
        }
      } catch (error) {
        channel.postMessage({ error: error.message || String(error) });
        controller.error(error);
      }
    }
  });
  return new Response(stream, { headers: { "Content-Type": "text/html; charset=utf-8" } });
}
