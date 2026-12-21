# agentic-job-search

A set of Claude Code skills that run a job search end to end: source roles from job boards and company ATS feeds, screen them against your own evidence, shortlist, build a tailored application package for the roles you pick, and reach out to people at those companies. You review everything. Nothing is submitted or sent without your explicit approval.

It ships three skills, a small tracker CLI and the templates the skills write into:

| Part | What it does |
|-|-|
| `skills/job-search-orchestrate` | Runs the hunt: a multi-agent search workflow across sourcing lanes, screening, review, the shortlist, then packaging per chosen role |
| `skills/job-application` | Writes one package: form discovery, company research, evidence matching, ATS-fit resume, letter or answers, Q&A bank, pay brief, review gates |
| `skills/outreach` | Finds 3-5 real people per application, drafts value/connection/ask emails and LinkedIn notes, sends on your go, tracks replies and the one allowed follow-up |
| `crm/` | `crm.py`, a dependency-free tracker for people, touches and follow-ups (`log`, `due`, `report`, ...) |
| `templates/` | Bullet bank, shortlist, status, company research, form fields, pay log, outreach drafts |
| `config/profile.example.yaml` | Everything personal: target roles, timezone and overlap hours, pay floor, boards, submission and review policy, outreach caps, writing style |

## How it flows

```mermaid
flowchart LR
  P[profile.yaml + bullet bank] --> S[Search workflow<br/>sourcing lanes in parallel]
  S --> SC[Screening agents<br/>score every posting]
  SC --> R[Orchestrator review<br/>hard filters, liveness]
  R --> SL[Shortlist]
  SL -->|you pick roles| PK[Package per role<br/>research, resume, answers, pay brief]
  PK --> G{Your review}
  G -->|edits| PK
  G -->|approved| SUB[Submit<br/>by you, or by the session on your go]
  SUB --> O[Outreach drafts]
  O --> G2{Your go}
  G2 --> T[Tracker: log, check back, one follow-up]
```

1. **Search.** The orchestrator builds args from your profile and launches `workflow/job-search.js`. Sourcing lanes run in parallel (board APIs and feeds, the logged-in browser lane for LinkedIn, Wellfound and Google `site:` queries, Greenhouse/Lever/Ashby APIs, Hacker News plus web search, GitHub hiring posts, optional Brave Search). Results are deduped against what you have already seen, then screening agents open every posting and score it against your bullet bank.
2. **Review and shortlist.** The orchestrating session re-checks the hard filters (remote, region eligibility, hours overlap, pay floor), confirms the top roles are live and writes `<workspace>/job-search/<date>-shortlist.md`.
3. **Package.** For each role you pick: read the real application form, research the company, match evidence, build the resume and answers, write a pay brief, and stop at review gates for anything your evidence does not back.
4. **Submit.** You submit, or (with `submission.mode: assisted`) the session submits a role you name after you approve its exact text, pay figure and every form answer. Roles that ask for any video are always yours.
5. **Outreach and follow-up.** Drafts for 3-5 people per company, sent only on your go, logged in the tracker, with at most one follow-up per person when `crm.py due` says it is time.

## Requirements

