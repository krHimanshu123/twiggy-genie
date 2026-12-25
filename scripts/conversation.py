"""Exercise an isolated end-to-end chat with no token or confirmation logging."""
import json,sys,httpx
from pathlib import Path
from urllib.parse import urlsplit

base=sys.argv[1].rstrip("/")
url=urlsplit(base)
label=url.port or url.hostname
report=Path("docs/reports") / f"conversation-{label}.json"
rows=[]
with httpx.Client(base_url=base,timeout=55) as client:
    client.headers["Authorization"]="Bearer "+client.post("/api/eval/token",json={"budget":1500,"allergens":["peanut"]}).json()["token"]
    preview=None
    for text in ["Find a vegetarian dosa under 1200", "Add the first one", "Make it two", "Preview my order", "Yes, confirm", "Where is my order?"]:
        response=client.post("/api/chat",json={"text":text,"confirmation_id":preview})
        response.raise_for_status()
        body=response.json()
        preview=body.get("preview",{}).get("confirmation_id")
        row={k:body.get(k) for k in ("message","model","provider","provider_error","proposed","trace","usage")}
        rows.append(row)
        print(text,row["provider"],row["message"].encode("ascii","replace"),flush=True)
        report.write_text(json.dumps(rows,indent=2))
        if len(rows)<=4: assert not client.get("/api/orders").json()
        if len(rows)==3: assert body["context"]["temporary"]["quantity"]==2
        if len(rows)==4: assert preview
    assert len(client.get("/api/orders").json())==1
    if "--require-gemini" in sys.argv: assert all(r["provider"]=="gemini" for r in rows), "Mixed or fallback conversation"
