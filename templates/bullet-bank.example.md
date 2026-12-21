# Bullet bank (example)

Copy to `<workspace>/bullet-bank.md` and replace every entry with your own vetted material. Everything below is fictional: Alex Example, a senior engineer at Example Corp and Sample Labs.

## How to tag claims

- Every bullet has an ID (`EC1`, `SL2`, ...) so letters, Q&A banks and prep notes can point back to it.
- **Full** is the default resume wording. **Short** is for tight length budgets. **Private** may hold confidential figures (revenue, dollar savings, customer names) and is never used in anything public.
- Put every metric in `**bold**`.
- Tag every result:
  - `[measured]`: a before/after number confirmed by the team or a dashboard. Stated plainly.
  - `[projected]`: an estimate or design target. Always written as "designed to..." or "built to...". Never upgraded to a measured claim without new evidence.
  - `[capability]`: no metric; the value is what the system can do.
- `Source:` points to the work guide (or other evidence) that backs the claim.
- `Overlap:` notes which headline figure must live in only one bullet per resume.
- Only bullets the user has vetted line by line belong here. Drafts wait in `story-candidates.md` or a scratch file.

## Profile sets

### General profile set (AI-focused roles)
- Title: Senior Applied AI Engineer
- Summary: Senior engineer with more than eight years building production systems, the last four leading LLM-backed support and data products.
- Example Corp: EC1, EC2, EC3, EC4
- Sample Labs: SL1, SL2, SL3
- Skills: Python, TypeScript, LLM Agents, RAG, Evaluation, AWS Lambda, PostgreSQL, ...

### Software engineer profile set (conventional roles)
- Title: Senior Software Engineer
- Summary: Senior backend engineer with more than eight years building event-driven services and internal platforms.
- Example Corp: EC2, EC3, EC5, EC1 (Variant)
- Sample Labs: SL1, SL2, SL3
- Notes: lead with the backend and data-platform bullets; the AI bullets use their "Variant (software engineer)" wording.

## Resume tier

### Example Corp, Lead Software Engineer (2022 - present)

**EC1** `[measured]`
- Full: Designed and built an LLM triage agent for customer support that resolves **41%** of inbound tickets without a human handoff, with a nightly eval gate on every prompt change.
- Short: Built an LLM support agent resolving **41%** of tickets end to end.
- Private: Same, plus about **$310k** a year in support headcount avoided (finance estimate, internal only).
- Variant (software engineer): Built an event-driven ticket triage service that closes **41%** of inbound tickets automatically.
- Source: work-guides/example-corp/support-agent.md, section "Measured outcome".
- Overlap: the 41% figure lives only here.

**EC2** `[measured]`
- Full: Architected an idempotent order-sync pipeline on AWS Lambda and SQS that cut duplicate records by **96%** across **3** storefront integrations.
- Short: Built an idempotent order-sync pipeline, **96%** fewer duplicates.
- Private: n/a
- Source: work-guides/example-corp/order-sync.md.

**EC3** `[projected]`
- Full: Designed and built a report automation service designed to save analysts about **6 hours** a week once rolled out to all regions.
- Short: Built report automation designed to save **6 hours** a week.
- Source: work-guides/example-corp/reports.md, section "Projection".
- Note: projected; never write "saves" until a measured outcome is recorded.

**EC4** `[capability]`
- Full: Led the rollout of a parallel-run harness that replays live traffic beside the production model before any prompt or model change ships.
- Short: Led a parallel-run harness for safe model changes.
- Source: work-guides/example-corp/eval-harness.md.

**EC5** `[measured]`
- Full: Designed a queue-based scheduler for **12** recurring jobs, with retries and alerts, so missed runs went from weekly to **0** in two quarters.
- Short: Designed a queue scheduler for **12** jobs, **0** missed runs.
- Source: work-guides/example-corp/scheduler.md.

### Sample Labs, Full-Stack Engineer (2018 - 2022)

