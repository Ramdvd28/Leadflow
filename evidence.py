"""Ground project terms in literal source clauses before scoring."""
import re
from dataclasses import dataclass

MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DAY = r"\d{1,2}(?:st|nd|rd|th)?"
TERMS = {
    "budget": re.compile(
        r"(?:[$₹]|\b(?:rs\.?|inr|usd))\s*\d+(?:,\d{2,3})*(?:\.\d+)?(?:\s*(?:k|lakhs?)\b)?"
        r"|\b\d+(?:\.\d+)?\s*(?:k|lakhs?)\b", re.I),
    "timeline": re.compile(
        rf"\b(?:{MONTH} {DAY}|{DAY} {MONTH})(?:,? \d{{4}})?\b"
        r"|\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)\b"
        r"|\b(?:asap|urgent|this month|next week|this week|next month|tomorrow|next year|"
        r"next quarter|\d+ (?:days?|weeks?|months?)|jaldi|agle hafte|agle mahine|"
        r"monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"
        r"|इस महीने|अगले हफ्ते|जल्दी", re.I),
}
# Do not break decimal amounts, grouped digits or dates containing commas.
BREAK = re.compile(
    r"[;!?\n]|(?<!\brs)\.(?!\d)|,(?!\d| \d{4}\b)"
    r"|\b(?:but|lekin|magar|however|instead|par|and|aur)\b", re.I)
REVISED = re.compile(r"\b(?:correction|actually|revised|changed|updated|moved|now|ab|final|confirmed|approved)\b", re.I)
REJECT = re.compile(r"\b(?:previous|old|original|earlier|rejected|unapproved|not|nahi|cancelled|withdrawn|hypothetical)\b", re.I)
EXCLUDE = {
    "budget": re.compile(r"\b(?:quot(?:e[ds]?|ation)|estimate[ds]?|proposal|cost us|last agency|pichli agency)\b", re.I),
    "timeline": re.compile(r"\b(?:kickoff|kick-off|discovery call|demo call|meeting|start date)\b", re.I),
}
WITHDRAW = {
    "budget": re.compile(r"\b(?:budget|funding|amount)\b", re.I),
    "timeline": re.compile(r"\b(?:timeline|deadline|delivery|launch|date|schedule)\b", re.I),
}
UNCERTAIN = re.compile(
    r"\b(?:unknown|undecided|unconfirmed|tbd|unclear|pending|maybe|tentative|not sure|not decided|"
    r"no|cancell?ed|cancell?ing|withdrew|withdrawn|revoked|rescinded|postponed|nahi|unsure|not fixed|not final)\b", re.I)


@dataclass(frozen=True)
class Term:
    value: str | None = None
    evidence: str | None = None
    status: str = "absent"
    revised: bool = False


def slot_clause(clause, awaiting_slot):
    """A budget revision in another clause must not turn a call into a deadline."""
    if re.search(r"\b(?:deadline|launch|delivery|deliver|ship|timeline|due)\b", clause, re.I):
        return False
    if re.search(r"\b(?:call|meeting|consultation)\b", clause, re.I):
        return True
    return (awaiting_slot and not REVISED.search(clause)
            and re.search(r"\b(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day|\d{1,2}\s*(?:am|pm)|\d{1,2}:\d{2})\b", clause, re.I)
            and len(list(TERMS["timeline"].finditer(clause))) == 1)


def resolve_terms(message, *, awaiting_slot=False):
    """Return a selected span, an explicit hold, or absence for each project term."""
    clauses = [part.strip() for part in BREAK.split(message) if part.strip()]
    deadlines = [c for c in clauses if not slot_clause(c, awaiting_slot)]
    return {"budget": resolve("budget", clauses), "timeline": resolve("timeline", deadlines)}


def resolve(name, clauses):
    choices = {}
    mentioned = False
    withdrawn = False
    for clause in clauses:
        matches = list(TERMS[name].finditer(clause))
        if not matches:
            if WITHDRAW[name].search(clause) and (UNCERTAIN.search(clause) or REVISED.search(clause)):
                withdrawn = True
            continue
        mentioned = True
        if REJECT.search(clause) or EXCLUDE[name].search(clause):
            continue
        if UNCERTAIN.search(clause):
            withdrawn = True
            continue
        # A missing unit on one side of a range is not a single firm amount or date.
        if len(matches) == 1:
            left, right = clause[:matches[0].start()], clause[matches[0].end():]
            if (re.search(r"\d\s*(?:-|–|to|or|ya)\s*$", left, re.I)
                    or re.match(r"\s*(?:-|–|to|or|ya)\s*\d", right, re.I)):
                withdrawn = True
                continue
        # An explicit "changed from X to Y" binds the revision to the second span.
        if len(matches) == 2 and REVISED.search(clause):
            left, right = matches
            if (re.search(r"\bfrom\s*$", clause[:left.start()], re.I)
                    and clause[left.end():right.start()].strip().lower() == "to"):
                matches = [right]
        for match in matches:
            value = match[0]
            choices[value.casefold()] = Term(value, clause, "selected", bool(REVISED.search(clause)))
    if withdrawn:
        return Term(status="unresolved")
    if len(choices) == 1:
        return next(iter(choices.values()))
    return Term(status="unresolved" if mentioned else "absent")
