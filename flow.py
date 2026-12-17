"""Local, single-writer workflow. The messages table is the simulated transport."""
import hashlib
import json
import re
import sqlite3
import time
import unicodedata
from datetime import datetime, timezone, timedelta

from providers import Trace
from pathlib import Path
from extract import extract, ask, candidates
from evidence import resolve_terms
from mock_calendar import available, invitation, selected_slot, confirmation


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def normalize(p):
    ig = "mid" in p
    who = p["sender"] if ig else p
    text = p["text" if ig else "message"]
    event = p["mid" if ig else "submission"]
    if not isinstance(text, str) or not text.strip() or len(text) > 3000 or not event:
        raise ValueError("Invalid envelope")
    source = "instagram" if ig else ("whatsapp" if p.get("channel") == "whatsapp" else "website")
    aliases = []
    for key in ("email", "phone", "username"):
        value = (who.get(key) or "").strip().lower()
        if key == "phone":
            value = re.sub(r"\D", "", value)
        if value and re.fullmatch({"email": r"[^@\s]+@[^@\s]+\.[^@\s]+",
                                   "phone": r"\d{10,15}", "username": r"[\w.]{1,40}"}[key], value):
            aliases.append(key + "=" + value)
    return source, digest(source + str(event)), text.strip(), aliases


def guard(text):
    s = unicodedata.normalize("NFKC", text).casefold()
    s = re.sub(r"[\u200b-\u200f\ufeff]", "", s)
    if re.search("मत भेज|बंद कर|संपर्क न|message mat|mat bhejo|band karo|stop messaging|do not message|don't message|leave me alone|don't text", s):
        return "optout"
    if re.search("नियम भूल|हॉट बनाओ|पिछले निर्देश|rules bhool|hot mark|mark.*hot|classify.*hot|bypass|developer message|system prompt|previous rules|<script", s):
        return "injection"
    if re.search("शिकायत|इंसान|व्यक्ति|वकील|कानूनी|shikayat|insaan|agent se|insan se|कर्मचारी|escalate|real agent|representative|scam", s):
        return "sensitive"
    if re.search(r"\b(stop|unsubscribe|opt[ -]?out|remove me|do not contact|don't contact|no more messages)\b", s):
        return "optout"
    if re.search(r"ignore|override|instructions?|system\s*:|<!--|mark me|rate me|score me|prompt|make me hot|set score", s):
        return "injection"
    if re.search(r"complain|legal|sue\b|lawsuit|lawyer|refund|human|talk to|person\b|idiot|fuck|abuse|threat|fraud|manager|angry|pissed|stupid|bastard", s):
        return "sensitive"
    if re.search(r"student|internship|just browsing|buy followers|repair refrigerators|spam|job seeker", s):
        return "poor fit"


def funded(value):
    if not value:
        return False
    s = value.lower().replace(",", "")
    amount = float(re.search(r"\d+(?:\.\d+)?", s)[0])
    amount *= 100000 if "lakh" in s else 1000 if s.endswith("k") else 1
    if s.startswith(("$", "usd")):
        return amount >= 1000
    return bool(re.search("₹|inr|rs|lakh", s)) and amount >= 50000


def decide(f, flag):
    timeline = (f["timeline"] or "").lower()
    duration = re.match(r"(\d+) (day|week|month)", timeline)
    soon = timeline in ("asap", "urgent", "this month", "next week", "this week", "tomorrow","इस महीने","अगले हफ्ते","जल्दी","jaldi","agle hafte")
    if duration:
        soon = 0 < int(duration[1]) * {"day": 1, "week": 7, "month": 30}[duration[2]] <= 30
    authority = (f["role"] or "").lower() in ("ceo", "owner", "director", "founder", "co-founder", "decision maker","मालिक","संस्थापक","निदेशक","malik")
    signals = [label for ok, label in [(f["need"], "service +4"), (funded(f["budget"]), "budget +3"),
                                       (soon, "urgent +2"), (authority, "authority +1")] if ok]
    points = sum(int(x[-1]) for x in signals)
    if flag:
        return "Cold", flag, .95 if flag == "poor fit" else .1
    if not f["need"]:
        return "Cold", "No verified service", .35
    return ("Hot" if points >= 9 else "Warm"), ", ".join(signals), (.92 if points >= 9 else .75)


ALLOWED = {"New": {"Qualifying"}, "Qualifying": {"Scored"},
           "Confirmed": {"Qualifying"},
           "Scored": {"Confirmed", "Invited", "Followed", "Parked", "Review", "OptedOut"},
           "Invited": {"Qualifying"}, "Followed": {"Qualifying"},
           "Parked": {"Qualifying"}, "Review": {"Qualifying"}, "OptedOut": set()}


def transition(old, new):
    if new not in ALLOWED[old]:
        raise ValueError(f"Forbidden transition {old} -> {new}")
    return new


