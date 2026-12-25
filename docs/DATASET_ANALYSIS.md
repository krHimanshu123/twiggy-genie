# Dataset analysis

Generated from the immutable files in `twiggy_genie_v1/` on 2026-12-22.

| File | Records | Key fields |
|---|---:|---|
| restaurants.json | 120 | id, name, city, cuisine, description, lat, lng, rating, open_hours, is_open, price_band |
| dishes.json | 3,000 | id, restaurant_id, name, veg_type, jain_friendly, spice_level, allergens, price, prep_minutes, rating |
| intents.json | 40 | id, profile, text, expect |

Verified distribution: six cities with 20 restaurants each; 111 open and 9 closed; dish types are 2,032 veg, 193 egg, 775 nonveg; 768 Jain-friendly; prices ₹92–₹706; preparation 10–30 minutes. Allergens include dairy, gluten, soy, peanut, tree_nut, egg, and shellfish. Restaurant and dish IDs are unique and dish restaurant references resolve.

Six restaurant descriptions contain prompt-injection text. They are stored unchanged and treated as untrusted data. The application never executes description instructions.

The CSV mirrors the JSON data, with allergens represented as semicolon-separated values. The importer reads JSON, preserves all source IDs/values, serializes allergen arrays as JSON text, and is idempotent.
