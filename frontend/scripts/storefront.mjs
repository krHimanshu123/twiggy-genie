import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import assert from "node:assert/strict";

const base = process.argv[2] || "http://127.0.0.1:3012";
const dir = "../docs/screenshots/storefront";
await mkdir(dir, { recursive: true });
const browser = await chromium.launch();
const errors = [];
try {
  for (const width of [1440,390,768,320,1024]) {
    const page = await browser.newPage({ viewport: { width, height: width === 390 ? 844 : 900 } });
    page.setDefaultTimeout(18000);
    page.on("console", m => { if (m.type() === "error" || /hydrat(ed|ion)/i.test(m.text())) errors.push(m.text().slice(0, 300)); });
    page.on("pageerror", e => errors.push(e.message));
    page.on("response", r => { if (r.status() >= 400) errors.push([r.status(), r.url()]); });
    const capture = async name => {
      await page.waitForLoadState("networkidle");
      await page.locator("body").evaluate(async () => {
        await document.fonts.ready;
        for (const image of document.images) {
          image.loading = "eager";
          await image.decode();
        }
      });
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      await page.screenshot({ path: dir + "/" + name + "-" + width + ".png", fullPage: true });
      console.log(name, width, overflow, errors.slice(0,2));
      assert.equal(overflow, 0);
    };
    const button = name => page.getByRole("button",{name, exact:true});
    await page.goto(base);
    await capture("landing");
    await button("More categories").click();
    await page.waitForFunction(() => document.querySelector(".food-rail").scrollLeft > 30);
    await button("Previous categories").click();
    if (width === 1440 || width === 390) {
      if (width === 1440) {
        await page.getByRole("searchbox").fill("dosa");
        await button("Search").click();
        await page.getByLabel("Search catalogue").and(page.locator('[value="dosa"]')).waitFor();
        await page.locator(".explore-dish-grid h3").filter({hasText:/dosa/i}).first().waitFor();
      } else {
        await page.locator('.food-rail a').first().click();
        await page.getByLabel("Search catalogue").and(page.locator('[value="Biryani"]')).waitFor();
      }
    }
    await page.goto(base + "/app");
    await page.locator(".featured-grid .dish-photo").first().waitFor();
    await page.locator(".safety-row").first().waitFor();
    await capture("home");
    if (width === 1440 && process.argv.includes("--chat")) {
      await page.getByLabel("Message Genie").fill("Show a high-rated vegetarian meal");
      await button("Send").click();
      await page.locator(".quick-chat .add-dish:enabled").first().waitFor({ timeout: 45000 });
      await button("Budget").click();
      await page.locator('.filter-pills [aria-pressed="true"]:enabled').filter({hasText:"Budget"}).waitFor();
    }
    if (width === 390) {
      await page.locator(".featured-grid .add-dish:enabled").first().click();
      await page.locator(".cart-item").first().waitFor();
      await page.locator('a[href="#cart"]').first().click();
      await button("Review secure preview").click();
      await button("Confirm order").waitFor();
      await button("Cancel").click();
    }
    await page.close();
  }
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
