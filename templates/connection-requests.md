# <Company>: LinkedIn connection requests

<!--
copy into the app folder and fill one "##" section per person.
crm.py backfill reads this file: keep the "Role:", "Reader type:", profile URL and "Sent:" lines as shown.
the example at the bottom is fictional and sits in a code block so the tracker ignores it; delete it when filling.
-->

Application: <yyyy-mm-dd>-<company>-<role> | applied <date>
Notes this month: <used> of <outreach.linkedin.notes_per_month>

## 1. <Full Name> (<recruiter | hiring_manager | engineer | leader | other>)
- Role: <current title> at <Company>
- Reader type: <recruiter | hiring_manager | engineer | leader | other>
- Profile: <https://www.linkedin.com/in/...>
- Why them: <one line>
- Connection source: <public post or talk URL, or "none found">
- Verify: <anything doubtful, e.g. may have left>
- Channel plan: <email only (see hiring-emails.md) | LinkedIn note>
- Note (<n> chars, counted with Python):
  > <note text>
- Status: drafted

## Long shot: <Full Name> (leader)
- Role: <title> at <Company>
- Reader type: leader
- Profile: <URL>
- Why them: <one line>
- Note (<n> chars):
  > <note text>
- Status: drafted

## Skipped
- <Name> (<URL>): <reason, e.g. left the company>

## Sources
- <URLs used>

## Follow-ups
- <date> <Name>: <draft, added at check-back>

## Example (fictional)

```
## 1. Sam Sample (recruiter)
- Role: Talent Partner at Example Corp
- Reader type: recruiter
- Profile: https://www.linkedin.com/in/sam-sample/
- Why them: posts the engineering openings and owns the platform role
- Connection source: https://www.linkedin.com/posts/sam-sample-hiring-week (talked about a hiring week)
- Verify: none
- Channel plan: LinkedIn note (no verified address found)
- Note (182 chars, counted with Python):
  > hi Sam, i'm Alex, a backend engineer. i just applied for the platform engineer role. i build event pipelines at scale. would you be open to a quick look at my application? thank you!
- Sent: 2026-01-16
```
