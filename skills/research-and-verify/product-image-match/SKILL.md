---
name: product-image-match
description: Investigate possible reuse of product listing images. Use for a one-off search that collects candidate galleries with Playwright, compares them with supplied originals using dHash, and prepares findings for human review.
---

# Find possible copies of product listing images

## Start with the product

If no reference is available, ask one question: **Which product should I check? Send your WB listing URL, product ID, or a product image.** Wait for the answer before opening the browser. Any one of those inputs is enough to start.

- A URL identifies the starting page. For a WB product ID, use the listing URL pattern in the [WB browser workflow](references/wb.md).
- An attached image is a reference on its own. Start with WB image search and compare candidates against that image. Ask for a listing only if you later need to identify the user’s own card, disambiguate the product, or compare the full gallery.
- If the user supplies only a product name, start with a text search. If the results contain distinct products that would change the comparison, show the shortlist and ask which one to use.
- Use supplied originals when available. Otherwise, use the public reference gallery and label it as a source for visual comparison.

## Prepare the tools

Use a local sandbox with a dedicated working folder for scripts and images. Check the available tools after identifying the product.

- If the user already supplied both galleries, use the local comparison script. It needs only Python and Pillow.
- If you need to open public listings, first check for a browser tool that can collect gallery images or a working Playwright installation. Use the existing option if it can do the job.
- When browser setup is needed, explain it in one sentence and offer to handle it. For example: **I can set up the browser I need to check the product pages. This downloads Playwright and Chromium. Shall I do that here?** Skip the question if the user has already approved installation. Follow the [setup guide](references/setup.md) to check Python, Node.js, and the smallest missing component.
- If the agent cannot run local commands or browsing is unavailable, ask for the listing images or gallery files the user can share and explain which comparisons you can still make.

## Investigate

1. Confirm the reference listing or image set. Identify images that may come from a shared manufacturer catalog.
2. Follow the [WB browser workflow](references/wb.md) when searching WB. Try image search when a reference image is available. Run a text query when the product model is known. Record the exact queries, the number of results, and the number of images actually collected. Exclude the reference listings. Use a matching cover as a lead to investigate.
3. For selected candidates, collect the gallery and verify positions against the page. The collector preserves the order of unique URLs it finds. Missing images or duplicates can shift the file numbers. Compare each original with each candidate image using `scripts/compare.py`. A distance of two bits is a starting point for screening near-identical copies. Review the pairs visually, paying attention to crops, changed text, and common manufacturer images. Use the same image rendition or size where possible.
4. Report each candidate's URL, the time checked, the number of frames inspected, the matched image pairs and distances, and why the candidate merits a closer look. Record pages that were unavailable or loaded only partially. Treat the report as a screening result. Leave conclusions about authorship and any complaint to the person reviewing the findings.

[Setup and local demo](references/setup.md) · [Prompts for the search and independent review](references/prompts.md)
