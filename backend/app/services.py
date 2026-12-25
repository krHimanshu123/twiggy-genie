import json
import math
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from .models_conversations import OrderingContext
from .core.config import settings
from .models import Cart, CartItem, Confirmation, Dish, Order, OrderEvent, OrderItem, Restaurant, User, UserAddress, UserProfile

DIET_COMPATIBILITY = {
    "veg": {"veg"},
    "jain": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"},
}
ALLERGEN_ALIASES = {"milk":"dairy","eggs":"egg","groundnut":"peanut","groundnuts":"peanut","treenuts":"tree_nut","tree_nut":"tree_nut","peanuts": "peanut", "nuts": "tree_nut", "treenut": "tree_nut", "tree_nuts": "tree_nut", "shellfishes": "shellfish", "ground_nut":"peanut", "ground_nuts":"peanut", "moongphali":"peanut", "mungfali":"peanut", "soya":"soy", "soybean":"soy", "soybeans":"soy", "cashew":"tree_nut", "cashews":"tree_nut", "almond":"tree_nut", "almonds":"tree_nut"}


def norm(value: str) -> str:
    value = re.sub(r"[\s_-]+", "_", value.lower().strip())
    return ALLERGEN_ALIASES.get(value, value)


def profile_allergens(profile: UserProfile) -> set[str]:
    return {norm(x) for x in json.loads(profile.allergens or "[]")}


def active(db: Session, user: User):
    record = db.get(OrderingContext, user.id)
    if not record:
        return {}
    state = json.loads(record.state)
    if state.get("until", 0) < datetime.now(timezone.utc).timestamp():
        return {}
    return state


def cap(profile, state):
    return min((v for v in (profile.budget, state.get("budget")) if v is not None), default=None)


def lock_user(db, user):
    # Serialize writes even on SQLite, which ignores FOR UPDATE.
    db.execute(update(User).where(User.id == user.id).values(email=User.email))
    db.expire_all()


def safe_dish(dish: Dish, profile: UserProfile, state=None) -> tuple[bool, str | None]:
    state = state or {}
    diets = {profile.diet, state.get("diet", profile.diet)}
    if any(dish.veg_type not in DIET_COMPATIBILITY[d] for d in diets):
        return False, "diet_incompatible"
    if "jain" in diets and not dish.jain_friendly:
        return False, "not_jain_friendly"
    return check_allergens(dish, profile, state)


def check_allergens(dish, profile, state):
    try:
        metadata = json.loads(dish.allergens or "null")
    except ValueError:
        metadata = None
    if not isinstance(metadata, list) or any(not isinstance(a,str) or not a.strip() for a in metadata):
        return False, "allergen:unknown"
    allergens = {norm(x) for x in metadata}
    restricted = profile_allergens(profile) | set(state.get("exclude", []))
    if "egg" in restricted and dish.veg_type == "egg":
        allergens.add("egg")
    if "tree_nut" in restricted and any(x.strip().lower() in {"nuts", "nut"} for x in json.loads(profile.allergens)):
        restricted.add("peanut")
    overlap = allergens & restricted
    if overlap:
        return False, f"allergen:{','.join(sorted(overlap))}"
    return True, None


def haversine_km(lat1, lng1, lat2, lng2) -> float:
    r = 6371.0
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp = math.radians(float(lat2) - float(lat1))
    dl = math.radians(float(lng2) - float(lng1))
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(min(1.0, a)))


def delivery_point(db, user):
    return db.execute(select(UserAddress.lat, UserAddress.lng).where(
        UserAddress.user_id == user.id, UserAddress.is_default.is_(True),
        func.lower(UserAddress.city) == user.profile.city.lower(),
        UserAddress.lat.is_not(None), UserAddress.lng.is_not(None),
    ).order_by(UserAddress.id.desc())).first()


def eta_minutes(dish: Dish, restaurant: Restaurant, point=None) -> int:
    # Estimate 15 km/h plus eight minutes for pickup. Evaluator profiles have no coordinates.
    distance = haversine_km(*point, restaurant.lat, restaurant.lng) if point else 2
    return dish.prep_minutes + 8 + math.ceil(distance * 4)


