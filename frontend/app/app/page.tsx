"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { ArrowRight, CheckCircle2, CircleAlert, Clock3, Database, MapPin, MessageCircle, Send, ShieldCheck, ShoppingBag, Sparkles, Trash2 } from "lucide-react";
import { usePathname } from "next/navigation";
import Voice from "../components/voice";
import FoodImage from "../components/food-image";
import { dishLabel } from "../components/dish-label";
import { AnyObject, api, getSessionToken, chatStream, mcp } from "../components/api";
import DishCard from "../components/dish-card";
import { Cravings, Feast, StoreFooter } from "../components/storefront";
import WorkspaceNav, { HomeHeader } from "../components/workspace-nav";

type Message = { role: "user" | "genie"; text: string; result?: AnyObject[]; trace?: string[]; provider?: string };

function CheckRow({ label, status, detail }: { label: string; status: string; detail?: string }) {
  const passed = status === "passed";
  const blocked = status === "blocked";
  return <div className={`safety-row ${passed ? "pass" : blocked ? "blocked" : "pending"}`}><span>{passed ? <CheckCircle2 size={14} /> : blocked ? <CircleAlert size={14} /> : <Clock3 size={14} />}</span><span>{label}</span><small>{passed ? "Passed" : blocked ? "Blocked" : "Pending"}</small>{detail ? <details><summary>Why?</summary>{detail}</details> : null}</div>;
}

