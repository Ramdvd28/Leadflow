"""Opt-in adapters. No customer payloads in telemetry."""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import urllib.request


def signed(body, signature):
    key = os.getenv("META_APP_SECRET", "")
    expected = "sha256=" + hmac.new(key.encode(), body, hashlib.sha256).hexdigest()
    return bool(key) and hmac.compare_digest(expected, signature or "")


def envelopes(body):
    for entry in body.get("entry", []):
        if body.get("object") == "instagram" and entry.get("id") == os.getenv("IG_ACCOUNT_ID") and entry.get("id"):
            for item in entry.get("messaging", []):
                msg = item.get("message", {})
                sender = item.get("sender", {}).get("id", "")
                if not msg.get("is_echo") and msg.get("text") and sender.isdigit() and sender != entry["id"]:
                    yield dict(mid=msg["mid"], sender={"username":"ig_"+sender}, text=msg["text"]), sender
        if body.get("object") == "whatsapp_business_account":
            for change in entry.get("changes", []):
                value = change.get("value", {})
                phone = value.get("metadata", {}).get("phone_number_id")
                if not phone or phone != os.getenv("WA_PHONE_ID"):
                    continue
                for msg in value.get("messages", []):
                    if msg.get("type") == "text":
                        yield dict(submission=msg["id"], channel="whatsapp", phone=msg["from"],
                                   message=msg["text"]["body"]), msg["from"]


def post(url, data, auth):
    if url.startswith(("https://graph.instagram.com/", "https://graph.facebook.com/")):
        raise RuntimeError("Local simulation build blocks live messaging")
    req = urllib.request.Request(url, json.dumps(data).encode(),
                                 {"Content-Type": "application/json", "Authorization": auth})
    with urllib.request.urlopen(req, timeout=8) as response:
        return json.loads(response.read() or b"{}")


def send(channel, recipient, text):
    version = os.environ["META_VERSION"]
    instagram = channel == "instagram"
    account = os.environ["IG_ACCOUNT_ID" if instagram else "WA_PHONE_ID"]
    token = os.environ["IG_TOKEN" if instagram else "WA_TOKEN"]
    if not (re.fullmatch(r"v\d+\.\d+", version) and account.isdigit() and recipient.isdigit()):
        raise ValueError("Invalid Meta configuration")
    host = "graph.instagram.com" if instagram else "graph.facebook.com"
    data = ({"recipient":{"id":recipient}, "message":{"text":text}} if instagram else
            {"messaging_product":"whatsapp", "to":recipient, "type":"text", "text":{"body":text}})
    result = post(f"https://{host}/{version}/{account}/messages", data, "Bearer " + token)
    return result["message_id"] if instagram else result["messages"][0]["id"]


class Trace:
    def __init__(self):
        self.start = self.last = time.time_ns()
        self.origin = time.perf_counter_ns()
        self.stages = {}

    def mark(self, stage):
        current = self.start + time.perf_counter_ns() - self.origin
        self.stages[stage] = round((current-self.last)/1e6, 3)
        self.last = current

    def export(self, action):
        if not os.getenv("LANGFUSE_PUBLIC_KEY") or not os.getenv("LANGFUSE_SECRET_KEY"):
            return
        host = os.getenv("LANGFUSE_HOST","https://cloud.langfuse.com").rstrip("/")
        if not host.startswith("https://"):
            raise ValueError("HTTPS required")
        token = base64.b64encode((os.environ["LANGFUSE_PUBLIC_KEY"]+":"+os.environ["LANGFUSE_SECRET_KEY"]).encode())
        trace_id, parent = secrets.token_hex(16), secrets.token_hex(8)
        def span(name, start, end, **extra):
            return dict(name=name, traceId=trace_id, startTimeUnixNano=str(start), endTimeUnixNano=str(end), **extra)
        spans = [span("lead."+action, self.start, self.last, spanId=parent)]
        t = self.start
        for name, ms in self.stages.items():
            end = t + int(ms*1e6)
            spans.append(span(name, t, end, spanId=secrets.token_hex(8), parentSpanId=parent))
            t = end
        data = {"resourceSpans":[{"resource":{"attributes":[{"key":"service.name","value":{"stringValue":"leadflow"}}]},
                                  "scopeSpans":[{"scope":{"name":"leadflow"},"spans":spans}]}]}
        post(host+"/api/public/otel/v1/traces", data, "Basic "+token.decode())