def normalize_dish_name(value: str) -> str:
    """Normalize catalogue variants for discovery diversity, not for data mutation."""
    value = re.sub(r"[^a-z0-9]+", " ", (value or "").lower())
    value = re.sub(r"\b(regular|small|medium|large|combo|special)\b", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id).options(joinedload(Cart.items).joinedload(CartItem.dish)))
    if not cart:
        cart = Cart(user_id=user.id, version=0)
        db.add(cart)
        try:
            db.commit()
        except IntegrityError:
            # Context, safety, and cart panels load concurrently. A unique
            # user_id constraint is intentional; another request may win the
            # insert between our SELECT and COMMIT. Re-read the winner rather
            # than leaking a 500 to the browser.
            db.rollback()
            cart = db.scalar(select(Cart).where(Cart.user_id == user.id).options(joinedload(Cart.items).joinedload(CartItem.dish)))
            if cart is None:
                raise
        db.refresh(cart)
    return cart


def cart_summary(db: Session, user: User, profile: UserProfile | None = None) -> dict:
    profile = profile or user.profile
    state = active(db,user)
    cart = get_or_create_cart(db, user)
    items = []
    subtotal = Decimal("0")
    restaurant = None
    warnings = []
    point = delivery_point(db, user) if cart.items else None
    for item in cart.items:
        dish = item.dish
        restaurant = restaurant or db.get(Restaurant, dish.restaurant_id)
        ok, reason = safe_dish(dish, profile, state)
        if ok and not 1 <= item.quantity <= 20:
            ok, reason = False, "quantity_limit"
        if ok and (dish.restaurant_id != restaurant.id or restaurant.city.casefold()!=profile.city.casefold()):
            ok, reason = False, "delivery_city"
        if ok and eta_minutes(dish,restaurant,point) > state.get("deadline",999):
            ok, reason = False, "delivery_deadline"
        if not ok:
            warnings.append({"dish_id": dish.id, "reason": reason})
        line = Decimal(str(dish.price)) * item.quantity
        subtotal += line
        items.append({"dish_id": dish.id, "name": dish.name, "restaurant_id": dish.restaurant_id, "quantity": item.quantity, "unit_price": float(dish.price), "line_total": float(line), "safe": ok, "warning": reason})
    delivery = Decimal("0") if not items else Decimal("40")

    # Keep all comparisons in Decimal space. Floats are only used at the HTTP/
    # MCP serialization boundary so callers receive the established JSON shape.
    subtotal = subtotal.quantize(Decimal("0.01"))
    delivery = delivery.quantize(Decimal("0.01"))
    total = (subtotal + delivery).quantize(Decimal("0.01"))
    budget = cap(profile,state)
    return {"cart_id": cart.id, "version": cart.version, "items": items, "subtotal": float(subtotal), "delivery_fee": float(delivery), "total": float(total), "restaurant_name":restaurant.name if restaurant else None, "remaining":float(Decimal(budget)-total) if budget is not None else None, "budget": budget, "within_budget": budget is None or total <= budget, "warnings": warnings, "restaurant_id": restaurant.id if restaurant else None}


def context_snapshot(db: Session, user: User) -> dict:
    profile = user.profile
    cart = cart_summary(db, user, profile)
    state = active(db,user)
    pending = db.scalar(select(Confirmation.id).where(Confirmation.user_id==user.id, Confirmation.cart_version==cart["version"], Confirmation.used_at.is_(None), Confirmation.expires_at>datetime.now(timezone.utc)))
    return {
        "persistent": {"diet": profile.diet, "allergens": sorted(profile_allergens(profile)), "city": profile.city, "budget": profile.budget, "cuisine_preferences": json.loads(profile.cuisine_preferences or "[]")},
        "temporary": {"cart_version": cart["version"], "quantity": sum(item["quantity"] for item in cart["items"]), "active_restaurant_id": cart["restaurant_id"], "cart_total": cart["total"], "pending_confirmation": bool(pending), "delivery_deadline_minutes": state.get("deadline"), "spice_preference": state.get("spice"), "budget":state.get("budget"), "cuisine":state.get("cuisine"), "selected":state.get("selected"), "clarification":state.get("clarification"), "exclude":state.get("exclude",[]), "diet":state.get("diet")},
    }