export default function WorkspacePage() {
  const ask=usePathname()==="/ask";
  const [status,setStatus]=useState("Checking backend…");
  const [provider,setProvider]=useState("AI not tested");
  const [progress,setProgress]=useState("");
  const [extra,setExtra]=useState(false);
  const [filter,setFilter]=useState("");
  const [token, setToken] = useState("");
  const [profile, setProfile] = useState<AnyObject>({});
  const [context, setContext] = useState<AnyObject | null>(null);
  const [safety, setSafety] = useState<AnyObject | null>(null);
  const [cart, setCart] = useState<AnyObject | null>(null);
  const [messages, setMessages] = useState<Message[]>([{ role: "genie", text: "Hi, I’m Genie. Tell me what you’re in the mood for and I’ll keep your food rules in view.", provider: "ready" }]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [preview, setPreview] = useState<AnyObject | null>(null);
  const [notice, setNotice] = useState("");
  const [featured, setFeatured] = useState<AnyObject[]>([]);

  const refresh = async (activeToken: string) => {
    const [p, c, s, b] = await Promise.all([api("/api/profile", activeToken), api("/api/context", activeToken), api("/api/safety", activeToken), api("/api/cart", activeToken)]);
    if (localStorage.getItem("twiggy_token") !== activeToken) return;
    setProfile(p); setContext(c); setSafety(s); setCart(b);
    setPreview(old => old && old.version === b.version && old.total === b.total ? old : null);
  };

  useEffect(() => {
    let active = true;
    const boot = async () => {
      try {
        const ready=await api("/ready","");
        if(ready.database!=="ok")throw new Error("Database unavailable");
        if(active)setStatus("Backend & database ready · checking session");
        const next = await getSessionToken();
        if (active) { setToken(next); await refresh(next); const discovery = await api("/api/search", next, { method: "POST", body: JSON.stringify({ query: "", limit: 6 }) }); setFeatured(discovery.results || []); setStatus("Backend & database ready · signed in · checking MCP"); const tools=await mcp(next,"tools/list");setStatus("Backend & database ready · signed in · MCP "+tools.result.tools.length+" tools"); }
      } catch (e: any) { if (active) {setError(e.message);setStatus("Connection incomplete");} }
    };
    boot();
    const timer=setInterval(async()=>{
      try{await api("/ready","");}catch{if(active){setStatus("Backend or database unavailable");setSafety(null);setError("Connection interrupted. Refresh to reconnect.")}}
    },30000);
    return () => {clearInterval(timer); active = false; };
  }, []);

  useEffect(() => {
    if (!token || busy) return;
    const sync = () => {
      if (localStorage.getItem("twiggy_token") !== token) {
        location.replace("/login");
        return;
      }
      refresh(token).catch(e => { setError(e.message); setSafety(null); setPreview(null); });
    };
    window.addEventListener("focus", sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("focus", sync);
      window.removeEventListener("storage", sync);
    };
  }, [busy, token]);

  const send = async (event?: FormEvent, suggested?: string) => {
    event?.preventDefault();
    const text = (suggested || input).trim();
    if (!text || !token || busy) return;
    setInput(""); setNotice(""); setError(""); setBusy(true); setMessages(old => [...old, { role: "user", text }]);
    try {
      setProgress("Checking request…");
      const result = await chatStream(token,text,preview?.confirmation_id,setProgress);
      setProvider(result.provider==="gemini"?"Gemini · last reply":"Local fallback"+(result.provider_error?" · "+result.provider_error:""));
      if(!result.additional){setPreview(result.preview||null);setExtra(false)}
      if(result.order)setNotice(result.message);
      const trace=result.trace || [];
      sessionStorage.setItem("twiggy_trace",JSON.stringify(trace));
      setMessages(old => [...old, { role: "genie", text: result.message, result: result.results, trace: trace.map((t:AnyObject)=>t.name+" · "+(t.ok?"OK":"error")+" · "+t.ms+"ms"), provider: result.provider }]);
      setContext(result.context); setSafety(result.safety); await refresh(token);
    } catch (e: any) { setError(e.message);setStatus("Chat unavailable");setProvider("AI unknown");setSafety(null);setPreview(null); }
    finally { setBusy(false); setProgress(""); }
  };

  useEffect(()=>{
    const area=document.querySelector(".chat-messages");
    if(area&&messages.length>1){
      const latest=area.lastElementChild as HTMLElement;
      if(latest)area.scrollTop+=latest.getBoundingClientRect().top-area.getBoundingClientRect().top-12;
    }
  },[messages]);
  useEffect(() => {
    if (!preview) return;
    document.querySelector<HTMLElement>(".preview-box")?.focus();
    const timer = setTimeout(() => {
      setPreview(null);
      setExtra(false);
      setNotice("Preview expired. Review the current total again.");
    }, Math.max(0, Date.parse(preview.expires_at) - Date.now()));
    return () => clearTimeout(timer);
  }, [preview]);

  const add = async (dishId: string) => {
    if(busy)return;setNotice("");
    try { setBusy(true);setError("");setPreview(null); await api("/api/cart/items", token, { method: "POST", body: JSON.stringify({ dish_id: dishId, quantity: 1 }) }); await refresh(token); setNotice("Added to your cart. Genie re-checked the active rules."); }
    catch (e: any) { setError(e.message); } finally { setBusy(false); }
  };

  const mutate=async (action:()=>Promise<void>)=>{
    if(busy || !token)return;
    setBusy(true);setError("");setNotice("");setPreview(null);setExtra(false);
    try{await action();await refresh(token)}catch(e:any){setError(e.message);setPreview(null);await refresh(token).catch(()=>setSafety(null))}finally{setBusy(false)}
  };
  const change=(id:string,n:number)=>mutate(async()=>{await api("/api/cart/items/"+id,token,n?{method:"PATCH",body:JSON.stringify({quantity:n})}:{method:"DELETE"})});
  const makePreview=()=>mutate(async()=>{setPreview(await api("/api/orders/preview",token,{method:"POST"}))});
  const place=()=>mutate(async()=>{
    if(!preview)return;
    const order=await api("/api/orders",token,{method:"POST",body:JSON.stringify({confirmation_id:preview.confirmation_id,high_value_confirmed:extra})});
    setNotice("Order "+order.order_id+" placed · ₹"+order.total);
  });
  const discover=async (label:string)=>{
    setFilter(label);setBusy(true);
    try{const data=await api("/api/search",token,{method:"POST",body:JSON.stringify({limit:6,...(label==="Budget"?{sort:"price"}:label==="Top rated"?{sort:"rating"}:{cuisine:label||null})})});setFeatured(data.results)}catch(e:any){setError(e.message)}finally{setBusy(false)}
  };
  const temp=context?.temporary || {};
  const checks = safety?.checks || [];
  const quantity = cart?.items?.reduce((sum:number,i:AnyObject)=>sum+i.quantity,0) || 0;
  const total = cart?.total || 0;
  const profileText = useMemo(() => `${profile.diet || "Checking profile"} · ${profile.allergens?.length ? `No ${profile.allergens.join(", ")}` : "No listed allergens"}`, [profile]);

  const suggestions = <div className={ask ? "suggestions" : "store-popular"}>
    {[
      ["South Indian under ₹400", "Find me a South Indian dinner under ₹400"],
      ["High-rated vegetarian", "Show a high-rated vegetarian meal"],
      ["Check my fit", "What is safe for my profile?"],
      ["My cart", "Show my cart"],
      ["Reset filters", "Reset filters"],
    ].map(([label, prompt]) => <button key={label} disabled={!token || busy} onClick={() => send(undefined, prompt)}>{label}</button>)}
  </div>;
  const alerts = <>
    {error&&<div role="alert" className="error-note">{error} <button onClick={()=>location.reload()}>Refresh state</button> · <a href="/login">Sign in</a></div>}
      {notice&&<div role="status" className="success-note">{notice} <a href="/orders">View orders →</a></div>}
      {quantity>0&&<a className="cart-shortcut" href="#cart">Cart · {quantity} · ₹{total}</a>}
  </>;
  const conversation = <>
    <div className="chat-head"><strong><MessageCircle size={17} /> Ask Genie</strong><span className="chat-status">{busy ? progress||"Working…" : provider}</span></div><div className="chat-messages" aria-live="polite">{messages.map((message, index) => <div key={`${message.role}-${index}`}><div className={`chat-bubble ${message.role}`}>{message.text}</div>{message.result?.length ? <div className="dish-grid" style={{ marginTop: 10 }}>{message.result.map(item => <DishCard key={item.dish_id} item={item} onAdd={busy?undefined:add} />)}</div> : null}{message.trace?.length ? <div className="tool-trace"><Database size={12} /> Live trace <span>{message.provider === "gemini" ? "Gemini" : message.provider}</span>{message.trace.map((tool, i) => <span key={`${tool}-${i}`}>{tool}</span>)}</div> : null}</div>)}</div>
  </>;
  const cartPanel = <aside className="app-right" id="cart" tabIndex={-1}><div className="right-panel"><div className="right-panel-head"><h2><ShoppingBag size={15} /> Your cart</h2><span>{quantity} items</span></div>{!cart?.items?.length ? <div className="cart-empty">Add a dish to get started. Choose items from one restaurant per order.</div> : <><b>{cart.restaurant_name}</b>{cart.items.map((item: AnyObject) => <div className="cart-item" key={item.dish_id}><FoodImage name={dishLabel(item)}/><div><strong>{dishLabel(item)}</strong><small>{item.quantity} × ₹{item.unit_price}</small><div className="quantity"><button disabled={busy||item.quantity<=1} aria-label="Decrease quantity" onClick={()=>change(item.dish_id,item.quantity-1)}>−</button>{item.quantity}<button disabled={busy||item.quantity>=20} aria-label="Increase quantity" onClick={()=>change(item.dish_id,item.quantity+1)}>+</button></div></div><div><b>₹{item.line_total}</b><button className="text-button" onClick={() => change(item.dish_id,0)} aria-label={`Remove ${dishLabel(item)}`}><Trash2 size={12} /></button></div></div>)}<div className="cart-totals"><div className="total-row"><span>Subtotal</span><span>₹{cart.subtotal}</span></div><div className="total-row"><span>Delivery</span><span>₹{cart.delivery_fee}</span></div><div className="total-row final"><span>Total</span><span>₹{total}</span></div>{cart.remaining!=null&&<p>₹{cart.remaining} remaining</p>}<button disabled={busy} className="review-button" onClick={makePreview}>Review secure preview</button></div></>}</div>
      <div className="right-panel"><div className="right-panel-head"><h2><ShieldCheck size={15} /> Safety Shield</h2><span>{checks.length?"Last check":"Pending"}</span></div><div className="safety-shield">{!checks.length&&<p>{error?"Unavailable · refresh to retry":"Waiting for checks…"}</p>}{checks.map((check: AnyObject) => <CheckRow key={check.key} label={check.label} status={check.status} detail={check.detail} />)}</div></div>
      <div className="right-panel"><h3>Context Lens</h3><p>Profile · {profileText} · {profile.city} · {profile.cuisine_preferences?.join(", ")}</p>
      <p>Request · {[temp.diet,temp.cuisine,temp.spice_preference,temp.delivery_deadline_minutes && temp.delivery_deadline_minutes+" min",temp.budget&&"₹"+temp.budget,...(temp.exclude||[]).map((x:string)=>"No "+x)].filter(Boolean).join(" · ")||"No extra filters"}</p>
      <p>{temp.clarification||cart?.items?.[0]?.name||temp.selected} {temp.pending_confirmation?"· Preview pending":""}</p></div>
      {preview ? <div className="preview-box" tabIndex={-1}><b>Preview ready · ₹{preview.total}</b>{preview.items.map((i:AnyObject)=><p key={i.dish_id}><FoodImage name={dishLabel(i)}/> {i.quantity} × {dishLabel(i)} · ₹{i.line_total}</p>)}{preview.items?.length} item(s) · ETA {preview.eta_minutes} min. Confirming places this order. Changing your cart requires a new review.<div className="preview-actions">{preview.requires_additional_confirmation&&<label><input type="checkbox" checked={extra} onChange={e=>setExtra(e.target.checked)}/> I approve this amount above ₹2,000</label>}<button disabled={busy||(preview.requires_additional_confirmation&&!extra)} onClick={place}>Confirm order</button><button className="secondary" onClick={() => setPreview(null)}>Cancel</button></div></div> : null}</aside>;

  if (ask) return <main className="workspace-page"><div className="app-shell">
    <WorkspaceNav active="ask" />
    <section className="app-main"><div className="app-topbar"><span className="location"><MapPin size={15} /> {profile.city || "Checking city…"}</span><a className="text-button" href="#cart">Cart ({quantity}) · ₹{total}</a></div><div className="system-state" role="status">{status} · {provider}</div><div className="dash-heading"><div className="eyebrow"><span className="eyebrow-dot" /> Your food workspace</div><h1>Ask Genie</h1><p>Tell me your budget, spice level or delivery deadline.</p></div>
      <div className="context-lens"><span className="context-chip"><Sparkles size={13} /> Context Lens</span><span className="context-chip"><b>{profileText}</b></span><span className="context-chip"><b>{profile.budget ? `₹${profile.budget} budget` : "Flexible budget"}</b></span><span className="context-chip"><b>{quantity} {quantity === 1 ? "item" : "items"} in cart</b></span></div>
      {alerts}
      <div className="chat-card conversation">
        {conversation}
        {suggestions}<form className="composer" onSubmit={send}><input value={input} onChange={e => setInput(e.target.value)} placeholder="Try: something light, spicy, and under ₹350" aria-label="Message Genie" /><button className="send-button" disabled={!token || busy || !input.trim()} aria-label="Send"><Send size={16} /></button></form>
        <Voice setInput={setInput} reply={[...messages].reverse().find(m=>m.role==="genie")?.text||""}/>
      </div>
      <a className="text-button" href="/app">Discover more dishes →</a>
    </section>
    {cartPanel}
  </div></main>;

  return <div className="store home-store">
    <HomeHeader city={profile.city} quantity={quantity}/>
    <main>
      <section className="welcome home-welcome store-width">
        <div className="feast-layout">
          <div className="welcome-copy">
            <div className="store-kicker"><Sparkles size={17} fill="currentColor"/> Ask Genie</div>
            <h1>What are you <span>craving?</span></h1>
            <form className="store-search" onSubmit={send}>
              <MessageCircle size={21}/>
              <input value={input} onChange={e => setInput(e.target.value)} placeholder="Try “Spicy food under ₹350”" aria-label="Message Genie" />
              <button disabled={!token || busy || !input.trim()} aria-label="Send">Ask Genie <Send size={16}/></button>
            </form>
            {suggestions}
          </div>
          <Feast />
        </div>
      </section>
      <div className="store-width home-updates app-main">
        {alerts}
        {messages.length > 1 && <div className="chat-card quick-chat">{conversation}</div>}
      </div>
      <Cravings heading="Explore by dish" />
      <div className="store-width home-grid">
        <section className="app-main">
          <div className="store-row"><h2>Picked for you</h2><a href="/explore">See all <ArrowRight size={17}/></a></div>
          <a className="home-profile" href="/preferences">
            <ShieldCheck size={17} />{profileText} · {profile.budget ? "₹"+profile.budget+" budget" : "Flexible budget"}
          </a>
          <div className="filter-pills">{["","Budget","Top rated","South Indian","North Indian","Chinese","Biryani","Street Food","Desserts","Healthy","Seafood"].map(x=><button key={x} disabled={!token||busy} aria-pressed={filter===x} onClick={()=>discover(x)}>{x||"For you"}</button>)}</div>
          <div className="dish-grid featured-grid">{!featured.length&&<p>{!cart||busy?"Loading dishes…":"No compatible matches. Try another filter."}</p>}{featured.map(item => <DishCard key={item.dish_id} item={item} onAdd={busy?undefined:add} onRestaurant={id => { window.location.href = `/restaurants/${id}`; }} compact />)}</div>
        </section>
        {cartPanel}
      </div>
      <div className="store-width system-state" role="status">{status} · {provider}</div>
    </main>
    <StoreFooter />
  </div>;
}
