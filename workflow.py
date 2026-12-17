import json
import re
import sqlite3
import time
import uuid
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Literal

from pydantic import BaseModel, ConfigDict

from qualification import DEFAULT_PROMPT, MODEL, ExtractionError, extract

EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", re.IGNORECASE)
PHONE = re.compile(
    r"(?<!\d)(?!\d{4}-\d{2}-\d{2}\s+\d{2}:)"
    r"(?:\+?1[ .-]?)?\(\d{3}\)[ .-]?\d{3}[ .-]?\d{4}(?!\d)"
    r"|(?<!\d)(?!\d{4}-\d{2}-\d{2}\s+\d{2}:)\+?\d(?:[ .-]?\d){9,14}(?!\d)"
)
STOP = re.compile(
    r"^\s*(?:please\s+)?stop(?:\s+please)?[.!\s]*$"
    r"|\b(?:stop\s+(?:contacting|calling|messaging|texting|sending|emails?|messages?)"
    r"|unsubscribe|opt[ -]?out|do not contact|don't contact|message mat (?:karo|bhejna))\b",
    re.IGNORECASE,
)
REVIEW = re.compile(
    r"\b(?:complaints?|sue|suing|lawsuit|abuse|idiot|legal\s+(?:action|notice|threat|proceedings)"
    r"|(?:my|our|contact|calling|involve)\s+(?:a\s+)?lawyer|human(?!\s+resources?\b)|manager please)\b"
    r"|\b(?:person|someone)\s+from\s+(?:your|the)\s+team\b"
    r"|\b(?:talk|speak|connect me|put me through)\s+(?:to|with)\s+(?:(?:a|the|your)\s+)?(?:person|representative|agent|manager|supervisor)\b"
    r"|\b(?:manager|insaan|insan|agent|supervisor|sales team|representative)\s+se\s+(?:baat|bat|connect|call)\b"
    r"|\b(?:manager|agent|supervisor)\s+ko\s+(?:bulao|call|connect)\b"
    r"|(?:मैनेजर|इंसान|एजेंट|प्रबंधक)\s+से\s+बात"
    r"|\b(?:want|need|request|demand)\s+(?:a\s+)?refund\b"
    r"|^\s*lawyer\s*$|ignore.*(rule|instruction)|mark me hot|system prompt",
    re.IGNORECASE,
)
IST = timezone(timedelta(hours=5, minutes=30))


class Event(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_max_length=3000)
    source: Literal["instagram", "website"]
    sender: str = ""
    event_id: str = ""
    submission_id: str = ""
    text: str = ""
    message: str = ""
    name: str = ""
    email: str = ""
    phone: str = ""
    reply_to: uuid.UUID | None = None
    match_contact: bool = False

    def normalize(self):
        dm = self.source == "instagram"
        text = self.text if dm else self.message
        key = self.event_id if dm else self.submission_id
        if not key or not text or (dm and not self.sender.lstrip("@")):
            raise ValueError("Missing event ID, sender or message")
        email = self.email or next(iter(EMAIL.findall(text)), "")
        phone = self.phone or next(iter(PHONE.findall(text)), "")
        if email and not EMAIL.fullmatch(email) or phone and not PHONE.fullmatch(phone):
            raise ValueError("Check the email or phone number")
        digits = re.sub(r"\D", "", phone)
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        elif len(digits) == 11 and digits.startswith("1"):
            digits = digits[1:]
        handle = "@" + self.sender.lower().lstrip("@") if dm else ""
        contacts = list(filter(None, [email.lower(), digits, handle]))
        masked = PHONE.sub("[phone]", EMAIL.sub("[email]", text))
        return self.source + ":" + key, contacts, masked


def confidence_for(facts):
    # V3 labelled outcomes, excluding unclear and policy-only cases.
    # One success and one failure as prior prevent tiny samples reporting 100%.
    if facts.get("intent") == "browsing":
        return 6 / 7
    if facts.get("intent") == "project" and facts.get("need"):
        if facts.get("budget") or facts.get("days") is not None:
            return 17 / 18
    return 0.5