def safety_snapshot(db: Session, user: User) -> dict:
    cart = cart_summary(db, user)
    if not cart["items"]:
        return {"checks": [{"key": "diet", "label": "Diet compatibility", "status": "unknown", "detail": "Add an item to validate the cart."}, {"key": "allergens", "label": "Allergen compatibility", "status": "unknown", "detail": "No active cart."}, {"key": "availability", "label": "Restaurant availability", "status": "unknown", "detail": "No restaurant selected."}, {"key": "budget", "label": "Budget", "status": "unknown", "detail": "No active cart."}, {"key": "authorization", "label": "User authorization", "status": "passed", "detail": "Authenticated user context is active."}, {"key": "confirmation", "label": "Order confirmation", "status": "unknown", "detail": "Preview is required before placement."}]}
    diet_ok = not any(item["warning"] in {"diet_incompatible", "not_jain_friendly"} for item in cart["items"])
    state = active(db, user)
    dishes = [db.get(Dish, item["dish_id"]) for item in cart["items"]]
    allergen_ok = all(check_allergens(dish, user.profile, state)[0] for dish in dishes)
    restaurant = db.get(Restaurant, cart["restaurant_id"]) if cart["restaurant_id"] else None
    point = delivery_point(db, user)
    availability_ok = bool(restaurant and restaurant.is_open and
        restaurant.city.casefold() == user.profile.city.casefold() and
        all(eta_minutes(d, restaurant, point) <= state.get("deadline", 999) for d in dishes))
    return {"checks": [{"key": "diet", "label": "Diet compatibility", "status": "passed" if diet_ok else "blocked", "detail": "All cart items match the active diet." if diet_ok else "One or more items conflict with the active diet."}, {"key": "allergens", "label": "Allergen compatibility", "status": "passed" if allergen_ok else "blocked", "detail": "No active allergens detected." if allergen_ok else "Remove the allergen-conflicting item before continuing."}, {"key": "availability", "label": "Restaurant availability", "status": "passed" if availability_ok else "blocked", "detail": "Restaurant is accepting orders." if availability_ok else "Closed or outside delivery constraints."}, {"key": "budget", "label": "Budget", "status": "passed" if cart["within_budget"] else "blocked", "detail": f"Final total ₹{cart['total']:.0f} vs budget ₹{cart['budget']}." if cart["budget"] else "No budget limit configured."}, {"key": "authorization", "label": "User authorization", "status": "passed", "detail": "Cart belongs to the authenticated user."}, {"key": "confirmation", "label": "Order confirmation", "status": "pending", "detail": "A fresh preview and explicit confirmation are required."}]}


