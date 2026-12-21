#!/usr/bin/env python3
"""job-search tracker: people, touches and an application index in plain jsonl.

run as `python3 -I crm/crm.py [--career-dir DIR] [--crm-dir DIR] <command>` from any directory.

paths resolve in this order:
- career dir: --career-dir, then $JOB_SEARCH_CAREER_DIR, then ./career
- crm data dir: --crm-dir, then $JOB_SEARCH_CRM_DIR, then <career dir>/crm
thresholds: crm/config.json next to this script, overridden key by key by a config.json in the data dir.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

# the shipped defaults live beside the code; tracker data lives in the user's private workspace
CODE_DIR = Path(__file__).resolve().parent
DEFAULT_CAREER_DIR = "career"

DEFAULT_CONFIG = {
    "accepted_followup_days": 2,
    "email_followup_working_days": 5,
    "recruiter_nudge_days": 7,
    "connection_drop_days": 14,
    "application_nudge_working_days": 10,
    "interview_thank_you_days": 1,
    "next_date_grace_days": 2,
    "email_note_min_days": 1,
    "email_note_max_days": 2,
    # a linkedin note after an email doubles the first touch, so it is opt-in
    "linkedin_note_after_email": False,
}

# who logged an outbound touch: the agent on the user's go, the user by hand, or the other side
BY_VALUES = ["claude", "user", "them"]
OURS = ("claude", "user")

PEOPLE_FIELDS = ["id", "name", "company", "title", "reader", "linkedin_url", "email",
                 "email_source", "app_folder", "added", "origin", "notes"]
TOUCH_FIELDS = ["date", "person_id", "company", "app_folder", "channel", "kind", "status",
                "text", "ref", "by", "origin"]
APP_FIELDS = ["app_folder", "company", "role", "applied", "method", "url", "stage",
              "next_date", "last_touch"]

KINDS = ["connection_request", "linkedin_message", "email", "follow_up", "thank_you",
         "application", "reply_in", "accepted", "bounce", "interview", "offer", "rejection",
         "post", "comment", "reaction"]
CHANNELS = ["linkedin", "email", "form", "call", "other"]
STATUSES = ["sent", "accepted", "replied", "bounced", "no_answer", "dropped", "done"]
READERS = ["recruiter", "hiring_manager", "engineer", "leader", "other"]
EMAIL_SOURCES = ["published", "hunter_verified", "apollo", "pattern_guess", "csv"]

# kinds that count as us reaching out; used for "reply owed" and follow-up suppression
OUTBOUND_KINDS = {"connection_request", "linkedin_message", "email", "follow_up", "thank_you"}
INBOUND_KINDS = {"reply_in", "accepted", "bounce", "interview", "offer", "rejection"}

PROGRESS = {"packaged": 0, "applied": 1, "screening": 2, "interview": 3, "offer": 4}
TERMINAL = {"rejected", "dropped", "deferred", "withdrawn"}

DATE = r"\d{4}-\d{2}-\d{2}"
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL_RE = re.compile(r"https?://[^\s)>\"']+")
LINKEDIN_RE = re.compile(r"https?://(?:[a-z]{2,3}\.)?(?:www\.)?linkedin\.com/in/[^\s)>\"'/]+/?", re.I)
GENERIC_INBOXES = {"info", "contact", "hr", "jobs", "job", "careers", "career", "hello", "admin",
                   "team", "talent", "recruiting", "recruitment", "hiring", "people", "support"}
# ats hosts never identify the employer, so inbox scans must not suggest them
ATS_HOSTS = ("greenhouse.io", "ashbyhq.com", "lever.co", "wellfound.com", "linkedin.com",
             "recruitee.com", "bamboohr.com", "careers-page.com", "gem.com",
             "breezy.hr", "jobdiva.com", "comeet", "firststage.co", "weworkremotely.com",
             "dover.com", "himalayas.app", "manatal.com", "workable.com", "binary.so")


# ---------------------------------------------------------------- basics

def today_local():
    tz = os.environ.get("JOB_SEARCH_TZ")
    if tz:
        try:
            from zoneinfo import ZoneInfo
            return dt.datetime.now(ZoneInfo(tz)).date()
        except Exception:
            # tzdata can be missing on minimal installs; the machine clock is the next best guess
            pass
    return dt.date.today()


def self_emails():
    """the user's own sender addresses, so email applications record the employer inbox instead."""
    raw = os.environ.get("JOB_SEARCH_SELF_EMAIL", "")
    return {e.strip().lower() for e in raw.split(",") if e.strip()}


def self_names():
    """the user's own first names, so correspondence headings never mistake the user for a contact."""
    raw = os.environ.get("JOB_SEARCH_SELF_NAME", "")
    return {n.strip().split()[0] for n in raw.split(",") if n.strip()}


def resolve_paths(career_dir=None, crm_dir=None, env=None):
    """career and crm data dirs from flags, then env, then defaults relative to the working dir."""
    env = os.environ if env is None else env
    career = Path(career_dir or env.get("JOB_SEARCH_CAREER_DIR") or DEFAULT_CAREER_DIR).expanduser()
    data = Path(crm_dir or env.get("JOB_SEARCH_CRM_DIR") or career / "crm").expanduser()
    return career, data


def parse_date(s):
    return dt.date.fromisoformat(s) if s else None


def slug(text):
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def person_id(company, name):
    return f"{slug(company)}--{slug(name)}"


def working_days_between(start, end):
    """weekdays after start up to and including end."""
    days, cur = 0, start
    while cur < end:
        cur += dt.timedelta(days=1)
        if cur.weekday() < 5:
            days += 1
    return days


def read_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def write_jsonl(path, rows, fields):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        for row in rows:
            ordered = {k: row.get(k) for k in fields}
            fh.write(json.dumps(ordered, ensure_ascii=False) + "\n")
    # rename keeps a crash from leaving a half-written log behind
    os.replace(tmp, path)


def load_config(crm_dir):
    cfg = dict(DEFAULT_CONFIG)
    # shipped defaults first, then the user's own overrides in the data dir
    for path in (CODE_DIR / "config.json", Path(crm_dir) / "config.json"):
        if path.exists():
            cfg.update(json.loads(path.read_text(encoding="utf-8")))
    return cfg


def classify_reader(title, hint=None):
    hint = (hint or "").lower().replace(" ", "_").replace("-", "_")
    for r in READERS:
        if hint.startswith(r):
            return r
    if hint.startswith("hiring"):
        return "hiring_manager"
    t = (title or "").lower()
    if re.search(r"recruit|talent|people|\bhr\b|acquisition|sourc", t):
        return "recruiter"
    if re.search(r"founder|\bceo\b|\bcto\b|\bcoo\b|\bcpo\b|chief|\bvp\b|vice president|head of|director|president|owner", t):
        return "leader"
    if re.search(r"manager|lead\b|team lead", t):
        return "hiring_manager"
    if re.search(r"engineer|developer|architect|scientist|\bml\b|programmer|core team|technical team", t):
        return "engineer"
    return "other"


def clean_title(title):
    # drop research annotations like "(search LinkedIn by name)" that are not part of the job title
    title = re.sub(r"\s*\((?:search linkedin|inferred|likely|long shot)[^)]*\)", "", title or "", flags=re.I)
    return title.strip(" ,;") or None


def clean_name(name):
    name = (name or "").strip(" *,:;")
    inner = re.search(r"\(([A-Z][\w'-]+(?: [A-Z][\w'-]+)+)\)", name)
    before = name[:inner.start()].strip() if inner else ""
    if inner and ("." in before or " " not in before):
        # "Max A. (Maxwell Avery)": the parenthetical is the full name
        return inner.group(1)
    return re.sub(r"\s*\(.*?\)", "", name).strip()


# ---------------------------------------------------------------- status.md parsing