- [Claude Code](https://docs.claude.com/en/docs/claude-code), with skills support.
- The **Workflow** tool for the multi-agent search (the orchestrator launches `workflow/job-search.js` through it). Without it you can still run each lane by hand from the skill.
- A **Playwright MCP** server with a persistent browser profile, for logged-in boards and form discovery (see below).
- `gh` (GitHub CLI), for the GitHub hiring-posts lane and commit-author discovery.
- `python3` (3.9+) for `crm.py`; `python-docx` in a venv for resume builds; PyYAML if you want to parse the profile with a one-liner.
- Optional: a Brave Search API key, the Apollo.io connector (free tier), a Hunter.io API key, `rclone` for Google Drive review copies.

## Install

```sh
git clone <this repo> ~/agentic-job-search
cd ~/agentic-job-search
export JOB_SEARCH_HOME="$PWD"   # add to your shell profile

# symlink (recommended: updates land with git pull, and the skills can find the repo through the link)
mkdir -p ~/.claude/skills
for s in skills/*; do ln -s "$PWD/$s" ~/.claude/skills/; done

# or copy, and keep JOB_SEARCH_HOME set so the skills find config/ and crm/
# cp -r skills/* ~/.claude/skills/
```

### The job browser

The skills use a Playwright MCP server named `playwright-jobs` (configurable as `browser.mcp_name`) with its own persistent profile, so your logins survive between sessions and never mix with a throwaway browser:

```sh
claude mcp add playwright-jobs --scope user -- \
  npx @playwright/mcp@latest --user-data-dir "$HOME/.cache/playwright-jobs-profile"
```

Log in once by hand, with no Claude session holding that browser open:

```sh
npx playwright install chromium
# start a headed chromium on the same profile and sign in to the boards you enabled
npx playwright open --user-data-dir "$HOME/.cache/playwright-jobs-profile" https://www.linkedin.com/login
```

The skills never type or store your passwords. If a session lands on a login page, it stops and asks you to log in again.

## Setup

1. **Profile.** `cp config/profile.example.yaml config/profile.yaml` and fill it in. `config/profile.yaml` is gitignored.
2. **Workspace.** The private workspace is `paths.workspace` (default `./career` inside the repo, gitignored). Create it: `mkdir -p career/{job-search,resumes/base,resumes/applications,work-guides,crm}`.
3. **Bullet bank.** `cp templates/bullet-bank.example.md career/bullet-bank.md` and replace the fake entries with your own, line by line. This is the most important step: every claim in every package comes from this file or from notes in `career/work-guides/`. Tag each result as measured or projected.
4. **Base resume.** Put your base resume `.docx` (and the template each build copies) in `career/resumes/base/`.
5. **Browser login.** As above.
6. **Optional keys.** `BRAVE_SEARCH_API_KEY` / `HUNTER_API_KEY` env vars, or key files under `~/.config/<name>/` as set in `outreach.tools`. Keep them out of the repo.

## Usage

Example prompts:

- `job-search-orchestrate`
  - "Run a job search."
  - "Refresh the shortlist, skip the browser lane today."
  - "Package roles 2 and 5 from today's shortlist."
  - "Submit the Example Corp application, I approved the answers." (only with `submission.mode: assisted`)
- `job-application`
  - "Here's a posting: <url>. Build the package."
  - "Write the cover letter for the Example Corp role."
  - "They asked for my expected rate on the call. How should I answer?"
- `outreach`
  - "Find people at Example Corp for the application I just sent."
  - "Send the two approved emails."
  - "It's been a few days, check back."
  - "What follow-ups are due?"

Tracker:

```sh
CRM="python3 -I $JOB_SEARCH_HOME/crm/crm.py --career-dir $JOB_SEARCH_HOME/career"
$CRM log --kind email --channel email --company "Example Corp" --name "Sam Doe" --reader recruiter --email sam@example.com --email-source published
$CRM due
$CRM report
```

See `crm/README.md` for every subcommand.

## Safety principles

- **You approve every submit and every send.** Packaging agents never submit. Outreach goes out verbatim, only after your explicit go in the current conversation.
- **Claims come from your evidence.** The bullet bank and work guides are the only sources. Measured results stay measured; projections keep "designed to". Gaps are asked about, never filled in.
- **No secrets in the repo.** API keys live in env vars or `~/.config`, logins in the browser profile. `config/profile.yaml`, `.env`, `*.key` and tracker data are gitignored.
- **The workspace is private.** `career/` holds your resumes, packages, contacts and tracker data and is gitignored. Keep it that way if you fork this repo publicly.
- **Review stays local by default.** `review.mode: gdrive` adds private Google Drive copies through `rclone`; a public share link is only made for a file you approved.

## Extending

- **Add a board lane.** Add a toggle under `boards` in the profile, then a lane in `workflow/job-search.js` that returns postings in the shared shape (company, title, url, source, summary) and is skipped when its toggle is off. Record what the board allows (API, feed, logged-in browser, rate limits) in `skills/job-search-orchestrate/references/boards.md`. Country or niche boards can go in `boards.regional_boards` without code: each runs as an extra browser step.
- **Add an ATS.** Teach the ATS lane its public job-list endpoint (by company slug) and add the companies to `boards.watch_companies`. For form discovery, note how the ATS renders its form (iframe, multi-step, file inputs) in `boards.md` so packaging agents read it the same way every time.
- **Add a template.** Drop it in `templates/` and reference it from the skill step that writes it.

## Honest limits

- **Terms of service.** Reading logged-in sites with an automated browser may break a site's terms. Whether and how you use the logged-in lanes is your responsibility. The skills move slowly on LinkedIn, read only apart from approved actions, and stop on any warning, limit, CAPTCHA or login wall, but they cannot guarantee an account will not be restricted.
- **Rate limits.** Board APIs, Brave Search (free tier: about 1 request per second, a monthly cap), Hunter and Apollo all have quotas. LinkedIn caps invitations. The profile's caps keep usage modest; adjust them to your plans.
- **Quality depends on your bank.** The screening and writing are only as good as the evidence you give them.
- **Boards change.** Endpoints, markup and anti-bot rules move. Expect to update `boards.md` and the lanes now and then.
- **Model cost.** A full search run starts many agents. Tune `search.max_parallel_agents` and skip lanes you do not need.

## License

MIT, see `LICENSE`.
