import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crm  # noqa: E402

D = dt.date.fromisoformat


class StatusLineParsing(unittest.TestCase):
    def one(self, body):
        return crm.parse_status_body(body)

    def test_connection_request_dash_format(self):
        ev = self.one("LinkedIn connection request to Riley Example (co-founder and CTO) "
                      "https://www.linkedin.com/in/riley-example-0001 — sent")[0]
        self.assertEqual((ev["t"], ev["name"], ev["title"], ev["sent"]),
                         ("connection", "Riley Example", "co-founder and CTO", True))
        self.assertEqual(ev["url"], "https://www.linkedin.com/in/riley-example-0001")

    def test_connection_request_colon_format(self):
        ev = self.one("LinkedIn connection request to Sam Sample (Director, Talent Acquisition) "
                      "https://www.linkedin.com/in/samsample/: sent (verified on sent page)")[0]
        self.assertEqual(ev["url"], "https://www.linkedin.com/in/samsample/")
        self.assertTrue(ev["sent"])
        ev = self.one("LinkedIn connection request to Jordan Test (Co-founder, CTO) "
                      "https://www.linkedin.com/in/jordantest/: sent with note (286 chars)")[0]
        self.assertEqual(ev["title"], "Co-founder, CTO")

    def test_connection_request_nested_parens_and_skipped(self):
        ev = self.one("LinkedIn connection request to Max A. (Maxwell Avery) (senior AI platform architect) "
                      "https://www.linkedin.com/in/maxwell-avery/ — sent")[0]
        self.assertEqual((ev["name"], ev["title"]), ("Maxwell Avery", "senior AI platform architect"))
        ev = self.one("LinkedIn connection request to Casey Demo (founding engineer, memory (search LinkedIn by name)) "
                      "https://www.linkedin.com/in/casey-demo/ — sent")[0]
        self.assertEqual(ev["title"], "founding engineer, memory")
        ev = self.one("LinkedIn connection request to Morgan Placeholder (recruiter) https://www.linkedin.com/in/morgan-placeholder/"
                      " — skipped: not matched (profile shows Other Corp)")[0]
        self.assertFalse(ev["sent"])

    def test_email_lines(self):
        ev = self.one('email to Sam Sample sam.sample@example.com: sent ("Message sent")')[0]
        self.assertEqual((ev["name"], ev["address"], ev["sent"]), ("Sam Sample", "sam.sample@example.com", True))
        ev = self.one("email to Examplesoft info@examplesoft.example (published inbox): sent from alex.example@example.com")[0]
        self.assertEqual(ev["address"], "info@examplesoft.example")
        self.assertTrue(crm.is_inbox_name(ev["name"], "Examplesoft", ev["address"]))
        self.assertTrue(crm.is_inbox_name("Widget Co hiring team", "Widget Co", "hr@widgetco.example"))
        self.assertFalse(crm.is_inbox_name("Taylor Founder", "Growthly", "hello@growthly.example"))

    def test_applied_variants(self):
        ev = self.one("applied (the user submitted).")[0]
        self.assertEqual((ev["t"], ev["by"]), ("applied", "user"))
        ev = self.one("applied via Ashby form. https://jobs.ashbyhq.com/examplecorp/0001/application")[0]
        self.assertEqual((ev["method"], ev["url"]), ("Ashby", "https://jobs.ashbyhq.com/examplecorp/0001/application"))
        ev = self.one("applied by Claude via email (alex.example@example.com to careers@examplecorp.example) on the user's go (2026-10-29)")[0]
        self.assertEqual((ev["method"], ev["by"]), ("email", "claude"))
        ev = self.one("applied by the user on Wellfound (negotiable salary line).")[0]
        self.assertEqual(ev["method"], "Wellfound")
        ev = self.one("the user confirmed the user already applied on Wellfound (submit date not recorded).")[0]
        self.assertEqual(ev["t"], "applied")

    def test_stage_lines(self):
        self.assertEqual(self.one("dropped (on-site in San Francisco).")[0]["stage"], "dropped")
        self.assertEqual(self.one("deferred by the user. Package kept as is")[0]["stage"], "deferred")
        self.assertEqual(self.one("on hold by the user's call. Not submitted.")[0]["stage"], "deferred")
        self.assertEqual(self.one('vendor dashboard shows "Did not qualify".')[0]["t"], "rejection")
        # a bot wall rejecting a form submit is not an employer rejection
        self.assertEqual(self.one("Comeet form rejected the submission (HTTP 423) three times"), [])
        # a dropped resume line inside an applied line must not drop the application
        evs = self.one("applied via Wellfound. Resume-link line dropped (no file field)")
        self.assertEqual([e["t"] for e in evs], ["applied"])

    def test_reply_and_interview_lines(self):
        evs = self.one('Jamie Q Sample accepted and replied on LinkedIn (3:18 PM): "Can I see your CV". '
                       "Reply sent by Claude on the user's go (4:37 PM)")
        self.assertEqual([e["t"] for e in evs], ["accepted", "reply_in", "outbound"])
        self.assertEqual(evs[2]["name"], "Jamie Q Sample")
        evs = self.one("Pat Recruiter (HR & Admin Officer, pat@exampleco.example) invited the user to an initial interview")
        self.assertEqual((evs[0]["t"], evs[0]["email"], evs[0]["title"]),
                         ("reply_in", "pat@exampleco.example", "HR & Admin Officer"))
        evs = self.one("the user booked the Exampleco General Interview with Pat Recruiter via Calendly: Fri 2026-10-30, 2:00 pm")
        iv = [e for e in evs if e["t"] == "interview"][0]
        self.assertEqual((iv["held"], iv["when"]), (False, "2026-10-30"))
        iv = [e for e in self.one("interview held. The user walked through the workflow") if e["t"] == "interview"][0]
        self.assertTrue(iv["held"])
        evs = self.one("LinkedIn notes sent to Lee Ann Example and Drew Neri Sample. Drew replied and offered to "
                       "pass the interest to the team; the user sent the thank-you.")
        self.assertEqual(evs[0]["names"], ["Lee Ann Example", "Drew Neri Sample"])
        self.assertEqual([e["t"] for e in evs[1:]], ["reply_in", "outbound"])
        self.assertEqual(evs[2]["kind"], "thank_you")

    def test_split_lines_dates(self):
        text = ("# Status: Acme, Engineer\n\n- 2026-10-29: packaged, awaiting the user's review.\n"
                "applied by Claude via Greenhouse on the user's go.\n- 2026-10-29 12:24: Jo Ann (HR) invited the user to an interview\n"
                "- 2026-10-27 evening: delivery ahead of schedule\n- Next: wait\n")
        rows = list(crm.split_status_lines(text, "2026-10-01"))
        self.assertEqual([r[0] for r in rows], ["2026-10-29", "2026-10-29", "2026-10-29", "2026-10-27"])
        self.assertTrue(rows[1][1].startswith("applied by Claude"))


