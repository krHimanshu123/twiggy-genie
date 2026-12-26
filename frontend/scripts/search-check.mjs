// Run against a seeded local build from frontend with node scripts/search-check.mjs.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { chromium } from "playwright";

const base = "http://127.0.0.1:3000";
const read = async file => JSON.parse(await readFile(new URL("../../twiggy_genie_v1/" + file + ".json", import.meta.url)));
const dishes = await read("dishes");
const venues = await read("restaurants");
const restaurants = new Map(venues.map(r => [r.id, r]));
const family = dish => dish.name.replace(/ \((Regular|Medium|Combo|Special|Large)\)$/, "");
const names = new Set(dishes.map(family));
const key = dish => dish.restaurant_id + "/" + dish.price;
const errors = [];
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  page.on("pageerror", e => errors.push(e.message));
  page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  page.on("response", r => { if (r.status() >= 400) errors.push([r.url(), r.status()]); });
  await page.goto(base);
  let searches = 0, rows = 0, offers = 0, empty = 0;
  for (const city of new Set(venues.map(r => r.city))) {
    const auth = await page.request.post(base + "/commerce/api/eval/token", {
      data: { city, diet: "nonveg", allergens: [], budget: 100000 }
    });
    assert.equal(auth.status(), 200);
    await page.evaluate(t => localStorage.setItem("twiggy_token", t), (await auth.json()).token);
    await page.goto(base + "/explore");
    await page.locator(".restaurant-tile").first().waitFor();
    for (const name of names) {
      const label = city + " / " + name;
      const local = dishes.filter(d => family(d) === name && restaurants.get(d.restaurant_id).city === city);
      rows += local.length;
      const eligible = local.filter(d => restaurants.get(d.restaurant_id).is_open);
      const expected = [...new Set(eligible.map(key))].sort();
      const input = page.getByLabel("Search catalogue");
      await input.fill(name);
      const response = page.waitForResponse(r => r.url().endsWith("/api/search") && r.request().postDataJSON().query === name);
      await input.press("Enter");
      const data = await (await response).json();
      await page.waitForFunction(q => document.querySelector(".mk-results[aria-busy=false] h1")?.textContent.includes("“" + q + "”"), name);
      searches++;
      assert.deepEqual(await page.locator(".mk-card h3").allTextContents(), expected.length ? [name] : [], label);
      if (!expected.length) {
        assert.equal(data.results.length, 0, label);
        assert.equal(await page.locator(".mk-empty").count(), 1, label);
        empty++;
        continue;
      }
      const options = data.results[0].options;
      assert.deepEqual(options.map(key).sort(), expected, label);
      for (const option of options) {
        assert.ok(eligible.some(d => d.id === option.dish_id && key(d) === key(option)), label);
      }
      const seller = page.locator(".mk-card select");
      const sellers = new Set(eligible.map(d => d.restaurant_id));
      assert.equal(await seller.locator("option").count(), sellers.size, label);
      for (const id of sellers) {
        await seller.selectOption(id);
        const prices = await page.locator(".mk-sizes b").allTextContents();
        assert.deepEqual(prices, options.filter(o => o.restaurant_id === id).map(o => o.price)
          .sort((a,b) => a-b).map(price => "₹" + price), label);
      }
      await page.locator(".mk-card img").evaluate(img => img.decode());
      offers += options.length;
    }
    console.log(city, { searches, rows, offers, empty });
  }
  assert.equal(rows, dishes.length);
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