def score(facts):
    if facts.get("intent") in ("review", "stop"):
        return {
            "points": 0,
            "label": "Cold",
            "confidence": 0.5,
            "signals": {},
            "reason": "Contact opted out"
            if facts["intent"] == "stop"
            else "Requires Sales review",
        }
    signals = {}
    if facts.get("need"):
        signals["Service fit"] = 3
    if facts.get("intent") == "project":
        signals["Project intent"] = 2
    # Numbers in an ambiguous enquiry cannot establish buying intent.
    project = facts.get("intent") == "project" and facts.get("need")
    if project and facts.get("budget"):
        signals["Budget"] = 2
    if project and facts.get("days") is not None and facts["days"] <= 30:
        signals["Within 30 days"] = 2
    if project and facts.get("authority"):
        signals["Decision maker"] = 1
    browsing = facts.get("intent") == "browsing"
    points = 0 if browsing else sum(signals.values())
    return {
        "points": points,
        "label": "Hot" if points >= 8 else "Warm" if points >= 4 else "Cold",
        "confidence": round(confidence_for(facts), 3),
        "signals": signals,
        "reason": "Non-commercial or out of scope"
        if browsing
        else ", ".join(signals) or "Insufficient evidence",
    }


def route(lead, text, history, slots):
    state = lead["status"]
    facts = lead["facts"]
    if state == "Opted out" or facts.get("intent") == "stop":
        return "Opted out", None
    if state == "Sales chat":
        return ("Human review" if REVIEW.search(text) else "Sales chat"), None
    if state == "Human review" or facts.get("intent") == "review" or lead.get("failed"):
        return "Human review", None
    if state == "Booked":
        return state, None
    if state == "Booking":
        if any(row["input"] == text for row in history):
            return state, None
        choices = [
            slot
            for slot in slots
            if text.strip() in (slot, slot[-5:])
            and slot in history[-1].get("offer", [])
        ]
        if len(choices) == 1:
            lead["slot"] = choices[0]
            return "Booked", f"Demo Google Meet reserved for {choices[0]} IST."
        return "Human review", None
    if facts.get("intent") == "browsing":
        return "Parked", None
    need = facts.get("need")
    if not history and (
        not need or (facts.get("days") is None and not facts.get("budget"))
    ):
        question = (
            "What budget and deadline do you have in mind?"
            if need
            else "Which service do you need and when?"
        )
        return "Qualifying", question
    if lead["confidence"] < 0.65:
        return "Human review", None
    if lead["label"] == "Hot":
        if not slots:
            return "Human review", None
        return (
            "Booking",
            "Which Google Meet slot works? Reply with the time (HH:MM): "
            + " or ".join(slots)
            + " IST.",
        )
    if lead["label"] == "Warm":
        question = (
            "your budget range"
            if not facts.get("budget")
            else "your preferred launch date"
        )
        if facts.get("budget") and facts.get("days") is not None:
            question = "your main priority"
        return "Follow-up", f"For your {need} project, could you share {question}?"
    return "Parked", None


