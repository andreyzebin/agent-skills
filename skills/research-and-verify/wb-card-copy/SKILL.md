---
name: wb-card-copy
description: Help a seller investigate possible reuse of product-card images on Wildberries. Use for a one-off search that collects candidate galleries with Playwright, compares them with the seller's supplied originals using dHash, and prepares findings for human review.
---

# Find possible copies of Wildberries product-card images

1. Identify the product to check. Start with the seller's original images and the public product page. Mark which images the seller created and which might come from a manufacturer catalog.
2. Try image search if available and run a text query for the product model. Record the exact queries, the number of results, and the number of images actually collected. Exclude the seller's own cards. Use a matching cover as a lead to investigate.
3. For selected candidates, collect the gallery and verify positions against the page. The collector preserves the order of unique URLs it finds. Missing images or duplicates can shift the file numbers. Compare each original with each candidate image using `scripts/compare.py`. A distance of two bits is a starting point for screening near-identical copies. Review the pairs visually, paying attention to crops, changed text, and common manufacturer images. Use the same image rendition or size where possible.
4. Report each candidate's URL, the time checked, the number of frames inspected, the matched image pairs and distances, and why the candidate merits a closer look. Record pages that were unavailable or loaded only partially. Treat the report as a screening result. Leave conclusions about authorship and any complaint to the seller.

[Setup and local demo](references/setup.md) · [Prompts for the search and independent review](references/prompts.md)
