"""Check a local PostgreSQL app restart using a disposable evaluator account."""
import json
import multiprocessing
import os
import time
from contextlib import contextmanager

import httpx


def serve(port):
    import uvicorn
    os.environ.update(PORT=str(port), MCP_URL=f"http://127.0.0.1:{port}/mcp",
                      ORDER_SIMULATION_SECONDS="8", LLM_PROVIDER="none")
    uvicorn.run("app.main:app", host="127.0.0.1", port=port, log_level="warning", access_log=False)


@contextmanager
def running(port):
    worker = multiprocessing.get_context("spawn").Process(target=serve, args=(port,))
    worker.start()
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=10) as client:
            for _ in range(100):
                if not worker.is_alive():
                    raise RuntimeError("QA worker failed to start")
                try:
                    if client.get("/ready").is_success:
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(.2)
            else:
                raise RuntimeError("Readiness timeout")
            yield client
    finally:
        worker.terminate()
        worker.join(10)


def check(port=8056):
    import socket
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", port))
    if not os.environ.get("DATABASE_URL","").startswith("postgresql"):
        raise RuntimeError("Run against a disposable PostgreSQL database with PYTHONPATH=backend")
    with running(port) as c:
        origin = os.environ["CORS_ORIGINS"].split(",")[0]
        preflight={"Origin":origin,"Access-Control-Request-Method":"POST",
                   "Access-Control-Request-Headers":"authorization,content-type"}
        assert c.options("/mcp", headers=preflight).headers["access-control-allow-origin"] == origin
        preflight["Origin"]="https://invalid.example.org"
        assert "access-control-allow-origin" not in c.options("/mcp", headers=preflight).headers
        token=c.post("/api/eval/token", json={"diet":"veg","city":"Bengaluru","budget":500,"allergens":["peanut"]}).json()["token"]
        c.headers["Authorization"]="Bearer "+token
        item=c.post("/api/search",json={"limit":1}).json()["results"][0]
        c.post("/api/cart/items",json={"dish_id":item["dish_id"],"quantity":1}).raise_for_status()
        preview=c.post("/api/orders/preview").json()
        order=c.post("/api/orders",json={"confirmation_id":preview["confirmation_id"]}).json()
        path="/api/orders/"+order["order_id"]
        assert order["status"]=="PLACED"
        with c.stream("GET",path+"/events") as event:
            assert event.headers["content-type"].startswith("text/event-stream")
            assert next(event.iter_lines())=="event: order_status"
    time.sleep(9)
    with running(port) as c:
        c.headers["Authorization"]="Bearer "+token
        saved=c.get(path).json()
        stages=[r["status"] for r in saved["events"]]
        assert stages==["PLACED","ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"]
        assert c.get(path).json()["events"]==saved["events"]
        assert c.post(path+"/cancel").status_code==409
        assert c.post("/api/orders",json={"confirmation_id":preview["confirmation_id"]}).status_code==409
        assert len(c.get("/api/orders").json())==1
        print(json.dumps({"port":port,"stages":stages,"sse":True,"cors":True,"replay":"rejected"}))


if __name__=="__main__":
    check()
