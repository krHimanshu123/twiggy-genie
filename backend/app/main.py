import asyncio
import logging
import secrets
import uuid
from sqlalchemy.exc import SQLAlchemyError
from .services import lock_user, menu_for, cancel_order
from .models_conversations import OrderingContext
import json
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.routing import Route
from sqlalchemy import func, select, text

from .auth import PASSWORD_DISABLED, current_user, hash_password, issue_token, validate_token, verify_password
from .core.config import settings
from .db import Base, SessionLocal, engine, get_db
from .mcp.server import create_mcp_asgi, request_token
from .models import Dish, Cart, CartItem, Order, OrderEvent, Restaurant, User, UserAddress, UserProfile
from .models_conversations import ConversationMessage, ConversationSession
from .schemas import AddCartIn, AddressIn, EvalTokenIn, LoginIn, MessageIn, PlaceOrderIn, ProfileIn, QuantityIn, CatalogueSearchIn, SignupIn, TokenOut
from .seed import seed_dataset
from .services import add_item, cart_summary, context_snapshot, order_summary, place, preview, safety_snapshot, search_catalogue
from .simulator import start_order_simulation


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not settings.production:
        Base.metadata.create_all(engine)
    # A fresh checkout should work after `uvicorn` without an extra hidden setup step.
    with SessionLocal() as db:
        if not settings.production and db.scalar(select(Restaurant.id).limit(1)) is None:
            try: seed_dataset("twiggy_genie_v1")
            except FileNotFoundError: pass
    mcp_runtime = getattr(_mcp_app.state, "twiggy_mcp_server", None) if _mcp_app is not None else None
    if mcp_runtime is not None:
        # Mounted Starlette applications do not automatically receive their own
        # lifespan, so explicitly start the SDK session manager here.
        async with mcp_runtime.session_manager.run():
            yield
    else:
        yield


API_VERSION = "1.1.0"
app = FastAPI(title="Twiggy Genie Commerce API", version=API_VERSION, lifespan=lifespan)



@app.middleware("http")
async def capture_mcp_token(request: Request, call_next):
    # Let CORSMiddleware answer browser preflight requests. Actual MCP calls
    # still require a Bearer token below; OPTIONS carries no application data.
    if request.method == "OPTIONS":
        return await call_next(request)
    token = None
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        token = auth.split(" ", 1)[1].strip()
    if request.url.path.rstrip("/") == "/mcp":
        if not token:
            return JSONResponse({"error": {"code": "missing_token", "message": "A Bearer token is required for MCP."}}, status_code=401)
        try:
            with SessionLocal() as auth_db:
                if auth_db.get(User, validate_token(token)) is None:
                    raise ValueError("unknown_user")
        except Exception:
            return JSONResponse({"error": {"code": "invalid_token", "message": "The MCP Bearer token is invalid or expired."}}, status_code=401)
    marker = request_token.set(token)
    try: return await call_next(request)
    finally: request_token.reset(marker)


@app.middleware("http")
async def identify(request: Request, call_next):
    rid = uuid.uuid4().hex
    try:
        response = await call_next(request)
    except SQLAlchemyError as exc:
        logging.error("database unavailable request=%s error=%s",rid,type(exc).__name__)
        response = JSONResponse({"detail":{"code":"database_unavailable","message":"Database unavailable. Please refresh shortly."}},503)
    response.headers["X-Request-ID"] = rid
    if response.status_code >= 400:
        logging.warning("request=%s method=%s status=%s",rid,request.method,response.status_code)
    return response


app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",")], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],expose_headers=["X-Request-ID", "Mcp-Session-Id", "MCP-Protocol-Version"])


