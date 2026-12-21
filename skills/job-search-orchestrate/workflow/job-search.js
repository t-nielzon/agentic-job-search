export const meta = {
  name: 'job-search',
  description: 'Source remote roles for the user\'s target tracks from job boards and search, dedupe against seen roles, then score fit against the user\'s vetted evidence',
  phases: [
    { title: 'Source', detail: 'board-group lanes collect candidate postings' },
    { title: 'Screen', detail: 'parallel agents open each posting and score fit' },
  ],
}

// args: { today, criteria, applied: [company], seen: ["company|title"], seenUrls: [url], bank, profile, skipLanes? }
// profile is the parsed config/profile.yaml; every personal value comes from it, never from this script.
// api keys are read by the agents at call time from env or key files, so they never pass through args.
const P = args.profile || {}
const T = P.targets || {}
const L = P.location || {}
const WH = L.work_hours || {}
const PAY = P.pay || {}
const B = P.boards || {}
const BROWSER = (P.browser || {}).mcp_name || 'playwright-jobs'
const MAX_AGENTS = (P.search || {}).max_parallel_agents || 5

const on = key => !!(B[key] && B[key].enabled)
const tracks = T.tracks || []
const titles = tracks.flatMap(t => t.titles || [])
const titleList = titles.join(', ') || 'the roles named in the criteria'
const regions = L.eligible_regions || ['worldwide']
const regionList = regions.join(', ')
const floor = PAY.floor || {}
const floorText = [
  floor.hourly != null ? `${floor.hourly} ${PAY.currency || ''}/hour` : '',
  floor.monthly != null ? `${floor.monthly} ${PAY.currency || ''}/month` : '',
  floor.annual != null ? `${floor.annual} ${PAY.currency || ''}/year` : '',
].filter(Boolean).join(', ') || 'not set'

const hoursRule = `The user lives in ${L.timezone || 'an unstated timezone'}${L.country ? ` (${L.country})` : ''}. ` +
  `Required overlap with ${WH.reference_timezone || 'the team\'s'} business hours must be at most ${WH.max_overlap_hours != null ? WH.max_overlap_hours : 'a few'} hours` +
  (WH.earliest_local && WH.latest_local ? `, and live meetings must fall between ${WH.earliest_local} and ${WH.latest_local} in the user's local time` : '') +
  (WH.no_night_shifts ? '; roles that need presence through the user\'s night fail the filter' : '') + '. Do the hours math from the two timezones.'

const PROFILE_FILTERS = `HARD FILTERS FROM THE USER'S PROFILE:
- Role tracks: ${tracks.map(t => `${t.name} (${(t.titles || []).join(', ')})`).join('; ') || 'see criteria'}. Engineering roles only.
- Seniority: ${(T.seniority || []).join(', ') || 'any'}. Employment types: ${(T.employment_types || []).join(', ') || 'any'}.${(T.excluded_sectors || []).length ? ` Excluded sectors: ${T.excluded_sectors.join(', ')}.` : ''}
- ${L.remote_only === false ? 'Remote preferred.' : 'Fully remote only.'} Eligible hiring regions: ${regionList}. A posting restricted to other countries or regions fails.
- ${hoursRule}
- Pay floor: ${floorText}. Contract and hourly roles should clear the floor plus a ${(PAY.contract_uplift_pct || []).join('-') || '0'}% uplift over employee-equivalent numbers. Pay not stated is allowed; flag it.`

const CRITERIA = `${args.criteria}
${PROFILE_FILTERS}
Today is ${args.today}. Prefer postings from the last ~3 weeks.
Skip these companies (already applied): ${(args.applied || []).join(', ')}.`

const CAND_SCHEMA = {
  type: 'object',
  properties: {
    candidates: { type: 'array', items: { type: 'object', properties: {
      title: { type: 'string' }, company: { type: 'string' }, url: { type: 'string' }, source: { type: 'string' },
      location_rule: { type: 'string' }, employment_type: { type: 'string' }, pay: { type: 'string' },
      posted: { type: 'string' }, summary: { type: 'string' },
    }, required: ['title', 'company', 'url', 'source', 'location_rule', 'pay', 'summary'] } },
    sources_report: { type: 'string', description: 'per board: what was searched, how many seen, blocked or empty boards and why' },
  },
  required: ['candidates', 'sources_report'],
}

