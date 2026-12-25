"""Run the official client against a fresh isolated account, including adversarial calls."""
import argparse
import json
from pathlib import Path

import anyio
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from jsonschema import Draft202012Validator


async def check(base):
    async with httpx.AsyncClient(base_url=base) as http:
        assert (await http.post("/mcp",json={})).status_code==401
        async def issue(diet, budget=500):
            r = await http.post("/api/eval/token", json={"diet":diet, "allergens":["peanut"],
                                                         "city":"Bengaluru", "budget":budget})
            assert r.status_code == 200 and set(r.json()) == {"token"}
            return {"Authorization": "Bearer " + r.json()["token"]}

        for diet in ["veg","jain","eggetarian","nonveg"]:
            bearer = await issue(diet)
            async with httpx.AsyncClient(headers=bearer) as transport:
                async with streamable_http_client(base+"/mcp", http_client=transport) as (read,write,_):
                    async with ClientSession(read, write) as sdk:
                        await sdk.initialize()
                        found = await sdk.call_tool("search_restaurants", {"limit": 5})
                        assert not found.isError and found.structuredContent["results"], diet
                        for row in found.structuredContent["results"]:
                            assert row["city"]=="Bengaluru" and row["price"]<=460 and "peanut" not in row["allergens"]
                            if diet=="jain": assert row["jain_friendly"]
                            if diet in {"veg","jain"}: assert row["veg_type"]=="veg"
                            if diet=="eggetarian": assert row["veg_type"]!="nonveg"

        auth = await issue("veg",1000)
        other = await issue("veg",1000)
        assert auth != other
        assert (await http.get("/ready")).json()["checks"]["mcp"]=="configured"
        async with (httpx.AsyncClient(headers=auth) as transport,
                    streamable_http_client(base+"/mcp", http_client=transport) as (read,write,_)):
            async with ClientSession(read,write) as session:
                init=await session.initialize()
                schemas={tool.name:tool for tool in (await session.list_tools()).tools}
                tools=set(schemas)
                for tool in schemas.values():
                    assert tool.outputSchema and tool.outputSchema.get("properties"), tool.name
                    Draft202012Validator.check_schema(tool.inputSchema)
                    Draft202012Validator.check_schema(tool.outputSchema)
                    assert "user_id" not in tool.inputSchema.get("properties", {})
                seen=set()
                async def call(name, reject=False, **args):
                    result=await session.call_tool(name,args)
                    assert bool(result.isError)==reject,(name, "unexpected result")
                    seen.add(name)
                    if not reject:
                        Draft202012Validator(schemas[name].inputSchema).validate(args)
                        Draft202012Validator(schemas[name].outputSchema).validate(result.structuredContent)
                        return result.structuredContent
                rows=(await call("search_restaurants",query="dosa"))["results"]
                assert rows and all(i["is_open"] and "peanut" not in i["allergens"] for i in rows)
                dish=rows[0]["dish_id"]
                assert (await call("get_menu",restaurant_id=rows[0]["restaurant_id"]))["items"]
                root=Path(__file__).resolve().parents[1]/"twiggy_genie_v1"
                restaurants={r["id"]:r for r in json.loads((root/"restaurants.json").read_text())}
                dishes=json.loads((root/"dishes.json").read_text())
                local=[d for d in dishes if restaurants[d["restaurant_id"]]["city"]=="Bengaluru"]
                closed=next(d for d in dishes if not restaurants[d["restaurant_id"]]["is_open"])
                peanut=next(d for d in local if d["name"].startswith("Peanut Chikki") and restaurants[d["restaurant_id"]]["is_open"])
                for item,code in [(closed,"restaurant_closed"),(peanut,"unsafe_item")]:
                    args={"dish_id":item["id"],"quantity":1}
                    assert (await http.post("/api/cart/items",headers=auth,json=args)).json()["detail"]["code"]==code
                    await call("add_to_cart",True,**args)
                for quantity in [-1,0,21,True,"2",1.5]:
                    await call("add_to_cart",True,dish_id=dish,quantity=quantity)
                await call("add_to_cart", True, dish_id="D9999")
                assert not (await call("view_cart"))["items"]
                await call("add_to_cart",dish_id=dish)
                assert not (await http.get("/api/cart",headers=other)).json()["items"]
                old=await call("preview_order")
                await call("add_to_cart",dish_id=dish,set_quantity=True,quantity=2)
                await call("place_order",True,confirmation_id=old["confirmation_id"])
                fresh=await call("preview_order")
                order=await call("place_order",confirmation_id=fresh["confirmation_id"])
                await call("place_order",True,confirmation_id=fresh["confirmation_id"])
                oid=order["order_id"]
                assert (await call("track_order",order_id=oid))["total"]==fresh["total"]
                assert (await call("cancel_order",order_id=oid))["status"]=="CANCELLED"
                assert tools==seen and len(tools)==8
                print(json.dumps(dict(base=base,protocol=init.protocolVersion,diets=4,validated_outputs=len(schemas),tools=sorted(seen),rejections=["closed","peanut","quantity","stale","replay"],status="passed")))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--base-url",default="http://127.0.0.1:8001")
    anyio.run(check,parser.parse_args().base_url.rstrip("/"))
