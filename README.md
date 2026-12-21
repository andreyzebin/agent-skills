# Agent Skills

Skills and runnable examples for using AI agents at work and in daily life. Browse by the result you want.

| Category | What you want to accomplish |
| --- | --- |
| [Research and Verify](skills/research-and-verify/) | Find out what happened, make sense of evidence, or check a claim. |
| [Choose](skills/choose/) | Compare options and make a decision that fits your needs. |
| [Create](skills/create/) | Make an artifact you can use or share. |
| [Communicate](skills/communicate/) | Respond, explain, coordinate, or reach an agreement. |
| [Execute](skills/execute/) | Carry out a defined task and verify its outcome. |
| [Organize](skills/organize/) | Plan work, keep track of commitments, and follow up. |
| [Fix and Improve](skills/fix-and-improve/) | Restore something that stopped working or improve an existing process. |
| [Learn and Practice](skills/learn-and-practice/) | Develop an ability through examples, exercises, or feedback. |

## Writing and publishing

- [Write Articles](skills/create/write-articles/) — turn raw material into an article with a clear angle and a review of its claims.
- [Publish a Habr Article](skills/execute/publish-habr-article/) — verify an article's format, publishing settings, and first corrections.
- [VC.ru Editor](skills/execute/vc-editor/SKILL.md) — prepare native article blocks, verify an edit, and publish an approved draft.

## Marketplace sellers

- [Find possible copies of product listing images](skills/research-and-verify/product-image-match/) — compare image galleries and prepare findings for manual review.

## Use a skill

For skills that run scripts or use a browser, use an **agent with a local sandbox**. Give it a dedicated working folder and the files for the task. Enable network access for package downloads or public browsing when the workflow calls for it. Claude Code, Codex, and DSH can load the same skill directory. Follow your host's instructions to enable the local sandbox and set its permissions.

Each skill has a `SKILL.md` entry point. Open the skill directory for its setup and examples. To install it in Claude Code, Codex, DSH, or another compatible host, copy or link the **complete skill directory** into a location where that host discovers skills. For example, install `product-image-match/` as a unit, with its references and scripts. Run dependencies are documented per skill. [Agent Skills format](https://agentskills.io/specification)

## Questions and beta testing

Have a question about a skill or want to try an AI workflow in your business? Send a message to the [ИИ-мастерская Telegram channel](https://t.me/ai_client_talk). I turn recurring questions into examples you can try yourself. I also share how I am building Galya, a system for working with customers, and welcome beta testers.

## Add a skill

Put the skill in the category that best describes its main result, using `skills/<category>/<skill-name>/SKILL.md`. Keep the name stable and put any supporting files alongside the entry point. A skill can appear in several collections in this README with links to the same source directory. Add a runnable example when it helps people verify the result.
