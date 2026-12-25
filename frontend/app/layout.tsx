import "./globals.css";
import "./theme.css";
import "./dish-card.css";
import "./refinements.css";
import "@fontsource-variable/plus-jakarta-sans/index.css";
import "@fontsource/caveat/latin-600.css";
import "./storefront.css";

export const metadata = { title: "Twiggy Genie", description: "Your cravings. Your rules. Just ask Genie." };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