LINE_RE = re.compile(
    rf"^\s*(?:-\s*)?\**({DATE})(?:\s+(?:\d{{1,2}}:\d{{2}}(?:\s*[AaPp][Mm])?|[a-z]+))?\**:\s*(.*)$")
CONN_RE = re.compile(
    r"LinkedIn connection request to (?P<name>.+?) \((?P<title>(?:[^()]|\([^()]*\))*)\)\s*"
    r"(?P<url>https?://\S+?)?\s*:?\s*(?:—|–|-)?\s*(?P<status>sent|skipped|not sent|held)", re.I)
EMAIL_LINE_RE = re.compile(
    r"\bemail to (?P<name>.*?)\s*<?(?P<addr>[\w.+-]+@[\w-]+(?:\.[\w-]+)+)>?\s*(?:\([^)]*\))?\s*:\s*"
    r"(?P<status>sent|not sent|held|drafted)", re.I)
NAME_PAT = r"[A-Z][\w.'-]*(?: [A-Z][\w.'-]*){0,3}"
REPLY_RE = re.compile(rf"(?P<name>{NAME_PAT}) (?P<acc>accepted and )?replied")
REPLY_FROM_RE = re.compile(r"reply from (?P<who>.+?) \((?P<addr>[^)\s]+@[^)\s]+)\)")
INVITE_RE = re.compile(rf"(?P<name>{NAME_PAT}) \((?P<info>[^)]*)\) (?:invited|emailed|moved)")
NOTES_RE = re.compile(r"LinkedIn notes? sent to (?P<names>.+?)\.")
OUT_AFTER_RE = re.compile(
    r"(thank-you reply sent|reply sent|(?:he|she|they|the user) sent the thank-you|sent the thank-you"
    r"|(?:he|she|they|the user) sent the confirmation reply"
    r"|(?:he|she|they|the user) replied to (?P<to>[A-Z][\w'-]+))", re.I)
APPLIED_RE = re.compile(r"^(?:applied\b|(?:he|she|they|the user) confirmed (?:he|she|they|the user) already applied)",
                        re.I)
REJECT_RE = re.compile(r"did not qualify|not moving forward|regret to inform|application (?:was )?rejected"
                       r"|rejected (?:him|her|them|the user|(?:his|her|their|the user's) application|the application)", re.I)
SCHEDULED_RE = re.compile(r"interview booked|interview confirmed|booked the .*interview|\bchose\b", re.I)
INTERVIEW_RE = re.compile(r"interview held|interview booked|interview confirmed|booked the .*interview"
                          r"|second interview|final round|invited (?:him|her|them|the user) to .*interview|interview invite", re.I)


def split_status_lines(text, fallback_date):
    """yield (date, body) per meaningful line; undated lines inherit an inline or the previous date."""
    cur = fallback_date
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = LINE_RE.match(line)
        if m:
            cur = m.group(1)
            yield cur, m.group(2).strip()
            continue
        body = re.sub(r"^-\s*", "", line)
        if re.match(r"^(prep|next|platform|pay)\b", body, re.I):
            continue
        inline = re.search(rf"\(({DATE})\)", body)
        yield (inline.group(1) if inline else cur), body


def parse_status_body(body):
    """turn one status.md line into structured events (pure; unit-tested)."""
    events = []
    m = CONN_RE.search(body)
    if m:
        events.append({"t": "connection", "name": clean_name(m.group("name")),
                       "title": clean_title(m.group("title")), "url": m.group("url"),
                       "sent": m.group("status").lower() == "sent"})
        return events
    m = EMAIL_LINE_RE.search(body)
    if m:
        events.append({"t": "email", "name": m.group("name").strip(), "address": m.group("addr"),
                       "sent": m.group("status").lower() == "sent"})
        return events
    low = body.lower()
    if APPLIED_RE.match(body):
        method = None
        mm = re.search(r"\bvia ([A-Z][\w.]*(?: [A-Z][\w.]*)?|email)", body)
        if mm:
            method = mm.group(1)
        elif re.search(r"\bby email\b", low):
            method = "email"
        else:
            mm = re.search(r"\bon (?:the )?([A-Z][\w.]+)", body)
            method = mm.group(1) if mm else None
        by = "claude" if re.search(r"by claude|submitted by claude|by the orchestrator", low) else "user"
        url = URL_RE.search(body)
        # the employer inbox an email application went to; the user's own sender address is noise
        own = self_emails()
        to = next((e for e in EMAIL_RE.findall(body) if e.lower() not in own), None)
        events.append({"t": "applied", "method": method, "by": by, "url": url.group(0) if url else None,
                       "to": to})
    if re.match(r"^dropped\b", low):
        events.append({"t": "stage", "stage": "dropped"})
    elif re.match(r"^(deferred\b|on hold\b|stopped at form discovery)", low):
        events.append({"t": "stage", "stage": "deferred"})
    elif re.match(r"^(withdrew|withdrawn)\b", low):
        events.append({"t": "stage", "stage": "withdrawn"})
    if re.search(r"\bstep \d+ of \d+", low):
        events.append({"t": "stage", "stage": "screening"})
    if REJECT_RE.search(body):
        events.append({"t": "rejection"})
    m = NOTES_RE.search(body)
    if m:
        names = [n.strip() for n in re.split(r",| and ", m.group("names")) if n.strip()]
        events.append({"t": "linkedin_message", "names": names})
    last_person = None
    for m in INVITE_RE.finditer(body):
        info = m.group("info")
        addr = EMAIL_RE.search(info)
        title = ", ".join(p.strip() for p in info.split(",") if "@" not in p).strip() or None
        events.append({"t": "reply_in", "name": m.group("name"), "email": addr.group(0) if addr else None,
                       "title": title, "channel": "email"})
        last_person = m.group("name")
    m = REPLY_FROM_RE.search(body)
    if m:
        local = m.group("addr").split("@")[0]
        events.append({"t": "reply_in", "name": local.capitalize(), "email": m.group("addr"),
                       "title": None, "channel": "email"})
        last_person = local.capitalize()
    for m in REPLY_RE.finditer(body):
        name = m.group("name")
        if name in ("He", "She", "They") or name.lower().startswith("he "):
            continue
        channel = "linkedin" if (m.group("acc") or "linkedin" in low) else "email"
        if m.group("acc"):
            events.append({"t": "accepted", "name": name})
        events.append({"t": "reply_in", "name": name, "email": None, "title": None, "channel": channel})
        last_person = name
    m = OUT_AFTER_RE.search(body)
    if m:
        to = m.group("to") or last_person
        if to:
            kind = "thank_you" if "thank" in m.group(1).lower() else None
            events.append({"t": "outbound", "name": to, "kind": kind})
    if INTERVIEW_RE.search(body):
        held = "interview held" in low
        when = None if held or not SCHEDULED_RE.search(body) else next(iter(re.findall(rf"\b({DATE})\b", body)), None)
        events.append({"t": "interview", "held": held, "when": when})
    return events


# ---------------------------------------------------------------- other source files

FENCE_RE = re.compile(r"^```.*?^```[^\n]*$", re.M | re.S)


