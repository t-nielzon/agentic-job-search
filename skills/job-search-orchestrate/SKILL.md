---
name: job-search-orchestrate
description: The user's end-to-end job hunt, run by the orchestrating session. Use when the user asks to find jobs, run a job search, refresh the shortlist, or take a shortlisted role all the way to a ready-to-submit package. Sources roles from job boards, the user's logged-in LinkedIn/Wellfound and Google through a multi-agent workflow, screens them against the user's vetted evidence, reviews and shortlists, then builds the full application package for the role the user picks. The user submits, unless profile.yaml allows assisted submission of an approved role.
---

# Job search orchestration

You are the orchestrator. You run the whole hunt in this session: you launch and steer the agents, you are the final reviewer of everything they return, and you build the package for the role the user picks. Nothing is handed off to another session.

Invoking this skill is the user's standing opt-in to dynamic, multi-agent workflows in every phase: the search workflow, research and code-sample agents, connection searches, and any ad-hoc fan-out you design (for example, packaging several chosen roles at once). Keep at most `search.max_parallel_agents` agents running at once (default 5). Use a fast model (sonnet) for sweeps and a strong model (opus, or the session model) for judgment. You stay the final reviewer of every output.

## Load first

- `JOB_SEARCH_HOME`: the repo clone. If unset, resolve it from this skill's symlink: `$(dirname "$(dirname "$(readlink -f ~/.claude/skills/job-search-orchestrate)")")`.
- Profile: `$JOB_SEARCH_HOME/config/profile.yaml`. Everything personal comes from here: `targets.*` (tracks, titles, seniority, employment types, `defer_video_roles`), `location.*` (timezone, eligible regions, `work_hours`), `pay.*`, `boards.*` (enabled boards, logins, `regional_boards`, `watch_companies`), `search.*`, `submission.*`, `review.*`, `browser.*`, `paths.workspace`, `writing_style.resume_rules`. If the file is missing, stop and ask the user to copy `config/profile.example.yaml` and fill it in.
- `$JOB_SEARCH_HOME/skills/job-application/SKILL.md`: claim rules, resume build, letters, Q&A bank and review filing. Follow it for every package.
- `$JOB_SEARCH_HOME/skills/outreach/SKILL.md`: outreach to people at each company the user applies to (email first, then a LinkedIn note), logged in the career tracker.
- This skill's `references/boards.md` (what each board allows and which are logged in), `references/package-playbook.md` (how the package is orchestrated) and `references/package-brief.md` (the brief each parallel packaging agent follows).
- Workspace: `paths.workspace` (written `<workspace>` below; relative paths resolve against `$JOB_SEARCH_HOME`). It is private and gitignored; never `git add` it. Tracker: `<workspace>/job-search/seen.json`; shortlists: `<workspace>/job-search/<date>-shortlist.md` (format: `$JOB_SEARCH_HOME/templates/shortlist.md`).

## Phase 1: search

1. **Prepare args.**
   - Before a full run, read `<workspace>/job-search/daily-queue.jsonl` (if present) for new postings from the optional daily ATS scan or the deep LinkedIn pass and screen them first.
   - When the job browser is free (no other session holds the `browser.profile_dir` profile) and `boards.linkedin.logged_in` is true, run the deep LinkedIn pass first (`references/boards.md` "Deep LinkedIn pass"); it appends `"ats": "linkedin"` items to the same queue.
   - `today`
   - `criteria`: a plain-text summary built from the profile: target tracks and titles (`targets.tracks`), seniority, employment types, excluded sectors, `location.remote_only`, `location.eligible_regions`, the hours limit (`location.work_hours`, see `references/boards.md` "Hours math"), the pay floor (`pay.floor`), and engineering roles only.
   - `applied`: company names from `<workspace>/resumes/applications/` folder names
   - `seen`: `company|title` from `seen.json`
   - `seenUrls`: every `url` from `seen.json` (titles get reworded between boards, so the workflow also dedupes by URL and by company plus title prefix)
   - `bank`: the absolute path of `<workspace>/bullet-bank.md`
   - `profile`: `profile.yaml` parsed into an object; the workflow reads board toggles, regional boards and the browser server from it. Parse it with `python3 -c "import yaml,json,sys;print(json.dumps(yaml.safe_load(open(sys.argv[1]))))" "$JOB_SEARCH_HOME/config/profile.yaml"` (needs PyYAML: `pip install pyyaml`), or read the file yourself and pass the same structure as an object.
   - Optional `skipLanes`: lane keys to leave out when a dedicated pass covers that board. Keys: `himalayas-remoteok`, `wwr-remotive`, `browser-loggedin`, `ats-apis`, `hn-websearch`, `brave-sites`, `github-hiring`.
