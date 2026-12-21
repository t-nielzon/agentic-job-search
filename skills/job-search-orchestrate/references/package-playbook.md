# Package playbook

The `job-application` skill (`$JOB_SEARCH_HOME/skills/job-application/SKILL.md`) holds the rules: claim rules, resume build, letters, video script, Q&A bank, review filing. Load it and follow it. This playbook is the orchestration layer on top: who does what, in what order, and where the user is asked.

## 0. Several roles at once

To package several roles in parallel, give each strong-model agent `references/package-brief.md` plus the posting URL, local folder and role notes (at most `search.max_parallel_agents` at a time; launch the next as one finishes). Agents use curl/WebFetch, never the job browser. You review every report: claims, pay brief, form surprises (residency, hours, travel, AI-answer bans), and report to the user with the folder paths (and review links when `review.mode` is `gdrive`) and which roles need a video. Several roles at one company are fine when the postings are distinct; give each a clearly different resume angle and the same pay number.

## 1. Before writing (parallel, background agents)

Start these together; keep working while they run.

- **Form discovery (you, inline).** Find the real application form. For company pages, follow "Apply now" (often an Ashby/Greenhouse/Lever URL). Load it in the `browser.mcp_name` browser, wait for any "Fetching application form" loader to disappear, snapshot it, and list every field: label, required, and **single-line input vs multi-line text box**. Close the browser after. This decides the deliverables (cover letter or not, questions, video, code sample, file types). Write `form-fields.md` from `$JOB_SEARCH_HOME/templates/form-fields.md`.
  - Read the form in a logged-in session, not from a public marketing page. If the only "apply" path is a signup into a vetting marketplace (profile, per-role verification, then projects), stop packaging: this is not a single application. Treat it per `boards.md` "Vetting marketplaces".
- **Company research agent (fast model).** Writes `<app folder>/company-research.md` from `$JOB_SEARCH_HOME/templates/company-research.md`: business and products with numbers, how they talk about AI, how support and ops work, culture and public reviews (green and red flags, neutral tone), 1-2 details a candidate could mention, and a `Contacts for outreach` section. Sources cited. Output rule: final response under 2000 characters, outcomes not process.
- **Code sample agent (strong model), only if the form asks for code.** First check whether an existing public sample of the user's fits (their public repos under `identity.github_handle`). If a new one is needed: pick code the user authored (confirm with `git log`) that shows real algorithms, extract it into a sanitized standalone module in a local staging folder outside the workspace, with tests, no company, vendor or internal names, no AI attribution. Never create or push a repo. The user reviews, then on the user's explicit OK you publish under the user's git identity (`identity.full_name`, `identity.email`) with `gh repo create <identity.github_handle>/<name> --public --source . --push` and curl the URL.

## 2. Write (you)

- **Resume:** per the `job-application` resume steps: vetted bank first, title mirroring the posting, the skill's tailor and compare tools, ATS check.
- **Answers / letter:** `application-answers.md` with every form field. Rules learned:
  - Single-line inputs get just the URL or a short value. Supporting text goes into the nearest multi-line answer.
  - Questions about proposed work for the company: tie each idea to a metric the company itself uses (from the research), say how it is measured and when it is turned off.
  - Questions about built work: lead with measured results from the vetted bank, end with the user's public demo or portfolio link (`identity.website`) when one fits.
  - Code-practice or open-source mentions: only links the user has published; curl-check each.
  - Location: built from `location.*`, for example "<city or country> (<UTC offset>). I work fully remote and can overlap with <reference timezone> <morning/afternoon> hours." Never promise more overlap than `location.work_hours.max_overlap_hours`.
  - Pay: per `$JOB_SEARCH_HOME/skills/job-application/references/pay-strategy.md`: a pay brief with a proposed number for the user's approval; free text keeps soft mid-to-upper-band wording; one number per company across all its roles.
- **Interview Q&A bank:** `interview-qa-bank.md`, every section the `job-application` Q&A bank step lists, tied to the research.
- **Video script:** only if the platform has a video field or asks for one.

## 3. Review gates (ask the user)

- Hand every package in for review. With `review.mode: local`, point the user to the application folder. With `review.mode: gdrive`, also upload it to its private review folder under `review.gdrive.private_folder` (resume .docx unconverted; answers, form fields, Q&A bank, connection requests and research as converted Docs) and send the folder links. Uploads go through `rclone` (see the `job-application` review filing section), never base64 through a connector; for many files, one fast-model subagent runs the rclone uploads and `rclone check` so the orchestrator's context stays lean.
- Apply the user's edits locally; in Drive mode, re-upload the changed file and trash the old copy.
- Anything not backed by the bullet bank or work guides (for example a self-reported tool on the resume): ask keep/drop.
- Publishing anything public (code repo, public review folder): only after the user's explicit OK.
- Favorites, personal preferences, or facts only the user knows: ask; never guess and present them as the user's.

## 4. File (final versions, after sign-off)

- Final files stay in `<workspace>/resumes/applications/<yyyy-mm-dd>-<company>-<role>/`. In Drive mode, the private folder is named `<yyyy-mm-dd> <Company> - <Position> (<Platform>)`: resume .docx (unconverted), answers and Q&A bank (markdown converted to Docs). Upload final versions once; to replace, upload the new one, then trash the old.
- The public folder (`review.gdrive.public_folder`) only when the platform needs shared links and the user approved the application (see the `job-application` review filing section).
- Report: form link, what to paste where, the folder path or review link, the pay brief's proposed number for the user's approval, whether a video is needed (length and topic, from the real form), anything pending. The user submits, unless `submission.mode` is `assisted` and the user names the role to submit.

## 5. After submitting

- `status.md` in the application folder (from `$JOB_SEARCH_HOME/templates/status.md`): applied date, platform, link, then shortlisted / interview / offer / rejected as the user reports them.
- Run the `outreach` skill (`$JOB_SEARCH_HOME/skills/outreach/SKILL.md`) for the application when `outreach.enabled` is true: `outreach.people_per_company` real people (start with the recruiter and hiring-manager names from the research), an email first when a verified address exists and then a LinkedIn note that references it, each built as value, connection, ask, filed in the application folder for the user's review. Send only on the user's go; log every send in `status.md` and with `$CRM log` (`CRM="python3 -I $JOB_SEARCH_HOME/crm/crm.py --career-dir <workspace>"`). `$CRM due` decides when the one allowed follow-up is due.
- Submitting for the user: only with `submission.mode: assisted`, on the user's go per role, after the user approves the text, pay figure and every answer; never for roles asking for a video (see the skill's Rules).
- Mark the role `applied` in `<workspace>/job-search/seen.json` only after the form was actually submitted. Signing up or passing a first screen is not `applied`.