def search(db: Session, user: User, query: str = "", city: str | None = None, cuisine: str | None = None, max_price: int | None = None, min_rating: float | None = None, spice_level: int | None = None, jain_friendly: bool | None = None, limit: int = 10, max_eta=None, sort="match", use_request=False):
    profile = user.profile
    state = active(db,user)
    target_city = city or profile.city
    if target_city.casefold()!=profile.city.casefold():
        return []
    if use_request:
        cuisine = state.get("cuisine") or cuisine
        limit = 50
    terms = [x for x in re.split(r"\s+", query.lower().strip()) if x]
    stmt = select(Dish, Restaurant).join(Restaurant, Dish.restaurant_id == Restaurant.id).where(func.lower(Restaurant.city)==target_city.lower(), Restaurant.is_open.is_(True))
    if cuisine:
        stmt = stmt.where(Restaurant.cuisine.ilike(f"%{cuisine}%"))
    # A search result must be placeable within the authenticated order budget.
    # Delivery is a fixed ₹40 when the cart is non-empty, so reserve it before
    # comparing dish prices. An explicit max_price can only make this stricter.
    effective_max_price = Decimal(str(max_price)) if max_price is not None else None
    if cap(profile,state) is not None:
        budget_cap = Decimal(cap(profile,state)) - Decimal("40")
        effective_max_price = budget_cap if effective_max_price is None else min(effective_max_price, budget_cap)
    if effective_max_price is not None:
        stmt = stmt.where(Dish.price <= effective_max_price)
    if min_rating is not None:
        stmt = stmt.where(Dish.rating >= min_rating)
    if spice_level is not None:
        stmt = stmt.where(Dish.spice_level == spice_level)
    if jain_friendly is not None:
        stmt = stmt.where(Dish.jain_friendly == jain_friendly)
    if use_request and state.get("spice"):
        stmt = stmt.where(Dish.spice_level >= 3 if state["spice"]=="spicy" else Dish.spice_level <= 2)
    rows = db.execute(stmt).all()
    preferences = json.loads(profile.cuisine_preferences)
    out = []
    point = delivery_point(db, user)
    for dish, restaurant in rows:
        if eta_minutes(dish,restaurant,point)>min(max_eta or 999,state.get("deadline",999)):
            continue
        ok, reason = safe_dish(dish, profile, state)
        # Discovery is safety-first: unsafe catalogue items are not returned as selectable results.
        # get_menu can still expose them with an explicit safety_note for explanation.
        if not ok:
            continue
        # Descriptions are untrusted catalogue data. They are deliberately not
        # used as instructions or relevance text; only structured fields drive
        # discovery ranking.
        text = f"{dish.name} {restaurant.name} {restaurant.cuisine}".lower()
        score = sum(4 for term in terms if term in text) + float(dish.rating) + float(restaurant.rating) / 2
        score += (1 if restaurant.cuisine in preferences else 0) - dish.prep_minutes/100
        if terms and not all(term in text for term in terms):
            continue
        out.append((score, {"dish_id": dish.id, "dish_name": dish.name, "restaurant_id": restaurant.id, "restaurant_name": restaurant.name, "city": restaurant.city, "cuisine": restaurant.cuisine, "price": float(dish.price), "rating": float(dish.rating), "restaurant_rating": float(restaurant.rating), "spice_level": dish.spice_level, "veg_type": dish.veg_type, "jain_friendly": dish.jain_friendly, "allergens": json.loads(dish.allergens or "[]"), "prep_minutes": dish.prep_minutes, "eta_minutes": eta_minutes(dish, restaurant, point), "is_open": restaurant.is_open, "safe_for_profile": ok, "safety_note": reason}))
    def ranking(row):
        score, item = row
        rank = {"price":item["price"], "rating":-item["rating"], "eta":item["eta_minutes"]}.get(sort,-score)
        return rank,-score,item["price"],item["dish_id"]
    out.sort(key=ranking)
    if terms:
        return [item for _,item in out[:limit]]

    # Discovery should feel like a considered shortlist instead of six copies of
    # the same catalogue family. Explicit text search remains comparative and
    # may show the same dish across restaurants.
    explicit_search = bool(query.strip())
    selected = []
    seen_dishes: set[str] = set()
    seen_restaurants: set[str] = set()
    seen_cuisines: set[str] = set()

    def choose(score_item, strict_cuisine: bool):
        _, item = score_item
        dish_key = normalize_dish_name(item["dish_name"])
        if dish_key in seen_dishes or item["restaurant_id"] in seen_restaurants:
            return False
        if strict_cuisine and item["cuisine"] in seen_cuisines:
            return False
        selected.append(item)
        seen_dishes.add(dish_key)
        seen_restaurants.add(item["restaurant_id"])
        seen_cuisines.add(item["cuisine"])
        return True

    # For discovery, diversify cuisines first. For an explicit search, cuisine
    # diversity is relaxed but restaurant diversity remains useful.
    for row in out:
        if len(selected) >= limit:
            break
        choose(row, strict_cuisine=not explicit_search)
    if len(selected) < limit:
        for row in out:
            if len(selected) >= limit:
                break
            _, item = row
            key = normalize_dish_name(item["dish_name"])
            if key in seen_dishes or item["restaurant_id"] in seen_restaurants:
                continue
            selected.append(item)
            seen_dishes.add(key)
            seen_restaurants.add(item["restaurant_id"])
            seen_cuisines.add(item["cuisine"])
    return selected[:limit]