2. **Check the browser login.** With the `browser.mcp_name` browser (tools `mcp__<browser.mcp_name>__*`, never the default `playwright` server), navigate to `https://www.linkedin.com/feed/`. If it lands on a login page, ask the user to log in again once in a headed browser on `browser.profile_dir` (see `references/boards.md` "Browser rules"). Never type or store passwords. Close the browser before launching the workflow, because the sourcing agent owns it.
3. **Run the workflow.** `Workflow({scriptPath: "$JOB_SEARCH_HOME/workflow/job-search.js", args})`, with `$JOB_SEARCH_HOME` expanded to an absolute path and `args` passed as a full JSON object. It runs the sourcing lanes for the boards enabled in `boards.*`: board APIs and feeds; one browser lane for logged-in LinkedIn, Wellfound and Google `site:` queries, then each entry of `boards.regional_boards` as an extra browser step; ATS APIs (`ats-apis`); HN plus WebSearch; GitHub hiring posts through `gh` (each carries the committer as a possible contact in `summary`); and `brave-sites`, which runs `site:` searches on ATS and job boards through the Brave Search API when a key is configured (see `references/boards.md` "Brave Search API lane"). At most 5 lanes run at once. It removes roles already in `seen`, then up to 5 screening agents open every posting and score it. Wait for the completion notification. If the session restarts mid-run, resume with `resumeFromRunId`.
4. **Your review.**
   - Read every result.
   - Confirm the top roles are live: Ashby/Greenhouse/Lever APIs, or curl.
   - Apply the hard filters again: remote per `location.remote_only`, eligible from `location.country` / `location.eligible_regions`, hours within `location.work_hours` (no night shifts when `no_night_shifts` is true), pay at or above `pay.floor`.
   - Pick at least `search.min_shortlist` roles in fit order. If fewer pass, say so plainly. Never pad the list with poor fits; offer a second run instead.
   - Keep only one role per company unless two are clearly different, and list the others as alternates.
   - Check every company against `<workspace>/resumes/applications/` and `seen.json` by company name, not just by URL or title (see `references/boards.md` "Dedupe").
5. **Write the shortlist.** `<workspace>/job-search/<date>-shortlist.md`, following `$JOB_SEARCH_HOME/templates/shortlist.md`:
   - a table: role link, company, **Found on** (board or source where the posting was found), **Apply via** (where the user actually applies: Ashby, Greenhouse, Lever, Teamtailor, Wellfound, a regional board, email...; "check at packaging" if unknown), pay, hours overlap from the user's timezone, fit score, **Video** (yes / no / "check at packaging" from the posting; confirmed at form discovery), status (to package / packaged / applied)
   - notes per role: your take, why it fits, gaps and flags, pay against the floor, the hours math, lead bullets
   - alternates
   - a coverage report per board

   Append every result to `seen.json` with its verdict and the run date.
6. **Report.** Give the user the table, what was filtered out and why, and what each board did. Ask which roles to package. Flag the deadline of any posting that expires soon.
7. **Update the notes.** Add anything new and durable about the boards to `references/boards.md` (blocked boards, changed APIs, good queries), as a lesson rather than a run diary.

## Phase 2: package (per chosen role)