// keeps each agent's context small; agents return partial results instead of running past the budget
const RULES = '\n\nOUTPUT DISCIPLINE: keep every tool result under about 120 lines: never cat or Read a page or file over 200 lines in full (grep, sed -n ranges, head, jq or a python summary instead); never re-fetch a page you already read; never echo raw page contents into your return values. TURN BUDGET: about 80 tool calls; at about 70, stop and return what you have, saying in the report what was not covered.'

const NO_BROWSER = 'Use curl (with --compressed and a browser User-Agent) or WebFetch/WebSearch. Do NOT use any Playwright browser tools; another agent owns the job browser.'

const BROWSER_OWNER = `You are the ONLY agent allowed to use the logged-in job browser: the ${BROWSER} MCP server (load its tools via ToolSearch, e.g. "+${BROWSER} navigate snapshot run_code"; never the default playwright server). Read only: never apply, message, connect, like, buy credits or edit anything; never snapshot a login page and never type a password. If a board shows a login wall, stop that board and report it: the user signs in once with a headed browser on the job-search profile.`

const keywordSample = titles.slice(0, 12).map(t => t.toLowerCase()).join(', ') || 'the target role titles'

// each lane names the board keys it covers; a lane runs only when at least one of its boards is enabled
const GROUPS = []

if (on('himalayas') || on('remoteok')) GROUPS.push({ key: 'himalayas-remoteok', how: [
  on('himalayas') ? `Himalayas (JSON API https://himalayas.app/jobs/api and /jobs/api/search?q=...; one query per target title or keyword: ${keywordSample})` : '',
  on('remoteok') ? 'RemoteOK (https://remoteok.com/api, tags matching the target stack and role families)' : '',
].filter(Boolean).join(' and ') + `. ${NO_BROWSER}` })

if (on('weworkremotely') || on('remotive')) GROUPS.push({ key: 'wwr-remotive', how: [
  on('weworkremotely') ? 'We Work Remotely RSS (https://weworkremotely.com/remote-jobs.rss and the programming, full-stack and back-end category feeds)' : '',
  on('remotive') ? 'Remotive (https://remotive.com/api/remote-jobs?category=software-dev)' : '',
].filter(Boolean).join(' and ') + `. With remaining budget, read remote-job aggregators that list worldwide engineering roles (read every matching listing, not a sample); aggregator URLs are not postings, so follow each apply link to the company ATS and return that ATS URL; when an apply link is dead, find the live ATS copy. ${NO_BROWSER}` })

