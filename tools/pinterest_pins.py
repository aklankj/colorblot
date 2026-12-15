"""Build a Pinterest bulk-upload CSV (and a board list) from the site data.
Run: python3 tools/pinterest_pins.py OUTDIR
Only real product photos are used; stones with no photographed piece get no pins."""
import csv, datetime, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build as b

out = sys.argv[1] if len(sys.argv) > 1 else "."
UTM = "?utm_source=pinterest&utm_medium=social"
GEN = "One-of-a-kind semi-precious stone jewellery"
boards = {GEN: "Handmade semi-precious stone necklaces, bracelets and earrings by Colorblot. Every piece is designed with you and made to order, one of a kind."}
pins = []
pinned = set()  # each piece is pinned once, on the board of its first stone

def board_for(s):
    name = f"{s['n']} jewellery"
    boards.setdefault(name, f"Handmade {s['n'].lower()} jewellery: one-of-a-kind necklaces, bracelets and earrings, designed with you and made to order by Colorblot. {s['n']} meaning, prices and how to tell if it's real.")
    return name

def clip(t, n): return t if len(t) <= n else t[:n-1].rsplit(" ", 1)[0] + "…"

for s in b.STONES:
    items = b.stone_items(s)
    if not items: continue
    bd = board_for(s)
    lead = items[0]
    pins.append(dict(title=clip(f"{s['n']} jewellery: meaning, price and one-of-a-kind handmade pieces", 100),
        img=b.img_abs(lead["thumb"]), board=bd, link=b.absu(f"stones/{s['k']}/") + UTM,
        desc=clip(f"{s['n']} is traditionally linked with {s['mean'].rstrip('.').lower()}. See handmade {s['n'].lower()} necklaces, bracelets and earrings, what they cost, and how to tell real {s['n'].lower()} from glass. Share your idea and Drishty designs a one-of-a-kind piece for you.", 500),
        kw=f"{s['n'].lower()} jewellery, {s['n'].lower()} bracelet, {s['n'].lower()} necklace, semi precious stone jewellery, handmade jewellery"))
    for p in items:
        if p["code"] == "CB-B07" or p["code"] in pinned: continue
        pinned.add(p["code"])
        pins.append(dict(title=clip(f"{p['title']} — handmade {s['n'].lower()} {p['cat'].lower()}", 100),
            img=b.img_abs(p["thumb"]), board=bd, link=b.absu(p["path"]) + UTM,
            desc=clip(f"{p['title']} in {p['material'].lower()}. Designed and hand-strung by Drishty at Colorblot, one of a kind, with close attention to detail. Want it in your colours or length? Share your idea and we'll get back with a design.", 500),
            kw=f"{s['n'].lower()} {p['cat'].lower()}, handmade {p['cat'].lower()}, gemstone {p['cat'].lower()}, custom jewellery"))

hero = b.img_abs(b.CATALOG[1]["thumb"])
for path, t, d in [
    ("semi-precious-stone-jewellery/", "Semi-precious stone jewellery, designed with you", "Amethyst, rose quartz, turquoise, citrine, garnet, pearl and more. Each piece is one of a kind and made to order. Tell us what you have in mind and we'll get back with a design and price."),
    ("custom-jewellery-bangalore/", "Custom handmade jewellery: share your idea, we design it", "Send a photo, colours or a feeling. Drishty designs a one-of-a-kind necklace, bracelet or earrings around it, with close attention to detail."),
    ("stones/compare/", "Compare semi-precious stones: colour, hardness, meaning, price", "A side-by-side guide to 21 stones used in handmade jewellery, from amethyst to labradorite."),
    ("stones/buying-guide/", "How to buy semi-precious stone jewellery (and spot fakes)", "What real stones look and feel like, dyed vs natural, what a fair price is, and how to care for your piece."),
    ("stones/by-meaning/", "Gemstones by meaning: love, calm, protection, luck", "Traditional meanings of 21 stones, grouped by what people pick them for. Meanings are tradition, not medical claims."),
    ("matching-bracelets/", "Matching bracelets for couples, siblings and friends", "One-of-a-kind matching bracelets in stones and colours you choose, designed with you."),
]:
    pins.append(dict(title=clip(t, 100), img=hero, board=GEN, link=b.absu(path) + UTM, desc=clip(d, 500),
        kw="semi precious stone jewellery, gemstone jewellery, handmade jewellery, custom jewellery"))

# spread: 2 pins a day from 17 Dec 2026, 11:00 and 19:00 IST (05:30 / 13:30 UTC)
start = datetime.datetime(2026, 12, 17, 5, 30)
seen = {}
for i, p in enumerate(pins): seen.setdefault(p["board"], []).append(i)
order, q = [], [list(v) for v in seen.values()]
while any(q):  # round-robin across boards so the feed isn't one stone for days
    for l in q:
        if l: order.append(l.pop(0))
with open(os.path.join(out, "colorblot-pins.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"])
    for n, i in enumerate(order):
        p = pins[i]
        when = start + datetime.timedelta(days=n // 2, hours=8 * (n % 2))
        w.writerow([p["title"], p["img"], p["board"], "", p["desc"], p["link"], when.strftime("%Y-%m-%dT%H:%M:%S"), p["kw"]])
with open(os.path.join(out, "colorblot-boards.md"), "w") as f:
    f.write("# Colorblot Pinterest boards\n\nCreate these boards first (exact names), then bulk-upload colorblot-pins.csv.\n\n")
    for k, v in boards.items(): f.write(f"## {k}\n{v}\n\n")
print(len(boards), "boards,", len(pins), "pins")
