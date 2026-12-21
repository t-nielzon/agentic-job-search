# <Company>: hiring-contact emails

<!--
copy into the app folder and fill one "##" section per contact.
crm.py backfill reads this file: keep the "Address:", "Confidence:" and "Sent:" lines as shown.
at most four personal emails per company, plus the published inbox.
the example at the bottom is fictional and sits in a code block so the tracker ignores it; delete it when filling.
-->

Application: <yyyy-mm-dd>-<company>-<role> | applied <date>

## 1. <Full Name> (<title>)
- Address: <address>
- Confidence: <published | hunter_verified | apollo | pattern_guess> (<how it was found or verified>)
- Source: <URL>
- Reader type: <recruiter | hiring_manager | engineer | leader | other>
- Subject: <Role>: <identity.display_name>
- Body:

  <value / connection / ask, sentence case, under about 120 words>

  <identity.email_signature>

- Status: drafted

## Contact 2: <published inbox, e.g. careers@company>
- Address: <address>
- Confidence: published (<where it is printed>)
- Source: <URL>
- Subject: <Role>: <identity.display_name>
- Body:

  <message>

- Status: drafted

## Follow-ups
- <date> <Name>: <draft, added at check-back>

## Example (fictional)

```
## 1. Priya Placeholder (Head of Engineering)
- Address: priya@examplecorp.example
- Confidence: hunter_verified (pattern first@domain, verifier result valid)
- Source: https://examplecorp.example/team
- Reader type: hiring_manager
- Subject: Platform Engineer: Alex Example
- Body:

  Hi Priya,

  I applied for the Platform Engineer role at Example Corp this week. In my experience at Sample Labs, I built the event pipeline that moved our order processing off nightly batches, and your post on cutting deploy times made me smile: we fought the same fight.

  Would you have 10 minutes this month to chat about what the team needs from this role? My resume is attached.

  Thank you for your time!

  Alex Example
  https://www.linkedin.com/in/alex-example | https://alex.example.dev

- Sent: 2026-01-16
```