def parse_request_file(text):
    """people sections from connection-requests.md: name, title, url, reader, sent flag."""
    people = []
    skip = re.compile(r"skipped|sources|instead|^people$|not used|safer alternative|not drafted|not found"
                      r"|already connected|^long shot$|alternates|^follow-?ups?\b|^example\b", re.I)
    # fenced blocks hold examples and message bodies, never people
    sections = re.split(r"^#{2,3} ", FENCE_RE.sub("", text), flags=re.M)[1:]
    for sec in sections:
        head, _, body = sec.partition("\n")
        head = head.strip()
        if skip.search(head):
            continue
        h = re.sub(r"^\d+\.\s*", "", head)
        h = re.sub(r"^long shot:\s*", "", h, flags=re.I)
        hint = None
        m = re.search(r"\((recruiter|leader|engineer|hiring[ _]manager)[^)]*\)\s*$", h, re.I)
        if m:
            hint = m.group(1)
            h = h[:m.start()].strip()
        parts = re.split(r"\s+[—–]\s+|,\s+|\s+-\s+", h, maxsplit=1)
        name = clean_name(parts[0])
        title = parts[1].strip() if len(parts) > 1 else None
        role = re.search(r"^-?\s*Role:\s*(.+)$", body, re.M)
        if role:
            title = re.sub(r"\s+at\s+.*$|\s*\(.*$", "", role.group(1)).strip()
        reader = re.search(r"^-?\s*Reader(?: type)?:\s*([a-z_ ]+)", body, re.M | re.I)
        if reader:
            hint = reader.group(1).strip()
        url = LINKEDIN_RE.search(body)
        sent = re.search(rf"^-?\s*(?:Sent:\s*{DATE}|Status:\s*sent)", body, re.M | re.I) is not None
        if not name or not re.match(r"[A-Z]", name):
            continue
        people.append({"name": name, "title": clean_title(title), "url": url.group(0) if url else None,
                       "reader": classify_reader(title, hint), "sent": sent})
    return people


def parse_hiring_emails(text):
    """contacts from hiring-emails.md: name, address, email_source, sent flag."""
    out = []
    sections = re.split(r"^## ", FENCE_RE.sub("", text), flags=re.M)[1:]
    for sec in sections:
        head, _, body = sec.partition("\n")
        if re.search(r"not used|safer alternative", head, re.I):
            continue
        addr = re.search(r"^-?\s*Address:\s*(\S+@\S+)", body, re.M) or EMAIL_RE.search(head)
        if not addr:
            continue
        address = addr.group(1) if addr.re is not EMAIL_RE else addr.group(0)
        address = address.strip("`*<>.,")
        h = re.sub(r"^(?:\d+\.|Contact \d+:)\s*", "", head.strip())
        name = clean_name(h) if "@" not in h else address
        tm = re.search(r"\(([^)]*)\)", h)
        conf = re.search(r"^-?\s*Confidence:\s*(.+)$", body, re.M)
        conf_text = (conf.group(1) if conf else "").lower()
        source = "published" if conf_text.startswith("published") else (
            "pattern_guess" if "pattern" in conf_text or "guess" in conf_text else None)
        sent = re.search(rf"^-?\s*Sent:\s*{DATE}", body, re.M) is not None
        out.append({"name": name, "title": tm.group(1) if tm else None, "address": address,
                    "email_source": source, "sent": sent})
    return out


# time zone words that headings put next to times; never part of a name or title
TZ_WORDS = r"utc|gmt|est|edt|cst|cdt|mst|mdt|pst|pdt|cet|cest|bst|wet|west|eet|eest|ist|jst|aest|local time"


def _heading_person(rest):
    """best-effort name and email from a correspondence heading tail."""
    email = EMAIL_RE.search(rest)
    m = re.search(rf"\b(?:from|with|to)\s+({NAME_PAT})", rest)
    lead = re.sub(r"^[\s,:]*(?:\d{1,2}:\d{2}(?:\s*[AP]M)?\s*)?(?:\([^)]*\))?[\s,:]*", "", rest)
    # headings put time zones and channels before the name; peel them off in any order
    for _ in range(3):
        lead = re.sub(rf"^(?:email|linkedin|whatsapp|{TZ_WORDS})\b[\s,:]*", "", lead, flags=re.I)
    first = re.match(NAME_PAT, lead)
    name = first.group(0) if first else None
    skip = {"WhatsApp", "Discovery", "Calendar", "LinkedIn"} | self_names()
    if (not name or name.split()[0] in skip) and m:
        name = m.group(1)
    if name and name.split()[0] in skip:
        name = None
    title = None
    tm = re.search(r"\(([^)@]*)\)", lead)
    if tm and not re.search(rf"{TZ_WORDS}|done|sent|calendly|\bam\b|\bpm\b|number|saved|contact", tm.group(1), re.I):
        title = tm.group(1).split(",")[0].strip()
    return name, (email.group(0) if email else None), title


def parse_correspondence(text):
    """events from correspondence.md: employer messages become reply_in, the user's messages outbound."""
    events = []
    sections = re.split(r"^## ", text, flags=re.M)[1:]
    last_inbound = None
    for sec in sections:
        head, _, body = sec.partition("\n")
        head = head.strip()
        m = re.match(rf"({DATE})(?:/\d+)?(.*)$", head)
        if not m:
            continue
        date, rest = m.group(1), m.group(2)
        low = head.lower()
        if re.search(r"application (sent|submitted)|connection requests|booking|^draft", low):
            continue
        channel = "linkedin" if "linkedin" in low else ("other" if re.search(r"whatsapp", low) else "email")
        quote = re.search(r"^\s*(?:-\s*)?(?:>|Them[^:]*:|\*\*Received[^*]*\*\*)\s*(.+)$", body, re.M)
        text_line = (quote.group(1) if quote else (body.strip().splitlines() or [""])[0])[:200].strip() or None
        if re.search(r"\bcall\b.*\(done\)|discovery call", low):
            name, email, title = _heading_person(rest)
            events.append({"date": date, "kind": "interview", "by": "user", "channel": "call",
                           "name": name, "email": email, "title": title, "text": text_line})
            continue
        own = "|".join(re.escape(n.lower()) for n in sorted(self_names()))
        outbound = re.search(r"\b(my reply|our reply|the user's reply|sent by (?:me|us|the user)"
                             r"|user to|reply to|check-ins? sent" + (f"|(?:{own}) to" if own else "") + r")\b", low)
        if outbound:
            kind_hint = "follow_up" if re.search(r"follow-up|check-in", low) else (
                "thank_you" if "thank" in low else None)
            targets = re.findall(rf"^\s*-\s*(LinkedIn|Email) to ({NAME_PAT})(.*)$", body, re.M)
            if not targets:
                targets = [(c, n, "") for c, n in re.findall(rf"\b(email|LinkedIn) to ({NAME_PAT})", body)]
            if targets:
                for ch, name, tail in targets:
                    quoted = re.search(r'"(.+)', tail)
                    line_text = (quoted.group(1).rstrip('"')[:200] if quoted else text_line)
                    chan = "linkedin" if ch.lower() == "linkedin" else ("email" if ch.lower() == "email" else "other")
                    events.append({"date": date, "kind": kind_hint, "by": "user", "channel": chan,
                                   "name": name, "email": None, "title": None, "text": line_text})
                continue
            to = re.search(rf"\bto ({NAME_PAT}|[\w.+-]+@[\w.-]+)", rest)
            name = to.group(1) if to else (last_inbound or {}).get("name")
            events.append({"date": date, "kind": kind_hint, "by": "user", "channel": channel,
                           "name": name, "email": EMAIL_RE.search(rest).group(0) if EMAIL_RE.search(rest) else None,
                           "title": None, "text": text_line})
            continue
        name, email, title = _heading_person(rest)
        if not name and email:
            name = email.split("@")[0].capitalize()
        ev = {"date": date, "kind": "reply_in", "by": "them", "channel": channel, "name": name,
              "email": email, "title": title, "text": text_line}
        events.append(ev)
        last_inbound = ev
        us = re.search(r"^\s*(?:-\s*)?(?:Us\b[^:]*:|\*\*Sent[^*]*\*\*)\s*(.*)$", body, re.M)
        if us:
            after = body[us.end():].strip()
            reply_text = (us.group(1).strip() or after.splitlines()[0] if after else us.group(1)).strip(' >"')
            events.append({"date": date, "kind": "thank_you" if "thank" in reply_text.lower()[:60] else None,
                           "by": "user", "channel": channel, "name": name, "email": None, "title": None,
                           "text": reply_text[:200] or None})
    return events


# ---------------------------------------------------------------- backfill

