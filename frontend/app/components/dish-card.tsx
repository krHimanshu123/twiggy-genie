"use client";

import { Clock3, Leaf, Plus, ShieldCheck, Star } from "lucide-react";
import { AnyObject } from "./api";
import FoodImage from "./food-image";
import { dishLabel } from "./dish-label";

export function DishVisual({ item }: { item: AnyObject }) {
  const name = dishLabel(item);
  return <div className="dish-photo-shell"><FoodImage className="dish-photo" name={name}/></div>;
}

export default function DishCard({ item, onAdd, onRestaurant, compact = false }: { item: AnyObject; onAdd?: (id: string) => void; onRestaurant?: (id: string) => void; compact?: boolean }) {
  const dishId = item.dish_id || item.id;
  const name = dishLabel(item);
  const open = item.is_open === true && item.restaurant?.is_open !== false;
  const compatible = item.safe_for_profile === true || item.available_for_profile === true;
  const allergens = item.allergens || [];
  return <article className={`dish-card product-card ${compact ? "compact" : ""}`}><DishVisual item={item} /><div className="dish-card-body"><div className="dish-card-top"><div><h3>{name}</h3><button className="restaurant-link" onClick={() => onRestaurant ? onRestaurant(item.restaurant_id) : location.assign("/restaurants/"+item.restaurant_id)}>{item.restaurant_name || item.restaurant?.name || "Catalogue restaurant"}</button></div><span className="dish-price">₹{item.price}</span></div><div className="dish-meta"><span><Star size={11} fill="currentColor" /> {item.rating ?? "—"}</span><span><Clock3 size={11} /> {item.eta_minutes ?? "—"} min ETA</span><span className={open ? "open" : "closed"}>{open ? "Open" : "Closed"}</span></div><div className="dish-tags"><span><Leaf size={11} /> {item.veg_type || "mixed"}</span><span>Spice {item.spice_level ?? "—"}/5</span></div>{compatible ? <details className="fit-details"><summary><ShieldCheck size={12} /> Why this fits</summary><p>Compatibility checked against listed catalogue metadata.</p></details> : <p className="dish-warning"><ShieldCheck size={12} /> Unavailable · {item.safety_note || "diet or allergen conflict"}</p>}{allergens.length ? <p className="dish-allergens">Listed allergens: {allergens.join(", ")}</p> : <p className="dish-allergens">No listed allergens in this catalogue record</p>}<button className="add-dish" disabled={!open || !compatible || !onAdd} onClick={() => onAdd?.(dishId)}><Plus size={14} /> {!open ? "Restaurant closed" : compatible ? "Add to cart" : "Not compatible"}</button></div></article>;
}
