"""Constrain the model to evidence spans before accepting its output."""
import json
import re
import time
import urllib.request
from pathlib import Path

from jsonschema import validate

from .evidence import resolve_terms

PACK = Path(__file__).parent / "prompts"
PATTERNS = {
    "need": r"\b(web portal|website|web site|websit|crm|chatbot|chat bot|automation|mobile app|dashboard|api integration|automtion|ecommerce)\b",
    "role": r"\b(owner|co-founder|founder|director|ceo|decision maker|intern|student)\b",
    "company": r"\b(?:at|company[: ]+) +([A-Z][a-zA-Z]+)\b",
    "location": r"\b(Pune|Mumbai|Delhi|Bengaluru|Chennai|Hyderabad|Kolkata)\b",
    "contact": r"[\w.+-]+@[\w.-]+\.[a-z]{2,}|\+?\d(?:[ -]?\d){9,14}\b",
}


def candidates(message, terms=None):
    terms = resolve_terms(message) if terms is None else terms
    result = {}
    for key, pattern in PATTERNS.items():
        m = re.search(pattern, message, 0 if key == "company" else re.I)
        result[key] = m[m.lastindex or 0] if m else None
    for field, words in {"need":["वेबसाइट","चैटबॉट","मोबाइल ऐप","ऑटोमेशन","सीआरएम"],
                         "role":["मालिक","संस्थापक","निदेशक","malik"]}.items():
        if not result[field]:
            result[field] = next((w for w in words if w in message.lower()), None)
    # Keep the seven-key model contract and original field order for cached replies.
    result.update({name: term.value for name, term in terms.items()})
    return {k: result[k] for k in ("need", "budget", "timeline", "role", "company", "location", "contact")}


def schema(spans):
    return {"type": "object", "additionalProperties": False,
            "required": list(spans), "properties": {
                k: {"enum": [v, None] if v else [None]} for k, v in spans.items()}}


def ask(prompt, message, contract):
    body = dict(model="qwen-local", temperature=0, seed=42, max_tokens=180,
                messages=[{"role": "system", "content": prompt},
                          {"role": "user", "content": json.dumps({
                              "enquiry": message, "choices": contract["properties"]
                          }, ensure_ascii=False)}],
                response_format={"type": "json_schema", "json_schema": {
                    "name": "lead", "strict": True, "schema": contract}})
    request = urllib.request.Request("http://127.0.0.1:18088/v1/chat/completions",
                                     json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def extract(message, version, model, *, terms=None):
    spans = candidates(message, terms)
    contract = schema(spans)
    if model is None:
        validate(spans, contract)
        return spans, []
    prompt = (PACK / f"{version}.txt").read_text(encoding="utf8")
    errors = []
    for attempt in range(3):
        try:
            raw = model(prompt, message, contract)
            data = json.loads(raw.strip().removeprefix("\x60\x60\x60json").removesuffix("\x60\x60\x60"))
            validate(data, contract)
            return data, errors
        except Exception as exc:
            errors.append(type(exc).__name__)
            prompt += "\n" + (PACK / "repair.txt").read_text(encoding="utf8")
            time.sleep(.05 * 2**attempt)
    return spans, errors


