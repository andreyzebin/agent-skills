# Reporting and structure

## Author brief

Use the brief as a set of prompts for the material at hand. A pasted draft or a few rough notes can be enough to begin.

| What the author wants | Enough to start | What makes the work stronger |
| --- | --- | --- |
| Find an angle or plan | A topic and one concrete event, observation, question, or problem | Who might read it, what they already know, which choice or assumption the material could change, and what the author has firsthand access to |
| Write a draft | A purpose and raw material such as notes, an interview, or research | The sequence of events, records behind key claims, before and after results, alternative explanations, photos or diagrams with captions, and a sample of the author's own writing |
| Review or revise | The current draft and the kind of help wanted | Intended reader and venue, sections that may be changed, passages or wording to preserve, and sources for claims the reviewer should verify |

When available, capture these details in the author's own words:

- **A reader and a result.** Who should read this, what do they already understand, and what would make the article worth their time?
- **What actually happened.** What did the author try, expect, and observe? What surprised them or changed their next step? Ask for the exact sequence and for a quote only if the author can verify it. For a story about an agent, get the original instruction, the relevant tool results, and the final reply so the writer can trace where a claim or framing first appeared.
- **Evidence and limits.** Where are the notes, logs, datasets, or original sources? For a measurement, what was counted, against what baseline, in which setting, and with what sample? Ask which facts the author observed personally and which came from someone else.
- **Voice and constraints.** A sample the author wrote, the venue and language, what must be kept, and which details or visuals may be shared. For technical how-tos, get the commands, versions, prerequisites, and example input or output where they affect reproduction.

If a draft already exists, use a short reader brief for the cold review. Hold the source packet and editorial rationale until the reviewer has recorded their first read. Keep sensitive source material scoped to the claims it supports.

## Find the reader's stake

Name a specific reader and their likely starting point. Ask what the material helps them notice, understand, prevent, decide, or do. Treat interest as a hypothesis about that reader. A surprising event only matters in proportion to its consequence, and general claims need broader evidence than one example.

For a practical article, write the reader's job in their vocabulary and identify the work the method actually takes off their hands. Use that job to select the angle. A tool interaction, review step, or surprising log entry has value when it changes the reader's outcome or ability to repeat the workflow. A local incident can be vivid and fully evidenced while offering little reason for this audience to open the article.

Try explaining the story to the reader without naming the tool or recounting the debugging. If they can still say why the story matters, put that reason in the title or lead. Establish the ordinary situation and its practical consequence before asking the reader to care about an exception. If the significance depends on a detail specific to one project, show the connection to something this reader actually encounters. When that connection is weak, keep the detail as supporting material.

| Candidate angle | Reader's question | Detail that makes it worth reading | Evidence available | What would weaken the angle? |
| --- | --- | --- | --- | --- |
| Write the story in one sentence | Use the reader's words | Name a consequence, discovery, or hard choice | Point to something the author can show | Name the missing premise or context |

When an angle feels too local, try the next level of explanation. Look for a mechanism that recurs, a mistaken assumption another reader might share, or the choice the evidence changed. Keep the claim within its proven reach. If the wider framing still depends on conjecture, write for the narrower reader who has a reason to care.

## Gather and constrain claims

Use a lightweight ledger for claims that could change the reader's understanding. Skip bookkeeping for routine transitions or uncontroversial background.

| Claim or proposed caption | Status | Exact source or reproduction | Scope or limitation | Where it belongs |
| --- | --- | --- | --- | --- |
| Draft a testable sentence | Observed, inferred, illustrative, or unverified | URL and section, log excerpt, interview, or artifact | Sample, denominator, setting, version, or uncertainty | Lead, body, note, or omit |

Prefer primary evidence for consequential claims. Keep provenance near the claim and give readers enough context to inspect it. Check units, time windows, denominators, version, and whether counts from different observations measure the same thing. A claim that something changed needs an observed baseline as well as an outcome. A log can show which step failed while leaving the cause unknown. A reconstruction can explain how a workflow looked while providing no evidence of what occurred. Follow the distinction through captions and headline.

Use public evidence to establish scale if scale changes why the story matters. Record what a figure actually measures, who or what it covers, and when. If the relevant population or frequency is unknown, describe the specific exposure or consequence the available evidence supports.

## Learn from published articles

When composition research is requested or the angle needs a precedent, look for pieces with a similar reader, promise, or kind of evidence. A piece about a different subject can be a better structural analogue than a piece using the same vocabulary.