class OtherSources(unittest.TestCase):
    def test_request_file(self):
        text = ("# Acme: LinkedIn connection requests (sent 2026-10-29)\n\n### Sam Sample\n"
                "- Role: Director, Talent Acquisition at Acme (6 months)\n- Profile: https://www.linkedin.com/in/samsample/\n"
                "- Sent: 2026-10-29 (verified)\n- Reader type: recruiter: pass to hiring team\n\n"
                "## 2. Robin Founder, co-founder and CTO (leader)\n- URL: https://www.linkedin.com/in/robinfounder/\n\n"
                "## Skipped\n- Someone Else (https://www.linkedin.com/in/x/)\n"
                "## Follow-ups\n- none yet\n"
                "## Example (fictional)\n```\n### Pat Example\n- Sent: 2026-10-29\n```\n")
        people = crm.parse_request_file(text)
        self.assertEqual([p["name"] for p in people], ["Sam Sample", "Robin Founder"])
        self.assertEqual((people[0]["reader"], people[0]["sent"], people[0]["title"]),
                         ("recruiter", True, "Director, Talent Acquisition"))
        self.assertEqual((people[1]["reader"], people[1]["sent"]), ("leader", False))

    def test_hiring_emails(self):
        text = ("# Acme: hiring-contact emails\n\n## 1. Sam Sample (Director, Talent Acquisition)\n"
                "- Address: sam.sample@acme.example\n- Sent: 2026-10-29 (\"Message sent\")\n- Confidence: guessed from pattern\n\n"
                "## Contact 1: info@acme.example\n- Confidence: published (general inbox)\n\n## Safer alternative\nx@y.com\n"
                "```\n## Pat Example\n- Address: pat@acme.example\n```\n")
        rows = crm.parse_hiring_emails(text)
        self.assertEqual([(r["name"], r["address"], r["email_source"], r["sent"]) for r in rows],
                         [("Sam Sample", "sam.sample@acme.example", "pattern_guess", True),
                          ("info@acme.example", "info@acme.example", "published", False)])

    def test_correspondence(self):
        text = ("# Correspondence: Acme\n\n## 2026-10-22, email, Jan Example <jan@acme.example> (Recruitment Lead)\n"
                "- Them (12:00 AM): invite to book a call\n\n## 2026-10-22, sent by the user\n"
                '- LinkedIn to Dee Sample: "thank you so much, Dee!"\n- Email to Jan Example (reply in thread): "Hi Jan"\n\n'
                "## 2026-10-23 11:52 PM UTC: Lee Ann Example\n> Thank you, Alex!\n\n"
                "## 2026-10-24: the user's reply (sent)\nOffered two slots.\n\n## Draft reply (to send): `x.md`\n")
        evs = crm.parse_correspondence(text)
        got = [(e["date"], e["kind"], e["by"], e["name"], e["channel"]) for e in evs]
        self.assertEqual(got, [
            ("2026-10-22", "reply_in", "them", "Jan Example", "email"),
            ("2026-10-22", None, "user", "Dee Sample", "linkedin"),
            ("2026-10-22", None, "user", "Jan Example", "email"),
            ("2026-10-23", "reply_in", "them", "Lee Ann Example", "email"),
            ("2026-10-24", None, "user", "Lee Ann Example", "email"),
        ])
        self.assertEqual(evs[0]["email"], "jan@acme.example")


