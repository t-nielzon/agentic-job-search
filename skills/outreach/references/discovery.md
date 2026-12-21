# Discovery: people and addresses

Work in this order and stop once you have 3-5 solid people (`outreach.people_per_company`) with the best available channel. Free tools only; never enter payment details.

## 1. Company research file and careers pages
- `company-research.md` in the app folder, the posting, the careers page, the ATS page (Greenhouse, Lever, Ashby, Comeet per-position inbox), team or about pages, blog authors, conference or press pages.
- Published inboxes (jobs@, careers@, hr@, hello@) and any named recruiter or hiring manager on the posting.
- Web search: `<Company> engineer site:linkedin.com/in`, `<Company> recruiter OR "talent acquisition" linkedin`, `<Company> CTO OR "head of engineering" linkedin`.

## 2. LinkedIn (read-only, paced)
- Only the job browser: the MCP server named by `browser.mcp_name` (e.g. `mcp__playwright-jobs__*`) on the persistent profile `browser.profile_dir`; never a default browser server without the user's logged-in profile.
- Confirm current role and company; read their recent public posts or featured items for the CONNECTION detail. Prefer `browser_find` over full snapshots. A few seconds between profiles.
- Login or auth wall: stop using it, fall back to public search, and tell the user the login dropped so they can sign in again with a headed browser on that profile. Never type or store passwords. Close the browser when done.
- Skip anyone whose current employment cannot be placed at the company. Flag doubts ("may have left in a restructuring"). Never guess profile URLs.

## 3. Apollo MCP (only when `outreach.tools.apollo` is true)
- Free: people search (`apollo_mixed_people_api_search`), organization lookup or enrich, job postings. Use titles and the company domain as filters.
- Credits: any reveal or match (`apollo_people_match`, `apollo_people_bulk_match`, enrich with email or phone) spends credits. Before calling, check `apollo_usage_stats_credit_usage_stats`, state the exact cost and balance, and wait for the user's OK. Surface any `mcp_credits` block after a spend.
- Go slowly: a handful of calls per company, no rapid loops. Rapid use can get an account flagged as a bot; if anything looks like a block or warning, stop and tell the user.
- Never connect a mailbox, start sequences, warmup or send through Apollo; mail goes from `identity.email` only.
- Label an address from Apollo `apollo`; verify it with Hunter before sending when quota allows (then it becomes `hunter_verified`).

## 4. Hunter.io API
Key from `HUNTER_API_KEY` or the file at `outreach.tools.hunter_key_file`. Read it into a variable at call time; never print it, never put it in chat, repos or shared files.
```
KEY=${HUNTER_API_KEY:-$(cat ~/.config/hunter/api.key)}   # the hunter_key_file path from the profile
curl -s "https://api.hunter.io/v2/account?api_key=$KEY" | jq '.data.requests'                      # quota left
curl -s "https://api.hunter.io/v2/domain-search?domain=<domain>&api_key=$KEY" | jq '.data.pattern, [.data.emails[] | {value, position, confidence, sources: (.sources|length)}]'
curl -s "https://api.hunter.io/v2/email-verifier?email=<address>&api_key=$KEY" | jq '.data | {status, result, score}'
```
- The free plan has a small monthly allowance of searches and verifications. One domain-search per company for the pattern; check the quota first.
- Run email-verifier before sending to any address that is not published. Treat only `valid` (deliverable) as `hunter_verified`. `accept_all`, `unknown` or `invalid`: do not send without the user's OK, and say which.
- No key: skip this step and label addresses by what you have.

## 5. GitHub commit authors (`gh` CLI)
```
gh api "repos/<org>/<repo>/commits?per_page=100" --jq '.[].commit.author | "\(.name) <\(.email)>"' | sort | uniq -c | sort -rn | head -20
```
- Pick the company's active public repos (`gh repo list <org> --limit 20 --source`).
- `noreply` addresses (`users.noreply.github.com`, `noreply@github.com`) and bots are not contacts.
- Company-domain addresses here are evidence for the address pattern and for who works on which code. Personal addresses (free webmail and similar) are not used.

## 6. Published inboxes
If no person fits, a published hiring inbox is a valid email target (`published`).

## Confidence labels (also `email_source` in the tracker)
| Label | Meaning | Send? |
|-|-|-|
| published | printed by the company (posting, careers, team page, ATS reply-to) | yes, on the user's go |
| hunter_verified | Hunter email-verifier returned valid | yes, on the user's go |
| apollo | revealed by Apollo, not yet verified | only after Hunter verifies, or the user's explicit OK |
| pattern_guess | built from the company pattern | only when the pattern is confirmed by more than one published address, and verified with Hunter when quota allows; otherwise the user's explicit OK |

Write each address with its label and source URL in `hiring-emails.md`. At most four personal emails per company, plus the published inbox when one exists. LinkedIn notes are a separate channel and do not count toward this cap; each person still gets at most one first touch per channel and one follow-up ever.
