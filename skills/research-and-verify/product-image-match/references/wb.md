# WB Browser Workflow

Use this recipe for public listings on WB (Wildberries). The example uses placeholders for product IDs, names, and selectors.

## Identify the reference

- **Listing URL** — open the public page the user supplied.
- **WB product ID** — use the pattern `https://www.wildberries.ru/catalog/PRODUCT_ID/detail.aspx`.
- **Attached image** — open image search and use the attachment as the comparison reference. A listing URL is optional. If you cannot identify the user’s own listing, state that the candidate set may include it.
- **Product name** — start at [WB](https://www.wildberries.ru/) and enter the name in the search field. In an earlier run, result cards were rendered as `article.product-card`. Confirm the locator against the current rendered page. Search results can contain several variants. Confirm the intended reference listing if that ambiguity matters.

## Collect candidates

1. List the image references in scope and note the source position or filename for each. If the input is a listing, check which frames are available in its gallery. If the input is a single image, scope the initial search to that image. Exclude the user’s listing from candidates if you know its URL or ID.
2. If the search bar offers image search, use the camera control to query each in-scope source image separately where feasible. Upload one image, confirm the crop screen if it appears, and wait for the image results page before starting the next query. A previous run exposed the camera control as `#searchByImageContainer` and navigated to `/search/image/…` after confirmation. Check those signals on the current page. Combine the results with any text-search results. Save each distinct candidate once, with the queries that surfaced it. Record any source image you did not use for a separate search and why.
3. Open selected candidate listings and inspect the main product gallery. A listing with a different cover can still contain matching images inside. Use a CSS selector scoped to the gallery's `img` elements. Check the match count in the browser before using the collector. The scope should omit recommendation cards, logos, and thumbnails of other products.
4. Pass the product URL, checked selector, and a new directory from the skill folder:

   ```bash
   node scripts/collect.mjs 'https://www.wildberries.ru/catalog/PRODUCT_ID/detail.aspx' 'GALLERY_IMAGE_SELECTOR' candidate
   ```

   Replace both placeholders with the values from the page. Open additional frames in the browser if the carousel loads images on demand. Record the gallery as partial if only some frames were available. If WB blocks access or returns a challenge page, record the unavailable page and proceed with gallery images the user already has.

Compare all in-scope originals with the collected candidate images, regardless of gallery position. In the results, distinguish originals used as search queries from originals compared with already found galleries. Use [the setup guide](setup.md) for the comparison commands and the synthetic gallery.