Compare the lead, where the stakes become clear, when the key evidence arrives, and how the writer moves between scene, explanation, and consequence. If the author asks for successful examples, record the available public markers, their dates, and relevant differences in audience or distribution. Treat views, saves, and comments as descriptive signals. Use comment substance if it shows which questions readers cared about. Borrow the underlying editorial move and write original prose.

## Build the reader journey

Start where the reader first has a reason to pay attention. Plan only as many beats as the material supports.

| Beat | Reader knows going in | Question they now have | What changes here | Evidence or example | Why the next beat follows |
| --- | --- | --- | --- | --- | --- |
| Opening or section | Name the required context | Phrase it as a real question | State the new fact, understanding, or decision | Point to what the reader can inspect | Name the question this creates |

If removing a beat leaves the same inference and the following section still works, compress or cut it. If two sections could switch places without consequence, look for a more useful order. Preserve a detour when it gives proportion, clarifies how something works, or makes the next discovery intelligible.

Read the plan once from the reader's side. Mark where they have a concrete reason to continue, where they must hold several new concepts in mind, and where a claim or example answers the question you raised. If the reader needs three definitions to understand why an event matters, try showing the consequence first and introducing each term as needed. If a reader came for a procedure, give them the actionable answer when it becomes available.

An incident narrative can follow discovery and investigation. An explanatory article can move from a familiar outcome to the mechanism. A reader trying to complete a task may need the answer and prerequisites first. Choose the sequence that serves the reader's purpose.

For a working example or experiment, keep a continuous visible path through the original task, what the author tried, what happened, and the usable result. Place a prompt, input, or answer where a reader can act on it. Keep long logs, setup variants, measurement tables, and implementation details in local notes or individual disclosures beside the step they explain. Verify that a reader who leaves them closed can still follow the whole article. When a screenshot matters, put it at the action it explains and point out the part of the screen that matters. A short aside, lived detail, or technical source earns its place when it gives the reader a richer understanding of that moment.

If the author wants a visual outline, start with a compact, readable overview they can use to move or question an episode without rereading the article. Link each card to its actual passage. Add separate views for reading order, questions the reader has, event chronology, or evidence where they help. Use labeled links for specific dependencies, such as a question answered by a later section or a result supported by a particular run. Check the overview at its opening zoom. Keep most cross-links in the detailed views if they compete with the main route.

## Worked example

Synthetic automation example. A shop coordinator opens order reports from two portals every Friday and combines them by hand. In one test an agent produced the combined CSV. During the test the author also found that the parser treated an extra header row as a sale. For an audience of shop coordinators, put the weekly routine, what was delegated, the input, and the resulting file on the first screen or in the first useful section. Explain the header issue alongside the import step if it affects replication. A lead about auditing the agent's report would hide the reason this reader came. Report the single run without claiming measured time or cost savings.

Synthetic notes for a piece about shared calendar reminders. A project admin assumed reminders followed a copied calendar. In a reproduction with a fresh test account, a calendar event appeared after copying and the reminder field was empty. After the reminder was set on the copied event, a notification arrived at the expected time. The author tested one account and one client version. The notes do not say whether the original event had a reminder set.

A project admin who relies on shared deadlines might care about silent notification loss. A piece about why teams everywhere miss deadlines would need other evidence.

| Beat | Reader question | Answer the notes can support |
| --- | --- | --- |
| The copied event is visible | Is the reminder there too? | The event appeared while its reminder field was empty in the test. |
| Check the copied event | How can I tell whether my copy behaves this way? | Open the event and inspect the reminder field. |
| Test a restored reminder | Will setting it on the copy work? | The test account received a notification after it was set there. |

A headline about checking reminders on copied calendars fits the evidence. The test scope belongs alongside the finding. A screenshot can show the reminder field, and a technical note can give the client version and reproduction steps.

## Further reading

- When opening questions feel forced, use the information-gap account of curiosity to ask what readers must already know to care about the information they lack. [George Loewenstein, The Psychology of Curiosity](https://www.cmu.edu/dietrich/sds/docs/loewenstein/PsychofCuriosity.pdf)
- When the plan feels like a list of topics, name the relationship between sections, such as cause, evidence, contrast, or elaboration, and check whether it comes through in the text. [Introduction to Rhetorical Structure Theory](https://www.sfu.ca/rst/01intro/intro.html)
- When the angle is framed around an abstract audience, distinguish what readers want to know, understand, or do. Apply that distinction to the reader named in the brief. [Reuters Institute, How News Audiences Think About User Needs](https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2024/more-just-facts-how-news-audiences-think-about-user-needs)
