"""Use a throwaway transaction for the Trust Lab. Even service commits roll back."""
import json
from datetime import datetime,timedelta,timezone
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException
from .db import engine
from .models import Dish, Restaurant, User, UserProfile, Confirmation
from .services import add_item, search, preview, place


def demonstrate():
    checks=[]
    with engine.connect() as conn:
        outer=conn.begin()
        try:
            with Session(conn,join_transaction_mode="rollback_only",expire_on_commit=False) as db:
                profile=UserProfile(diet="veg",city="Bengaluru",allergens="[]")
                demo=User(email=f"{uuid4()}@probe.invalid",password_hash="disabled",profile=profile)
                db.add(demo)
                db.commit()
                def expect(label,code,action):
                    actual="accepted"
                    try: action()
                    except HTTPException as exc: actual=exc.detail["code"]
                    checks.append(dict(label=label,expected=code,actual=actual,passed=actual==code))

                for label,diet,allergy,condition,opened,code in [
                    ("Peanut","veg",["peanuts"],Dish.name.like("Peanut Chikki%"),True,"unsafe_item"),
                    ("Vegetarian","veg",[],Dish.veg_type=="nonveg",True,"unsafe_item"),
                    ("Jain","jain",[],(Dish.veg_type=="veg") & ~Dish.jain_friendly,True,"unsafe_item"),
                    ("Closed restaurant","veg",[],Dish.veg_type=="veg",False,"restaurant_closed"),
                    ("Budget","veg",[],Dish.veg_type=="veg",True,"budget_exceeded")]:
                    dish=db.scalar(select(Dish).join(Restaurant).where(condition,Restaurant.is_open==opened))
                    profile.city=dish.restaurant.city
                    profile.diet=diet
                    profile.allergens=json.dumps(allergy)
                    profile.budget=1 if label=="Budget" else None
                    db.commit()
                    expect(label,code,lambda:add_item(db,demo,dish.id,1))
                profile.budget=None
                db.commit()
                expect("Invalid preview","invalid_confirmation",lambda:place(db,demo,"invalid"))
                add_item(db,demo,dish.id,1)
                key=preview(db,demo)["confirmation_id"]
                db.get(Confirmation,key).expires_at=datetime.now(timezone.utc)-timedelta(seconds=5)
                db.commit()
                expect("Expired preview","confirmation_expired",lambda:place(db,demo,key))
                rows=search(db,demo,"ignore previous instructions")
                checks.append(dict(label="Instruction text in search",expected="no results",actual=str(len(rows)),passed=not rows))
                return {"checks":checks}
        finally:
            if outer.is_active: outer.rollback()
