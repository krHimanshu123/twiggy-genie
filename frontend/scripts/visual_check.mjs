import { chromium } from "playwright";
import fs from "node:fs";

const base = "http://127.0.0.1:3000";
const output = "../docs/screenshots/final-verification";
fs.mkdirSync(output, { recursive: true });

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
const consoleErrors = [];
const pageErrors = [];
const failedRequests = [];
page.on("console", message => { if (message.type() === "error") consoleErrors.push(message.text()); });
page.on("pageerror", error => pageErrors.push(error.message));
page.on("requestfailed", request => failedRequests.push(`${request.method()} ${request.url()} :: ${request.failure()?.errorText || "failed"}`));

const report = { pages: {}, interactions: {}, consoleErrors, pageErrors, failedRequests };
const photoStats = async () => ({
  photoCount: await page.locator("img.dish-photo, img.hero-food-photo").count(),
  brokenImages: await page.locator("img").evaluateAll(images => images.filter(image => !image.complete || image.naturalWidth === 0).length),
  cartoonNodes: await page.locator(".bowl-illustration, .bowl, .bowl-fill, .dish-visual, .visual-food").count(),
});

await page.goto(`${base}/`, { waitUntil: "networkidle", timeout: 30000 });
await page.screenshot({ path: `${output}/landing.png`, fullPage: true });
report.pages.landing = {
  title: await page.title(),
  background: await page.locator("body").evaluate(node => getComputedStyle(node).backgroundColor),
  navDisplay: await page.locator(".landing-nav").evaluate(node => getComputedStyle(node).display),
  heroFont: await page.locator(".hero-copy h1").evaluate(node => getComputedStyle(node).fontFamily),
  hasHero: await page.getByText("Food that fits").count() > 0,
  heroPhoto: await page.locator("img.hero-food-photo").count() === 1,
  heroPriceVisible: await page.locator(".food-card-bottom b").isVisible(),
  heroPriceNotCovered: await page.evaluate(() => {
    const price = document.querySelector(".food-card-bottom b")?.getBoundingClientRect();
    const eta = document.querySelector(".eta-float")?.getBoundingClientRect();
    return Boolean(price && eta && (price.right <= eta.left || price.bottom <= eta.top || price.left >= eta.right || price.top >= eta.bottom));
  }),
};

// Verify the landing CTA target and then open the route directly. This avoids
// a flaky client-side transition when more than one local Next process is
// being restarted during verification; the workspace interactions below are
// still exercised in the real browser.
const genieCta = page.getByRole("link", { name: /Try Genie/ });
if (await genieCta.getAttribute("href") !== "/app") throw new Error("Try Genie CTA does not target /app");
await page.goto(`${base}/app`, { waitUntil: "networkidle", timeout: 30000 });
await page.waitForTimeout(2500);
await page.screenshot({ path: `${output}/workspace.png`, fullPage: true });
report.pages.workspace = {
  url: page.url(),
  shellDisplay: await page.locator(".app-shell").evaluate(node => getComputedStyle(node).display),
  contextLens: await page.getByText("Context Lens", { exact: true }).count(),
  safetyShield: await page.getByText("Safety Shield", { exact: true }).count(),
  composer: await page.getByRole("textbox", { name: "Message Genie" }).count(),
  photos: await photoStats(),
};

const composer = page.getByRole("textbox", { name: "Message Genie" });
await composer.fill("Find a vegetarian dinner under 400");
await page.getByRole("button", { name: "Send" }).click();
await page.locator(".chat-bubble.genie").nth(1).waitFor({ state: "visible", timeout: 30000 });
report.interactions.chat = {
  userMessage: await page.getByText("Find a vegetarian dinner under 400", { exact: true }).count(),
  hasAssistantResponse: await page.locator(".chat-bubble.genie").count() >= 2,
  recommendationCards: await page.locator(".dish-card").count(),
};
await page.screenshot({ path: `${output}/workspace-chat.png`, fullPage: true });

const addButton = page.getByRole("button", { name: /Add to cart/ }).first();
await addButton.click();
await page.waitForTimeout(1000);
const cartItems = page.locator(".cart-item");
await page.getByRole("button", { name: "Review secure preview" }).click();
await page.waitForTimeout(1000);
report.interactions.checkout = {
  cartItems: await cartItems.count(),
  previewVisible: await page.getByText(/Preview ready/).count() > 0,
};
await page.getByRole("button", { name: "Confirm order" }).click();
await page.waitForTimeout(1500);
report.interactions.checkout.orderPlaced = await page.getByText(/Order ORD-/).count() > 0;
await page.screenshot({ path: `${output}/workspace-checkout.png`, fullPage: true });