**SL1** `[measured]`
- Full: Built **20** client web apps in React and Node.js, raising average client satisfaction scores by **30%** in post-launch surveys.
- Short: Built **20** client web apps, **30%** satisfaction gain.
- Source: work-guides/sample-labs/overview.md.

**SL2** `[capability]`
- Full: Designed a shared component library adopted by every client project, so new builds started from tested, accessible parts.
- Short: Designed the shared component library.
- Source: work-guides/sample-labs/components.md.

**SL3** `[measured]`
- Full: Led performance work on a booking site that cut median page load from **4.2 s** to **1.6 s**.
- Short: Cut median page load from **4.2 s** to **1.6 s**.
- Source: work-guides/sample-labs/perf.md.

## Interview tier (never on the resume)

Material for interview prep, call replies and follow-ups only.

- **EC1-i** Prompt versioning: every prompt is a versioned file; the eval gate compares a golden set of **200** tickets before merge. Source: work-guides/example-corp/support-agent.md, section "Evaluation".
- **EC2-i** Why SQS FIFO was rejected: throughput limits at peak; chose idempotency keys plus a dedupe table instead. Source: work-guides/example-corp/order-sync.md.
- **SL3-i** The slow page was caused by an unbounded image carousel; the fix was lazy loading plus a CDN resize rule.

## Decision stories

### Use-when index

|Story|Use when the posting or question is about|
|-|-|
|DS1|LLM agents, evaluation, safe rollout, AI in production|
|DS2|distributed systems, data integrity, integrations|
|DS3|failure, a mistake, learning under pressure|

### DS1: Shipping an LLM support agent safely
- Status: approved 2026-01-15
- Your role: sole engineer on the agent; product owner set the scope ("I")
- Impact: **41%** of tickets resolved without handoff (EC1).
- Situation: Support backlog doubled in a quarter; the team wanted automation without risking wrong answers to customers.
- Judgment call: Whether to launch the agent live or run it beside the live system first.
- Options weighed: full launch behind a feature flag; parallel run with human review; rules-only triage.
- Why: A parallel run gave real traffic data without customer risk, and the eval gate made every later change measurable.
- Tools and workflow: golden-set eval gate, parallel run with gate modes off / record-only / enforce, careful code review.
- Result: Enforce mode after three weeks of record-only data; **41%** resolution held over the next quarter.
- Complication: An early prompt change dropped accuracy; the eval gate caught it before release.
- Lesson: Treat prompts like code: versioned, tested, gated.
- Follow-ups: How the golden set was built; how drift is detected.
- Numbers: 41% (measured). Never say: dollar savings, customer names.
- One-liner: I built a support agent that resolves 41% of tickets on its own, and it shipped through a parallel run so customers never saw a bad answer.
- Letter: At Example Corp I built a support agent that now resolves 41% of tickets without a handoff. Before it went live, I ran it beside the live system and gated every change on an evaluation set, so the team could trust each release.
- Spoken 30 s: (about 75 words, same facts, said aloud)

### DS2: Ending duplicate orders
- Status: approved 2026-01-15
- Your role: designed and led; two engineers built connectors with me ("we" for the build, "I" for the design)
- Impact: **96%** fewer duplicate records (EC2).
- Situation / Judgment call / Options weighed / Why / Tools and workflow / Result / Complication / Lesson / Follow-ups / Numbers / Never say / One-liner / Letter / Spoken 30 s: same fields as DS1.

### DS3: (add a failure or pressure story the user approves)

## Personal projects

Approved items for "Projects" sections and portfolio fields. Evidence for their tools only, never placed under an employer.

- **Trail Planner** (React, Zustand, Vite): a route planner for day hikes. Live: https://trail-planner.example.com. Source: https://github.com/alex-example/trail-planner.
- **Docs Bot** (Python, FastAPI, pgvector): a small RAG service over a team wiki. Source: https://github.com/alex-example/docs-bot.

## Self-reported skills

Skills the user has studied or used outside work. Allowed in the skills list and summary, never in employer bullets. Interview answers stay at fundamentals level.

- Go (daily practice), Kubernetes (course and home lab), Terraform (personal projects).
