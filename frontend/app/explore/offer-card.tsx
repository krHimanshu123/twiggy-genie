import { useState } from "react";
import { ArrowUpRight, ChevronDown, Clock3, Plus, Star } from "lucide-react";
import { AnyObject } from "../components/api";
import { dishLabel } from "../components/dish-label";
import FoodImage from "../components/food-image";

export function family(item: AnyObject) {
  return dishLabel(item).replace(/ \((Regular|Medium|Large|Special|Combo)\)$/, "");
}

export default function OfferCard({ card, add, pending, priority }: {
  card: AnyObject;
  add: (item: AnyObject) => void;
  pending: string;
  priority: boolean;
}) {
  const offers: AnyObject[] = card.options;
  const [id, select] = useState(card.dish_id);
  const chosen = offers.find(o => o.dish_id === id) || offers[0];
  const sellers = Array.from(new Set(offers.map(o => o.restaurant_id)));
  const prices = (seller: string) => offers.filter(o => o.restaurant_id === seller).sort((a,b) => a.price-b.price);
  const name = family(chosen);
  const sizes = prices(chosen.restaurant_id);
  return <article className="mk-card">
    <div className="mk-cover">
      <FoodImage name={chosen.dish_name} className="mk-photo" priority={priority}/>
      <span className="mk-score"><Star size={14} fill="currentColor"/>{chosen.rating.toFixed(1)}</span>
    </div>
    <div className="mk-body">
      <div className="mk-meta">
        <span data-diet={chosen.veg_type}>{chosen.veg_type}</span>
        <span><Clock3 size={14}/>{chosen.eta_minutes} min</span>
        <span>Spice {chosen.spice_level}/5</span>
      </div>
      <h3>{name}</h3>
      <div className="mk-line mk-seller">
        <label>{sellers.length > 1 ? sellers.length + " restaurants" : "Restaurant"}
          <select aria-label={"Restaurant for " + name} value={chosen.restaurant_id}
            onChange={e => select(prices(e.target.value)[0].dish_id)}>
            {sellers.map(seller => {
              const [first, ...more] = prices(seller);
              return <option key={seller} value={seller}>{first.restaurant_name} · {more.length ? "from " : ""}₹{first.price}</option>;
            })}
          </select><ChevronDown size={16}/>
        </label>
        <a href={"/restaurants/" + chosen.restaurant_id}>Menu <ArrowUpRight size={14}/></a>
      </div>
      <div className="mk-sizes" role="group" aria-label={"Choose size for " + name}>
        {sizes.map(item => <button key={item.dish_id} onClick={() => select(item.dish_id)}
          aria-pressed={chosen.dish_id === item.dish_id}>
          {dishLabel(item).slice(name.length).replace(/[()]/g, "").trim() || "Standard"}
          <b>₹{item.price}</b>
        </button>)}
      </div>
      <p>{chosen.allergens.length ? "Contains " + chosen.allergens.join(", ").replaceAll("_", " ") : "No allergens listed"}</p>
      <button className="mk-primary" disabled={!!pending} onClick={() => add(chosen)}>
        <Plus size={17}/>{pending === chosen.dish_id ? "Adding…" : "Add to cart · ₹" + chosen.price}
      </button>
    </div>
  </article>;
}
