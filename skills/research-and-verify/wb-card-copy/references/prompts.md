# Prompts

## Original request, translated from Russian

> Try searching by image through my browser using Playwright. See if you can find at least one infringer.

For a repeatable investigation, ask the agent to flag possible reuse and assemble evidence for review.

## Investigation prompt

> Check for possible reuse of the images in this product card: {URL or product ID}. The originals are in {folder}. Try image search and a search for the product name. Record the queries, the number of results, and which galleries actually opened. For the strongest candidate, show the positions of the matched images, their dHash distances, and the details that match. Flag images that other sellers may have received from the same manufacturer. Assemble the evidence for review and leave the decision about submitting a complaint to me.

## Independent review prompt

> Read the report and open the strongest image pairs. Point out which findings are supported by the images, which could come from a shared manufacturer catalog, and where coverage was incomplete. Verify one dHash comparison and cite the relevant filenames or report entries. If you need more originals to assess a claim, say which ones.