def make_career(root):
    apps = root / "resumes" / "applications"
    a = apps / "2026-10-29-acme-senior-engineer"
    a.mkdir(parents=True)
    (a / "status.md").write_text(
        "- 2026-10-29: packaged, awaiting the user's review. https://acme.example/jobs/1\n"
        "applied by Claude via Greenhouse on the user's go.\n"
        "- 2026-10-29: LinkedIn connection request to Sam Sample (Recruiter) https://www.linkedin.com/in/mf/: sent\n"
        "- 2026-10-29: email to Sam Sample sam.sample@acme.example: sent\n", encoding="utf-8")
    b = apps / "2026-10-16-beta-ai-engineer"
    b.mkdir(parents=True)
    (b / "status.md").write_text("- 2026-10-17: dropped (on-site).\n", encoding="utf-8")
    js = root / "job-search"
    js.mkdir()
    (js / "seen.json").write_text(json.dumps([
        {"company": "Acme", "title": "Senior Engineer", "url": "https://acme.example/jobs/1", "verdict": "applied",
         "run": "2026-10-29", "applied": "2026-10-29"},
        {"company": "Gamma", "title": "Engineer", "url": "https://gamma.example/j", "verdict": "applied", "run": "2026-10-20",
         "applied": "2026-10-20"}]), encoding="utf-8")
    (js / "followups.md").write_text("|Item|Status|Next action|\n|-|-|-|\n|Acme|applied|wait|\n", encoding="utf-8")