Follow `references/package-playbook.md`:
1. **Form discovery.** You do it inline, before writing anything, in a logged-in browser. If the apply path turns out to be a vetting marketplace (profile, per-role verification, then projects), stop and treat it per `references/boards.md` "Vetting marketplaces".
2. **Background agents, in parallel.** A research agent writes `company-research.md`. If the form asks for code, a code-sample agent prepares a sanitized sample locally.
3. **Writing.** You build the resume, the answers or letter, and the Q&A bank, using the `job-application` rules.
4. **Review gates.** Ask about anything the user's evidence (bullet bank, work guides) doesn't back, anything that would be published, and the user's personal preferences.
5. **Review.** With `review.mode: local`, the user reviews the files in the application folder. With `review.mode: gdrive`, also upload each package to its private review folder (`review.gdrive.private_folder`) through rclone. Apply the user's edits and replace the changed files.
6. **Report.** Show what to paste where, and in every report list which roles need a video (with its length and topic) so the user can plan recordings. The user submits, or tells you which approved roles to submit (see Rules).
7. **Track.** After the form is actually submitted (by the user, or by you on the user's go), record `status.md` and mark the role `applied` in `seen.json`. Marketplace vetting is never `applied`.
8. **Outreach.** When `outreach.enabled` is true, right after each submission run the `outreach` skill for that application. It finds `outreach.people_per_company` real people (recruiter, hiring manager, engineers; start with any names the package's research found, and the GitHub committer when the role came from a GitHub hiring post), and drafts for each an email first (when a verified address exists) and then a short LinkedIn note that references it, both built as value, connection, ask. Drafts go to the application folder for the user's review; it sends only on the user's go. Every send is logged in `status.md` and in the central tracker: `CRM="python3 -I $JOB_SEARCH_HOME/crm/crm.py --career-dir <workspace>"`, then `$CRM log --kind <email|connection_request|follow_up> --channel <email|linkedin> --company <c> --name/--person-id ... --app-folder ... --ref <draft file> --by <claude|user|them>`; `$CRM due` says when the one allowed follow-up is due.

Several chosen roles can be packaged in parallel: one strong-model agent per role following `references/package-brief.md`, at most `search.max_parallel_agents` at a time. You stay the final reviewer of every package before the user sees it.

## Rules

- Submitting: with `submission.mode: user_submits`, the user submits every application. With `submission.mode: assisted`, the orchestrator may submit an application only after the user approves that role's exact text, pay figure and every form answer and says to submit that role; LinkedIn Easy Apply only when `submission.allow_linkedin_easy_apply` is true. Before submitting, check the logged-in session, fill every field, snapshot the filled form and compare it with `form-fields.md`; stop and ask on a CAPTCHA, a login page, an unexpected required field or anything that contradicts the package. Never submit a role that asks for a video, even an optional one; the user applies to those. Packaging agents never submit. After submitting, record the confirmation in `status.md` and mark the role `applied`.
- Email applications: when `submission.email_applications` is true and a role takes applications by email (a published jobs/careers inbox, an ATS per-position inbox, or the posting says "email your CV"), or the form is blocked by a human check, the package includes an email application (`email-application.md` from `$JOB_SEARCH_HOME/templates/email-application.md`: To, Subject, body, attachment = the tailored resume PDF). On the user's go, send it from `identity.email` in the job browser's mail session, attach the PDF, and record it like a form submission (`status.md`, `seen.json` applied).
- Links in text bodies: any message, email or form text that carries a link to one of the user's shared files (usually the tailored resume PDF) waits until the user has approved the application. Then share the file per `review.*` (with `review.mode: gdrive`: copy it to a per-application folder under `review.gdrive.public_folder`, `rclone link` it, use the `drive.google.com/file/d/<id>/view` form) and curl the link logged out (200 and the file name in the title) before sending. Prefer attaching or uploading the file whenever the form allows it.
- Never message anyone on any platform except approved outreach (emails and LinkedIn notes) on the user's go through the `outreach` skill. On LinkedIn, apart from approved Easy Apply submissions and connection requests, read only.
- Never type or store the user's passwords.
- Never publish (repo, public folder) without the user's explicit OK.
- Every claim traces to the bullet bank, the work guides or something the user confirmed. Projections keep "designed to". Never put confidential figures or internal names in anything public.
- Subagent prompts end with: "Final response under 2000 characters. List outcomes, not process."
