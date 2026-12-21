# Shortlist <yyyy-mm-dd>

Run: <lanes run, lanes skipped>. Read <n> postings, <n> new after dedupe, <n> passed the hard filters.
Hard filters: remote per `location.remote_only`; eligible from `location.country` / `location.eligible_regions`; hours within `location.work_hours`; pay at or above `pay.floor`.

## Roles

Fit score is 1-10. Video: yes / no / check at packaging. Status: to package / packaged / applied.

|#|Role|Company|Found on|Apply via|Pay|Hours from <user timezone>|Fit|Video|Status|
|-|-|-|-|-|-|-|-|-|-|
|1|[Senior Backend Engineer](https://jobs.example.com/example-corp/123)|Example Corp|Himalayas|Ashby|USD 120-150k/yr|15:00-19:00 local = 10:00-14:00 New York|8|no|to package|

## Notes per role

### 1. Example Corp - Senior Backend Engineer

- Take: small product team, async-first, the role owns the ingestion service end to end.
- Why it fits: <stack and domain match, seniority, lead bullet IDs from the bank and which profile set>.
- Gaps and flags: <hard-required tools the user has not used, vague scope, unpaid test projects, eligibility wording>.
- Pay vs floor: <posted range against `pay.floor`, contract uplift if hourly or contract>.
- Hours math: <required overlap converted to the user's zone; daylight saving note if near a switch>.
- Deadline: <expiry date if the posting has one>.
- Contact: <name (@login, email) when the role came from a GitHub hiring post, else empty>.

## Alternates

|Role|Company|Why not on the main list|
|-|-|-|
|[Platform Engineer](https://jobs.example.com/example-corp/124)|Example Corp|second role at the same company; similar scope to #1|

## Filtered out

|Reason|Count|Examples|
|-|-|-|
|Not eligible from the user's location|<n>|<company - role>|
|Hours outside the window|<n>|<company - role>|
|Pay below the floor|<n>|<company - role>|
|Closed or dead link|<n>|<company - role>|
|Marketplace (recorded as `marketplace`)|<n>|<name>|

## Coverage report

|Board or lane|Read|New|Passed|Notes|
|-|-|-|-|-|
|Himalayas|<n>|<n>|<n>|<blocks, API changes, good queries>|
|LinkedIn (browser)|<n>|<n>|<n>||
|Daily ATS queue|<n>|<n>|<n>||
|GitHub hiring posts|<n>|<n>|<n>|<queries run, recent files, real posts>|
|Brave site: searches|<n>|<n>|<n>|<queries used of the monthly budget>|