class BackfillIdempotent(unittest.TestCase):
    def test_twice_identical_and_live_rows_survive(self):
        with tempfile.TemporaryDirectory() as tmp:
            career, crm_dir = Path(tmp) / "career", Path(tmp) / "career" / "crm"
            make_career(career)
            files = ["people.jsonl", "touches.jsonl", "applications.jsonl"]
            crm.backfill(career, crm_dir, D("2026-10-30"))
            first = {f: (crm_dir / f).read_bytes() for f in files}
            crm.backfill(career, crm_dir, D("2026-10-30"))
            self.assertEqual(first, {f: (crm_dir / f).read_bytes() for f in files})

            apps = {a["app_folder"]: a for a in crm.read_jsonl(crm_dir / "applications.jsonl")}
            self.assertEqual(apps["2026-10-29-acme-senior-engineer"]["stage"], "applied")
            self.assertEqual(apps["2026-10-16-beta-ai-engineer"]["stage"], "dropped")
            self.assertIn("seen:gamma--engineer", apps)

            argv = ["--career-dir", str(career), "--crm-dir", str(crm_dir)]
            quiet = contextlib.redirect_stdout(io.StringIO())
            quiet.__enter__()
            crm.main(argv + ["log", "--kind", "reply_in", "--channel", "email", "--company", "Acme",
                             "--person-id", "acme--sam-sample", "--app-folder", "2026-10-29-acme-senior-engineer",
                             "--date", "2026-10-30", "--text", "thanks, reviewing"])
            crm.main(argv + ["log", "--kind", "connection_request", "--channel", "linkedin", "--company", "Acme",
                             "--name", "Ana Example", "--title", "Engineering Manager", "--date", "2026-10-30"])
            crm.main(argv + ["person", "--id", "acme--sam-sample", "--set", "notes=prefers email"])
            quiet.__exit__(None, None, None)
            crm.backfill(career, crm_dir, D("2026-10-30"))
            touches = crm.read_jsonl(crm_dir / "touches.jsonl")
            live = [t for t in touches if t["origin"] == "live"]
            self.assertEqual([t["kind"] for t in live], ["reply_in", "connection_request"])
            people = {p["id"]: p for p in crm.read_jsonl(crm_dir / "people.jsonl")}
            self.assertEqual(people["acme--sam-sample"]["notes"], "prefers email")
            self.assertEqual(people["acme--sam-sample"]["linkedin_url"], "https://www.linkedin.com/in/mf/")
            self.assertEqual(people["acme--ana-example"]["reader"], "hiring_manager")
            apps = {a["app_folder"]: a for a in crm.read_jsonl(crm_dir / "applications.jsonl")}
            self.assertEqual(apps["2026-10-29-acme-senior-engineer"]["stage"], "screening")
            again = {f: (crm_dir / f).read_bytes() for f in files}
            crm.backfill(career, crm_dir, D("2026-10-30"))
            self.assertEqual(again, {f: (crm_dir / f).read_bytes() for f in files})


def person(pid, reader="recruiter", email=None, linkedin=None, company="Acme"):
    return {"id": pid, "name": pid, "company": company, "title": None, "reader": reader, "linkedin_url": linkedin,
            "email": email, "email_source": None, "app_folder": "f", "added": "2026-10-01", "origin": "backfill",
            "notes": None}


def touch(date, kind, pid=None, by="claude", status="sent", channel="linkedin", company="Acme"):
    return {"date": date, "person_id": pid, "company": company, "app_folder": "f", "channel": channel, "kind": kind,
            "status": status, "text": None, "ref": None, "by": by, "origin": "backfill"}


def app(applied=None, stage="applied", next_date=None, company="Acme"):
    return {"app_folder": "f", "company": company, "role": "r", "applied": applied, "method": None, "url": None,
            "stage": stage, "next_date": next_date, "last_touch": None}


