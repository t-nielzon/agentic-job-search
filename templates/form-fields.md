# Form fields: <Company> - <Role>

- Platform: <Ashby / Greenhouse / Lever / Workable / Wellfound / email / regional board>
- Form link: <url>
- Read on: <yyyy-mm-dd>, from the live form
- Required subject or keyword: <verbatim, or none>
- Attachments asked: <resume (types), cover letter, work sample, video>
- Video asked: <no / yes>

## Fields

One row per field, in form order. Single-line inputs get just a short value or URL; supporting text goes into the nearest multi-line answer.

|#|Label|Required|Type|Limit|Answer or file|
|-|-|-|-|-|-|
|1|First name|yes|single-line||<identity.full_name, first part>|
|2|Resume|yes|file (pdf, docx)||<resume file name>|
|3|LinkedIn|no|single-line||<identity.linkedin_url>|
|4|Why this company?|yes|multi-line|300 words|see application-answers.md|
|5|Expected salary|yes|number||see Pay brief (approved figure only)|

## Screening questions

- <question verbatim> (limit: <n> words) -> <answer location>

## Pay brief

- Posted range: <verbatim, with source; unit and currency; or "none posted">
- Market estimate: <band> (sources: <urls>; checked <yyyy-mm-dd>)
- Proposed target: <number in the form's unit and currency>
- Walk-away minimum: <number; never below pay.floor>
- Reasoning: <which rule applied (far above floor / near floor / no range / zoned / other currency), contract uplift, conversions used>
- Free-text wording: <soft band wording, or "Negotiable...">
- Status: <proposed / approved by the user on yyyy-mm-dd>

## Notes

- <anything odd about the form: hidden fields, required account, assessments>
