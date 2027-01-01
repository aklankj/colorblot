# Colorblot website — AI-ready rebuild

## Publishing (automatic)
This repo is connected to the Cloudflare Worker `green-shape-caac` (Workers Builds). Every push to `main` runs `python3 build.py`, then `npx wrangler deploy` publishes `dist/` to colorblot.store in about a minute. No zips.
- Worker build settings: build command `python3 build.py`, deploy command `npx wrangler deploy`. Asset settings live in `wrangler.jsonc`.
- Add a piece: add its entry to `src/catalog.js` and its photos to `src/img/`, commit, push.
- New pieces from Instagram: when a post for a new piece is scheduled, add the piece to `src/catalog.js` with `"live_from": "<post date>"` and its photos in `src/img/retouched/`. It stays hidden until that day (India time) and then appears on the site, the sitemap and every feed. Codes continue from the highest one (CB-E18, CB-B12, CB-N22 as of 15 Dec).
- Prices: every price on the site comes from `src/prices.json`, one price per type of piece and material (Glass / Gemstone / Pearl, Chenille for flowers). It mirrors the Prices tab of the Colorblot Studio app. A catalogue entry with `"type"` and `"tier"` takes its price from there (`null` = "Price on request"); the Morse bracelet, flowers, workshop and the "Design your piece" estimates read it too.
- Instagram posts: every post that shows a piece, a flower or the workshop goes in `src/instagram.json` with `"kind"` (jewellery / flowers / workshop). They show on /seen-on-instagram/, flower posts also on /flowers/, workshop posts on /workshops/. Embeds load as you scroll.
- Flowers: each entry in `FLOWERS` (build.py) gets its own page under /flowers/ and, when priced, a line in both product feeds.
- Cart and checkout (/cart/, `src/static/cart.js`): every order goes through here, and WhatsApp is only for questions. The buyer sets words, sizes, gift wrap and quantity, adds their address and pays by UPI (app button on phones, QR on computers). We are emailed (Web3Forms, `order_alert_key`) when they start paying and when they tap "I've paid"; the thank-you only shows once that second email is accepted. **Nothing checks the payment automatically: match the order ref in the UPI note before making the piece.** Prices come from the page, never from the saved cart. Bouquets, unpriced pieces and sterling Morse chains stay on WhatsApp because their price isn't fixed.
- Design your piece (`src/static/design.js`): for her / him / a pair, live preview card (Morse words drawn bead by bead), size, finish, extras and a note. "Order now" puts the design in the cart. "Save a picture" lets the customer attach the preview.
- Questions from Design your piece: "Not sure? Ask us a question" opens a small form. Nothing is sent, by WhatsApp or by email, until there is a question and a WhatsApp number to reply to (a piece we can't price needs only the number). The alert email starts with the question.
- Designer options: for her / him / a pair / mother & daughter / sisters-friends (2–4); bracelet, necklace, earrings, anklet, sets (bracelet + earrings, necklace + earrings), bag charm, phone charm; Morse words and dates; birthstone by month; letter beads and charms (heart, evil eye, moon, star, flower, zodiac) drawn on the preview; "Match my outfit" stone; kids' wrist sizes from 11 cm.
- Morse bracelet page (`src/static/morse-order.js`): a live preview drawn by design.js (headless) as the buyer types. "Order now" puts that design in the cart with the date, colour and note. A sterling silver chain is priced "from", so it stays a WhatsApp enquiry.
- Home page: products first. `HOME_HERO`, `HOME_PICKS` and `HOME_SMALL` (build.py) choose the pieces; one without a price is skipped. Delivery, shipping, rating and damage cover (`delivery_facts`) show there and on every shop piece. The gift finder sits lower down.
- Order bar: on phones the price and "Order now" stay at the bottom of a piece's page once the main button is off screen (site.js, part 5).
- Renaming a piece: add its old path to `"old_paths"` in `src/catalog.js`, and the build writes a redirect (`dist/_redirects`).
- Gift finder (/gift-finder/, `src/static/finder.js`): 7 quick questions (who, occasion, budget, style, colour, what they wear, anything personal) → three ideas drawn and priced by design.js (loaded headless), why each fits, Order this (into the cart) / Change something / Ask a question, ready-to-ship shop pieces that match, and Ask Drishty with all the answers. The ideas and their scoring are the IDEAS list in finder.js.
- Search pages: gift ideas by person (/gifts/for-sister/ …, `GIFT_PAGES` in build.py), birthstones by month (/birthstones/, `BIRTH_INFO`) and a Morse code translator (/morse-code-translator/, `src/static/translator.js`). Their drawings, prices and reasons are made at build time by `tools/render_ideas.js`, which runs design.js and finder.js in Node; `src/ideas.json` is the last good output and is used if Node isn't available.
- Custom pricing (`src/custom-pricing.json`): how much a 2nd and 3rd strand/layer add (% of the one-strand price), the pair add-on, finish surcharges, extras and rounding. The designer shows piece + shipping + total; shipping comes from `site.json`. Product and flower pages show the delivered price too.
- Photos: `src/img/s/440/` and `src/img/s/800/` hold smaller copies used in srcset. After adding photos run `python3 tools/img_variants.py` and commit `src/img/s/` (the build also makes them when Pillow is installed; without them a page just uses the full photo).
- WhatsApp catalogue: `feeds/meta-products.csv` (every priced piece and flower, built from the same data as the site). In Meta Commerce Manager add it as a scheduled data feed (daily) at https://colorblot.store/feeds/meta-products.csv, then connect that catalogue to the WhatsApp Business app, and the WhatsApp catalogue follows the website.
- IndexNow: after each push, `.github/workflows/indexnow.yml` waits for the deploy and sends the sitemap to Bing, Yandex, Seznam and Naver. The key is `indexnow_key` in `site.json` (published at `/<key>.txt`).
- Workshop dates: add real sessions to `workshop_dates` in `site.json` (date, start, end, seats). They show on /workshops/, in llms.txt, and as event markup so ChatGPT and Google can answer "kids' workshop this Sunday" questions. Past dates drop off at the next build.
- Store facts for AI answers: hours (`hours`, `hours_display`), postcode, and the note on the earlier company (`earlier_company`) feed the structured data, About, FAQ and llms.txt. Keep them identical to Google, Apple, Bing and Justdial.
- Christmas / Valentine's pieces: add `"tags": ["christmas"]` (or `"valentines"`) to the entry. `home_until` in `COLLECTIONS` (build.py) is the last day a season shows on the home page, in the shop filters and on its pieces. Its page stays up.
- Valentine's page (/valentines-gifts/): the nine gift ideas are the `VALENTINES` list in build.py. Each one is a design for design.js, so its drawing and price follow the designer and `prices.json`. The order-by dates are in `build_valentines`; keep them the same as the Valentine's posts in journal.py.
- Pairs and second stones in the designer: a couple or mother-and-daughter pair can carry a different word on each bracelet, a different stone each, and one swapped bead. Single pieces can alternate two stones. A piece with two stones costs what it would in the dearer one.
- Telegram wrap (₹99, `telegram` in custom-pricing.json): print the card for each order at /studio/telegram/ (our own tool: not linked, noindex).

This folder rebuilds colorblot.store as 61 plain HTML pages so that Google, Bing, ChatGPT, Claude, Perplexity and Gemini can read the whole catalogue without running JavaScript.

## What's in here

```
build.py        the generator. Run: python3 build.py   (Python 3.9+, Pillow optional for favicons)
src/catalog.js  the catalogue: same format as before, so add pieces exactly as you did before
src/site.json   business facts, WhatsApp number, analytics and verification codes
src/img/        product photos (see "Before you deploy")
src/static/     site.css (palettes), site.js (tracking, cart, shortlist), cart.js (checkout), design.js (designer), logo
dist/           the built site: upload the contents of this folder
```

Page copy for the stones, flowers, workshops, gifts and FAQ lives in `build.py` (the dicts at the top and the `build_*` functions).

## Before you deploy

1. **Photos.** Copy your existing `img/` folder (all the CB-*.jpg files and `img/flowers/`) into `src/img/`, then run `python3 build.py`. This package only carries 26 of the photos. The build prints a warning while any are missing.
2. **Fill in the facts that are blank in `src/site.json`:** `shipping_time`, `shipping_cost`, `payment_methods`, `returns_policy`. They are left out of the site until filled in, so the site never states anything that you haven't confirmed. Each one becomes an FAQ answer once it's filled.
3. Upload everything inside `dist/` to wherever colorblot.store is hosted now, replacing the old `index.html`. Pages use clean URLs (`/jewellery/amethyst-bracelet/`), and every static host (Netlify, Vercel, Cloudflare Pages, GitHub Pages) serves `folder/index.html` for them automatically. `404.html` is picked up by most hosts.

## After you deploy (once, about 30 minutes)

1. **Google Search Console** → add colorblot.store → put the verification code in `site.json > verification.google`, rebuild, re-upload, verify → Sitemaps → submit `https://colorblot.store/sitemap.xml`.
2. **Bing Webmaster Tools** → same, using `verification.bing` (or import from Search Console). This one matters for ChatGPT, which leans on Bing's index.
3. **GoatCounter** (free, no cookie banner needed): sign up at goatcounter.com, pick a code such as `colorblot`, put it in `site.json > analytics.goatcounter_code`, rebuild, re-upload.
4. Check: open `https://colorblot.store/robots.txt`, `/llms.txt` and `/sitemap.xml` in a browser. Paste a product URL into Google's Rich Results Test to see its Product data.

## How the tracking works

- **site.js** checks if a visitor came from ChatGPT, Perplexity, Claude, Gemini, Copilot, Meta AI, Grok or DeepSeek (by referrer or `utm_source`). It remembers this for 30 days, and every WhatsApp message sent from the site ends with `(via colorblot.store · ChatGPT)`, or `(via colorblot.store)` for everyone else. So **count AI orders right in WhatsApp**: search chats for "via colorblot.store ·".
- **Ad clicks** show as `Google ad (keyword: …)` in the "Came from" line of order emails and as `· Google ad` in WhatsApp messages, apart from free Google visits (`Google`). A click counts as an ad when its address carries `gclid`, `gbraid`, `wbraid` or `utm_medium=cpc`. It stays with that visitor for 60 days.
- With GoatCounter on, it also logs `ai-visit/chatgpt` and the like, plus `whatsapp/order/chatgpt`-style events for every WhatsApp tap.
- Some AI visits arrive with no referrer at all (apps often strip it). They show up as "direct" traffic, so the WhatsApp tag and the "how did you find us?" question are the backstop.

## Adding or changing a piece

Edit `src/catalog.js` (same fields as before), add its photos to `src/img/`, run `python3 build.py`, upload `dist/`. The new piece gets its own page, appears in the shop, its category, the matching stone pages, the sitemap and llms.txt automatically.

Optional fields you can now leave in a catalog entry: `note` values listed in `PUBLIC_NOTES` (build.py) are shown to customers. Any other note stays private.

## Palettes

Colours come from the shared Wada-inspired palette library: **Dusk Garden** (house: home, shop, pieces, about, FAQ), **Kiln** (flowers, workshops), **Plum Dusk** (gifts, Morse bracelet) and **Wisteria** (stones). Switch a page's palette with one attribute: `data-palette` on `<body>`, set in `build.py`. Fonts: Playfair Display 700 + Inter. Light and dark mode both work.

## The couple pair (CB-B13)
`/jewellery/matching-couple-bracelets/` sells the "You & Me" design from `VALENTINES` in `build.py`. It isn't in `catalog.js`, because the cart has to ask for two words and two sizes. The page shows a drawing until there is a real photo: save one as `src/img/CB-B13.jpg` (at least 1,500 px wide) and the page, the shop card and the Google, ChatGPT and WhatsApp feeds pick it up. Until then the feeds leave the pair out, because Google doesn't accept drawings as product images.
