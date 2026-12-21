# Board notes (what works)

Update this file after a run with anything new and durable (blocked boards, changed APIs, good queries). Write lessons, not run diaries. Which boards run is set in `boards.*` of `profile.yaml`.

|Board|Access|Notes|
|-|-|-|
|Himalayas|JSON API `himalayas.app/jobs/api`, `/jobs/api/search?q=` (also `&country=<country>`); posting pages and login sit behind a Cloudflare challenge that also blocks the headless job browser, so use the API and follow Apply links to the real ATS with curl|Often the best yield. Its Apply button often fronts the real ATS (Dover, Rippling, BambooHR, Greenhouse): follow it to the real form during packaging. Location and pay are often missing; flag it. Posting pages sometimes show salary figures from other listings: only trust pay in the job's own section.|
|RemoteOK|JSON API `remoteok.com/api`|Small feed; some pay hidden behind Premium.|
|We Work Remotely|RSS feeds|Good. Plain curl to posting pages may get a Cloudflare stub; use the RSS body. The "Anywhere in the World" tag is unreliable (country-restricted roles carry it); always read the body. The programming, full-stack, back-end and devops category feeds work; some niche category feeds (data science, machine learning, AI) return a 301 with an empty body.|
|Remotive|API `remotive.com/api/remote-jobs`|Thin; the `search` parameter is ignored and the feed is throttled (repeated queries return the same handful of jobs).|
|Hacker News|Algolia API (story search + items)|Monthly "Ask HN: Who is hiring?" thread, a few hundred top-level comments; one of the best sources for well-paid worldwide and contract roles at startups.|
|Ashby / Greenhouse / Lever|Public JSON APIs per company slug|Reliable once the slug is known. Ashby `?includeCompensation=true` gives pay bands. Guessing slugs is slow; find slugs via search first. A bare "Remote" location on these boards is mostly US/Americas-only: confirm eligibility.|
|LinkedIn|Logged-in browser (read only)|The guest API ignores the remote filter; logged-in search is better. Never take actions while searching (account-restriction risk). The only allowed actions are approved connection notes (`outreach` skill) and approved Easy Apply submissions when `submission.allow_linkedin_easy_apply` is true, paced slowly, one at a time. Worldwide-remote results are dominated by US-, EU- or India-only roles; a geo search on the user's own country or region often yields more eligible roles once staffing agencies, AI-trainer gigs and reference-timezone-hours listings are dropped.|
|Wellfound|Logged-in browser|Thin without login; filter "Remote only - Everywhere". Remote "Everywhere" cards are frequently US-only or need US Pacific hours: read each.|
|Google|WebSearch first; logged-in browser Google as fallback, at most about 5 queries|WebSearch tends to ignore `site:` operators; the logged-in browser handles them but hits a CAPTCHA quickly after scripted follow-ups. Stop on CAPTCHA or "unusual traffic". Prefer the Brave lane for `site:` queries.|
|hiring.cafe|Browser|Usually blocked by Cloudflare for the headless browser. Skip unless the user can open it.|
|Arc.dev|Logged-in job browser|`/dashboard/d/full-time-jobs/browse`, `/freelance-jobs/browse` and `/global-remote-jobs/browse` show the full board. Arc also runs its own vetting (see "Vetting marketplaces").|
|Aggregators (trulyremotework.com, realworkfromanywhere.com, Remote Rocketship)|curl; read JSON-LD on job pages|Useful for worldwide engineering roles. Their URLs are aggregator pages and apply links can be dead: follow "Apply Now" to the company ATS and return that URL. Some send an empty body without the `www` host or a browser User-Agent. Listing dates can be a scrape default; read the ATS page. WebSearch through Remote Rocketship surfaces join.com and Breezy postings no board API returns (join.com companies often post several near-identical roles; apply to one).|
|Regional boards (`boards.regional_boards`)|Per entry: public pages, or the logged-in job browser|Boards for the user's country or community, each `{ name, url, notes }`. Record per board here: how search and paging work, whether employer names or links are hidden when logged out, rate limits ("security check" pages after fast requests mean fetch a few seconds apart), and whether a login is a session cookie that dies when the browser closes (then the agent logs in at the start of its own pass and keeps the browser open). A regional lead may be an old copy of a role the company still posts on its own careers page at a different range: check the careers page before rejecting on pay.|