class Builder:
    def __init__(self, added_default):
        self.people = {}
        self.touches = []
        self.keys = set()
        self.added_default = added_default

    def resolve(self, company, name, folder):
        """reuse a known person when a later source only gives a first name."""
        if not name:
            return None
        pid = person_id(company, name)
        if pid in self.people:
            return pid
        token = slug(name)
        prefix = f"{slug(company)}--"
        same = [p for p in self.people if p.startswith(prefix)]
        firsts = [p for p in same if p[len(prefix):].split("-")[0] == token]
        if len(firsts) == 1:
            return firsts[0]
        full = [p for p in same if p[len(prefix):].startswith(token + "-") or token.startswith(p[len(prefix):] + "-")]
        if len(full) == 1:
            return full[0]
        return None

    def resolve_email(self, company, address):
        """map first.last or firstl style addresses onto a person already found on LinkedIn."""
        prefix = f"{slug(company)}--"
        for pid, row in self.people.items():
            if pid.startswith(prefix) and row.get("email") == address:
                return row["name"]
        local = re.split(r"[._-]", address.split("@")[0].lower())[0]
        hits = []
        for pid, row in self.people.items():
            first = slug(row["name"]).split("-")[0]
            if pid.startswith(prefix) and "@" not in row["name"] and len(first) >= 3 and local.startswith(first):
                hits.append(row["name"])
        return hits[0] if len(hits) == 1 else None

    def add_person(self, company, name, folder, date, title=None, reader=None, linkedin=None,
                   email=None, email_source=None, notes=None):
        pid = self.resolve(company, name, folder) or person_id(company, name)
        row = self.people.get(pid)
        if row is None:
            row = {"id": pid, "name": name, "company": company, "title": None, "reader": None,
                   "linkedin_url": None, "email": None, "email_source": None, "app_folder": folder,
                   "added": date or self.added_default, "origin": "backfill", "notes": None}
            self.people[pid] = row
        # earlier sources win; later ones only fill gaps so a vague title never overwrites a precise one
        for key, val in (("title", title), ("linkedin_url", linkedin), ("email", email),
                         ("email_source", email_source), ("notes", notes)):
            if val and not row.get(key):
                row[key] = val
        if reader and (row["reader"] in (None, "other")):
            row["reader"] = reader
        if date and date < row["added"]:
            row["added"] = date
        return pid

    def add_touch(self, **t):
        # one interview or application per day per folder, whichever source named a person
        who = None if t["kind"] in ("interview", "application", "rejection") else t.get("person_id")
        key = (t["date"], who, t["company"], t.get("app_folder"), t["kind"])
        if key in self.keys:
            return
        self.keys.add(key)
        t.setdefault("origin", "backfill")
        self.touches.append(t)


def match_seen(folder_rest, seen):
    best, best_score = None, 0
    for entry in seen:
        cs = slug(entry.get("company"))
        if not cs:
            continue
        first = cs.split("-")[0]
        if folder_rest.startswith(cs):
            score = 10 + len(cs)
        elif len(first) > 3 and folder_rest.startswith(first):
            score = 5
        else:
            continue
        words = set(slug(entry.get("title")).split("-"))
        score += len(words & set(folder_rest.split("-")))
        if entry.get("verdict") == "applied":
            score += 1
        if score > best_score:
            best, best_score = entry, score
    return best


def heading_company(text):
    m = re.search(r"^# (?:(?:Status|Correspondence)\s*[—:-]?\s*)?(.+)$", text, re.M)
    if not m or m.group(1).strip() in ("Status", "Correspondence"):
        return None, None
    parts = re.split(r"\s+[—–]\s+|,\s+|:\s+|\s+-\s+", m.group(1).strip(), maxsplit=1)
    return parts[0].strip(), (parts[1].strip() if len(parts) > 1 else None)


def clean_company(name):
    # seen.json adds context like "(client named: x)"; ids and inbox lookups need the bare name
    return re.sub(r"\s*\(.*\)\s*$", "", name or "").strip() or name


ROLE_WORDS = {"senior", "lead", "principal", "staff", "ai", "software", "full", "fullstack", "backend",
              "applied", "engineer", "developer", "head", "junior", "mid", "technical", "python"}


def company_from_slug(rest):
    words = rest.split("-")
    cut = next((i for i, w in enumerate(words) if w in ROLE_WORDS and i > 0), len(words))
    return " ".join(w.capitalize() if not w.isdigit() else w for w in words[:cut])


def followup_applied_names(text):
    """company names the follow-through table calls applied; it predates the job-search log."""
    names = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0] in ("Item", "") or set(cells[0]) <= set("-"):
            continue
        item, status = cells[0], cells[1].lower()
        if "applied" not in status and "applications" not in item.lower():
            continue
        if "not applied" in status:
            continue
        inner = re.search(r"\(([^)]*)\)", item)
        source = inner.group(1) if inner and "applications" in item.lower() else item
        for part in re.split(r",|\+", source):
            part = re.sub(r"\(.*", "", part).split(":")[0].strip()
            if part:
                names.append(part)
    return names


