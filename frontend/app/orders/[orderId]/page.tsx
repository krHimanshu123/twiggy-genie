"use client";

import { useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2, Clock3, MapPin, ShieldCheck } from "lucide-react";
import { useParams } from "next/navigation";
import { AnyObject, api, getSessionToken } from "../../components/api";
import { dishLabel } from "../../components/dish-label";
import WorkspaceNav from "../../components/workspace-nav";

const steps = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];
export default function TrackOrderPage() { const {orderId} = useParams<{orderId:string}>(); const [order, setOrder] = useState<AnyObject | null>(null); const [cancelling, setCancelling] = useState(false);
  const cancel = async () => {
    if (cancelling || !order || !window.confirm("Cancel order " + order.order_id + "?")) return;
    setCancelling(true);
    try {
      const result = await api("/api/orders/" + orderId + "/cancel", await getSessionToken(), {method:"POST"});
      setOrder(result); setError("");
    } catch (e:any) {setError(e.message);}
    finally {setCancelling(false);}
  };
  const [error, setError] = useState(""); useEffect(() => { let alive = true; let timer: ReturnType<typeof setInterval>; (async () => { try { const t = await getSessionToken(); const load = async () => { const result = await api(`/api/orders/${orderId}`, t); if (alive) setOrder(old => old?.status === "CANCELLED" ? old : result); }; await load(); if(alive)timer = setInterval(()=>load().catch(e=>setError(e.message)), 4000); } catch (e: any) { if (alive) setError(e.message); } })(); return () => { alive = false; if (timer) clearInterval(timer); }; }, [orderId]); const index = order ? Math.max(0, steps.indexOf(order.status)) : 0; return <main className="workspace-page"><div className="app-shell"><WorkspaceNav active="orders" /><section className="app-main tracking-main"><a className="text-button" href="/orders"><ArrowLeft size={15} /> Back to orders</a>{error ? <div className="error-note">{error}</div> : null}{!order && !error ? <div className="loading-state">Loading simulated tracking…</div> : null}{order ? <><div className="tracking-head"><div><div className="eyebrow"><span className="eyebrow-dot" /> Live order tracking</div><h1>{order.status==="CANCELLED"?"Order cancelled.":order.status === "DELIVERED" ? "Delivered with care." : "Your order is on its way."}</h1><p>{order.order_id} · This timeline is simulated from persisted order events.</p></div>{!["DELIVERED","CANCELLED"].includes(order.status) && <div className="eta-card"><small>Estimated arrival</small><b>{order.eta_minutes} min</b><span>Simulation time</span></div>}</div>{["PLACED","ACCEPTED"].includes(order.status)&&<button className="button button-dark" disabled={cancelling} onClick={cancel}>Cancel order</button>}{order.status!=="CANCELLED"&&<div className="tracking-panel"><div className="tracking-progress">{steps.map((step, i) => <div className={`tracking-node ${i <= index ? "active" : ""}`} key={step}><span>{i <= index ? <CheckCircle2 size={17} /> : <Clock3 size={17} />}</span><b>{step.replaceAll("_", " ")}</b></div>)}</div><div className="simulated-map"><div className="map-grid" /><div className="map-route"><span /><i /><b><MapPin size={18} /></b></div><div className="map-caption"><ShieldCheck size={15} /> No GPS is fabricated. This is a transparent simulated delivery timeline.</div></div><div className="tracking-summary"><div><small>Restaurant</small><b>{order.restaurant_name}</b></div><div><small>Items</small><b>{order.items.map((item: AnyObject) => item.quantity + " × " + dishLabel(item)).join(" · ")}</b></div><div><small>Total</small><b>₹{order.total}</b></div></div></div>}</> : null}</section><aside className="app-right tracking-side"><div className="right-panel"><div className="right-panel-head"><h2>Event log</h2><span>PERSISTED</span></div>{order?.events?.map((event: AnyObject) => <div className="event-row" key={`${event.status}-${event.created_at}`}><CheckCircle2 size={14} /><div><b>{event.status.replaceAll("_", " ")}</b><small>{new Date(event.created_at).toLocaleTimeString()}</small></div></div>)}</div></aside></div></main>; }