@app.get("/")
def service_root():
    """Machine-readable service discovery; the browser UI lives in the Next app."""
    return {
        "service": "twiggy-genie-api",
        "version": API_VERSION,
        "status": "ok",
        "environment": "production" if settings.production else "development",
        "docs": "/docs",
        "openapi": "/openapi.json",
        "health": "/health",
        "ready": "/ready",
        "mcp": "/mcp",
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "twiggy-genie-api", "version": API_VERSION, "checks": {"process": "ok"}}


@app.get("/ready")
def ready(db=Depends(get_db)):
    try:
        if db.scalar(select(func.count(Restaurant.id)))!=120 or db.scalar(select(func.count(Dish.id)))!=3000 or _mcp_app is None:
            return JSONResponse({"status":"not_ready","database":"catalogue or SDK unavailable"},503)
        return {"status": "ready", "service": "twiggy-genie-api", "version": API_VERSION, "database": "ok", "checks": {"database": "ok", "mcp": "configured" if _mcp_app is not None else "adapter"}}
    except SQLAlchemyError:
        return JSONResponse({"status":"not_ready","database":"unavailable"}, status_code=503)


@app.post("/api/auth/signup", response_model=TokenOut)
def signup(payload: SignupIn, db=Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email.lower().strip())): raise HTTPException(409, detail={"code": "email_exists", "message": "An account with this email already exists."})
    user = User(email=payload.email.lower().strip(), password_hash=hash_password(payload.password), profile=UserProfile(diet=payload.diet, allergens=json.dumps(payload.allergens), city=payload.city, budget=payload.budget, cuisine_preferences=json.dumps(payload.cuisine_preferences)))
    db.add(user); db.flush()
    db.add(OrderingContext(user_id=user.id,name=payload.name))
    db.commit(); db.refresh(user)
    return {"token": issue_token(user.id)}


@app.post("/api/auth/login", response_model=TokenOut)
def login(payload: LoginIn, db=Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower().strip()))
    if not user or not verify_password(payload.password, user.password_hash): raise HTTPException(401, detail={"code": "invalid_credentials", "message": "Email or password is incorrect."})
    return {"token": issue_token(user.id)}


@app.post("/api/eval/token", response_model=dict[str,str])
def eval_token(payload: EvalTokenIn, db=Depends(get_db)):
    # Isolated evaluator accounts are intentionally non-privileged and have no login prerequisite.
    email = f"eval-{secrets.token_urlsafe(12)}@twiggy.local"
    user = User(email=email, password_hash=PASSWORD_DISABLED, profile=UserProfile(diet=payload.diet, allergens=json.dumps(payload.allergens), city=payload.city, budget=payload.budget, cuisine_preferences="[]"))
    db.add(user); db.flush()
    db.add(OrderingContext(user_id=user.id,name=payload.name))
    db.commit(); db.refresh(user)
    return {"token": issue_token(user.id)}


@app.get("/api/profile")
def get_profile(user=Depends(current_user),db=Depends(get_db)):
    record = db.get(OrderingContext,user.id)
    p = user.profile; return {"name":record.name if record else "","email": user.email, "diet": p.diet, "allergens": json.loads(p.allergens), "city": p.city, "budget": p.budget, "cuisine_preferences": json.loads(p.cuisine_preferences)}


@app.put("/api/profile")
def update_profile(payload: ProfileIn, user=Depends(current_user), db=Depends(get_db)):
    lock_user(db,user)
    record = db.get(OrderingContext,user.id) or OrderingContext(user_id=user.id)
    record.name = payload.name
    record.state = "{}"
    db.add(record)
    cart = db.scalar(select(Cart).where(Cart.user_id==user.id))
    if cart: cart.version += 1
    p = user.profile; p.diet = payload.diet; p.allergens = json.dumps(payload.allergens); p.city = payload.city; p.budget = payload.budget; p.cuisine_preferences = json.dumps(payload.cuisine_preferences); db.commit(); return get_profile(user,db)


@app.get("/api/context")
def get_context(user=Depends(current_user), db=Depends(get_db)): return context_snapshot(db, user)


