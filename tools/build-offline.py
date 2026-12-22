"""Build the two complete offline single-file HTML pages.

Run from the repo root:  python tools/build-offline.py
Output goes to dist/ (not tracked by git):
  dist/casualties-unknown-offline.html             main game, everything inside
  dist/casualties-unknown-v5.1-demo-offline.html    demo (Beta Build), everything inside

Use "python tools/build-offline.py main" or "python tools/build-offline.py demo"
to build only one file.

Upload the files to the GitHub Releases page (tag offline-1). GitHub blocks a
single repo file over 100 MB, so the downloads live on the Releases page.
"""

import base64
import json
import os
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

DEMO_BLOB_HELPER = """  <script>
    // Offline single-file version of the demo. All game files are inside this page,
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


def data_uri(path, mime):
    with open(path, "rb") as f:
        return "data:%s;base64,%s" % (mime, base64.b64encode(f.read()).decode("ascii"))


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit("expected one copy of: " + old[:70])
    return text.replace(old, new)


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


def write_embedded_blocks(out, build_dir):
    for sid, name, mime in (
        ("embedded-loader", "WebGLBuild.loader.js", "text/javascript"),
        ("embedded-framework", "WebGLBuild.framework.js", "text/javascript"),
        ("embedded-wasm", "WebGLBuild.wasm", "application/wasm"),
    ):
        out.write(('<script type="text/plain" id="%s">' % sid).encode("ascii"))
        n = write_b64_file(out, os.path.join(build_dir, name))
        out.write(b"</script>\n")
        print(sid, "base64 bytes:", n, flush=True)


def write_embedded_data(out, parts_info_path):
    info = json.load(open(parts_info_path, "r", encoding="utf-8"))
    out.write(b'<script type="text/plain" id="embedded-data">')
    data_paths = [os.path.join(REPO, rel.replace("/", os.sep)) for rel in info["parts"]]
    total = write_b64_stream(out, data_paths)
    print("embedded-data base64 bytes:", total, flush=True)
    out.write(b"</script>\n")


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
    with open(out_path, "wb") as out:
        out.write(head.encode("utf-8"))
        write_embedded_blocks(out, os.path.join(REPO, "Build"))
        write_embedded_data(out, os.path.join(REPO, "Build", "WebGLBuild.data.parts.json"))
        out.write(tail.encode("utf-8"))
    print("main offline:", out_path, os.path.getsize(out_path), "bytes", flush=True)


def build_demo():
    """Build the demo offline file from demo/index.html, its TemplateData and its Build files."""
    demo = os.path.join(REPO, "demo")
    td = os.path.join(demo, "TemplateData")
    html = open(os.path.join(demo, "index.html"), "r", encoding="utf-8").read()

    # Put the icon, style, font, background, logo and character inside the page.
    css = open(os.path.join(td, "style.css"), "r", encoding="utf-8").read()
    css = replace_once(css, 'url("dos.ttf")', 'url("%s")' % data_uri(os.path.join(td, "dos.ttf"), "font/ttf"))
    css = replace_once(css, 'url("background.jpg")', 'url("%s")' % data_uri(os.path.join(td, "background.jpg"), "image/jpeg"))
    html = replace_once(
        html,
        '  <link rel="stylesheet" href="TemplateData/style.css">',
        "  <style>\n" + css.rstrip("\n") + "\n  </style>",
    )
    html = replace_once(
        html,
        '<link rel="icon" type="image/png" href="TemplateData/favicon.png">',
        '<link rel="icon" type="image/png" href="%s">' % data_uri(os.path.join(td, "favicon.png"), "image/png"),
    )
    html = replace_once(html, 'src="TemplateData/logo.png"', 'src="%s"' % data_uri(os.path.join(td, "logo.png"), "image/png"))
    html = replace_once(html, 'src="TemplateData/character.png"', 'src="%s"' % data_uri(os.path.join(td, "character.png"), "image/png"))

    # The offline page does not fetch the split data parts from the web.
    start = html.find("    // GitHub Pages rejects files over 100 MB.")
    end_marker = "    // End of data parts wrapper.\n\n"
    if start < 0 or html.count(end_marker) != 1:
        raise SystemExit("could not find the data parts wrapper in demo/index.html")
    end = html.find(end_marker)
    if end < start:
        raise SystemExit("could not find the end of the data parts wrapper in demo/index.html")
    html = html[:start] + html[end + len(end_marker):]

    # Use the embedded copies of the game files instead of web URLs.
    html = replace_once(html, '      dataUrl: "Build/WebGLBuild.data",', '      dataUrl: __embeddedBlob("embedded-data", "application/octet-stream"),')
    html = replace_once(html, '      frameworkUrl: "Build/WebGLBuild.framework.js",', '      frameworkUrl: __embeddedBlob("embedded-framework", "text/javascript"),')
    html = replace_once(html, '      codeUrl: "Build/WebGLBuild.wasm",', '      codeUrl: __embeddedBlob("embedded-wasm", "application/wasm"),')
    html = replace_once(html, '    script.src = "Build/WebGLBuild.loader.js";', '    script.src = __embeddedBlob("embedded-loader", "text/javascript");')

    # Catch errors while the embedded files are decoded.
    html = replace_once(
        html,
        "  <script>\n    var $ = function (id) { return document.getElementById(id); };",
        "  <script>\n  try {\n    var $ = function (id) { return document.getElementById(id); };",
    )
    html = replace_once(
        html,
        "    document.body.appendChild(script);\n  </script>",
        "    document.body.appendChild(script);\n  } catch (error) {\n    failed(error.message || String(error));\n  }\n  </script>",
    )

    # The embedded game files go in before the page script.
    at = html.find("  <script>\n  try {")
    if at < 0:
        raise SystemExit("could not find the page script in demo/index.html")

    out_path = os.path.join(OUT, "casualties-unknown-v5.1-demo-offline.html")
    with open(out_path, "wb") as out:
        out.write(html[:at].encode("utf-8"))
        write_embedded_blocks(out, os.path.join(demo, "Build"))
        write_embedded_data(out, os.path.join(demo, "Build", "WebGLBuild.data.parts.json"))
        out.write(DEMO_BLOB_HELPER.encode("utf-8"))
        out.write(html[at:].encode("utf-8"))
    print("demo offline:", out_path, os.path.getsize(out_path), "bytes", flush=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    if which in ("main", "both"):
        build_main()
    if which in ("demo", "both"):
        build_demo()