def folder_corpus(folder):
    chunks = []
    for f in sorted(folder.iterdir()):
        if f.suffix in (".md", ".txt", ".json") and f.is_file():
            chunks.append(f.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(chunks)


def seen_covered(entry, folder_rests, corpus):
    urls = [u for u in (entry.get("url"), entry.get("live_url")) if u]
    if any(u.rstrip("/") in corpus for u in urls):
        return True
    cs = clean_company(entry.get("company"))
    cs = slug(cs)
    first = cs.split("-")[0] if cs else ""
    return any(r.startswith(cs) or (len(first) > 3 and r.startswith(first)) for r in folder_rests if cs)


def is_inbox_name(name, company, address):
    local = address.split("@")[0].lower()
    n = slug(name)
    c = slug(company)
    if not n or "team" in n or "inbox" in n:
        return True
    parts = set(re.split(r"[._-]", local))
    # a named person behind a shared inbox (founder answering hello@) stays a person
    if parts & GENERIC_INBOXES and not re.match(r"^[A-Z][\w'-]+ [A-Z]", name or ""):
        return True
    return bool(parts & GENERIC_INBOXES) and (n in c or c.split("-")[0] in n)


def compute_stage(events):
    stage, terminal_on = "packaged", None
    for date, st in sorted(events, key=lambda e: e[0] or ""):
        if st in TERMINAL:
            stage, terminal_on = st, date
        elif stage in TERMINAL:
            # only a strictly later event reopens a closed application (feedback after a rejection does not)
            if date and terminal_on and date > terminal_on:
                stage, terminal_on = st, None
        elif PROGRESS[st] > PROGRESS[stage]:
            stage = st
    return stage


def build_backfill(career_dir, today=None):
    career_dir = Path(career_dir)
    apps_dir = career_dir / "resumes" / "applications"
    seen_path = career_dir / "job-search" / "seen.json"
    seen = json.loads(seen_path.read_text(encoding="utf-8")) if seen_path.exists() else []
    if isinstance(seen, dict):
        seen = list(seen.values())
    b = Builder(added_default=(today or today_local()).isoformat())
    apps = {}
    stage_events = {}
    corpora, folder_rests = [], []

    folders = sorted(p for p in apps_dir.iterdir() if p.is_dir()) if apps_dir.exists() else []
    for folder in folders:
        name = folder.name
        m = re.match(rf"({DATE})-(.*)$", name)
        fdate, rest = (m.group(1), m.group(2)) if m else (None, name)
        status_path = folder / "status.md"
        status_text = status_path.read_text(encoding="utf-8") if status_path.exists() else ""
        corpus = folder_corpus(folder)
        corpora.append(corpus)
        folder_rests.append(rest)
        entry = next((e for e in seen if e.get("url") and e["url"].rstrip("/") in corpus), None) or match_seen(rest, seen)
        hc, hr = heading_company(status_text)
        if not hc and (folder / "correspondence.md").exists():
            hc, hr = heading_company((folder / "correspondence.md").read_text(encoding="utf-8"))
        if entry and slug(entry.get("company")).startswith("undisclosed") and hc:
            company = hc
        else:
            company = (entry or {}).get("company") or hc or company_from_slug(rest)
        company = clean_company(company)
        role = (entry or {}).get("title") or hr or rest
        app = {"app_folder": name, "company": company, "role": role, "applied": None, "method": None,
               "url": (entry or {}).get("live_url") or (entry or {}).get("url"), "stage": "packaged",
               "next_date": None, "last_touch": None}
        apps[name] = app
        events = stage_events.setdefault(name, [])
        if fdate:
            events.append((fdate, "packaged"))
        ref_status = f"{name}/status.md"

        # request and email files first: they carry reader type and sourcing details
        req = folder / "connection-requests.md"
        if req.exists():
            for p in parse_request_file(req.read_text(encoding="utf-8")):
                b.add_person(company, p["name"], name, fdate, title=p["title"], reader=p["reader"],
                             linkedin=p["url"], notes=None if p["sent"] else "drafted, not marked sent")
        hire = folder / "hiring-emails.md"
        if hire.exists():
            for p in parse_hiring_emails(hire.read_text(encoding="utf-8")):
                inbox = is_inbox_name(p["name"], company, p["address"])
                pname = p["address"] if inbox else (b.resolve_email(company, p["address"]) or p["name"])
                b.add_person(company, pname, name, fdate,
                             title=None if inbox else p["title"],
                             reader="other" if inbox else classify_reader(p["title"]),
                             email=p["address"], email_source=p["email_source"],
                             notes=None if p["sent"] else "email drafted, not marked sent")

        for date, body in split_status_lines(status_text, fdate):
            for ev in parse_status_body(body):
                t = ev["t"]
                if t == "connection":
                    if not ev["sent"]:
                        continue
                    pid = b.add_person(company, ev["name"], name, date, title=ev["title"],
                                       reader=classify_reader(ev["title"]),
                                       linkedin=ev["url"] if ev["url"] and "linkedin.com" in ev["url"] else None)
                    b.people[pid]["notes"] = None if b.people[pid]["notes"] == "drafted, not marked sent" else b.people[pid]["notes"]
                    b.add_touch(date=date, person_id=pid, company=company, app_folder=name, channel="linkedin",
                                kind="connection_request", status="sent", text=None,
                                ref=f"{name}/connection-requests.md" if req.exists() else ref_status, by="claude")
                elif t == "email":
                    if not ev["sent"]:
                        continue
                    inbox = is_inbox_name(ev["name"], company, ev["address"])
                    pname = ev["address"] if inbox else (b.resolve_email(company, ev["address"]) or ev["name"])
                    pid = b.add_person(company, pname, name, date, email=ev["address"],
                                       reader="other" if inbox else None)
                    if b.people[pid]["notes"] == "email drafted, not marked sent":
                        b.people[pid]["notes"] = None
                    b.add_touch(date=date, person_id=pid, company=company, app_folder=name, channel="email",
                                kind="email", status="sent", text=None,
                                ref=f"{name}/hiring-emails.md" if hire.exists() else ref_status, by="claude")
                elif t == "applied":
                    if not app["applied"]:
                        app["applied"] = date
                        app["method"] = ev["method"]
                        if ev["url"] and not app["url"]:
                            app["url"] = ev["url"]
                        b.add_touch(date=date, person_id=None, company=company, app_folder=name,
                                    channel="email" if (ev["method"] or "").lower() == "email" else "form",
                                    kind="application", status="sent",
                                    text=" ".join(x for x in (ev["method"], ev.get("to")) if x) or None, ref=ref_status,
                                    by=ev["by"])
                    events.append((date, "applied"))
                elif t == "stage":
                    events.append((date, ev["stage"]))
                elif t == "rejection":
                    b.add_touch(date=date, person_id=None, company=company, app_folder=name, channel="other",
                                kind="rejection", status="done", text=body[:200], ref=ref_status, by="them")
                elif t == "linkedin_message":
                    for n in ev["names"]:
                        pid = b.add_person(company, n, name, date)
                        b.add_touch(date=date, person_id=pid, company=company, app_folder=name, channel="linkedin",
                                    kind="linkedin_message", status="sent", text=None, ref=ref_status, by="user")
                elif t == "accepted":
                    pid = b.add_person(company, ev["name"], name, date)
                    b.add_touch(date=date, person_id=pid, company=company, app_folder=name, channel="linkedin",
                                kind="accepted", status="accepted", text=None, ref=ref_status, by="them")
                elif t == "reply_in":
                    pid = b.add_person(company, ev["name"], name, date, title=ev["title"], email=ev["email"],
                                       reader=classify_reader(ev["title"]) if ev["title"] else None)
                    b.add_touch(date=date, person_id=pid, company=company, app_folder=name, channel=ev["channel"],
                                kind="reply_in", status="replied", text=body[:200], ref=ref_status, by="them")
                elif t == "outbound":
                    pid = b.add_person(company, ev["name"], name, date)
                    chan = next((x["channel"] for x in reversed(b.touches)
                                 if x.get("person_id") == pid and x["kind"] == "reply_in"), "email")
                    kind = ev["kind"] or ("linkedin_message" if chan == "linkedin" else "email")
                    b.add_touch(date=date, person_id=pid, company=company, app_folder=name, channel=chan,
                                kind=kind, status="sent", text=None, ref=ref_status, by="user")
                elif t == "interview":
                    events.append((date, "interview"))
                    when = ev["when"] if ev["when"] and ev["when"] >= date else None
                    if ev["held"] or when:
                        b.add_touch(date=when or date, person_id=None, company=company, app_folder=name,
                                    channel="call", kind="interview", status="done", text=body[:200],
                                    ref=ref_status, by="user")
                    if when and when > date:
                        app["next_date"] = max(app["next_date"] or when, when)

        corr = folder / "correspondence.md"
        if corr.exists():
            for ev in parse_correspondence(corr.read_text(encoding="utf-8")):
                pid = None
                if ev["name"]:
                    pid = b.add_person(company, ev["name"], name, ev["date"], title=ev["title"], email=ev["email"],
                                       reader=classify_reader(ev["title"]) if ev["title"] else None)
                kind = ev["kind"] or ("linkedin_message" if ev["channel"] == "linkedin" else "email")
                status = {"reply_in": "replied", "interview": "done"}.get(kind, "sent")
                b.add_touch(date=ev["date"], person_id=pid, company=company, app_folder=name, channel=ev["channel"],
                            kind=kind, status=status, text=ev["text"], ref=f"{name}/correspondence.md", by=ev["by"])

        if entry and not status_text:
            # folders without status.md only have the search verdict to go on
            verdict = entry.get("verdict")
            st = {"applied": "applied", "dropped": "dropped", "deferred": "deferred", "rejected": "rejected",
                  "vetting": "screening"}.get(verdict)
            if st:
                events.append((entry.get("applied") or entry.get("run") or fdate, st))
        if entry and entry.get("applied") and not app["applied"]:
            app["applied"] = entry["applied"]
            events.append((entry["applied"], "applied"))
            b.add_touch(date=entry["applied"], person_id=None, company=company, app_folder=name, channel="form",
                        kind="application", status="sent", text=None, ref="job-search/seen.json", by="user")

    followups = career_dir / "job-search" / "followups.md"
    if followups.exists():
        for n in followup_applied_names(followups.read_text(encoding="utf-8")):
            ns = slug(n)
            for key, app in apps.items():
                rest = re.sub(rf"^{DATE}-", "", key)
                if len(ns) > 2 and rest.startswith(ns) and not app["applied"] and not stage_events[key][1:]:
                    stage_events[key].append((stage_events[key][0][0] if stage_events[key] else None, "applied"))

    # applied roles that never got a package folder still belong in the index
    for entry in seen:
        if entry.get("verdict") != "applied":
            continue
        if seen_covered(entry, folder_rests, "\n".join(corpora)):
            continue
        key = f"seen:{slug(entry.get('company'))}--{slug(entry.get('title'))}"
        date = entry.get("applied") or entry.get("run")
        apps[key] = {"app_folder": key, "company": clean_company(entry.get("company")), "role": entry.get("title"),
                     "applied": date, "method": None, "url": entry.get("url"), "stage": "applied",
                     "next_date": None, "last_touch": None}
        stage_events[key] = [(date, "applied")]
        b.add_touch(date=date, person_id=None, company=clean_company(entry.get("company")), app_folder=key, channel="form",
                    kind="application", status="sent", text=None, ref="job-search/seen.json", by="user")

    return b, apps, stage_events


def finalize_apps(apps, stage_events, touches):
    by_folder = {}
    for t in touches:
        if t.get("app_folder"):
            by_folder.setdefault(t["app_folder"], []).append(t)
    for key, app in apps.items():
        events = list(stage_events.get(key, []))
        for t in by_folder.get(key, []):
            st = {"reply_in": "screening", "interview": "interview", "offer": "offer",
                  "rejection": "rejected"}.get(t["kind"])
            if st and (t.get("by") == "them" or t["kind"] == "interview"):
                events.append((t["date"], st))
        app["stage"] = compute_stage(events) if events else "packaged"
        if app["stage"] == "packaged" and app["applied"]:
            app["stage"] = "applied"
        dates = [t["date"] for t in by_folder.get(key, [])]
        app["last_touch"] = max(dates) if dates else None
    return [apps[k] for k in sorted(apps)]


def backfill(career_dir, crm_dir, today=None):
    crm_dir = Path(crm_dir)
    b, apps, stage_events = build_backfill(career_dir, today)
    old_people = read_jsonl(crm_dir / "people.jsonl")
    live_people = {p["id"]: p for p in old_people if p.get("origin") == "live"}
    people = {}
    for pid, row in b.people.items():
        if row["reader"] is None:
            row["reader"] = classify_reader(row["title"])
        people[pid] = row
    for pid, row in live_people.items():
        base = people.get(pid, {})
        # live edits win, but backfill may still fill fields the live row never set
        merged = dict(base)
        merged.update({k: v for k, v in row.items() if v is not None})
        merged["origin"] = "live"
        people[pid] = merged
    people_rows = [people[k] for k in sorted(people)]

    old_touches = read_jsonl(crm_dir / "touches.jsonl")
    live_touches = [t for t in old_touches if t.get("origin") == "live"]
    live_keys = {(t["date"], t.get("person_id"), t["company"], t.get("app_folder"), t["kind"]) for t in live_touches}
    bf = [t for t in b.touches if (t["date"], t.get("person_id"), t["company"], t.get("app_folder"), t["kind"]) not in live_keys]
    bf.sort(key=lambda t: t["date"])  # stable: keeps source order within a day
    touches = bf + live_touches

    app_rows = finalize_apps(apps, stage_events, touches)
    write_jsonl(crm_dir / "people.jsonl", people_rows, PEOPLE_FIELDS)
    write_jsonl(crm_dir / "touches.jsonl", touches, TOUCH_FIELDS)
    write_jsonl(crm_dir / "applications.jsonl", app_rows, APP_FIELDS)
    return people_rows, touches, app_rows


def count(rows, key):
    out = {}
    for r in rows:
        out[r.get(key)] = out.get(r.get(key), 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], str(kv[0]))))