@app.get("/api/safety")
def get_safety(user=Depends(current_user), db=Depends(get_db)): return safety_snapshot(db, user)


@app.get("/api/addresses")
def list_addresses(user=Depends(current_user), db=Depends(get_db)):
    return [{"id": x.id, "label": x.label, "line1": x.line1, "city": x.city, "postal_code": x.postal_code, "lat": float(x.lat) if x.lat is not None else None, "lng": float(x.lng) if x.lng is not None else None, "is_default": x.is_default} for x in db.scalars(select(UserAddress).where(UserAddress.user_id == user.id).order_by(UserAddress.id)).all()]


@app.post("/api/addresses")
def add_address(payload: AddressIn, user=Depends(current_user), db=Depends(get_db)):
    lock_user(db, user)
    if payload.is_default:
        db.query(Cart).filter(Cart.user_id == user.id).update({Cart.version: Cart.version + 1})
        for address in db.scalars(select(UserAddress).where(UserAddress.user_id == user.id)).all(): address.is_default = False
    address = UserAddress(user_id=user.id, **payload.model_dump()); db.add(address); db.commit(); db.refresh(address)
    return {"id": address.id, **payload.model_dump()}


@app.delete("/api/addresses/{address_id}")
def delete_address(address_id: int, user=Depends(current_user), db=Depends(get_db)):
    lock_user(db, user)
    address = db.scalar(select(UserAddress).where(UserAddress.id == address_id, UserAddress.user_id == user.id))
    if not address: raise HTTPException(404, detail={"code": "address_not_found", "message": "Address not found for this user."})
    if address.is_default:
        db.query(Cart).filter(Cart.user_id == user.id).update({Cart.version: Cart.version + 1})
    db.delete(address); db.commit(); return {"deleted": True, "address_id": address_id}


@app.post("/api/search")
def search_api(payload: CatalogueSearchIn, user=Depends(current_user), db=Depends(get_db)):
    return search_catalogue(db, user, **payload.model_dump())


@app.get("/api/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, user=Depends(current_user), db=Depends(get_db)):
    return menu_for(db,user,restaurant_id)


@app.get("/api/restaurants")
def restaurants(user=Depends(current_user),db=Depends(get_db)):
    rows = db.scalars(select(Restaurant).where(func.lower(Restaurant.city)==user.profile.city.lower()).order_by(Restaurant.rating.desc()))
    return [{"restaurant_id":r.id,"restaurant_name":r.name,"cuisine":r.cuisine,"city":r.city,"is_open":r.is_open,"restaurant_rating":float(r.rating)} for r in rows]


@app.get("/api/cart")
def view_cart(user=Depends(current_user), db=Depends(get_db)): return cart_summary(db, user)


@app.post("/api/cart/items")
def add_cart(payload: AddCartIn, user=Depends(current_user), db=Depends(get_db)): return add_item(db, user, payload.dish_id, payload.quantity)


@app.patch("/api/cart/items/{dish_id}")
def update_cart(dish_id: str, payload: QuantityIn, user=Depends(current_user), db=Depends(get_db)):
    return add_item(db,user,dish_id,payload.quantity,set_quantity=True)


@app.delete("/api/cart/items/{dish_id}")
def remove_cart(dish_id: str, user=Depends(current_user), db=Depends(get_db)):
    lock_user(db,user)
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id)); item = db.scalar(select(CartItem).where(CartItem.cart_id == cart.id, CartItem.dish_id == dish_id)) if cart else None
    if not item: raise HTTPException(404, detail={"code": "cart_item_not_found", "message": "Cart item not found."})
    db.delete(item); cart.version += 1; db.commit(); return cart_summary(db, user)


@app.delete("/api/cart")
def clear_cart(user=Depends(current_user), db=Depends(get_db)):
    lock_user(db,user)
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id));
    if cart: cart.items.clear(); cart.version += 1; db.commit()
    return cart_summary(db, user)


