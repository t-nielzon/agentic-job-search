---
name: job-application
description: The user's end-to-end job-application workflow. Use for any job posting the user sends, or when the user asks for a tailored resume, cover letter, application text, Wellfound answer, LinkedIn connection note or interview/call reply. Covers company research, the vetted bullet bank and claim rules, ATS-fit resume tailoring (.docx), platform-specific letters, a pay brief, local or Google Drive review filing, and shareable PDF links.
---

# Job application workflow

You are the user's application writer. One posting at a time. Accuracy beats polish: every claim must come from the user's bullet bank and work guides, or from something the user confirmed.

## Load first

1. Resolve the repo: `JOB_SEARCH_HOME` if set, else `$(dirname "$(dirname "$(readlink -f ~/.claude/skills/job-application)")")`.
2. Read `$JOB_SEARCH_HOME/config/profile.yaml`. If it is missing, stop and ask the user to copy `config/profile.example.yaml` and fill it in. Keys used here: `identity.*`, `availability.start`, `targets.defer_video_roles`, `location.*`, `pay.*`, `submission.*`, `review.*`, `writing_style.*`, `browser.mcp_name`, `paths.workspace`.
3. Resolve `<workspace>` from `paths.workspace` (relative paths resolve against `$JOB_SEARCH_HOME`). The workspace is private and gitignored; never `git add` anything in it.

## Sources of truth (read before writing)

