"""Fictional one-week inventory. No time service, tokens or network calls."""
import re

SLOTS = {"SIM-A": "Tue 15:00 IST", "SIM-B": "Thu 11:00 IST"}


def available(db):
    taken = {row[0] for row in db.execute("SELECT slot FROM simulated_bookings")}
    return {code: title for code, title in SLOTS.items() if code not in taken}


def selected_slot(text):
    match = re.fullmatch(r"(?:book\s+)?(SIM-[A-Z])", text.strip(), re.I)
    return match[1].upper() if match else None


def invitation(options, hindi):
    choices = " · ".join(f"{code} ({title})" for code, title in options.items())
    if hindi:
        return f"डेमो Google Meet के लिए कोड चुनें। {choices}। यह वास्तविक बुकिंग नहीं है।"
    return f"Mock Google Meet only. Reply with one code: {choices}. No real meeting."


def confirmation(slot):
    return f"Simulation confirmed · {slot} · {SLOTS[slot]}. No real meeting was created."
