# Voice, banned words and follow-up templates

The voice for everything sent under the user's name. The user's own rules in `writing_style.voice`, `writing_style.banned_words` and `writing_style.term_rules` come first; the defaults below fill the gaps. Structure of first touches: `message-structure.md`.

## Voice
- Casual and warm, as if typing to a kind stranger. Humble, respectful and polite. Never presumptuous, never pleading.
- Casing by channel: LinkedIn notes follow `outreach.linkedin.note_casing` (`lowercase`: all lowercase, including "i" and the first word, except proper nouns such as names, companies, products, places and tech names like Go, Python, AWS, and acronyms like AI, LLM; `sentence`: normal sentence case). Email: normal sentence case.
- No em or en dashes; use commas or periods.
- Plain words. Never call the resume "tailored" in anything sent: say "my resume is attached". Avoid `writing_style.banned_words` plus: delve, "came across your profile", "reach out", "touch base", "aligns".
- Soft conditionals: "if you get a moment", "no worries at all if not".
- LinkedIn: "!" only at the end of the ask and the close, never in the greeting. Email: one or two "!" at most.
- Light humour and a manual `:)` are fine when they come from a genuine public detail.
- Facts only from the vetted bank or the user's confirmations. No pay, availability dates, internal names or dollar figures.

## Follow-ups (one per person, ever; LinkedIn message under about 400 characters, email under about 80 words)
Thank them first, then one clear, humble ask matched to the reader. Do not repeat a pitch they already read. Examples below use `lowercase` note casing; switch to sentence case when the profile says so.

- non-recruiter, first touch already asked to be connected: "thank you so much for connecting, <name>! no pressure at all, but if someone comes to mind for the <role> role, i'd be very grateful for an intro. have a great week!"
- non-recruiter, first touch had no ask: "thank you so much for connecting, <name>! i applied for the <role> role recently. could you connect me with the best person to chat about the open role? no worries at all if not, thank you!"
- recruiter or talent: "thank you so much for connecting, <name>! i applied for the <role> role on <date>. would you be open to a quick look at my application and letting me know if anything is missing? thank you!"
- hiring manager, CTO or founder: "thank you so much for connecting, <name>! would you have 10 minutes this month to chat about what the team needs from the <role> role? happy to work around your schedule!"
- email with no reply after the tracker's working-day threshold (sentence case, reply in the same thread): "Hi <name>, just a short note on my email from <date> about the <role> role. <the original ask, shortened>. Thank you for your time!"
- after an interview (within 24 h, email): thank them for their time, one specific thing from the conversation, one line on fit, close warmly.
- already replied, declined, or in the hiring process: no follow-up; tell the user instead.

## First-note examples (fictional, voice reference only)
These show tone and shape. Replace them with the user's own past notes once a few have gone out: keep them in `writing_style` (profile) or in `<workspace>/outreach-style.md`, and prefer those over the examples here.

- recruiter: "hi Jordan, i'm Alex, a backend engineer in Lisbon. just applied for the platform role, i build event pipelines at scale. would you be open to a quick look at my application? thank you!"
- CTO: "hi Priya, i'm Alex, an AI engineer. just applied for the AI engineer role at Example Corp, i ship LLM features with eval gates. would you have 10 minutes to chat about what the team needs? thanks!"
- engineer: "hey Sam, i'm Alex, a Go engineer. loved your talk on queue backpressure :) just applied for the backend role at Example Corp. could you connect me with the best person to chat about it? cheers!"