## Vetting marketplaces (Arc.dev, Toptal, Turing and similar)

- A marketplace listing on a board (for example "Senior AI Engineer (marketplace placement)") is a recruiting funnel, not a job. There is no single form: the developer completes a profile, gets verified per role (skill test, AI or recruiter screens, technical interview), and only then applies to projects.
- Do not shortlist or package these as one application. Record them in `seen.json` with verdict `marketplace` and treat each as its own track: read it in a logged-in browser first, prepare profile text and per-project applications for the user, and change nothing until the user approves every profile edit and application text. The user takes any assessment.
- Never mark a marketplace `applied`. Its state is the vetting stage (for example `vetting: skill test passed, interview pending`), then per-project applications tracked inside the marketplace workspace.

## Browser rules

- Job work uses the MCP server named in `browser.mcp_name` (recommended `playwright-jobs`, tools `mcp__playwright-jobs__*`), never the default `playwright` server, which other sessions may use with their own clean browser.
- One agent owns the job browser per run; others use curl/WebFetch/WebSearch.
- Profile: `browser.profile_dir`, logged in to the boards marked `logged_in` in `boards.*`. The user logs in once with a headed browser on that profile; if logins are lost, ask the user to do it again (launch Chrome with `--user-data-dir=<browser.profile_dir> --password-store=basic --no-first-run <login url>` after freeing the profile). Never type or store passwords.
- Saved passwords can autofill login forms, and accessibility snapshots can expose them. Never snapshot a login page with a filled password field; if one appears, navigate away and delete the snapshot file from the MCP's output folder (for example `~/.playwright-mcp/`). Click Login with autofilled credentials only when the user says so, using a selector click without snapshotting the form.
- The profile can be held by another session ("Browser is already in use"). Check with `pgrep -af '<profile dir name>'` and ask the user before stopping it. `browser_close` can leave restored tabs running; to free the profile, stop the chrome process (match on a pattern like `chrome-linux64/[c]hrome` so pkill does not hit its own shell).
- After a Playwright MCP update, the server may need a newer browser build: `npx @playwright/mcp@latest install-browser chrome-for-testing` with the same browser-path environment as the MCP config. The profile keeps its logins.
- Close the browser at the end of a run so the profile is free.

## Hours math

- Inputs: `location.timezone` (the user's zone), `location.work_hours.reference_timezone` (the team zone most postings assume), `max_overlap_hours`, `earliest_local` / `latest_local`, `no_night_shifts`.
- For each posting, convert the team's business hours (default 9 am-5 pm in the posting's stated zone, else the reference zone) into the user's zone. The role passes when the required live overlap fits inside the user's `earliest_local`-`latest_local` window and is at most `max_overlap_hours`. With `no_night_shifts`, reject roles whose required hours fall in the user's night.
- Daylight saving shifts the overlap by an hour in spring and autumn, and the two zones may switch on different dates; compute with the IANA names (for example `TZ=<zone> date -d '<time> <ref zone>'` or Python `zoneinfo`) rather than fixed offsets.
- Write the result in the shortlist as "<user-local window> = <team-local window>", for example "15:00-19:00 local = 10:00-14:00 New York".
- Some companies hire only within a band of UTC offsets (stated on their careers page) or confirm country eligibility only after the application; note either case.

## Dedupe

- Titles get reworded between boards (a leading word added, a level suffix, a sibling role code) and the same role returns through another source with a new URL. The workflow dedupes by URL (`seenUrls`), by `company|title` and by company plus title prefix, and still misses some.
- In review, check every company-level hit by hand against `seen.json` and `<workspace>/resumes/applications/`, including sibling titles, role codes and company renames. Check `pay-log.md` for board-specific ids too. Before reviving an old alternate, confirm the user did not already apply under a sibling title.
- Re-reviewing old `maybe` / `alternate` entries is worth it now and then: a curl liveness check (Ashby/Greenhouse/Lever APIs, else page text) drops closed ones, and a re-screen can promote a few. Verification agents may return entries reordered: match by company and title, not by index.

