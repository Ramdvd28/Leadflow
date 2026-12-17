"""Build a single-file snapshot with no server or third-party assets."""
import json
from server import ROOT, CRM, cases, page, records, fixture_model

if __name__ == "__main__":
    db = CRM(":memory:",fixture_model())
    for case in cases():
        db.ingest(case["payload"])
    data = dict(mode="snapshot",rows=records(db))
    (ROOT/"demo.html").write_text(page().replace("/*DATA*/",json.dumps(data).replace("<",r"\u003c")),encoding="utf8")
