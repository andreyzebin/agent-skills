---
name: vc-editor
description: Prepare, format, edit, publish, and verify articles on vc.ru or change the signed-in profile avatar. Use for moving an article from Habr or Markdown, preserving copyable code and readable tables, checking an existing vc.ru post, or recovering a saved vc.ru draft.
---

# Edit on vc.ru

Use the author's approved source and assets. Establish the destination account, topic, and requested action. A request to prepare or inspect an article authorizes local preparation and checks. Save, update, publish, or change the avatar when the author requests that action.

## Choose the workflow

- **Prepare or transfer.** Run `scripts/prepare.py` on the supplied HTML or Markdown. It creates an offline preview and an editing plan with local assets. Use `--copy-quote` for a prompt that readers should copy as one block. Review the preview at a narrow width and check the matching figures.
- **Fill a draft or edit an existing post.** Follow [Editor commands](references/editor.md). Use the same article ID throughout. The browser script checks the loaded author, title, and starting revision, inserts native blocks, and writes a receipt after verifying the in-editor result. Authorize a full body replacement only when the request calls for it.
- **Publish or save a live edit.** Reopen the same saved draft before publishing. Use the receipt to check the persisted code, title, topic, body and image IDs. Use the matching editor action and confirm the public URL and contents. A failed or delayed submission must be investigated on the same draft or article before retrying.
- **Verify a link or change an avatar.** For a public article use `scripts/verify.py`. For a profile image use `vc.mjs avatar` on the signed-in author's profile. Check the public image against the supplied file.

## Keep the layout intact

Use native code blocks for commands and copyable prompts. Rich HTML paste can flatten code and merge table columns. When the editor offers no native table block, prepare a visibly gridded PNG and keep captions and explanatory text in the article. Turn Habr spoiler labels into short headings so the reading order survives. Review the transfer with its intended vc.ru audience and topic.

Check the current platform rules when publishing. An author can transfer their own material from another site subject to those rules. Update an existing vc.ru edition using its current URL. [vc.ru rules](https://vc.ru/rules)