## Reading application forms cheaply

- The screening schema has an optional `video` field (`required` / `optional` / `none` / `unknown`) with `video_evidence`.
- Greenhouse: `boards-api.greenhouse.io/v1/boards/<slug>/jobs/<id>?questions=true`. BambooHR: `/careers/<id>/detail` JSON (`customQuestions`). Ashby: the job page's form (GraphQL). Manatal (careers-page.com): `/api/v1.0/jobs/<id>/application-form/`. Dover: its public API. Comeet: the company's widget. Forms behind sign-in (LinkedIn, most regional boards) stay `unknown` until packaging.
- LinkedIn offsite apply URLs: the guest page hides them and clicking Apply opens nothing in the headless browser. The logged-in voyager call `/voyager/api/jobs/jobPostings/<id>?decorationId=com.linkedin.voyager.deco.jobs.web.shared.WebFullJobPosting-65`, sent with the JSESSIONID cookie value (quotes stripped) as the `csrf-token` header, returns `companyApplyUrl`.

## Getting through Himalayas

Himalayas pages sit behind a Cloudflare challenge that blocks curl and the headless job browser even when logged in. Don't try to defeat it (no stealth plugins or captcha solvers). Instead:
1. Read and screen from the API: `/jobs/api/search?q=` returns the full `description`, `minSalary`/`maxSalary`/`salaryPeriod`/`currency`, `locationRestrictions`, `timezoneRestrictions`, `pubDate` and `expiryDate`. That is enough to screen without opening the page. `applicationLink` only points back to Himalayas. `&country=<country>` plus `locationRestrictions` finds roles open to the user's country.
2. Find the real form outside Himalayas, in this order: the company's own careers page (follow its jobs link); the public ATS APIs by company slug (Ashby, Greenhouse, Lever, Recruitee, Workable, BambooHR `/careers/list`, Rippling); then WebSearch `"<company>" "<job title>"` plus `site:app.dover.com`, `site:ats.rippling.com`, `site:jobs.ashbyhq.com` and similar.
3. If a role can only be applied to on Himalayas itself, the user applies in their normal browser.

## Workflow args

- Pass args inline as a full JSON object (`today`, `criteria`, `applied`, `seen`, `seenUrls`, `bank`, `profile`). Leaving a list out fails at once (for example on `args.applied.join`).
- `skipLanes` (lane keys) leaves out lanes whose board a dedicated pass covers, so that pass can run beside the workflow. Lane keys: `himalayas-remoteok`, `wwr-remotive`, `browser-loggedin`, `ats-apis`, `hn-websearch`, `brave-sites`, `github-hiring`. Entries of `boards.regional_boards` run as extra browser steps after the `browser-loggedin` lane, not as lanes of their own.
- `profile` is `config/profile.yaml` parsed into an object: `python3 -c "import yaml,json,sys;print(json.dumps(yaml.safe_load(open(sys.argv[1]))))" "$JOB_SEARCH_HOME/config/profile.yaml"` (needs PyYAML), or read the file and pass the same structure.
- For very large args, generate a copy of the script with `const ARGS = {...}` after the meta block in the session scratch folder instead of pasting tens of kilobytes inline.
- Browser agents tend to use far fewer tool calls than their budget and read only page 1 per keyword; give them fewer boards and explicit paging, or run a dedicated deep pass (see "Deep LinkedIn pass").

## GitHub hiring posts (gh CLI)

Companies that hire through markdown in their own repos (README "we're hiring" lines, `careers.mdx`, `jobs/` folders, org profile READMEs). Use the user's logged-in `gh` CLI through Bash; no browser. Enabled by `boards.github_hiring_posts`.

