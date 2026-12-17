"""Loopback dashboard and separate, signed Meta webhook listener."""
import argparse
import hmac
import json
import os
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

import providers
from flow import CRM, ask, normalize, now
from cases import cases

ROOT = Path(__file__).parent


def receive(db, body):
    for payload, recipient in providers.envelopes(body):
        channel, event, _, _ = normalize(payload)
        result = db.ingest(payload)
        if result["action"] not in ("invite","follow","booking") or os.getenv("META_SEND") != "yes":
            continue
        # Claim before sending. Unknown outcomes must be reconciled, never blindly replayed.
        with db.db:
            db.db.execute("BEGIN IMMEDIATE")
            if db.db.execute("SELECT status FROM leads WHERE id=?", (result["id"],)).fetchone()[0] == "OptedOut":
                continue
            claim = db.db.execute("INSERT OR IGNORE INTO delivery VALUES(?, 'pending', NULL)", (event,))
            if not claim.rowcount:
                continue
        try:
            receipt = providers.send(channel, recipient, result["messages"][-1])
        except Exception as exc:
            with db.db:
                db.db.execute("UPDATE delivery SET status='verify' WHERE event=?", (event,))
                db.db.execute("INSERT INTO errors VALUES(?,?,?,?)",(event,"meta",type(exc).__name__,now()))
                db.db.execute("UPDATE leads SET status='Review',owner='sales',updated=? WHERE id=? AND status!='OptedOut'",
                              (now(),result["id"]))
        else:
            with db.db:
                db.db.execute("UPDATE delivery SET status='accepted',receipt=? WHERE event=?", (receipt,event))


def page():
    return "\n".join((ROOT/name).read_text(encoding="utf8") for name in ("studio.html","desk.js","orbit.js"))+"\n</script></body></html>"


def records(db):
    result = []
    for row in db.db.execute("SELECT id FROM leads ORDER BY updated DESC,id DESC"):
        item = db.view(row[0],"")
        item["action"] = item["history"][-1]["action"]
        item["aliases"] = [r[0] for r in db.db.execute("SELECT alias FROM identities WHERE lead=?", (row[0],))]
        item["delivery"] = [r[0] for r in db.db.execute(
            "SELECT status FROM delivery JOIN events USING(event) WHERE lead=? ORDER BY events.rowid",(row[0],))]
        result.append(item)
    return result


def fixture_model():
    outputs = {x["id"]:x["output"] for x in map(json.loads,(ROOT/"responses.jsonl").read_text().splitlines())
               if x["prompt"] == "v2"}
    index = {p.get("text",p.get("message")):outputs[c["id"]] for c in cases() for p in [c["payload"]]}
    def select(prompt, message, contract):
        if message in index:
            return json.dumps(index[message])
        from extract import candidates
        return json.dumps(candidates(message))
    select.replay = True
    return select


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self, data, code=200, kind="application/json"):
        payload = (json.dumps(data) if kind=="application/json" else data).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Length",str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        path = urlsplit(self.path)
        if self.server.meta:
            q = parse_qs(path.query)
            token = os.getenv("META_VERIFY_TOKEN","")
            if (path.path=="/webhook" and token and q.get("hub.mode")==["subscribe"] and
                    hmac.compare_digest(q.get("hub.verify_token",[""])[0],token)):
                return self.reply(q.get("hub.challenge",[""])[0],200,"text/plain")
            return self.reply({},403)
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            return self.reply({},403)
        if path.path == "/":
            html = page()
            return self.reply(html.replace("/*DATA*/",json.dumps(dict(token=self.server.token,mode=self.server.mode))),200,"text/html")
        if path.path == "/api":
            return self.reply(records(self.server.crm))
        self.reply({},404)

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length",0))
            if not 0<size<=262144:
                return self.reply({},413)
            raw = self.rfile.read(size)
            db = self.server.crm
            if self.server.meta:
                if self.path != "/webhook" or not providers.signed(raw,self.headers.get("X-Hub-Signature-256")):
                    return self.reply({},403)
                receive(db,json.loads(raw))
                return self.reply({"ok":True})
            if self.headers.get("X-Local-Key") != self.server.token:
                return self.reply({},403)
            data = json.loads(raw)
            if self.path == "/ingest":
                result = db.ingest(data)
            elif self.path == "/review":
                result = db.review(data["id"],data["label"],data["outcome"],data["updated"])
            else:
                return self.reply({},404)
            self.reply({"id":result["id"],"action":result["action"]})
        except (ValueError,KeyError,TypeError,AttributeError,IndexError):
            self.reply({"error":"Check the form or refresh the queue."},400)
        except Exception:
            self.reply({"error":"Processing failed. Check the error queue."},503)


def serve(db,mode,port,meta=False,launch=False):
    server = HTTPServer(("127.0.0.1",port),Handler)
    server.token = secrets.token_hex(24)
    server.crm,server.mode,server.meta = db,mode,meta
    print(f"http://127.0.0.1:{server.server_port}",flush=True)
    if launch and not meta:
        import webbrowser
        webbrowser.open(f"http://127.0.0.1:{server.server_port}")
    server.serve_forever()


def seed(db):
    names = iter("ray lee dan ana amir fox jon zara sam leo eva nina".split())
    for case in list(cases())[1:15]:
        if case["id"] not in (6,11):
            p = case["payload"]
            name = next(names)
            who = p.get("sender",p)
            who["email"] = name+"@example.test"
            if "sender" in p:
                who["username"] = name
            db.ingest(p)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db",default="crm.db")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--mode",choices=["rules","qwen","demo"],default="qwen")
    parser.add_argument("--open",action="store_true")
    parser.add_argument("--meta",action="store_true")
    args = parser.parse_args()
    if args.meta and os.getenv("META_SEND") == "yes":
        parser.error("Outbound messaging is disabled in this simulation build")
    if args.meta and args.mode != "qwen":
        parser.error("Meta requires qwen mode")
    model = fixture_model() if args.mode=="demo" else ask if args.mode=="qwen" else None
    db = CRM(":memory:" if args.mode=="demo" else args.db,model)
    if args.mode=="demo":
        seed(db)
    serve(db,args.mode,args.port,args.meta,args.open)
