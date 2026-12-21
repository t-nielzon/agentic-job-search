# Drafts, review and sending

## Draft files (app folder)

Start from `$JOB_SEARCH_HOME/templates/connection-requests.md` and `hiring-emails.md`.

`connection-requests.md`, per person: name, role, reader type (recruiter / hiring_manager / engineer / leader / other), profile URL, why them, the CONNECTION source URL (or "none found"), anything to verify, channel plan (email only, or LinkedIn note), the LinkedIn note with its Python character count. Then an optional "long shot" (e.g. founder) clearly marked, skipped people and why, sources, and a "Follow-ups" section added later.

`hiring-emails.md`, per contact: name or inbox, address, confidence label, source URL, subject, body. At most four personal emails per company (LinkedIn notes do not count toward it), plus the published inbox.

## Review copies (only with `review.mode: gdrive`)

Upload each file as a Google Doc into the role's folder under `review.gdrive.private_folder` (same folder name as the package):
```
rclone copyto connection-requests.md "<review.gdrive.rclone_remote><review.gdrive.private_folder>/<folder>/<Company> - Connection requests.md" --drive-import-formats md --drive-export-formats md
rclone copyto hiring-emails.md "<review.gdrive.rclone_remote><review.gdrive.private_folder>/<folder>/<Company> - Hiring emails.md" --drive-import-formats md --drive-export-formats md
```
The same name replaces it in place. Compare `rclone cat` of the upload with the local file. Never upload to the public folder. List the drafts in chat as well. With `review.mode: local`, the user reviews the files in the app folder.

## Gating rules
- Send only what the user approved, verbatim, after the user's explicit go in this conversation.
- Shared-file link in any text body: pause, tell the user which file to make link-shareable (only via `review.gdrive.public_folder`), and send only after the user confirms and a logged-out `curl -s -o /dev/null -w '%{http_code}' <link>` returns 200.
- One first touch per person per channel; at most one follow-up per person, ever.
- Free tools only.

## Email (job browser)
- From `identity.email`, in the job browser (`browser.mcp_name`), where the user's mailbox is logged in. Compose to the approved address, paste subject and body verbatim, attach the resume PDF from the app folder when the draft says "attached".
- After Send, confirm the "sent" confirmation, then write the status.md line and `$CRM log` (`tracking.md`).
- Never a second email to the same person without the user's go. A bounce is recorded, not retried, unless the user picks a new address.

## LinkedIn connection request (job browser)
- Only the `browser.mcp_name` browser, never a default browser server.
- Personalized notes are capped at `outreach.linkedin.note_max_chars` characters and, on free accounts, only a few personalized invitations a month (`outreach.linkedin.notes_per_month`). Read the remaining count in the "Add a note" box before each note; when it shows 0 or the note option is gone, stop and tell the user instead of sending a plain request.
- Re-count the note right before sending.
- Per person: open the profile URL; click only the control labelled exactly `Invite <Full Name> to connect` (direct anchor, or inside the profile's More menu). Sidebars ("More profiles for you", "People you may know") carry other Connect buttons; a generic text or first-match click sends a no-note invite to a stranger.
- Choose "Add a note", paste the note, check the text box shows it exactly, then Send.
- Already connected or pending: skip and report. Connect missing (Follow only): skip; never click Follow.
- LinkedIn asks for their email, shows a captcha, the weekly invitation limit, the monthly personalized-invitation limit, a people-search (commercial use) limit, any warning, or a login wall: stop and tell the user.
- Pace: one at a time, a few seconds apart, at most `outreach.linkedin.requests_per_session` requests per session.
- Afterwards check `https://www.linkedin.com/mynetwork/invitation-manager/sent/`: the count must rise by exactly the number sent. Close the browser.

## LinkedIn message (follow-ups to 1st-degree connections)
Through the Message button on their profile, approved text verbatim, same stop rules and pacing.

## LinkedIn message mechanics
- Profile pages keep a sticky-header copy of the top card inside an `inert` container. The profile owner's Message link may have no aria-label; find its `href` (`/messaging/compose/?profileUrn=...`) on the inert copy, then click the visible, non-inert `main a[href=<same>]` below the header. Sidebar "More profiles" Message links carry other people's names; never click by text.
- The chat overlay renders in a shadow root: `document.querySelector` cannot see it, but Playwright locators pierce it. Check `[class*=msg-overlay-conversation-bubble]` text contains the recipient's name in its first 60 characters and exactly one visible `div[role=textbox][contenteditable=true]`, fill, compare `innerText` with the approved text, click the visible "Send" button, then confirm the bubble shows the text and close the conversation.
- LinkedIn changes its markup often; if a selector above no longer matches, stop and tell the user rather than clicking by text.
