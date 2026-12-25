# Editorial references

This directory holds optional working guides for reporting, article structure, editing, and review.

- [Reporting and structure](reporting-and-structure.md) covers angle selection, evidence, published analogues, and the reader journey.
- [Editing and review](editing-and-review.md) covers the order of edits, rhetoric and voice, and the independent review handoff.

## Language profiles

Profiles in [locales/](locales/) extend the shared writing and editing workflow. Select by the language of the text the reader will see. Author samples and audience context determine the register within that language.

- Use the lower-case language tag as the filename. Look for an exact match first. For a regional tag, fall back to the primary language if the regional file is absent. If neither file exists, use the shared guide and author samples.
- For a translation, use the target profile. Consult the source profile when the meaning of an idiom, joke, or quotation depends on its original cultural context. For bilingual editions, apply the relevant profile to each edition.
- Read a profile as editorial guidance. Decide what a phrase does in this passage, what the audience is likely to hear, and what meaning a change would preserve. Follow the author's intended voice, including deliberate humor and familiarity.

To add a language, put a Markdown file at `locales/<language-tag>.md`. Start with **Register and phrasing**, then add **Rhetoric** and **Idioms and references**. Use examples in the target language and explain when a phrase fits, when it distracts, and what an editor can do. Profiles depend on the shared workflow for structure, evidence, and review. Adding a profile takes one file.
