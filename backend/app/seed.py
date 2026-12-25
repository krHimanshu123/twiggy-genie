"""Idempotently import the supplied dataset without modifying the source files."""
import json
from pathlib import Path

from sqlalchemy import select

from .db import Base, SessionLocal, engine
from .models import Dish, Restaurant
from . import models_conversations  # register conversation tables in metadata


def seed_dataset(dataset_dir: str | Path = "twiggy_genie_v1") -> dict:
    root = Path(dataset_dir)
    restaurants = json.loads((root / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((root / "dishes.json").read_text(encoding="utf-8"))
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        known = set(db.scalars(select(Restaurant.id)))
        for row in restaurants:
            if row["id"] not in known:
                db.add(Restaurant(**row))
        db.flush()
        known = set(db.scalars(select(Dish.id)))
        for row in dishes:
            values = {**row, "allergens": json.dumps(row.get("allergens"))}
            if row["id"] not in known:
                db.add(Dish(**values))
        db.commit()
        return {"restaurants": len(restaurants), "dishes": len(dishes), "status": "seeded"}
    finally:
        db.close()


if __name__ == "__main__":
    print(seed_dataset())
