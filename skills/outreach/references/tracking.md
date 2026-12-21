# Tracking, check-back and follow-ups

Every event goes to two places: the app folder's `status.md` (format in `$JOB_SEARCH_HOME/templates/status.md`) and the tracker.
```
CRM="python3 -I $JOB_SEARCH_HOME/crm/crm.py --career-dir <workspace>"
```
The workspace is gitignored: never `git add` it. If `crm.py` is missing or errors, still write `status.md`, tell the user, and log the event once the tracker works (`$CRM backfill` also rebuilds from `status.md`).

## status.md lines
```
- <date>: LinkedIn connection request to <Name> (<role>) <profile url> — sent
- <date>: email to <Name or inbox> <address>: sent ("Message sent")
- <date>: <Name> accepted
- <date>: <Name> follow-up sent
- <date>: <Name> still pending
```
Keep these shapes exactly: `crm.py backfill` parses them. Also note replies and bounces in plain lines, e.g. `- <date>: <Name> replied by email: "<short gist>"`.

## $CRM log, per event
Use `--app-folder <folder name under applications/>`, `--by claude` for what the agent sent on the user's go, `--by user` for what the user sent by hand, `--by them` for their events, `--ref` to the file holding the exact text. First time a person appears, pass `--name --title --reader --linkedin --email --email-source`; later, `--person-id <company-slug>--<name-slug>`.

| Event | Flags |
|-|-|
| email sent | `--kind email --channel email --status sent --ref <folder>/hiring-emails.md` |
| LinkedIn request sent | `--kind connection_request --channel linkedin --status sent --ref <folder>/connection-requests.md` |
| request accepted | `--kind accepted --channel linkedin --status accepted --by them` |
| reply received | `--kind reply_in --channel <email or linkedin> --status replied --by them --text "<short gist>"` |
| bounce | `--kind bounce --channel email --status bounced --by them --text "<bounce reason>"` |
| follow-up sent | `--kind follow_up --channel <channel> --status sent --ref <file>` |
| thank-you sent | `--kind thank_you --channel <channel> --status sent --ref <file>` |
| request dropped (not accepted in time) | `--kind connection_request --channel linkedin --status dropped` |

Example:
```
$CRM log --kind email --channel email --company "Example Corp" --name "Sam Sample" --title "Talent Partner" --reader recruiter \
  --email sam.sample@example.com --email-source hunter_verified --app-folder "<folder>" --status sent \
  --ref "<folder>/hiring-emails.md" --by claude --date 2026-01-15
```
Never edit `touches.jsonl` by hand; corrections are new `log` lines.

## Check-back (when the user says it has been a few days, or asks to check back, follow up, see who accepted, or what's due)

1. **Mailbox reply and bounce scan** (job browser, the mailbox for `identity.email`):
   - `$CRM inbox --since <date of the oldest open email>` prints the domains and people to check.
   - Search per domain, including spam (forwarded mail can land there). In Gmail: `in:anywhere from:(@<domain>) newer_than:30d`.
   - Bounces: in Gmail, `in:anywhere (from:mailer-daemon OR from:postmaster OR subject:"Delivery Status Notification" OR subject:Undeliverable) newer_than:30d`, matched to the addresses sent.
   - Read only. Record each with `$CRM log --kind reply_in` or `--kind bounce`, plus a status.md line. Summarize replies to the user; never answer without the user's go.
2. **LinkedIn accept check** (job browser, read-only, `browser_find`): for each `connection_request` with status sent, open the profile: accepted (1st degree, Message button, no Pending), still pending, or left the company. Record accepts with `$CRM log --kind accepted`. Read the user's LinkedIn messages only if the user asks. For many profiles, delegate to one subagent (final response under 2000 characters, outcomes only).
3. **Run `$CRM due`** and draft only what it lists. Default timings (from `crm/config.json`, overridable by `<workspace>/crm/config.json`):
   - LinkedIn accepted, no reply after 2 days: one follow-up by reader.
   - Email sent, no `reply_in` after 5 working days: one follow-up email.
   - Recruiter contacted, no reply 7 days after applying: one nudge.
   - LinkedIn request not accepted after 14 days: log it dropped; no message. Withdrawing it on LinkedIn only on the user's go.
   - Email sent: no LinkedIn note follows it (`linkedin_note_after_email` is off by default).
   - Application follow-ups: no reply 10 working days after applying (nudge the best contact); interview with no thank-you within 24 h; employer-given date passed by 2 days; a reply owed (a `reply_in` with no later outbound).
4. **At most one follow-up per person, ever** (`outreach.followups_per_person`). Skip anyone who replied, declined, or is already in the hiring process (tell the user instead). Templates in `followup-style.md`.
5. Write drafts under "Follow-ups" in `connection-requests.md` (LinkedIn) or `hiring-emails.md` (email), refresh the review copies when `review.mode` is `gdrive`, and show the user: due with drafts, still pending, dropped, odd cases (left the company, already replied).
6. Send on the user's explicit go only, verbatim, then record in `status.md` and `$CRM log`.

## Requests sent before the tracker
Older touches recorded only in `status.md` reach the tracker through `$CRM backfill`. A person whose first note already carried the ask gets a thank-you-style follow-up only; a person whose first note had no ask gets the reader's ask in their one follow-up. Anyone who declined gets a thank-you at most and is never contacted again; note it in the person's `notes` (`$CRM person --id <id> --set notes="declined, do not contact"`).
