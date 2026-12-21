# Message structure

Every first touch, email or LinkedIn, has three parts in this order.

1. **VALUE**: who the user is and what the user brings for this team, tied to their product when possible. One concrete, true line: a matching story's one-liner from the "Decision stories" section of `<workspace>/bullet-bank.md` when one fits (shortened if needed for a LinkedIn note; its numbers and "never say" lines still apply), otherwise a vetted bullet or the application answers. Never incidents, failures or a story's complication, and never its options weighed: cold outreach stays on relevant contributions and value. Results for recruiters and leaders; stack or craft for engineers. Optional portfolio pointer: "if you have the time, my work is at <identity.website>".
2. **CONNECTION**: one genuine detail the person shares publicly: their posts, talks, open source, a hobby they post about. Light humour and a manual smiley `:)` are welcome. Never family, home location, or anything that feels like digging. If nothing genuine is found, leave this part out. Never invent one. Note the source URL in the draft file so the user can check it.
3. **ASK**, by reader:
   - non-recruiters (engineers, peers, anyone not recruiting or managing the hire): "could you connect me with the best person to chat about the open role?"
   - recruiters and talent: a concrete light step tied to the application, e.g. "I applied for the <role> on <date>. Would you be open to a quick look at my application and letting me know if anything is missing?"
   - hiring managers (head of engineering, CTO, team lead, founder at small companies): "would you have 10 minutes this month to chat about what the team needs from this role?"

Then a short warm close ("thanks!", "have a great week!", "cheers,").

## Style anchors

The anchors below are fictional and show the target tone and shape. The user should add their own anchors (messages they wrote and liked) in profile `writing_style` or in `<workspace>/outreach-style.md`; when present, those replace these. Anchors are for tone and shape, not text to copy.

```
hey Morgan,

i saw that Example Corp had open engineering roles and wanted to say hi. i promise my debugging skills are better than my sourdough skills.

do you have **5 minutes** sometime this month to chat about working at Example Corp, or about bread (i noticed your starter photos on linkedin :) )?

have a great week!

cheers,
Alex
```

```
hey Riley,

i saw that Sample Labs had open engineering roles on your careers page, and i recently built a session replay viewer for one of my projects.

could you connect me with the best person to chat about the open role?

thanks!
```

What they show: the opening ties the user to their open roles and product; the connection is a light, public, friendly detail with a smiley; the ask is small and concrete; the whole thing is short. The banned-word list in `followup-style.md` still applies to drafts.

## Casing and limits by channel

- **Email**: normal sentence case, in the voice of `writing_style.voice` (short plain sentences, warm, quietly confident). Subject per `writing_style.subject_line_format` adapted to outreach (e.g. "<Role>: <identity.display_name>"). Signature: `identity.email_signature`. Mention the resume as "attached" or by a shared link the user has made public. Keep it under about 120 words.
- **LinkedIn note**: casing per `outreach.linkedin.note_casing` (`lowercase` by default: all lowercase except proper nouns and acronyms), no em or en dashes, ends with "!", at most `outreach.linkedin.note_max_chars` characters counted with Python (show the count). Notes are scarce (`outreach.linkedin.notes_per_month`), so a note goes to the one or two people who matter most per company (hiring manager or recruiter); everyone else gets email only. "!" only after the ask and the close, never in the greeting.

## No LinkedIn note after an email

When a person already got the email, do not send a LinkedIn note or request about it. The email does the talking.

## LinkedIn note with the full structure (no email found)

Fit value, connection and ask into the note limit, e.g. for an engineer:
"hey <name>, i'm <first name>, a <role> in <city>. i build <true line tied to their product>. could you connect me with the best person to chat about the <role> role? thank you!"

## Facts and words

- Facts only from the vetted bank or the user's confirmations. No pay, no availability dates, no internal names, no unconfirmed figures.
- Employers per `writing_style.employer_phrase` and `writing_style.resume_rules` (e.g. "In my experience at <Employer>"). Never call a past role current. No notice-period or leaving reasons unless `writing_style.leaving_reason` is set and the reader asks.
- Apply `writing_style.term_rules` (terms the user never uses, with their replacements).
- A local greeting in the contact's language is fine when the user shares it.
- Vary greetings, value lines and closes across people at the same company.
