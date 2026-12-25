// Derive display sizes from the read-only catalogue, never from a filtered search result.
import { readFile, writeFile } from "node:fs/promises";
import assert from "node:assert/strict";

const source = new URL("../../twiggy_genie_v1/dishes.json", import.meta.url);
const output = new URL("../app/components/dish-sizes.json", import.meta.url);
const dishes = JSON.parse(await readFile(source, "utf8"));
const groups = new Map();
for (const dish of dishes) {
  const base = dish.name.replace(/ \((Regular|Large|Combo|Special)\)$/, "");
  const key = JSON.stringify([dish.restaurant_id, base]);
  if (!groups.has(key)) groups.set(key, new Map());
  const prices = groups.get(key);
  const price = String(dish.price);
  assert.match(price, /^\d+$/, "Expected catalogue prices in whole rupees");
  if (!prices.has(price)) prices.set(price, []);
  prices.get(price).push(dish.id);
}

const sizes = { Regular: [], Medium: [], Large: [] };
for (const prices of groups.values()) {
  if (prices.size === 1) continue;
  assert.ok(prices.size <= 3, "Review new price tiers before assigning size names");
  const labels = prices.size === 2 ? ["Regular", "Large"] : ["Regular", "Medium", "Large"];
  const sorted = [...prices.keys()].sort((a,b) => a.localeCompare(b, "en", { numeric: true }));
  sorted.forEach((price, i) => sizes[labels[i]].push(...prices.get(price)));
}

const content = JSON.stringify(sizes) + "\n";
if (process.argv.includes("--check")) {
  assert.ok(await readFile(output, "utf8").then(text => text.trim() === content.trim()), "Size labels are outdated");
} else {
  await writeFile(output, content);
}
console.log("Checked", dishes.length, "dishes in", groups.size, "restaurant-specific groups");