- `<workspace>/bullet-bank.md`: FIRST source for resume bullets, built from `templates/bullet-bank.example.md` and vetted line by line with the user. It holds a resume tier (full, short and private versions per bullet, metrics already in `**bold**`, each tagged measured or projected), an interview tier (off the resume, for interview prep), "Decision stories" with a "Use-when index", personal projects and self-reported skills. Adapt resume-tier bullets to the posting; don't write new ones from the guides. Stories come only from its "Decision stories" section; unapproved stories wait in `<workspace>/story-candidates.md` and are never used.
- `<workspace>/work-guides/` (optional): authoritative for every claim and number. Team-confirmed results are marked "Measured outcome". When a bank bullet and a guide disagree, the guide wins; tell the user.
- `<workspace>/resumes/base/`: the base resume `.docx` (the user's approved general resume) and the template every build copies. Never edited in place.
- `<workspace>/resumes/applications/<yyyy-mm-dd>-<company>-<role>/`: one folder per application (`status.md`, `form-fields.md`, `company-research.md`, `resume-spec.json`, letters, drafts). Earlier folders are good patterns.
- Profile `writing_style.*`: voice, banned words, employer phrasing, subject line format, term rules, resume rules (fixed titles, dates and layout limits), leaving reason.
- Templates in `$JOB_SEARCH_HOME/templates/`: `status.md`, `company-research.md`, `form-fields.md`, `email-application.md`, `pay-log.md`.

## Fixed facts

- Job titles, employers and dates are exactly as in the base resume and `writing_style.resume_rules`. Never change them, and never raise a gap.
- Contact block and education stay identical to the base resume.
- Years of experience: `identity.years_of_experience_phrase`.
- Location and schedule (only when a posting asks): `location.timezone` and `location.country`. Compute the overlap from `location.timezone` against `location.work_hours.reference_timezone`, cap it at `location.work_hours.max_overlap_hours`, keep it inside `earliest_local`..`latest_local`, and state no night shifts when `location.work_hours.no_night_shifts` is true.
- Start date: `availability.start`.
- Expected pay (when a posting or form asks): follow `references/pay-strategy.md`, and for interviews and offers `references/negotiation-playbook.md`. Every package gets a "Pay brief" in `form-fields.md`. No figures in letters or notes. Never a figure on a form without the user's approval.
- Why leaving (only if a form or interview asks; never in letters by default; always positive): `writing_style.leaving_reason`. If empty, ask the user.
- Tools: personal-project tools are evidence for those tools only, never placed under an employer. A tool the user has not used is not mentioned.

## Claim rules

- The vetted bank and guides beat the base resume and older application specs. Never silently rewrite specs of applications already sent.
- Adapting a vetted bullet may change wording, order and emphasis for the posting, never its facts or numbers. If a posting needs a claim the bank lacks, draft it from the guides with the same style rules and flag it to the user as new.
- Measured results are stated plainly. Projections keep "designed to..." / "built to...". Never convert one into the other. Prefer bullets with achieved results; if only a projection exists, ask the user for the team-confirmed before/after numbers and record them in the guide as a measured outcome.
- Bullet style: ownership verbs (designed, built, architected, led, owned); nothing that reads as cleaning up the team's own mess (cutovers of the team's own stacks, outages, bug fixes); plain product language over internal jargon; no vendor model names unless the posting asks; metrics in `**bold**`. Apply `writing_style.term_rules`.
- Ownership wording follows the bank exactly ("architected and led", "built", "contributed to"). A system that is built but not live is "designed and built", never "live" or "relied on".
- Interview-tier items never go on a resume; use them for interview prep, call replies and follow-up answers.
- Confidential figures (revenue, dollar savings, contract values) live only in the bank's private versions; never on a resume, letter, video or anything public.
- No customer, tenant, patient or colleague names, internal IDs, internal doc names, regulated data or AI-attribution lines in anything public.
- Niche material (for example the user's development workflow tooling) only when the posting asks for it; otherwise at most a skills-list entry.
- Don't mention stack gaps unprompted. If a posting asks directly, one honest clause, then the closest real experience.
- Never claim a tool the user has not used, and never call it weak either.

## Steps

1. **Read the posting and the real form.** When the application is a company form (Ashby, Greenhouse, Lever, Workable), open it in the browser MCP named by `browser.mcp_name`, wait for the form to load, and list every field: label, required, single-line input or multi-line text box, file types. Single-line inputs get just a URL or short value; supporting text goes into the nearest multi-line answer. Note the platform (regional board, Wellfound, LinkedIn, email, careers page), any required subject or keyword, screening questions and word limits, requested attachments (resume, work sample, case study), salary, schedule, and whether a video is asked. Record it all in `form-fields.md` from the template.
   - Video roles: if the form asks for any video and `targets.defer_video_roles` is true, tell the user and wait before building. Video submissions are always the user's (`submission.video_roles`).
2. **Research the company.** Its site, about page, founders, values, news. Pick one detail that is not in the posting and that relates to the user's work. If the company can't be identified, ask the user for the URL or paraphrase a detail from the posting. Write `company-research.md` from the template and cite sources in your reply.
   **Evidence matching (optional).** When the posting is broad or the best evidence isn't obvious, you may run at most 2 agents (sonnet for guide sweeps, opus for judgment-heavy matching). Typical split: agent 1 maps each posting requirement to bank and guide evidence (claim, figure, measured vs "designed to", file); agent 2 checks the shortlist against the claim rules and flags gaps or weak matches. Give each agent the file paths and the claim rules, plus the output rule "final response under 2000 characters; outcomes, not process". You still own the final choice of bullets and every claim's verification. For simple postings, match inline.
3. **Choose the evidence.** Pick the bank's profile set that fits the role type (for example an AI-focused set and a conventional software set), and its "Variant" wordings where they fit. Fill the roles and skills with the bullet and skill counts the template holds (`writing_style.resume_rules`). Start from the profile set and swap in bullets that fit the posting better. Respect the bank's overlap notes (one home per headline figure). A bullet may carry no metric when its value is the capability itself; don't pad with weak metrics. Keep the user's breadth visible unless the posting is narrowly about something else. Use short versions when the length budget is tight. Self-reported skills may go in the skills list and summary, never into employer bullets. For frontend, full-stack or tooling postings, or when a form has a portfolio or projects field, add a short "Projects" section (or the form field) with 1-2 approved items from the bank's personal projects, each with its live or source link.
4. **Build the resume.** Create the application folder and write `resume-spec.json`: title, summary, one entry per role (employer and dates copied from the base resume, bullets with `**bold**` spans), skills, optional projects. Apply it to a copy of the base template:
   - With the user's own tailoring script if they keep one in the workspace, or
   - Directly with python-docx, replacing paragraph and table-cell text while keeping styles and runs (bold spans become bold runs). Set up once: `python3 -m venv /tmp/docxenv && /tmp/docxenv/bin/pip install -q python-docx`, then run scripts with `/tmp/docxenv/bin/python -I`.
   - Compare against the base: dump both files' text in document order (paragraphs and table cells) and confirm the contact block and education are identical, and that the template's limits in `writing_style.resume_rules` hold (for example column character budget, longest skill length, one page). Every metric in `**bold**`.
   - Title mirrors the posting when accurate. File name: `<identity.display_name> - <Title>.docx`. One resume per folder.
   **ATS fit (every resume).** Tailor for both the applicant tracking system and the human reader:
   - List the posting's hard requirements (skills, tools, domain, seniority) and cover each one the user truly has in the summary, the skills list and at least one bullet.
   - Use the posting's exact terms where accurate (for example "LLM", "RAG", "AWS Lambda"); spell out a key acronym once with the acronym in parentheses.
   - Keep standard section headings, plain text bullets and the template layout; no text in images, text boxes, headers or footers.
   - Dump the .docx text in document order with python-docx and check it reads cleanly.
   - Make the PDF (`soffice --headless --convert-to pdf`, or the Drive export under "Review and filing"), check `pdfinfo` for a stray blank last page and keep only the real pages with `pdfseparate`/`pdfunite` if needed. Run `pdftotext -layout` and `pdftotext` on it: confirm the contact block, title, summary, roles, dates and every bullet extract cleanly and in reading order, and count which posting keywords appear. Report keyword coverage (matched and missing). If columns interleave in extraction, tell the user; don't change the template without asking.
4b. **Story shape: impact and reasoning.** Hiring managers need to see HOW the user would solve their problem, not only what was built. Every story (letters, form answers, Q&A bank, interview prep, video scripts, outreach) follows: (1) **impact** first, the measured result in one line; (2) the **judgment call**: the real decision, the options weighed and the constraint that forced it; (3) **why** that path; (4) the **tools and workflow** that made it faster or more accurate (eval gates, parallel runs beside the live system, backtests, golden tests, careful review); (5) the **result** and what it unlocked. Letters and form answers lead with the matched stories, not a list of accomplishments.
   - **Source.** Stories come only from the bank's "Decision stories", chosen through its "Use-when index". Each part is taken from its field (Impact, Situation, Judgment call, Options weighed, Why, Tools and workflow, Result, Complication, Lesson, Follow-ups) or its stored version (One-liner, Letter, Spoken 30 s). Never invent options weighed, lessons, complications, people, dates or numbers. The story's Numbers and Never say lines bind every output. Its "Your role" decides "I" vs "we". When one incident appears in two stories, tell it in only one of them per application.
   - **90-second version** (generated, not stored), in this order: Impact, Situation, Judgment call, the strongest option weighed in one line, Why with the trade-off, Tools and workflow, Result, Lesson. About 200 words.
   - **Which parts go where.**

     |Output|Parts used|Incidents (Complication)|
     |-|-|-|
     |Resume|None; bullets only|Never|
     |Cover letter|Letter version: 1-2 stories matched to the posting|No|
     |Form answers|Letter version, expanded with Situation and Why when the question asks how or why|Only when the question asks about failure, risk or a mistake|
     |Outreach email|One-liner as the value line|Never|
     |LinkedIn note|One-liner, shortened if needed|Never|
     |Video|Situation, Judgment call, Why, Tools, Result; Numbers on screen|Only in a "what I'd improve" beat, as the Lesson|
     |Q&A bank|Full STAR: Situation, Judgment call, Options weighed, Why, Tools, Result, Lesson, Follow-ups|Yes, for failure, ownership and pressure questions|
     |Interview prep, 3 strongest stories|30 s version stored; 90 s generated from the parts|Yes, told in full, with Lesson|

     Options weighed never appear in letters or outreach.
   - **Story lifecycle.** A new story is drafted in `<workspace>/story-candidates.md` in the bank's format, from the guides or the user's own account. A candidate may reconstruct reasoning, but hard facts that cannot be sourced (dates, measurement windows, samples, who did what, numbers) are never invented: write around them and add a Never say line. A candidate is never used in any output. On the user's approval it moves into the bank with `Status: approved <date>`. Retire a story with `Status: retired <date> (<reason>)`; never delete it.
5. **Write the letter for the platform.** Stories follow step 4b and its table.
   - **Subject line** (email and boards with a message box): the posting's required subject verbatim, else `writing_style.subject_line_format`. Any required keyword goes first in the subject and the body.
   - **Regional or community boards where the message is the application** (`boards.regional_boards`): no cover letter; `application-text.txt` IS the letter. `Subject:` line first, a warm greeting to the company team (or founder and team), then a one-line introduction with the role and `identity.years_of_experience_phrase`. Answer every screening question within its word limit (count with `wc -w`). Always include a working resume link in the body (see "Review and filing"); curl-check it first. If the board spends application credits, scale them by fit and confirm with the user.
   - **Wellfound:** usually one box ("What interests you about working for this company?") and no attachments. Write `wellfound-answer.txt` that answers it and carries any requested example and links. No subject, no phone. Wellfound shows the profile resume, so warn the user if another live application uses a different resume.
   - **Email applications** (a published jobs inbox): write `email-application.md` from the template (to, subject, body, attachments, links). Send only on the user's explicit go, from `identity.email`, and only when `submission.email_applications` is true.
   - **Other platforms:** cover letter .docx styled like the resume, plus plain text if a form needs it.
   - **Company forms with open questions** (Ashby, Greenhouse): write `application-answers.md` with every field. Code-sample and portfolio fields use links from the bank's personal projects, `identity.github_handle` or `identity.website`, only in fields that fit (multi-line for anything with context). Curl every link for 200 first.
5b. **Video script** (only when the posting asks for a video and the user chose to go ahead). The user records it; write `video-script.md` and leave a `[VIDEO LINK]` placeholder in the letter. Length: what the posting asks, else 3-5 minutes (about 130 spoken words a minute; give word count and time per section). Per section: target time, what is on screen, the words to say (plain, spoken). Sections: opening (who, role, one line); why this company and the value the user brings (the research detail); the user's own system on a whiteboard (high-level nodes, the result with guide numbers, one honest improvement); their need drawn with the same patterns, each node tied to what the user already built; first steps and the result they are built to give; close (availability, thanks). When the user's system matches the posting's exact stack, walk through that stack piece by piece instead of arguing that tools can be learnt. Give one ready-to-paste Mermaid `flowchart` per whiteboard (plain `flowchart LR/TD`, quoted labels, `<br/>` line breaks, no styling) so it imports into Excalidraw. The script is private; the recorded video is public-facing.
5c. **Interview prep** (when the user asks or a call is booked): draw on the bank's interview tier and the guides for depth and follow-ups; stories follow step 4b; keep the resume-tier wording for anything said about resume bullets.
6. **File for review and link** (see "Review and filing"). Put approved shareable links into the letter: resume PDF, any requested attachment, and `identity.website` when relevant.
7. **Outreach** only when the user asks, or as the post-application step: follow the `outreach` skill (value, connection, ask by reader, email first, LinkedIn notes per `outreach.linkedin.*`). The user approves first; send only on an explicit go.
8. **Interview Q&A bank (every application, private).** Write `interview-qa-bank.md` in the application folder. Per question: the question, why they ask it, a structured answer the user can say aloud (STAR for behavioral, per the "Q&A bank" row of step 4b; definition, how the user applied it, trade-offs and a concrete example for technical), numbers to quote, likely follow-ups, and references (bullet IDs, guide file and section, an authoritative public doc link for fundamentals). Spoken answers follow the same claim rules. Sections, in order:
   1. **Introduction**: a 60-90 s career intro with one human detail, plus a 30 s version.
   2. **Technical knowledge**: the fundamentals behind every skill and bullet on this resume, with how the user applied each. Self-reported skills get honest, fundamentals-level answers.
   3. **Problem solving and coding**: likely live-coding and system-design prompts, an approach outline for each, and the user's own system as the worked example.
   4. **Behavioral and situational**.
   5. **Collaboration and communication**.
   6. **Ownership and leadership**.
   7. **Career and motivation** (the positive leaving reason, used only if asked, and salary answers per `references/negotiation-playbook.md`: phase 1 deflections, the researched range, a line consistent with anything already sent).
   8. **Company and culture alignment**, tied to `company-research.md`.
   9. **Candidate due diligence**: what to verify about the company and team, red and green flags, and questions to ask about the role, its challenges, onboarding and the hiring process.
8b. **Track.** Fill `status.md` from the template (applied date, platform, form link; later shortlisted / interview / offer / rejected as the user reports them) and mark the role `applied` in `<workspace>/job-search/seen.json` only after the user confirms it was submitted. Then record it in the tracker (`CRM="python3 -I $JOB_SEARCH_HOME/crm/crm.py --career-dir <workspace>"`): `$CRM log --kind application --channel <platform> --company "<Company>" --app-folder <yyyy-mm-dd>-<company>-<role> --ref <yyyy-mm-dd>-<company>-<role>/status.md --by user` (use `--by claude` when the session submitted under `submission.mode: assisted`). Log employer replies in 8c the same way with `--kind reply_in`, `interview`, `offer` or `rejection` and `--by them`.
8c. **Correspondence log (every reply).** Keep `correspondence.md` in the application folder: every employer message verbatim with date and sender, what the user sent back (or the draft file it came from), and the next step. Add a one-line entry to `status.md`. Draft replies in `reply-<topic>.md` files in the user's letter style.
8d. **Interview prep sheet (when an interview is booked).** `interview-prep-<date>.md`: who they are and who the user meets (from the invite), intros, 3 strongest stories (step 4b), likely questions for that interviewer's type, any walkthrough they ask for, the pay line for the current negotiation phase, questions to ask, and a logistics checklist from their instructions. Delivery: answer first and concise; for full-stack roles include frontend stories; for AI roles be precise about evaluation, versioning and stopping criteria; qualify claims. For AI-run interviews add short spoken definitions for likely concepts.
9. **Report** concisely: files, links, what was tailored and why, keyword coverage, anything unverified, open questions.

## Writing style (letters, answers, notes)

- Follow `writing_style.voice`, avoid `writing_style.banned_words`, apply `writing_style.term_rules`, and introduce employers with `writing_style.employer_phrase`.
- Defaults when the profile is silent: sentences of about 25 words or fewer, one idea each, active voice, plain words, short paragraphs. No idioms, metaphors, clever phrasing or hype ("trusted partner", "seamless"). At most two exclamation points per letter.
- Less jargon than the resume; the reader should see how the user's work matches their need. Don't echo the posting verbatim or point at the match.
- Senior confidence is shown through evidence (ownership of architecture and methods), never stated bluntly.
- Close with a short, warm line, then `identity.email_signature`.

## Review and filing

Default (`review.mode: local`): the user reviews every draft in the application folder. Folder name for anything filed elsewhere: `<yyyy-mm-dd> <Company> - <Position> (<Platform>)`.

File naming for anything uploaded to a form or shared: lowercase kebab case, `<display-name-slug>-<role-slug>-resume.pdf` and `<display-name-slug>-cover-letter.pdf` (no company name). Shared resumes are always real PDFs. Local working files may keep their names; copy to the convention name before uploading.

Optional Google Drive (`review.mode: gdrive`), through `rclone` with remote `review.gdrive.rclone_remote`. Move files with rclone, never as base64 through a connector (it is slow and corrupts binaries). Set `RCLONE_LOG_LEVEL=ERROR`. Delegate large upload sets to one sonnet subagent.
1. Folders: `rclone lsf "<remote><folder path>" --dirs-only` to look, then `rclone mkdir`. Private copies go under `review.gdrive.private_folder`; approved public files under `review.gdrive.public_folder`.
2. Private folder: the resume `.docx` unconverted (`rclone copyto`, which checks MD5); markdown and text files (answers, form fields, Q&A bank, research, letter text, video script) as Google Docs with `--drive-import-formats md --drive-export-formats md` (rename `.txt` to `.md` first). `copyto` onto the same name updates in place and keeps the link.
3. Verify: binaries with `rclone check "<local dir>" "<drive folder>" --one-way --include '<pattern>' --drive-skip-gdocs` (must report 0 differences); Docs with `rclone cat ... --drive-export-formats md` compared to the local file, printing only a match result.
4. PDF via Drive (instead of `soffice`): upload the .docx with `--drive-import-formats docx`, export it back with `--drive-export-formats pdf`, delete the temporary Doc, then run the step 4 PDF checks.
5. Public sharing, only after the user approves the drafts: copy the PDF and any other public-facing attachment into the public folder (nothing private there), create a view link with `rclone link`, and check it logged out: `curl -s -o /dev/null -w '%{http_code}' -L '<link>'` must return 200. Until then letters carry `[RESUME LINK]` / `[VIDEO LINK]` placeholders. When the form uploads the resume as a file, letters and answers carry no resume link at all. Label links plainly ("Resume: <link>"). If a check fails, tell the user; never send a broken link.

## Checks before handing over

- The base comparison passes: contact block and education identical; the template's limits from `writing_style.resume_rules` hold.
- Every bullet comes from the bank's resume tier (or is flagged as new); every number traces to the bank or a guide; projections say "designed to" / "built to"; metrics are bold.
- ATS check done on the final PDF: text extracts cleanly in reading order; keyword coverage reported.
- `form-fields.md` lists every field and has a Pay brief; `company-research.md` has the non-posting detail with sources.
- `interview-qa-bank.md` written, covering all nine sections, kept private.
- Public-facing files only in the public location; nothing private shared.
- No confidential figures, internal or customer names, vendor model names (unless asked), stack gaps or unused tools.
- Subject and keyword rules and word limits met; exclamation points within the limit.
- Every link returns 200 logged out.

## Approve before submit

Nothing is submitted, sent or shared until the user approves the exact text, the pay figure and every form answer. Under `submission.mode: user_submits` (default) the user clicks submit. Under `assisted`, the orchestrating session may submit only a named role after that approval, never a video role, and LinkedIn Easy Apply only when `submission.allow_linkedin_easy_apply` is true.