- **Use `gh api search/code`, not `gh search code`, for quoted phrases.** `gh search code` re-quotes the query and returns 0; `gh api -X GET search/code -f q='"we are hiring" remote engineer language:markdown' -f per_page=100 --jq '.items[]|[.repository.full_name,.path,.html_url]|@tsv'` works. The `path:` qualifier returns 0 on this API; use `filename:`.
- **Proven queries** (each returns hundreds to thousands of hits): `"we are hiring" remote engineer language:markdown`; `"we're hiring" remote engineer language:markdown`; `"now hiring" remote engineer language:markdown`; `"join our team" remote engineer language:markdown`; `"open positions" remote engineer language:markdown`; `"work with us" remote engineer language:markdown`; `"hiring engineers" remote language:markdown`; `filename:HIRING.md remote`; `filename:JOBS.md remote engineer`; `filename:CAREERS.md remote engineer`. Best precision: `"we're hiring" remote filename:README.md` and `"we are hiring" remote filename:README.md`, which surface company open-source repos.
- **Recency.** Code search has no date filter or sort. Dedupe to one path per repo (prefer paths with hir/job/career/position), then `gh api -X GET repos/<o>/<r>/commits -f path=<path> -f per_page=1 --jq '.[0]|[.commit.committer.date[:10], .commit.author.name, (.author.login//""), .commit.author.email]|@tsv'`; keep files committed in the last ~60 days. Run the date checks 8 in parallel (`xargs -P8`).
- **Contact.** The last committer of the hiring file is a possible outreach contact: name, GitHub login, and the commit email only when it is not a `noreply` address. Put it in the candidate `summary` as `Contact: <name> (@login, email)`.
- **Rate limits.** Code search: 10 requests per minute (sleep about 7 s between queries; 100 results per page, 1,000 max per query). Commit lookups use the core limit (5,000 per hour).
- **Yield.** Expect roughly a thousand unique files across several hundred repos, about a sixth with a recent commit, and only a dozen or so real company hiring posts; the rest are job aggregators, student lists, course fixtures, transcripts and UI-library forks.
- **Filters.** Drop repos whose name or path says awesome, jobs list, internship, new-grad, transcripts, knowledge-base, fixtures or examples, and forks of UI libraries. Keep only posts that mention remote and an engineering role, then trace each to the company careers page or ATS (Ashby/Greenhouse/Lever APIs by slug, else the link in the post) and return that URL. Aggregator repos that are themselves current job lists can be read for company leads, but candidates still need the live ATS posting.

## Brave Search API lane

- Enabled by `boards.brave_search`. Key: `BRAVE_SEARCH_API_KEY`, or the file at `outreach.tools.brave_key_file` (chmod 600). Never print it or put it in a brief, prompt or log; read it inside the command: `-H "X-Subscription-Token: ${BRAVE_SEARCH_API_KEY:-$(cat <key file>)}"`.
- Free-plan limits (check the current plan): 1 request per second and a monthly cap. Pace calls at least 1.1 s apart in one script; budget about 150 queries per run and report the count used in `sources_report`.
- Endpoint: `https://api.search.brave.com/res/v1/web/search?q=<urlencoded>&count=20` (add `&freshness=pm` for the past month; `&offset=1..9` for later pages). Results are in `.web.results[] | {url,title,description,age}`.
- Use it for `site:` queries on ATS and boards, combined with the user's country, region terms from `location.eligible_regions` ("anywhere", "worldwide") and a role keyword: `site:jobs.ashbyhq.com`, `site:jobs.lever.co`, `site:job-boards.greenhouse.io`, `site:boards.greenhouse.io`, `site:apply.workable.com`, `site:join.com`, `site:breezy.hr`, `site:app.dover.com`, `site:jobs.gem.com`, `site:ats.rippling.com`, `site:recruitee.com`. Then curl each hit (or its ATS API) to read eligibility, hours and pay; the search result alone is not proof the role is open.
- In the workflow it is the `brave-sites` lane (no browser, curl only).

## Daily ATS scan (optional)