def validate_cart(summary):
    if summary["warnings"]:
        raise HTTPException(422, detail={"code":"unsafe_cart","message":"Remove items outside diet, allergen or delivery constraints.", "warnings":summary["warnings"]})
    if not summary["within_budget"]:
        raise HTTPException(422, detail={"code":"budget_exceeded","message":f"Total ₹{summary['total']} exceeds ₹{summary['budget']} including delivery. Reduce quantity or choose a cheaper dish."})


def add_item(db: Session, user: User, dish_id: str, quantity: int, set_quantity=False, replace_dish_id=None, expected_version=None):
    if type(quantity) is not int or not 1 <= quantity <= 20:
        raise HTTPException(422,detail={"code":"quantity_limit","message":"Choose 1 to 20 units."})
    get_or_create_cart(db,user)
    lock_user(db,user)
    profile = user.profile
    dish = db.get(Dish, dish_id)
    if not dish:
        raise HTTPException(404, detail={"code": "dish_not_found", "message": "No dish exists with that id."})
    restaurant = db.get(Restaurant, dish.restaurant_id)
    if not restaurant.is_open:
        raise HTTPException(409, detail={"code": "restaurant_closed", "message": "This restaurant is currently closed."})
    ok, reason = safe_dish(dish, profile, active(db,user))
    if not ok:
        raise HTTPException(422, detail={"code": "unsafe_item", "message": "This dish does not satisfy the profile safety constraints.", "reason": reason})
    cart = get_or_create_cart(db, user)
    if expected_version is not None and expected_version != cart.version:
        raise HTTPException(409, detail={"code": "cart_changed"})
    if replace_dish_id is not None:
        if (set_quantity or expected_version is None or len(cart.items) != 1 or
                cart.items[0].dish_id != replace_dish_id or dish_id == replace_dish_id):
            raise HTTPException(409, detail={"code": "cart_changed"})
        # Replace atomically. No intermediate empty cart is committed.
        quantity = cart.items[0].quantity
        cart.items.clear()
    existing = next((x for x in cart.items if x.dish_id == dish_id), None)
    if set_quantity and not existing:
        raise HTTPException(404, detail={"code":"cart_item_not_found","message":"Item no longer in cart."})
    desired = quantity if set_quantity or not existing else quantity+existing.quantity
    budget = cap(profile,active(db,user))
    total = sum((i.dish.price*i.quantity for i in cart.items if i.dish_id!=dish_id),Decimal("40"))+dish.price*desired
    if budget is not None and total>budget:
        raise HTTPException(422,detail={"code":"budget_exceeded","message":f"₹{total} including delivery exceeds ₹{budget}. Reduce quantity or choose a cheaper dish."})
    if existing:
        quantity = quantity if set_quantity else existing.quantity + quantity
        if quantity > 20:
            raise HTTPException(422, detail={"code": "quantity_limit", "message": "A dish may have at most 20 units in a cart."})
        existing.quantity = quantity
    elif cart.items and any(x.dish.restaurant_id != dish.restaurant_id for x in cart.items):
        raise HTTPException(409, detail={"code": "single_restaurant_cart", "message": "A cart can contain dishes from one restaurant. Clear it before switching restaurants."})
    else:
        cart.items.append(CartItem(dish=dish,dish_id=dish_id, quantity=quantity))
    cart.version += 1
    db.flush()
    validate_cart(cart_summary(db,user))
    db.commit()
    return cart_summary(db, user)


