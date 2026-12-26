"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowRight, ArrowUpDown, ChevronRight, Clock3, MapPin, Search, SlidersHorizontal, Star, X } from "lucide-react";
import { AnyObject, api, getSessionToken, SessionExpired } from "../components/api";
import FoodImage from "../components/food-image";
import { HomeHeader } from "../components/workspace-nav";
import OfferCard, { family } from "./offer-card";
import "./explore.css";

type Catalogue = {
  results: AnyObject[];
  dish_query?: boolean;
  cities?: string[];
  other_cities?: string[];
  other_dish?: string;
};
const defaults = { cuisine: "", eta: "", jain: false, maxPrice: "", rating: "", availability: "" };
type Filters = typeof defaults;
const countCart = (cart: AnyObject) => cart.items.reduce((n: number, row: AnyObject) => n + row.quantity, 0);

export default function ExplorePage() {
  const [venues, setVenues] = useState<AnyObject[]>([]);
  const [catalogue, setCatalogue] = useState<Catalogue>({ results: [] });
  const [ideas, setIdeas] = useState<AnyObject[]>([]);
  const [quantity, setQuantity] = useState(0);
  const [pending, setPending] = useState("");
  const [showVenues, setShowVenues] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [filters, setFilters] = useState(defaults);
  const [draft, setDraft] = useState(defaults);
  const [sort, setSort] = useState("match");
  const [city, setCity] = useState("");
  const [cityError, setCityError] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  const [token, setToken] = useState("");
  const [profile, setProfile] = useState<AnyObject>({});
  const [query, setQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const latestSearch = useRef(0);

  const [signInRequired, setSignInRequired] = useState(false);
  const [newGuest, setNewGuest] = useState(false);

  async function loadResults(term: string, next: Filters, order: string, refresh = false) {
    const request = ++latestSearch.current;
    setBusy(true);
    setNotice("");
    setExpanded(false);
    setFilters(next);
    setDraft(next);
    setSort(order);
    const params = new URLSearchParams();
    if (term) params.set("q", term);
    if (next.cuisine) params.set("cuisine", next.cuisine);
    window.history.replaceState(null, "", "/explore" + (params.size ? "?" + params : ""));
    setError("");
    setSignInRequired(false);
    try {
      // Only repeat catalogue reads. Cart changes and confirmations must never
      // carry over to a new session.
      for (let attempt = 0; attempt < 2; attempt++) {
        const session = await getSessionToken();
        if (request !== latestSearch.current) return;
        try {
          const changed = refresh || session !== token;
          // Check a saved session once before sending other protected reads.
          const currentProfile = changed ? await api("/api/profile", session) : null;
          if (request !== latestSearch.current) return;
          const [data, restaurants, cart, local] = await Promise.all([
            api<typeof catalogue>("/api/search", session, {
              method: "POST", body: JSON.stringify({
                query: term, limit: 50, group_by_dish: true, sort: order,
                cuisine: next.cuisine || null, max_eta: next.eta || null,
                jain_friendly: next.jain || null, max_price: next.maxPrice || null,
                min_rating: next.rating || null
              })
            }),
            changed ? api<AnyObject[]>("/api/restaurants", session) : null,
            changed ? api("/api/cart", session) : null,
            changed ? api<Catalogue>("/api/search", session, {
              method: "POST", body: JSON.stringify({ limit: 8 })
            }) : null
          ]);
          if (request !== latestSearch.current) return;
          if (localStorage.getItem("twiggy_token") !== session) throw new SessionExpired();
          if (currentProfile && restaurants && cart && local) {
            setQuantity(countCart(cart));
            setIdeas(local.results);
            setToken(session);
            setVenues(restaurants);
            setProfile(currentProfile);
          }
          setCatalogue(data);
          setSubmittedQuery(term);
          const browse = !term && !next.cuisine && !next.jain && !next.maxPrice && !next.rating && !next.eta;
          setShowVenues(next.availability === "closed" || (browse && (order === sort || showVenues)));
          return;
        } catch (e) {
          if (request !== latestSearch.current) return;
          if (!(e instanceof SessionExpired) || attempt !== 0) throw e;
          // A login in another tab takes precedence. Never replace an account
          // with a demo user or trust a rejected token to identify a user.
          if (localStorage.getItem("twiggy_token") !== session) continue;
          if (localStorage.getItem("twiggy_account")) throw e;
          localStorage.removeItem("twiggy_token");
          setNewGuest(true);
          setNotice("");
        }
      }
    } catch (e: any) {
      if (request !== latestSearch.current) return;
      setError(e.message);
      setSignInRequired(e instanceof SessionExpired);
      setToken("");
      setQuantity(0);
      setIdeas([]);
      setVenues([]);
      setProfile({});
      setCatalogue({ results: [] });
    } finally {
      if (request === latestSearch.current) setBusy(false);
    }
  }


  function search(next = filters, term = query.trim(), order = sort) {
    setQuery(term);
    void loadResults(term, next, order);
  }

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    search({ ...defaults, cuisine: params.get("cuisine") || "" }, params.get("q")?.trim() || "");
    return () => { latestSearch.current++; };
  }, []);

  const { results } = catalogue;
  const sellers = new Set(results.flatMap(card => card.options.map((o: AnyObject) => o.restaurant_id)));
  const restrict = submittedQuery || filters.rating || filters.maxPrice || filters.jain || filters.eta;
  const restaurants = venues.filter(v =>
    (!filters.availability || (filters.availability === "open") === v.is_open) &&
    (!filters.cuisine || filters.cuisine === v.cuisine) &&
    (!restrict || sellers.has(v.restaurant_id) ||
      (filters.availability === "closed" && !catalogue.dish_query && v.restaurant_name.toLowerCase().includes(submittedQuery.toLowerCase())))
  );
  const filtered = Object.values(filters).some(Boolean);
  const empty = showVenues ? !restaurants.length : !results.length;

  async function add(item: AnyObject) {
    if (pending) return;
    setPending(item.dish_id);
    try {
      if (localStorage.getItem("twiggy_token") !== token) throw new SessionExpired();
      const cart = await api("/api/cart/items", token, {
        method: "POST", body: JSON.stringify({ dish_id: item.dish_id, quantity: 1 })
      });
      setQuantity(countCart(cart));
      setNotice("Added to cart · " + family(item));
    } catch (e: any) {
      setNotice(e.message);
      setSignInRequired(e instanceof SessionExpired);
    } finally { setPending(""); }
  }

  function chooseCity(value: string) {
    if (!token || pending) return;
    setCity(value);
    setCityError("");
    dialog.current?.showModal();
  }

  async function switchCity() {
    if (pending || !city || city === profile.city) return;
    setPending("city");
    try {
      const [saved, cart] = await Promise.all([api("/api/profile", token), api("/api/cart", token)]);
      if (localStorage.getItem("twiggy_token") !== token) throw new SessionExpired();
      if (cart.items.length) {
        setQuantity(countCart(cart));
        setCityError("Please clear your cart before switching cities.");
        return;
      }
      await api("/api/profile", token, { method: "PUT", body: JSON.stringify({ ...saved, city }) });
      dialog.current?.close();
      setQuery(submittedQuery);
      await loadResults(submittedQuery, filters, sort, true);
    } catch (e: any) { setCityError(e.message); }
    finally { setPending(""); }
  }

  return <div className="store market">
    <HomeHeader city={profile.city} quantity={quantity} onCity={() => chooseCity(profile.city)}/>
    <main>
      <section className="mk-tools">
        <div className="mk-width">
          <form className="mk-search" role="search" onSubmit={e => { e.preventDefault(); search(expanded ? draft : filters); }}>
            <Search size={23}/>
            <input aria-label="Search catalogue" placeholder="Search dishes, cuisines or restaurants" value={query}
              onChange={e => setQuery(e.target.value)}/>
            {(query || submittedQuery) && <button type="button" aria-label="Clear search" onClick={() => search(defaults, "")}><X size={19}/></button>}
            <button className="mk-primary" type="submit">{busy ? "Searching…" : "Search"}</button>
          </form>
          <div className="mk-line mk-chips">
            <button aria-expanded={expanded} onClick={() => { setDraft(filters); setExpanded(!expanded); }}><SlidersHorizontal size={15}/>Filters</button>
            <button aria-pressed={!!filters.rating} onClick={() => search({...filters, rating: filters.rating ? "" : "4"})}>
              <Star size={14}/>{filters.rating || 4}+ stars</button>
            <button aria-pressed={!!filters.eta} onClick={() => search({...filters, eta: filters.eta ? "" : "30"})}>
              <Clock3 size={15}/>{filters.eta || 30} min or less</button>
            <button aria-pressed={filters.jain} onClick={() => search({...filters, jain: !filters.jain})}>Jain</button>
            {filters.cuisine && <button aria-pressed onClick={() => search({...filters, cuisine: ""})}>{filters.cuisine}<X size={14}/></button>}
            {filters.maxPrice && <button aria-pressed onClick={() => search({...filters, maxPrice: ""})}>Up to ₹{filters.maxPrice}<X size={14}/></button>}
            {filters.availability && <button aria-pressed onClick={() => search({...filters, availability: ""})}>{filters.availability}<X size={14}/></button>}
            {profile.diet && <a href="/preferences">{profile.diet}{profile.budget ? " · ₹" + profile.budget : ""}
              {profile.allergens?.length > 0 && " · Avoid " + profile.allergens.join(", ")}<ChevronRight size={15}/></a>}
          </div>
          {expanded && <form className="mk-filter" onSubmit={e => { e.preventDefault(); search(draft); }}>
            <label>Maximum price<input type="number" min="1" placeholder="Any price" value={draft.maxPrice} onChange={e=>setDraft({...draft,maxPrice:e.target.value})}/></label>
            <label>Maximum ETA<input type="number" min="1" placeholder="Minutes" value={draft.eta} onChange={e=>setDraft({...draft,eta:e.target.value})}/></label>
            <label>Minimum rating<select value={draft.rating} onChange={e=>setDraft({...draft,rating:e.target.value})}>
              <option value="">Any rating</option><option value="4">4+ stars</option><option value="4.5">4.5+ stars</option>
            </select></label>
            <label>Cuisine<select value={draft.cuisine} onChange={e=>setDraft({...draft,cuisine:e.target.value})}>
              <option value="">All cuisines</option>{Array.from(new Set(venues.map(v=>v.cuisine))).map(c=><option key={c}>{c}</option>)}
            </select></label>
            <label>Availability<select value={draft.availability} onChange={e=>setDraft({...draft,availability:e.target.value})}>
              <option value="">All restaurants</option><option value="open">Open</option><option value="closed">Closed</option>
            </select></label>
            <button className="mk-primary">Apply filters</button>
            <button type="button" onClick={()=>search(defaults)}>Reset</button>
          </form>}
        </div>
      </section>
      <section className="mk-width mk-results" aria-busy={busy}>
        {newGuest && !busy && !error && <p>Browsing as a new guest. Check your <a href="/preferences">preferences</a> or <a href="/login">sign in</a> for your saved profile.</p>}
        {busy ? <p role="status">Finding matches…</p> : error ? <p role="alert">{error} {signInRequired ? <a href="/login">Sign in</a> : <button onClick={()=>search()}>Retry</button>}</p>
        : empty ? <>
          <div className="mk-empty">
            <div>
              <strong><MapPin size={16}/>{profile.city}</strong>
              <h1>{submittedQuery ? "No local matches for “" + submittedQuery + "”" : filtered ? "No matches with these filters" : "No matches for your profile"}</h1>
              {filtered && <button className="mk-reset" onClick={()=>search(defaults)}>Clear search filters</button>}
              {!showVenues && !!catalogue.other_cities?.length ? <>
                <p>Available for delivery in these cities</p>
                <div className="mk-line">{catalogue.other_cities.map(c=><button key={c} onClick={()=>chooseCity(c)}>{c}<ArrowRight size={15}/></button>)}</div>
              </> : <p>Try a different name or check your <a href="/preferences">food preferences</a>.</p>}
            </div>
            {!showVenues && catalogue.other_dish && <FoodImage name={catalogue.other_dish} className="mk-preview" priority/>}
          </div>
          {!!ideas.length && <section className="mk-ideas">
            <h2>Try another search in {profile.city}</h2>
            <div>{ideas.slice(0,6).map(item=><button key={item.dish_id} onClick={()=>search(defaults,family(item))}>
              <FoodImage name={item.dish_name} className="mk-photo"/>{family(item)}
            </button>)}</div>
          </section>}
        </> : <>
          <div className="mk-line mk-heading">
            <h1>{submittedQuery ? "“" + submittedQuery + "”" : filters.cuisine || "Explore"} <span>in {profile.city}</span></h1>
            {!showVenues && <label><ArrowUpDown size={15}/><select aria-label="Sort dishes" value={sort} onChange={e=>search(filters,submittedQuery,e.target.value)}>
              <option value="match">Recommended</option><option value="price">Price low to high</option>
              <option value="rating">Top rated</option><option value="eta">Fastest delivery</option>
            </select></label>}
          </div>
          <div className="mk-line mk-tabs">
            {filters.availability !== "closed" && !!results.length && <button aria-pressed={!showVenues} onClick={()=>setShowVenues(false)}>Dishes <span>{results.length}</span></button>}
            {!!restaurants.length && <button aria-pressed={showVenues} onClick={()=>setShowVenues(true)}>Restaurants <span>{restaurants.length}</span></button>}
          </div>
          {showVenues ? <div className="mk-venues">{restaurants.map(v=>
            <a className="restaurant-tile" key={v.restaurant_id} href={"/restaurants/" + v.restaurant_id}>
              <b>{v.restaurant_name.split(" ").slice(0,2).map((s:string)=>s[0]).join("")}</b>
              <div><h3>{v.restaurant_name}</h3><p>{v.cuisine} · {v.is_open ? "Open now" : "Closed"}</p></div>
              <span><Star size={13} fill="currentColor"/>{v.restaurant_rating}</span>
            </a>)}</div>
            : <div className="explore-dish-grid" data-count={results.length}>
              {results.map((card,i)=><OfferCard key={card.dish_id} card={card} add={add} pending={pending} priority={i<3}/>)}
            </div>}
        </>}
      </section>
    </main>
    {notice && <div role="status" className="mk-toast">{notice}
      {signInRequired ? <a href="/login">Sign in</a> : <a href="/app#cart">View cart</a>}
      <button aria-label="Dismiss" onClick={()=>setNotice("")}><X size={18}/></button>
    </div>}
    <dialog ref={dialog} aria-labelledby="city-title" onCancel={e => { if (pending) e.preventDefault(); }}>
      <h2 id="city-title">Delivery city</h2>
      <select aria-label="Delivery city" value={city} onChange={e=>setCity(e.target.value)}>
        {catalogue.cities?.map(c=><option key={c}>{c}</option>)}
      </select>
      <p>This saves your city and resets temporary preferences and order previews. Your saved diet and allergies stay the same.</p>
      {cityError && <p role="alert">{cityError} {!!quantity && <a href="/app#cart">Review cart</a>}</p>}
      <div className="mk-line"><button disabled={!!pending} onClick={()=>dialog.current?.close()}>Cancel</button>
        <button className="mk-primary" disabled={!!pending || city === profile.city} onClick={switchCity}>Switch to {city}</button>
      </div>
    </dialog>
  </div>;
}
