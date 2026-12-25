import threading
import time
from datetime import datetime, timezone

from .core.config import settings
from .db import SessionLocal
from .models import Order
from .models import OrderEvent
from sqlalchemy import update
from datetime import timedelta


STAGES = ["ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


def advance_order_if_due(db, order: Order) -> bool:
    """Advance persisted stages from timestamps; safe to call after any process restart."""
    if order.status in {"CANCELLED", "DELIVERED"}:
        return False
    interval = max(1, settings.simulation_seconds // len(STAGES))
    created = order.created_at
    if created.tzinfo is None: created = created.replace(tzinfo=timezone.utc)
    due = int((datetime.now(timezone.utc)-created).total_seconds() // interval)
    start = 0 if order.status=="PLACED" else STAGES.index(order.status)+1
    changed = False
    for i in range(start,min(due,len(STAGES))):
        result = db.execute(update(Order).where(Order.id==order.id,Order.status==order.status).values(status=STAGES[i]))
        if not result.rowcount: break
        db.add(OrderEvent(order_id=order.id,status=STAGES[i],created_at=created+timedelta(seconds=interval*(i+1))))
        changed = True
    if changed: db.commit()
    db.refresh(order)
    return changed


def simulate_order(order_id: str):
    """Small restart-safe worker: persisted status is authoritative and each transition is idempotent."""
    delay = max(1, settings.simulation_seconds // len(STAGES))
    for status in STAGES:
        time.sleep(delay)
        db = SessionLocal()
        try:
            order = db.get(Order, order_id)
            if not order or order.status in {"CANCELLED","DELIVERED"}: return
            advance_order_if_due(db,order)
        finally:
            db.close()


def start_order_simulation(order_id: str):
    thread = threading.Thread(target=simulate_order, args=(order_id,), daemon=True)
    thread.start()