class DueRules(unittest.TestCase):
    cfg = dict(crm.DEFAULT_CONFIG)

    def groups(self, people, touches, apps, day):
        return [(i["group"], i["person_id"]) for i in crm.due_items(people, touches, apps, D(day), self.cfg)]

    def test_accepted_followup_after_two_days(self):
        p = [person("p", reader="engineer")]
        t = [touch("2026-10-20", "connection_request", "p"), touch("2026-10-21", "accepted", "p", by="them")]
        a = [app(stage="packaged")]
        self.assertEqual(self.groups(p, t, a, "2026-10-22"), [])
        self.assertEqual(self.groups(p, t, a, "2026-10-23"), [("accepted: follow up", "p")])

    def test_email_followup_after_five_working_days(self):
        p = [person("p", email="p@acme.example")]
        t = [touch("2026-10-23", "email", "p", channel="email")]  # friday
        a = [app(stage="packaged")]
        self.assertEqual(self.groups(p, t, a, "2026-10-29"), [])  # 4 working days
        self.assertEqual(self.groups(p, t, a, "2026-10-30"), [("email follow-up", "p")])
        replied = t + [touch("2026-10-26", "reply_in", "p", by="them", status="replied", channel="email")]
        self.assertNotIn(("email follow-up", "p"), self.groups(p, replied, a, "2026-10-30"))

    def test_recruiter_nudge_after_seven_days(self):
        p = [person("p", email="p@acme.example")]
        t = [touch("2026-10-20", "application", by="user", channel="form"),
             touch("2026-10-29", "email", "p", channel="email")]
        a = [app(applied="2026-10-20")]
        self.assertEqual(self.groups(p, t, a, "2026-10-26"), [])
        self.assertEqual(self.groups(p, t, a, "2026-10-27"), [("recruiter nudge", "p")])

    def test_connection_dropped_after_fourteen_days(self):
        p = [person("p", reader="engineer")]
        t = [touch("2026-10-17", "connection_request", "p")]
        a = [app(stage="packaged")]
        self.assertEqual(self.groups(p, t, a, "2026-10-30"), [])
        self.assertEqual(self.groups(p, t, a, "2026-10-31"), [("mark dropped", "p")])
        dropped = t + [touch("2026-10-31", "connection_request", "p", status="dropped")]
        self.assertEqual(self.groups(p, dropped, a, "2026-11-01"), [])

    def test_application_nudge_after_ten_working_days(self):
        p = [person("p", reader="engineer", email="p@acme.example")]
        t = [touch("2026-10-16", "application", by="user", channel="form"),
             touch("2026-10-16", "email", "p", channel="email"),
             touch("2026-10-23", "follow_up", "p", channel="email")]
        a = [app(applied="2026-10-16")]
        # the follow-up already used this person's single allowed chaser
        self.assertEqual(self.groups(p, t, a, "2026-10-30"), [("application nudge", None)])
        # without the earlier chaser the email rule claims the person first, so no second item
        self.assertEqual(self.groups(p, t[:2], a, "2026-10-30"), [("email follow-up", "p")])
        q = p + [person("q", reader="leader", linkedin="https://www.linkedin.com/in/q/")]
        tq = t[:1] + [touch("2026-10-16", "connection_request", "q"), touch("2026-10-18", "accepted", "q", by="them"),
                      touch("2026-10-18", "linkedin_message", "q", by="user")]
        self.assertEqual(self.groups(q, tq, a, "2026-10-29"), [])
        self.assertEqual(self.groups(q, tq, a, "2026-10-30"), [("application nudge", "q")])

    def test_application_nudge_blocked_without_channel(self):
        p = [person("p", reader="engineer")]
        t = [touch("2026-10-16", "application", by="user", channel="form"),
             touch("2026-10-20", "connection_request", "p")]
        a = [app(applied="2026-10-16")]
        items = crm.due_items(p, t, a, D("2026-10-30"), self.cfg)
        self.assertEqual([i["group"] for i in items], ["application nudge"])
        self.assertIn("check-back", items[0]["action"])

    def test_interview_thank_you_next_date_and_reply_owed(self):
        p = [person("p", email="p@acme.example")]
        iv = [touch("2026-10-27", "interview", by="user", status="done", channel="call")]
        a = [app(applied="2026-10-20", stage="interview")]
        self.assertEqual(self.groups(p, iv, a, "2026-10-27"), [])
        self.assertEqual(self.groups(p, iv, a, "2026-10-28"), [("interview thank-you", None)])
        thanked = iv + [touch("2026-10-27", "thank_you", "p", by="user", channel="email")]
        self.assertEqual(self.groups(p, thanked, a, "2026-10-28"), [])
        a2 = [app(applied="2026-10-20", stage="screening", next_date="2026-10-25")]
        self.assertEqual(self.groups(p, [], a2, "2026-10-27"), [("next date passed", None)])
        r = [touch("2026-10-28", "reply_in", "p", by="them", status="replied", channel="email")]
        self.assertEqual(self.groups(p, r, a2, "2026-10-28"), [("reply owed", "p")])
        answered = r + [touch("2026-10-28", "email", "p", by="user", channel="email")]
        self.assertEqual(self.groups(p, answered, [app(applied="2026-10-20", stage="screening")], "2026-10-28"), [])

    def test_offer(self):
        p = [person("p")]
        t = [touch("2026-10-28", "offer", "p", by="them", status="done", channel="email")]
        self.assertIn(("offer", "p"), self.groups(p, t, [app(applied="2026-10-01", stage="offer")], "2026-10-29"))

    def test_linkedin_note_after_email(self):
        p = [person("p", email="p@acme.example", linkedin="https://www.linkedin.com/in/p/")]
        t = [touch("2026-10-28", "email", "p", channel="email")]
        a = [app(stage="packaged")]
        # off by default: the email is the first touch on its own
        self.assertEqual(self.groups(p, t, a, "2026-10-29"), [])
        self.cfg = dict(crm.DEFAULT_CONFIG, linkedin_note_after_email=True)
        self.assertEqual(self.groups(p, t, a, "2026-10-28"), [])
        self.assertEqual(self.groups(p, t, a, "2026-10-29"), [("linkedin note after email", "p")])

    def test_closed_application_suppresses(self):
        p = [person("p", reader="engineer")]
        t = [touch("2026-10-01", "connection_request", "p")]
        self.assertEqual(self.groups(p, t, [app(stage="dropped")], "2026-10-30"), [])

    def test_working_days(self):
        self.assertEqual(crm.working_days_between(D("2026-10-23"), D("2026-10-30")), 5)
        self.assertEqual(crm.working_days_between(D("2026-10-16"), D("2026-10-30")), 10)


