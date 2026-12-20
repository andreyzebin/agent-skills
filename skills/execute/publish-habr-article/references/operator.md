# Habr operator commands

Keep the approved article source and assets in Git. Store snapshots, approved edit notes and graph output in a separate run directory. Use a timestamp with the UTC offset for every observation or change.

## Public snapshot and verification

Run from the skill directory. Public checks use Python 3 with lxml.

```bash
python3 scripts/public.py 'https://habr.com/ru/articles/ID/' --out run/public-before.json
python3 scripts/public.py 'https://habr.com/ru/articles/ID/' \
  --before run/public-before.json --hub 'First hub' --hub 'Second hub'
```

For a title change add `--title`. For a body revision add `--body-changed` and distinctive `--contains` phrases. If the approved scope includes changed images, links, tables, code, tags, cover or feed description, state the applicable `--allow-change` options. Independently check the new values or assets in the public preview. Review the social preview using the actual `og:image`. For routing-only edits keep the original text, images, preview and tags.

## Existing article editor

Use the authenticated Chrome profile on the local GNOME Wayland desktop. The editor helper uses AT-SPI and the native UI. Body replacement uses `wl-copy`, `wl-paste`, a C compiler and the current user's access to `/dev/uinput`. When desktop automation is unavailable, use the editor manually and run the same public checks. Start with the exact edit URL and confirm the author's account in the browser.

```bash
/usr/bin/python3 scripts/browser.py inspect ID --out run/editor-before.json
/usr/bin/python3 scripts/browser.py stage ID --before run/editor-before.json \
  --body approved-body.md --out run/editor-staged.json
/usr/bin/python3 scripts/browser.py next ID --before run/editor-staged.json \
  --out run/settings-before.json
```

`approved-body.md` is the body only. Use `--from-markdown` to extract the title and body from an approved Markdown file that starts with an H1. Pass a separate `--title-file` if the title is changing. Before replacing a field, the helper checks the article ID, title, and complete before-state fingerprint. It verifies the complete pasted value and restores the previous primary selection. If it reports a partial result, inspect the same editor before continuing.

For an authorized settings change, run `settings` on the open settings form when you need a fresh snapshot. Pass exact current UI values in the intended order.

```bash
/usr/bin/python3 scripts/browser.py route ID --before run/settings-before.json \
  --audience 'Audience' --hub 'First hub' --hub 'Second hub' --out run/settings-approved.json
/usr/bin/python3 scripts/browser.py save-settings ID --before run/settings-approved.json
/usr/bin/python3 scripts/browser.py confirm ID --before run/public-before.json \
  --title 'Approved title' --hub 'First hub' --hub 'Second hub'
```

Use `confirm` after checking the update confirmation title. It submits the existing article and checks the public result. For a body update use the matching `--body-changed`, `--contains` and permitted asset change options. If the confirmation layout changes, inspect it in the browser and use the native control before running `public.py --before`. Reopen the settings form and run `verify-settings ID --before run/settings-approved.json` to confirm the audience and hub order. Start a new publication or upload images in the standard Habr UI.

## Statistics and edit history

Open the article's author statistics through its publication menu. For depth over time use `Воронки → Дочтения`, keep the same period between snapshots, and check that the current article is the first series before collecting.

```bash
/usr/bin/python3 scripts/browser.py stats ID --require-funnel --out run/stats-1.json
python3 scripts/timeline.py run/stats-*.json --edits run/edits.json --output run/timeline.html
```

An edit marker is an object with `timestamp` and `label`. Use the time the change became public. The edit file is a JSON array.

```json
[
  {"timestamp":"2026-01-10T04:47:00+03:00","label":"Clarified the example prompt"}
]
```

Use a linear scale for views and a logarithmic scale for reading depth. The dashboard keeps a dedicated marker for an observed zero. The view graph uses the labels available in the statistics UI, including rounded values. Use at least two timestamped observations. For edition-specific estimates, record the first subsequent sample and how long it followed the edit. The all-time curves include readers from prior editions. A timing association alone cannot establish which edit affected reading behavior.