// the browser lane runs its steps one after another so the logged-in browser has one owner at a time
const browserSteps = []
const loggedIn = ['linkedin', 'wellfound', 'google_site_search', 'arc_dev'].filter(on)
if (loggedIn.length) {
  const parts = []
  if (on('linkedin')) parts.push(`LinkedIn first, with most of your budget (about 55 calls): jobs search for ${titleList} with the Remote filter, past week, once with location Worldwide and once per eligible region LinkedIn knows as a location (${regionList}); skip staffing agencies and AI-training gig listings; batch the work in browser_run_code_unsafe scripts that read many cards per call; open promising postings to read eligibility, and resolve offsite apply URLs with the logged-in voyager call fetch("/voyager/api/jobs/jobPostings/<id>?decorationId=com.linkedin.voyager.deco.jobs.web.shared.WebFullJobPosting-65") sending the JSESSIONID cookie value (quotes stripped) as the csrf-token header, then read companyApplyUrl.`)
  if (on('wellfound')) parts.push('Wellfound: one page only, remote roles open to the eligible regions.')
  if (on('google_site_search')) parts.push(`Google: at most 5 queries such as site:jobs.ashbyhq.com "${titles[0] || 'engineer'}" remote worldwide, site:jobs.lever.co "${titles[1] || titles[0] || 'engineer'}" remote, site:boards.greenhouse.io "${titles[2] || titles[0] || 'engineer'}" remote; stop Google immediately on a CAPTCHA or "unusual traffic" page.`)
  if (on('arc_dev')) parts.push('If time allows: arc.dev/remote-jobs (often blocked or thin; just report).')
  browserSteps.push(`${BROWSER_OWNER} Sources, in order: ${parts.map((p, i) => `(${i + 1}) ${p}`).join(' ')} Close the browser when done.`)
}
for (const rb of B.regional_boards || []) {
  browserSteps.push(`${BROWSER_OWNER} A previous agent may have used the browser and closed it. Source: ${rb.name} (${rb.url}). ${rb.notes ? `Board notes from the user's profile: ${rb.notes}. ` : ''}If the board needs no login, curl is fine too. Search it for ${titleList}; read detail pages for eligibility, hours, pay and any video or recorded-answer requirement (put that in summary). Keep roles at or above the pay floor and list near-floor roles separately with their numbers. Fetch slowly (a few seconds between pages; boards serve security checks after fast bursts) and use browser_run_code_unsafe scripts that read several pages per call. When a listing links to a company ATS, return that ATS URL as url and keep the board listing URL in summary. In sources_report give the filters used, the total listing count and how many matched. Close the browser when done.`)
}
if (browserSteps.length) GROUPS.push({ key: 'browser-loggedin', how: browserSteps[0], then: browserSteps.slice(1) })

if (on('ats_company_boards')) {
  const watch = (B.watch_companies || []).map(w => `${w.company} (${w.ats}:${w.slug})`).join(', ')
  GROUPS.push({ key: 'ats-apis', how: `Public ATS APIs for companies hiring the target tracks${watch ? `; start with the user's watch list: ${watch}; then other companies you can name` : ' that you can name'}: Ashby (https://api.ashbyhq.com/posting-api/job-board/<slug>?includeCompensation=true), Greenhouse (https://boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true), Lever (https://api.lever.co/v0/postings/<slug>?mode=json). ${NO_BROWSER}` })
}

if (on('hackernews_who_is_hiring')) GROUPS.push({ key: 'hn-websearch', how: `Hacker News "Ask HN: Who is hiring?" for the current month (find it via https://hn.algolia.com/api/v1/search?query=who%20is%20hiring&tags=story, read comments via https://hn.algolia.com/api/v1/items/<id>), keeping REMOTE roles in the target tracks open to the eligible regions (${regionList}); plus WebSearch (extended mode) for recent remote postings for ${titleList} open to those regions. ${NO_BROWSER}` })

if (on('brave_search')) {
  const keyFile = ((P.outreach || {}).tools || {}).brave_key_file || '~/.config/brave-search/api.key'
  GROUPS.push({ key: 'brave-sites', how: `Brave Search API (web search with an API key; no browser). Read the key only inside the command, from the BRAVE_SEARCH_API_KEY env var or else the key file ${keyFile}: KEY="\${BRAVE_SEARCH_API_KEY:-$(cat ${keyFile})}"; curl -s -H 'Accept: application/json' -H "X-Subscription-Token: $KEY" 'https://api.search.brave.com/res/v1/web/search?q=<urlencoded query>&count=20&freshness=pm' ; never print the key. LIMITS: the free tier allows 1 request per second and a small monthly quota, so run all queries from ONE python or bash script with at least 1.1 s between calls, at most about 150 queries this run, and print only url, title and age per hit. Queries: site: searches on ATS and boards for remote roles in the target tracks (${titleList}): site:jobs.ashbyhq.com, site:jobs.lever.co, site:job-boards.greenhouse.io and site:boards.greenhouse.io, site:apply.workable.com, site:join.com, site:breezy.hr, site:app.dover.com, site:jobs.gem.com, site:ats.rippling.com, site:recruitee.com, combined with an eligible region (${regionList}${L.country ? `, ${L.country}` : ''}) or "anywhere" and a role keyword. Then curl each promising hit (or its ATS API: Ashby https://api.ashbyhq.com/posting-api/job-board/<slug>, Greenhouse boards-api, Lever api.lever.co) to confirm it is open and read eligibility, hours and pay. Report queries used and hits per site in sources_report. ${NO_BROWSER}` })
}

if (on('github_hiring_posts')) GROUPS.push({ key: 'github-hiring', how: `GitHub hiring posts: companies hiring through markdown in their own repos. Use the logged-in gh CLI through Bash only; no browser, no WebFetch needed. (1) Run these code searches with gh api, never gh search code (it re-quotes phrases and returns 0): gh api -X GET search/code -f q='<query>' -f per_page=100 --jq '.items[]|[.repository.full_name,.path,.html_url]|@tsv' >> "\${TMPDIR:-/tmp}/gh-hiring-hits.tsv", sleeping 7 s between queries (code search allows 10 requests per minute). Queries: "we're hiring" remote filename:README.md; "we are hiring" remote filename:README.md; "we are hiring" remote engineer language:markdown; "we're hiring" remote engineer language:markdown; "now hiring" remote engineer language:markdown; "join our team" remote engineer language:markdown; "open positions" remote engineer language:markdown; "hiring engineers" remote language:markdown; filename:HIRING.md remote; filename:JOBS.md remote engineer; filename:CAREERS.md remote engineer. (2) In one script: dedupe to one path per repo (prefer paths containing hir, job, career or position) and drop repos whose name or path says awesome, jobs list, internship, new-grad, transcripts, knowledge-base, fixtures or examples. (3) Check recency, 8 in parallel with xargs -P8: gh api -X GET repos/<owner>/<repo>/commits -f path=<path> -f per_page=1 --jq '.[0]|[.commit.committer.date[:10], .commit.author.name, (.author.login//""), .commit.author.email]|@tsv'; keep files committed in the last 60 days. (4) Read each kept file (gh api repos/<o>/<r>/contents/<path> -H 'Accept: application/vnd.github.raw' piped through grep -iE 'hiring|remote|apply|careers|jobs' | head) and keep only posts that mention remote work and an engineering role. (5) Trace each to the company careers page or ATS (Ashby https://api.ashbyhq.com/posting-api/job-board/<slug>, Greenhouse, Lever by slug, else the link in the post) with curl, pick the matching remote engineering role and return that ATS URL as url, with source "GitHub: <owner>/<repo>/<path>". End summary with "Contact: <name> (@<login>[, <email>])" for the hiring file's last committer; include the email only when it is not a noreply address. Report query hit counts, recent files and real posts in sources_report.` })

const sourcePrompt = how => `You are sourcing job postings. Boards for you: ${how}\n\n${CRITERIA}\n\nCollect up to 20 candidate postings that plausibly pass the hard filters (apply what the listing shows; when location or hours are unclear, include it and say so in location_rule). Use the direct posting URL (company ATS or board page). pay = the advertised range verbatim or "not stated". summary = 2-3 lines on role, stack and seniority. Report blocked or empty boards honestly in sources_report.${RULES}`
// a lane with `then` (one brief or a list) runs its agents one after another, so the job browser has one owner at a time
async function runLane(g) {
  const steps = [g.how, ...[].concat(g.then || [])]
  let merged = null
  for (let i = 0; i < steps.length; i++) {
    const r = await agent(sourcePrompt(steps[i]), { label: i ? `source:${g.key}-${i + 1}` : `source:${g.key}`, phase: 'Source', schema: CAND_SCHEMA, model: 'sonnet' })
    if (!r) continue
    merged = merged ? { candidates: [...merged.candidates, ...r.candidates], sources_report: `${merged.sources_report} | pass ${i + 1}: ${r.sources_report}` } : r
  }
  return merged
}

phase('Source')
// skipLanes lets a run leave out a lane whose board is covered by a dedicated pass
const LANES = GROUPS.filter(g => !(args.skipLanes || []).includes(g.key))
if (!LANES.length) log('no sourcing lanes: every board group is disabled in the profile or skipped')
// the profile caps concurrent agents, so lanes are pulled from a shared queue
const sourced = new Array(LANES.length).fill(null)
let nextLane = 0
await parallel(Array.from({ length: Math.min(MAX_AGENTS, LANES.length) }, () => async () => {
  while (nextLane < LANES.length) { const k = nextLane++; sourced[k] = await runLane(LANES[k]) }
}))

const norm = s => s.toLowerCase().replace(/[^a-z0-9|]/g, '')
const seenList = args.seen || []
const seen = new Set(seenList.map(norm))
// titles get reworded between boards, so also match on posting url and on company plus a title prefix
const normUrl = u => (u || '').toLowerCase().replace(/^https?:\/\/(www\.)?/, '').replace(/[?#].*$/, '').replace(/\/+$/, '')
const seenUrls = new Set((args.seenUrls || []).map(normUrl))
const prefixKey = (co, t) => norm(co).slice(0, 8) + '|' + norm(t).slice(0, 18)
const seenPrefix = new Set(seenList.map(s => { const [co, t = ''] = s.split('|'); return prefixKey(co, t) }))
const reports = []
const pool = []
let skippedSeen = 0
sourced.forEach((r, i) => {
  if (!r) { reports.push(`${LANES[i].key}: agent failed`); return }
  reports.push(`${LANES[i].key}: ${r.sources_report}`)
  for (const c of r.candidates) {
    const k = norm(c.company + '|' + c.title)
    const u = normUrl(c.url), pk = prefixKey(c.company, c.title)
    if (seen.has(k) || (u && seenUrls.has(u)) || seenPrefix.has(pk)) { skippedSeen++; continue }
    seen.add(k); seenPrefix.add(pk); if (u) seenUrls.add(u); pool.push(c)
  }
})
log(`${pool.length} new unique candidates; ${skippedSeen} skipped as already seen`)

const SCORE_SCHEMA = {
  type: 'object',
  properties: { results: { type: 'array', items: { type: 'object', properties: {
    title: { type: 'string' }, company: { type: 'string' }, url: { type: 'string' }, source: { type: 'string' },
    verdict: { type: 'string', enum: ['shortlist', 'maybe', 'reject'] },
    score: { type: 'number', description: '0-100 fit' },
    pay: { type: 'string' }, pay_vs_floor: { type: 'string' },
    location_timezone: { type: 'string', description: 'eligibility for the user\'s country and the hours math in the user\'s local time' },
    employment_type: { type: 'string' }, posted: { type: 'string' },
    why_fit: { type: 'string' }, gaps_or_flags: { type: 'string' },
    lead_bullets: { type: 'string', description: 'vetted bullet bank IDs that would lead the tailored resume' },
    verified: { type: 'boolean', description: 'true if the posting page itself was opened and read' },
    video: { type: 'string', enum: ['required', 'optional', 'none', 'unknown'], description: 'whether applying asks for a video, Loom or recorded answer' },
    video_evidence: { type: 'string', description: 'where the video signal came from (posting text, ATS form questions) or why it is unknown' },
  }, required: ['title', 'company', 'url', 'verdict', 'score', 'location_timezone', 'why_fit', 'gaps_or_flags', 'verified'] } } },
  required: ['results'],
}

const BATCH = Math.ceil(pool.length / MAX_AGENTS) || 1
const batches = []
for (let i = 0; i < pool.length; i += BATCH) batches.push(pool.slice(i, i + BATCH))

const videoNote = T.defer_video_roles === false
  ? 'Record the video signal for the shortlist.'
  : 'The user ranks roles that need no video first, so look for any video, Loom, recorded answer or async video interview step.'

phase('Screen')
const screened = await parallel(batches.map((b, i) => () => agent(
  `Screen these job postings for fit. For EACH posting, open the posting URL (curl or WebFetch; do not use the Playwright browser) and read the real requirements, eligibility, hours and pay. Dead or closed URL = reject with the reason.\n\n${CRITERIA}\n\nScore against the user's evidence in ${args.bank} (read its resume tier and the profile set that matches each posting's track first; name the lead bullet IDs and which profile set fits). Weigh stack and domain match, seniority, pay vs floor, timezone workability and red flags (unpaid test projects, vague scope, hard-required tools the user has not used, crypto pump schemes, agencies reposting without a client). Be strict: shortlist = the user could credibly win it and would accept; maybe = plausible with a clear gap or unknown; reject = fails a hard filter. Never invent facts that are not on the page.\n\nVIDEO CHECK: for each posting set video and video_evidence. ${videoNote} Read the posting text, and where it is cheap also read the application form: Greenhouse https://boards-api.greenhouse.io/v1/boards/<slug>/jobs/<id>?questions=true, Lever https://jobs.lever.co/<slug>/<id>/apply, Ashby the job page's form fields, Workable/Recruitee/Teamtailor apply pages. Use none only when the form was read and has no such step; if only the posting was read and it is silent, use unknown. Do not let video change the fit score.\n\nPostings:\n${JSON.stringify(b, null, 1)}${RULES}`,
  { label: `screen:batch-${i + 1}`, phase: 'Screen', schema: SCORE_SCHEMA })))

const failed = batches.length - screened.filter(Boolean).length
if (failed) log(`${failed} screening batch(es) failed; their postings are unscored`)
const results = screened.filter(Boolean).flatMap(r => r.results).sort((a, b) => b.score - a.score)
return { reports, total_new: pool.length, skipped_seen: skippedSeen, results }
