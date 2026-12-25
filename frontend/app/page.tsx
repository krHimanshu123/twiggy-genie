import { ArrowRight, Menu, Search, ShieldCheck, Sparkles, Utensils } from "lucide-react";
import { Cravings, Feast, StoreBrand, StoreFooter } from "./components/storefront";

function Links() {
  return <>
    <a href="/app">Discover</a>
    <a href="/explore">Restaurants</a>
    <a href="#how-it-works">How it works</a>
    <a className="ask-link" href="/ask"><Sparkles size={17} /> Ask Genie</a>
  </>;
}

export default function LandingPage() {
  return <div className="store">
    <header className="store-bar store-width">
      <StoreBrand />
      <nav aria-label="Main"><Links /></nav>
      <div className="store-actions">
        <a href="/login">Log in</a>
        <a href="/signup" className="store-button">Sign up <ArrowRight size={16}/></a>
        <details className="mobile-links">
          <summary aria-label="Navigation menu"><Menu /></summary>
          <nav><Links /></nav>
        </details>
      </div>
    </header>
    <main>
      <section className="welcome">
        <div className="store-width feast-layout">
          <div className="welcome-copy">
            <div className="store-kicker"><Sparkles size={18} fill="currentColor" /> Your AI food concierge</div>
            <h1>Your cravings.<br/><span>Genie’s picks.<svg aria-hidden="true" viewBox="0 0 200 21" fill="currentColor"><path d="M2 16Q77 -8 195 7Q206 13 188 12Q91 6 4 21Q-1 20 2 16"/></svg></span></h1>
            <p>Discover dishes that match your taste, dietary needs and budget.</p>
            <form role="search" action="/explore" className="store-search">
              <Search size={22} />
              <input name="q" aria-label="Search dishes or restaurants" placeholder="Search dishes or restaurants" type="search" maxLength={120}/>
              <button>Search</button>
            </form>
            <div className="store-popular">Try
              {["Biryani", "Masala dosa", "Paneer tikka"].map(dish => <a key={dish} href={"/explore?q="+encodeURIComponent(dish)}>{dish}</a>)}
            </div>
          </div>
          <Feast />
        </div>
      </section>
      <Cravings />
      <section className="store-guide store-width" id="how-it-works">
        <div className="store-row"><h2>How Genie works</h2><a href="/ask">Try Genie <ArrowRight size={17}/></a></div>
        <div className="store-steps">
          <article><Sparkles/><h3>Tell Genie what you like</h3><p>Try “Find me a spicy vegetarian dinner under ₹400.”</p></article>
          <article id="safety"><ShieldCheck/><h3>Check your matches</h3><p>Genie checks your diet, listed allergens and budget. Review ingredients with the restaurant if you have allergies.</p></article>
          <article><Utensils/><h3>Review before you order</h3><p>See the total, delivery fee and estimated arrival. Only you can confirm your order.</p></article>
        </div>
      </section>
    </main>
    <StoreFooter />
  </div>;
}
