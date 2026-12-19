# Prompts

## Product intake

> Which product should I check? Send your WB listing URL, product ID, or a product image.

## Investigation prompt

> Check for possible reuse of these product listing images: {URL, product ID, or image files}. Use the supplied originals if available. Search separately with each original where feasible, and also try the product name. Combine the candidate lists and compare each original with the collected gallery images. For each matching listing, show its URL, which originals matched, and how many distinct originals matched out of the number compared. Include the matched pairs and flag incomplete galleries, unqueried originals, and images that may come from a shared manufacturer catalog. If I ask about duplication of the whole listing, check the page text and specifications separately from the images.

## Independent review prompt

> Read the report and open the strongest image pairs. Distinguish a single match, several matches, and all images in a verified reference gallery. Check that the counts use distinct originals and that extra images and incomplete searches are recorded. Point out matches that could come from a shared manufacturer catalog. Verify one dHash comparison and cite the relevant filenames or report entries. If the report says a whole listing was duplicated, check the separate evidence for its title, description, and specifications.
