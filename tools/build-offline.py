"""Build the two complete offline single-file HTML pages.

Run from the repo root:  python tools/build-offline.py
Output goes to dist/ (not tracked by git):
  dist/casualties-unknown-offline.html             main game, everything inside
  dist/casualties-unknown-v5.1-demo-offline.html    demo copy, everything inside

Upload the files to the GitHub Releases page (tag offline-1). GitHub blocks a
single repo file over 100 MB, so the downloads live on the Releases page.
"""

import base64
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "dist")

# The demo page's __embeddedBlob helper is patched to drop the big base64 text
# nodes as soon as they are decoded. That frees memory on Chromebooks.
DEMO_BLOB_OLD = b"  var b64 = document.getElementById(id).textContent;"
DEMO_BLOB_NEW = (
    b"  var el = document.getElementById(id);\n"
    b"  var b64 = el.textContent;\n"
    b"  el.remove(); // free the base64 text after this"
)


def data_uri(path, mime):
    with open(path, "rb") as f:
        return "data:%s;base64,%s" % (mime, base64.b64encode(f.read()).decode("ascii"))


def write_b64_file(out, path, chunk=3 * 1024 * 1024):
    """Write the base64 of a file, no line breaks. Chunk size is a multiple of 3."""
    total = 0
    with open(path, "rb") as f:
        while True:
            buf = f.read(chunk)
            if not buf:
                break
            enc = base64.b64encode(buf)
            out.write(enc)
            total += len(enc)
    return total


def write_b64_stream(out, paths, chunk=3 * 1024 * 1024):
    """Write one continuous base64 stream for all files joined, no line breaks."""
    carry = b""
    total = 0
    for path in paths:
        with open(path, "rb") as f:
            while True:
                buf = f.read(chunk)
                if not buf:
                    break
                buf = carry + buf
                cut = len(buf) - (len(buf) % 3)
                if cut == 0:
                    carry = buf
                    continue
                enc = base64.b64encode(buf[:cut])
                carry = buf[cut:]
                out.write(enc)
                total += len(enc)
    if carry:
        enc = base64.b64encode(carry)
        out.write(enc)
        total += len(enc)
    return total


def build_main():
    head = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Casualties Unknown</title>