def fmt_counts(d):
    return ", ".join(f"{k}={v}" for k, v in d.items())


def backfill_summary(people, touches, apps, career_dir):
    bf_t = [t for t in touches if t.get("origin") == "backfill"]
    followups = Path(career_dir) / "job-search" / "followups.md"
    fu_rows = 0
    if followups.exists():
        fu_rows = sum(1 for line in followups.read_text(encoding="utf-8").splitlines()
                      if line.startswith("|") and not line.startswith("|Item") and not line.startswith("|-"))
    conn = [t for t in bf_t if t["kind"] == "connection_request"]
    lines = [
        f"people: {len(people)} (live {sum(1 for p in people if p.get('origin') == 'live')})",
        f"people by reader: {fmt_counts(count(people, 'reader'))}",
        f"touches: {len(touches)} (backfill {len(bf_t)}, live {len(touches) - len(bf_t)})",
        f"touches by kind: {fmt_counts(count(touches, 'kind'))}",
        f"touches by channel: {fmt_counts(count(touches, 'channel'))}",
        f"connection requests sent: {len(conn)} ({min((t['date'] for t in conn), default='-')}..{max((t['date'] for t in conn), default='-')})",
        f"applications: {len(apps)} (applied date known {sum(1 for a in apps if a['applied'])})",
        f"applications by stage: {fmt_counts(count(apps, 'stage'))}",
        f"open follow-through rows in job-search/followups.md (read only): {fu_rows}",
        "wrote people.jsonl, touches.jsonl, applications.jsonl",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- due

def due_items(people, touches, apps, today, cfg):
    pmap = {p["id"]: p for p in people}
    app_by_folder = {a["app_folder"]: a for a in apps}
    indexed = list(enumerate(touches))
    by_person, by_company = {}, {}
    for i, t in indexed:
        if t.get("person_id"):
            by_person.setdefault(t["person_id"], []).append((i, t))
        by_company.setdefault(t["company"], []).append((i, t))

    def after(seq, i, date):
        # file order breaks same-day ties, since touches are appended as they happen
        return [(j, t) for j, t in seq if (t["date"], j) > (date, i)]

    def us(t):
        return t.get("by") in OURS and t["kind"] in OUTBOUND_KINDS

    def closed(folder, company):
        app = app_by_folder.get(folder) if folder else None
        if app is None:
            stages = [a["stage"] for a in apps if a["company"] == company]
            return bool(stages) and all(s in TERMINAL for s in stages)
        return app["stage"] in TERMINAL

    def followed_up(pid):
        return any(us(t) and t["kind"] in ("follow_up", "thank_you") for _, t in by_person.get(pid, []))

    items, claimed = [], set()

    def add(group, pid, company, folder, action, since):
        if pid and pid in claimed:
            return
        if pid:
            claimed.add(pid)
        items.append({"group": group, "person_id": pid, "company": company, "app_folder": folder,
                      "action": action, "since": since})

    def days(d):
        return (today - parse_date(d)).days

    # replies and interviews first: they matter most and claim the person before softer nudges
    for i, t in indexed:
        if t["kind"] == "reply_in" and parse_date(t["date"]) <= today:
            later = [x for _, x in after(by_company.get(t["company"], []), i, t["date"]) if us(x)]
            if not later and not closed(t.get("app_folder"), t["company"]):
                add("reply owed", t.get("person_id"), t["company"], t.get("app_folder"),
                    f"answer the {t['channel']} reply", t["date"])
        if t["kind"] == "offer":
            later = [x for _, x in after(by_company.get(t["company"], []), i, t["date"]) if us(x)]
            if not later:
                add("offer", t.get("person_id"), t["company"], t.get("app_folder"), "respond to the offer", t["date"])
        if t["kind"] == "interview" and days(t["date"]) >= cfg["interview_thank_you_days"]:
            later = [x for j, x in by_company.get(t["company"], []) if us(x) and x["date"] >= t["date"] and j != i]
            if not later and not closed(t.get("app_folder"), t["company"]):
                add("interview thank-you", None, t["company"], t.get("app_folder"),
                    "send the post-interview thank-you (24 h rule)", t["date"])

    interview_days = {(t.get("app_folder"), t["date"]) for t in touches if t["kind"] == "interview"}
    for a in apps:
        if (a["app_folder"], a.get("next_date")) in interview_days:
            continue  # the interview rule already covers this date
        if a.get("next_date") and a["stage"] not in TERMINAL:
            if days(a["next_date"]) >= cfg["next_date_grace_days"]:
                later = [t for _, t in by_company.get(a["company"], []) if t["date"] > a["next_date"]]
                if not later:
                    add("next date passed", None, a["company"], a["app_folder"],
                        f"employer date {a['next_date']} passed: check in", a["next_date"])

    for i, t in indexed:
        pid = t.get("person_id")
        if not pid or pid not in pmap or closed(t.get("app_folder"), t["company"]):
            continue
        p = pmap[pid]
        mine = by_person.get(pid, [])
        later = after(mine, i, t["date"])
        if t["kind"] == "accepted":
            if days(t["date"]) >= cfg["accepted_followup_days"] and not followed_up(pid):
                if not any(x["kind"] == "reply_in" or us(x) for _, x in later):
                    hint = {"engineer": "thank-you, ask to be connected with the best person for the role",
                            "recruiter": "thank-you, ask for a quick look at the application",
                            "hiring_manager": "thank-you, ask for 10 minutes on what the team needs",
                            "leader": "thank-you, ask for 10 minutes on what the team needs"}.get(p.get("reader"), "thank-you")
                    add("accepted: follow up", pid, t["company"], t.get("app_folder"),
                        f"LinkedIn {hint} ({p.get('reader')})", t["date"])
        elif t["kind"] == "email" and us(t) and t.get("status") == "sent":
            # an interview after the email means the thread moved on, so no chaser is needed
            replied = any(x["kind"] in ("reply_in", "bounce", "interview", "offer", "rejection")
                          for _, x in after(by_company.get(t["company"], []), i, t["date"]))
            wd = working_days_between(parse_date(t["date"]), today)
            if not replied and wd >= cfg["email_followup_working_days"] and not followed_up(pid):
                add("email follow-up", pid, t["company"], t.get("app_folder"),
                    f"one follow-up email to {p.get('email')}", t["date"])
            linkedin_touched = any(x["kind"] in ("connection_request", "linkedin_message") for _, x in mine)
            d = days(t["date"])
            if cfg.get("linkedin_note_after_email") and p.get("linkedin_url") and not linkedin_touched and not replied and d >= cfg["email_note_min_days"]:
                late = " (late)" if d > cfg["email_note_max_days"] else ""
                add("linkedin note after email", pid, t["company"], t.get("app_folder"),
                    f"LinkedIn note \"i sent you an email on {t['date']}...\"{late}", t["date"])
        elif t["kind"] == "connection_request" and us(t) and t.get("status") == "sent":
            settled = any(x["kind"] in ("accepted", "reply_in") or
                          (x["kind"] == "connection_request" and x.get("status") == "dropped") for _, x in mine)
            if not settled and days(t["date"]) >= cfg["connection_drop_days"]:
                add("mark dropped", pid, t["company"], t.get("app_folder"),
                    "request not accepted: log it as dropped, no message", t["date"])

    waiting = []
    reader_rank = {"recruiter": 0, "hiring_manager": 1, "leader": 2, "engineer": 3, "other": 4}
    for a in apps:
        if not a.get("applied") or a["stage"] in TERMINAL or a["stage"] != "applied":
            continue
        applied_on = a["applied"]
        ctouch = by_company.get(a["company"], [])
        if any(t["by"] == "them" and t["kind"] in INBOUND_KINDS - {"accepted"} and t["date"] >= applied_on for _, t in ctouch):
            continue
        contacts = sorted({t["person_id"] for _, t in ctouch if t.get("person_id") in pmap and us(t)},
                          key=lambda pid: (0 if any(x["kind"] == "accepted" for _, x in by_person.get(pid, [])) else 1,
                                           reader_rank.get(pmap[pid].get("reader"), 5), pid))
        contacts = [c for c in contacts if not followed_up(c)]
        # a pending linkedin request is not a channel: only email or an accepted request can carry a nudge
        open_contacts = [c for c in contacts if pmap[c].get("email") or
                         any(x["kind"] == "accepted" for _, x in by_person.get(c, []))]
        if days(applied_on) >= cfg["recruiter_nudge_days"]:
            for c in open_contacts:
                if pmap[c].get("reader") == "recruiter":
                    add("recruiter nudge", c, a["company"], a["app_folder"],
                        f"nudge the recruiter ({'email' if pmap[c].get('email') else 'LinkedIn'}): applied {applied_on}, no reply",
                        applied_on)
                    break
        if working_days_between(parse_date(applied_on), today) >= cfg["application_nudge_working_days"]:
            target = next((c for c in open_contacts if c not in claimed), None)
            if target:
                add("application nudge", target, a["company"], a["app_folder"],
                    f"nudge the best contact: applied {applied_on}, no reply in 10 working days", applied_on)
            elif open_contacts:
                pass  # every open contact already has an action today
            elif contacts:
                waiting.append(a["company"])
            else:
                add("application nudge", None, a["company"], a["app_folder"],
                    f"no reply since {applied_on}: find a contact or let it go", applied_on)
    if waiting:
        add("application nudge", None, f"{len(waiting)} companies", None,
            "nudge blocked until a request is accepted (run the LinkedIn check-back): " + ", ".join(waiting), today.isoformat())
    return items


def print_due(items, pmap):
    if not items:
        print("nothing due")
        return
    groups = {}
    for it in items:
        groups.setdefault(it["group"], []).append(it)
    for g, rows in groups.items():
        print(f"## {g} ({len(rows)})")
        for r in rows:
            who = pmap.get(r["person_id"], {}).get("name") if r["person_id"] else "-"
            print(f"- {r['company']} | {who} | {r['action']} | since {r['since']} | {r['app_folder'] or '-'}")


# ---------------------------------------------------------------- report and inbox

def report(people, touches, apps):
    out = []
    out.append(f"people {len(people)}, touches {len(touches)}, applications {len(apps)}")
    out.append("by kind: " + fmt_counts(count(touches, "kind")))
    out.append("by channel: " + fmt_counts(count(touches, "channel")))
    out.append("by status: " + fmt_counts(count(touches, "status")))
    out.append("applications by stage: " + fmt_counts(count(apps, "stage")))
    sent = [t for t in touches if t["kind"] == "connection_request" and t.get("status") == "sent"]
    accepted_ids = {t["person_id"] for t in touches if t["kind"] == "accepted"}
    req_ids = {t["person_id"] for t in sent}
    # only cold emails count; answering someone who wrote first would inflate the reply rate
    first_in = {}
    for t in touches:
        if t["kind"] == "reply_in" and t.get("person_id"):
            first_in.setdefault(t["person_id"], t["date"])
    emailed = {t["person_id"]: t["date"] for t in touches if t["kind"] == "email" and t.get("by") != "them"
               and t.get("person_id") and not (first_in.get(t["person_id"]) and first_in[t["person_id"]] <= t["date"])}
    replied = {t["person_id"] for t in touches if t["kind"] == "reply_in"}
    bounced = {t["person_id"] for t in touches if t["kind"] == "bounce"}
    applied = [a for a in apps if a["applied"]]
    responded = [a for a in applied if a["stage"] in ("screening", "interview", "offer", "rejected")]

    def rate(n, d):
        return f"{n}/{d} ({(100 * n / d):.0f}%)" if d else f"{n}/0"
    out.append("connection acceptance: " + rate(len(req_ids & accepted_ids), len(req_ids)))
    out.append("email reply rate: " + rate(len(set(emailed) & replied), len(emailed)) +
               f", bounces {len(set(emailed) & bounced)}")
    out.append("application response rate: " + rate(len(responded), len(applied)))
    comp = {}
    for t in touches:
        c = comp.setdefault(t["company"], {"touches": 0, "out": 0, "in": 0})
        c["touches"] += 1
        c["out" if t.get("by") != "them" else "in"] += 1
    out.append("top companies (touches out/in):")
    for name, c in sorted(comp.items(), key=lambda kv: -kv[1]["touches"])[:15]:
        out.append(f"- {name}: {c['touches']} ({c['out']}/{c['in']})")
    return "\n".join(out)


def domain_of(url_or_email):
    if not url_or_email:
        return None
    if "@" in url_or_email and "://" not in url_or_email:
        return url_or_email.split("@", 1)[1].lower()
    m = re.match(r"https?://([^/]+)", url_or_email)
    if not m:
        return None
    host = m.group(1).lower()
    if any(h in host for h in ATS_HOSTS):
        return None
    return host[4:] if host.startswith("www.") else host


def inbox(people, touches, apps, since):
    companies = {}
    for t in touches:
        if t["date"] >= since and t.get("by") in OURS:
            companies.setdefault(t["company"], set())
    for a in apps:
        if a["company"] in companies and a["stage"] not in TERMINAL:
            d = domain_of(a.get("url"))
            if d:
                companies[a["company"]].add(d)
    for t in touches:
        if t["company"] in companies and t["kind"] == "application":
            for e in EMAIL_RE.findall(t.get("text") or ""):
                companies[t["company"]].add(domain_of(e))
    lines = []
    for p in people:
        if p["company"] in companies and p.get("email"):
            companies[p["company"]].add(domain_of(p["email"]))
    for c in sorted(companies, key=str):
        doms = sorted(d for d in companies[c] if d)
        who = sorted({f"{p['name']} <{p['email']}>" if p.get("email") else p["name"]
                      for p in people if p["company"] == c and any(
                          t.get("person_id") == p["id"] and t["date"] >= since for t in touches)})
        lines.append(f"- {c}: domains {', '.join(doms) or '-'}; people: {', '.join(who) or '-'}")
    head = f"check the mailbox since {since} for these {len(lines)} companies (search from: each domain and name):"
    return "\n".join([head] + lines)


# ---------------------------------------------------------------- log and person

def upsert_person(crm_dir, pid, fields, today):
    crm_dir = Path(crm_dir)
    people = read_jsonl(crm_dir / "people.jsonl")
    row = next((p for p in people if p["id"] == pid), None)
    if row is None:
        if not fields.get("name") or not fields.get("company"):
            raise SystemExit(f"person {pid} does not exist; pass name and company to create it")
        row = {k: None for k in PEOPLE_FIELDS}
        row.update({"id": pid, "added": today.isoformat(), "reader": "other"})
        people.append(row)
    for k, v in fields.items():
        if k not in PEOPLE_FIELDS or k in ("id", "origin"):
            raise SystemExit(f"unknown or protected field: {k}")
        if k == "reader" and v not in READERS:
            raise SystemExit(f"reader must be one of {READERS}")
        if k == "email_source" and v not in EMAIL_SOURCES + [None]:
            raise SystemExit(f"email_source must be one of {EMAIL_SOURCES}")
        row[k] = v
    # a hand edit must survive the next backfill rebuild
    row["origin"] = "live"
    people.sort(key=lambda p: p["id"])
    write_jsonl(crm_dir / "people.jsonl", people, PEOPLE_FIELDS)
    return row


def log_touch(crm_dir, args, today):
    crm_dir = Path(crm_dir)
    pid = args.person_id
    if pid:
        if not any(p["id"] == pid for p in read_jsonl(crm_dir / "people.jsonl")):
            raise SystemExit(f"unknown person id {pid}")
    elif args.name:
        pid = person_id(args.company, args.name)
        existing = next((p for p in read_jsonl(crm_dir / "people.jsonl") if p["id"] == pid), None)
        fields = {}
        for k, v in (("title", args.title), ("reader", args.reader), ("linkedin_url", args.linkedin),
                     ("email", args.email), ("email_source", args.email_source), ("app_folder", args.app_folder)):
            if v and not (existing or {}).get(k):
                fields[k] = v
        if existing is None:
            fields.update({"name": args.name, "company": args.company})
            if "reader" not in fields:
                fields["reader"] = classify_reader(args.title)
        if fields:
            upsert_person(crm_dir, pid, fields, today)
    inbound = args.kind in INBOUND_KINDS
    by = args.by or ("them" if inbound else "claude")
    status = args.status or {"reply_in": "replied", "accepted": "accepted", "bounce": "bounced",
                             "interview": "done", "offer": "done", "rejection": "done"}.get(args.kind, "sent")
    touch = {"date": args.date or today.isoformat(), "person_id": pid, "company": args.company,
             "app_folder": args.app_folder, "channel": args.channel, "kind": args.kind, "status": status,
             "text": args.text, "ref": args.ref, "by": by, "origin": "live"}
    path = crm_dir / "touches.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({k: touch.get(k) for k in TOUCH_FIELDS}, ensure_ascii=False) + "\n")
    return touch


# ---------------------------------------------------------------- cli

def main(argv=None):
    ap = argparse.ArgumentParser(prog="crm.py", description="job-search tracker")
    ap.add_argument("--career-dir", help="workspace root (env JOB_SEARCH_CAREER_DIR, default ./career)")
    ap.add_argument("--crm-dir", help="tracker data dir (env JOB_SEARCH_CRM_DIR, default <career-dir>/crm)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("backfill", help="rebuild backfill rows and the application index")

    lg = sub.add_parser("log", help="append one live touch")
    lg.add_argument("--kind", required=True, choices=KINDS)
    lg.add_argument("--channel", required=True, choices=CHANNELS)
    lg.add_argument("--company", required=True)
    lg.add_argument("--person-id")
    lg.add_argument("--name")
    lg.add_argument("--title")
    lg.add_argument("--reader", choices=READERS)
    lg.add_argument("--linkedin")
    lg.add_argument("--email")
    lg.add_argument("--email-source", choices=EMAIL_SOURCES)
    lg.add_argument("--app-folder")
    lg.add_argument("--status", choices=STATUSES)
    lg.add_argument("--text")
    lg.add_argument("--ref")
    lg.add_argument("--by", choices=BY_VALUES)
    lg.add_argument("--date")

    pp = sub.add_parser("person", help="create or update a person")
    pp.add_argument("--id", required=True)
    pp.add_argument("--set", action="append", default=[], metavar="field=value")

    du = sub.add_parser("due", help="what needs action")
    du.add_argument("--date")
    sub.add_parser("report", help="counts and response rates")
    ib = sub.add_parser("inbox", help="domains and people to check in the mailbox")
    ib.add_argument("--since", required=True)

    args = ap.parse_args(argv)
    career_dir, crm_dir = resolve_paths(args.career_dir, args.crm_dir)
    today = today_local()

    if args.cmd == "backfill":
        people, touches, apps = backfill(career_dir, crm_dir, today)
        print(backfill_summary(people, touches, apps, career_dir))
        return 0
    if args.cmd == "log":
        for d in (args.date,):
            if d:
                parse_date(d)
        t = log_touch(crm_dir, args, today)
        print(f"logged {t['kind']} {t['status']} {t['company']} {t['person_id'] or '-'} {t['date']}")
        return 0
    if args.cmd == "person":
        fields = {}
        for item in args.set:
            k, sep, v = item.partition("=")
            if not sep:
                raise SystemExit(f"--set expects field=value, got {item}")
            fields[k.strip()] = None if v.strip().lower() in ("null", "none", "") else v.strip()
        row = upsert_person(crm_dir, args.id, fields, today)
        print(json.dumps(row, ensure_ascii=False))
        return 0

    people = read_jsonl(crm_dir / "people.jsonl")
    touches = read_jsonl(crm_dir / "touches.jsonl")
    apps = read_jsonl(crm_dir / "applications.jsonl")
    if args.cmd == "due":
        day = parse_date(args.date) if args.date else today
        print(f"due on {day.isoformat()}")
        print_due(due_items(people, touches, apps, day, load_config(crm_dir)), {p["id"]: p for p in people})
    elif args.cmd == "report":
        print(report(people, touches, apps))
    elif args.cmd == "inbox":
        parse_date(args.since)
        print(inbox(people, touches, apps, args.since))
    return 0


if __name__ == "__main__":
    sys.exit(main())
