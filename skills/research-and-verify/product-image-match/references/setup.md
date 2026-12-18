# Setup and demo

## Starting as a user

Send an image, WB listing link, or product ID to an agent with a local sandbox. Ask it to use `product-image-match`. The agent can check and prepare its own tools. The terminal commands below are also available for manual setup.

## Setup for the agent

Work in a dedicated sandboxed copy of the skill. Reuse tools that already work. Local image comparison needs Python 3.10 or newer and Pillow. Install browser components only when you need to collect images and the host's browser tool cannot do it. Ask the user to confirm any installation they have not already approved.

Check `python3 --version` and, for the Playwright collector, `node --version` and `npm --version`. If a prerequisite is unavailable, explain the specific blocker and offer to work with images the user can supply. Use the Python invocation available on the machine, such as `py -3` on Windows.

**Image comparison on Linux or macOS.** Reuse a Python environment with Pillow or create one in the working copy.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install Pillow
```

On Windows PowerShell, create the environment with `py -3 -m venv .venv`. Then call `.venv\Scripts\python.exe` directly for installation and for the comparison commands below.

**Browser collection.** If the working copy cannot load Playwright, add it locally. Install the managed Chromium build only if Playwright cannot launch it. Both downloads need network access.

```bash
npm install --no-save --no-package-lock playwright
npx playwright install chromium
```

Run the local demo to confirm that the browser launches, collects images, and produces a comparison. [Playwright installation guide](https://playwright.dev/docs/library) · [Playwright browsers](https://playwright.dev/docs/browsers)

## Try a local gallery

Create a synthetic gallery that places an extra cover before two original images. Start a server in the first terminal.

```bash
python scripts/make-example.py
python -m http.server 8765 --bind 127.0.0.1 --directory demo
```

In a second terminal, from the same directory, collect and compare the images.

```bash
. .venv/bin/activate
node scripts/collect.mjs http://127.0.0.1:8765/ '#gallery img' candidate
python scripts/compare.py demo/originals candidate
```

The expected matches are `01.png` with `02.image` and `02.png` with `03.image`, both at distance zero. Choose a new output directory if you run the collector again. Playwright uses a fresh browser context for the example.

To see what changes when you compare by position, try both offsets. Name the files with leading zeros because the script sorts them by filename. The distance cap of 64 shows all pairs selected by that offset.

```bash
python scripts/compare.py demo/originals candidate --offset 0 --max-distance 64
python scripts/compare.py demo/originals candidate --offset 1 --max-distance 64
```

## Check a product page

For WB, start with the [site-specific Playwright workflow](wb.md).

1. Prepare a directory of your original images and set aside the files that establish where the work came from.
2. Find a candidate in your browser. Pass the public page URL and a CSS selector for the gallery's `img` elements to the Playwright collector. It saves the unique image URLs it finds. Verify their positions against the page. Some galleries load more images as you advance through them. Save those frames manually if necessary. If a page is unavailable, record that limit and use any gallery images you already have.
3. Pass both directories to `compare.py`. The JSON output lists the number of files read, any skipped files, and the matched pairs. Compare equivalent image renditions where possible. A crop, layout change, or different rendition can push a visually similar image beyond the example threshold of two bits.

The collector was verified on the local demo. The comparison script checks every pair between the two galleries by default.