- Nothing ships for this; it is an optional habit. The user (or a small script of their own on a daily scheduler) polls the public JSON APIs of the ATS boards in `boards.watch_companies` (Ashby `api.ashbyhq.com/posting-api/job-board/<slug>?includeCompensation=true`, Greenhouse `boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true`, Lever `api.lever.co/v0/postings/<slug>?mode=json`, and similar for Workable, Recruitee, SmartRecruiters, Breezy) and keeps engineering titles whose location matches the user's country or `location.eligible_regions` (flag `match`) or a bare "Remote" (flag `check`, eligibility must be verified).
- Output contract: append one JSON line per new hit to `<workspace>/job-search/daily-queue.jsonl` with `date, company, title, url, location, ats, flag, comp`, skipping urls already in `seen.json` or already queued.
- Orchestrator use: read the `daily-queue.jsonl` entries dated since the last run, dedupe against `seen.json`, then feed them to the screening step or do a quick manual screen (curl the posting for hours, eligibility and pay). `check` entries need eligibility confirmed first. Title matching is loose, so expect noise (support, customer, design engineers).
- Adding companies: companies found by Brave `site:` searches or shortlisted roles whose URL is on a supported ATS go into `boards.watch_companies` once the slug's public API returns a live board (at least one posting). No marketplaces or staffing firms.
- A blind scan of hundreds of slugs with only a location filter finds little; a curated watch list works better.

## Deep LinkedIn pass