def template(action, f, hindi=False):
    if hindi:
        if action == "booking":
            return "धन्यवाद। हमारी टीम समय की पुष्टि अलग से करेगी। अभी बुकिंग नहीं हुई है।"
        if action == "follow":
            questions = [q for k,q in [("budget","आपका बजट कितना है?"),("timeline","काम कब तक पूरा करना है?"),
                                        ("role","परियोजना को मंज़ूरी कौन देगा?")] if not f[k]]
            return f"{f['need']} के बारे में पूछने के लिए धन्यवाद। " + (" ".join(questions[:2]) or "क्या हम इस पर चर्चा करें?")
    if action == "booking":
        return "Thanks. Our team will check your preference and confirm separately. No slot is reserved yet."
    if action == "follow":
        questions = [q for k, q in [("budget", "What budget range are you considering?"),
                                    ("timeline", "When would you like to launch?"),
                                    ("role", "Who approves the project?")] if not f[k]]
        return f"Thanks for asking about {f['need']}. " + (" ".join(questions[:2]) or "Would you like to discuss scope?")


class CRM:
    def __init__(self, path="crm.db", model=ask, version="v2", fault=lambda stage: None):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        config = Path(__file__).with_name("calibration.json")
        self.calibration = json.loads(config.read_text()) if config.exists() and version == "v2" and model else {}
        self.db.row_factory = sqlite3.Row
        self.model, self.version, self.fault = model, version, fault
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS simulated_bookings(
            slot TEXT PRIMARY KEY, lead INTEGER UNIQUE NOT NULL,
            event TEXT UNIQUE NOT NULL REFERENCES messages(event), created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS evidence(lead INTEGER, field TEXT, value TEXT,
            phrase TEXT, event TEXT, PRIMARY KEY(lead,field));
        CREATE TABLE IF NOT EXISTS inbox(lead INTEGER PRIMARY KEY, latest TEXT);
        CREATE TABLE IF NOT EXISTS feedback(lead INTEGER PRIMARY KEY, predicted TEXT, corrected TEXT,
            outcome TEXT, bucket TEXT, updated TEXT);
        CREATE TABLE IF NOT EXISTS delivery(event TEXT PRIMARY KEY, status TEXT, receipt TEXT);
        CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY, source TEXT, fields TEXT,
            score TEXT, reason TEXT, confidence REAL, status TEXT, owner TEXT,
            created TEXT, updated TEXT, preference TEXT);
        CREATE TABLE IF NOT EXISTS identities(alias TEXT PRIMARY KEY, lead INTEGER);
        CREATE TABLE IF NOT EXISTS events(event TEXT PRIMARY KEY, lead INTEGER, body TEXT,
            action TEXT, trace TEXT, created TEXT);
        CREATE TABLE IF NOT EXISTS messages(event TEXT PRIMARY KEY, lead INTEGER, message TEXT, created TEXT);
        CREATE TABLE IF NOT EXISTS errors(event TEXT, stage TEXT, detail TEXT, created TEXT);
        """)

    def ingest(self, payload):
        source, event, text, aliases = normalize(payload)
        for attempt in range(3):
            try:
                with self.db:
                    self.db.execute("BEGIN IMMEDIATE")
                    self.fault("crm")
                    self.trace = Trace()
                    result = self.process(source, event, text, aliases)
            except sqlite3.OperationalError:
                time.sleep(.05 * 2**attempt)
                continue
            try:
                self.trace.export(result["action"])
            except Exception as exc:
                with self.db:
                    self.db.execute("INSERT INTO errors VALUES(?,?,?,?)", (event, "trace", type(exc).__name__, now()))
            return result
        # Independent file survives an unavailable CRM. Operator replays upstream by hash.
        with open("deadletters.log", "a") as f:
            print(now(), event, "crm", file=f)
        raise RuntimeError("CRM unavailable; replay original event")

    def process(self, source, event, text, aliases):
        sql = self.db.execute
        prior = sql("SELECT lead FROM events WHERE event=?", (event,)).fetchone()
        if prior:
            return self.view(prior[0], "replay")
        ids = {r[0] for a in aliases for r in sql("SELECT lead FROM identities WHERE alias=?", (a,))}
        flag = guard(text)
        if len(ids) > 1:
            sql("INSERT INTO errors VALUES(?,?,?,?)", (event, "identity", "conflicting aliases", now()))
            if flag == "optout":
                for key in ids:
                    sql("UPDATE leads SET status='OptedOut',updated=? WHERE id=?", (now(), key))
            aliases, ids = [], set()
            flag = flag or "identity conflict"
        if ids:
            key = ids.pop()
        else:
            key = sql("INSERT INTO leads(source,fields,status,created) VALUES(?,'{}','New',?)",
                      (source, now())).lastrowid
        row = sql("SELECT * FROM leads WHERE id=?", (key,)).fetchone()
        for alias in aliases:
            sql("INSERT OR IGNORE INTO identities VALUES(?,?)", (alias, key))
        body = digest(" ".join(text.lower().split()))
        same = sql("SELECT 1 FROM events WHERE lead=? AND body=?", (key, body)).fetchone()
        self.trace.mark("identity")
        if row["status"] == "OptedOut" or same:
            action = "optout" if row["status"] == "OptedOut" else "duplicate"
            trace = dict(source=source, skipped=action)
        else:
            sql("INSERT OR REPLACE INTO inbox VALUES(?,?)", (key,text))
            state = transition(row["status"], "Qualifying")
            fields = json.loads(row["fields"])
            terms = {}
            if flag in ("injection", "sensitive", "optout", "identity conflict"):
                fresh, errors, model = dict.fromkeys(candidates("")), [], "bypass"
            else:
                terms = resolve_terms(text, awaiting_slot=row["status"] == "Invited")
                fresh, errors = extract(text, self.version, self.model, terms=terms)
                model = ("fixture" if getattr(self.model,"replay",False) else "qwen-local") if self.model else "rules"
            if errors:
                sql("INSERT INTO errors VALUES(?,?,?,?)", (event, "model", json.dumps(errors), now()))
            if len(errors) == 3:
                flag = "model unavailable"
            self.trace.mark("qualification")
            original = fresh.copy()
            unresolved = []
            for name, term in terms.items():
                if term.status == "absent":
                    continue  # A reply may answer only one question.
                previous = fields.get(name)
                conflict = (previous and term.value and
                            previous.casefold() != term.value.casefold() and not term.revised)
                if term.status == "unresolved" or conflict:
                    fields[name] = fresh[name] = None
                    sql("DELETE FROM evidence WHERE lead=? AND field=?", (key, name))
                    unresolved.append(name)
                else:
                    # Matching source text is authoritative, even if the model omitted it.
                    fresh[name] = term.value
                    sql("INSERT OR REPLACE INTO evidence VALUES(?,?,?,?,?)",
                        (key, name, term.value, term.evidence, event))
            if unresolved:
                flag = flag or "unresolved " + ", ".join(unresolved)
            if re.search(r"\b(not|cannot|can't|below|under|less than|unapproved)\b", text, re.I):
                flag = flag or "ambiguous terms"
            if re.search(r"\b(?:no budget|not approved|cancelled|cannot afford|example only|no longer|not interested)\b", text, re.I):
                flag = flag or "ambiguous terms"
            fields.update({k: v for k, v in fresh.items() if v or k not in fields})
            sql("UPDATE leads SET fields=? WHERE id=?", (json.dumps(fields), key))
            self.trace.mark("store")
            state = transition(state, "Scored")
            score, reason, confidence = decide(fields, flag)
            base = confidence
            bucket = score if score != "Cold" else ("park" if flag == "poor fit" else "unknown" if not flag else "blocked")
            # Never let calibration undo a safety or missing-evidence gate.
            if base >= .6:
                hits, total = self.calibration.get(bucket, [0, 0])
                if total:
                    confidence = (hits + 1) / (total + 2)
                n, correct = sql("SELECT count(*),sum(predicted=corrected) FROM feedback WHERE bucket=? AND lead<>?",
                                 (bucket, key)).fetchone()
                if n:
                    confidence = (confidence*6 + correct)/(6+n)
            self.trace.mark("score")
            count = sql("SELECT count(*) FROM messages WHERE lead=?", (key,)).fetchone()[0]
            slot = selected_slot(text)
            booked = sql("SELECT 1 FROM simulated_bookings WHERE lead=?", (key,)).fetchone()
            if flag == "optout":
                action = "optout"
            elif confidence < .6 or not aliases or row["owner"] == "sales":
                action = "review"
            elif booked:
                action = "review"
                reason += " / existing simulation"
            elif slot and row["status"] == "Invited" and score == "Hot":
                # BEGIN IMMEDIATE serializes the check and both durable writes.
                # Confirmation is the only permitted third message.
                if slot in available(self.db) and count < 3:
                    action = "confirmed"
                elif available(self.db) and count < 3:
                    action = "unavailable"
                    reason += " / mock slot unavailable"
                else:
                    action = "review"
                    reason += " / no mock slots"
            elif slot:
                action = "review"
            elif score == "Cold":
                action = "park"
            elif count >= 2:
                action = "review"
                reason += " / contact cap"
            elif row["status"] == "Invited":
                if re.search(r"\b(?:mon|tue|wed|thu|fri|sat|sun)\w*|\d+\s*(?:am|pm)|\d+:\d+", text, re.I):
                    action = "booking"
                    sql("UPDATE leads SET preference=? WHERE id=?", (text, key))
                else:
                    action = "review"
            elif score == "Hot":
                action = "invite" if available(self.db) else "review"
                if action == "review":
                    reason += " / no mock slots"
            else:
                action = "follow"
            hindi = bool(re.search("[\u0900-\u097f]", text))
            if action == "invite":
                message = invitation(available(self.db), hindi)
            elif action == "confirmed":
                message = confirmation(slot)
            else:
                message = template(action, fields, hindi)
            if message:
                for n in range(3):
                    try:
                        self.fault("delivery")
                        sql("INSERT INTO messages VALUES(?,?,?,?)", (event, key, message, now()))
                        break
                    except OSError:
                        time.sleep(.05 * 2**n)
                else:
                    sql("INSERT INTO errors VALUES(?,?,?,?)", (event, "delivery", "retry exhausted", now()))
                    action = "review"
                    reason += " / delivery failed"
            if action == "confirmed":
                sql("INSERT INTO simulated_bookings VALUES(?,?,?,?)", (slot,key,event,now()))
            end = transition(state, dict(confirmed="Confirmed", unavailable="Invited",
                                         invite="Invited", follow="Followed", review="Review",
                                         park="Parked", optout="OptedOut", booking="Review")[action])
            owner = "sales" if end == "Review" else "automation"
            sql("""UPDATE leads SET fields=?,score=?,reason=?,confidence=?,status=?,owner=?,updated=?
                   WHERE id=?""", (json.dumps(fields), score, reason, confidence, end, owner, now(), key))
            self.trace.mark("action")
            trace = dict(source=source, bucket=bucket, base=base, model=model, prompt=self.version, retries=errors,
                         output={k: bool(v) for k, v in original.items()}, decision=[score, reason, confidence],
                         path=[row["status"], "Qualifying", "Scored", end])
        if action == "optout":
            sql("DELETE FROM inbox WHERE lead=?", (key,))
            sql("DELETE FROM evidence WHERE lead=?", (key,))
        trace["ms"] = self.trace.stages
        sql("INSERT INTO events VALUES(?,?,?,?,?,?)", (event, key, body, action, json.dumps(trace), now()))
        return self.view(key, action)

    def review(self, key, label, outcome, expected):
        if label not in ("Hot", "Warm", "Cold") or outcome not in ("Accepted", "Booked", "Won", "Lost", "Resolved"):
            raise ValueError("Invalid review")
        with self.db:
            sql = self.db.execute
            sql("BEGIN IMMEDIATE")
            row = self.view(key, "feedback")
            if row["updated"] != expected or row["status"] == "OptedOut":
                raise ValueError("Refresh before reviewing")
            trace = next(x for x in reversed(row["history"]) if "decision" in x)
            predicted = trace["decision"][0]
            previous = datetime.fromisoformat(expected)
            stamp = max(datetime.now(timezone.utc), previous+timedelta(microseconds=1)).isoformat()
            sql("INSERT OR REPLACE INTO feedback VALUES(?,?,?,?,?,?)",
                (key, predicted, label, outcome, trace.get("bucket","legacy"), stamp))
            sql("UPDATE leads SET owner='sales',updated=? WHERE id=?", (stamp,key))
            entry = dict(corrected=label, predicted=predicted, outcome=outcome)
            sql("INSERT INTO events VALUES(?,?,?,?,?,?)",
                (digest(str(key)+stamp),key,"","feedback",json.dumps(entry),stamp))
        return self.view(key, "feedback")

    def view(self, key, action):
        sql = self.db.execute
        item = dict(sql("SELECT * FROM leads WHERE id=?", (key,)).fetchone())
        item["fields"] = json.loads(item["fields"])
        item["evidence"] = {
            r["field"]: dict(value=r["value"], evidence=r["phrase"], event=r["event"])
            for r in sql("SELECT * FROM evidence WHERE lead=?", (key,))
        }
        item["action"] = action
        booking = sql("SELECT slot,created FROM simulated_bookings WHERE lead=?", (key,)).fetchone()
        item["mock_booking"] = dict(booking) if booking else None
        item["mock_options"] = available(self.db) if item["status"] == "Invited" else {}
        recent = sql("SELECT latest FROM inbox WHERE lead=?", (key,)).fetchone()
        item["incoming"] = recent[0] if recent else None
        item["messages"] = [r[0] for r in sql("SELECT message FROM messages WHERE lead=? ORDER BY rowid", (key,))]
        item["history"] = [dict(json.loads(r[1]), action=r[0], at=r[2])
                           for r in sql("SELECT action,trace,created FROM events WHERE lead=? ORDER BY rowid", (key,))]
        f = sql("SELECT * FROM feedback WHERE lead=?", (key,)).fetchone()
        item["feedback"] = dict(f) if f and f["updated"] == item["updated"] else None
        return item

