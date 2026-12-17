"""Process JSON lines or show a minimized sales queue."""
import argparse
import json
import sys
from flow import CRM, ask

parser = argparse.ArgumentParser()
parser.add_argument("--rules", action="store_true", help="Use the deterministic extractor for smoke tests")
parser.add_argument("--queue", action="store_true")
parser.add_argument("--db", default="crm.db")
args = parser.parse_args()
crm = CRM(args.db, None if args.rules else ask)
if args.queue:
    for row in crm.db.execute("SELECT id,score,reason,owner,updated FROM leads WHERE status='Review' AND NOT EXISTS (SELECT 1 FROM feedback WHERE feedback.lead=leads.id AND feedback.updated=leads.updated)"):
        print(json.dumps(dict(row)))
    for row in crm.db.execute("SELECT stage,count(*) AS incidents FROM errors GROUP BY stage"):
        print(json.dumps(dict(row)))
else:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            item = crm.ingest(json.loads(line))
            print(json.dumps({k:item[k] for k in ("id","source","score","reason","confidence","status","owner","action")}))
        except (ValueError, KeyError, TypeError, AttributeError):
            print('{"error":"invalid payload"}', file=sys.stderr)
