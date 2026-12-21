---
name: outreach
description: The user's outreach to people at companies the user applies to. Finds 3-5 real contacts (recruiter, hiring manager, engineers) with free tools, drafts a value/connection/ask email (first, when a verified address exists) or a short LinkedIn note for each, files the drafts for the user's review, sends only on the user's explicit go, records every touch in status.md and the tracker (crm.py), scans the mailbox for replies and bounces, and drafts the one allowed follow-up when the tracker says it is due. Use after an application, or when the user asks to "establish connections", "find people", "reach out", "draft connection requests", "email the recruiter", "check back", "follow up", "see who accepted" or "what's due".
---

# Outreach

Goal: for each application, a reviewed set of 3-5 real people, each with a ready-to-send first touch, then at most one follow-up per person when it is due. Nothing goes out without the user's explicit go in the current conversation, and it goes out verbatim. You never follow, like, endorse, comment or post.

## Load first

1. Resolve the repo: `JOB_SEARCH_HOME` if set, else `$(dirname "$(dirname "$(readlink -f ~/.claude/skills/outreach)")")`.
2. Read `$JOB_SEARCH_HOME/config/profile.yaml`. If it is missing, stop and ask the user to copy `config/profile.example.yaml` and fill it in. Keys used here: `identity.*`, `outreach.*` (including `outreach.linkedin.*` and `outreach.tools.*`), `writing_style.*`, `review.*`, `browser.mcp_name`, `browser.profile_dir`, `paths.workspace`. If `outreach.enabled` is false, say so and stop unless the user turns it on.
3. Resolve `<workspace>` from `paths.workspace` (relative paths resolve against `$JOB_SEARCH_HOME`). The workspace is private and gitignored; never `git add` anything in it.
4. Tracker: `CRM="python3 -I $JOB_SEARCH_HOME/crm/crm.py --career-dir <workspace>"`.

Paths: app folders `<workspace>/resumes/applications/<folder>/`. Draft templates: `$JOB_SEARCH_HOME/templates/connection-requests.md` and `hiring-emails.md`.

## 1. Pick the application

- Use the company or role the user names. Otherwise the most recent application in this conversation; otherwise the newest folder whose `status.md` says "applied". If more than one fits, ask one short question first.
- Read `company-research.md`, `form-fields.md` or the letter, `resume-spec.json`, and `<workspace>/bullet-bank.md`. The VALUE line comes from these: a matching story's one-liner from the bank's "Decision stories" section (via its "Use-when index") when one fits, otherwise a vetted bullet. Never mention incidents, failures or a story's complication in outreach: cold outreach stays on relevant contributions and value.

## 2. Find people and addresses

Follow `references/discovery.md` in its order: research file and careers pages, LinkedIn (read-only, paced, the `browser.mcp_name` browser), Apollo people search (free; any credit spend needs the cost stated and the user's OK), Hunter.io (pattern + verify), GitHub commit authors, published inboxes. Aim for one or two who influence hiring (recruiter, hiring manager) and one or two engineers on the team. Confirm each still works there; never guess profile URLs. Every address gets a confidence label: `published`, `hunter_verified`, `apollo`, `pattern_guess`.

Several applications at once: at most `search.max_parallel_agents` subagents, one per company, each returning people, sources and addresses; you write every message yourself.

## 3. Draft

Follow `references/message-structure.md` (VALUE, CONNECTION, ASK; ask by reader; casing by channel; style anchors) and `references/followup-style.md` (voice, banned words, follow-up templates).

Channel per person (one first touch per person per channel, never a double tap):
- Verified address (`published` or `hunter_verified`, or a label the user OKs), with `outreach.email_first` true: email first, full value/connection/ask. No LinkedIn note after it; the email does the talking.
- No usable address: one LinkedIn note (at most `outreach.linkedin.note_max_chars` characters) carrying the full value/connection/ask, only for the one or two people who matter most at that company, and only while the month's note count stays within `outreach.linkedin.notes_per_month`.

## 4. Deliver for review

Write `connection-requests.md` and `hiring-emails.md` in the app folder from the templates (formats in `references/send-mechanics.md`) and list them in chat. With `review.mode: gdrive`, also upload both to the role's folder under `review.gdrive.private_folder`. Never the public folder.

## 5. Send (only on the user's explicit go)

Mechanics in `references/send-mechanics.md`: email from `identity.email` in the job browser; LinkedIn Connect only via the exact `Invite <Full Name> to connect` control. At most `outreach.linkedin.requests_per_session` LinkedIn requests per session; stop on any warning, limit, captcha or login wall; never click Follow. Pause before any text body that carries a shared-file link until the user makes it public and a logged-out curl returns 200. Free tools only.

## 6. Track every send

Write the `status.md` line and call `$CRM log` for each send, accept, reply, bounce and follow-up (`references/tracking.md`).

## 7. Check back and follow up

When the user says it has been a few days, or asks to check back, follow up or what's due: run the mailbox reply/bounce scan and the LinkedIn accept check, record results with `$CRM log`, then run `$CRM due` and draft only what it lists (`references/tracking.md`, templates in `references/followup-style.md`). At most `outreach.followups_per_person` follow-ups per person (default one), ever. Same review and go rule as steps 4-5.