<link rel="icon" href="__FAVICON__">
<style>
  html, body { margin: 0; height: 100%; background: #000; overflow: hidden; }
  #game { position: fixed; inset: 0; }
  #unity-canvas { display: block; width: 100%; height: 100%; background: #000; }
  #loading { position: fixed; inset: 0; background: #000 url(__LOADING__) center / cover no-repeat; transition: opacity .6s; }
  @media (orientation: portrait) { #loading { background-image: url(__LOADING_TALL__); } }
  #bar { position: absolute; left: 20%; right: 20%; bottom: 5%; height: 10px; border: 2px solid #fff; padding: 2px; background: #000a; }
  #fill { height: 100%; width: 0; background: #fff; }
  #error { position: absolute; left: 0; right: 0; bottom: 10%; color: #fff; font: 16px monospace; text-align: center; white-space: pre-wrap; }
  #credit { position: absolute; right: 12px; top: 10px; color: #fff; font: 14px monospace; text-align: right; text-shadow: 1px 1px 2px #000; }
</style>
</head>
<body>
<div id="game"><canvas id="unity-canvas" tabindex="-1"></canvas></div>
<div id="loading"><div id="bar"><div id="fill"></div></div><div id="error"></div><div id="credit">Game by Orsoniks<br>Ported by That Milkdud</div></div>
<script>
  // Offline single-file version of the port. All game files are inside this page,
  // so it runs with no internet connection. Save this file and open it in a browser.
  function __embeddedBlob(id, type) {
    var el = document.getElementById(id);
    var b64 = el.textContent;
    el.remove(); // free the base64 text after this
    var parts = [];
    var CH = 4194304;
    for (var i = 0; i < b64.length; i += CH) {
      var bin = atob(b64.substring(i, i + CH));
      var bytes = new Uint8Array(bin.length);
      for (var j = 0; j < bin.length; j++) bytes[j] = bin.charCodeAt(j);
      parts.push(bytes);
    }
    return URL.createObjectURL(new Blob(parts, { type: type }));
  }
</script>
"""
    head = head.replace("__FAVICON__", data_uri(os.path.join(REPO, "TemplateData", "favicon.png"), "image/png"))
    head = head.replace("__LOADING_TALL__", data_uri(os.path.join(REPO, "TemplateData", "loading-tall.jpg"), "image/jpeg"))
    head = head.replace("__LOADING__", data_uri(os.path.join(REPO, "TemplateData", "loading.jpg"), "image/jpeg"))

    tail = """<script>
  var canvas = document.querySelector("#unity-canvas");
  var loading = document.querySelector("#loading");
  function fail(message) { document.querySelector("#error").textContent = "Could not load the game.\\n" + message; }
  try {
    var loaderUrl = __embeddedBlob("embedded-loader", "text/javascript");
    var config = {
      dataUrl: __embeddedBlob("embedded-data", "application/octet-stream"),
      frameworkUrl: __embeddedBlob("embedded-framework", "text/javascript"),
      codeUrl: __embeddedBlob("embedded-wasm", "application/wasm"),
      streamingAssetsUrl: "StreamingAssets",
      companyName: "Orsoniks",
      productName: "CasualtiesUnknown",
      productVersion: "1.0",
    };
    var script = document.createElement("script");
    script.src = loaderUrl;
    script.onload = function () {
      createUnityInstance(canvas, config, function (progress) {
        document.querySelector("#fill").style.width = 100 * progress + "%";
      }).then(function () {
        loading.style.opacity = 0;
        setTimeout(function () { loading.remove(); canvas.focus(); }, 600);
      }).catch(fail);
    };
    script.onerror = function () { fail("The game code could not start."); };
    document.body.appendChild(script);
  } catch (error) {
    fail(error.message || String(error));
  }
</script>
</body>
</html>
"""
    out_path = os.path.join(OUT, "casualties-unknown-offline.html")
    parts_info_path = os.path.join(REPO, "Build", "WebGLBuild.data.parts.json")
    import json
    info = json.load(open(parts_info_path, "r", encoding="utf-8"))
    with open(out_path, "wb") as out:
        out.write(head.encode("utf-8"))
        for sid, path, mime in (
            ("embedded-loader", os.path.join(REPO, "Build", "WebGLBuild.loader.js"), "text/javascript"),
            ("embedded-framework", os.path.join(REPO, "Build", "WebGLBuild.framework.js"), "text/javascript"),
            ("embedded-wasm", os.path.join(REPO, "Build", "WebGLBuild.wasm"), "application/wasm"),
        ):
            out.write(('<script type="text/plain" id="%s">' % sid).encode("ascii"))
            n = write_b64_file(out, path)
            out.write(b"</script>\n")
            print(sid, "base64 bytes:", n, flush=True)
        out.write(b'<script type="text/plain" id="embedded-data">')
        data_paths = [os.path.join(REPO, rel.replace("/", os.sep)) for rel in info["parts"]]
        total = write_b64_stream(out, data_paths)
        print("embedded-data base64 bytes:", total, flush=True)
        out.write(b"</script>\n")
        out.write(tail.encode("utf-8"))
    print("main offline:", out_path, os.path.getsize(out_path), "bytes", flush=True)


def fullscreen_snippet():
    """Read the full-window snippet from the single-file demo page (one source)."""
    src = open(os.path.join(REPO, "casualties-unknown-v5.1-demo.html"), "r", encoding="utf-8").read()
    m = re.search(r'var FULLSCREEN = \[(.*?)\]\.join\("\\n"\);', src, re.S)
    if not m:
        raise SystemExit("could not find the FULLSCREEN snippet in casualties-unknown-v5.1-demo.html")
    lines = []
    for line in m.group(1).strip().splitlines():
        line = line.strip().rstrip(",")
        pieces = re.findall(r'"((?:[^"\\]|\\.)*)"', line)
        if not pieces:
            raise SystemExit("could not parse FULLSCREEN line: " + line)
        lines.append("".join(json.loads('"%s"' % p) for p in pieces))
    return ("\n".join(lines)).encode("utf-8")


def build_demo():
    parts_dir = os.path.join(REPO, "demo", "parts")
    full = fullscreen_snippet()
    body_close = b"</body>"
    out_path = os.path.join(OUT, "casualties-unknown-v5.1-demo-offline.html")
    with open(out_path, "wb") as out:
        # The __embeddedBlob helper sits near the start of part 0 (about 747 KB in).
        # Patch it while copying.
        with open(os.path.join(parts_dir, "demo.html.part0"), "rb") as f:
            head = f.read(1024 * 1024)
            if head.count(DEMO_BLOB_OLD) != 1:
                raise SystemExit("could not find the __embeddedBlob helper in demo.html.part0")
            out.write(head.replace(DEMO_BLOB_OLD, DEMO_BLOB_NEW))
            while True:
                buf = f.read(8 * 1024 * 1024)
                if not buf:
                    break
                out.write(buf)
        for i in (1, 2, 3):
            with open(os.path.join(parts_dir, "demo.html.part%d" % i), "rb") as f:
                while True:
                    buf = f.read(8 * 1024 * 1024)
                    if not buf:
                        break
                    out.write(buf)
        with open(os.path.join(parts_dir, "demo.html.part4"), "rb") as f:
            last = f.read()
        at = last.rfind(body_close)
        if at < 0:
            raise SystemExit("no </body> in last part")
        out.write(last[:at])
        out.write(full)
        out.write(last[at:])
        print("fullscreen inserted at last part offset", at, flush=True)
    print("demo offline:", out_path, os.path.getsize(out_path), "bytes", flush=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    if which in ("main", "both"):
        build_main()
    if which in ("demo", "both"):
        build_demo()
