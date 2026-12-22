# Casualties: Unknown — Web port

![Casualties: Unknown](TemplateData/loading.jpg)

Casualties: Unknown is a hard cave-exploration survival game by **Orsoniks**, published by Oro Interactive.
You are a test subject made from animal and human DNA.
Your captors send you into a hostile alien cave to find lost cargo.
You must explore, loot, craft, and keep your body alive while you go deeper.

> **Play online:** https://iordbeerus.github.io/casualties-unknown-webport/
>
> **Demo (Beta Build):** https://iordbeerus.github.io/casualties-unknown-webport/demo/
>
> **Single-file page:** [`casualties-unknown.html`](casualties-unknown.html) — one HTML file you can save and open.
>
> **Demo single-file page:** [`casualties-unknown-v5.1-demo.html`](casualties-unknown-v5.1-demo.html) — the same idea for the demo copy.
>
> **Offline download, main game:** [`casualties-unknown-offline.html`](https://github.com/IordBeerus/casualties-unknown-webport/releases/download/offline-1/casualties-unknown-offline.html) (385 MB) — the whole main game in one HTML file. Needs no internet.
>
> **Offline download, demo:** [`casualties-unknown-v5.1-demo-offline.html`](https://github.com/IordBeerus/casualties-unknown-webport/releases/download/offline-1/casualties-unknown-v5.1-demo-offline.html) (296 MB) — the whole demo in one HTML file. Needs no internet.

The small single-file pages load the game files from this repo on GitHub Pages, so they need an internet connection.
The offline downloads have every game file inside the HTML, so they run with no internet connection. Download the file, then open it from your Downloads folder.

**On a Chromebook:** HTML files opened from the Google Drive folder often do not run. Google Drive also shows HTML as text. Use the online links above in Chrome, or download an offline file to **Files → Downloads** and open it from there.

This repo is an unofficial WebGL port of the game. It runs in a web browser and needs no install.

## Credits

- **Game:** Orsoniks — [Steam page](https://store.steampowered.com/app/4576490/Casualties_Unknown/)
- **Publisher:** Oro Interactive
- **Web port:** That Milkdud

## How to play

1. Open the link above in a modern desktop browser. WebGL 2 is required.
2. Click the game so it has keyboard focus.
3. The game loads a large data file, so the first load can take a short time. A loading bar shows the progress.
4. Start with **Basic Training** on the main menu.

### Your goal

- Go down through the cave layers, one layer at a time.
- Find the lost cargo at the bottom.
- Survive. Every wound, broken bone, and infection can kill you.

### Tips for your first run

- Do the **Basic Training** course, then the **First Aid** course when you unlock it.
- Bandage every wound early. Open the health panel to check your body.
- Craft a canteen and bags for supplies before you go down.
- Explore sideways before you go deeper.
- Look at the ground and the water. Many dangers do not look dangerous.

### Controls

| Action | Key |
| --- | --- |
| Move | `A` / `D` |
| Climb up, use a jetpack | `W` |
| Crouch, climb down | `S` |
| Jump | `Space` |
| Swing your item (attack, dig, use) | Left mouse button |
| Use items in the inventory, cancel | Right mouse button |
| Throw or drop an item | `T` |
| Switch hands | `Q` |
| Go limp (ragdoll) | `X` |
| Health panel | `R` |
| Crafting menu | `C` |
| Inventory | `Tab` |
| Favourite an item | `F` |
| Customize an item | `N` |
| Show labels on nearby items | Hold `Left Ctrl` |
| Game speed (normal, fast, super fast) | `1` / `2` / `3` |
| Pause, or close the open menu | `Esc` |

The game needs a keyboard and a mouse. It has no official controller support.

## About this repo

The game is a Unity WebGL build.

| Path | What it is |
| --- | --- |
| `index.html` | The page that starts the game |
| `Build/WebGLBuild.wasm` | The game code |
| `Build/WebGLBuild.data` | The game data |
| `Build/WebGLBuild.data.part0` – `part2` | The data file, split into 3 parts |
| `Build/WebGLBuild.data.parts.json` | List of the data parts and the total size |
| `Build/WebGLBuild.loader.js`, `Build/WebGLBuild.framework.js` | The Unity loader and support code |
| `TemplateData/` | Loading images and the icon |
| `casualties-unknown.html` | Single-file page. It has the page code inside and loads the game files from this repo |
| `casualties-unknown-v5.1-demo.html` | Single-file page for the demo. It has the page code inside and loads the demo files from this repo |
| `demo/index.html` | The page that starts the demo (Beta Build) |
| `demo/Build/` | Demo game files: loader, wasm, framework, and the data file split into 3 parts listed in `WebGLBuild.data.parts.json` |
| `demo/TemplateData/` | Demo loading screen images, font, style and icon |
| `tools/build-offline.py` | Builds the two offline single-file HTML pages into `dist/` |

### Offline single-file downloads

The main game offline file and the demo offline file contain the entire game in one HTML file each.
They are on the [Releases page](https://github.com/IordBeerus/casualties-unknown-webport/releases/tag/offline-1), because GitHub blocks a single repo file over 100 MB, and release files can be larger.

To rebuild both files from the repo files, run `python tools/build-offline.py` from the repo root.
It writes the two files into `dist/` (not tracked by git).
The main game offline file is built from `Build/` and `TemplateData/`.
The demo offline file is built from `demo/index.html`, `demo/Build/` and `demo/TemplateData/`.
After a rebuild, upload the two files to the Releases page (tag `offline-1`).

### Why the data file is split

The main game data file is 238 MB. The demo data file is 182 MB.
GitHub blocks files over 100 MB, and GitHub Pages cannot serve Git LFS files.
So each data file is split into 3 parts under 80 MB.
`index.html`, `casualties-unknown.html`, `demo/index.html` and `casualties-unknown-v5.1-demo.html` join the parts into one stream when Unity asks for the data file.
The loading bar counts the bytes of all parts together.

If you change a game build, run `split -b 80M -d -a 1 WebGLBuild.data WebGLBuild.data.part`, then update the `WebGLBuild.data.parts.json` file next to it and keep the page in sync.

### Demo copy (Beta Build)

The demo is a Unity WebGL build (Beta Build, version 5.1), with its files in `demo/Build/` and `demo/TemplateData/`.
The data file is split into 3 parts under 80 MB in `demo/Build/`.
The page `demo/index.html` joins the parts when Unity asks for the data file.
The first load can take a little while because it downloads about 220 MB.

### Run it on your computer

A local web server is needed. Do not open `index.html` as a file.

```sh
cd casualties-unknown-webport
python -m http.server 8000
```

Then open http://127.0.0.1:8000/ in your browser. The demo is at http://127.0.0.1:8000/demo/.

### Publish on GitHub Pages

Push to the `main` branch. In the repo, open **Settings → Pages**, and set the source to **Deploy from a branch**, branch `main`, folder `/`.

<p align="center">
  <img src="TemplateData/loading-tall.jpg" alt="Casualties: Unknown key art" width="320">
</p>