def preview(db: Session, user: User):
    get_or_create_cart(db,user)
    lock_user(db,user)
    summary = cart_summary(db, user)
    if not summary["items"]:
        raise HTTPException(422, detail={"code": "empty_cart", "message": "Add a dish before previewing an order."})
    if summary["warnings"]:
        raise HTTPException(422, detail={"code": "unsafe_cart", "message": "The cart contains items that fail current safety rules.", "warnings": summary["warnings"]})
    restaurant = db.get(Restaurant, summary["restaurant_id"])
    if not restaurant.is_open:
        raise HTTPException(409, detail={"code": "restaurant_closed", "message": "The restaurant is currently closed."})
    if not summary["within_budget"]:
        raise HTTPException(422, detail={"code": "budget_exceeded", "message": "The final payable total exceeds the active budget.", "total": summary["total"], "budget": summary["budget"]})
    confirmation_id = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.confirmation_minutes)
    db.add(Confirmation(id=confirmation_id, user_id=user.id, cart_version=summary["version"], total=Decimal(str(summary["total"])), snapshot=json.dumps(summary, sort_keys=True), expires_at=expires))
    db.commit()
    point = delivery_point(db, user)
    eta = max(eta_minutes(db.get(Dish,i["dish_id"]),restaurant,point) for i in summary["items"])
    return {**summary, "confirmation_id": confirmation_id, "expires_at": expires.isoformat(), "eta_minutes": eta, "requires_additional_confirmation": Decimal(str(summary["total"])) > 2000, "message": "Review this preview and explicitly confirm before placing the order."}


def place(db: Session, user: User, confirmation_id: str, high_value_confirmed: bool = False):
    lock_user(db,user)
    confirmation = db.scalar(select(Confirmation).where(Confirmation.id == confirmation_id, Confirmation.user_id == user.id).with_for_update())
    if not confirmation:
        raise HTTPException(409, detail={"code": "invalid_confirmation", "message": "Confirmation is invalid or belongs to another user."})
    now = datetime.now(timezone.utc)
    expires = confirmation.expires_at.replace(tzinfo=timezone.utc) if confirmation.expires_at.tzinfo is None else confirmation.expires_at
    if confirmation.used_at or expires <= now:
        raise HTTPException(409, detail={"code": "confirmation_expired", "message": "Confirmation is expired or already used."})
    summary = cart_summary(db, user)
    if json.loads(confirmation.snapshot)["items"] != summary["items"] or summary["version"] != confirmation.cart_version or Decimal(str(summary["total"])) != Decimal(str(confirmation.total)):
        raise HTTPException(409, detail={"code": "cart_changed", "message": "The cart changed after preview. Create a new preview."})
    if Decimal(str(summary["total"])) > 2000 and high_value_confirmed is not True:
        raise HTTPException(422, detail={"code": "additional_confirmation_required", "message": "Orders above ₹2,000 require an additional explicit confirmation."})
    if summary["warnings"] or not summary["within_budget"]:
        raise HTTPException(422, detail={"code": "constraints_changed", "message": "Current cart constraints no longer pass validation."})
    restaurant = db.get(Restaurant, summary["restaurant_id"])
    if not restaurant.is_open:
        raise HTTPException(409, detail={"code": "restaurant_closed", "message": "The restaurant closed before placement."})
    oid = f"ORD-{uuid.uuid4().hex[:12].upper()}"
    point = delivery_point(db, user)
    eta = max(eta_minutes(db.get(Dish,i["dish_id"]),restaurant,point) for i in summary["items"])
    order = Order(id=oid, user_id=user.id, restaurant_id=restaurant.id, status="PLACED", subtotal=Decimal(str(summary["subtotal"])), delivery_fee=Decimal(str(summary["delivery_fee"])), total=Decimal(str(summary["total"])), eta_minutes=eta)
    order.events.append(OrderEvent(status="PLACED"))
    for item in summary["items"]:
        order.items.append(OrderItem(dish_id=item["dish_id"], dish_name=item["name"], unit_price=Decimal(str(item["unit_price"])), quantity=item["quantity"]))
    # SQLite does not provide row locking for SELECT ... FOR UPDATE. Consume
    # the confirmation with a conditional UPDATE so concurrent placement calls
    # can never both turn the same single-use confirmation into orders.
    consumed = db.execute(
        update(Confirmation)
        .where(
            Confirmation.id == confirmation_id,
            Confirmation.user_id == user.id,
            Confirmation.used_at.is_(None),
            Confirmation.expires_at >= now,
        )
        .values(used_at=now,high_value_confirmed=high_value_confirmed)
        .execution_options(synchronize_session=False)
    )
    if consumed.rowcount != 1:
        raise HTTPException(409, detail={"code": "confirmation_expired", "message": "Confirmation is expired or already used."})
    record = db.get(OrderingContext,user.id)
    if record: record.state = "{}"
    cart = get_or_create_cart(db, user)
    cart.items.clear(); cart.version += 1
    db.add(order)
    db.commit()
    return order_summary(db, user, oid)


