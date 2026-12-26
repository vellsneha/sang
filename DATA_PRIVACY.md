# Sang data privacy

Implemented and tested: publish step, database role, import rule, strict provider request type, store scoping, roles, sessions and CSRF. Google Gemini creates backgrounds on the owner's request and receives only a fixed prompt chosen by theme and shape; each request is recorded. Retention rules are not implemented.

## Stays inside
Purchase costs, invoices, suppliers, sales, margins, revenue, profit, inventory, recommendations, strategy notes, customer data.

## May leave
Only for an owner-requested visual. Proposed default, stricter than the blueprint allows: **category, visual style, occasion and image size**, all chosen from fixed lists. No free text, product names or prices, since all text is drawn locally. Sending a product photo is a separate, per-request opt-in.

## Enforcement
1. **Publish step.** On owner approval, `publishing` copies named fields into `marketing.publishable_offers`. Never by serializing a product record.
2. **Database role.** Marketing code connects as a role with no rights on schema `core`.
3. **Import rule.** A CI check forbids `marketing` importing internal modules.
4. **Strict payload type.** The outbound object is frozen and rejects unknown fields.
5. **Single exit.** Only `marketing/providers` may make outbound calls.
6. **Outbound record.** Each exact payload is stored and visible to the owner.
7. **Canary tests.** Seed unmistakable cost, margin and supplier values and assert they never appear in outbound requests, marketing API responses or logs.

**Limit:** marketing runs in the same process as pricing. The role and import rules stop accidental access, not code that has been compromised. Running marketing as a separate process is the next step if that matters.

## Other ways data could leak
| Risk | Rule |
|---|---|
| Hosted error monitoring | Self-hosted or local logs only |
| Translation services | Local, human-reviewed templates only |
| Framework telemetry, CDN fonts, third-party scripts | Disabled or bundled |
| Cloud hosting, backups | Owner decides; encrypt backups |
| Sharing real exports with developers or AI assistants | Use synthetic data; for a new POS format, share headers with invented rows |

## Access
Argon2 password hashing, expiring server-side sessions in HttpOnly cookies, CSRF protection, store scoping on every query.

| | Owner | Staff |
|---|---|---|
| Products, imports of sales, draft campaigns | yes | yes |
| Costs, margins, invoices, profit dashboard | yes | no (default) |
| Approve prices and campaigns, settings, users | yes | no |

## Retention (proposed, needs owner approval)
Uploaded files: deleted 90 days after import. Sales and purchase records: 8 years, pending the accountant's confirmation of statutory requirements. Audit logs: 3 years. Outbound records: 1 year.

No customer data is collected in the MVP. Customer names or phone numbers found in POS exports are dropped at parsing and the raw file is not kept.

WhatsApp (when configured): the chat messages, item names, MRP, the selling price, and the finished image and sticker pass through Meta. No cost, margin, sales or stock figures are sent. Only messages signed by Meta and from the owner's number are acted on. Only the separate webhook service (port 8101) is meant to be exposed to the internet.

Shop chat AI: Sarvam (when SARVAM_API_KEY is set; otherwise Google Gemini) receives a customer message after phone numbers, e-mail addresses, money amounts and stated names or addresses are removed, and returns only what the customer meant. It receives no prices, customer records or orders. The removal is pattern-based, so a detail written in an unusual way can get through. Names typed at the "name for the order" step are never sent.

Voice notes: the recording goes to Sarvam for transcription as it is. Unlike typed messages it cannot be filtered first, so anything the customer says, including a name, phone number or address, reaches Sarvam. The app does not save the recording. The transcript is filtered before it goes to the text model.

Poster chat AI: Sarvam reads the owner's request with every price replaced by a placeholder. When the owner describes a look and replies YES, Gemini receives the theme and that description, letters only, and no item or price.

Translation: Sarvam translates the app's own reply sentences, with prices, numbers, product names and the customer's name replaced by placeholders.
Spoken replies: Sarvam also receives the reply to be read aloud, with prices and the customer's name removed.

Customers: one record per store and phone number, holding name, language and orders, in the internal schema. The marketing role cannot read it.
