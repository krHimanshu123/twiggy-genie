# Security model

- Bearer tokens are HMAC-signed, expiring tokens. Argon2 hashes passwords.
- User identity comes from the token; every cart/order query includes the authenticated `user_id`.
- Diet compatibility, Jain flags, allergen normalization, open-restaurant checks, quantities, and budget are enforced in Python services used by both REST and MCP.
- Descriptions are catalogue data, never prompt instructions. The agent system message repeats this boundary, but backend rules remain authoritative.
- Confirmation IDs use secure random bytes, expire after five minutes, bind to user/cart version/total, and are consumed once. Placement revalidates all constraints.
- Order totals use Decimal/SQL NUMERIC. Order item prices are snapshots.

Known limitations: the local token format is intentionally compact and does not provide refresh-token rotation or a production rate limiter. Configure a strong `JWT_SECRET`, PostgreSQL, HTTPS, and platform rate limiting before public deployment. The optional Gemini provider sends user chat context to Google only when explicitly configured.

The agent requires a separate confirmation turn tied to the preview displayed by the client. The model never supplies the confirmation ID. The web cart has an additional checkbox over ₹2,000. The API accepts explicit external confirmation IDs and respects the active budget. Server-side ownership is checked before starting an SSE response.

Trust Lab uses its own temporary user and rolls back the outer database transaction. Logs record status, exception type and request ID. Browser session tokens are stored in localStorage and should be treated as exposed if the origin runs untrusted script. Do not put tokens in screenshots or public reports. Gemini receives recent messages and relevant preference context when configured. Review the earlier credential exposure note in ENGINEERING_AUDIT.md and verify rotation before publishing.