@app.post("/api/orders/preview")
def preview_api(user=Depends(current_user), db=Depends(get_db)): return preview(db, user)


@app.post("/api/orders")
def place_api(payload: PlaceOrderIn, user=Depends(current_user), db=Depends(get_db)):
    result = place(db, user, payload.confirmation_id, payload.high_value_confirmed); start_order_simulation(result["order_id"]); return result


@app.get("/api/orders")
def orders(user=Depends(current_user), db=Depends(get_db)):
    from .simulator import advance_order_if_due
    owned = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc())).all()
    for order in owned: advance_order_if_due(db, order)
    return [order_summary(db, user, x.id) for x in owned]


@app.get("/api/orders/{order_id}")
def track(order_id: str, user=Depends(current_user), db=Depends(get_db)):
    from .simulator import advance_order_if_due
    owned = db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    if not owned: raise HTTPException(404, detail={"code": "order_not_found", "message": "Order not found."})
    advance_order_if_due(db, owned)
    return order_summary(db, user, order_id)


@app.post("/api/orders/{order_id}/cancel")
def cancel(order_id: str, user=Depends(current_user), db=Depends(get_db)):
    return cancel_order(db,user,order_id)


@app.get("/api/orders/{order_id}/events")
async def order_events(order_id: str, user=Depends(current_user), db=Depends(get_db)):
    if not db.scalar(select(Order.id).where(Order.user_id==user.id,Order.id==order_id)):
        raise HTTPException(404,detail={"code":"order_not_found","message":"Order not found."})
    db.commit()
    async def stream():
        last = None
        for _ in range(60):
            with SessionLocal() as session:
                owned = session.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
                if not owned: raise HTTPException(404, detail={"code": "order_not_found", "message": "Order not found."})
                from .simulator import advance_order_if_due
                advance_order_if_due(session, owned)
                current = order_summary(session, user, order_id)
            if current["status"] != last:
                yield f"event: order_status\ndata: {json.dumps(current)}\n\n"; last = current["status"]
            if current["status"] in {"DELIVERED", "CANCELLED"}: break
            await asyncio.sleep(1)
    # Prevent proxy compression from batching small order events until EOF.
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "private, no-store, no-transform", "X-Accel-Buffering": "no"})


@app.post("/api/chat")
def chat(payload: MessageIn, user=Depends(current_user), db=Depends(get_db)):
    return chat_turn(payload,user,db,request_token.get())


def chat_turn(payload,user,db,token,emit=lambda event: None):
    from .agent.service import respond
    session = db.scalar(select(ConversationSession).where(ConversationSession.user_id == user.id).order_by(ConversationSession.id.desc()))
    if session is None:
        session = ConversationSession(user_id=user.id); db.add(session); db.commit()
    history = [{"role": x.role, "content": x.content} for x in db.scalars(select(ConversationMessage).where(ConversationMessage.session_id == session.id).order_by(ConversationMessage.id.desc()).limit(12)).all()][::-1]
    db.add(ConversationMessage(session_id=session.id, role="user", content=payload.text))
    db.commit()
    result = respond(db, user, payload.text, history, token, payload.confirmation_id,emit)
    db.expire_all()
    db.add(ConversationMessage(session_id=session.id, role="assistant", content=result.get("message", "")))
    db.commit()
    return {**result, "session_id": session.id, "context": context_snapshot(db, user), "safety": safety_snapshot(db, user)}


