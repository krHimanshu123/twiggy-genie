"use client";

import { useEffect, useState } from "react";
import { ArrowLeft, Clock3, MapPin, ShieldCheck, Star } from "lucide-react";
import { AnyObject, api, getSessionToken } from "../../components/api";
import DishCard from "../../components/dish-card";
import { getFoodImage } from "../../components/food-images";
import WorkspaceNav from "../../components/workspace-nav";
import { useParams } from "next/navigation";

function uniqueMenuItems(items: AnyObject[]) {
  const cards = new Map<string, AnyObject>();
  for (const item of items) {
    const photo = getFoodImage(item.name)?.src;
    const key = photo && item.price != null
      ? JSON.stringify([photo, String(item.price)])
      : item.dish_id;
    const previous = cards.get(key);
    if (!previous || (!previous.available_for_profile && item.available_for_profile)) {
      cards.set(key, item);
    }
  }
  return Array.from(cards.values());
}

export default function RestaurantPage() {
  const [showAll, setShowAll] = useState(false);
  const params = useParams<{ restaurantId: string }>(); const [token, setToken] = useState(""); const [data, setData] = useState<AnyObject | null>(null); const [error, setError] = useState(""); const [notice, setNotice] = useState("");
  useEffect(() => {
    (async () => {
      try {
        const t = await getSessionToken();
        setToken(t);
        const menu = await api(`/api/restaurants/${params.restaurantId}/menu`, t);
        setData({ ...menu, grouped: uniqueMenuItems(menu.items) });
      } catch (e: any) { setError(e.message); }
    })();
  }, [params.restaurantId]);
  const add = async (id: string) => { try { await api("/api/cart/items", token, { method: "POST", body: JSON.stringify({ dish_id: id, quantity: 1 }) }); setNotice("Added to cart. Restaurant and profile rules remain active."); } catch (e: any) { setError(e.message); } };
  if (error) return <main className="workspace-page"><div className="app-shell"><WorkspaceNav active="restaurants" /><div className="app-main"><div className="error-note">{error}</div></div></div></main>;
  if (!data) return <main className="workspace-page"><div className="app-shell"><WorkspaceNav active="restaurants" /><div className="app-main"><div className="loading-state">Loading menu…</div></div></div></main>;
  const r = data.restaurant;
  const items = showAll ? data.items : data.grouped;
  return <main className="workspace-page"><div className="app-shell"><WorkspaceNav active="restaurants" /><section className="app-main menu-main"><a className="text-button" href="/explore"><ArrowLeft size={15} /> Back to restaurants</a><div className="menu-hero"><div className="menu-art"><span>{r.cuisine?.slice(0, 1) || "R"}</span></div><div><div className="eyebrow"><span className="eyebrow-dot" /> Restaurant menu</div><h1>{r.name}</h1><p>{r.description}</p><div className="menu-facts"><span><Star size={13} fill="currentColor" /> {r.rating}</span><span><MapPin size={13} /> {r.city}</span><span><Clock3 size={13} /> {r.open_hours}</span><span className={r.is_open ? "open" : "closed"}>{r.is_open ? "Open now" : "Closed"}</span></div></div></div>{notice ? <div className="success-note">{notice}</div> : null}<div className="section-title-row menu-title"><div><span className="eyebrow">{r.cuisine}</span><h2>Choose something that fits</h2></div>{data.items.length > data.grouped.length && <button type="button" className="text-button" onClick={() => setShowAll(!showAll)}>{showAll ? "Hide repeated variants" : "View all " + data.items.length + " catalogue entries"}</button>}<span>{items.length} catalogue dishes</span></div><div className="explore-dish-grid">{items.map((item: AnyObject) => <DishCard key={item.dish_id} item={{ ...item, dish_name: item.name, restaurant_name: r.name, restaurant_id: r.id, restaurant_rating: r.rating, is_open: r.is_open, eta_minutes: item.eta_minutes, cuisine: r.cuisine }} onAdd={add} />)}</div></section><aside className="app-right menu-side"><div className="right-panel"><div className="right-panel-head"><h2><ShieldCheck size={15} /> Menu safety</h2><span>LIVE</span></div><p className="cart-empty">Unavailable or incompatible dishes are labelled from the authenticated profile. Listed allergens are shown per dish; no dish is guaranteed allergen-free.</p></div><div className="right-panel"><div className="right-panel-head"><h2>Need help choosing?</h2></div><a className="button button-orange full-button" href="/ask">Ask Genie about this menu →</a></div></aside></div></main>;
}
