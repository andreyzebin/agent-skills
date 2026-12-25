# Editor commands

Run the commands from the skill directory. The local preparation and public verification scripts use Python 3, lxml, Pillow, and markdown-it-py. Tables use DejaVu Sans. Browser commands use Node.js and the existing mcp-chrome bridge attached to the author's Chrome profile. Native confirmations and avatar upload use GNOME AT-SPI. Use the authenticated browser session and keep credentials out of artifacts.

## Prepare a package

```bash
python3 scripts/prepare.py article.md ./vc-package \
  --cover ./media/cover.png --copy-quote 'Используй'
```

Open `vc-package/preview.html` and review the package. Supply a single H1 and local article images. Use absolute source links for links to external pages. The plan includes source rows for table images. For fine print, review the 1200 px renders on a phone-width preview. Split a dense table or put the crucial figures into the adjacent text with the author's approval.

## Fill and verify the saved editor

Open the intended editor in Chrome. Use `node scripts/vc.mjs open --id ID` for a saved editor or `node scripts/vc.mjs open` for a new one. For a new post, set its title and desired topic with the native controls and wait for the editor to assign a draft ID. If needed, reopen it through the author's drafts list. For an existing post use its edit action. Use the visible author's name and exact topic as shown by `inspect`.

```bash
node scripts/vc.mjs tabs
node scripts/vc.mjs inspect --tab TAB --snapshot ./before.json
node scripts/vc.mjs fill --tab TAB --id ID --author 'Author' \
  --snapshot ./before.json --plan ./vc-package/plan.json --receipt ./filled.json
node scripts/vc.mjs verify-editor --tab TAB --id ID --author 'Author' \
  --topic 'Topic' --plan ./vc-package/plan.json --receipt ./filled.json
```

Use `--replace` for a full replacement of an approved existing body. Keep the preview, plan, snapshot, and receipt until the edit is confirmed. The editor may autosave images during staging. An incomplete receipt means the script did not finish checking the draft. Inspect its current blocks and recover the same ID before performing another write.

If the bridge reports a stale connection, verify no other browser automation is using it, then rerun the command with `--reconnect`. It restarts the matching listener owned by the current user. Set `VC_CHROME_BRIDGE` or `VC_NODE` for a nonstandard installation. The editor block adapter depends on observed UI component names. A missing or ambiguous control causes a hard failure. Use the native editor and the package as a fallback when the interface changes.

## Save or publish

For a new article reopen the persisted draft in the editor for its assigned ID and run `verify-editor` before publishing. For a live update use `save`. A homepage composer may close or disable the submit action without leaving a public post. Check the URL and existing draft first.

```bash
node scripts/vc.mjs publish --tab TAB --id ID --author 'Author' \
  --topic 'Topic' --plan ./vc-package/plan.json --receipt ./filled.json
python3 scripts/verify.py 'https://vc.ru/topic/ID-slug' \
  --plan ./vc-package/plan.json --topic 'Topic'
```

`verify.py --observe` inventories a public post when the source plan is unavailable. Full verification checks the actual published native code, links, text, and public images against the plan. Use the exact filenames from the publication when validating older manually formatted tables.

## Keep article attribution on outbound links

When a destination supports per-article attribution, keep the platform source separate from the public article ID. Verify that every intended link in the article carries the same registered ID and that the destination accepts it before saving. Check links after publication by reading the anonymous article and decoding the platform's redirect target when present. For browser verification, intercept the analytics request so a test click or trial does not appear in the article's activity.

## Change the avatar

Open the signed-in author's profile and select its tab before running the command. A portable file may be copied to Downloads briefly to select it in the desktop file chooser.

```bash
node scripts/vc.mjs avatar --tab TAB --profile /idNUMBER --author 'Author' --image /path/to/avatar.png
python3 scripts/verify.py https://vc.ru/idNUMBER --avatar /path/to/avatar.png
```

Use a supplied local PNG, JPEG or WebP. The avatar is edited on the profile page itself. The account settings screen edits other profile fields. [vc.ru support](https://vc.ru/support)
