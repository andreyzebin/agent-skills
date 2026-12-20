---
name: publish-habr-article
description: Prepare, preview, publish, and make the first corrections to an article on Habr. Use for Habr Markdown, cover and feed preview, audience and hub selection, draft or live publishing, diagnosing early votes or comments, and measuring readership by revision. Use write-articles for developing the story or revising its prose.
---

# Publish a Habr article

Help the author reach the readers who can use the article. Deliver the requested draft, public URL, or verified correction alongside any genuine blocker.

## Establish the job

- **Prepare or preview.** Use the supplied article and approved assets. Deliver a preview and identify unresolved links, images, or publication settings.
- **Save a draft or publish.** Establish the target account or blog, the final article and assets, and the intended visibility. The author's instruction to publish or save is authorization for that action. If they asked for a review first, stop at the specified review point.
- **Inspect or correct a live article.** Start from the exact publication URL. Record its current audience, hub order, title, preview, and any relevant feedback. Apply the requested change to the same article when authorized.

For a new article, get a one-sentence reader brief: who should read it, what problem brought them there, and what they can do afterward. Infer this from the brief and article when clear. Ask only when different answers would materially change the recommendation or when the account or intended action is unclear.

## Prepare and publish

1. Read [Habr preparation and publishing](references/publishing.md) and check the current [Habr rules](https://habr.com/ru/docs/help/rules/). Confirm that the text and assets can be posted. If the source text falls outside the venue's authorship rules, prepare a local layout or an author handoff and identify the specific gap.
2. Use the supported editor format. Preview the actual reading order, local or hosted images, spoilers, code, and tables. Review the feed summary and cover separately. Use the article's core reader benefit to choose the audience and hubs.
3. Use the author's authorized browser session. Confirm the account, article title, and action in the editor. If sign-in or a platform permission blocks the action, let the author complete that step. Keep credentials and session material out of tools, artifacts, and logs.
4. Save the draft, publish, or update the existing article as requested. Verify the resulting state using the draft identifier or the public article URL. If the UI confirms an update and the public copy still looks stale, refresh and check the publication again before retrying.

## Use the operating scripts

Read [Operator commands](references/operator.md) for snapshot, Markdown staging, audience and ordered hubs, live confirmation, and statistics. Collect the baseline before touching the editor. After updating, verify the original article ID, intended public changes, and the routing fields visible only to the author. When the UI reports an uncertain result, check persistence on the same article before taking another action.

## Make the first corrections

Use [Early feedback and corrections](references/early-feedback.md). Check what is visible before interpreting the early response. Keep three observations separate: votes on the article, the author's karma, and comments that give an actual reason. If there is a clear audience mismatch, broken cover, or documented factual error, correct the specific issue within the author's authorization. A request to diagnose a low score alone does not authorize editing, voting, or replying.

Preserve unrelated article settings and content when editing an existing publication. Report the exact changes and the evidence that they persisted. If a reader has a concrete correction, prepare a factual response or make the authorized correction. Post a reply only when the author has authorized it.

## Relate statistics to edits

Collect the author statistics and record when each approved edit became public. For a reading-depth comparison keep the selected funnel, period, and comparison article consistent. The graph uses a linear scale for views and a logarithmic scale for depth with zeroes marked explicitly. Weight early differences by sample size, cumulative readership and time since the change. Use the edit log and source commit to restore an exact prior revision.