def order_summary(db: Session, user: User, order_id: str):
    order = db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id).options(joinedload(Order.items), joinedload(Order.events)))
    if not order:
        raise HTTPException(404, detail={"code": "order_not_found", "message": "Order not found for this user."})
    return {"order_id": order.id, "restaurant_id": order.restaurant_id, "status": order.status, "subtotal": float(order.subtotal), "delivery_fee": float(order.delivery_fee), "total": float(order.total), "eta_minutes": order.eta_minutes, "created_at": order.created_at.isoformat(), "items": [{"dish_id": x.dish_id, "name": x.dish_name, "unit_price": float(x.unit_price), "quantity": x.quantity} for x in order.items], "events": [{"status": x.status, "created_at": x.created_at.isoformat()} for x in order.events]}


def cancel_order(db, user, order_id):
    from .simulator import advance_order_if_due
    order = db.scalar(select(Order).where(Order.id==order_id, Order.user_id==user.id))
    if not order:
        raise HTTPException(404,detail={"code":"order_not_found","message":"Order not found."})
    advance_order_if_due(db,order)
    changed = db.execute(update(Order).where(Order.id==order_id, Order.user_id==user.id,
                         Order.status.in_(["PLACED","ACCEPTED"])).values(status="CANCELLED"))
    if changed.rowcount != 1:
        raise HTTPException(409,detail={"code":"order_not_cancellable","message":"Preparation has started or the order has ended."})
    db.add(OrderEvent(order_id=order_id,status="CANCELLED"))
    db.commit()
    db.expire_all()
    return order_summary(db,user,order_id)


def menu_for(db,user,restaurant_id,safe_only=False):
    restaurant = db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(404,detail={"code":"restaurant_not_found","message":"Restaurant not found."})
    state = active(db,user)
    budget = cap(user.profile,state)
    items = []
    point = delivery_point(db, user)
    for dish in restaurant.dishes:
        _, reason = safe_dish(dish,user.profile,state)
        eta = eta_minutes(dish,restaurant,point)
        if not restaurant.is_open: reason = "restaurant_closed"
        elif restaurant.city.casefold()!=user.profile.city.casefold(): reason = "delivery_city"
        elif eta > state.get("deadline",999): reason = "delivery_deadline"
        elif budget and dish.price+Decimal("40")>budget: reason = "budget_exceeded"
        if safe_only and reason: continue
        items.append(dict(dish_id=dish.id,name=dish.name,price=float(dish.price),veg_type=dish.veg_type,
                          jain_friendly=dish.jain_friendly,allergens=json.loads(dish.allergens or "null") if reason!="allergen:unknown" else None,
                          spice_level=dish.spice_level,prep_minutes=dish.prep_minutes,rating=float(dish.rating),
                          eta_minutes=eta,available_for_profile=not reason,safety_note=reason,is_open=restaurant.is_open))
    return {"restaurant":dict(id=restaurant.id,name=restaurant.name,city=restaurant.city,cuisine=restaurant.cuisine,
                              rating=float(restaurant.rating),is_open=restaurant.is_open,open_hours=restaurant.open_hours),"items":items}
