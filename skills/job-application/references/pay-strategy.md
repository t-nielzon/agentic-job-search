# Pay strategy

For what to say in interviews and offers (phases 0-3), see `negotiation-playbook.md`.

Goal: never undersell, never go below their range, stay at market value. Every number is proposed with evidence and approved by the user before it goes on a form.

## Target

Floor: `pay.floor` (hourly, monthly, annual) in `pay.currency`. Never go below it. It is private and never written into letters or notes.

Target: never below the floor or their range. A posted range far above the floor: be satisfied with its low-mid end, checked against the market. A range near the floor: its upper end. No range: the market value for the role and company type. Don't undersell, and don't overreach on ranges far above the floor.

|Situation|Target|
|-|-|
|Range posted, far above the floor|The low-mid end of the range, after checking the range against the market.|
|Range posted, near the floor|The upper end of the range. Range top under the floor: flag or drop the role.|
|Location-zoned pay|The upper part of the zone `location.country` falls in.|
|No range, known company|Market band from their other postings with pay (Ashby `includeCompensation=true`, Greenhouse/Lever pay text), salary sites (levels.fyi, Glassdoor), remote-contractor rates for the role's seniority; ask in its upper-middle.|
|Regional board, no range posted|The no-range rule, adjusted to that board's market; propose a number and get the user's approval. Never below the floor.|
|Employer pays in another currency|Convert the floor and target at the day's rate and name the rate used. A budget below the converted floor is a warning sign: flag it.|
|Contract or hourly|`pay.contract_uplift_pct` over the employee-equivalent (the user covers taxes and benefits). Convert consistently: 160 h/month, 12 months/year.|

## Current or previous salary

- Never volunteer current or previous pay. The ask is set by the value the user brings and the scope taken on, not by a past employer's pay; a past salary only anchors the offer low.
- Optional field: leave it blank. Free text: "I'd rather focus on the scope of this role and the value I can bring; my expectation is <approved target>."
- Required number-only field: use `pay.salary_history_fallback` (converted to the field's currency and unit). If it is empty, ask the user. Use the same figure across a company's forms. The expected-pay field still follows the target rules above and never drops toward the fallback.

## How it appears

- Free-text pay fields: soft wording ("comfortable for now with the mid-to-upper band of your range; would like to learn more about the role and scope first"). With no posted range, the rate depends on scope; add a band only if the user approves.
- Number-only fields: the approved target number (`pay.approved_numbers` when set for that unit). Never state a figure without the user's approval.
- Letters and LinkedIn notes: no figures, ever.

## Pay brief (every package, in `form-fields.md` under "Pay brief")

- Posted range (verbatim, with source), unit and currency.
- Market estimate with sources and the date checked.
- Proposed target number (in the form's unit and currency) and the walk-away minimum.
- One-paragraph reasoning (which table row applied, contract uplift, conversions).
- Status: proposed / approved by the user (date).

## Pay log

Append to `<workspace>/job-search/pay-log.md` (from `templates/pay-log.md`) when a number is approved and again when a recruiter or offer number comes back: date, company, role, unit, asked, their number, outcome. Review it every few rounds to see whether asks run high or low, and propose adjustments to the targets.