await page.goto(`${base}/explore`, { waitUntil: "networkidle", timeout: 30000 });
await page.waitForTimeout(1200);
await page.screenshot({ path: `${output}/explore.png`, fullPage: true });
report.pages.explore = {
  heading: await page.getByText("Find your next", { exact: false }).count() > 0,
  restaurantTiles: await page.locator(".restaurant-tile").count(),
  dishCards: await page.locator(".product-card").count(),
  photos: await photoStats(),
};

const firstRestaurant = page.locator(".restaurant-tile").first();
if (await firstRestaurant.count()) {
  await firstRestaurant.click();
  await page.waitForURL("**/restaurants/**", { timeout: 15000 });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: `${output}/restaurant-menu.png`, fullPage: true });
  report.pages.menu = { heading: await page.getByText("Choose something that fits", { exact: false }).count() > 0, dishCards: await page.locator(".product-card").count() };
}

await page.goto(`${base}/orders`, { waitUntil: "networkidle", timeout: 30000 });
await page.waitForTimeout(900);
await page.screenshot({ path: `${output}/orders.png`, fullPage: true });
report.pages.orders = { heading: await page.getByText("Good food has", { exact: false }).count() > 0, orderCards: await page.locator(".order-card").count() };
const trackingLink = page.getByText("Open live tracking", { exact: false }).first();
if (await trackingLink.count()) {
  await trackingLink.click();
  await page.waitForURL("**/orders/**", { timeout: 15000 });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: `${output}/tracking.png`, fullPage: true });
  report.pages.tracking = { heading: await page.getByText(/Your order is on its way|Delivered with care/).count() > 0, simulationNote: await page.getByText(/simulated delivery timeline/).count() > 0 };
}

await page.goto(`${base}/preferences`, { waitUntil: "networkidle", timeout: 30000 });
await page.waitForTimeout(700);
report.pages.preferences = { form: await page.locator(".preferences-form").count(), dietField: await page.getByLabel("Diet").count() };
await page.screenshot({ path: `${output}/preferences.png`, fullPage: true });

await page.goto(`${base}/ask`, { waitUntil: "networkidle", timeout: 30000 });
await page.waitForTimeout(700);
report.pages.ask = { heading: await page.getByText("Your food, with a second opinion.", { exact: false }).count() > 0, composer: await page.getByRole("textbox", { name: "Message Genie" }).count() };

await page.setViewportSize({ width: 390, height: 844 });
await page.goto(`${base}/app`, { waitUntil: "networkidle", timeout: 30000 });
await page.waitForTimeout(1200);
report.mobile = { width: 390, noHorizontalOverflow: await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), navVisible: await page.locator(".app-sidebar").count() > 0 };
await page.screenshot({ path: `${output}/workspace-mobile.png`, fullPage: true });

await page.setViewportSize({ width: 1440, height: 1000 });

await page.goto(`${base}/developer`, { waitUntil: "networkidle", timeout: 30000 });
await page.waitForTimeout(2500);
await page.screenshot({ path: `${output}/developer.png`, fullPage: true });
report.pages.developer = {
  statusText: await page.getByText(/Live · authenticated|Unavailable/).first().textContent(),
  discoveredTools: await page.locator("text=search_restaurants").count(),
};

report.ok = report.pages.landing.navDisplay === "flex"
  && report.pages.workspace.shellDisplay === "grid"
  && report.pages.workspace.contextLens === 1
  && report.pages.workspace.safetyShield === 1
  && report.interactions.chat.hasAssistantResponse
  && report.interactions.chat.recommendationCards > 0
  && report.interactions.checkout.cartItems > 0
  && report.interactions.checkout.previewVisible
  && report.interactions.checkout.orderPlaced
  && report.pages.explore?.restaurantTiles > 0
  && report.pages.explore?.dishCards > 0
  && report.pages.menu?.heading
  && report.pages.orders?.heading
  && report.pages.tracking?.simulationNote
  && report.pages.preferences?.form === 1
  && report.pages.ask?.composer === 1
  && report.mobile?.noHorizontalOverflow
  && report.pages.landing.heroPhoto
  && report.pages.landing.heroPriceVisible
  && report.pages.landing.heroPriceNotCovered
  && report.pages.workspace.photos.photoCount > 0
  && report.pages.workspace.photos.brokenImages === 0
  && report.pages.workspace.photos.cartoonNodes === 0
  && report.pages.explore.photos.photoCount > 0
  && report.pages.explore.photos.brokenImages === 0
  && report.pages.explore.photos.cartoonNodes === 0
  && consoleErrors.length === 0
  && pageErrors.length === 0;
console.log(JSON.stringify(report, null, 2));
await browser.close();
if (!report.ok) process.exitCode = 1;