class PathsAndConfig(unittest.TestCase):
    def test_defaults_relative_to_working_dir(self):
        career, data = crm.resolve_paths(env={})
        self.assertEqual((career, data), (Path("career"), Path("career") / "crm"))

    def test_env_career_dir_moves_the_data_dir(self):
        career, data = crm.resolve_paths(env={"JOB_SEARCH_CAREER_DIR": "/tmp/ws"})
        self.assertEqual((career, data), (Path("/tmp/ws"), Path("/tmp/ws/crm")))

    def test_env_crm_dir_and_flags(self):
        env = {"JOB_SEARCH_CAREER_DIR": "/tmp/ws", "JOB_SEARCH_CRM_DIR": "/tmp/data"}
        self.assertEqual(crm.resolve_paths(env=env), (Path("/tmp/ws"), Path("/tmp/data")))
        # flags beat the environment
        self.assertEqual(crm.resolve_paths("/a", "/b", env=env), (Path("/a"), Path("/b")))
        self.assertEqual(crm.resolve_paths("/a", env={}), (Path("/a"), Path("/a/crm")))

    def test_data_dir_config_overrides_shipped_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(crm.load_config(tmp)["connection_drop_days"], 14)
            (Path(tmp) / "config.json").write_text('{"connection_drop_days": 21}', encoding="utf-8")
            cfg = crm.load_config(tmp)
            self.assertEqual((cfg["connection_drop_days"], cfg["email_followup_working_days"]), (21, 5))

    def test_own_sender_address_is_not_the_employer_inbox(self):
        line = "applied by Claude via email (alex.example@example.com to careers@examplecorp.example)"
        with unittest.mock.patch.dict(os.environ, {"JOB_SEARCH_SELF_EMAIL": "Alex.Example@example.com"}):
            self.assertEqual(crm.parse_status_body(line)[0]["to"], "careers@examplecorp.example")


if __name__ == "__main__":
    unittest.main()