- What it reads (read only, logged-in job browser): the personal collections (`recommended`, `top-applicant`, `easy-apply`, `remote-jobs`; up to 5 pages of 24 each), keyword searches for the titles in `targets.tracks` with Remote (`f_WT=2`) and past week (`f_TPR=r604800`) across the geoIds for the user's country and eligible regions (Worldwide is 92000000; look up others in a LinkedIn jobs search URL; up to 5 pages of 25, a query stops early on a page with nothing new), then LinkedIn job alert emails in the user's mailbox (`from:jobalerts-noreply@linkedin.com newer_than:7d` and `from:jobs-noreply@linkedin.com newer_than:7d`).
- How: the scripts call the same voyager endpoints the jobs pages call (cards: `voyagerJobsDashJobCards` REST for search, the `voyagerJobsDashJobCards.<hash>` graphql query for collections; details: `/voyager/api/jobs/jobPostings/<id>?decorationId=...WebFullJobPosting-65`) with the JSESSIONID value as `csrf-token`. No page is clicked. Gmail alerts are read through "show original" (`view=om`), which leaves unread alerts unread.
- Scripts: `$JOB_SEARCH_HOME/scripts/linkedin_pass.js`, `scripts/linkedin_detail.js`, `scripts/linkedin_gmail.js`. Each file's header comment names its placeholder lines (for example `/*IDS*/[]/*END*/`) and what goes in them (search titles, geoIds, card ids, mail account). Before a run, copy each script into the MCP's allowed output folder (for example `~/.playwright-mcp/`; other sessions may wipe it, so copy fresh every time) and fill its placeholders there, never in the repo copy. `browser_run_code_unsafe` only runs files from that folder. Outputs go to `~/.cache/linkedin-pass/` (`browser_evaluate` writes only under the user's home, not `/tmp`).
- How to run (one session owns the browser; check that no chrome process holds `browser.profile_dir` first):
  1. Copy and fill `linkedin_pass.js` (titles from `targets.tracks`, geoIds for the user's country and regions); navigate the job browser to `https://www.linkedin.com/jobs/collections/recommended/`.
  2. `browser_run_code_unsafe` with `filename=<output folder>/linkedin_pass.js` repeatedly until `status: done` (each call works about 200 s and keeps progress in `window.__liPass`; do not navigate in between). Save with `browser_evaluate` `() => JSON.stringify({cards: window.__liPass.cards, log: window.__liPass.log})` to `~/.cache/linkedin-pass/li_pass.json`.
  3. Copy and fill `linkedin_gmail.js` (expected mail account `identity.email`), open the mailbox in a new tab, run it once, save `() => JSON.stringify(window.__liGmail)` to `.../li_gmail.json`.
  4. You build the detail list yourself, with a short inline script: merge the cards from `li_pass.json` and `li_gmail.json`, dedupe against `seen.json`, `daily-queue.jsonl` and `<workspace>/job-search/linkedin-state.json`, drop non-remote, agency, non-engineering and ineligible-country cards, then copy `linkedin_detail.js` and write the remaining ids into its placeholder. Back on the LinkedIn tab, run `linkedin_detail.js` until done (about 1 call per 2.2 s; a few hundred ids take about 15 min), save `() => JSON.stringify(window.__liDetail.out)` to `.../li_detail.json`.
  5. Build the queue yourself from `li_detail.json` (preview the kept list before appending): apply the hard filters on the details (listed, remote, agency list, title rules, location flag, `pay.floor` when a figure is stated, reference-timezone-hours wording downgrades to `check`), appends kept items to `daily-queue.jsonl` with `"ats": "linkedin"`, `source`, `apply_url` (companyApplyUrl when offsite) and `applicants`, and records every processed id in `linkedin-state.json`.
  6. Close the browser.
- Flags: `match` = location names the user's country, city or an eligible region (worldwide, anywhere, global) with no "must be based in" restriction; `check` = a neighbouring country, a restriction sentence, reference-timezone-hours wording, or only the description mentions eligibility. Screen `check` items for eligibility before shortlisting.
- Pacing and stop rules: 2.2-3.6 s between card calls, 1.8-2.6 s between detail calls, 1.5 s between mail messages. The scripts stop and return `status: stopped` on HTTP 401/403/429/999, a login/checkpoint/authwall redirect, a missing JSESSIONID, or an unexpected mail account; if that happens, stop the pass for the day and report it. Never click anything on LinkedIn during the pass.
- When: it needs the job browser for about 25 minutes, so run it at the start of a search session (before the workflow's browser lane) or on the user's request, never on a timer.
- Expect: well over a thousand unique cards, most dropped at card level (known, hybrid/on-site, agencies and gig or AI-training marketplaces, off-target titles, roles pinned to other countries); after detail, some closed or not truly remote. The posting API reports `applies` as 0 for most jobs; the card's "Be an early applicant" text is kept instead. Keep the agency and title drop lists in `<workspace>/job-search/linkedin-filters.json` and extend them when a new staffing name slips through.

## Submission quirks

- Greenhouse EU boards email an 8-digit security code after the first submit (inputs `#security-input-0..7`); read it from the mailbox in a second tab.
- join.com signs in by emailed login link and reuses an existing profile's default CV: remove it and upload the tailored PDF. Start-date questions are calendar pickers.
- LinkedIn Easy Apply's "Upload resume" opens a file chooser handled with `browser_file_upload`; untick "Follow <company>".
- LinkedIn profile pages may render a sticky-header copy of the `Invite <Name> to connect` anchor inside an `inert` container; pick the non-inert visible one. Most profiles put Connect in the "More actions" menu, and some ask for the member's email first (their privacy setting).

## Company portals

- Some companies run their own careers portal and talent dashboard instead of a public ATS. Record here how to read postings (often a per-post page readable with curl) and whether the job browser is signed in to its dashboard (which shows applied jobs and their status). Sign-in through Google opens a popup: click the GSI iframe button, then pick `identity.email` in the popup.

## Adding a board lane

1. Find the cheapest reliable access: a public JSON API or RSS feed first, then plain curl on pages (check for Cloudflare stubs and JSON-LD), then the logged-in job browser only if nothing else works.
2. Add a toggle under `boards.*` in `config/profile.example.yaml` (or an entry in `boards.regional_boards` for a country or community board), with `logged_in` if it needs the job browser.
3. Add a lane to `workflow/job-search.js`: a `{ key, how }` entry whose `how` names the endpoints, queries, paging, pacing and stop rules, and says "no browser" unless it is the browser lane. Browser boards go into the single browser lane as a `then` step, so one agent owns the browser at a time. Gate it on the profile toggle and keep lane keys stable, since `skipLanes` refers to them.
4. Run it once with the other lanes skipped, check yield, false positives and blocks, then add a row to the table above with access and notes.