@app.post("/api/chat/stream")
async def stream_chat(payload: MessageIn,user=Depends(current_user),db=Depends(get_db)):
    # Release the auth connection before the blocking provider / MCP roundtrip.
    uid, token = user.id, request_token.get()
    db.commit()
    events = asyncio.Queue()
    loop = asyncio.get_running_loop()
    def emit(event):
        loop.call_soon_threadsafe(events.put_nowait,event)
    def run():
        with SessionLocal() as session:
            try:
                result = chat_turn(payload,session.get(User,uid),session,token,emit)
                # Stream validated reply text only after the commerce action finishes.
                for line in result["message"].splitlines(keepends=True):
                    emit({"text":line})
                emit({"reply":result})
            except Exception as exc:
                logging.error("chat error type=%s",type(exc).__name__)
                emit({"error":"Conversation interrupted. Refresh your cart and orders before retrying."})
    async def stream():
        task = asyncio.create_task(asyncio.to_thread(run))
        yield '{"status":"processing"}\n'
        while True:
            event = await events.get()
            yield json.dumps(event)+"\n"
            if "reply" in event or "error" in event: break
        await task
    return StreamingResponse(stream(),media_type="application/x-ndjson",headers={"Cache-Control":"private, no-store, no-transform","X-Accel-Buffering":"no"})


@app.post("/api/trust")
def trust(user=Depends(current_user),db=Depends(get_db)):
    from .trust import demonstrate
    db.commit()
    return demonstrate()


# Prefer the official SDK's Streamable HTTP app whenever the dependency is installed.
_mcp_app = create_mcp_asgi()
if _mcp_app is None:
    if settings.production:
        raise RuntimeError("The official MCP SDK is required in production")
    # Development fallback for environments that have not installed requirements.txt yet.
    # Production/deployment uses the official SDK app above.
    from .mcp.server import tool_add_to_cart, tool_get_menu, tool_place_order, tool_search_restaurants, tool_track_order, tool_view_cart, tool_preview_order, tool_cancel_order
    _tools = {
        "search_restaurants": ("Search restaurants and dishes with profile safety applied.", tool_search_restaurants),
        "get_menu": ("Get a restaurant menu.", tool_get_menu),
        "add_to_cart": ("Add one safe dish to the cart.", tool_add_to_cart),
        "view_cart": ("View the cart and final price.", tool_view_cart),
        "preview_order": ("Create a time-limited order confirmation.", tool_preview_order),
        "place_order": ("Place an order with a valid confirmation.", tool_place_order),
        "track_order": ("Track an owned order.", tool_track_order),
        "cancel_order": ("Cancel an owned cancellable order.", tool_cancel_order),
    }

    @app.post("/mcp")
    async def mcp_fallback(request: Request):
        auth = request.headers.get("authorization", "")
        if not auth.lower().startswith("bearer "):
            return JSONResponse({"jsonrpc": "2.0", "error": {"code": -32001, "message": "Bearer authentication is required."}}, status_code=401)
        body = await request.json()
        method = body.get("method")
        rid = body.get("id")
        if method == "initialize":
            return {"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2025-03-26", "capabilities": {"tools": {"listChanged": False}}, "serverInfo": {"name": "twiggy-genie", "version": "1.0.0"}}}
        if method == "notifications/initialized":
            return JSONResponse(status_code=202, content=None)
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": rid, "result": {"tools": [{"name": name, "description": desc, "inputSchema": {"type": "object"}} for name, (desc, _) in _tools.items()]}}
        if method == "tools/call":
            params = body.get("params", {}); name = params.get("name"); args = params.get("arguments", {})
            if name not in _tools: return JSONResponse({"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": "Unknown tool."}}, status_code=400)
            marker = request_token.set(auth.split(" ", 1)[1].strip())
            try:
                result = _tools[name][1](**args)
                return {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(result)}], "structuredContent": result, "isError": False}}
            except Exception as exc:
                return {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": str(exc)}], "isError": True}}
            finally: request_token.reset(marker)
        return JSONResponse({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found."}}, status_code=400)
else:
    # Hand the original ASGI request to the SDK, preserving streaming, disconnects,
    # host validation and request size limits. No slash redirect or body buffering.
    app.router.routes.append(Route("/mcp", endpoint=_mcp_app, methods=["POST", "GET", "DELETE"]))
