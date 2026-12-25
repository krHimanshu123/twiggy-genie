"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Sparkles } from "lucide-react";
import FoodImage from "./food-image";

export function StoreBrand() {
  return <a href="/" className="store-brand">
    <img src="/genie.svg" width="40" height="40" alt="" />
    <span>Twiggy <b>Genie</b></span>
  </a>;
}

export function Feast() {
  return <div className="feast" aria-hidden="true">
    <svg viewBox="0 0 600 440" className="feast-art" fill="none" stroke="currentColor" strokeLinecap="round">
      <path d="M-15 422Q127 396 98 338C64 283 9 366 138 376C380 399 546 300 617 128" strokeWidth="2" strokeDasharray="6 8" />
      <path d="M67 135l-30 -9m46 -12l-18 -26m42 16l-4 -19M515 358l19 18m-3 -43l31 9m-59 33l7 22" strokeWidth="5"/>
    </svg>
    <img className="feast-photo" src="/images/paneer-feast.webp" fetchPriority="high" alt="" />
    <div className="feast-note">Paneer Butter Masala
      <svg viewBox="0 0 95 56" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
        <path d="M89 5C90 39 47 38 53 15C57 1 80 29 7 46m9 -13L6 46l15 5" />
      </svg>
    </div>
  </div>;
}

const categories = [
  ["Biryani", "Veg Dum Biryani"], ["Dosa", "Masala Dosa"],
  ["Paneer", "Paneer Butter Masala"], ["Noodles", "Veg Hakka Noodles"],
  ["Chaat", "Pani Puri", "Street Food"], ["Thali", "Veg Thali Coastal"],
  ["Pav Bhaji", "Pav Bhaji"], ["Desserts", "Gulab Jamun", "Desserts"],
  ["Idli", "Idli Sambar"], ["Salads", "Quinoa Salad", "salad"],
  ["Paratha", "Aloo Paratha"], ["Fried Rice", "Schezwan Fried Rice"],
];

export function Cravings({ heading = "What’s on your mind?" }: { heading?: string }) {
  const rail = useRef<HTMLDivElement>(null);
  const [edges, setEdges] = useState({ start: true, end: false });
  useEffect(() => {
    const el = rail.current!;
    const update = () => setEdges({ start: el.scrollLeft < 2, end: el.scrollLeft + el.clientWidth >= el.scrollWidth - 2 });
    const observer = new ResizeObserver(update);
    observer.observe(el);
    el.addEventListener("scroll", update);
    return () => { observer.disconnect(); el.removeEventListener("scroll", update); };
  }, []);
  function slide(direction: number) {
    const el = rail.current!;
    el.scrollBy({ left: direction * el.clientWidth * 0.75, behavior: "smooth" });
  }
  return <section className="cravings store-width" aria-label="Browse food categories">
    <div className="store-row">
      <h2>{heading}</h2>
      <div className="rail-buttons">
        <button aria-label="Previous categories" disabled={edges.start} onClick={() => slide(-1)}><ArrowLeft size={18}/></button>
        <button aria-label="More categories" disabled={edges.end} onClick={() => slide(1)}><ArrowRight size={18}/></button>
      </div>
    </div>
    <div className="food-rail" ref={rail}>
      {categories.map(([label, photo, search]) => {
        const key = search === "Street Food" || search === "Desserts" ? "cuisine" : "q";
        return <a key={label} href={"/explore?" + key + "=" + encodeURIComponent(search || label)}>
          <FoodImage className="rail-photo" name={photo} /><span>{label}</span>
        </a>;
      })}
    </div>
  </section>;
}

export function StoreFooter() {
  return <footer className="store-footer"><div className="store-width">
    <StoreBrand />
    <small>AI-generated food images · Simulated delivery</small>
    <a href="/developer">MCP Observatory</a>
    <a href="/evaluations">Trust Lab</a>
    <a href="/ask"><Sparkles size={16}/> Ask Genie</a>
  </div></footer>;
}
