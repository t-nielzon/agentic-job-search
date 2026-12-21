# crm

Job-search tracker. Plain JSONL, UTF-8, dates `YYYY-MM-DD`. Python 3 standard library only.

The code lives here; the data lives in the user's private workspace, never in this repo.

## Paths

| What | Resolved from (first match wins) |
|-|-|
| career dir (workspace root) | `--career-dir`, then `$JOB_SEARCH_CAREER_DIR`, then `./career` |
| data dir | `--crm-dir`, then `$JOB_SEARCH_CRM_DIR`, then `<career-dir>/crm` |
| thresholds | `crm/config.json` (shipped defaults), then `<data-dir>/config.json` (overrides, key by key) |

Relative paths resolve against the working directory, so either run from the repo root (where `./career` is the gitignored workspace) or pass `--career-dir`:

```
CRM="python3 -I $JOB_SEARCH_HOME/crm/crm.py --career-dir <workspace>"
```

Optional environment:

| Variable | Use |
|-|-|
| `JOB_SEARCH_TZ` | IANA zone for "today" (default: the machine's local date) |
| `JOB_SEARCH_SELF_EMAIL` | the user's own sender addresses, comma-separated, so email applications record the employer inbox instead |
| `JOB_SEARCH_SELF_NAME` | the user's own first name(s), comma-separated, so correspondence headings never mistake the user for a contact |

## Files

| File | Where | What |
|-|-|-|
| `crm.py` | repo | the CLI |
| `config.json` | repo | default follow-up thresholds |
| `test_crm.py` | repo | `python3 -I -m unittest discover -s crm -v` from the repo root |
| `people.jsonl` | data dir | one row per person (`id` = `<company-slug>--<name-slug>`) |
| `touches.jsonl` | data dir | append-only event log; never edit past lines, add a correcting line |
| `applications.jsonl` | data dir | generated index, rebuilt by `backfill` |

Rows carry `origin`. `backfill` rebuilds every `origin: backfill` row from the sources and never touches `origin: live` rows. A `person --set` edit turns the row into `live`, so it survives rebuilds. Backfill still fills fields the live row left null. Running `backfill` twice gives byte-identical files.

## Commands

- `backfill`: reads `<career-dir>/resumes/applications/*/status.md`, `connection-requests.md`, `hiring-emails.md`, `correspondence.md`, `<career-dir>/job-search/seen.json` and `<career-dir>/job-search/followups.md`. It never writes to them. Prints a short summary.
- `log --kind K --channel C --company X [--person-id ID | --name N --title T --reader R --linkedin URL --email E --email-source S] [--app-folder F] [--status S] [--text T | --ref R] [--by B] [--date D]`: appends one live touch and creates the person if needed. `--by` is `claude` (sent by the agent on the user's go), `user` (sent by the user) or `them` (the other side). Defaults: `by` is `them` for inbound kinds and `claude` otherwise; `status` follows the kind; `date` is today.
- `person --id ID [--set field=value ...]`: create (needs `name` and `company`) or update a person. `--set notes=null` clears a field.
- `due [--date D]`: what needs action, grouped. A person gets at most one item per run.
- `report`: counts by kind, channel, status and stage, response rates, top companies.
- `inbox --since D`: company domains and people to check in the mailbox. Record what you find with `log --kind reply_in` or `log --kind bounce`.

## Follow-up rules (`due`)

Thresholds are in `config.json`. Applications that are rejected, dropped, deferred or withdrawn are skipped. Each person gets at most one follow-up ever: an existing `follow_up` or `thank_you` touch rules them out of the chaser rules.

| Rule | Fires when |
|-|-|
| reply owed | a `reply_in` has no later outbound touch to that company |
| offer | an `offer` touch has no later outbound touch |
| interview thank-you | an `interview` touch is at least 1 day old with no outbound touch on or after that day |
| next date passed | the employer's `next_date` is 2+ days past with no touch since (interview dates are covered by the thank-you rule) |
| accepted: follow up | an `accepted` touch is 2+ days old with no reply or outbound touch since. The hint follows the reader: engineers and other non-recruiters get the "connect me with the best person" ask, recruiters a quick look at the application, hiring managers and leaders 10 minutes on what the team needs |
| email follow-up | our `email` has had no reply, bounce or interview from that company for 5 working days |
| linkedin note after email | off by default (`linkedin_note_after_email: false`). When on: the emailed person has a LinkedIn URL and no LinkedIn touch, 1+ days after the email ("late" after 2 days) |
| mark dropped | a connection request has been neither accepted nor answered for 14 days. Log `--kind connection_request --status dropped` and send no message |
| recruiter nudge | 7 days after applying with no reply, to a contacted recruiter we can actually reach (email, or an accepted request) |
| application nudge | 10 working days after applying with no reply, to the best reachable contact (accepted first, then recruiter, hiring manager, leader, engineer). Companies whose only contacts are pending requests are listed on one "blocked" line |

## How skills call `log`

Keep writing `status.md`, `connection-requests.md`, `hiring-emails.md` and `correspondence.md` as usual. Then record the same event:

```
$CRM log --kind connection_request --channel linkedin --company "Example Corp" \
  --name "Sam Sample" --title "Director, Talent Acquisition" --reader recruiter \
  --linkedin https://www.linkedin.com/in/sam-sample/ --app-folder 2026-02-03-example-corp-swe \
  --ref 2026-02-03-example-corp-swe/connection-requests.md
$CRM log --kind accepted --channel linkedin --company "Example Corp" --person-id example-corp--sam-sample
$CRM log --kind reply_in --channel email --company "Example Corp" --person-id example-corp--sam-sample --text "..."
```

- The `--company` value must match the company in `applications.jsonl` for that folder, so the person ids line up.
- Log on the day it happens. A live touch that matches a backfill touch (same date, person, company, folder and kind) replaces it at the next `backfill`.

## Known parse limits

- `backfill` parses the line formats the skills write. Free-form prose notes are not parsed as touches; record those with `log`.
- Several messages of the same kind from the same person on the same day collapse into one touch.
- When the source gives only a first name, the name is kept as written.
- A scheduled interview is logged as `interview` on its date and assumed to have happened.
- Folders without `status.md` count as applied only when `followups.md` or `seen.json` says so; their `applied` date can be null, so the nudge rules skip them.
- `pay-log.md` is not read.
