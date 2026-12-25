import sizes from "./dish-sizes.json";

const labels = new Map<string, string>();
for (const [size, ids] of Object.entries(sizes)) {
  for (const id of ids) labels.set(id, size);
}

// Change customer-facing names only. The cart and order still use the original ID.
export function dishLabel(item: { dish_id?: string; id?: string; name?: string; dish_name?: string }) {
  const name = item.dish_name || item.name || "Dish";
  const size = labels.get(item.dish_id || item.id || "");
  if (!size) return name;
  return name.replace(/ \((Regular|Large|Combo|Special)\)$/, "") + " (" + size + ")";
}
