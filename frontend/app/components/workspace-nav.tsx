"use client";

import { StoreBrand } from "./storefront";
import { MapPin, ShoppingBag, Compass, Database, History, LogOut, MessageCircle, Settings2, ShieldCheck, Sparkles } from "lucide-react";

const links = [
  ["discover", "/app", "Discover", Compass],
  ["ask", "/ask", "Ask Genie", MessageCircle],
  ["restaurants", "/explore", "Restaurants", Sparkles],
  ["orders", "/orders", "Orders", History],
  ["preferences", "/preferences", "Preferences", Settings2],
] as const;

function logout() {
  sessionStorage.removeItem("twiggy_trace");
  localStorage.removeItem("twiggy_account");
  localStorage.removeItem("twiggy_token");
  location.href = "/";
}

export function HomeHeader({ city, quantity, onCity }: { city?: string; quantity: number; onCity?: () => void }) {
  return <header className="store-bar store-width home-bar">
    <StoreBrand />
    {onCity ? <button className="home-city" onClick={onCity} aria-label="Change delivery city"><MapPin size={17}/>{city || "Your city"} ▾</button>
      : <a href="/preferences" className="home-city"><MapPin size={17} />{city || "Your city"}</a>}
    <nav aria-label="Main">
      {links.map(([key, href, label, Icon]) => <a key={key} href={href} aria-current={key === (onCity ? "restaurants" : "discover") ? "page" : undefined}>
        <Icon size={16}/>{label}
      </a>)}
    </nav>
    <div className="store-actions">
      <a href={onCity ? "/app#cart" : "#cart"} className="store-button"><ShoppingBag size={17}/> Cart ({quantity})</a>
      <button aria-label="Sign out" title="Sign out" onClick={logout}><LogOut size={19}/></button>
    </div>
  </header>;
}

export default function WorkspaceNav({ active }: { active: string }) {
  return <aside className="app-sidebar"><a className="brand" href="/"><img src="/genie.svg" alt="" width="37" height="37"/><span>Twiggy <em>Genie</em></span></a><div className="sidebar-section">Your workspace</div>{links.map(([key, href, label, Icon]) => <a className={`side-link ${active === key ? "active" : ""}`} href={href} key={key}><Icon size={16} /> {label}</a>)}<div className="sidebar-section">Trust & build</div><a className={`side-link ${active === "developer" ? "active" : ""}`} href="/developer"><Database size={16} /> MCP Observatory</a><a className={`side-link ${active === "trust" ? "active" : ""}`} href="/evaluations"><ShieldCheck size={16} /> Trust Lab</a><div className="sidebar-bottom"><button className="side-link side-button" onClick={logout}><LogOut size={16} /> Sign out</button><a className="side-link" href="/"><Sparkles size={16} /> Back to home</a></div></aside>;
}
