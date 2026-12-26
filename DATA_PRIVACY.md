# Sang data privacy

## Never sent to an AI or messaging service

Purchase costs, invoices, suppliers, sales figures, margins, profit and stock quantities.

## What each service receives

| Service | When | Receives | Does not receive |
|---|---|---|---|
| Sarvam, chat | A customer message needs interpreting | The message, after removing phone numbers, e-mail addresses, money amounts and stated names or addresses | Prices, customer records, orders |
| Sarvam, speech to text | A voice note | **The recording as it is** | |
| Sarvam, translation | Replying in another language | The app's own sentences, with prices, numbers, product names and the customer's name replaced by placeholders | |
| Sarvam, text to speech | Answering a voice note | The reply to be spoken, without prices or the customer's name | |
| Sarvam, chat | The owner's poster requests | The request, with prices replaced by placeholders | Prices |
| Google Gemini, images | The owner asks for a new background | Theme, shape and a description of the look (letters only) | Items, prices, photos |
| Google Gemini, chat | Instead of Sarvam, if only a Gemini key is set | The same filtered message as Sarvam chat | |
| WhatsApp (Meta), when connected | Chat with the owner's number | The messages, item names, MRP, selling price and the finished images | Cost, margin, sales or stock figures |

Filtering is pattern-based, so a detail written in an unusual way can get through. A voice recording cannot
be filtered at all: whatever the customer says, including a name or address, reaches Sarvam. The app does
not keep the recording. Sarvam's own data and training settings are controlled in the Sarvam account.

Every Gemini image request is stored in `marketing.outbound_requests`. Other requests are not recorded.

## What the app stores

- **Customers:** one record per store and phone number, with name, language and orders. It is in the
  `core` schema, which marketing code cannot read. There is no self-service deletion yet.
- **Posters:** deleted after 30 days; each chat poster keeps its latest 3 versions.
- **Everything else** is kept until removed by hand.

## How it is enforced

1. Approving a price copies named fields into `marketing.publishable_offers`; a product record is never
   copied whole.
2. Marketing code connects with a database account that has no rights on `core`.
3. A test fails if marketing code imports internal modules.
4. Marketing responses are tested for sales figures.
5. Passwords are hashed with Argon2; sessions are server-side, in HttpOnly cookies, with CSRF protection.
6. Every query is limited to the signed-in user's store.
7. The WhatsApp webhook is a separate service that accepts only messages signed by Meta from the owner's number.

**Limit:** all of this runs in one process that holds both database passwords. It prevents mistakes, not a
compromised server.

## Who can do what

| | Owner | Staff |
|---|---|---|
| Products, imports, draft campaigns, order status | yes | yes |
| Approve prices, campaigns and backgrounds; categories; chat | yes | no |