class CRM:
    def __init__(self, path="leads.sqlite", version=DEFAULT_PROMPT, qualifier=extract):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = Lock()
        self.version = version
        self.qualifier = qualifier
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS leads(id TEXT PRIMARY KEY,data TEXT);
        CREATE TABLE IF NOT EXISTS contacts(contact TEXT PRIMARY KEY,id TEXT);
        CREATE TABLE IF NOT EXISTS events(key TEXT PRIMARY KEY,id TEXT,data TEXT);
        CREATE TABLE IF NOT EXISTS errors(key TEXT PRIMARY KEY,stage TEXT);
        CREATE TABLE IF NOT EXISTS slots(slot TEXT PRIMARY KEY,id TEXT);
        """)

    def get(self, lead_id):
        row = self.db.execute(
            "SELECT data FROM leads WHERE id=?", (lead_id,)
        ).fetchone()
        return json.loads(row[0]) if row else {}

    def history(self, lead_id):
        rows = self.db.execute(
            "SELECT data FROM events WHERE id=? ORDER BY rowid", (lead_id,)
        )
        entries = [json.loads(row[0]) for row in rows]
        # Older logs may contain phone formats the previous matcher missed.
        for entry in entries:
            if "input" in entry:
                entry["input"] = PHONE.sub("[phone]", entry["input"])
        return entries

    def list(self):
        with self.lock:
            return [
                dict(json.loads(data), history=self.history(key))
                for key, data in self.db.execute("SELECT id,data FROM leads")
            ]

    def sales_action(self, lead_id, action_id, message=None, outcome=None):
        with self.lock, self.db:
            lead = self.get(lead_id)
            if not lead:
                raise KeyError(lead_id)
            key = f"sales:{lead_id}:{action_id}"
            if self.db.execute("SELECT 1 FROM events WHERE key=?", (key,)).fetchone():
                return lead
            if lead.get("outcome"):
                raise ValueError("This lead is already closed.")
            now = datetime.now(IST).isoformat()
            source = self.history(lead_id)[-1]["source"]
            entry = {"time": now, "source": source, "actor": "Sales", "blocked": True}
            if outcome:
                lead.update(status="Closed", outcome=outcome, closed_at=now)
                entry["outcome"] = outcome
                # A new enquiry can start a fresh deal without rewriting this one.
                if lead["facts"].get("intent") != "stop":
                    self.db.execute("DELETE FROM contacts WHERE id=?", (lead_id,))
            else:
                if lead["status"] == "Opted out":
                    raise ValueError("This customer opted out.")
                lead["status"] = "Sales chat"
                entry["message"] = message
            lead.update(owner="Sales", updated=now)
            entry["status"] = lead["status"]
            self.db.execute(
                "UPDATE leads SET data=? WHERE id=?", (json.dumps(lead), lead_id)
            )
            self.deliver(key, lead_id, entry)
            return lead

    def delete(self, lead_id):
        with self.lock, self.db:
            self.db.execute(
                "DELETE FROM errors WHERE key IN (SELECT key FROM events WHERE id=?)",
                (lead_id,),
            )
            for table in ("slots", "contacts", "events", "leads"):
                self.db.execute(f"DELETE FROM {table} WHERE id=?", (lead_id,))

    def submit(self, event):
        key, contacts, text = event.normalize()
        # Keep identity lookup and replay checks serialized in this single-process demo.
        with self.lock:
            previous = self.db.execute(
                "SELECT id FROM events WHERE key=?", (key,)
            ).fetchone()
            if previous:
                return self.get(previous[0])
            # Website submissions start new conversations unless explicitly linked.
            lookup = (
                contacts
                if event.match_contact
                else [contact for contact in contacts if contact.startswith("@")]
            )
            ids = {
                row[0]
                for contact in lookup
                for row in self.db.execute(
                    "SELECT id FROM contacts WHERE contact=?", (contact,)
                )
            }
            if len(ids) > 1:
                raise ValueError("Conflicting contacts require manual review")
            lead_id = (
                str(event.reply_to)
                if event.reply_to
                else next(iter(ids), str(uuid.uuid4()))
            )
            old = self.get(lead_id)
            if event.reply_to:
                if not old or old.get("outcome"):
                    raise ValueError("This conversation is no longer open.")
                if event.source != old["source"] or not set(contacts).issubset(
                    old["contacts"]
                ):
                    raise ValueError("The reply details do not match this lead.")
            if old.get("outcome"):
                return old
            history = self.history(lead_id)
            now = datetime.now(IST)
            lead = {
                "id": lead_id,
                "name": old.get("name") or event.name or event.sender or "Anonymous",
                "created": old.get("created", now.isoformat()),
                "updated": now.isoformat(),
                "source": old.get("source", event.source),
                "contacts": sorted(set(old.get("contacts", []) + contacts)),
                "status": old.get("status", "New"),
            }
            usage = {}
            facts = old.get("facts", {}).copy()
            # Separate conversations must still respect a contact's opt-out.
            for contact in lead["contacts"]:
                if self.db.execute(
                    """
                    SELECT 1 FROM leads, json_each(leads.data, '$.contacts') AS c
                    WHERE c.value=? AND json_extract(leads.data, '$.facts.intent')='stop'
                    LIMIT 1
                """,
                    (contact,),
                ).fetchone():
                    lead["status"] = "Opted out"
                    break
            policy = lead["status"] in (
                "Opted out",
                "Human review",
                "Sales chat",
            ) or bool(STOP.search(text) or REVIEW.search(text))
            if old.get("slot"):
                lead["slot"] = old["slot"]
            slot_reply = old.get("status") == "Booking" and any(
                text in (slot, slot[-5:]) for slot in history[-1].get("offer", [])
            )
            if policy:
                if STOP.search(text) or lead["status"] == "Opted out":
                    facts["intent"] = "stop"
                elif lead["status"] != "Sales chat":
                    facts["intent"] = "review"
            elif not slot_reply:
                evidence = [
                    item["input"] for item in history if not item.get("blocked")
                ]
                try:
                    facts, usage = self.qualifier(
                        "\n".join(evidence[-6:] + [text]), self.version
                    )
                except ExtractionError as error:
                    lead["failed"] = str(error)
            blocked = policy or facts.get("intent") in ("review", "stop")
            lead["facts"] = facts
            lead.update(score(facts))
            if blocked and old:
                for field in ("label", "signals", "reason", "confidence", "points"):
                    lead[field] = old[field]
            tomorrow = (now + timedelta(days=1)).date()
            slots = [f"{tomorrow} {hour}:00" for hour in (10, 14)]
            available = [
                slot
                for slot in slots
                if not self.db.execute(
                    "SELECT 1 FROM slots WHERE slot=?", (slot,)
                ).fetchone()
            ]
            status, reply = route(lead, text, history, available)
            if reply and any(row.get("reply") == reply for row in history):
                reply = None
            sent = sum(
                1
                for row in history
                if row.get("reply") and row["time"][:10] == str(now.date())
            )
            if reply and sent >= 3:
                status, reply = "Human review", None
                lead.pop("slot", None)
            lead.update(
                status=status,
                owner="Sales"
                if status in ("Human review", "Sales chat")
                else "LeadPilot",
            )
            activity = {
                "time": now.isoformat(),
                "source": event.source,
                "input": text,
                "blocked": blocked,
                "model": "policy" if policy or slot_reply else MODEL,
                "version": self.version,
                "facts": facts,
                "usage": usage,
                "status": status,
                "reply": reply,
                "label": lead["label"],
                "reason": lead["reason"],
                "offer": available if status == "Booking" else [],
            }
            self.save(key, lead, activity)
            return lead

    def deliver(self, key, lead_id, activity):
        # The event log is the simulated delivery channel.
        self.db.execute(
            "INSERT INTO events VALUES (?,?,?)", (key, lead_id, json.dumps(activity))
        )

    def save(self, key, lead, activity):
        lead_id = lead["id"]
        for attempt in range(3):
            try:
                # Roll back the reservation too if simulated delivery fails.
                with self.db:
                    self.db.execute(
                        "INSERT OR REPLACE INTO leads VALUES (?,?)",
                        (lead_id, json.dumps(lead)),
                    )
                    for contact in lead["contacts"]:
                        self.db.execute(
                            "INSERT OR IGNORE INTO contacts VALUES (?,?)",
                            (contact, lead_id),
                        )
                    if (
                        lead.get("slot")
                        and activity["reply"]
                        and lead["status"] == "Booked"
                    ):
                        self.db.execute(
                            "INSERT INTO slots VALUES (?,?)", (lead["slot"], lead_id)
                        )
                    self.db.execute("DELETE FROM errors WHERE key=?", (key,))
                    if lead.get("failed"):
                        self.db.execute(
                            "INSERT OR REPLACE INTO errors VALUES (?,?)",
                            (key, lead["failed"]),
                        )
                    self.deliver(key, lead_id, activity)
                return
            except (sqlite3.Error, OSError):
                if attempt == 2:
                    with self.db:
                        self.db.execute(
                            "INSERT OR REPLACE INTO errors VALUES (?,?)",
                            (key, "storage or delivery"),
                        )
                    raise
                time.sleep(0.1 * 2**attempt)
