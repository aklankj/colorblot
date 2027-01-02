#!/usr/bin/env python3
"""
Colorblot static site builder.

    python3 build.py              # production build into ./dist (clean URLs, e.g. /jewellery/amethyst-bracelet/)
    python3 build.py --preview    # same pages, but links end in index.html (for opening files locally / previews)

Sources (edit these, never the HTML in dist/):
    src/catalog.js   the jewellery catalogue (same format as before: window.CB_DATA=[...])
    src/site.json    business facts, WhatsApp number, analytics + verification codes
    src/img/         product photos (same names as before: CB-N01.jpg, CB-N01__1.jpg ...)
    src/static/      css, js, logo
    build.py         page copy for stones, flowers, workshops, FAQ, gifts (the dicts below)

Every page is plain HTML with its own title, description, canonical URL and JSON-LD,
so search engines and AI assistants can read the whole catalogue without running JavaScript.
"""
import json, re, os, sys, shutil, html, datetime, urllib.parse, subprocess, math

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC, DIST = os.path.join(ROOT, "src"), os.path.join(ROOT, "dist")
PREVIEW = "--preview" in sys.argv
TODAY = datetime.date.today().isoformat()

SITE = json.load(open(os.path.join(SRC, "site.json")))
raw = open(os.path.join(SRC, "catalog.js")).read()
TODAY_IST = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).date().isoformat()
# A piece can carry "live_from": "YYYY-MM-DD" (India time), the day its Instagram post is scheduled.
# Until then it is left out of every page, the sitemap and the Google and ChatGPT feeds.
CATALOG_LIVE_JSON = [p for p in json.loads(raw[raw.index("["): raw.rindex("]") + 1]) if p.get("live_from", "") <= TODAY_IST]
CATALOG = json.loads(raw[raw.index("["): raw.rindex("]") + 1])
CATALOG = [p for p in CATALOG if p.get("live_from", "") <= TODAY_IST]
PRICES = json.load(open(os.path.join(SRC, "prices.json")))["rows"]
CUSTOM = json.load(open(os.path.join(SRC, "custom-pricing.json")))   # layer / pair / extras rules for Design your piece
# Instagram posts that show a piece (src/instagram.json): they appear on /seen-on-instagram/, on the matching
# seasonal collection page, and as a "See it on Instagram" link on the piece's own page.
_igf = os.path.join(SRC, "instagram.json")
IGPOSTS = json.load(open(_igf))["posts"] if os.path.exists(_igf) else []
def gp(t, tier):
    """list price for a type of piece in a material tier, from src/prices.json (None = price on request)"""
    for r in PRICES:
        if r["type"] == t and r["tier"] == tier: return r["price"]
    return None
_R = lambda n: "₹" + f"{int(n):,}"
MORSE_FROM, MORSE_STONE, MORSE_PEARL = gp("Morse bracelet","Glass"), gp("Morse bracelet","Gemstone"), gp("Morse bracelet","Pearl")
MORSE_STERLING = CUSTOM.get("morse_sterling_from", 2000)
def morse_pair(v):  # two bracelets: the second adds pair_add_pct of the first, rounded like the designer does
    r = CUSTOM.get("round_to", 50); return int(round(v * (100 + CUSTOM.get("pair_add_pct", 90)) / 100 / r) * r)
WORKSHOP = gp("Kids workshop (per child)", "—")
STEM_LO, STEM_HI = gp("Flower stem","Chenille"), gp("Rose stem","Chenille")
POT, BOUQUET, BONSAI = gp("Flower in a pot","Chenille"), gp("Bouquet","Chenille"), gp("Sakura bonsai","Chenille")
BASE = SITE["base_url"].rstrip("/")
WA = SITE["whatsapp"]
IG = SITE["instagram"]
esc = lambda s: html.escape(str(s), quote=True)
warnings = []

def pick(*cands):
    """first image that exists in src/, so retouched photos win when they're there"""
    for c in cands:
        if os.path.exists(os.path.join(SRC, c)): return c
    return cands[-1]

HERO_IMG = pick("img/CB-N01-hero-retouched.jpg", "img/CB-N01__1.jpg")
MORSE_IMG = pick("img/CB-B07-styled-retouched.jpg", "img/CB-B07__1.jpg")
def flower_img(name): return pick(f"img/retouched/{name}.jpg", f"img/flowers/{name}.jpg")
def flower_imgs(name):
    """the main photo, then src/img/flowers/<code>-2.jpg, -3.jpg …"""
    return [flower_img(name)] + [f"img/flowers/{name}-{n}.jpg" for n in range(2, 7) if os.path.exists(os.path.join(SRC, "img", "flowers", f"{name}-{n}.jpg"))]

# Smaller copies of every photo (tools/img_variants.py; regenerated here when Pillow is installed), used in srcset
# so grids and phones download ~40 KB images instead of full-size ones. A photo without variants uses the original.
sys.path.insert(0, os.path.join(ROOT, "tools"))
try:
    from img_variants import run as _variants
    VARIANTS = _variants(quiet=True)
except Exception as _e:
    VARIANTS = {}; print("image variants skipped:", _e)
def _var(a):
    rel = a[4:] if a.startswith("img/") else None
    return VARIANTS.get(rel) if rel else None
def small(a):
    """the 440px copy of a photo, for thumbnails"""
    v = _var(a)
    return f"img/s/440/{a[4:]}" if v and 440 in v["widths"] else a
def img_attrs(pg, a, sizes):
    """src + srcset + sizes for a photo; the browser picks the smallest copy that is sharp enough"""
    v = _var(a)
    if not v or not v["widths"]: return f'src="{pg.asset(a)}"'
    cands = [(f"img/s/{w}/{a[4:]}", w) for w in v["widths"]] + [(a, v["w"])]
    return f'src="{pg.asset(cands[0][0])}" srcset="{", ".join(f"{pg.asset(u)} {w}w" for u, w in cands)}" sizes="{sizes}"'
CARD_SIZES = "(max-width: 520px) 46vw, 300px"

# ---------------------------------------------------------------- content

STONES = [
 dict(k="amethyst", band="standard", n="Amethyst", hex="#9C7BC0", tier="semi", mean="Calm, clarity and intuition",
      match=["amethyst"], birth="February", mohs="7",
      about="Amethyst is the purple variety of quartz. Its colour runs from soft lilac to deep violet, and it is the birthstone for February.",
      care="At 7 on the Mohs scale it is hard enough for everyday wear. Like many purple stones it can slowly fade in strong, direct sunlight, so store it in a pouch or box."),
 dict(k="rose-quartz", band="standard", n="Rose Quartz", hex="#E7B9C6", tier="semi", mean="Love and gentle self-worth",
      match=["rose quartz"], birth="", mohs="7",
      about="Rose quartz is a soft, milky pink quartz. It is one of the most loved stones for gifting because of the meaning people have long given it.",
      care="It is a hard stone (7 on the Mohs scale). Keep it out of long, strong sun to protect the pink, and wipe it with a soft dry cloth."),
 dict(k="turquoise", band="standard", n="Turquoise", hex="#3FA9B5", tier="semi", mean="Protection and courage",
      match=["turquoise"], birth="December", mohs="5–6",
      about="Turquoise is a blue-green mineral that has been worn as jewellery for thousands of years. It is one of the birthstones for December.",
      care="Turquoise is softer and slightly porous, so keep it away from perfume, oils, lotions and water. Put it on after you've dressed and taken care of skincare."),
 dict(k="citrine", band="standard", n="Citrine", hex="#E0B24E", tier="semi", mean="Abundance and optimism",
      match=["citrine"], birth="November", mohs="7",
      about="Citrine is golden-yellow quartz, warm like honey. It is one of the birthstones for November and pairs beautifully with pearls and gold-tone metal.",
      care="A hard stone (7 on the Mohs scale) that wears well. Clean it with a soft cloth; store it away from harder stones so they don't scratch each other."),
 dict(k="lapis-lazuli", band="standard", n="Lapis Lazuli", hex="#355A9E", tier="semi", mean="Wisdom and truth",
      match=["lapis"], birth="", mohs="5–5.5",
      about="Lapis lazuli is a deep blue stone, often flecked with gold-coloured pyrite. It has been prized for its colour since ancient times — it was even ground into the ultramarine pigment painters used.",
      care="It is fairly soft (around 5 on the Mohs scale), so avoid knocks, water and chemicals. Wipe with a dry cloth."),
 dict(k="garnet", band="standard", n="Garnet", hex="#9E3B44", tier="semi", mean="Passion and strength",
      match=["garnet"], birth="January", mohs="6.5–7.5",
      about="Garnet is best known in its deep wine-red colour. It is the birthstone for January and a natural choice for festive, celebratory pieces.",
      care="Garnet is durable for everyday wear. Clean it with a soft cloth and store it separately from softer stones and pearls."),
 dict(k="green-aventurine", band="standard", n="Green Aventurine", hex="#6FAE7E", tier="semi", mean="Luck and new growth",
      match=["aventurine"], birth="", mohs="6.5",
      about="Green aventurine is a quartz with tiny mineral flakes inside that give it a soft shimmer when it catches the light.",
      care="Hard enough for daily wear. Wipe clean with a soft cloth."),
 dict(k="clear-quartz", band="standard", n="Clear Quartz", hex="#E7EDF2", tier="semi", mean="Clarity and focus",
      match=["clear quartz", "crystal quartz"], birth="", mohs="7",
      about="Clear quartz is colourless, glass-like crystal. In jewellery it reads as light and dainty, and goes with everything.",
      care="A hard stone that wears well every day. Clean with a soft cloth to keep it sparkling."),
 dict(k="freshwater-pearl", band="standard", n="Freshwater Pearl", hex="#ECE3D2", tier="pearl", mean="Purity, grace and calm",
      match=["pearl"], birth="June", mohs="2.5–4.5",
      about="Freshwater pearls grow in freshwater molluscs. No two are exactly alike: baroque pearls have irregular, organic shapes, and keshi pearls are small and lustrous. Pearl is the birthstone for June.",
      care="Pearls are soft. Put them on last and take them off first — after perfume, hairspray and make-up. Wipe with a soft cloth after wearing and store them flat, on their own."),
 dict(k="tigers-eye", band="standard", n="Tiger's Eye", hex="#9A7B3F", tier="semi", mean="Grounding and confidence",
      match=["tiger"], birth="", mohs="7",
      about="Tiger's eye is a golden-brown stone with a silky band of light that moves as you turn it.",
      care="Hard and easy to live with. Wipe clean with a soft cloth."),
]
# Buyer-facing detail for each stone: colour family, how to tell it from imitations, common treatments,
# how well it takes everyday wear, similar stones, and a reference page about the mineral itself.
# Keep this factual and general; anything about our own pieces comes from catalog.js and prices.json.
STONE_MORE = {
 "amethyst": dict(colour="Purple", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Amethyst", similar=["rose-quartz","clear-quartz","citrine"],
    fake="Amethyst is most often imitated with purple glass. Real amethyst usually shows uneven colour, paler and deeper patches in the same bead, and tiny natural marks inside; glass tends to be one flat, even purple and can hold small round air bubbles. Real stone also feels cool against your skin for a moment longer than glass.",
    treat="Some amethyst is heat-treated to deepen or change its colour; that is normal in the trade. Heated amethyst can turn yellow, which is how much of the citrine sold today is made."),
 "rose-quartz": dict(colour="Pink", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Rose_quartz", similar=["amethyst","clear-quartz","freshwater-pearl"],
    fake="Rose quartz is naturally cloudy, a soft milky pink. Pink glass imitations are often too clear, too bright or have small round bubbles. Dyed quartz gives itself away when the colour gathers in cracks and around the drill hole.",
    treat="Rose quartz is usually sold untreated. Very bright, candy-pink beads at a very low price are often dyed quartz or glass."),
 "turquoise": dict(colour="Blue-green", wear="Gentle", wiki="https://en.wikipedia.org/wiki/Turquoise", similar=["lapis-lazuli","green-aventurine"],
    fake="Turquoise is one of the most imitated stones. The usual stand-in is howlite or magnesite, white stones dyed blue; the dye often collects in the cracks and around the drill hole, and fades or rubs off over time. Plastic imitations feel light and warm.",
    treat="Much real turquoise is stabilised, soaked in resin so it doesn't crack or soak up oils; that is standard and fine. We say on each piece when a piece uses howlite instead of turquoise."),
 "citrine": dict(colour="Yellow", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Quartz", similar=["tigers-eye","garnet","clear-quartz"],
    fake="Natural citrine is a pale, even honey-yellow and fairly rare. Much citrine on the market is heat-treated amethyst, which runs to a deeper orange and can look whitish at the base of a crystal. Yellow glass is the other common stand-in, often too even and with tiny bubbles.",
    treat="Heat-treated amethyst sold as citrine is still real quartz, just with its colour changed by heat. It is common and fine for jewellery, but should be priced as what it is."),
 "lapis-lazuli": dict(colour="Blue", wear="Gentle", wiki="https://en.wikipedia.org/wiki/Lapis_lazuli", similar=["turquoise","clear-quartz"],
    fake="Real lapis is a deep, slightly uneven blue, usually with small gold-coloured flecks of pyrite and sometimes white streaks of calcite. Sodalite looks similar but is a lighter blue with more white veining and rarely any gold flecks. Dyed howlite or jasper may leave blue on a cotton swab with a little nail-polish remover.",
    treat="Lapis is sometimes dyed or waxed to even out its colour. A light wax is normal; heavy dye fades."),
 "garnet": dict(colour="Red", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Garnet", similar=["citrine","tigers-eye"],
    fake="Garnet is mostly imitated with red glass. Real garnet is a deep wine red that looks almost black in low light, feels heavy for its size and often has tiny needle-like marks inside; glass is lighter, brighter and may hold bubbles.",
    treat="Garnet is rarely treated, which is one reason it is good value."),
 "green-aventurine": dict(colour="Green", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Aventurine", similar=["turquoise","clear-quartz"],
    fake="Real green aventurine has a soft, fine shimmer from tiny mineral flakes inside. The man-made 'goldstone' or aventurine glass has a much stronger copper or blue glitter that looks too even. Dyed quartz shows colour pooled in the cracks.",
    treat="Some lower-grade aventurine is dyed to a stronger green."),
 "clear-quartz": dict(colour="Clear", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Quartz", similar=["amethyst","rose-quartz","freshwater-pearl"],
    fake="Clear quartz is imitated with glass, often sold as 'crystal'. Real quartz usually has small wisps or cloudy patches inside and stays cool to the touch; glass warms quickly in your hand and may show round bubbles.",
    treat="Clear quartz is normally untreated. Rainbow or metallic coatings are added on top and can wear off."),
 "freshwater-pearl": dict(colour="White & cream", wear="Gentle", wiki="https://en.wikipedia.org/wiki/Pearl", similar=["clear-quartz","rose-quartz"],
    fake="Rub a pearl gently along the edge of your front teeth: real pearls feel slightly gritty, while glass or plastic pearls feel perfectly smooth. Real freshwater pearls also vary a little in shape, size and lustre along a strand, where imitations are all identical.",
    treat="Freshwater pearls are often bleached or dyed to even out or change the colour. Natural-colour pearls are white, cream, peach or lavender."),
 "tigers-eye": dict(colour="Brown & gold", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Tiger%27s_eye", similar=["citrine","garnet"],
    fake="Real tiger's eye has a silky band of light that rolls across the bead as you turn it, with golden and brown stripes. The glass imitation called 'cat's eye glass' shows a very regular, fibre-optic shine and often comes in colours tiger's eye doesn't.",
    treat="Tiger's eye is sometimes heat-treated to a red-brown or dyed; natural tiger's eye is golden brown."),
}
NEW_STONES = [
 dict(k="moonstone", band="premium", n="Moonstone", hex="#DCD6CF", tier="semi", mean="Intuition, new beginnings and calm",
      match=["moonstone"], birth="", mohs="6–6.5",
      about="Moonstone is a feldspar with a soft, floating glow, called adularescence, that seems to move across the stone as you turn it. It comes in white, peach and grey, and is often given as an alternative June birthstone.",
      care="Moonstone can split along its layers if it is knocked, so keep it away from hard surfaces and store it on its own. Wipe it with a soft cloth."),
 dict(k="black-onyx", band="value", n="Black Onyx", hex="#1F1F22", tier="semi", mean="Strength, focus and protection",
      match=["onyx"], birth="", mohs="6.5–7",
      about="Black onyx is a deep, glossy black stone from the chalcedony family. It is a classic for men's bracelets and goes with every metal and every outfit.",
      care="Hard enough for everyday wear. Wipe with a soft cloth and keep it away from harsh cleaners."),
 dict(k="labradorite", band="premium", n="Labradorite", hex="#5F6E76", tier="semi", mean="Transformation and intuition",
      match=["labradorite"], birth="", mohs="6–6.5",
      about="Labradorite looks like a quiet grey stone until the light catches it, when flashes of blue, green and gold appear. That play of colour is called labradorescence.",
      care="Avoid knocks and store it separately from harder stones. Clean with a soft dry cloth."),
 dict(k="carnelian", band="value", n="Carnelian", hex="#C8552D", tier="semi", mean="Energy, courage and creativity",
      match=["carnelian"], birth="", mohs="7",
      about="Carnelian is a warm orange to red-brown chalcedony that glows when light passes through it. It has been worn and carved into seals and beads since ancient times.",
      care="Durable for everyday wear. Wipe clean with a soft cloth."),
 dict(k="jade", band="value", n="Jade", hex="#4F9A6B", tier="semi", mean="Luck, harmony and prosperity",
      match=["jade"], birth="", mohs="6–7",
      about="Jade is the name for two tough green stones, nephrite and jadeite, prized in Asia for thousands of years. It comes in many greens, from pale mint to deep forest.",
      care="Jade is very tough and wears well every day. Wipe it with a soft damp cloth and dry it."),
 dict(k="hematite", band="value", n="Hematite", hex="#55585E", tier="semi", mean="Grounding and focus",
      match=["hematite"], birth="", mohs="5.5–6.5",
      about="Hematite is an iron mineral polished to a heavy, metallic silver-grey shine. It is a favourite for minimal, modern bracelets for men and women.",
      care="Hematite can crack if dropped. Keep it dry and away from water and perfume so the shine lasts."),
 dict(k="lava-stone", band="value", n="Lava Stone", hex="#2C2A2B", tier="semi", mean="Grounding and strength",
      match=["lava"], birth="", mohs="5–6",
      about="Lava stone is volcanic rock, full of tiny pores from the gas bubbles trapped as it cooled. Because it is porous it can hold a drop of essential oil, which is why lava beads are popular for diffuser bracelets.",
      care="Keep it away from water and lotions, which the pores soak up. If you add oil, use only a drop and let it dry before wearing."),
 dict(k="sodalite", band="value", n="Sodalite", hex="#2E4A8C", tier="semi", mean="Logic, truth and calm communication",
      match=["sodalite"], birth="", mohs="5.5–6",
      about="Sodalite is a royal-blue stone with white veins. It is often mistaken for lapis lazuli, but it is lighter in tone and has no gold flecks.",
      care="Fairly soft, so avoid knocks, water and chemicals. Wipe with a dry cloth."),
 dict(k="amazonite", band="value", n="Amazonite", hex="#6CC3B5", tier="semi", mean="Hope, calm and truth",
      match=["amazonite"], birth="", mohs="6–6.5",
      about="Amazonite is a soft blue-green feldspar, often with fine white streaks. Its sea-glass colour makes it a summery, easy-to-wear stone.",
      care="Avoid knocks and long, strong sunlight, which can fade it. Wipe with a soft cloth."),
 dict(k="smoky-quartz", band="standard", n="Smoky Quartz", hex="#7A6A5B", tier="semi", mean="Grounding and calm protection",
      match=["smoky quartz"], birth="", mohs="7",
      about="Smoky quartz is a see-through quartz in shades from pale grey-brown to deep chocolate. It is subtle and earthy, and works well for men's and minimal pieces.",
      care="Hard enough for everyday wear. Keep it out of long, strong sunlight and clean it with a soft cloth."),
 dict(k="red-jasper", band="standard", n="Red Jasper", hex="#A33B2E", tier="semi", mean="Stability, strength and endurance",
      match=["red jasper"], birth="", mohs="6.5–7",
      about="Red jasper is an opaque, brick-red stone, sometimes with darker swirls and patterns. It has been worn as a stone of strength since ancient times.",
      care="Durable for everyday wear. Wipe with a soft cloth."),
]
STONE_MORE.update({
 "moonstone": dict(colour="White & peach", wear="Gentle", wiki="https://en.wikipedia.org/wiki/Moonstone_(gemstone)", similar=["labradorite","freshwater-pearl","clear-quartz"],
    fake="The usual imitation is opalite, a milky man-made glass with a blue or orange glow. Opalite glows evenly from every side and is perfectly clear inside; real moonstone shows its sheen only at certain angles and often has small natural marks inside.",
    treat="Moonstone is normally untreated. What is sold as 'rainbow moonstone' is actually a white labradorite, which is real stone with a different name."),
 "black-onyx": dict(colour="Black", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Onyx", similar=["hematite","lava-stone","smoky-quartz"],
    fake="Glass and plastic imitations feel lighter and warm up quickly in your hand, and plastic may show mould lines. Real onyx is cool, heavy for its size and takes a high polish.",
    treat="Almost all black onyx sold today is chalcedony dyed an even black. That is long-standing, accepted practice and the colour is permanent."),
 "labradorite": dict(colour="Grey with blue flash", wear="Gentle", wiki="https://en.wikipedia.org/wiki/Labradorite", similar=["moonstone","smoky-quartz","hematite"],
    fake="Real labradorite looks dull grey from most angles and flashes blue, green or gold only when you tilt it. Imitations, usually glass or coated beads, show the same shine from every angle or have colour sitting on the surface.",
    treat="Labradorite is normally untreated. Strong, even flash across every bead in a strand is rare and priced higher."),
 "carnelian": dict(colour="Orange", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Carnelian", similar=["red-jasper","citrine","garnet"],
    fake="Hold it up to the light: natural carnelian glows with cloudy, uneven colour. Dyed agate sold as carnelian often shows straight bands of colour, and glass imitations are too even and may hold bubbles.",
    treat="A lot of carnelian is heat-treated to deepen its orange, which is normal and permanent. Heavily dyed agate is the one to watch."),
 "jade": dict(colour="Green", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Jade", similar=["green-aventurine","amazonite"],
    fake="Jade is widely imitated. Green glass, dyed quartzite (sometimes sold as 'Malaysia jade') and serpentine are the common stand-ins. Real jade feels dense, cool and smooth, and often has a slightly fibrous, uneven colour; dyed stone shows colour gathered in cracks.",
    treat="Much jade in beads is bleached, dyed or resin-filled. Ask what you are buying: our piece pages name the material."),
 "hematite": dict(colour="Metallic grey", wear="Gentle", wiki="https://en.wikipedia.org/wiki/Hematite", similar=["black-onyx","smoky-quartz","labradorite"],
    fake="Most shiny 'hematite' beads, especially magnetic ones, are man-made hematine. Natural hematite is only very weakly magnetic, feels very heavy and leaves a red-brown streak if rubbed on unglazed tile.",
    treat="Natural hematite is polished but not otherwise treated. Man-made hematine is fine to wear but should be named as such."),
 "lava-stone": dict(colour="Black", wear="Gentle", wiki="https://en.wikipedia.org/wiki/Volcanic_rock", similar=["black-onyx","hematite","tigers-eye"],
    fake="Real lava stone is light for its size, matte and full of small, uneven pores. Plastic or resin imitations look too regular, feel smooth and won't absorb a drop of water or oil.",
    treat="Lava beads are sometimes dyed in colours. Black lava may also be lightly dyed to even out the colour."),
 "sodalite": dict(colour="Blue", wear="Gentle", wiki="https://en.wikipedia.org/wiki/Sodalite", similar=["lapis-lazuli","amazonite","turquoise"],
    fake="Sodalite is often confused with lapis lazuli: sodalite is lighter blue with white veins and no gold flecks. Imitations are usually dyed howlite or glass; dye collects in cracks and can come off on a cotton swab.",
    treat="Sodalite is normally untreated."),
 "amazonite": dict(colour="Blue-green", wear="Gentle", wiki="https://en.wikipedia.org/wiki/Amazonite", similar=["turquoise","jade","sodalite"],
    fake="Real amazonite has an uneven blue-green colour with fine white streaks or a faint grid pattern. Dyed howlite and glass are the usual imitations and look flatter and more uniform.",
    treat="Amazonite is usually untreated; some is waxed to improve its polish."),
 "smoky-quartz": dict(colour="Brown & grey", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Smoky_quartz", similar=["tigers-eye","clear-quartz","labradorite"],
    fake="Brown glass is the usual imitation: it warms quickly in your hand and may have round bubbles. Real smoky quartz is cool to the touch and often has wisps or tiny marks inside.",
    treat="Much smoky quartz on the market is clear quartz treated to darken it. The colour is stable and the stone is safe to wear."),
 "red-jasper": dict(colour="Red", wear="Everyday", wiki="https://en.wikipedia.org/wiki/Jasper", similar=["carnelian","garnet","tigers-eye"],
    fake="Real red jasper is opaque with natural variations, small specks or swirls. Reconstituted or dyed stone and glass look too uniform, and dye can rub off on a cotton swab.",
    treat="Red jasper is usually untreated, though some is dyed to strengthen the colour."),
})
STONES.extend(NEW_STONES)

WEAR_NOTE = {"Everyday": "Hard enough for everyday wear", "Gentle": "Wear with a little care: keep away from water, perfume and knocks"}

GLOSSARY = [
 ("Semi-precious stone", "A natural gemstone other than the four traditionally called precious (diamond, ruby, sapphire and emerald). The word says nothing about quality: semi-precious stones can be beautiful and valuable."),
 ("Natural stone", "A stone that formed in the earth, as opposed to glass, plastic or a lab-made material. It may still have been cut, polished, heated or stabilised."),
 ("Imitation", "A different material made to look like a stone, such as glass sold as amethyst or dyed howlite sold as turquoise."),
 ("Heat treatment", "Heating a stone to change or improve its colour. Common and accepted for amethyst, citrine and tiger's eye."),
 ("Dyed", "A stone soaked in colour. Dye often collects in cracks and around the drill hole and can fade over time."),
 ("Stabilised", "A soft or porous stone, usually turquoise, soaked in resin so it is stronger and doesn't absorb oils. Standard practice and fine for jewellery."),
 ("Howlite", "A white, porous stone often dyed blue to imitate turquoise. Pretty in its own right when it is named honestly."),
 ("Opalite", "A man-made glass with a milky, opal-like glow. It is glass, not opal, and we list it as such."),
 ("Freshwater pearl", "A real cultured pearl grown in a freshwater mussel. Cheaper than saltwater pearls and with more varied shapes."),
 ("Baroque pearl", "A pearl with an irregular, organic shape rather than a perfect round."),
 ("Keshi pearl", "A small, very lustrous pearl that forms without a nucleus, as a by-product of pearl farming."),
 ("Chips", "Small, irregular, tumbled pieces of stone drilled and strung together. Affordable and full of texture."),
 ("Nuggets", "Larger, rough-shaped polished pieces of stone, used for bold, organic necklaces."),
 ("Faceted bead", "A bead cut with flat faces so it catches and reflects the light."),
 ("Mohs scale", "A 1 to 10 scale of how hard a mineral is to scratch. Quartz stones like amethyst sit at 7 and wear well every day; pearl (about 3) and turquoise (5–6) need more care."),
 ("Birthstone", "A stone traditionally linked to a birth month, such as garnet for January or amethyst for February. A popular way to make a gift personal."),
 ("Lariat", "A long necklace with no clasp at the front, worn looped or knotted into a Y shape."),
 ("Chandelier earrings", "Earrings with several tiers or strands that hang and move, like a chandelier."),
 ("Morse code bracelet", "A bracelet where beads and tubes spell a word in Morse code, so the message is only readable by those who know it."),
]

BUYING_GUIDE = [
 ("Know what you are paying for", "A natural stone bracelet costs more than a glass one because the material costs more and takes longer to string. A good seller tells you exactly what each piece is made of: stone, glass, pearl, or a mix. At Colorblot every piece page lists its materials, and pieces that mix stone with glass beads say so."),
 ("Check for the signs of real stone", "Natural stones rarely look perfectly identical. Look for small changes in colour from bead to bead, tiny marks inside the stone, a cool feel on the skin and a weight that feels right for the size. Perfectly uniform, very glossy beads at a very low price are often glass. The stone pages below explain the giveaways for each stone."),
 ("Ask about treatments", "Heat treatment (amethyst, citrine, tiger's eye) and stabilisation (turquoise) are normal and fine. Heavy dye is the one to watch, because it can fade or rub off. A seller should be happy to tell you which is which."),
 ("Pick a stone that suits how you'll wear it", "For a bracelet you'll wear every day, choose a harder stone such as amethyst, rose quartz, citrine, clear quartz, garnet, tiger's eye or green aventurine. Turquoise, lapis and pearl are lovely but softer, so they suit earrings and necklaces or a little extra care."),
 ("Get the size right", "Measure your wrist snugly with a strip of paper and add about 1 to 1.5 cm for a comfortable fit. Our bracelets are made in sizes from 11 to 21 cm, so tell us the size when you order."),
 ("Read the meaning as tradition", "Every stone has meanings people have given it over centuries, and they are a lovely way to choose a gift. They are tradition, not medicine: be wary of any seller who promises a stone will heal or cure anything."),
 ("Know the returns and care", "Ask what happens if a piece arrives damaged or isn't what you expected. At Colorblot we send a photo of a custom piece for approval before it ships and replace anything that arrives damaged."),
]

DESIGN_ONLY = [
 dict(k="glass", n="Glass & bead mix", hex="conic-gradient(#b79cd0,#3fa9b5,#e3b6c4,#c9a24b,#9e3b44,#b79cd0)", tier="beaded", mean="Playful and colourful"),
 dict(k="outfit", n="Match my outfit", hex="conic-gradient(#e8a0b4,#f3d28b,#8fc1d4,#b5d6a7,#e8a0b4)", tier="beaded", mean="Colours picked to go with your outfit"),
 dict(k="surprise", n="Let Drishty choose", hex="conic-gradient(#b79cd0,#c9a24b,#3fa9b5,#e3b6c4)", tier="semi", mean="A piece picked just for you"),
]

COLOR_HEX = {"Lavender":"#b79cd0","Deep Red":"#9e3b44","Deep Sea":"#3fa9b5","Deep Blue":"#3b4f8c","Pearl":"#ece3d2",
 "Gold":"#c9a24b","Rose":"#e3b6c4","Moonlight":"#dfe3ea","Clear":"#e9eef2","Earth":"#9a7b57","Pink":"#d46aa0",
 "Black & Gold":"linear-gradient(135deg,#2b2b2b 50%,#c9a24b 50%)","Earth & Gold":"linear-gradient(135deg,#9a7b57 50%,#c9a24b 50%)",
 "Pearl & Gold":"linear-gradient(135deg,#ece3d2 50%,#c9a24b 50%)","Multi":"conic-gradient(#b79cd0,#3fa9b5,#e3b6c4,#c9a24b,#9e3b44,#b79cd0)","Custom":"#7B4B6A",
 "Green & Pearl":"linear-gradient(135deg,#2e8b57 50%,#ece3d2 50%)","Plum":"#5b2a4a",
 "Green":"#2e8b57","Red & Green":"linear-gradient(135deg,#9e3b44 50%,#2e8b57 50%)"}

# internal notes in catalog.js -> what a customer should read (anything not listed stays private)
PUBLIC_NOTES = {
 "3-strand, colourful": "Three strands, lots of colour.",
 "Lariat / Y-style": "Worn as a lariat, so it falls into a Y-shaped drop at the front.",
 "Dainty, delicate": "Dainty and delicate — easy to wear every day.",
 "Long layering chain": "A long chain made for layering.",
 "Festive": "A festive piece for weddings, Diwali and family functions.",
 "Fringe / statement": "A statement fringe necklace — strands of beads that move when you do.",
 "Pair": "Sold as a pair.",
 "Sold singly or as a stack; retake without watch": "Sold singly or as a stack.",
 "SIGNATURE · spells a word in Morse code": "Our signature piece — it spells a word of your choice in Morse code.",
}

CATS = [("Necklace","necklaces","Necklaces","Handmade necklaces"),("Earrings","earrings","Earrings","Handmade earrings"),("Bracelet","bracelets","Bracelets","Handmade bracelets")]
CAT_SLUG = {c[0]: c[1] for c in CATS}

# Seasonal collections. Tag a piece in catalog.js (tags: ["christmas"]) and it appears on the
# collection page, on the home page and in the gift guide. A collection with no tagged pieces
# builds nothing. Set "live": False to take a season down without untagging pieces.
# "path": the collection has its own page (built elsewhere) instead of jewellery/<slug>/.
# "home_until": last day (India time) it shows on the home page, in the shop filters and on its pieces; the page itself stays.
COLLECTIONS = [
 dict(tag="valentines", slug="valentines", path="valentines-gifts/", live=True, palette="plum", home_until="2027-02-14",
      name="Valentine's gifts", h1="Valentine's gifts with a secret in them", eyebrow="Valentine's Day 2027",
      lede="Your date in Morse code, a pair that says YOU and ME, or a bracelet made of both your birthstones. Pick one, make it yours, and send it wrapped like a telegram.",
      llms="personalised, handmade: a couple's date in Morse code, YOU and ME bracelet pairs with a different word on each, both your birthstones on one bracelet, Morse gifts for him, phone charms, and an optional telegram gift wrap. ₹400 to ₹1,100. Order by 31 January 2027 for 14 February",
      band_img="img/retouched/CB-B06.jpg", band_alt="Two handmade stone bracelets worn together, by Colorblot", cta="See the Valentine's gifts",
      desc=""),
 dict(tag="lariat", slug="lariat-necklaces", live=True, palette="dusk",
      band_img="img/retouched/CB-N11.jpg", band_alt="Red Double-Layer Lariat, handmade by Colorblot",
      name="Lariat necklaces", h1="Handmade lariat necklaces", eyebrow="Necklaces", title="Lariat necklaces: pearl, stone & glass Y necklaces | Colorblot",
      lede="A lariat necklace, also called a Y necklace, has one line of beads or chain that drops down from the front. We make them to order in freshwater pearl, turquoise, amethyst, rose quartz and glass.",
      desc="Handmade lariat necklaces, also called Y necklaces, in freshwater pearl, turquoise, amethyst, rose quartz and glass. Choose your length. Ships across India."),
 dict(tag="christmas", slug="christmas", live=True, palette="kiln", home_until="2026-12-25",
      name="Christmas collection", h1="Christmas jewellery, made by hand",
      eyebrow="Christmas 2026",
      lede="Little festive pieces for Secret Santa, the office party and everyone on your list — reds, golds and greens, strung by hand by Drishty in Bengaluru.",
      desc="Handmade Christmas jewellery from Bengaluru: festive earrings, necklaces and bracelets for Secret Santa and gifting. Order online; ships across India."),
]
def coll_items(c): return [p for p in CATALOG if c["tag"] in p.get("tags", [])]
def coll_path(c): return c.get("path") or "jewellery/" + c["slug"] + "/"
LIVE_COLLS = [c for c in COLLECTIONS if c["live"] and coll_items(c)]
def in_season(c): return c.get("home_until", "9999") >= TODAY_IST   # a past season keeps its page, but nothing on the site points buyers to it

FLOWERS = [
 dict(img="FL-01", nm="Signature Bouquet", pr=f"from {_R(BOUQUET)}", lo=BOUQUET, hi=None, ds="A full bouquet of handmade chenille blooms — roses, lilies and more, arranged to your colours."),
 dict(img="FL-03", nm="Pastel Bouquet", pr=f"from {_R(BOUQUET)}", lo=BOUQUET, hi=None, ds="Soft-toned mixed blooms for anniversaries, birthdays and new homes."),
 dict(img="FL-02", nm="Bridal Bouquet", pr="Price on request", lo=None, hi=None, ds="Made for your wedding day, in your colours — and it keeps forever."),
 dict(img="FL-05", nm="Blooming Lotus (light-up)", pr=_R(POT), lo=POT, hi=None, ds="A lotus in a pot with a soft light inside."),
 dict(img="FL-06", nm="Sakura Bonsai", pr=_R(BONSAI), lo=BONSAI, hi=None, ds="A little cherry-blossom tree, petal by petal."),
 dict(img="FL-04", nm="Single Stems", pr=f"{_R(STEM_LO)}–{STEM_HI:,}", lo=STEM_LO, hi=STEM_HI, ds=f"A single lily, orchid, lotus or sunflower ({_R(STEM_LO)}), or a rose ({_R(STEM_HI)})."),
]

# flowers with a fixed price go in the cart; stems come as a rose or another flower at their own prices
FLOWER_CART = {"FL-04": [["Rose", STEM_HI], ["Lily", STEM_LO], ["Orchid", STEM_LO], ["Lotus", STEM_LO], ["Sunflower", STEM_LO]], "FL-05": None, "FL-06": None}
FLOWER_SLUG = {"FL-01":"signature-bouquet","FL-03":"pastel-bouquet","FL-02":"bridal-bouquet","FL-05":"light-up-lotus","FL-06":"sakura-bonsai","FL-04":"single-stems"}
FLOWER_MORE = {
 "FL-01":"It comes wrapped and ready to give, and keeps its shape for years, so it outlives the occasion.",
 "FL-03":"Soft pinks, lilacs and creams, mixed by hand.",
 "FL-02":"Message us early: a full bridal bouquet takes several days to make.",
 "FL-05":"It glows warm after dark, and every petal is shaped from chenille wire by hand.",
 "FL-06":"It sits in a small pot, never needs watering and still looks like this next spring.",
 "FL-04":"A small gift on its own, or the start of a bouquet you add to over time."}
for _f in FLOWERS: _f["slug"] = FLOWER_SLUG[_f["img"]]; _f["path"] = "flowers/" + _f["slug"] + "/"

def rating_text():
    """'4.9 out of 5 from 13 Google reviews (December 2026)', or '' when site.json has no rating"""
    if not (SITE.get("google_rating") and SITE.get("google_review_count")): return ""
    t = f"{SITE['google_rating']} out of 5 from {SITE['google_review_count']} Google reviews"
    return t + (f" ({SITE['google_rating_asof']})" if SITE.get("google_rating_asof") else "")

def testimonials_html(pg, n=6):
    """Real Google review quotes from site.json, linking to the Google profile. Plain HTML, no review markup."""
    ts = SITE.get("testimonials") or []
    if not ts: return ""
    cards = "".join(f'<figure class="tq"><blockquote>“{esc(t["text"])}”</blockquote><figcaption>{esc(t["name"])} · ★★★★★ on Google</figcaption></figure>' for t in ts[:n])
    more = (f'<a class="more" href="{SITE["google_profile"]}" target="_blank" rel="noopener">All {SITE.get("google_review_count", "")} Google reviews →</a>') if SITE.get("google_profile") else ""
    head = f"{rating_text()}" if rating_text() else "From our Google reviews"
    return f'''<section class="wrap" aria-labelledby="tq"><div class="sec-head"><div><span class="eyebrow">What buyers say</span><h2 id="tq">Kind words from people who've bought from us</h2><p class="muted">{esc(head)}</p></div>{more}</div>
<div class="tqs">{cards}</div></section>'''

def faq_core():
    out = [
     ("What is Colorblot?", ONE_PARAGRAPH),
     ("Where is Colorblot based?", f"In {SITE['city']} (Bangalore), in {SITE['area']}, {SITE['region']}, India. We work from a small home studio and ship across India."),
     ("How do I order?", "Tap “Order now” on any piece, or make your own on <a href=\"{design}\">Design your piece</a>. In the cart you set the size and gift wrap, add your address and pay by UPI. We then message you with a dispatch date. If you have a question first, ask us on WhatsApp."),
     ("Is everything really handmade?", f"Yes. Drishty designs and strings every piece by hand. {SITE['making_time']}"),
     ("Do you ship outside Bengaluru?", "Yes — we ship across India."),
     ("Can I get a custom piece made?", "Yes. Use <a href=\"{design}\">Design your piece</a> to choose the type, stone, style and clasp, see the price as you go, and order it there. For something the designer can't do, tell us on WhatsApp and we'll give you a price before we start."),
     ("How soon will my piece arrive?", f"{SITE['making_time']} " + (SITE.get("shipping_time") or "") + " For custom pieces we first send you a photo of the finished piece on WhatsApp, and ship once you say it's right."),
     ("Do you make jewellery for men?", "Yes. Morse code bracelets and stone bracelets work well for men, for example in tiger's eye with a black finish. See <a href=\"{forhim}\">gift ideas for a husband or boyfriend</a>, or <a href=\"{design}\">design one</a> and choose “for him”."),
     ("Can you make matching bracelets for a couple, friends or mother and daughter?", "Yes. <a href=\"{design}\">Design your piece</a> has options for a pair (hers and his), mother and daughter, and two to four sisters or friends, each with their own wrist size."),
     ("What bracelet size should I order?", "Wrap a strip of paper round the wrist, mark it and measure it. Kids are usually 11–14 cm, most women 15–17 cm and most men 18–20 cm, and we add a little for comfort. We make wrist sizes from 11 to 21 cm."),
     ("Do you have jewellery under ₹500?", f"Yes. {sum(1 for p in CATALOG if 0 < p['num'] <= 500)} pieces cost ₹500 or less, most of them earrings from {rupee(PRICE_MIN)}, and the Morse code bracelet starts at {_R(MORSE_FROM)} in glass beads. Shipping is {_R(SITE['shipping_fee'])}. Our <a href=\"{{under500}}\">guide to gifts for ₹500 or less</a> works out the delivered price."),
     ("What is a Morse code bracelet?", "A bracelet that spells a word — a name, “MAA”, “LOVE”, a date — in Morse code, using two kinds of beads for the dots and dashes. Only the wearer knows what it says. It starts at " + _R(MORSE_FROM) + " in glass beads. <a href=\"{morse}\">More about it</a>."),
     ("What do your pieces cost?", f"Each kind of piece has one price for everyone, set by what it's made of: glass beads, natural stone or freshwater pearl. Earrings are {cat_range('Earrings')}, bracelets {cat_range('Bracelet')} and necklaces {cat_range('Necklace')}." + (" A few one-off pieces are priced on WhatsApp." if any(not p['num'] for p in CATALOG) else "")),
     ("Do the stones have healing properties?", "We share the traditional meanings people have given each stone, because they make choosing a gift more personal. We don't make any health or healing claims."),
     ("How should I look after my jewellery?", "Keep pieces dry and away from perfume and lotions, store them separately so stones don't scratch each other, and wipe them with a soft cloth. Pearls and turquoise need the most care. Each <a href=\"{stones}\">stone page</a> has specific tips."),
     ("Do you still make chenille wire flowers?", "Yes. Colorblot began with Chenille Blooms — handmade flowers that never wilt — and we still make bouquets, single stems and bridal bouquets to order. <a href=\"{flowers}\">See the flowers</a>."),
     ("Do you run workshops?", "Yes — a kids' flower-making workshop in Bengaluru for ages 8–18, " + _R(WORKSHOP) + " per child with all materials included. <a href=\"{workshops}\">Workshop details</a>."),
     ("When do new pieces come out?", SITE["drop_schedule"] + f" Follow <a href=\"https://instagram.com/{IG}\">@{IG}</a> to see them first."),
    ]
    if SITE.get("hours_display"): out.append(("When are you open?", SITE["hours_display"] + " Message us on WhatsApp any time and we'll reply in those hours."))
    trust = ("Yes. Colorblot is two named people, Drishty Vashishtha (who makes every piece) and Aklank, working from a home studio in " + SITE['area'] + ", " + SITE['city'] + ". "
             + (f"We're rated {rating_text()}. " if rating_text() else "")
             + "Every photo on the site is of the real piece, we send a photo of custom pieces for your approval before they ship, and anything that arrives damaged is replaced free. You can talk to us on WhatsApp before you pay.")
    out.insert(1, ("Is Colorblot a genuine business? Can I trust it?", trust))
    if SITE.get("earlier_company"): out.append(("Is Colorblot connected to Colorblot Art Services LLP?", "Yes. " + SITE["earlier_company"]))
    if SITE.get("shipping_time"): out.append(("How long does delivery take?", SITE["shipping_time"] + " " + RUSH))
    if SITE.get("shipping_cost"): out.append(("How much is shipping?", SITE["shipping_cost"]))
    if SITE.get("payment_methods"): out.append(("How can I pay?", SITE["payment_methods"]))
    if SITE.get("returns_policy"): out.append(("Can I return or exchange a piece?", SITE["returns_policy"]))
    return out

# ---------------------------------------------------------------- helpers

def slugify(s):
    s = s.lower().replace("&", "and").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def rupee(n): return "₹" + f"{int(n):,}"

# Photo-verified colours and copy for the earring product pages and shopping feeds.
EARRING_DETAILS = {
    "CB-E01": ("Black/Gold",
        "Black glass beads hang in strands from round, gold-tone brass filigree in these dreamcatcher chandelier earrings. Handmade by Drishty in Bengaluru."),
    "CB-E02": ("Gold",
        "A woman's face drawn in one line of gold-tone brass, hung from a dark green bead. Handmade by Drishty in Bengaluru."),
    "CB-E03": ("Gold/Multi",
        "Small mixed stone chips above a round, gold-tone brass coin. Handmade by Drishty in Bengaluru."),
    "CB-E04": ("White",
        "White freshwater baroque pearls give these drop earrings their irregular shapes and soft lustre. Handmade by Drishty in Bengaluru."),
    "CB-E05": ("Cream/Gold",
        "Two cream freshwater pearls above a gold-tone coin stamped with an evil eye. Handmade by Drishty in Bengaluru."),
    "CB-E06": ("Blue/White",
        "Little blue mushrooms with yellow dots and white stems, hung from sea-green beads. Handmade by Drishty in Bengaluru."),
    "CB-E07": ("Multi/Gold",
        "A gold-tone turtle on each earring, strung with mixed stone chips in green, plum and brown. The two are mirrored, not identical. Handmade by Drishty in Bengaluru."),
    "CB-E08": ("Dark grey/Gold",
        "Dark grey beads and a gold-tone turtle on each earring. The turtle sits lower on one side than the other. Handmade by Drishty in Bengaluru."),
    "CB-E09": ("White/Golden brown",
        "White baroque pearl drops below banded, golden-brown tiger's eye. Handmade by Drishty in Bengaluru."),
    "CB-E10": ("Teal/White",
        "Teal glass beads hang in parallel strands with pale pearl accents in these chandelier earrings. Handmade by Drishty in Bengaluru."),
    "CB-E11": ("Olive green/Gold",
        "Olive-green glass beads form a line above each gold-tone brass coin in these drop earrings. Handmade by Drishty in Bengaluru."),
    "CB-E12": ("Magenta/Gold",
        "Bright magenta glass beads meet small gold-tone brass details in these dangling earrings. Handmade by Drishty in Bengaluru."),
    "CB-E13": ("Lavender",
        "Lavender amethyst and glass beads hang in graduated strands in these chandelier earrings. Handmade by Drishty in Bengaluru."),
    "CB-E14": ("Navy blue",
        "Deep navy-blue beads hang in parallel strands in these chandelier earrings. Handmade by Drishty in Bengaluru."),
    "CB-E15": ("Lavender",
        "Pale lavender beads hang in several strands with darker accents at the ends in these chandelier earrings. Handmade by Drishty in Bengaluru."),
    "CB-E16": ("Blue",
        "Blue glass beads hang in staggered strands from an open diamond-shaped frame in these chandelier earrings. Handmade by Drishty in Bengaluru."),
    "CB-E17": ("Lavender/Purple",
        "Pale lavender beads and deeper purple drops hang in graduated strands in these beaded earrings. Handmade by Drishty in Bengaluru."),
}

for p in CATALOG:
    p["display_color"], p["description"] = EARRING_DETAILS.get(p["code"], (p["color"], ""))
    p["slug"] = slugify(p["title"])
    p["path"] = f"jewellery/{p['slug']}/"
    if p.get("price_override"): p["price"] = p["price_override"]   # a piece the owners priced on its own
    elif p.get("type"): p["price"] = gp(p["type"], p["tier"]) or 0   # one price per type + material, from prices.json
    p["num"] = int(p["price"]) if str(p["price"]).isdigit() else 0
    p["stones"] = [s for s in STONES if any(m in p["material"].lower() for m in s["match"])]
    if p["code"] == "CB-B07": p["path"] = "morse-code-bracelet/"  # the signature piece has its own page
    if p["plabel"] and p["num"]: p["price_text"] = f"From {rupee(p['num'])}"
    elif p["num"]: p["price_text"] = rupee(p["num"])
    else: p["price_text"] = "Price on request"
priced = [p["num"] for p in CATALOG if p["num"]]
PRICE_MIN, PRICE_MAX = min(priced), max(priced)
def cat_range(cat):
    ns = [p["num"] for p in CATALOG if p["cat"] == cat and p["num"]]
    return f"{rupee(min(ns))}–{rupee(max(ns))}" if ns else "priced on request"
STONE_NAMES = sorted({s["n"] for p in CATALOG for s in p["stones"]})

ONE_PARAGRAPH = (f"Colorblot is a small handmade jewellery brand from {SITE['city']} (Bangalore), India, run by Drishty, who makes every piece, "
    f"and Aklank. It makes stone and bead jewellery — necklaces, earrings and bracelets in amethyst, freshwater pearl, turquoise, "
    f"garnet, citrine, rose quartz and more — priced from about {rupee(PRICE_MIN)} to {rupee(PRICE_MAX)}, along with personalised "
    f"Morse code bracelets and chenille wire flower bouquets that never wilt. Orders are placed on the website, paid by UPI and shipped across India.")

class Page:
    def __init__(self, path): self.path = path  # "" for home, "jewellery/" etc.
    def href(self, target):
        """link from this page to another site path"""
        if target.startswith(("http", "#", "mailto:")): return target
        if not PREVIEW: return "/" + target
        depth = self.path.count("/")
        rel = "../" * depth + target
        if rel == "" or rel.endswith("/"): rel += "index.html"
        return rel
    def asset(self, a):
        if not PREVIEW: return "/" + a
        return "../" * self.path.count("/") + a

def absu(path): return BASE + "/" + path
def img_abs(a): return BASE + "/" + a

def wa_link(msg, label, kind, cls="btn btn-wa", extra=""):
    full = msg + "\n\n(via colorblot.store)"
    href = f"https://wa.me/{WA}?text=" + urllib.parse.quote(full)
    icon = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M.057 24l1.687-6.163a11.867 11.867 0 01-1.587-5.945C.16 5.335 5.495 0 12.05 0a11.82 11.82 0 018.413 3.488 11.82 11.82 0 013.48 8.414c-.003 6.557-5.338 11.892-11.893 11.892a11.9 11.9 0 01-5.688-1.448L.057 24zm6.597-3.807c1.676.995 3.276 1.591 5.392 1.592 5.448 0 9.886-4.434 9.889-9.885.002-5.462-4.415-9.89-9.881-9.892-5.452 0-9.887 4.434-9.889 9.884a9.82 9.82 0 001.516 5.26l-.999 3.648 3.972-.607zm11.387-5.464c-.074-.124-.272-.198-.57-.347-.297-.149-1.758-.868-2.031-.967-.272-.099-.47-.149-.669.149-.198.297-.768.967-.941 1.165-.173.198-.347.223-.644.074-.297-.149-1.255-.462-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.297-.347.446-.52.149-.174.198-.298.297-.496.099-.198.05-.372-.025-.521-.074-.148-.669-1.611-.916-2.206-.242-.579-.487-.5-.669-.51l-.57-.01c-.198 0-.52.074-.792.372s-1.04 1.016-1.04 2.479 1.065 2.876 1.213 3.074c.149.198 2.095 3.2 5.076 4.487.709.306 1.263.489 1.694.626.712.226 1.36.194 1.872.118.571-.085 1.758-.719 2.006-1.413.248-.695.248-1.29.173-1.414z"/></svg>'
    return f'<a class="{cls}" data-wa="{esc(msg)}" data-wa-kind="{kind}" href="{esc(href)}" target="_blank" rel="noopener" {extra}>{icon}{label}</a>'

def cart_btn(pg, item, label, go=False, cls="btn btn-primary"):
    """adds an item to the cart (site.js); go=True then opens the cart. item: {"k":"shop"|"flower","code":…} or {"k":"design","link":…}"""
    return f'<a class="{cls}" rel="nofollow" data-cart="{esc(json.dumps(item, ensure_ascii=False))}"{" data-cart-go" if go else ""} href="{pg.href("cart/")}">{label}</a>'

AC = ' aria-current="page"'
def swatch(c): return f'<span class="sw" style="background:{COLOR_HEX.get(c, "#b79cd0")}"></span>'

ORG_ID = BASE + "/#org"
# Google merchant-listing fields, built from site.json so they match /shipping-returns/
RETURN_POLICY = {"@type":"MerchantReturnPolicy","applicableCountry":"IN",
    "returnPolicyCategory":"https://schema.org/MerchantReturnNotPermitted",
    "url":BASE + "/shipping-returns/"}
# days, in one place for the product markup and the Google feed. Never 0 to make: nothing goes out the same day
MAKE_DAYS, TRANSIT_DAYS = (1, 4), (3, 7)   # usually 2 to make; 4 when beads have to be bought in
RUSH = f"In a hurry? Add Rush for {rupee(next(e['price'] for e in CUSTOM['extras'] if e['k'] == 'rush'))} in the cart. We promise to make your order within 48 hours, and we send it faster."
def ship_fee(num): return 0 if float(num) > SITE.get("free_shipping_over", 10**9) else SITE.get("shipping_fee", 150)
def shipping_ld(num): return {"@type":"OfferShippingDetails",
    "shippingRate":{"@type":"MonetaryAmount","value":ship_fee(num),"currency":"INR"},
    "shippingDestination":{"@type":"DefinedRegion","addressCountry":"IN"},
    "deliveryTime":{"@type":"ShippingDeliveryTime",
        "handlingTime":{"@type":"QuantitativeValue","minValue":MAKE_DAYS[0],"maxValue":MAKE_DAYS[1],"unitCode":"DAY"},
        "transitTime":{"@type":"QuantitativeValue","minValue":TRANSIT_DAYS[0],"maxValue":TRANSIT_DAYS[1],"unitCode":"DAY"}}}
def org_ld():
    d = {"@context":"https://schema.org","@type":["OnlineStore","JewelryStore"],"@id":ORG_ID,"name":SITE["name"],
      "url":BASE + "/","logo":absu("logo-mark.svg"),"image":img_abs(HERO_IMG),
      "description":ONE_PARAGRAPH,"slogan":SITE["tagline"],"foundingDate":SITE["founded"],
      "founder":[{"@type":"Person","name":"Drishty Vashishtha","alternateName":"Drishty","jobTitle":"Founder and maker","sameAs":[SITE["founder_linkedin"]] if SITE.get("founder_linkedin") else []},{"@type":"Person","name":"Aklank","jobTitle":"Co-founder"}],
      "address":{k: v for k, v in {"@type":"PostalAddress","streetAddress":SITE.get("locality_detail",""),"addressLocality":SITE["city"],"addressRegion":SITE["region"],"postalCode":SITE.get("postal_code",""),"addressCountry":SITE["country"]}.items() if v},
      "telephone":"+" + WA,
      "openingHoursSpecification":[{"@type":"OpeningHoursSpecification","dayOfWeek":h["days"],"opens":h["opens"],"closes":h["closes"]} for h in SITE.get("hours", [])],
      **({"hasMap":SITE["google_profile"]} if SITE.get("google_profile") else {}),
      **({"paymentAccepted":SITE["payment_methods"]} if SITE.get("payment_methods") else {}),
      "currenciesAccepted":"INR",
      "areaServed":{"@type":"Country","name":"India"},
      "contactPoint":{"@type":"ContactPoint","contactType":"sales","telephone":"+" + WA,"availableLanguage":["English","Hindi"],"url":f"https://wa.me/{WA}"},
      "sameAs":[f"https://instagram.com/{IG}"] + [SITE[k] for k in ("facebook","linkedin_company","google_profile") if SITE.get(k)],
      "hasMerchantReturnPolicy":RETURN_POLICY,
      "knowsAbout":["handmade jewellery","semi-precious stone jewellery","freshwater pearl jewellery","Morse code bracelets","chenille wire flowers","kids craft workshops"],
      "priceRange": f"{rupee(PRICE_MIN)}–{rupee(PRICE_MAX)}"}
    return d

def crumbs_ld(items):
    return {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":i+1,"name":n,"item":absu(p)} for i,(n,p) in enumerate(items)]}

def product_ld(p):
    d = {"@context":"https://schema.org","@type":"Product","@id":absu(p["path"]) + "#product","name":p["title"],"sku":p["code"],
         "url":absu(p["path"]),"image":[img_abs(i) for i in p["imgs"]] or [img_abs(p["thumb"])],
         "description":plain(product_desc(p)),"category":"Jewellery > " + {"Necklace":"Necklaces","Earrings":"Earrings","Bracelet":"Bracelets"}[p["cat"]],
         "material":p["material"],"color":GOOGLE_COLOR.get(p["code"], p["display_color"]),"brand":{"@type":"Brand","name":SITE["name"]},
         "manufacturer":{"@id":ORG_ID},
         "additionalProperty":[{"@type":"PropertyValue","name":"Made","value":"Handmade in Bengaluru, India"},
                               {"@type":"PropertyValue","name":"Availability","value":"Made to order; every piece is one of a kind"}]
                              + [{"@type":"PropertyValue","name":"Gemstone","value":st["n"]} for st in p["stones"]]}
    if p["num"]:
        d["offers"] = {"@type":"Offer","price":p["num"],"priceCurrency":"INR","url":absu(p["path"]),
            "availability":"https://schema.org/InStock",
            "itemCondition":"https://schema.org/NewCondition","seller":{"@id":ORG_ID},
            "shippingDetails":shipping_ld(p["num"]),"hasMerchantReturnPolicy":RETURN_POLICY}
    return d

def faq_ld(items):
    return {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[
        {"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":plain(a)}} for q,a in items]}

def plain(h): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", re.sub(r"</(?:p|li|h[1-6]|div|dd|dt)>|<br\s*/?>", " ", h)))).strip()

def product_desc(p):
    if p["description"]:
        return f"<p>{esc(p['description'])}</p>"
    kind = {"Necklace":"A handmade necklace","Earrings":"Handmade earrings","Bracelet":"A handmade bracelet"}[p["cat"]]
    if p.get("type") == "Necklace + earring set": kind = "A handmade necklace with matching earrings,"
    mat = p["material"].replace(" & ", " and ").replace(" / ", " and ")
    mat = re.sub(r"semi-precious$", "semi-precious stones", re.sub(r"semi-precious and", "semi-precious stones and", mat[0].lower() + mat[1:]))
    s = [f"<p>{kind} made with {esc(mat)}, strung by hand by Drishty in our {SITE['city']} studio.</p>"]
    if p["note"] in PUBLIC_NOTES: s.append(f"<p>{PUBLIC_NOTES[p['note']]}</p>")
    if p["stones"]:
        bits = [f"{st['n']} is traditionally associated with {st['mean'].lower()}" for st in p["stones"]]
        s.append("<p>" + "; ".join(bits) + ".</p>")
    s.append("<p>Because every piece is made by hand, yours may vary very slightly from the photos.</p>")
    return "".join(s)

def card(pg, p, h="h3"):
    alt = f"{p['title']} — handmade by Colorblot"
    badge = '<span class="badge">Favourite</span>' if p["featured"] else ""
    pr = f'<span class="dm">{p["price_text"]}</span>' if not p["num"] else p["price_text"]
    return f'''<article class="card">
  <div class="ph">{badge}<button class="fav" type="button" hidden data-fav="{p['code']}" data-title="{esc(p['title'])}" data-price="{esc(p['price_text'])}" data-thumb="{pg.asset(small(p['thumb']))}" aria-pressed="false" aria-label="Shortlist {esc(p['title'])}">♡</button>
  <img loading="lazy" width="900" height="900" {img_attrs(pg, p['thumb'], CARD_SIZES)} alt="{esc(alt)}"></div>
  <div class="body"><{h}><a class="cover" href="{pg.href(p['path'])}" aria-label="{esc(p['title'])}"></a>{esc(p['title'])}</{h}>
  <div class="mt">{esc(p['material'])}</div>
  <div class="pr">{pr}</div></div>
</article>'''

def grid(pg, items): return '<div class="grid">' + "".join(card(pg, p) for p in items) + "</div>"

def crumbs_html(pg, items):
    lis = "".join(f'<li><a href="{pg.href(p)}">{esc(n)}</a></li>' if i < len(items)-1 else f'<li aria-current="page">{esc(n)}</li>' for i,(n,p) in enumerate(items))
    return f'<nav class="crumbs wrap" aria-label="Breadcrumb"><ol>{lis}</ol></nav>'

def faq_html(items, pg):
    links = dict(design=pg.href("design-your-piece/"), morse=pg.href("morse-code-bracelet/"), stones=pg.href("stones/"),
                 flowers=pg.href("flowers/"), workshops=pg.href("workshops/"),
                 forhim=pg.href("gifts/for-husband/"), under500=pg.href("journal/jewellery-gifts-under-500/"),
                 gifts=pg.href("gifts/"), finder=pg.href("gift-finder/"))
    out = []
    for q,a in items:
        out.append(f'<details><summary>{esc(q)}</summary><div class="ans">{a.format(**links)}</div></details>')
    return '<div class="faq">' + "".join(out) + "</div>"

def fill_links(items):
    pg = Page("")
    links = dict(design=absu("design-your-piece/"), morse=absu("morse-code-bracelet/"), stones=absu("stones/"),
                 flowers=absu("flowers/"), workshops=absu("workshops/"),
                 forhim=absu("gifts/for-husband/"), under500=absu("journal/jewellery-gifts-under-500/"),
                 gifts=absu("gifts/"), finder=absu("gift-finder/"))
    return [(q, a.format(**links)) for q,a in items]

NAV = [("Jewellery","jewellery/"),("Stones","stones/"),("Morse bracelet","morse-code-bracelet/"),("Design yours","design-your-piece/"),
       ("Gift finder","gift-finder/"),("Flowers","flowers/"),("Workshops","workshops/"),("FAQ","faq/")]

def layout(pg, title, desc, body, palette="dusk", ld=(), og_img=None, scripts="", og_type="website"):
    canonical = absu(pg.path)
    nav = "".join(f'<a href="{pg.href(t)}"{AC if pg.path.startswith(t) else ""}>{n}</a>' for n,t in NAV)
    menu = "".join(f'<a href="{pg.href(t)}">{n}</a>' for n,t in [("Home","")] + NAV + [("About","about/")])
    ldtags = "".join(f'<script type="application/ld+json">{json.dumps(d, ensure_ascii=False)}</script>\n' for d in ld)
    an = SITE.get("analytics", {})
    analytics = ""
    if an.get("goatcounter_code"):
        analytics += f'<script data-goatcounter="https://{esc(an["goatcounter_code"])}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>\n'
    if an.get("cloudflare_beacon_token"):
        analytics += f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{{"token":"{esc(an["cloudflare_beacon_token"])}"}}\'></script>\n'
    ver = SITE.get("verification", {})
    verify = ""
    if ver.get("google"): verify += f'<meta name="google-site-verification" content="{esc(ver["google"])}">\n'
    if ver.get("bing"): verify += f'<meta name="msvalidate.01" content="{esc(ver["bing"])}">\n'
    if ver.get("openai"): verify += f'<meta name="business-profile-verification" content="{esc(ver["openai"])}">\n'  # ChatGPT Business Hub
    sl = f'''<button class="sl-pill" id="slPill" type="button">♡ Shortlist <span class="n" id="slN">0</span></button>
<div class="overlay" id="overlay"></div>
<aside class="drawer" id="drawer" aria-label="Your shortlist"><div class="dh"><h2 style="font-size:1.3rem">Your shortlist</h2><button class="x" id="slClose" type="button" aria-label="Close">×</button></div>
<div class="items" id="slItems"></div><div class="df"><button class="btn btn-primary" id="slCart" type="button" hidden>Add all to cart</button>{wa_link("Hi Colorblot!", "Ask about these on WhatsApp", "shortlist", cls="btn btn-ghost btn-wa-alt", extra='id="slSend"')}</div></aside>
<div class="toast" id="cartToast" role="status"><span id="cartToastText"></span> <a href="{pg.href('cart/')}">View cart</a></div>'''
    return f'''<!doctype html>
<html lang="en-IN" data-wa="{WA}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Colorblot">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{img_abs(og_img or HERO_IMG)}">
<meta property="og:locale" content="en_IN">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#2E2630">
<link rel="icon" href="{pg.asset('logo-mark.svg')}" type="image/svg+xml">
<link rel="icon" href="{pg.asset('favicon-32.png')}" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{pg.asset('apple-touch-icon.png')}">
<link rel="alternate" type="text/plain" title="LLM-readable summary" href="{pg.asset('llms.txt')}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Playfair+Display:ital,wght@0,700;1,700&display=swap">
<link rel="stylesheet" href="{pg.asset('static/site.css')}?v=11">
{verify}{ldtags}{analytics}</head>
<body data-palette="{palette}">
<a class="skip" href="#main">Skip to content</a>
<header class="bar"><div class="wrap">
  <a class="brand" href="{pg.href('')}"><img src="{pg.asset('logo-mark.svg')}" alt="" width="30" height="30">Colorblot</a>
  <nav class="nav" aria-label="Main">{nav}</nav>
  <a class="cart-link" href="{pg.href('cart/')}">Cart <span class="n" hidden>0</span></a>
  <details class="menu"><summary>Menu</summary><div class="menu-panel">{menu}</div></details>
</div></header>
<main id="main">
{body}
</main>
<footer class="site"><div class="wrap cols">
  <div><div class="fbrand"><img src="{pg.asset('logo-mark.svg')}" alt="" width="30" height="30">Colorblot</div>
    <p style="opacity:.85;margin-top:.7rem;max-width:36ch;font-size:.93rem">{esc(SITE['tagline'])} Handmade stone &amp; bead jewellery and chenille wire flowers from {SITE['city']}. Ships across India.</p></div>
  <div><h2>Shop</h2><a class="ln" href="{pg.href('jewellery/necklaces/')}">Necklaces</a><a class="ln" href="{pg.href('jewellery/earrings/')}">Earrings</a><a class="ln" href="{pg.href('jewellery/bracelets/')}">Bracelets</a><a class="ln" href="{pg.href('morse-code-bracelet/')}">Morse code bracelet</a><a class="ln" href="{pg.href('design-your-piece/')}">Design your piece</a></div>
  <div><h2>Explore</h2><a class="ln" href="{pg.href('journal/')}">Jewellery journal</a><a class="ln" href="{pg.href('stones/')}">Stones &amp; meanings</a><a class="ln" href="{pg.href('semi-precious-stone-jewellery/')}">Semi-precious stone jewellery</a><a class="ln" href="{pg.href('stones/buying-guide/')}">Real vs fake stones</a><a class="ln" href="{pg.href('custom-jewellery-bangalore/')}">Custom jewellery</a><a class="ln" href="{pg.href('matching-bracelets/')}">Matching bracelets</a><a class="ln" href="{pg.href('gifts/')}">Gift guide</a><a class="ln" href="{pg.href('valentines-gifts/')}">Valentine's gifts</a><a class="ln" href="{pg.href('gift-finder/')}">Gift finder</a><a class="ln" href="{pg.href('birthstones/')}">Birthstones by month</a><a class="ln" href="{pg.href('morse-code-translator/')}">Morse code translator</a><a class="ln" href="{pg.href('seen-on-instagram/')}">Seen on Instagram</a><a class="ln" href="{pg.href('flowers/')}">Chenille flowers</a><a class="ln" href="{pg.href('workshops/')}">Workshops</a><a class="ln" href="{pg.href('about/')}">About us</a><a class="ln" href="{pg.href('faq/')}">FAQ</a><a class="ln" href="{pg.href('shipping-returns/')}">Shipping &amp; returns</a></div>
  <div><h2>Talk to us</h2><a class="ln" href="https://wa.me/{WA}" data-wa="Hi Colorblot!" data-wa-kind="footer" target="_blank" rel="noopener">WhatsApp {esc(SITE['whatsapp_display'])}</a><a class="ln" href="https://instagram.com/{IG}" target="_blank" rel="noopener me">Instagram @{IG}</a>{('<a class="ln" href="' + SITE['facebook'] + '" target="_blank" rel="noopener me">Facebook</a>') if SITE.get('facebook') else ''}{('<a class="ln" href="' + SITE['linkedin_company'] + '" target="_blank" rel="noopener me">LinkedIn</a>') if SITE.get('linkedin_company') else ''}{('<a class="ln" href="' + SITE['google_review'] + '" target="_blank" rel="noopener">Review us on Google ★</a>') if SITE.get('google_review') else ''}<span class="ln" style="opacity:.8">{esc(SITE['drop_schedule'])}</span><span class="ln" style="opacity:.8">{SITE['city']}, {SITE['region']}, India</span></div>
</div><div class="wrap legal">© {datetime.date.today().year} Colorblot · Every piece made by hand.</div></footer>
{sl}
<script src="{pg.asset('static/site.js')}?v=5" defer></script>
{scripts}
</body>
</html>'''

written = []
def write(pg, html_text):
    out = os.path.join(DIST, pg.path, "index.html") if pg.path.endswith("/") or pg.path == "" else os.path.join(DIST, pg.path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(html_text)
    written.append(pg.path)

# ---------------------------------------------------------------- pages

def finder_scripts(pg):
    """design.js (headless) + finder.js and their data, for any page that shows the gift finder"""
    shop = [{"code":p["code"],"title":p["title"],"price":p["num"],"cat":p["cat"],"color":p["color"],"featured":bool(p.get("featured")),
             "thumb":pg.asset(p["thumb"]),"path":pg.href(p["path"])} for p in CATALOG if p["num"]]
    return (f'<script>{design_data(pg)}window.CB_HEADLESS=true;window.CB_SHOP={json.dumps(shop, ensure_ascii=False)};window.CB_DESIGNER={json.dumps(pg.href("design-your-piece/"))};window.CB_CART_URL={json.dumps(pg.href("cart/"))};</script>'
            f'<script src="{pg.asset("static/design.js")}?v=14" defer></script><script src="{pg.asset("static/finder.js")}?v=7" defer></script>')

def finder_widget(pg, inline=False):
    icon = re.search(r"(<svg.*?</svg>)", wa_link("x", "x", "x")).group(1)
    return (f'<div class="gf{" hf-quiz" if inline else ""}" id="gfQuiz"{" data-inline" if inline else ""}>'
            '<div class="gf-top"><button type="button" class="gf-back" id="gfBack" hidden>← Back</button><div class="gf-progress" id="gfProgress" aria-hidden="true"></div></div>'
            '<div class="gf-step" id="gfStep" aria-live="polite"><h2>Who is the gift for?</h2>'
            f'<p class="muted">Seven quick taps. Or <a href="{pg.href("jewellery/")}">browse the collection</a>.</p></div></div>'
            f'<template id="waIcon">{icon}</template>')

def latest_guides(n):
    from journal import GUIDES
    today_ist = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).date().isoformat()
    live = [g for g in GUIDES if (g[5] if len(g) > 5 else {}).get("publish", "") <= today_ist]
    live.sort(key=lambda g: (g[5] if len(g) > 5 else {}).get("publish", ""), reverse=True)
    return live[:n]

def live_guides():
    from journal import GUIDES
    today_ist = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).date().isoformat()
    return [g for g in GUIDES if (g[5] if len(g) > 5 else {}).get("publish", "") <= today_ist]

def guides_for(code):
    """journal guides (title, path) that feature this piece, so product pages link to them"""
    return [(g[1], "journal/" + g[0] + "/") for g in live_guides() if code in g[4]]

def trim_desc(text, n=155):
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0].rstrip(",;:—") + "…"

# Home page picks, in order: a mix of necklaces, earrings and bracelets with clear photos. A piece without a price is
# skipped, so the home page never sends a buyer to "Price on request".
HOME_HERO = ["CB-N01", "CB-E14", "CB-B07"]
HOME_PICKS = ["CB-N21", "CB-E18", "CB-N10", "CB-B06", "CB-N13", "CB-E13", "CB-N05", "CB-N08"]
HOME_SMALL = ["CB-B05", "CB-E12", "CB-E01", "CB-E11"]   # under ₹500

def gallery_thumbs(pg, imgs, title):
    return "".join(f'<button type="button" data-src="{pg.asset(i)}" data-srcset="{esc(re.search(r'srcset="([^"]*)"', img_attrs(pg, i, "x")).group(1) if "srcset" in img_attrs(pg, i, "x") else "")}" aria-current="{str(k==0).lower()}" aria-label="View photo {k+1}"><img src="{pg.asset(small(i))}" alt="{esc(title)}, photo {k+1}"></button>' for k,i in enumerate(imgs)) if len(imgs) > 1 else ""

def delivery_facts(pg):
    """how fast, how much, how good, what if it breaks: the four things a first-time buyer checks (all from site.json)"""
    fee, over = SITE["shipping_fee"], SITE["free_shipping_over"]
    rating = (f'<li><b>{SITE["google_rating"]} ★ on Google</b><a href="{SITE["google_profile"]}" target="_blank" rel="noopener">Read all {SITE["google_review_count"]} reviews</a></li>'
              if rating_text() and SITE.get("google_profile") else "")
    return (f'<ul class="promise"><li><b>Usually sent in 2 days</b><span>Reaches you in 3–7 working days</span></li>'
            f'<li><b>{rupee(fee)} shipping</b><span>Free on orders above {rupee(over)}</span></li>{rating}'
            f'<li><b>Damaged? Replaced free</b><a href="{pg.href("shipping-returns/")}">How it works</a></li></ul>')

def build_home():
    pg = Page("")
    by_code = {p["code"]: p for p in CATALOG}
    picks = [by_code[c] for c in HOME_PICKS if c in by_code and by_code[c]["num"]]
    hero = [by_code[c] for c in HOME_HERO if c in by_code and by_code[c]["num"]]
    under = [by_code[c] for c in HOME_SMALL if c in by_code and 0 < by_code[c]["num"] < 500]
    stones = [s for s in STONES if any(s in p["stones"] for p in CATALOG)][:6]
    stone_tiles = "".join(f'<a class="tile stone-tile" href="{pg.href("stones/"+s["k"]+"/")}"><span class="gem" style="background:{s["hex"]}"></span><div><h3>{s["n"]}</h3><div class="mean">{s["mean"]}</div></div></a>' for s in stones)
    hero_tiles = "".join(f'<a class="hs-tile" href="{pg.href(p["path"])}"><img {img_attrs(pg, p["thumb"], "(max-width: 860px) 62vw, 30vw" if i == 0 else "(max-width: 860px) 32vw, 16vw")} alt="{esc(p["title"])}, handmade by Colorblot" width="900" height="900"{' fetchpriority="high"' if i == 0 else ""}><span class="hs-tag">{esc(p["title"]) if i == 0 else p["cat"] if p["code"] != "CB-B07" else "Morse bracelet"} <b>{p["price_text"]}</b></span></a>' for i, p in enumerate(hero))
    kinds = [(label, "jewellery/" + slug + "/", by_code[code]) for label, slug, code in (("Necklaces", "necklaces", "CB-N02"), ("Earrings", "earrings", "CB-E15"), ("Bracelets", "bracelets", "CB-B04"))]
    kind_tiles = "".join(f'<a class="kind" href="{pg.href(path)}"><img loading="lazy" {img_attrs(pg, p["thumb"], "(max-width: 520px) 31vw, 360px")} alt="{label} handmade by Colorblot" width="900" height="900"><b>{label}</b><span>from {rupee(min(q["num"] for q in CATALOG if q["cat"] == p["cat"] and q["num"]))}</span></a>' for label, path, p in kinds)
    guides = latest_guides(3)
    guide_tiles = "".join(f'<a class="tile" href="{pg.href("journal/" + g[0] + "/")}"><span class="k">Journal</span><h3>{esc(g[1])}</h3><p>{esc(g[2][:150].rsplit(" ", 1)[0])}…</p></a>' for g in guides)
    gift_chips = "".join(f'<a class="chip" href="{pg.href("gifts/" + g["slug"] + "/")}">For {esc(g["short"].lower())}</a>' for g in GIFT_PAGES)
    body = f'''
<div class="hero hero-shop wrap"><div class="hs-grid">
  <div class="hs-copy">
    <span class="eyebrow">Made by hand in {SITE['city']}</span>
    <h1>Stone, pearl and glass jewellery, strung by hand</h1>
    <p class="lede">Drishty makes every piece to order, from {rupee(PRICE_MIN)}. Choose one below, have it made in your stone and size, or put your word on a <a href="{pg.href('morse-code-bracelet/')}">Morse code bracelet</a>.</p>
    <div class="cta"><a class="btn btn-primary" href="{pg.href('jewellery/')}">Shop all {len(CATALOG)} pieces</a><a class="btn btn-ghost" href="#gfTop">Find a gift</a></div>
  </div>
  <div class="hs-art">{hero_tiles}</div>
</div>
{delivery_facts(pg)}
</div>

<section class="wrap home-shop" aria-labelledby="pieces">
  <div class="kinds">{kind_tiles}</div>
  <div class="sec-head"><div><h2 id="pieces">Pieces we'd start with</h2></div>
  <a class="more" href="{pg.href('jewellery/')}">See all {len(CATALOG)} pieces →</a></div>
  {grid(pg, picks)}
</section>

<section class="wrap"><div class="band hero-morse">
  <div><span class="eyebrow">Our signature piece</span><h2>A bracelet that secretly says something</h2>
  <p>It spells a word in Morse code: a name, “MAA”, a date, an inside joke. Only you two know what it says.</p>
  <div class="morse-demo" aria-label="LOVE in Morse code">{morse_demo("LOVE")}</div>
  <div class="facts"><span><b>{_R(MORSE_FROM)}</b>in glass beads</span><span><b>{_R(MORSE_STONE)}</b>in natural stone</span><span><b>{_R(MORSE_PEARL)}</b>in freshwater pearl</span></div>
  <div class="cta"><a class="btn btn-primary" href="{pg.href('morse-code-bracelet/')}">Personalise a bracelet</a><a class="btn btn-ghost" href="{pg.href('morse-code-translator/')}">See your word in Morse</a></div></div>
  <img class="bimg" loading="lazy" {img_attrs(pg, MORSE_IMG, "(max-width: 800px) 100vw, 45vw")} alt="Colorblot Morse code bracelet spelling a word in beads, handmade in Bengaluru" width="788" height="985">
</div></section>

{coll_band(pg)}


{testimonials_html(pg, 4)}
<section class="wrap" aria-labelledby="gfh"><div class="hero-finder" id="gfTop"><div class="hf-grid">
  <div class="hf-copy"><span class="eyebrow">Gift finder</span><h2 id="gfh">Buying for someone else?</h2>
  <p class="lede">Tell us who it's for, and we'll suggest three pieces Drishty can make for them, each with a picture and the price.</p>
  <p class="mo-help">Want their name, birthstone or a secret word on it? See <a class="mo-ask" href="{pg.href('custom-jewellery-bangalore/')}">custom handmade jewellery gifts</a>.</p>
  <nav class="chips" aria-label="Gift ideas by person">{gift_chips}<a class="chip" href="{pg.href('birthstones/')}">Birthstones by month</a></nav></div>
  {finder_widget(pg, inline=True)}
</div>
<div id="gfResults" class="gf-results" hidden></div>
<noscript><p>Our gift finder needs JavaScript. You can <a href="{pg.href('jewellery/')}">browse the collection</a> or {wa_link("Hi Colorblot! I'm looking for a gift. Can you help me choose?", "ask us on WhatsApp", "home-help", cls="")}.</p></noscript>
</div></section>

<section class="wrap" aria-labelledby="u5"><div class="sec-head"><div><h2 id="u5">Small gifts under ₹500</h2></div><a class="more" href="{pg.href('gifts/')}">Shop gifts by budget →</a></div>
{grid(pg, under)}</section>

<section class="wrap" aria-labelledby="st">
  <div class="sec-head"><div><span class="eyebrow">What the stones mean</span><h2 id="st">Choose a stone with a story</h2>
  <p>The traditional meanings people have given each stone — a gentle way to choose a piece, or a gift, with a little more intention.</p></div>
  <a class="more" href="{pg.href('stones/')}">All stones →</a></div>
  <div class="tiles">{stone_tiles}</div>
</section>

<section class="wrap" aria-labelledby="more">
  <h2 id="more" class="eyebrow" style="font-family:var(--body);margin-bottom:1rem">More from the studio</h2>
  <div class="tiles">
    <a class="tile" href="{pg.href('flowers/')}"><span class="k">Where we began</span><h3>Chenille Blooms</h3><p>Handmade flowers that never wilt — bouquets, bridal and single stems.</p></a>
    <a class="tile" href="{pg.href('workshops/')}"><span class="k">Workshops</span><h3>Kids' flower workshop</h3><p>Ages 8–18, {_R(WORKSHOP)} with all materials. Bengaluru.</p></a>
    <a class="tile" href="{pg.href('gifts/')}"><span class="k">Gifting</span><h3>Gift guide</h3><p>By budget and by occasion — anniversaries, birthdays, mothers, festive.</p></a>
    <a class="tile" href="{pg.href('about/')}"><span class="k">Our story</span><h3>Two people, one little studio</h3><p>How a few pieces Drishty made for herself became Colorblot.</p></a>
  </div>
</section>
{f'<section class="wrap" aria-labelledby="jr"><div class="sec-head"><div><span class="eyebrow">From the journal</span><h2 id="jr">Guides and gift ideas</h2></div><a class="more" href="{pg.href("journal/")}">All guides →</a></div><div class="tiles">{guide_tiles}</div></section>' if guides else ""}

<section class="wrap" aria-labelledby="in1">
  <div class="band" style="grid-template-columns:1fr"><div class="prose">
    <span class="eyebrow">Colorblot in one paragraph</span><h2 id="in1" style="margin-top:.4rem">Who we are</h2>
    <p style="margin-top:.8rem">{ONE_PARAGRAPH}</p>
    <div class="cta">{wa_link("Hi Colorblot! I'd like to ask about your jewellery.", "Chat with us on WhatsApp", "home")}</div>
  </div></div>
</section>'''
    ld = [org_ld(), {"@context":"https://schema.org","@type":"WebSite","@id":BASE+"/#site","name":"Colorblot","url":BASE+"/","publisher":{"@id":ORG_ID},"inLanguage":"en-IN"}]
    write(pg, layout(pg, "Handmade stone jewellery & Morse code bracelets | Colorblot",
        f"Handmade stone, pearl and Morse code jewellery from Bengaluru (Bangalore), {rupee(PRICE_MIN)}–{rupee(PRICE_MAX)}, usually sent in 2 days, shipped across India. Order online, pay by UPI.", body, "plum", ld, og_img=MORSE_IMG, scripts=finder_scripts(pg)))

def morse_demo(word):
    MORSE = {"L":".-..","O":"---","V":"...-","E":".","M":"--","A":".-"}
    return "".join('<span class="ch">' + "".join('<span class="d"></span>' if m=="." else '<span class="dash"></span>' for m in MORSE[c]) + f'<span class="lbl">{c}</span></span>' for c in word)

# ---- the couple pair (CB-B13): the "You & Me" design from VALENTINES sold as a product of its own. It isn't in catalog.js because
# the cart has to ask for two words and two wrist sizes, which only designs do. Until there is a photo at src/img/CB-B13.jpg the page
# shows the designer's drawing and says so, and the shopping feeds leave it out: Google doesn't accept drawings as product images.
COUPLE = dict(code="CB-B13", title="Matching Couple Bracelets", path="jewellery/matching-couple-bracelets/", material="Rose quartz, tiger's eye, stainless steel chain")
COUPLE_PHOTO = "img/CB-B13.jpg" if os.path.exists(os.path.join(SRC, "img/CB-B13.jpg")) else None

def couple_design():
    d = IDEAS.get("designs", {}).get("v-youme")
    if not d: warnings.append("no drawing for the couple pair, so its page and card are left out")
    return d

def couple_pic(d):
    """the photo, or the two bracelets cut out of the designer's drawing and saved as an image"""
    if COUPLE_PHOTO: return COUPLE_PHOTO
    out = "img/couple-pair-drawing.svg"
    svg = d["svg"].replace('viewBox="0 0 880 1310" width="880" height="1310"', 'viewBox="0 235 880 700" width="880" height="700"', 1)
    os.makedirs(os.path.join(DIST, "img"), exist_ok=True)
    open(os.path.join(DIST, out), "w").write(svg)
    return out

def couple_card(pg):
    d = couple_design()
    if not d: return ""
    return f'''<article class="card">
  <div class="ph"><img loading="lazy" class="{"" if COUPLE_PHOTO else "drawn"}" width="880" height="700" src="{pg.asset(couple_pic(d))}" alt="{"" if COUPLE_PHOTO else "Drawing of "}two matching bracelets that say YOU and ME in Morse code"></div>
  <div class="body"><h3><a class="cover" href="{pg.href(COUPLE["path"])}" aria-label="{COUPLE["title"]}"></a>{COUPLE["title"]}</h3>
  <div class="mt">Your words in Morse code, one bracelet each</div>
  <div class="pr">{rupee(d["price"])} <small>for both</small></div></div>
</article>'''

def build_couple():
    d = couple_design()
    if not d: return
    pg = Page(COUPLE["path"]); price = d["price"]; pic = couple_pic(d)
    if price != morse_pair(MORSE_STONE): warnings.append(f"the couple pair is {price} but a natural-stone Morse pair is {morse_pair(MORSE_STONE)}")
    box = next(e["price"] for e in CUSTOM["extras"] if e["k"] == "box")
    crumbs = [("Home",""),("Jewellery","jewellery/"),("Bracelets","jewellery/bracelets/"),(COUPLE["title"], COUPLE["path"])]
    order = lambda label, go, cls="btn btn-primary": cart_btn(pg, {"k": "design", "link": d["link"], "title": COUPLE["title"]}, label, go=go, cls=cls)
    fee = 0 if price > SITE["free_shipping_over"] else SITE["shipping_fee"]
    faqs = [("Is the price for one bracelet or both?", f"For both. The pair is {rupee(price)}" + (f" plus {rupee(fee)} shipping, so {rupee(price + fee)} delivered anywhere in India." if fee else ", with free shipping anywhere in India.") + f" You can also pick it up free in {SITE['area']}, Bengaluru."),
            ("Can we use our own words?", "Yes. Tap “Order now” and type a word for each bracelet in the cart: your names, a nickname, or a date like 1402. Short words sit best. The two can say the same thing or different things."),
            ("How do we choose the sizes?", "Set each wrist size in the cart. Wrap a strip of paper round the wrist and measure it. Most women are 15 to 17 cm and most men 18 to 20 cm."),
            ("Can we change the stones or the colour?", f"Yes. <a href=\"{{design}}{esc(d['link'])}\">Open this pair in the designer</a> to pick another stone for each bracelet, or a silver or gold finish. The price updates as you choose."),
            ("Do they have to be for a man and a woman?", "No. They're for any two people. Choose the words, stones and sizes that fit you both."),
            ("How long will they take?", f"{SITE['making_time']} {SITE['shipping_time']}"),
            ("Can you gift wrap them?", f"Yes. A gift box with a handwritten note is {rupee(box)}. Add it in the cart.")]
    alt = "Matching couple bracelets with rose quartz and tiger's eye, handmade by Colorblot"
    main = (f'<img class="main" {img_attrs(pg, pic, "(max-width: 800px) 100vw, 50vw")} fetchpriority="high" alt="{alt}" width="900" height="900">' if COUPLE_PHOTO else
            f'<figure class="drawn-fig"><img src="{pg.asset(pic)}" fetchpriority="high" alt="Drawing of the pair: rose quartz with YOU in Morse code, tiger\'s eye with ME" width="880" height="700"><figcaption>Our drawing of the pair. We make yours by hand, in your words and sizes.</figcaption></figure>')
    code = "".join(f'<li><b>{w}</b><span aria-hidden="true">{to_morse(w)}</span></li>' for w in ("YOU", "ME"))
    others = [p for p in CATALOG if p["cat"] == "Bracelet" and p["num"]][:4]
    body = crumbs_html(pg, crumbs) + f'''
<div class="wrap pdp">
  <div class="gallery">{main}</div>
  <div class="pinfo">
    <span class="code">{COUPLE["code"]} · A pair of bracelets</span>
    <h1>{COUPLE["title"]}</h1>
    <div class="price">{rupee(price)} <small>for both</small></div>
    {ship_line(price)}
    <div class="cta">{order("Order now", True)}{order("Add to cart", False, "btn btn-ghost")}</div>
    <p class="mo-help">Set your own words and both wrist sizes in the cart, then pay by UPI. Questions first? {wa_link("Hi Colorblot! I have a question about the Matching Couple Bracelets (CB-B13): ", "Ask us on WhatsApp", "product-question", cls="mo-ask")}</p>
    {delivery_facts(pg)}
    <div class="desc"><p>Two bracelets, one word each. Hers says YOU in rose quartz, his says ME in tiger's eye. Everyone else sees a pretty bracelet, and only the two of you can read it.</p>
    <p>Or make them say your names, a nickname or the day you met. Each one is strung by hand by Drishty and sized for the person wearing it.</p></div>
    <ul class="val-words">{code}</ul>
    <p class="mo-help">Small bead for a dot, tube for a dash, a stone between letters. <a class="mo-ask" href="{pg.href("morse-code-translator/")}">See your word in Morse code</a></p>
    <figure class="drawn-fig real"><img loading="lazy" {img_attrs(pg, MORSE_IMG, "(max-width: 800px) 100vw, 50vw")} alt="Colorblot bracelets worn on a wrist" width="788" height="1400"><figcaption>A photo of other bracelets we've made, to show the beads up close.</figcaption></figure>
    <table class="spec"><tbody>
      <tr><th>Piece code</th><td>{COUPLE["code"]}</td></tr>
      <tr><th>You get</th><td>Two bracelets, each made to its wearer's wrist size</td></tr>
      <tr><th>Stones</th><td><a href="{pg.href("stones/rose-quartz/")}">Rose quartz</a> on one, <a href="{pg.href("stones/tigers-eye/")}">tiger's eye</a> on the other</td></tr>
      <tr><th>Chain</th><td>Stainless steel, gold-tone finish</td></tr>
      <tr><th>Price</th><td>{rupee(price)} for both</td></tr>
      <tr><th>Made</th><td>To order, by hand, by Drishty, in {SITE['city']}</td></tr>
      <tr><th>Delivery</th><td>{esc(SITE['shipping_time'])}</td></tr>
    </tbody></table>
    <div class="note">Want other stones or a silver finish? <a href="{esc(pg.href("design-your-piece/") + d["link"])}">Change this pair in the designer</a>, or see <a href="{pg.href("matching-bracelets/")}">prices for glass, pearl and sets of three</a>.</div>
  </div>
</div>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Good to know</h2>{faq_html(faqs, pg)}</section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">You may also like</span><h2>More bracelets</h2></div></div>{grid(pg, others)}</section>'''
    prod = {"@context":"https://schema.org","@type":"Product","@id":absu(pg.path) + "#product","name":COUPLE["title"] + " in Morse Code (Pair)","sku":COUPLE["code"],"url":absu(pg.path),
            **({"image":[img_abs(COUPLE_PHOTO)]} if COUPLE_PHOTO else {}),
            "description":COUPLE_DESC,"category":"Jewellery > Bracelets","material":COUPLE["material"],
            "brand":{"@type":"Brand","name":SITE["name"]},"manufacturer":{"@id":ORG_ID},
            "offers":{"@type":"Offer","price":price,"priceCurrency":"INR","url":absu(pg.path),"availability":"https://schema.org/InStock","itemCondition":"https://schema.org/NewCondition",
                      "seller":{"@id":ORG_ID},"shippingDetails":shipping_ld(price),"hasMerchantReturnPolicy":RETURN_POLICY}}
    write(pg, layout(pg, f"Matching couple bracelets, handmade Morse code pair, {rupee(price)} | Colorblot",
        f"Handmade matching bracelets for couples: rose quartz and tiger's eye, each with a secret word in Morse code. {rupee(price)} for both. Ships across India.",
        body, "plum", [prod, crumbs_ld(crumbs), faq_ld(fill_links(faqs))], og_img=COUPLE_PHOTO or MORSE_IMG, og_type="product"))

COUPLE_DESC = ("Two handmade matching bracelets for a couple, one in rose quartz and one in tiger's eye, on gold-tone stainless steel chains. Each spells a word in Morse code: "
               "YOU and ME, or your own names or date. Each is made to its wearer's wrist size. The price is for both bracelets.")

def shop_grid(pg, items):
    """the shop's grid, with the couple pair a few pieces in: it's a drawing for now, so real photos come first"""
    at = min(6, len(items)) if any(p["cat"] == "Bracelet" for p in items) else len(items)
    return '<div class="grid">' + "".join(card(pg, p) for p in items[:at]) + (couple_card(pg) if at < len(items) else "") + "".join(card(pg, p) for p in items[at:]) + "</div>"

# The styles people search for inside each category. A piece goes in the first section whose test it passes (the last one takes the rest);
# "style" on a piece in catalog.js picks its section by id instead.
SHOP_SECTIONS = {
 "Earrings": [
  dict(id="chandelier", name="Chandelier earrings", test=lambda p: p["type"] == "Chandelier earrings" and "hoop" not in p["title"].lower(),
       text="Three or more strands of beads hang from a bar or a filigree frame, so they move as you do. Good with a sari, a kurta or a plain dress."),
  dict(id="hoop", name="Beaded hoop earrings", test=lambda p: "hoop" in p["title"].lower(), text="Hoops with beads, fringe or coins hung by hand."),
  dict(id="pearl", name="Pearl earrings", test=lambda p: p["tier"] == "Pearl", text="Freshwater and baroque pearls. No two pearls have the same shape, so each pair is matched by eye."),
  dict(id="drop", name="Drop earrings", test=lambda p: True, text="Small, light drops for work and every day, and easy gifts under ₹500.")],
 "Necklace": [
  dict(id="sets", name="Necklace and earring sets", test=lambda p: p["type"] == "Necklace + earring set", text="Handmade jewellery sets: a necklace with earrings made to match. The price is for the set."),
  dict(id="lariat", name="Lariat necklaces", test=lambda p: "lariat" in p.get("tags", []), text="One line of beads drops from the front in a Y shape. It suits V-necks, open shirts and sari blouses.",
       more=("jewellery/lariat-necklaces/", "All lariats and how to measure one")),
  dict(id="statement", name="Statement necklaces", test=lambda p: p["type"] == "Statement / fringe necklace", text="Fringes of beads and pearls for weddings, festivals and family functions."),
  dict(id="layered", name="Layered and multi-strand necklaces", test=lambda p: re.search("strand|layer", p["title"].lower()), text="Two or three strands in one necklace, so the layering is done for you."),
  dict(id="beaded", name="Beaded necklaces", test=lambda p: True, text="Single strands of beads, long or with a pendant.")],
 "Bracelet": [
  dict(id="stone", name="Stone bracelets and stacks", test=lambda p: p["tier"] == "Gemstone", text="Natural stone beads, as one bracelet or a stack to wear together."),
  dict(id="personalised", name="Personalised and couple bracelets", test=lambda p: p["code"] == "CB-B07", text="A name, a word or a date in Morse code, or a pair with a different word on each.",
       more=("matching-bracelets/", "More matching bracelets")),
  dict(id="pearl", name="Pearl bracelets", test=lambda p: p["tier"] == "Pearl", text="Freshwater pearls, strung by hand."),
  dict(id="beaded", name="Beaded bracelets", test=lambda p: True, text="Crystal glass and seed beads, from single strands to stacks.")]}

def shop_section(p):
    secs = SHOP_SECTIONS[p["cat"]]
    return next((s for s in secs if s["id"] == p.get("style")), None) or next(s for s in secs if s["test"](p))

def price_span(items):
    ns = [p["num"] for p in items if p["num"]]
    return "" if not ns else rupee(ns[0]) if min(ns) == max(ns) else f"{rupee(min(ns))}–{rupee(max(ns))}"

def cat_stones(items):   # the stones in these pieces, the most used first
    n = {}
    for p in items:
        for s in p["stones"]: n[s["k"]] = n.get(s["k"], 0) + 1
    return sorted((s for s in STONES if s["k"] in n), key=lambda s: -n[s["k"]])

def cat_faqs(key):
    one = {"Earrings": "a pair", "Necklace": "a necklace", "Bracelet": "a bracelet"}[key]
    many = {"Earrings": "earrings", "Necklace": "necklaces", "Bracelet": "bracelets"}[key]
    items = [p for p in CATALOG if p["cat"] == key]
    by = [(s["name"], price_span([p for p in items if shop_section(p) is s])) for s in SHOP_SECTIONS[key]]
    out = [(f"How much do your handmade {many} cost?", "; ".join(f"{n[0] + n[1:].lower()} are {r}" for n, r in by if r) + f". {SITE['shipping_cost']}")]
    if key == "Earrings":
        out.append(("Can you make earrings to match a necklace or an outfit?", "Yes. Send us a photo or the colours on WhatsApp, or <a href=\"{design}\">design a pair</a> and see the price as you go."))
    if key == "Necklace":
        out.append(("Can I choose the length of the necklace?", "Yes, every necklace is made to order. Tell us the length you want in the note when you order, or send a photo of one that sits well on you."))
    if key == "Bracelet":
        out.append(("How do I choose a bracelet size?", "Measure your wrist with a tape or a strip of paper. Most women are 15–17 cm, most men 18–20 cm and children 11–14 cm. If you aren't sure, pick \"Not sure\" in the cart and we'll message you before we make it."))
        out.append(("Can I put a name or a date on a bracelet?", "Yes, in Morse code beads or letter beads. Try your word on the <a href=\"{morse}\">Morse code bracelet</a>."))
    out.append((f"Can I order {one} in another stone or colour?", "Yes. Write it in the note for that piece in the cart, or <a href=\"{design}\">design your own</a>. A different stone can change the price."))
    return out

SHOP_HEAD = {
 None: ("Handmade jewellery online: necklaces, earrings, bracelets | Colorblot", "{n} handmade necklaces, earrings and bracelets in natural stones, freshwater pearl and glass, {r}. Each piece is made to order and ships across India."),
 "Necklace": ("Handmade necklaces: lariat, statement, layered & sets | Colorblot", "{n} handmade necklaces, {r}: lariats, statement and layered necklaces, and necklace and earring sets in natural stone, pearl and glass. Ships across India."),
 "Earrings": ("Handmade earrings: chandelier, drop, hoop & pearl | Colorblot", "{n} pairs of handmade earrings, {r}: beaded chandelier earrings, drops, hoops and freshwater pearls. Made to order, ships across India."),
 "Bracelet": ("Handmade bracelets: stone, pearl, beaded & personalised | Colorblot", "{n} handmade bracelets, {r}: natural stone, pearl and beaded bracelets, stacks, couple pairs and Morse code names. Made to your wrist size.")}

def build_shop():
    for key, slug, label, h1 in [(None, "", "All", "Handmade jewellery")] + [(c[0], c[1], c[2], c[3]) for c in CATS]:
        path = "jewellery/" + (slug + "/" if slug else "")
        pg = Page(path)
        items = sorted((p for p in CATALOG if key is None or p["cat"] == key), key=lambda p: not p["num"])   # priced pieces first
        chips = f'<a class="chip" href="{pg.href("jewellery/")}"{AC if not slug else ""}>All</a>' + "".join(
            f'<a class="chip" href="{pg.href("jewellery/"+c[1]+"/")}"{AC if slug==c[1] else ""}>{c[2]}</a>' for c in CATS) + "".join(
            f'<a class="chip" href="{pg.href(coll_path(c))}">{c["name"].replace(" collection","")}</a>' for c in LIVE_COLLS if in_season(c))
        rng, stones = price_span(items), cat_stones(items)
        crumbs = [("Home",""),("Jewellery","jewellery/")] + ([(label, path)] if slug else [])
        own = f'<p class="muted" style="margin-top:1.6rem;font-size:.92rem">Don\'t see quite what you want? <a href="{pg.href("design-your-piece/")}">Design your own piece</a> — choose the stone, style and clasp.</p>'
        ld = []
        if key is None:
            lede = f"{len(items)} pieces strung by hand in {SITE['city']} — necklaces, earrings and bracelets in natural stones, freshwater pearls and glass. {rng}."
            main = shop_grid(pg, items) + own + "</section>"
            styles = [(c[1], s) for c in CATS for s in SHOP_SECTIONS[c[0]]]
            main += '<section class="wrap"><h2 class="shop-h">Shop by style</h2><p class="links-row">' + " ".join(f'<a href="{pg.href("jewellery/" + cs + "/")}#{s["id"]}">{esc(s["name"])}</a>' for cs, s in styles) + "</p></section>"
        else:
            groups = [(s, [p for p in items if shop_section(p) is s]) for s in SHOP_SECTIONS[key]]
            groups = [(s, ps) for s, ps in groups if ps]
            names = [s["n"].lower() for s in stones[:4]]
            lede = {"Necklace": "Lariats, statement pieces, layers and sets", "Earrings": "Chandeliers, hoops, pearls and small drops", "Bracelet": "Stone stacks, pearls, seed beads and words in Morse code"}[key]
            lede += f", made to order in {', '.join(names[:-1])}, {names[-1]} and glass. {len(items)} designs, {rng}."
            main = f'<nav class="links-row" aria-label="Styles on this page">' + " ".join(f'<a href="#{s["id"]}">{esc(s["name"])}</a>' for s, _ in groups) + "</nav></section>"
            for s, ps in groups:
                more = f'<a class="more" href="{pg.href(s["more"][0])}">{esc(s["more"][1])} →</a>' if s.get("more") else ""
                cards = "".join(card(pg, p) for p in ps) + (couple_card(pg) if s["id"] == "personalised" else "")
                main += f'<section class="wrap shop-sec" id="{s["id"]}"><div class="sec-head"><div><h2>{esc(s["name"])}</h2><p>{esc(s["text"])} {price_span(ps)}.</p></div>{more}</div><div class="grid">{cards}</div></section>'
            faqs = cat_faqs(key)
            main += f'<section class="wrap">{own}<h2 class="shop-h">Shop by stone</h2><p class="links-row">' + " ".join(f'<a href="{pg.href("stones/" + s["k"] + "/")}">{esc(s["n"])}</a>' for s in stones) + f'</p></section><section class="wrap"><h2 class="shop-h">Questions</h2>{faq_html(faqs, pg)}</section>'
            items = [p for _, ps in groups for p in ps]
            ld.append(faq_ld(fill_links(faqs)))
        body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Shop</span><h1>{h1}</h1><p class="lede">{lede}</p></div>
<section class="wrap" style="padding-top:.5rem"><nav class="chips" aria-label="Categories">{chips}</nav>{main}'''
        ld = [crumbs_ld(crumbs), {"@context":"https://schema.org","@type":"CollectionPage","name":h1 + " — Colorblot","url":absu(path),
              "isPartOf":{"@id":BASE+"/#site"},"about":{"@id":ORG_ID},
              "mainEntity":{"@type":"ItemList","numberOfItems":len(items),"itemListElement":[{"@type":"ListItem","position":i+1,"url":absu(p["path"]),"name":p["title"]} for i,p in enumerate(items)]}}] + ld
        title, sdesc = SHOP_HEAD[key]
        write(pg, layout(pg, title, sdesc.format(n=len(items), r=rng), body, "dusk", ld))

def coll_band(pg):
    out = ""
    for c in LIVE_COLLS:
        if not in_season(c): continue
        items = coll_items(c)
        out += f'''<section class="wrap"><div class="band" data-palette="{c['palette']}">
  <div><span class="eyebrow">{esc(c['eyebrow'])}</span><h2>{esc(c['name'])}</h2><p>{esc(c['lede'])}</p>
  <div class="cta"><a class="btn btn-primary" href="{pg.href(coll_path(c))}">{c.get("cta") or f"See all {len(items)} pieces"}</a></div></div>
  <img class="bimg" {img_attrs(pg, c.get("band_img") or (items[0]["imgs"] or [items[0]["thumb"]])[0], "(max-width: 800px) 100vw, 45vw")} alt="{esc(c.get('band_alt') or items[0]['title'] + ' — ' + c['name'] + ' by Colorblot')}" loading="lazy">
</div></section>'''
    return out

def build_collections():
    for c in LIVE_COLLS:
        if c.get("path"): continue   # has its own page
        path = coll_path(c)
        pg = Page(path); items = coll_items(c); faqs = []
        crumbs = [("Home",""),("Jewellery","jewellery/"),(c["name"], path)]
        nums = [p["num"] for p in items if p["num"]]
        rng = f" Listed designs cost {rupee(min(nums))}–{rupee(max(nums))}." if nums else ""
        fit = ""
        if c["tag"] == "lariat":
            fit = f'<div class="reading"><h2>Where will the drop sit?</h2><p>Lay a necklace you like flat and measure the part that goes around your neck. Then measure from the front junction to the tip of the drop. Send us both lengths with the piece code so we can discuss the fit before making yours.</p><a href="{pg.href("journal/how-to-wear-lariat-necklace/")}">See how to wear a lariat with three necklines</a></div>'
            span = lambda tier: price_span([p for p in items if p["tier"] == tier])
            faqs = [("What is a lariat necklace?", "A necklace that hangs in a Y shape: one line of beads or chain drops from the front. The classic kind has no clasp and loops through itself. Many of ours close at the front with a ring and bar."),
                    ("Is a lariat the same as a Y necklace?", "Nearly. Y necklace describes the shape, and a lariat is the best-known kind of Y necklace. Shops use both names."),
                    ("How much is a pearl lariat necklace?", f"Our freshwater pearl lariats are {span('Pearl')}. Lariats in natural stone are {span('Gemstone')} and in glass beads {span('Glass')}. {SITE['shipping_cost']}"),
                    ("Can I choose the length and the stone?", "Yes, each one is made to order. Send us the length around your neck and the length of the drop, or <a href=\"{design}\">design your own</a>.")]
            fit += f'<h2 class="shop-h">Questions</h2>{faq_html(faqs, pg)}'
        body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">{esc(c['eyebrow'])}</span><h1>{esc(c['h1'])}</h1><p class="lede">{esc(c['lede'])}{rng}</p></div>
{ig_section(pg, [x for x in IGPOSTS if x.get("season") == c["tag"]], "New this week on Instagram", "Pieces from the " + c["name"].lower() + " that are on Instagram before the shop. Order the ones in the shop, or ask us about the rest.")}
<section class="wrap" style="padding-top:.5rem">{grid(pg, items)}{fit}
<div class="cta">{wa_link("Hi Colorblot! I'd like something from the " + c['name'] + ". ", "Ask on WhatsApp", c['slug'])}<a class="btn btn-ghost" href="{pg.href('design-your-piece/')}">Design your own</a></div></section>'''
        ld = [crumbs_ld(crumbs), {"@context":"https://schema.org","@type":"CollectionPage","name":c["name"] + " — Colorblot","url":absu(path),
              "isPartOf":{"@id":BASE+"/#site"},"about":{"@id":ORG_ID},
              "mainEntity":{"@type":"ItemList","numberOfItems":len(items),"itemListElement":[{"@type":"ListItem","position":i+1,"url":absu(p["path"]),"name":p["title"]} for i,p in enumerate(items)]}}]
        if faqs: ld.append(faq_ld(fill_links(faqs)))
        write(pg, layout(pg, c.get("title") or f"{c['h1']} | Colorblot", c["desc"], body, c["palette"], ld, og_img=(items[0]["imgs"] or [items[0]["thumb"]])[0], scripts=IG_EMBED_JS if any(x.get("season") == c["tag"] for x in IGPOSTS) else ""))

# Instagram embeds load only as a card nears the screen, so a page with 50+ posts stays light.
IG_EMBED_JS = """<script>(function(){var q=[].slice.call(document.querySelectorAll('.ig-slot[data-ig]'));if(!q.length)return;var s=null;
function load(el){var u=el.getAttribute('data-ig');el.removeAttribute('data-ig');el.innerHTML='<blockquote class="instagram-media" data-instgrm-permalink="'+u+'?utm_source=ig_embed" data-instgrm-version="14" style="margin:0"><a href="'+u+'" target="_blank" rel="noopener">View on Instagram</a></blockquote>';
if(window.instgrm){window.instgrm.Embeds.process();return}if(!s){s=document.createElement('script');s.async=true;s.src='https://www.instagram.com/embed.js';s.onload=function(){window.instgrm&&window.instgrm.Embeds.process()};document.body.appendChild(s)}}
if(!('IntersectionObserver' in window)){q.forEach(load);return}var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){io.unobserve(e.target);load(e.target)}})},{rootMargin:'600px 0px'});q.forEach(function(el){io.observe(el)})})();</script>"""
IG_KIND = {"jewellery": "Jewellery", "flowers": "Flowers", "workshop": "Workshop"}
def ig_card(pg, x):
    by_code = {q["code"]: q for q in CATALOG}
    q = by_code.get(x.get("code"))
    kind = x.get("kind", "jewellery")
    if kind == "workshop":
        msg = f"Hi Colorblot! I saw your workshop on Instagram. When is the next kids' flower-making workshop?\n{x['url']}"
        btn, more = "Ask about the next workshop", f'<a class="btn btn-ghost" href="{pg.href("workshops/")}">Workshop details</a>'
    elif kind == "flowers":
        msg = f"Hi Colorblot! I saw these flowers on Instagram and I'd like something like this: {x['title']}\n{x['url']}"
        btn, more = "Ask about these flowers", f'<a class="btn btn-ghost" href="{pg.href("flowers/")}">Flower prices</a>'
    else:
        msg = f"Hi Colorblot! I saw this on Instagram and I'd like to know more about it: {x['title']}\n{x['url']}"
        btn = "Ask about this piece"
        more = f'<a class="btn btn-ghost" href="{pg.href(q["path"] if q["code"] != "CB-B07" else "morse-code-bracelet/")}">See it in the shop</a>' if q else ""
    act = wa_link(msg, btn, "instagram")
    if kind == "jewellery" and q and q["num"] and q["code"] != "CB-B07": act = cart_btn(pg, {"k": "shop", "code": q["code"], "title": q["title"]}, "Order now", go=True)
    when = datetime.date.fromisoformat(x["date"]).strftime("%-d %b %Y")
    return f'''<figure class="ig-card" data-kind="{kind}"><div class="ig-slot" data-ig="{esc(x['url'])}"><a class="ig-ph" href="{esc(x['url'])}" target="_blank" rel="noopener">{esc(x['title'])}<span>View on Instagram</span></a></div>
<figcaption><b>{esc(x['title'])}</b><small class="muted">{IG_KIND.get(kind, "")} · {when}</small><div class="cta">{act}{more}</div></figcaption></figure>'''
def ig_section(pg, posts, heading, intro, sid=""):
    if not posts: return ""
    return f'''<section class="wrap"{f' id="{sid}"' if sid else ""}><div class="sec-head"><div><span class="eyebrow">From @{esc(IG)}</span><h2>{esc(heading)}</h2><p class="muted">{esc(intro)}</p></div></div>
<div class="ig-grid">{"".join(ig_card(pg, x) for x in posts)}</div></section>'''
def ig_posts(kind): return sorted([x for x in IGPOSTS if x.get("kind", "jewellery") == kind], key=lambda x: x["date"], reverse=True)

def build_instagram():
    if not IGPOSTS: return
    path = "seen-on-instagram/"; pg = Page(path)
    crumbs = [("Home",""),("Seen on Instagram", path)]
    groups = [("jewellery", "Jewellery", "Necklaces, earrings and bracelets as they appeared on Instagram, newest first. Pieces that are in the shop link straight to their page."),
              ("flowers", "Chenille flowers", "Bouquets, lotus lamps, bonsai and Desk Buddies, every petal shaped by hand. Each one is made to order, so tell us your colours."),
              ("workshop", "Kids' workshop", "Sundays in the studio, where children make their own flowers.")]
    groups = [(k, h, t, ig_posts(k)) for k, h, t in groups]
    groups = [g for g in groups if g[3]]
    chips = "".join(f'<a class="chip" href="#{k}">{h} ({len(ps)})</a>' for k, h, t, ps in groups)
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">From @{esc(IG)}</span><h1>Seen on Instagram</h1>
<p class="lede">Everything we've posted on Instagram, jewellery and flowers, in one place. Order the ones that are in the shop, or ask us about any other and we'll reply with the price.</p>
<nav class="chips" aria-label="Jump to" style="margin-top:1rem">{chips}</nav></div>
{"".join(ig_section(pg, ps, f"{h} ({len(ps)})", t, k) for k, h, t, ps in groups)}
<section class="wrap"><p class="muted"><a href="https://instagram.com/{IG}" target="_blank" rel="noopener me">Follow @{esc(IG)}</a> to see new pieces first. {esc(SITE['drop_schedule'])} You can also <a href="{pg.href('jewellery/')}">browse the whole collection</a> or <a href="{pg.href('design-your-piece/')}">design your own piece</a>.</p></section>'''
    ld = [crumbs_ld(crumbs), {"@context":"https://schema.org","@type":"CollectionPage","name":"Seen on Instagram — Colorblot","url":absu(path),
          "isPartOf":{"@id":BASE+"/#site"},"about":{"@id":ORG_ID},
          "mainEntity":{"@type":"ItemList","numberOfItems":len(IGPOSTS),"itemListElement":[{"@type":"ListItem","position":i+1,"url":x["url"],"name":x["title"]} for i,x in enumerate(sorted(IGPOSTS, key=lambda x: x["date"], reverse=True))]}}]
    write(pg, layout(pg, "Seen on Instagram: shop our latest pieces | Colorblot",
        f"All {len(IGPOSTS)} Colorblot Instagram posts in one place: handmade jewellery, chenille bouquets, lotus lamps and the kids' workshop. Order here or ask us about any.",
        body, "dusk", ld, scripts=IG_EMBED_JS))

def product_faqs(p):
    """Questions buyers (and AI assistants) ask about one piece, answered from real catalogue facts."""
    out = []
    if p["num"]:
        fee = 0 if p["num"] > SITE["free_shipping_over"] else SITE["shipping_fee"]
        out.append((f"How much is the {p['title']} delivered?",
            f"{rupee(p['num'])} for the piece" + (f" plus {rupee(fee)} shipping, so {rupee(p['num'] + fee)} delivered anywhere in India." if fee else ", with free shipping anywhere in India.")
            + f" You can also pick it up free in {SITE['area']}, Bengaluru."))
    else:
        out.append((f"How much is the {p['title']}?", "Pearl and one-off pieces are priced on WhatsApp, because the pearls vary. Send us the piece code " + p["code"] + " and we'll reply with the price."))
    out.append(("How long will it take to reach me?", f"{SITE['making_time']} {SITE.get('shipping_time','')}".strip()))
    tier = p.get("tier")
    if tier == "Glass" and "glass" in p["material"].lower() and not p["stones"]:
        out.append(("Is it made of real stone?", f"No, this piece is made with glass beads, which is why it costs {p['price_text']}. If you'd like the same style in a natural stone such as amethyst, rose quartz or turquoise, ask us on WhatsApp or <a href=\"{{design}}\">design your own version</a>."))
    elif tier == "Pearl":
        out.append(("Are the pearls real?", "Yes. We use real freshwater pearls, so each one is a slightly different shape and lustre. Keep pearls away from perfume and water, and wipe them with a soft cloth after wearing."))
    if "opalite" in p["material"].lower():
        out.append(("What is opalite?", "Opalite is a man-made glass with a soft, milky glow that shifts from blue to gold in the light. It isn't a natural stone, and we say so because it's easy to confuse with opal."))
    for s in p["stones"][:2]:
        out.append((f"What does {s['n'].lower()} mean?", f"{s['about']} Traditionally it stands for {s['mean'].lower()}. We share meanings as tradition, not as health claims."))
        out.append((f"How do I care for {s['n'].lower()} jewellery?", s["care"]))
    if p["cat"] == "Bracelet":
        out.append(("What size will it be?", "We make it to your wrist size, from 11 cm for kids to 21 cm. Wrap a strip of paper round the wrist, measure it, and tell us the number when you order."))
    out.append(("Can I get it in another colour or stone?", "Yes. Every piece is made by hand, so Drishty can make this style in another stone, colour or length. <a href=\"{design}\">Design your own version</a> or just ask on WhatsApp."))
    out.append(("Is it a good gift?", f"Yes, and we can add a gift box and a handwritten note. For more ideas, see our <a href=\"{{gifts}}\">gift guide</a> or try the <a href=\"{{finder}}\">gift finder</a>."))
    return out

def build_products():
    for p in CATALOG:
        if p["code"] == "CB-B07": continue
        pg = Page(p["path"])
        cat_slug = CAT_SLUG[p["cat"]]; cat_label = dict((c[0], c[2]) for c in CATS)[p["cat"]]
        imgs = p["imgs"] or [p["thumb"]]
        thumbs = gallery_thumbs(pg, imgs, p["title"])
        extra_imgs = ""
        stones_rows = ", ".join(f'<a href="{pg.href("stones/"+s["k"]+"/")}">{s["n"]}</a>' for s in p["stones"]) or "—"
        msg = f"Hi Colorblot! I'd love to order:\n• {p['code']} — {p['title']} ({p['price_text']})\nCould you make this one for me?"
        item = {"k": "shop", "code": p["code"], "title": p["title"]}
        order = cart_btn(pg, item, "Order now", go=True) + cart_btn(pg, item, "Add to cart", cls="btn btn-ghost") if p["num"] else wa_link(msg.replace("I'd love to order:", "I'd love to know the price of:").replace("\nCould you make this one for me?", ""), "Ask for the price", "order")
        ask = f"""<p class="mo-help">Pay by UPI in the cart. Questions first? {wa_link(f"Hi Colorblot! I have a question about {p['code']} — {p['title']}: ", "Ask us on WhatsApp", "product-question", cls="mo-ask")}</p>""" if p["num"] else ""
        related = [q for q in CATALOG if q is not p and (q["cat"] == p["cat"] or set(id(s) for s in q["stones"]) & set(id(s) for s in p["stones"]))]
        related.sort(key=lambda q: (not q["num"], -(len(set(id(s) for s in q["stones"]) & set(id(s) for s in p["stones"]))), q["cat"] != p["cat"]))
        crumbs = [("Home",""),("Jewellery","jewellery/"),(cat_label,"jewellery/"+cat_slug+"/"),(p["title"],p["path"])]
        pfaqs = product_faqs(p)
        body = crumbs_html(pg, crumbs) + f'''
<div class="wrap pdp">
  <div class="gallery"><img class="main" {img_attrs(pg, imgs[0], "(max-width: 800px) 100vw, 50vw")} fetchpriority="high" alt="{esc(p['title'])} — handmade {p['cat'].lower()} by Colorblot" width="900" height="900"><div class="thumbs">{thumbs}</div></div>
  <div class="pinfo">
    <span class="code">{p['code']} · {cat_label.rstrip('s') if p['cat']!='Earrings' else 'Earrings'}</span>
    <h1>{esc(p['title'])}</h1>
    <div class="price">{p['price_text']}{' <small>· quoted on WhatsApp</small>' if not p['num'] else ''}</div>
    {ship_line(p['num'])}
    <div class="cta">{order}<button class="btn btn-ghost" type="button" hidden data-fav="{p['code']}" data-title="{esc(p['title'])}" data-price="{esc(p['price_text'])}" data-thumb="{pg.asset(small(p['thumb']))}" aria-pressed="false">♡ Shortlist</button></div>
    {ask}
    {delivery_facts(pg)}
    <div class="desc">{product_desc(p)}</div>
    <table class="spec"><tbody>
      <tr><th>Piece code</th><td>{p['code']}</td></tr>
      <tr><th>Type</th><td>{esc(p.get('type') or p['cat'])}</td></tr>
      <tr><th>Made in</th><td>{esc({'Glass':'Glass beads','Gemstone':'Natural stone','Pearl':'Freshwater pearl'}.get(p.get('tier'), p.get('tier') or '—'))}</td></tr>
      <tr><th>Materials</th><td>{esc(p['material'])}</td></tr>
      <tr><th>Stones</th><td>{stones_rows}</td></tr>
      <tr><th>Colour</th><td>{swatch(p['color'])} {esc(p['display_color'])}</td></tr>
      <tr><th>Price</th><td>{p['price_text']}</td></tr>
      <tr><th>Made</th><td>By hand, by Drishty, in {SITE['city']}</td></tr>
      <tr><th>Availability</th><td>Made to order. Each piece is one of a kind, so yours is made for you with the same care. Share your idea or colours and we'll get back to you.</td></tr>
      <tr><th>Delivery</th><td>{esc(SITE['shipping_time'])}</td></tr>
      {"".join(f'<tr><th>Collection</th><td><a href="{pg.href(coll_path(c))}">{esc(c["name"])}</a></td></tr>' for c in LIVE_COLLS if in_season(c) and c["tag"] in p.get("tags",[]))}
    </tbody></table>
    {"".join(f'<p class="note"><a href="{esc(x["url"])}" target="_blank" rel="noopener">See it on Instagram</a></p>' for x in IGPOSTS if x.get("code") == p["code"])}
    <div class="note">Want it in another stone or length? <a href="{pg.href('design-your-piece/')}">Design your own version</a> or just ask on WhatsApp.</div>
    {('<p class="note">In our journal: ' + " · ".join(f'<a href="{pg.href(path)}">{esc(t)}</a>' for t, path in guides_for(p["code"])) + "</p>") if guides_for(p["code"]) else ""}
  </div>
</div>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Good to know</h2>{faq_html(pfaqs, pg)}</section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">You may also like</span><h2>More like this</h2></div></div>{grid(pg, related[:4])}</section>'''
        ld = [product_ld(p), crumbs_ld(crumbs), faq_ld(fill_links(pfaqs))]
        mat = p['material'].replace(' & ',' and ')
        how = "Order online, pay by UPI" if p["num"] else "Ask for the price on WhatsApp"
        desc = f"{p['title']} in {mat[0].lower()+mat[1:]}, made by hand in Bengaluru. {p['price_text']}. {how}; ships across India."
        if len(desc) > 160: desc = f"{p['title']}, made by hand in Bengaluru. {p['price_text']}. {how}; ships across India."
        write(pg, layout(pg, f"{p['title']}" + (f", {p['price_text']}" if p['num'] else "") + f" — handmade in Bengaluru | Colorblot", desc, body, "dusk", ld, og_img=imgs[0], og_type="product"))

def build_stones():
    pg = Page("stones/")
    rows = "".join(f'<tr><td>{s["birth"]}</td><td><a href="{pg.href("stones/"+s["k"]+"/")}">{s["n"]}</a></td></tr>' for s in sorted([s for s in STONES if s["birth"]], key=lambda s: ["January","February","March","April","May","June","July","August","September","October","November","December"].index(s["birth"])))
    tiles = "".join(f'<a class="tile stone-tile" href="{pg.href("stones/"+s["k"]+"/")}"><span class="gem" style="background:{s["hex"]}"></span><div><h2 style="font-size:1.12rem">{s["n"]}</h2><div class="mean">{s["mean"]}</div><p>{sum(1 for p in CATALOG if s in p["stones"]) or "Made to order"}{" pieces" if any(s in p["stones"] for p in CATALOG) else ""}</p></div></a>' for s in STONES)
    crumbs = [("Home",""),("Stones","stones/")]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Stones &amp; meanings</span><h1>The stones we work with, and what they mean</h1>
<p class="lede">These are the traditional meanings people have given each stone over centuries — a lovely way to choose a piece, or a gift, with a little more intention. We share them as tradition, not as health claims.</p>
<p class="muted" style="margin-top:.6rem">Looking for a birthstone? See <a href="{pg.href('birthstones/')}">birthstones by month</a>. Shopping by stone? See <a href="{pg.href('semi-precious-stone-jewellery/')}">all semi-precious stone jewellery</a> or have a <a href="{pg.href('custom-jewellery-bangalore/')}">custom piece</a> made.</p>{stone_subnav(pg)}</div>
<section class="wrap" style="padding-top:.5rem"><div class="tiles">{tiles}</div></section>
<section class="wrap"><div class="band" style="grid-template-columns:1fr 1fr"><div><span class="eyebrow">Birthstones</span><h2>Gifting by birth month</h2><p>A birthstone piece is one of the easiest personal gifts. These are the months our stones belong to.</p></div>
<table class="spec"><thead><tr><th>Month</th><th>Stone</th></tr></thead><tbody>{rows}</tbody></table></div></section>'''
    ld = [crumbs_ld(crumbs), {"@context":"https://schema.org","@type":"CollectionPage","name":"Stones and their meanings — Colorblot","url":absu("stones/"),
          "mainEntity":{"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"url":absu("stones/"+s["k"]+"/"),"name":s["n"]} for i,s in enumerate(STONES)]}}]
    write(pg, layout(pg, "Gemstone meanings & birthstones: amethyst, pearl & more | Colorblot",
        "Traditional meanings, birthstones and care for amethyst, rose quartz, turquoise, citrine, lapis, garnet, pearl and more — with handmade pieces in each.", body, "wisteria", ld))
    for s in STONES:
        pg = Page("stones/" + s["k"] + "/")
        items = [p for p in CATALOG if s in p["stones"]]
        crumbs = [("Home",""),("Stones","stones/"),(s["n"], pg.path)]
        bl = f' It is the birthstone for <b>{s["birth"]}</b>.' if s["birth"] and s["birth"] not in s["about"] else ""
        pieces = grid(pg, items) if items else f'<p class="muted">We haven\'t photographed a {s["n"].lower()} piece yet. Drishty designs one-of-a-kind pieces in {s["n"].lower()} to order. Tell us what you have in mind and we\'ll get back to you with a design: <a href="{pg.href("design-your-piece/")}?stone={s["k"]}">design it</a> or ask on WhatsApp.</p>'
        faqs = [(f"What does {s['n'].lower()} mean?", f"{s['n']} is traditionally associated with {s['mean'].lower()}. We share this as tradition — not as a health or healing claim."),
                (f"How do I care for {s['n'].lower()} jewellery?", s["care"]),
                (f"Where can I buy handmade {s['n'].lower()} jewellery in Bengaluru?", f"Colorblot makes {s['n'].lower()} jewellery by hand in Bengaluru and ships across India. " + (f"There are {len(items)} {s['n'].lower()} pieces in the collection right now, " if items else "") + "and you can have a custom piece made in it. Order on the website and pay by UPI.")]
        nl = s['n'].lower(); bp = sgp("Single bracelet", s)
        faqs.insert(1, (f"How much is a {nl} bracelet at Colorblot?", f"A handmade {nl} bracelet is {rupee(bp)}, and a matching pair {rupee(morse_pair(bp))}. Earrings, necklaces and Morse code bracelets in {nl} follow our fixed price list. " + SITE["shipping_cost"]))
        parts = re.split(r"(?<=[a-z)])\. ", s["care"])
        care1 = ". ".join(parts[:1 if len(parts[0]) > 24 else 2]).rstrip(".") + "."
        if s["tier"] == "pearl":
            faqs.append(("Are freshwater pearls real pearls?", "Yes. Freshwater pearls are real cultured pearls grown in freshwater mussels, which is why each one has its own shape and lustre. Every piece page says exactly which pearls are used."))
        else:
            if s["k"] in ("hematite", "jade"):
                faqs.append((f"Is your {nl} real?", f"Ask us on WhatsApp and we'll tell you exactly which beads Drishty will use, so you know what you are buying. " + STONE_MORE[s["k"]]["treat"]))
            else: faqs.append((f"Is your {nl} real?", f"Yes. Our {nl} pieces are made with natural {nl} beads or chips, sometimes mixed with glass beads for colour and sparkle, and each piece page lists the exact materials. Real stones vary slightly in colour from bead to bead and often have tiny natural marks inside; perfectly identical, very glossy beads at a very low price are often glass. Where we use glass beads, the page says so."))
            faqs.append((f"How can I tell if {nl} is real?", STONE_MORE[s["k"]]["fake"] + " Only a gemmologist's test is certain."))
            faqs.append((f"Which hand should I wear a {nl} bracelet on?", f"There is no fixed rule. In many crystal traditions people wear a stone like {nl} on the left wrist to 'receive' its meaning and on the right to 'give' it, but plenty simply wear it on the hand they don't write with so it lasts longer. Wear it where you will enjoy it."))
            faqs.append((f"Can men wear {nl}?", f"Of course. For men we usually string {nl} with slightly bigger beads on a black or silver finish. Tell us the wrist size and we'll make it to fit — see <a href=\"{{forhim}}\">gift ideas for him</a>."))
        if s["birth"]: faqs.insert(1, (f"Is {s['n'].lower()} a birthstone?", f"Yes — {s['n'].lower()} is a birthstone for {s['birth']}, which makes it a thoughtful birthday gift for anyone born that month."))
        body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap" style="display:flex;gap:1.2rem;align-items:center"><span class="gem" style="background:{s['hex']};width:4rem;height:4rem"></span>
<div><span class="eyebrow">Stone</span><h1>{s['n']} jewellery</h1></div></div>
<div class="wrap"><dl class="answer"><div><dt>Meaning</dt><dd>{s['mean']}, by tradition.</dd></div><div><dt>Care</dt><dd>{care1}</dd></div><div><dt>Price</dt><dd>A handmade {nl} bracelet is {rupee(bp)}. {s['n']} pieces start at {rupee(stone_from(s))}.</dd></div></dl></div>
<div class="wrap prose">
<p style="margin-top:1rem">{s['about']}{bl}</p>
<h2>Looking after it</h2><p>{s['care']} Hardness: {s['mohs']} on the Mohs scale.</p>
<h2>How to tell real {s['n'].lower()}</h2><p>{STONE_MORE[s['k']]['fake']}</p><p>{STONE_MORE[s['k']]['treat']} More in our <a href="{pg.href('stones/buying-guide/')}">buying guide</a>.</p></div>
<section class="wrap"><div class="band" style="grid-template-columns:1fr 1fr"><div><span class="eyebrow">At a glance</span><h2>{s['n']}</h2>
<table class="spec"><tbody><tr><th>Colour</th><td>{STONE_MORE[s['k']]['colour']}</td></tr><tr><th>Hardness</th><td>{s['mohs']} (Mohs)</td></tr><tr><th>Wear</th><td>{WEAR_NOTE[STONE_MORE[s['k']]['wear']]}</td></tr>
<tr><th>Birthstone</th><td>{s['birth'] or '—'}</td></tr><tr><th>Traditional meaning</th><td>{s['mean']}</td></tr><tr><th>Availability</th><td>Made to order, one of a kind</td></tr></tbody></table></div>
<div><span class="eyebrow">Prices at Colorblot</span><h2>{s['n']} pieces from {rupee(stone_from(s))}</h2><table class="spec"><tbody>{stone_price_rows(s)}</tbody></table>
<p class="muted" style="margin-top:.5rem">Prices for a new piece made in {s['n'].lower()}, set by what the stone costs; pieces in the collection keep their listed price. <a href="{pg.href('design-your-piece/')}?stone={s['k']}">Design yours</a> or ask on WhatsApp.</p></div></div></section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">Made by hand</span><h2>{s['n']} pieces</h2></div>
<a class="more" href="{pg.href('design-your-piece/')}?stone={s['k']}">Design a {s['n'].lower()} piece →</a></div>{pieces}</section>
{design_with_you(pg, s)}
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Questions about {s['n'].lower()}</h2>{faq_html(faqs, pg)}</section>
<section class="wrap"><p class="muted">Similar stones: {" · ".join(f'<a href="{pg.href("stones/"+x+"/")}">{STONE_BY_K[x]["n"]}</a>' for x in STONE_MORE[s['k']]['similar'])}</p>{stone_subnav(pg)}</section>'''
        ld = [crumbs_ld(crumbs), faq_ld(fill_links(faqs)), {"@context":"https://schema.org","@type":"WebPage","name":f"{s['n']} jewellery","url":absu(pg.path),
              "about":{"@type":"Thing","name":s["n"],"sameAs":STONE_MORE[s["k"]]["wiki"]},"publisher":{"@id":ORG_ID}}]
        if items: ld.append({"@context":"https://schema.org","@type":"ItemList","name":f"{s['n']} jewellery by Colorblot","itemListElement":[{"@type":"ListItem","position":i+1,"url":absu(p["path"]),"name":p["title"]} for i,p in enumerate(items)]})
        title = f"{s['n']} jewellery — meaning, price & one-of-a-kind handmade pieces | Colorblot"
        desc = f"{s['n']}: traditionally associated with {s['mean'].lower()}." + (f" Birthstone for {s['birth']}." if s['birth'] else "") + f" Care tips and {len(items) or 'custom'} handmade {s['n'].lower()} pieces from Bengaluru."
        write(pg, layout(pg, title, desc, body, "wisteria", ld, og_img=(items[0]["imgs"] or [items[0]["thumb"]])[0] if items else None))

LANDING = [("custom-jewellery-bangalore/", "Custom jewellery gifts"), ("semi-precious-stone-jewellery/", "Semi-precious stones"), ("matching-bracelets/", "Matching bracelets")]
JEWEL_TYPES = ["Drop earrings","Chandelier earrings","Single bracelet","Bracelet stack or pair","Morse bracelet","Dainty necklace","Bead-strung necklace","Statement / fringe necklace","Lariat","Necklace + earring set","Bag chain"]
def _rnd(v): r = CUSTOM.get("round_to", 50); return int(math.floor(v / r + 0.5) * r)  # half rounds up, like Math.round in design.js
def group_prices(base):
    """what the designer charges for a matching set, from custom-pricing.json"""
    return dict(pair=_rnd(base * (100 + CUSTOM.get("pair_add_pct", 90)) / 100),
                family=_rnd(base * (100 + CUSTOM.get("family_add_pct", 80)) / 100),
                friends3=_rnd(3 * base * (100 - CUSTOM.get("friends_discount_pct", 10)) / 100))
def price_table(tiers=("Glass","Gemstone","Pearl")):
    head = "".join(f"<th>{ {'Glass':'Glass beads','Gemstone':'Natural stone','Pearl':'Freshwater pearl'}[t] }</th>" for t in tiers)
    rows = "".join(f"<tr><td>{esc(t)}</td>" + "".join(f"<td>{rupee(gp(t,x)) if gp(t,x) else 'On request'}</td>" for x in tiers) + "</tr>" for t in JEWEL_TYPES if any(gp(t,x) for x in tiers))
    return f'<table class="spec"><thead><tr><th>Piece</th>{head}</tr></thead><tbody>{rows}</tbody></table>'

def design_with_you(pg, stone=None):
    """the one-of-a-kind / designed-with-you band: we design each piece, the buyer shares their idea and we get back"""
    nm = stone["n"].lower() if stone else "stone"
    msg = f"Hi Colorblot! I'd love a one-of-a-kind {nm} piece. Here's what I have in mind:"
    return f'''<section class="wrap"><div class="band" style="display:block"><span class="eyebrow">One of a kind</span><h2>Designed with you, made with care</h2>
<p>No two Colorblot pieces are the same. Drishty chooses every bead by hand for its colour and finish, and designs each piece around the person who will wear it, down to the spacing, the clasp and how it sits on the wrist or neck.</p>
<p>Tell us what's in your mind: an idea, the colours you love, an outfit, an occasion or a photo. Share it on WhatsApp and we'll get back to you with a design and a price.</p>
<p style="margin-top:.8rem">{wa_link(msg, "Share your idea on WhatsApp", "design-with-you")} <a class="btn btn-ghost" href="{pg.href('design-your-piece/')}{('?stone=' + stone['k']) if stone else ''}">Or design it yourself</a></p></div></section>'''

def build_landing_pages():
    SEMI = [s for s in STONES if s["tier"] == "semi"]
    stone_pieces = [p for p in CATALOG if p["stones"] or "semi-precious" in p["material"].lower() or "stone beads" in p["material"].lower() and p["tier"] == "Gemstone"]
    b_stone, b_glass, b_pearl = gp("Single bracelet","Gemstone"), gp("Single bracelet","Glass"), gp("Single bracelet","Pearl")
    ex = {e["k"]: e["price"] for e in CUSTOM.get("extras", [])}
    ship = f"{SITE['shipping_time']} {SITE['shipping_cost']}"
    
    # 1. Semi-precious stone jewellery
    pg = Page("semi-precious-stone-jewellery/")
    crumbs = [("Home",""),("Semi-precious stone jewellery", pg.path)]
    tiles = "".join(f'<a class="tile stone-tile" href="{pg.href("stones/"+s["k"]+"/")}"><span class="gem" style="background:{s["hex"]}"></span><div><h2 style="font-size:1.12rem">{s["n"]}</h2><div class="mean">{s["mean"]}</div><p>{sum(1 for p in CATALOG if s in p["stones"]) or "Made to order"}{" pieces" if any(s in p["stones"] for p in CATALOG) else ""}</p></div></a>' for s in STONES)
    names = ", ".join(s["n"].lower() for s in SEMI)
    faqs = [("What are semi-precious stones?", f"Semi-precious is the everyday name for natural gemstones other than diamond, ruby, sapphire and emerald. The ones we work with are {names}, plus freshwater pearl. They are real stones, cut into beads and chips, and they cost far less than precious gems, which is why they are lovely for jewellery you wear every day."),
            ("Are your stones real?", "Yes. Our stone pieces are made with real gemstone beads, sometimes mixed with glass beads for colour and sparkle, and each piece page lists the exact materials. Pieces made only of glass beads say so and cost less. Natural stones vary a little in colour and often have tiny marks inside — that is part of what makes each piece one of a kind."),
            ("How much does semi-precious stone jewellery cost at Colorblot?", f"A natural stone bracelet is {rupee(b_stone)}, drop earrings {rupee(gp('Drop earrings','Gemstone'))}, a dainty necklace {rupee(gp('Dainty necklace','Gemstone'))} and a bead-strung necklace {rupee(gp('Bead-strung necklace','Gemstone'))}. The full price list is on this page. {SITE['shipping_cost']}"),
            ("Where can I buy semi-precious stone jewellery in Bengaluru?", f"Colorblot is a home studio in {SITE['area']}, Bengaluru. Every piece is made by hand by Drishty. Order online and we ship anywhere in India, or pick up in {SITE['area']} by arrangement. {SITE['hours_display']}"),
            ("Can I choose the stone for a custom piece?", "Yes. Pick the stone, the type of piece, the colour of the metal and the clasp in <a href=\"{design}\">Design your piece</a>, and send it to us on WhatsApp. Drishty makes it and sends you a photo before it ships."),
            ("How do I look after stone jewellery?", "Keep it away from perfume, water and lotions, wipe it with a soft dry cloth and store each piece in its pouch. Purple stones like amethyst can fade in strong sunlight over time.")]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Natural gemstones · handmade in Bengaluru</span><h1>Semi-precious stone jewellery, made by hand</h1>
<p class="lede">Necklaces, earrings and bracelets in {len(SEMI)} real stones, from amethyst, rose quartz and moonstone to black onyx, labradorite and jade, and in freshwater pearl — strung by hand by Drishty in our Bengaluru studio and shipped across India. Natural stone bracelets from {rupee(b_stone)}.</p>
<p style="margin-top:1rem"><a class="btn btn-primary" href="{pg.href('design-your-piece/')}">Design your own stone piece</a> {wa_link("Hi Colorblot! I'd like a semi-precious stone piece.", "Ask on WhatsApp", "landing-semi")}</p></div>
<section class="wrap"><p class="muted">New to stones? Read <a href="{pg.href('stones/buying-guide/')}">how to tell real stones from fakes</a>, <a href="{pg.href('stones/compare/')}">compare every stone</a> or <a href="{pg.href('stones/by-meaning/')}">choose by meaning</a>.</p></section>
{design_with_you(pg)}
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">Choose by stone</span><h2>The stones we work with</h2></div><a class="more" href="{pg.href('stones/')}">Stone meanings →</a></div><div class="tiles">{tiles}</div></section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">In the collection</span><h2>{len(stone_pieces)} stone and pearl pieces</h2></div></div>{grid(pg, stone_pieces)}</section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.6rem">Prices</h2><p class="muted" style="margin-bottom:.8rem">One price for each type of piece and material, whatever the stone.</p>{price_table()}</section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Questions</h2>{faq_html(faqs, pg)}</section>'''
    ld = [crumbs_ld(crumbs), faq_ld(fill_links(faqs)), {"@context":"https://schema.org","@type":"CollectionPage","name":"Semi-precious stone jewellery — Colorblot","url":absu(pg.path),
          "mainEntity":{"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"url":absu(p["path"]),"name":p["title"]} for i,p in enumerate(stone_pieces)]}}]
    write(pg, layout(pg, "Semi-precious stone jewellery, handmade in Bengaluru | Colorblot",
        f"Handmade jewellery in real amethyst, rose quartz, turquoise, garnet and pearl. Stone bracelets from {rupee(b_stone)}. Made in Bengaluru, ships across India.", body, "wisteria", ld,
        og_img=(stone_pieces[0]["imgs"] or [stone_pieces[0]["thumb"]])[0] if stone_pieces else None))

    # 2. Custom handmade jewellery gifts
    pg = Page("custom-jewellery-bangalore/")
    crumbs = [("Home",""),("Custom jewellery gifts", pg.path)]
    extra = lambda k: next(e["price"] for e in CUSTOM["extras"] if e["k"] == k)
    fam = group_prices(b_glass)["family"]
    # what to personalise: (title, what it is, price, link)
    ideas = [("A name or initials", "Letter beads strung into a bracelet, up to eight letters.", f"{rupee(b_glass + extra('letter'))} in glass beads, {rupee(b_stone + extra('letter'))} in natural stone", "design-your-piece/?extra=letter"),
             ("A word only they can read", "Their name, MAA or a date, spelled in Morse code with beads and tubes.", f"From {rupee(MORSE_FROM)}", "morse-code-bracelet/"),
             ("Their birthstone", "Garnet for January, amethyst for February, citrine for November. See every month.", f"Bracelets from {rupee(min(sgp('Single bracelet', st) for st in STONES if st['birth'] and st['tier'] != 'pearl'))}", "birthstones/"),
             ("A pair for a couple", "Two bracelets with a word each, like YOU and ME, sized for each of you.", f"{rupee(morse_pair(MORSE_STONE))} for both", COUPLE["path"]),
             ("Mum and daughter, or best friends", "Matching bracelets in one stone, or with a shared word.", f"Two from {rupee(fam)}", "matching-bracelets/"),
             ("Something you have in mind", "Send us a photo, an outfit or just a colour, and we'll get back with a design and a price.", "", None)]
    idea_tiles = "".join(f'<a class="tile" href="{pg.href(t) if t else "#idea"}"><h3>{esc(n)}</h3><p>{esc(d)}</p>{f"<p><b>{esc(pr)}</b></p>" if pr else ""}</a>' for n, d, pr, t in ideas)
    # real pieces by budget; a code that is missing, or priced out of its band, is skipped
    by_code = {p["code"]: p for p in CATALOG}
    budgets = []
    for lo, hi, codes in ((0, 500, ["CB-B07", "CB-B05", "CB-E18", "CB-B08"]), (500, 1000, ["CB-E13", "CB-B04", "CB-B03", "CB-N19"]), (1000, 2000, ["CB-N01", "CB-N21", "CB-N10", "CB-N13"])):
        ps = [by_code[c] for c in codes if c in by_code and lo < by_code[c]["num"] <= hi]
        budgets.append((lo, hi, ps))
    shown = [p for _, _, ps in budgets for p in ps]
    budget_html = "".join(f'<h3 class="budget">{f"Up to {rupee(hi)}" if not lo else f"{rupee(lo)} to {rupee(hi)}"}</h3>{grid(pg, ps)}' for lo, hi, ps in budgets if ps)
    steps = [("Design it", "Choose the piece, the stone or colour, and any name, word or charm. You see a picture and the price as you go."),
             ("Order it on this site", f"Add wrist sizes, your address and gift wrap in the cart, then pay by UPI. Gift wrap is a box with a handwritten note, {rupee(extra('box'))}."),
             ("We make it by hand", f"{SITE['making_time']} Most pieces are sent within 2 days. If we are drawing a new design just for you, allow up to 7. {RUSH}"),
             ("It reaches you, or them", f"Delivery takes 3–7 working days anywhere in India. {SITE['shipping_cost']} We can send it straight to the person you're gifting.")]
    can = ["Bracelets in natural stone, glass beads or freshwater pearl, in one to three strands", "Necklaces: dainty, bead-strung, lariat and statement fringe", "Drop and chandelier earrings, and necklace and earring sets",
           "Anklets, phone charms, bag charms and bag chains", "Charms: heart, evil eye, moon, star, flower or a zodiac sign", "Gold, silver or black metal, and the clasp you prefer"]
    faqs = [("Where can I get a custom bracelet or jewellery for gifting?", f"You can design one here. We make bracelets, necklaces and earrings to order with a name, initials, a birthstone or a word in Morse code, and ship them across India. A custom bracelet starts at {rupee(b_glass)} in glass beads and {rupee(b_stone)} in natural stone, and gift wrap with a handwritten note is {rupee(extra('box'))}. <a href=\"{{design}}\">Design a piece</a> or <a href=\"{{finder}}\">try the gift finder</a>."),
            ("Do you make custom handmade items other than jewellery?", f"Yes. We make <a href=\"{{flowers}}\">chenille wire flowers</a> that never wilt, with single stems from {_R(STEM_LO)} in the colour you choose. We also make beaded phone charms, bag charms and bag chains."),
            ("Who makes your custom handmade jewellery?", "Drishty Vashishtha designs and strings every piece by hand. We're a small home studio, so you deal with the people who make your gift."),
            ("Where can I get custom handmade jewellery in Bangalore?", f"Colorblot is a home studio in {SITE['area']}, Bengaluru (Bangalore) {SITE.get('postal_code','')}. Order online and have it delivered, or choose free pickup in the cart. {SITE['hours_display']}"),
            ("How much does custom jewellery cost?", f"The same as our price list. A single bracelet is {rupee(b_glass)} in glass beads, {rupee(b_stone)} in most natural stones and {rupee(b_pearl)} in freshwater pearl. A Morse code bracelet starts at {rupee(MORSE_FROM)} and drop earrings at {rupee(gp('Drop earrings','Glass'))}. Letter beads add {rupee(extra('letter'))} and a charm adds {rupee(extra('charm'))}."),
            ("How long does a custom order take?", f"{SITE['shipping_time']} For a birthday or anniversary, order about two weeks ahead to leave room for a slow courier."),
            ("Can I send a photo of a design I like?", "Yes. Send it on WhatsApp and we'll tell you honestly whether we can make something like it with our stones and beads, and what it would cost."),
            ("Can I return a custom piece?", SITE["returns_policy"])]
    idea_link = wa_link("Hi Colorblot! I'd like a custom gift made. Here's what I have in mind:", "Share your idea on WhatsApp", "landing-custom", cls="btn btn-ghost")
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Made to order, one at a time</span><h1>Custom handmade jewellery gifts</h1>
<p class="lede">Give them a piece with their name, their birthstone or a word only the two of you can read. We make each one by hand to your design, from {rupee(b_glass)}, and ship across India.</p>
<p style="margin-top:1rem"><a class="btn btn-primary" href="{pg.href('design-your-piece/')}">Design a gift</a> <a class="btn btn-ghost" href="{pg.href('gift-finder/')}">Help me choose</a></p>
{delivery_facts(pg)}</div>
<section class="wrap"><div class="sec-head"><div><h2>Ways to make it theirs</h2></div></div><div class="tiles three">{idea_tiles}</div></section>
<section class="wrap"><div class="sec-head"><div><h2>Gift ideas by budget</h2><p>Pieces from our shop. Order one as it is, or ask for it in another colour or stone.</p></div><a class="more" href="{pg.href('gifts/')}">More gift ideas →</a></div>{budget_html}</section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.6rem">How it works</h2><ol class="tips">{"".join(f"<li><b>{esc(t)}.</b> {esc(d)}</li>" for t, d in steps)}</ol></section>
<section class="wrap" id="idea"><div class="band" style="display:block"><h2>Have something in mind?</h2>
<p>Tell us about the person, the colours they love or the outfit it's for, or send a photo. Drishty chooses every bead by hand, and we'll get back to you with a design and a price.</p>
<p style="margin-top:.8rem">{idea_link}</p></div></section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.6rem">What we can make for you</h2><ul class="tips">{"".join(f"<li>{esc(c)}</li>" for c in can)}</ul></section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.6rem">Prices</h2>{price_table()}<p class="muted" style="margin-top:.6rem">Extras: letter beads {rupee(extra('letter'))} · charm {rupee(extra('charm'))} · gift box and note {rupee(extra('box'))}. {esc(SITE['shipping_cost'])}</p></section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Questions</h2>{faq_html(faqs, pg)}</section>'''
    ld = [crumbs_ld(crumbs), faq_ld(fill_links(faqs)),
          {"@context":"https://schema.org","@type":"Service","name":"Custom handmade jewellery gifts","serviceType":"Custom jewellery making","provider":{"@type":"JewelryStore","@id":ORG_ID,"name":SITE["name"],"url":BASE},
           "areaServed":[{"@type":"City","name":"Bengaluru"},{"@type":"Country","name":"India"}],"url":absu(pg.path),
           "offers":{"@type":"AggregateOffer","priceCurrency":"INR","lowPrice":min(gp(t,x) for t in JEWEL_TYPES for x in ("Glass","Gemstone","Pearl") if gp(t,x)),"highPrice":max(gp(t,x) for t in JEWEL_TYPES for x in ("Glass","Gemstone","Pearl") if gp(t,x))}},
          {"@context":"https://schema.org","@type":"ItemList","name":"Handmade jewellery gift ideas by budget","itemListElement":[{"@type":"ListItem","position":i+1,"url":absu(p["path"]),"name":p["title"]} for i, p in enumerate(shown)]}]
    write(pg, layout(pg, "Custom handmade jewellery gifts: names, birthstones, Morse | Colorblot",
        f"Custom handmade jewellery gifts from {rupee(b_glass)}: names, initials, birthstones, Morse code words and couple pairs. Design online, gift wrap {rupee(extra('box'))}, ships India-wide.", body, "dusk", ld, og_img=HERO_IMG))

    # 3. Matching bracelets
    pg = Page("matching-bracelets/")
    crumbs = [("Home",""),("Matching bracelets", pg.path)]
    gs, gg, gpl, gm = group_prices(b_stone), group_prices(b_glass), group_prices(b_pearl), group_prices(MORSE_FROM)
    sets = [("pair", "Couple bracelets", "His and hers", f"Two bracelets that go together: the same stone in two sizes, or a Morse code word split across both (like YOU and ME). A natural stone pair is {rupee(gs['pair'])}; a Morse code pair from {rupee(gm['pair'])}.", "Idea: tiger's eye on black for him, amethyst or rose quartz on gold for her."),
            ("family", "Mother and daughter bracelets", "Mum and me", f"Two bracelets sized for mum and daughter, with a matching stone or word (MAA, a date, her initial). A natural stone set is {rupee(gs['family'])}; glass beads {rupee(gg['family'])}.", "Lovely for Mother's Day, a birthday or a daughter leaving home."),
            ("friends", "Best friend and sister bracelets", "2 to 4 matching", f"Matching bracelets for your group, each sized for its wearer. A set of three in natural stone is {rupee(gs['friends3'])}; in glass beads {rupee(gg['friends3'])}.", "Spell BFF or SIS in Morse code, or give each friend her own birthstone.")]
    cards = "".join(f'<div class="band" style="display:block"><span class="eyebrow">{esc(c)}</span><h2 style="font-size:1.4rem">{esc(t)}</h2><p>{esc(d)}</p><p class="muted">{esc(tip)}</p><p style="margin-top:.6rem"><a class="btn btn-primary" href="{pg.href("design-your-piece/")}?for={k}">Design {dict(pair="a couple pair", family="a mum & me set", friends="a friends set")[k]}</a></p></div>' for k,t,c,d,tip in sets)
    table = f'''<table class="spec"><thead><tr><th>Set</th><th>Glass beads</th><th>Natural stone</th><th>Freshwater pearl</th><th>Morse code (glass)</th></tr></thead><tbody>
<tr><td>Couple pair (2)</td><td>{rupee(gg['pair'])}</td><td>{rupee(gs['pair'])}</td><td>{rupee(gpl['pair'])}</td><td>{rupee(gm['pair'])}</td></tr>
<tr><td>Mother &amp; daughter (2)</td><td>{rupee(gg['family'])}</td><td>{rupee(gs['family'])}</td><td>{rupee(gpl['family'])}</td><td>{rupee(gm['family'])}</td></tr>
<tr><td>Friends or sisters (3)</td><td>{rupee(gg['friends3'])}</td><td>{rupee(gs['friends3'])}</td><td>{rupee(gpl['friends3'])}</td><td>{rupee(gm['friends3'])}</td></tr></tbody></table>'''
    ready = [p for p in CATALOG if p["cat"] == "Bracelet"]
    faqs = [("How much do matching bracelets cost?", f"A couple pair is {rupee(gg['pair'])} in glass beads, {rupee(gs['pair'])} in natural stone and {rupee(gpl['pair'])} in freshwater pearl. A mother and daughter set is {rupee(gg['family'])}–{rupee(gpl['family'])}. For three friends or sisters, {rupee(gg['friends3'])} in glass beads or {rupee(gs['friends3'])} in natural stone. {SITE['shipping_cost']}"),
            ("Can matching bracelets have a hidden message?", "Yes. A Morse code bracelet spells a word in beads and tubes — a name, a date, YOU and ME, BFF, SIS or MAA. Only the two of you know what it says. See the <a href=\"{morse}\">Morse code bracelet</a>."),
            ("Can each bracelet be a different size?", "Yes. Give us each wrist size when you order (11 to 21 cm) and each bracelet is made to fit its wearer."),
            ("Do you make matching bracelets for men?", "Yes. For him we usually suggest tiger's eye or a darker stone on black or silver, with a slightly bigger bead; for her the same stone or word in a lighter style."),
            ("How long do they take?", f"{SITE['shipping_time']} We send you a photo before they ship."),
            ("Can I gift them in a box?", f"Yes. Add a gift box with a handwritten note for {rupee(ex.get('box',99))}.")]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Couples · mother &amp; daughter · best friends</span><h1>Matching bracelets for couples, best friends and family</h1>
<p class="lede">Couple bracelets start at {rupee(gg['pair'])} a pair in glass beads, {rupee(gm['pair'])} with a word in Morse code and {rupee(gs['pair'])} in natural stone. Every price is for the whole set, and each bracelet is made to its wearer's wrist size.</p></div>
<section class="wrap"><div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(16rem,1fr))">{cards}</div></section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">Ready to order</span><h2>The couple pair</h2><p>One bracelet says YOU, the other says ME. Or put in your own words when you order.</p></div></div><div class="grid">{couple_card(pg)}</div></section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.6rem">Prices for a set</h2>{table}<p class="muted" style="margin-top:.6rem">Letter beads {rupee(ex.get('letter',49))} and charms {rupee(ex.get('charm',79))} are per bracelet. Gift box + note {rupee(ex.get('box',99))}.</p></section>
{f'<section class="wrap"><div class="sec-head"><div><span class="eyebrow">From the collection</span><h2>Bracelets to start from</h2></div></div>{grid(pg, ready)}</section>' if ready else ""}
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Questions</h2>{faq_html(faqs, pg)}</section>
<section class="wrap"><p class="muted">More: <a href="{pg.href('gifts/for-best-friend/')}">Gifts for your best friend</a> · <a href="{pg.href('gifts/for-mum/')}">Gifts for mum</a> · <a href="{pg.href('gifts/for-husband/')}">Gifts for him</a> · <a href="{pg.href('valentines-gifts/')}">Valentine's gifts</a> · <a href="{pg.href('custom-jewellery-bangalore/')}">Custom jewellery</a></p></section>'''
    ld = [crumbs_ld(crumbs), faq_ld(fill_links(faqs))]
    write(pg, layout(pg, f"Couple bracelets & matching bracelets, from {rupee(gg['pair'])} a pair | Colorblot",
        f"Handmade matching bracelets for couples, best friends, sisters, and mother and daughter. His and hers pairs from {rupee(gg['pair'])}, Morse code pairs from {rupee(gm['pair'])}.", body, "dusk", ld))

STONE_BY_K = {s["k"]: s for s in STONES}
def stone_tier(s): return "Pearl" if s["tier"] == "pearl" else "Gemstone"
BAND_NAME = {"value":"Value","standard":"Standard","premium":"Premium"}
def band_pct(s): return CUSTOM.get("stone_bands", {}).get(s.get("band", "standard"), 100)
def sgp(t, s):
    """price of a type of piece made in stone s: the tier price scaled by the stone's band"""
    v = gp(t, stone_tier(s)); return None if v is None else _rnd(v * band_pct(s) / 100)
def stone_from(s):
    return min(sgp(x, s) for x in JEWEL_TYPES if sgp(x, s))
def stone_items(s): return [p for p in CATALOG if s in p["stones"]]
def stone_price_rows(s):
    return "".join(f"<tr><td>{esc(x)}</td><td>{rupee(sgp(x, s))}</td></tr>" for x in JEWEL_TYPES if sgp(x, s))
MEANING_GROUPS = [
 ("love", "Love and affection", ["rose-quartz","garnet","freshwater-pearl"], "For a partner, a mother or a best friend: stones long tied to love, warmth and devotion."),
 ("calm", "Calm and balance", ["amethyst","freshwater-pearl","amazonite","clear-quartz"], "Soft, cool stones people have long worn for calm, peace and a clear head."),
 ("intuition", "Intuition and new beginnings", ["moonstone","labradorite","amethyst"], "Stones with a glow or flash of light, long linked to intuition and fresh starts."),
 ("clarity", "Clarity, wisdom and focus", ["clear-quartz","lapis-lazuli","sodalite","hematite"], "A thoughtful gift for exams, a new job or a new chapter."),
 ("protection", "Protection and courage", ["turquoise","black-onyx","smoky-quartz","tigers-eye"], "Stones travellers and warriors have carried for centuries as talismans of protection."),
 ("confidence", "Strength and confidence", ["tigers-eye","carnelian","red-jasper","lava-stone","garnet"], "Bold, warm and earthy stones for courage, energy and self-belief. Popular for men's bracelets."),
 ("luck", "Luck, growth and abundance", ["jade","green-aventurine","citrine"], "For a new home, a new business or a fresh start."),
]
STONE_SUBPAGES = [("stones/compare/", "Compare stones"), ("stones/by-meaning/", "Stones by meaning"), ("stones/buying-guide/", "Buying guide: real vs fake"), ("stones/glossary/", "Glossary")]
def stone_subnav(pg):
    return '<p class="muted" style="margin-top:.6rem">Stone guides: ' + " · ".join(f'<a href="{pg.href(p)}">{t}</a>' if pg.path != p else f"<b>{t}</b>" for p, t in STONE_SUBPAGES) + f' · <a href="{pg.href("birthstones/")}">Birthstones by month</a> · <a href="{pg.href("semi-precious-stone-jewellery/")}">Shop all stone jewellery</a></p>'
def drishty_ld(): return {"@type":"Person","name":"Drishty Vashishtha","jobTitle":"Jewellery maker and founder","worksFor":{"@id":ORG_ID},"sameAs":[x for x in [SITE.get("founder_linkedin")] if x]}

def build_stone_guides():
    # compare
    pg = Page("stones/compare/"); crumbs = [("Home",""),("Stones","stones/"),("Compare", pg.path)]
    rows = "".join(f'<tr><th><a href="{pg.href("stones/"+s["k"]+"/")}">{s["n"]}</a></th><td><span class="sw" style="background:{s["hex"]}"></span> {STONE_MORE[s["k"]]["colour"]}</td><td class="nw">{s["mohs"]}</td><td>{STONE_MORE[s["k"]]["wear"]}</td><td>{s["birth"] or "—"}</td><td>{esc(s["mean"])}</td><td class="nw">{rupee(stone_from(s))}</td><td>{len(stone_items(s)) or "Made to order"}</td></tr>' for s in STONES)
    colours = {}
    for s in STONES: colours.setdefault(STONE_MORE[s["k"]]["colour"], []).append(s)
    by_col = "".join(f'<li><b>{esc(c)}:</b> ' + ", ".join(f'<a href="{pg.href("stones/"+s["k"]+"/")}">{s["n"]}</a>' for s in ss) + "</li>" for c, ss in colours.items())
    faqs = [("Which semi-precious stone is best for everyday wear?", "Harder stones wear best: amethyst, rose quartz, citrine, clear quartz and tiger's eye (all 7 on the Mohs scale), garnet and green aventurine. Turquoise, lapis lazuli and pearl are softer, so they suit earrings and necklaces or a little extra care."),
            ("Which stone should I choose as a gift?", "Start with her birth month, a meaning that suits the moment (rose quartz for love, amethyst for calm, citrine for a fresh start) or simply her favourite colour. If you're unsure, the {finder} picks three ideas for you."),
            ("Are all these stones available?", f"Yes. Drishty designs and makes every piece to order, so each one is one of a kind. Share what you have in mind on WhatsApp and we'll get back to you with a design and price. Prices start at {rupee(min(stone_from(s) for s in STONES))} for natural stone.")]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Stone guide</span><h1>Compare semi-precious stones: colour, hardness, meaning and price</h1>
<p class="lede">Every stone we work with side by side, so you can choose by colour, by how much wear it will take, by birth month or by meaning. Prices are what a piece costs at Colorblot, made by hand in {SITE['city']}.</p>{stone_subnav(pg)}</div>
<style>.cmp th,.cmp td{{padding:.6rem .7rem;vertical-align:top}}.cmp .nw{{white-space:nowrap}}</style><section class="wrap" style="overflow-x:auto"><table class="spec cmp"><thead><tr><th>Stone</th><th>Colour</th><th>Mohs</th><th>Wear</th><th>Birthstone</th><th>Traditional meaning</th><th>From</th><th>Pieces</th></tr></thead><tbody>{rows}</tbody></table>
<p class="muted" style="margin-top:.6rem">Everyday: {WEAR_NOTE['Everyday'].lower()}. Gentle: {WEAR_NOTE['Gentle'].lower()}. Meanings are shared as tradition, not as health claims.</p></section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.6rem">Stones by colour</h2><ul class="tips">{by_col}</ul></section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Questions</h2>{faq_html(faqs, pg)}</section>'''
    ld = [crumbs_ld(crumbs), faq_ld(fill_links(faqs)), {"@context":"https://schema.org","@type":"ItemList","name":"Semi-precious stones compared","itemListElement":[{"@type":"ListItem","position":i+1,"url":absu("stones/"+s["k"]+"/"),"name":s["n"]} for i,s in enumerate(STONES)]}]
    write(pg, layout(pg, "Compare semi-precious stones: hardness, meaning & price | Colorblot",
        f"{len(STONES)} stones compared: amethyst, rose quartz, moonstone, black onyx, labradorite, jade, turquoise, pearl and more, by colour, hardness, meaning and price.", body, "wisteria", ld))

    # by meaning
    pg = Page("stones/by-meaning/"); crumbs = [("Home",""),("Stones","stones/"),("By meaning", pg.path)]
    secs = ""
    for k, name, keys, intro in MEANING_GROUPS:
        ss = [STONE_BY_K[x] for x in keys]
        items = [p for p in CATALOG if any(s in p["stones"] for s in ss)][:4]
        secs += f'''<section class="wrap" id="{k}"><span class="eyebrow">Traditionally</span><h2 style="font-size:1.6rem">{esc(name)}</h2><p>{esc(intro)}</p>
<ul class="tips">{"".join(f'<li><a href="{pg.href("stones/"+s["k"]+"/")}"><b>{s["n"]}</b></a>: {esc(s["mean"].lower())}. From {rupee(stone_from(s))}.</li>' for s in ss)}</ul>{grid(pg, items) if items else ""}</section>'''
    faqs = [("Which stone is for love?", "Rose quartz is the stone most associated with love, with garnet for passion and pearl for grace and devotion."),
            ("Which stone is for calm?", "Amethyst is traditionally the stone of calm and clarity, and pearl of calm and grace."),
            ("Which stone is for protection?", "Turquoise has been worn as a protective talisman for thousands of years, and tiger's eye for courage and grounding."),
            ("Do stones really have healing powers?", "We share these meanings as tradition and as a thoughtful way to choose a gift. They are not medical or health claims, and no stone replaces a doctor.")]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Stone guide</span><h1>Choose a stone by its meaning</h1>
<p class="lede">People have given stones meanings for centuries: rose quartz for love, amethyst for calm, turquoise for protection. Here they are grouped by intention, with the handmade pieces we make in each. We share them as tradition, never as health claims.</p>{stone_subnav(pg)}</div>{secs}
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Questions</h2>{faq_html(faqs, pg)}</section>'''
    write(pg, layout(pg, "Gemstone meanings: stones for love, calm, protection & luck | Colorblot",
        "Choose a stone by meaning: rose quartz for love, amethyst for calm, turquoise for protection, citrine for abundance. Handmade stone jewellery from Bengaluru.", body, "wisteria", [crumbs_ld(crumbs), faq_ld(faqs)]))

    # glossary
    pg = Page("stones/glossary/"); crumbs = [("Home",""),("Stones","stones/"),("Glossary", pg.path)]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Stone guide</span><h1>Gemstone jewellery glossary</h1>
<p class="lede">The words you'll meet when buying stone and bead jewellery, explained simply: semi-precious, dyed, stabilised, chips, baroque pearls and more.</p>{stone_subnav(pg)}</div>
<section class="wrap prose"><dl>{"".join(f'<dt id="{slugify(t)}"><b>{esc(t)}</b></dt><dd style="margin:0 0 1rem">{esc(d)}</dd>' for t, d in GLOSSARY)}</dl></section>'''
    ld = [crumbs_ld(crumbs), {"@context":"https://schema.org","@type":"DefinedTermSet","name":"Gemstone jewellery glossary","url":absu(pg.path),
          "hasDefinedTerm":[{"@type":"DefinedTerm","name":t,"description":d,"url":absu(pg.path)+"#"+slugify(t)} for t, d in GLOSSARY]}]
    write(pg, layout(pg, "Gemstone jewellery glossary: semi-precious, dyed, stabilised & more | Colorblot",
        "Simple definitions of the words used in stone and bead jewellery: semi-precious, natural, dyed, stabilised, howlite, opalite, baroque pearl, chips and more.", body, "wisteria", ld))

    # buying guide
    pg = Page("stones/buying-guide/"); crumbs = [("Home",""),("Stones","stones/"),("Buying guide", pg.path)]
    per = "".join(f'<details><summary>{s["n"]}</summary><div class="ans"><p>{esc(STONE_MORE[s["k"]]["fake"])}</p><p class="muted">{esc(STONE_MORE[s["k"]]["treat"])} <a href="{pg.href("stones/"+s["k"]+"/")}">More about {s["n"].lower()}</a>.</p></div></details>' for s in STONES)
    faqs = [("How can I tell if a gemstone bracelet is real?", "Look for small differences in colour between beads, tiny natural marks inside the stone, a cool feel on the skin and a weight that feels right. Perfectly identical, glossy beads at a very low price are often glass. For certainty, only a gemmologist's test is definitive."),
            ("Is semi-precious jewellery worth buying?", "Yes, if you know what you're paying for. Natural stones last for years with simple care, and good handmade pieces cost far less than precious gems. Ask the seller exactly what each piece is made of."),
            ("Are Colorblot's stones real?", "Yes. Our stone pieces use natural gemstone beads and freshwater pearls, sometimes mixed with glass beads for colour and sparkle. Each piece page lists its exact materials, and pieces made only of glass say so."),
            ("Can I buy semi-precious stone jewellery online safely?", f"Buy from sellers who name every material, show real photos and explain returns. We make each piece by hand in {SITE['city']}, send a photo of custom pieces before they ship and replace anything that arrives damaged.")]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Buying guide</span><h1>How to buy real semi-precious stone jewellery (and spot fakes)</h1>
<p class="lede">What to look for, what to ask and which stones suit everyday wear — the same advice we give our own customers.</p>
<p class="muted">From the Colorblot studio, {SITE['city']} · Updated {TODAY_IST}</p>{stone_subnav(pg)}</div>
<section class="wrap prose">{"".join(f"<h2>{i+1}. {esc(h)}</h2><p>{esc(t)}</p>" for i, (h, t) in enumerate(BUYING_GUIDE))}</section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Real or imitation? Stone by stone</h2><div class="faq">{per}</div>
<p class="muted" style="margin-top:.6rem">These are everyday signs, not lab tests. Only a gemmologist can say for certain what a stone is.</p></section>
<section class="wrap"><h2 style="font-size:1.6rem;margin-bottom:.5rem">Questions</h2>{faq_html(faqs, pg)}</section>
<section class="wrap"><p><a class="btn btn-primary" href="{pg.href('semi-precious-stone-jewellery/')}">See our stone jewellery</a> <a class="btn btn-ghost" href="{pg.href('stones/compare/')}">Compare stones</a></p></section>'''
    ld = [crumbs_ld(crumbs), faq_ld(faqs), {"@context":"https://schema.org","@type":"Article","headline":"How to buy real semi-precious stone jewellery (and spot fakes)","url":absu(pg.path),
          "author":{"@id":ORG_ID},"publisher":{"@id":ORG_ID},"dateModified":str(TODAY_IST),"about":[{"@type":"Thing","name":s["n"],"sameAs":STONE_MORE[s["k"]]["wiki"]} for s in STONES]}]
    write(pg, layout(pg, "How to buy real gemstone jewellery and spot fakes | Colorblot",
        "How to tell real amethyst, turquoise, rose quartz, lapis and pearl from glass and dyed imitations, which stones suit everyday wear, and what to ask a seller.", body, "wisteria", ld))

# short words that sit well on a wrist, grouped by who they are for; the bead count comes from the Morse code itself
MORSE_SAYINGS = [("For a partner", ["US", "HOME", "ALWAYS", "MINE", "YOURS", "JAAN", "ISHQ", "SAATH"]),
                 ("For family", ["MAA", "PAPA", "AMMA", "DIDI", "NANI", "BEHNA"]),
                 ("For a friend", ["BFF", "DOST", "TRIBE", "LUCKY"]),
                 ("For yourself", ["CALM", "BRAVE", "HOPE", "ENOUGH", "BREATHE", "YES", "SHINE"]),
                 ("Names and dates", ["RIYA", "KABIR", "RK", "1402", "2026"])]

def morse_sayings(pg):
    beads = lambda w: sum(c in ".-" for c in to_morse(w))
    row = lambda w: f'<li><button type="button" data-say="{esc(w)}"><b>{esc(w)}</b><span aria-hidden="true">{to_morse(w)}</span><small>{beads(w)} beads</small></button></li>'
    n = sum(len(ws) for _, ws in MORSE_SAYINGS)
    return (f'<section class="wrap" id="sayings"><h2 style="font-size:1.8rem;margin-bottom:.4rem">Morse code bracelet sayings: {n} ideas</h2>'
            '<p class="muted">Each count is the dots and dashes in the word. We add spacers between the letters. Tap one to try it on the bracelet above.</p>'
            + "".join(f'<h3 class="budget">{esc(t)}</h3><ul class="val-words sayings">{"".join(row(w) for w in ws)}</ul>' for t, ws in MORSE_SAYINGS)
            + f'<p class="muted" style="margin-top:1rem">Shorter words look light, and longer ones fill more of the front. Read more about <a href="{pg.href("journal/morse-code-bracelet-words/")}">choosing a word</a>.</p></section>')

def morse_imgs():
    """the main photo, then every photo saved as src/img/morse/1.jpg, 2.jpg … (real bracelets we've made, never drawings)"""
    return [MORSE_IMG] + [f"img/morse/{n}.jpg" for n in range(1, 10) if os.path.exists(os.path.join(SRC, "img", "morse", f"{n}.jpg"))]

def morse_couples(pg):
    d = couple_design()
    if not d: return ""
    see = pg.href(COUPLE["path"])
    pic = couple_pic(d)
    return f'''
<section class="wrap" id="couples"><div class="mo-couple"><a href="{see}"><img loading="lazy" src="{pg.asset(pic)}" alt="{"Two" if COUPLE_PHOTO else "Drawing of two"} matching Morse code bracelets for a couple, one spelling YOU and one spelling ME" width="880" height="700"></a>
<div>{"" if COUPLE_PHOTO else '<p class="muted" style="font-size:.82rem;margin-bottom:.6rem">This is a drawing. We make the real pair by hand, in your words.</p>'}<h2 style="font-size:1.8rem;margin-bottom:.5rem">Morse code bracelets for couples</h2>
<p>Two bracelets, a word on each. Hers can say YOU and his ME. Or wear each other's name, or the date you met. Each one is made to its wearer's wrist size.</p>
<p>A matching pair is {_R(morse_pair(MORSE_FROM))} in glass beads or {_R(morse_pair(MORSE_STONE))} in natural stone, for both bracelets.</p>
<div class="cta"><a class="btn btn-primary" href="{see}">See the couple bracelets</a></div></div></div></section>'''

def build_morse():
    p = next(x for x in CATALOG if x["code"] == "CB-B07")
    pg = Page("morse-code-bracelet/")
    crumbs = [("Home",""),("Jewellery","jewellery/"),("Bracelets","jewellery/bracelets/"),("Morse code bracelet",pg.path)]
    faqs = [("What is a Morse code bracelet?", "A beaded bracelet that spells a word in Morse code. One kind of bead stands for a dot and another for a dash, with small spacers between letters. To anyone else it looks like a pretty bracelet; the wearer knows what it says."),
            ("How do you read a Morse code bracelet?", "Start at one end of the beads. A small round bead is a dot and a long tube bead is a dash. A spacer marks where one letter ends, so read each group of beads as one letter: dash dash is M, dot dash is A. MAA is dash dash, dot dash, dot dash. The <a href=\"/morse-code-translator/\">Morse code translator</a> has the full alphabet."),
            ("Can I get a custom Morse code bracelet with a name or date?", "Yes, every one is made for the person who orders it. It can spell a name, initials, “MAA”, “PAPA”, “LOVE”, a pet's name, or a date like 14 02. Short words work best, up to about 14 letters or numbers. Type yours above to see it in beads."),
            ("How much does it cost?", f"{_R(MORSE_FROM)} in glass beads, {_R(MORSE_STONE)} in natural stones like amethyst, rose quartz or turquoise, and {_R(MORSE_PEARL)} in freshwater pearls, on a stainless steel chain in silver or gold. On a sterling silver chain it starts at {_R(MORSE_STERLING)}. A matching pair (one for each of you) costs {_R(morse_pair(MORSE_STONE))} in natural stone. Very long words may cost a little more; we confirm the price on WhatsApp before we make it."),
            ("Can I choose the stone?", "Yes — glass beads, or natural stones like amethyst, rose quartz or turquoise. Use the designer or just tell us on WhatsApp."),
            ("Is it a good gift?", "It's our most-gifted piece — for anniversaries (a date or initials), mothers (“MAA”), best friends, siblings and partners. Add a gift box and note when you order."),
            ("Do you deliver Morse code bracelets across India?", f"Yes, anywhere in India. Shipping is {rupee(SITE['shipping_fee'])}, and free on orders above {rupee(SITE['free_shipping_over'])}. {SITE['shipping_time']}"),
            ("How do I order?", "Type your word on this page and watch the bracelet take shape, pick your beads, then tap “Order now”. In the cart you choose the wrist size, add your address and pay by UPI, and we message you with a dispatch date. Prefer to talk first? Tap “Ask a question”."),
            ("How do I see my word in Morse code?", "Type it into our free <a href=\"/morse-code-translator/\">Morse code translator</a>. It shows the dots and dashes and draws the word as a bracelet.")]
    def opts(group, items, pressed=None):
        return "".join(f'<button type="button" class="opt" aria-pressed="{str(v == pressed).lower()}" data-{group}="{v}"><span>{n}<small>{sub}</small></span></button>' for n, sub, v in items)
    beads = opts("beads", [(n, _R(v), n) for n, v in (("Glass", MORSE_FROM), ("Natural stone", MORSE_STONE), ("Freshwater pearl", MORSE_PEARL))], "Glass")
    chain = opts("chain", [("Stainless steel", "included", "Stainless steel"), ("Sterling silver", "from " + _R(MORSE_STERLING), "Sterling silver")], "Stainless steel")
    finish = opts("finish", [("Silver", "", "Silver"), ("Gold", "", "Gold"), ("One of each", "for a pair", "One of each")], "Silver")
    count = opts("count", [("Just one", "", "1"), ("A matching pair", "one for each of you", "2")], "1")
    mo_cfg = {"morse": MORSE_PY, "beads": {"Glass": MORSE_FROM, "Natural stone": MORSE_STONE, "Freshwater pearl": MORSE_PEARL},
              "sterling": MORSE_STERLING, "pair_pct": CUSTOM.get("pair_add_pct", 90), "round": CUSTOM.get("round_to", 50),
              "ship": SITE["shipping_fee"], "free_over": SITE["free_shipping_over"]}
    # natural stones on this page: only standard-band ones, so the price stays the one natural-stone price shown here
    mo_stones = [s for s in STONES if s["tier"] == "semi" and s.get("band", "standard") == "standard"]
    stone_opts = "".join(f'<button type="button" class="opt" aria-pressed="{str(s["k"] == "amethyst").lower()}" data-stone="{s["k"]}"><span class="sw" style="background:{s["hex"]}"></span><span>{esc(s["n"])}</span></button>' for s in mo_stones)
    # design.js (headless) draws the live preview and builds the design that goes in the cart
    scripts = (f'<script>{design_data(pg)}window.CB_HEADLESS=true;window.CB_CART_URL={json.dumps(pg.href("cart/"))};'
               f'window.CB_MORSE={json.dumps(MORSE_PY)};window.CB_MO={json.dumps(mo_cfg)};</script>'
               f'<script src="{pg.asset("static/design.js")}?v=14" defer></script><script src="{pg.asset("static/morse-order.js")}?v=6" defer></script>')
    body = crumbs_html(pg, crumbs) + f'''
<div class="wrap pdp">
  <div class="gallery"><img class="main" {img_attrs(pg, MORSE_IMG, "(max-width: 800px) 100vw, 50vw")} fetchpriority="high" alt="Personalised Morse code bracelet by Colorblot, handmade in India" width="900" height="900"><div class="thumbs">{gallery_thumbs(pg, morse_imgs(), "Morse code bracelet")}</div></div>
  <div class="pinfo"><span class="code">CB-B07 · Our signature piece</span><h1>Personalised Morse code bracelet, handmade in India</h1>
    <div class="price">From {_R(MORSE_FROM)}</div>
    {ship_line(MORSE_FROM, "from ")}
    <div class="desc"><p>A custom Morse code bracelet that spells a word only the wearer knows: a name, a date, “MAA” or “LOVE”, strung in beads as dots and dashes. Drishty makes each one by hand in {SITE['city']}, in the word and colours you choose, and we deliver anywhere in India.</p>
    <div class="morse-demo" id="moDemo">{morse_demo("MAA")}</div></div>
    <div class="mo-form" id="moForm" hidden>
      <div class="field"><label class="lab" for="moWord">Your word <span class="hint">— a name, initials, “MAA” or a date like 1402</span></label>
        <input type="text" id="moWord" maxlength="14" placeholder="e.g. LOVE" autocomplete="off" autocapitalize="characters" aria-describedby="moErr"><div class="morse-out" id="moOut" aria-live="polite"></div><p class="mo-err" id="moErr" role="alert" hidden></p></div>
      <figure class="mo-preview"><div class="preview" id="moPic" aria-live="polite"></div><figcaption class="muted" id="moPicCap">Example: type your word above and watch it take shape.</figcaption></figure>
      <div class="field"><span class="lab">Beads</span><div class="opts" role="group" aria-label="Beads">{beads}</div>
        <div id="moStoneWrap" hidden style="margin-top:.7rem"><span class="lab">Which stone?</span><div class="opts" role="group" aria-label="Stone">{stone_opts}</div></div></div>
      <div class="field"><span class="lab">Chain</span><div class="opts" role="group" aria-label="Chain">{chain}</div></div>
      <div class="field"><span class="lab">Finish</span><div class="opts" role="group" aria-label="Finish">{finish}</div></div>
      <div class="field"><span class="lab">How many</span><div class="opts" role="group" aria-label="How many">{count}</div></div>
      <details class="mo-more"><summary>Add a date, a colour or a note <span class="hint">(optional)</span></summary>
      <div class="field"><label class="lab" for="moDate">A date to add <span class="hint">(optional, e.g. 10.12.2026 6:00 AM)</span></label><input type="text" id="moDate" maxlength="40" placeholder="Your day, as Morse or on a small tag" autocomplete="off"></div>
      <div class="field"><label class="lab" for="moColour">Colour <span class="hint">(optional)</span></label><input type="text" id="moColour" maxlength="40" placeholder="e.g. lavender and gold" autocomplete="off"></div>
      <div class="field"><label class="lab" for="moNote">Anything else? <span class="hint">(optional)</span></label><input type="text" id="moNote" maxlength="160" placeholder="e.g. delicate, needed by 14 Feb" autocomplete="off"></div></details>
      <p class="mo-price" id="moPrice" aria-live="polite"></p>
    </div>
    <div class="cta mo-cta"><a class="btn btn-primary" id="moPay" href="{pg.href('design-your-piece/')}?morse=1" hidden>Order now</a>{wa_link("Hi Colorblot! I'd like a Morse code bracelet. Could you help me order one?", "Order on WhatsApp", "morse")}</div>
    <p class="mo-help" id="moPayNote" hidden></p>
    {delivery_facts(pg)}
    <p class="mo-help">Not sure yet? {wa_link("Hi Colorblot! I'm interested in a Morse code bracelet and have a question.", "Ask Drishty", "morse-help", cls="mo-ask")} or <a class="mo-ask" href="{pg.href('design-your-piece/')}?morse=1">add letter beads or a charm in Design your piece</a>.</p>
    <table class="spec"><tbody><tr><th>Piece code</th><td>CB-B07</td></tr><tr><th>Materials</th><td>Glass, natural stone or pearl beads on a stainless steel or sterling silver chain, in silver or gold</td></tr><tr><th>Price</th><td>Glass beads {_R(MORSE_FROM)} · Natural stone {_R(MORSE_STONE)} · Freshwater pearl {_R(MORSE_PEARL)} · Sterling silver chain from {_R(MORSE_STERLING)}</td></tr><tr><th>Matching pair</th><td>From {_R(morse_pair(MORSE_FROM))} for both. <a href="{pg.href(COUPLE["path"])}">See the couple pair</a></td></tr><tr><th>Made</th><td>To order, by hand, in {SITE['city']}</td></tr><tr><th>Delivery</th><td>{esc(SITE['shipping_time'])}</td></tr></tbody></table>
  </div>
</div>
{morse_couples(pg)}
{morse_sayings(pg)}
<section class="wrap"><h2 style="font-size:1.8rem;margin-bottom:.5rem">Good to know</h2>{faq_html(faqs, pg)}</section>'''
    prod = product_ld(p); prod["description"] = "A handmade beaded bracelet that spells a word of your choice in Morse code — a name, a date, MAA, LOVE. Made to order in Bengaluru, from " + _R(MORSE_FROM) + "."
    prod["image"] = list(dict.fromkeys([img_abs(i) for i in morse_imgs()] + prod["image"])); prod["url"] = absu(pg.path); prod["@id"] = absu(pg.path)+"#product"; prod["offers"]["url"] = absu(pg.path)
    write(pg, layout(pg, f"Personalised Morse code bracelet in India, from {_R(MORSE_FROM)} | Colorblot",
        f"A custom Morse code bracelet that secretly spells a name, a date, MAA or LOVE in beads. Handmade to order from {_R(MORSE_FROM)}, for one or as a couple pair. We deliver across India.", body, "plum", [prod, crumbs_ld(crumbs), faq_ld(faqs)], og_img=MORSE_IMG, og_type="product", scripts=scripts))

def build_design():
    pg = Page("design-your-piece/")
    crumbs = [("Home",""),("Design your piece",pg.path)]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Made for you</span><h1>Design your piece</h1>
<p class="lede">Tell us who it's for, pick the piece, the stone and the finish, and watch it take shape. Spell a word in Morse code if you like. Then order it here and pay by UPI, or send us a question first.</p>
<p class="muted" style="margin-top:.6rem">Buying a gift and not sure where to start? <a href="{pg.href('gift-finder/')}">Answer 7 quick questions</a> and we'll suggest three ideas.</p></div>
<section class="wrap" style="padding-top:.5rem"><div class="studio"><div class="studio-grid">
  <div>
    <div class="field"><span class="lab">1 · Who is it for?</span><div class="opts" id="o-who"></div></div>
    <div class="field" id="countField" hidden><span class="lab">How many of you?</span><div class="opts" id="o-count"></div></div>
    <div class="field"><span class="lab">2 · What would you like?</span><div class="opts" id="o-type"></div></div>
    <div class="field"><span class="lab">3 · Style</span><div class="opts" id="o-style"></div></div>
    <div class="field" id="strandField"><span class="lab">Strands</span><div class="opts" id="o-strands"></div></div>
    <div class="field" id="morseField" hidden><span class="lab">Your word <span class="hint">— a name, “MAA”, initials or a date like 1402</span></span>
      <input type="text" id="morseWord" maxlength="12" placeholder="e.g. LOVE" autocomplete="off" aria-label="Word for the bracelet"><div class="morse-out" id="morseOut"></div>
      <div id="morseWord2Wrap" hidden style="margin-top:.7rem"><input type="text" id="morseWord2" maxlength="12" placeholder="Second strand, e.g. MAA (optional)" autocomplete="off" aria-label="Word for the second strand"><div class="morse-out" id="morseOut2"></div></div>
      <div id="morseWord3Wrap" hidden style="margin-top:.7rem"><input type="text" id="morseWord3" maxlength="12" placeholder="Third strand, e.g. a date like 1402 (optional)" autocomplete="off" aria-label="Word for the third strand"><div class="morse-out" id="morseOut3"></div></div></div>
    <div id="previewSlot"></div>
    <div class="field"><span class="lab">4 · Stone <span class="hint">— each one carries a meaning</span></span><div class="opts" id="o-stone"></div><div class="stone-note" id="stoneNote"></div>
      <label class="sz" style="margin-top:.8rem;max-width:22rem"><span>Or pick a birthstone</span><select id="cMonth" aria-label="Birth month"></select></label><p class="hint-line" id="monthNote"></p>
      <label class="sz" id="stone2Field" hidden style="margin-top:.8rem;max-width:22rem"><span id="stone2Lab">Mix in a second stone</span><select id="cStone2"></select></label>
      <div id="swapField" hidden style="margin-top:.8rem"><div class="opts" id="o-swap"></div><p class="hint-line">One bead from each bracelet goes into the other, so you each carry a little of the other person.</p></div></div>
    <div class="field"><span class="lab">5 · Finish</span><div class="opts" id="o-finish"></div></div>
    <div class="field" id="sizeField"><span class="lab">6 · Size</span><div id="sizeBox"></div></div>
    <div class="field" id="claspField"><span class="lab">Clasp</span><div class="opts" id="o-clasp"></div></div>
    <div class="field"><span class="lab">Little extras</span><div class="opts" id="o-extra"></div><div id="extraAsk" class="extra-ask"></div>
      <div id="charmField" hidden style="margin-top:.8rem"><span class="lab">Which charm?</span><div class="opts" id="o-charm"></div>
      <label class="sz" id="zodiacWrap" hidden style="margin-top:.6rem;max-width:14rem"><span>Zodiac sign</span><select id="cZodiac"></select></label></div></div>
    <div class="field"><span class="lab">7 · Anything else? <span class="hint">(optional)</span></span>
      <input type="text" id="ideaText" maxlength="240" placeholder="Colours, a different size for each of you, a detail you'd love…" autocomplete="off" aria-label="Notes"></div>
  </div>
  <div class="side"><div class="preview" id="preview" aria-live="polite"></div>
    <div class="summary"><h2>Your piece</h2><div id="sumRows"></div>
    <div class="srow"><span class="k">Piece</span><span class="v" id="estAmt">—</span></div>
    <div class="srow"><span class="k">Shipping</span><span class="v" id="shipAmt">—</span></div>
    <div class="est"><span id="totLab">Total</span><span class="amt" id="totAmt">—</span></div>
    <p class="muted" id="shipNote" style="font-size:.8rem;margin:.3rem 0 .8rem"></p>
    <div id="cartWrap" class="stack" hidden>
      <button type="button" class="btn btn-primary" id="orderBtn">Order now</button>
      <button type="button" class="btn btn-ghost" id="addBtn">Add to cart</button>
      <p class="pay-need" id="cartNeed" role="alert" hidden></p>
    </div>
    <button type="button" class="btn btn-ghost" id="askBtn" aria-expanded="false" aria-controls="askBox" style="width:100%;justify-content:center">Not sure? Ask us a question</button>
    <div class="paybox askbox" id="askBox" hidden>
      <label class="sz"><span id="askLab">Your question</span><textarea id="askText" rows="3" maxlength="500" placeholder="e.g. Can you make it by 30 December?"></textarea></label>
      <label class="sz"><span>Your WhatsApp number <span class="hint">— so we can reply</span></span><input type="tel" id="askPhone" inputmode="tel" maxlength="20" autocomplete="tel" placeholder="e.g. 98765 43210"></label>
      <label class="sz"><span>Your name <span class="hint">(optional)</span></span><input type="text" id="askName" maxlength="40" autocomplete="name"></label>
      <p class="pay-need" id="askNeed" role="alert" hidden></p>
      {wa_link("Hi Colorblot! I'd like to design a piece.", "Send my question on WhatsApp", "design", extra='id="designWa" style="width:100%;justify-content:center"')}
      <p class="muted pay-fine" id="askNote">Your design goes along with it. WhatsApp opens with the message ready; tap send there.</p>
    </div>
    <button type="button" class="btn btn-ghost" id="savePic" style="width:100%;justify-content:center;margin-top:.6rem">Save a picture of my design</button>
    <p class="muted" id="saveNote" style="font-size:.8rem;margin-top:.7rem;text-align:center">You add your address and pay by UPI in the cart.</p></div></div>
</div></div>
<noscript><p class="muted" style="margin-top:1rem">The designer needs JavaScript. You can also just message us on WhatsApp with what you'd like.</p></noscript>
</section>'''
    pay = {"cart": pg.href("cart/"), "alert_key": SITE.get("order_alert_key", "")}
    scripts = f'<script>{design_data(pg)}window.CB_PAY={json.dumps(pay, ensure_ascii=False)};</script><script src="{pg.asset("static/design.js")}?v=14" defer></script>'
    write(pg, layout(pg, "Design your own jewellery, with a live preview | Colorblot",
        "Design jewellery for her, him, a pair, mother and daughter or friends: Morse words, birthstones, letter beads and charms, with a live preview and price.", body, "dusk", [crumbs_ld(crumbs)], scripts=scripts))

def build_cart():
    """/cart/: items, buyer details and UPI payment (cart.js). noindex and not in the sitemap."""
    pg = Page("cart/")
    items = {p["code"]: dict(t=p["title"], p=p["num"], img=pg.asset(small(p["thumb"])), path=pg.href(p["path"]), **({"size": 1} if p["cat"] == "Bracelet" else {}))
             for p in CATALOG if p["num"] and p["code"] != "CB-B07"}
    for f in FLOWERS:
        if f["img"] not in FLOWER_CART: continue
        kinds = FLOWER_CART[f["img"]]
        items[f["img"]] = dict(t="Handmade flower stem" if kinds else f["nm"], p=f["lo"], img=pg.asset(small(flower_img(f["img"]))), path=pg.href(f["path"]), ask="Colours you'd like (optional)", **({"kinds": kinds} if kinds else {}))
    wraps = [[e["k"], e["label"], e["price"], e["ask"]] for e in CUSTOM["extras"] if e["k"] in ("box", "telegram")]
    cart = {"items": items, "wraps": wraps, "designer": pg.href("design-your-piece/"), "rush": next(e["price"] for e in CUSTOM["extras"] if e["k"] == "rush")}
    pay = {"upi": SITE.get("upi_id", ""), "name": SITE.get("upi_name", SITE["name"]), "qr": pg.asset("static/qr.js") + "?v=1", "alert_key": SITE.get("order_alert_key", "")}
    occ = "".join(f"<option>{o}</option>" for o in ("Valentine's", "Birthday", "Anniversary", "Rakhi", "Wedding", "For myself", "Just because"))
    body = f'''
<div class="page-head wrap" id="cartHead"><h1>Your cart</h1></div>
<section class="wrap cart-done" id="cartDone" hidden><span class="eyebrow">Order placed</span><h2 id="doneName">Thank you. We have your order.</h2>
<p class="lede" id="doneNext"></p>
<table class="spec"><tbody><tr><th>Order ref</th><td id="doneRef"></td></tr><tr><th>Items</th><td id="doneItems"></td></tr><tr><th>Total</th><td id="doneTotal"></td></tr></tbody></table>
<p class="muted">Take a screenshot of this page so you have the order ref.</p>
<div class="cta"><a class="btn btn-primary" href="{pg.href('jewellery/')}">Keep looking</a>{wa_link("Hi Colorblot! I have a question about my order: ", "Ask about my order", "order-question", cls="btn btn-ghost btn-wa-alt", extra='id="doneAsk"')}</div></section>
<section class="wrap" id="cartEmpty" style="padding-top:.5rem"><p class="lede">Nothing here yet.</p>
<div class="cta"><a class="btn btn-primary" href="{pg.href('jewellery/')}">See the jewellery</a><a class="btn btn-ghost" href="{pg.href('design-your-piece/')}">Design your piece</a></div>
<noscript><p class="muted" style="margin-top:1rem">The cart needs JavaScript. You can also {wa_link("Hi Colorblot! I'd like to order: ", "order on WhatsApp", "cart-nojs", cls="mo-ask")}.</p></noscript></section>
<section class="wrap" id="cartFull" style="padding-top:.5rem" hidden><div class="cart-grid studio">
  <div><div id="cartItems"></div>
    <form id="checkout" class="about-you cart-form" novalidate><h2>Your details</h2>
      <div class="two"><label><span>Your name</span><input type="text" id="cName" maxlength="60" autocomplete="name"></label>
      <label><span>Mobile number <span class="hint">(on WhatsApp, if you can)</span></span><input type="tel" id="cPhone" inputmode="tel" maxlength="16" autocomplete="tel" placeholder="e.g. 98765 43210"></label></div>
      <div class="opts" role="group" aria-label="Delivery"><button type="button" class="opt" data-deliv="ship" aria-pressed="true"><span>Ship to an address</span></button><button type="button" class="opt" data-deliv="pickup" aria-pressed="false"><span>{esc(CUSTOM.get("pickup", "Pick up in Bengaluru"))}<small>free</small></span></button></div>
      <div id="addrWrap" class="addr">
        <label class="sz"><span>Address <span class="hint">(house or flat, street, area, landmark)</span></span><textarea id="cAddr" rows="2" maxlength="240" autocomplete="street-address"></textarea></label>
        <div class="two"><label class="sz"><span>City</span><input type="text" id="cCity" maxlength="40" autocomplete="address-level2"></label>
        <label class="sz"><span>Pincode</span><input type="text" id="cPin" inputmode="numeric" maxlength="6" autocomplete="postal-code" placeholder="e.g. 560103"></label></div>
        <label class="sz"><span>Sending it straight to them? <span class="hint">(optional) their name and number</span></span><input type="text" id="cRecip" maxlength="80" autocomplete="off" placeholder="e.g. Riya, 98765 43210"></label></div>
      <div class="field" style="margin:0"><span class="lab" id="rushLab">How soon do you need it?</span>
      <div class="opts" role="group" aria-labelledby="rushLab"><button type="button" class="opt" data-rush="0" aria-pressed="true"><span>No rush<small>usually sent in 2 days</small></span></button><button type="button" class="opt" data-rush="1" aria-pressed="false"><span>Rush<small>+{rupee(cart["rush"])} for the whole order</small></span></button></div>
      <p class="hint-line">With no rush, we may take a day or two more to find just the right beads. With Rush, we promise to make your order within 48 hours, and we send it faster.</p></div>
      <details class="mo-more" id="cMore"><summary>Add an occasion, a date or a note <span class="hint">(optional)</span></summary>
      <div class="two"><label><span>Occasion <span class="hint">(optional)</span></span><select id="cOcc"><option value="">Choose…</option>{occ}</select></label>
      <label><span>Needed by <span class="hint">(optional)</span></span><input type="date" id="cBy"></label></div>
      <label class="sz"><span>Anything we should know? <span class="hint">(optional)</span></span><input type="text" id="cNote" maxlength="240" placeholder="e.g. It's a surprise, please message only me" autocomplete="off"></label>
      </details>
    </form></div>
  <div class="side"><div class="summary"><h2>Order total</h2>
    <div class="srow"><span class="k">Items</span><span class="v" id="sumItems"></span></div>
    <div id="sumRushRow" hidden><div class="srow"><span class="k">Rush</span><span class="v" id="sumRush"></span></div></div>
    <div class="srow"><span class="k">Shipping</span><span class="v" id="sumShip"></span></div>
    <div class="est"><span>Total</span><span class="amt" id="sumTotal"></span></div>
    <p class="muted" id="sumNote" style="font-size:.8rem"></p>
    <div id="payWrap">
      <button type="button" class="btn btn-primary" id="payBtn" style="width:100%;justify-content:center">Pay by UPI</button>
      <p class="pay-need" id="payNeed" role="alert" hidden></p>
      <div class="paybox" id="payBox" hidden>
        <p class="pay-step"><span class="n">1</span><span>Pay <b id="payAmt"></b> <small>Order ref <b id="payRef"></b></small></span></p>
        <a class="btn btn-primary" id="upiApp" href="#" style="width:100%;justify-content:center">Pay in my UPI app</a>
        <div class="upi-qr" id="upiQrWrap"><div id="upiQr" aria-label="UPI QR code"></div><p class="muted">Scan with any UPI app: Google Pay, PhonePe, Paytm, BHIM or your bank's app.</p></div>
        <p class="pay-need" id="upiStuck" role="status" hidden>App didn't open? That can happen inside apps like Instagram. Copy the UPI ID below, pay in your UPI app, then come back here.</p>
        <button type="button" class="linkish" id="qrToggle" hidden>Show a QR code to scan from another phone</button>
        <div class="upi-id"><span class="muted">UPI ID</span> <b>{esc(SITE.get("upi_id", ""))}</b> <button type="button" class="copy" data-copy="upi">Copy</button></div>
        <p class="muted pay-fine">This is the UPI ID of Drishty, who makes every piece.</p>
        <p class="muted pay-fine">If your app won't open the payment, pay <b id="payAmt2"></b> to this UPI ID and write <b id="payRef2"></b> in the note. <button type="button" class="linkish" data-copy="amt">Copy amount</button></p>
        <p class="pay-step"><span class="n">2</span><span>Tell us it's paid</span></p>
        <label class="sz"><span>UPI reference number <span class="hint">(optional, helps us find it faster)</span></span><input type="text" id="cUtr" maxlength="40" autocomplete="off"></label>
        <button type="button" class="btn btn-primary" id="paidBtn" style="width:100%;justify-content:center">I've paid, place my order</button>
        <div id="paidFail" role="alert" hidden><p class="pay-need">Your order didn't reach us. Check your connection and tap the button again. You don't need to pay twice.</p>
        <p class="pay-fine">Still stuck? {wa_link("Hi Colorblot! I've paid for my order.", "Send the order on WhatsApp", "paid-fallback", cls="mo-ask", extra='id="paidWa"')}</p></div>
      </div>
    </div>
    <p class="mo-help" style="text-align:center">Not sure about something? {wa_link("Hi Colorblot! I have a question about my cart: ", "Ask us on WhatsApp", "cart-question", cls="mo-ask", extra='id="cartAsk"')}</p>
    <p class="muted pay-fine">{esc(SITE['shipping_time'])} <a href="{pg.href('shipping-returns/')}">Shipping &amp; returns</a></p>
  </div></div>
</div></section>'''
    scripts = (f'<script>{design_data(pg)}window.CB_HEADLESS=true;window.CB_CART={json.dumps(cart, ensure_ascii=False)};window.CB_PAY={json.dumps(pay, ensure_ascii=False)};</script>'
               f'<script src="{pg.asset("static/design.js")}?v=14" defer></script><script src="{pg.asset("static/cart.js")}?v=3" defer></script>')
    html_text = layout(pg, "Your cart | Colorblot", "Your Colorblot cart: check your pieces, add your address and pay by UPI.", body, "dusk", scripts=scripts).replace('content="index,follow,max-image-preview:large"', 'content="noindex"')
    write(pg, html_text)
    written.remove(pg.path)

def design_data(pg):
    """the data design.js needs: stones, price grid, custom-pricing rules, shipping"""
    stones = [dict({k: s[k] for k in ("k","n","hex","tier","mean")}, pct=band_pct(s)) for s in STONES] + DESIGN_ONLY
    grid_prices = {}
    for r in PRICES: grid_prices.setdefault(r["type"], {})[r["tier"]] = r["price"]
    ship = {"fee": SITE["shipping_fee"], "free_above": SITE["free_shipping_over"], "pickup": CUSTOM.get("pickup", "Pick up in Bengaluru"), "time": SITE["shipping_time"]}
    rules = {k: v for k, v in CUSTOM.items() if not k.startswith("_")}
    return f'window.CB_STONES={json.dumps(stones)};window.CB_PRICES={json.dumps(grid_prices)};window.CB_RULES={json.dumps(rules, ensure_ascii=False)};window.CB_SHIP={json.dumps(ship, ensure_ascii=False)};'

def build_finder():
    pg = Page("gift-finder/")
    crumbs = [("Home",""),("Gift finder",pg.path)]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap" id="gfTop"><span class="eyebrow">Gift finder</span><h1>Not sure what to get? We'll help.</h1>
<p class="lede">Seven quick taps about who it's for, and we'll suggest three handmade pieces that suit them, with a picture of each and the price. Takes about a minute.</p></div>
<section class="wrap" style="padding-top:.5rem">{finder_widget(pg)}
<div id="gfResults" hidden></div>
<noscript><p>The gift finder needs JavaScript. You can also {wa_link("Hi Colorblot! I'm looking for a gift. Can you help me choose?", "ask us on WhatsApp", "gift-finder-help", cls="")} and Drishty will suggest something.</p></noscript>
</section>'''
    scripts = finder_scripts(pg)
    write(pg, layout(pg, "Gift finder: the right handmade jewellery gift | Colorblot",
        "Not sure what to gift? Answer a few quick questions and get three handmade jewellery ideas with a preview and price. Bengaluru, ships across India.",
        body, "dusk", [crumbs_ld(crumbs)], scripts=scripts))

# ---------------------------------------------------------------------------------------------
# Pages for search: gifts by recipient, birthstones by month, Morse code translator.
# Their drawings, prices and reasons come from the gift finder and designer themselves:
# tools/render_ideas.js runs design.js + finder.js in Node at build time (src/ideas.json is the
# last good output, used if Node isn't available).
# ---------------------------------------------------------------------------------------------
GIFT_PAGES = [
 dict(slug="for-sister", who="sister", noun="your sister", short="Sister",
      answers=dict(who="sister", occ="birthday", budget="1000", style="simple", colour="pink", wears="bracelet", page=True),
      h1="Gifts for your sister: handmade jewellery she'll actually wear",
      lede="The best gifts for a sister are personal but easy to wear every day: a stone bracelet with a little charm, a dainty pendant, or matching bracelets so you both wear one. Here are three ideas, with prices.",
      tips=["Hide a word in Morse code, like SIS, her name or a date only you two know.", "Get matching bracelets, one for her and one for you. Sisters keep wearing these.", "Not sure of her colour? Pick her birthstone, or let Drishty choose."],
      faqs=[("What is a good gift for my sister?", "Something she can wear every day that still feels personal: a bracelet that spells a word in Morse code, a stone bracelet with a small charm, or a pair of matching bracelets. Most of these cost ₹500–₹1,000."),
            ("What can I gift my sister on Rakhi or Bhai Dooj?", "Matching bracelets (one for her, one for you) or a Morse code bracelet that says SIS are both popular. Message us a week ahead so we have time to make it."),
            ("Can you add her name?", "Yes. We can spell it in Morse code or in letter beads. Try it in <a href=\"{design}\">Design your piece</a>.")]),
 dict(slug="for-mum", who="mum", noun="your mum", short="Mum",
      answers=dict(who="mum", occ="birthday", budget="2000", style="classic", colour="purple", wears="necklace", word="MAA", page=True),
      h1="Gifts for your mum: handmade jewellery with meaning",
      lede="For mums, a piece that carries a word or a stone she loves works best: a bracelet that spells “MAA” in Morse code, a dainty pendant she can wear with a saree or a kurta, or matching mother and daughter bracelets.",
      tips=["Spell MAA, AMMA or her name in Morse code.", "Matching mother and daughter bracelets: one for her, one for you.", "Pick her birthstone so the piece is hers alone."],
      faqs=[("What is a meaningful gift for my mother?", "Jewellery with a hidden message is a favourite: a Morse code bracelet that spells MAA, or a piece in her birthstone. Both are made by hand to order."),
            ("What can I gift my mum for her birthday?", "A dainty pendant in her birthstone, or a bracelet that spells MAA in Morse code. Add a gift box and a handwritten note for ₹99."),
            ("Can you make matching bracelets for me and my mum?", "Yes, as a mother and daughter set, each in its own wrist size. Try it in <a href=\"{design}\">Design your piece</a>.")]),
 dict(slug="for-wife", who="partner-f", noun="your wife or girlfriend", short="Wife or girlfriend",
      answers=dict(who="partner-f", occ="anniversary", budget="2000", style="classic", colour="red", wears="necklace", page=True),
      h1="Anniversary and birthday gifts for your wife or girlfriend",
      lede="For a partner, the gifts that land best say something only the two of you understand: a bracelet that spells your date or a private word in Morse code, his-and-hers matching bracelets, or a pendant in her birthstone.",
      tips=["Spell your anniversary date (for example 1402) in Morse code.", "Get his-and-hers bracelets that say the same word.", "Add a gift box and a note for ₹99."],
      faqs=[("What is a romantic jewellery gift for my wife?", "A Morse code bracelet that spells a word or date that means something to you both. It looks like a simple beaded bracelet, and only you two know what it says."),
            ("What should I gift my girlfriend for our anniversary?", "His-and-hers bracelets with the same secret word, or a dainty pendant in her birthstone. Order about a week ahead."),
            ("Can I see the design before you make it?", "Yes. <a href=\"{design}\">Design your piece</a> draws a preview as you choose, and we send a photo before shipping.")]),
 dict(slug="for-husband", who="partner-m", noun="your husband or boyfriend", short="Husband or boyfriend",
      answers=dict(who="partner-m", occ="anniversary", budget="2000", style="simple", colour="unsure", wears="bracelet", page=True),
      h1="Jewellery gifts for your husband or boyfriend",
      lede="Men tend to wear jewellery that is low-key: stone beads on a black cord, or a bracelet that secretly spells a word in Morse code. Tiger's eye and lapis lazuli are the stones men pick most.",
      tips=["A black cord with a sliding knot fits any wrist and looks good with a watch.", "Spell your date, his initials or a private word in Morse code.", "Get a matching one for yourself."],
      faqs=[("What jewellery can I gift my husband?", "A beaded bracelet on a black cord in tiger's eye or lapis lazuli, or a Morse code bracelet that spells a word or date. Both are simple enough to wear every day."),
            ("Do you make bracelets for men?", "Yes. Choose “For him” in <a href=\"{design}\">Design your piece</a> for men's sizes (18–21 cm) and a matte black finish."),
            ("What's a good anniversary gift for my boyfriend?", "His-and-hers Morse code bracelets with the same word or your date.")]),
 dict(slug="for-best-friend", who="friend", noun="your best friend", short="Best friend",
      answers=dict(who="friend", occ="birthday", budget="1000", style="fun", colour="blue", wears="bracelet", word="BFF", page=True),
      h1="Gifts for your best friend: matching bracelets and more",
      lede="For a best friend, matching bracelets are the classic: one for her, one for you, spelling a word only you two get. A charm bracelet or a beaded anklet are fun alternatives.",
      tips=["Spell BFF, a nickname or an inside joke in Morse code.", "Order a set of 2, 3 or 4 for your group, each in its own size.", "Add a star or evil-eye charm."],
      faqs=[("What is a good gift for my best friend?", "Matching bracelets, one for each of you, with a word in Morse code or letter beads. Sets of 2 to 4 bracelets get 10% off each."),
            ("Can you make friendship bracelets for a group?", "Yes, 2 to 4 matching bracelets. Choose “Sisters / friends” in <a href=\"{design}\">Design your piece</a>."),
            ("What can I gift a friend under ₹500?", "A beaded phone charm, simple drop earrings or a single beaded bracelet.")]),
 dict(slug="for-daughter", who="daughter", noun="your daughter", short="Daughter",
      answers=dict(who="daughter", occ="birthday", budget="1000", style="fun", colour="pink", wears="bracelet", page=True),
      h1="Gifts for your daughter: bracelets made to her size",
      lede="For daughters, a bracelet made to her wrist size works at any age: with her name in letter beads, a little flower charm, or as matching mother and daughter bracelets.",
      tips=["We make wrist sizes from 11 cm, so it fits a child.", "Put her name or initials in letter beads.", "Matching mother and daughter bracelets."],
      faqs=[("What jewellery can I gift my daughter?", "A bracelet made to her wrist size with her name in letter beads or a small charm, or matching mother and daughter bracelets."),
            ("Do you make bracelets for kids?", "Yes, from 11 cm wrist size. Measure her wrist with a strip of paper and tell us in <a href=\"{design}\">Design your piece</a>."),
            ("Do you also run a kids' workshop?", "Yes, a Sunday flower-making workshop in Bengaluru for ages 8–18. See <a href=\"{workshops}\">Workshops</a>.")]),
 dict(slug="for-dad-or-brother", who="man", noun="your dad or brother", short="Dad or brother",
      answers=dict(who="man", occ="birthday", budget="1000", style="simple", colour="unsure", wears="bracelet", word="PAPA", page=True),
      h1="Gifts for your dad or brother",
      lede="For dads and brothers, keep it simple: stone beads on a black cord, or a bracelet that spells a word in Morse code, like PAPA, BRO or a date.",
      tips=["Tiger's eye and lapis lazuli are the most popular stones for men.", "Spell PAPA or BRO in Morse code.", "A black cord with a sliding knot fits any wrist."],
      faqs=[("What can I gift my brother?", "A beaded bracelet on a black cord, or a Morse code bracelet that spells BRO or his name."),
            ("What jewellery can I gift my dad?", "A tiger's eye bracelet on a black cord, or a bracelet that spells PAPA in Morse code."),
            ("Do you make men's sizes?", "Yes, 18–21 cm and larger on request.")]),
 dict(slug="for-colleague-under-500", who="colleague", noun="a colleague", short="Colleague (under ₹500)",
      answers=dict(who="colleague", occ="christmas", budget="500", style="unsure", colour="green", wears="unsure", page=True),
      h1="Gifts for a colleague under ₹500",
      lede="For a colleague, pick something useful that suits anyone: a beaded phone charm, a bag charm or simple drop earrings. Several of our pieces cost ₹500 or less.",
      tips=["A phone charm works even if they don't wear jewellery.", "Order a few at once for a team.", "Add a gift box and a note."],
      faqs=[("What is a good Secret Santa gift under ₹500?", "A beaded phone charm, simple drop earrings or a single beaded bracelet, all handmade in Bengaluru."),
            ("Can I order gifts for my whole team?", "Yes. Message us on WhatsApp with the number and budget and we'll suggest a mix."),
            ("How long does it take?", SITE["shipping_time"])]),
]
BIRTH_INFO = {  # month: (stone(s), about, our stone key or None, note when we use a stand-in)
 1:("Garnet", "Garnet is a deep red stone.", "garnet", ""),
 2:("Amethyst", "Amethyst is the purple variety of quartz.", "amethyst", ""),
 3:("Aquamarine", "Aquamarine is a pale blue to blue-green stone.", None, ""),
 4:("Diamond", "Diamond is the hardest natural stone.", "clear-quartz", "For an everyday, affordable piece we make April birthstone jewellery with clear quartz, which has the same clear sparkle."),
 5:("Emerald", "Emerald is a rich green stone.", "green-aventurine", "For an everyday, affordable piece we make May birthstone jewellery with green aventurine, a green stone with a soft shimmer."),
 6:("Pearl", "Pearls grow inside shellfish. We use freshwater pearls, so no two are quite the same.", "freshwater-pearl", ""),
 7:("Ruby", "Ruby is a deep red stone.", None, ""),
 8:("Peridot", "Peridot is an olive to lime green stone.", None, ""),
 9:("Sapphire", "Sapphire is a deep blue stone.", "lapis-lazuli", "For an everyday, affordable piece we make September birthstone jewellery with lapis lazuli, a deep blue stone flecked with gold."),
 10:("Opal", "Opal is known for its flashes of colour.", None, ""),
 11:("Citrine", "Citrine is the golden-yellow variety of quartz.", "citrine", ""),
 12:("Turquoise", "Turquoise is a blue-green stone.", "turquoise", ""),
}
MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"]
TRANSLATOR_WORDS = ["MAA", "LOVE", "SIS", "BFF", "PAPA", "BRO", "HOPE", "1402"]
MORSE_PY = {"A":".-","B":"-...","C":"-.-.","D":"-..","E":".","F":"..-.","G":"--.","H":"....","I":"..","J":".---","K":"-.-","L":".-..","M":"--","N":"-.","O":"---","P":".--.","Q":"--.-","R":".-.","S":"...","T":"-","U":"..-","V":"...-","W":".--","X":"-..-","Y":"-.--","Z":"--..","0":"-----","1":".----","2":"..---","3":"...--","4":"....-","5":".....","6":"-....","7":"--...","8":"---..","9":"----."}
def to_morse(w): return " ".join("/" if c == " " else MORSE_PY.get(c, "") for c in w.upper())

IDEAS = {}
def render_ideas():
    """run the gift finder + designer in Node; fall back to the last good src/ideas.json"""
    global IDEAS
    shop = [{"code":p["code"],"title":p["title"],"price":p["num"],"cat":p["cat"],"color":p["color"],"featured":bool(p.get("featured")),"thumb":"","path":""} for p in CATALOG if p["num"]]
    designs = []
    for m, (nm, about, key, note) in BIRTH_INFO.items():
        if not key: continue
        designs += [{"key":f"b{m}-bracelet","cfg":{"who":"her","type":"Bracelet","style":"beads","stone":key,"finish":"gold","month":str(m)}},
                    {"key":f"b{m}-pendant","cfg":{"who":"her","type":"Necklace","style":"minimal","stone":key,"finish":"gold","month":str(m)}},
                    {"key":f"b{m}-morse","cfg":{"who":"her","type":"Bracelet","style":"morse","stone":key,"finish":"gold","month":str(m),"vals":{"#morseWord":"LOVE"}}}]
    designs += [{"key":f"t-{w}","cfg":{"who":"her","type":"Bracelet","style":"morse","stone":"amethyst","finish":"gold","vals":{"#morseWord":w}}} for w in TRANSLATOR_WORDS]
    designs += [{"key":"v-" + g["k"], "cfg":g["cfg"]} for g in VALENTINES]
    data = {"data": design_data(Page("")), "shop": shop, "finder": [{"key": g["slug"], "answers": g["answers"]} for g in GIFT_PAGES], "designs": designs}
    tmp_in, tmp_out, keep = "/tmp/cb_ideas_in.json", "/tmp/cb_ideas_out.json", os.path.join(SRC, "ideas.json")
    json.dump(data, open(tmp_in, "w"))
    try:
        r = subprocess.run(["node", os.path.join(ROOT, "tools", "render_ideas.js"), tmp_in, tmp_out], capture_output=True, text=True, timeout=120)
        if r.returncode: raise RuntimeError(r.stderr[-500:])
        IDEAS = json.load(open(tmp_out)); shutil.copy(tmp_out, keep); print(r.stdout.strip())
    except Exception as e:
        warnings.append(f"ideas: Node render failed ({str(e)[:120]}); using src/ideas.json")
        IDEAS = json.load(open(keep)) if os.path.exists(keep) else {"finder": {}, "designs": {}}

def idea_card(pg, c, i, for_txt, kind="gift-page", badge="Our top pick"):
    price = rupee(c["price"]) if c["price"] is not None else "Quoted on WhatsApp"
    ship = "" if c["price"] is None else ("Free shipping" if c["price"] > SITE["free_shipping_over"] else f"+ {rupee(SITE['shipping_fee'])} shipping, or free pickup")
    link = pg.href("design-your-piece/") + c["link"]
    msg = (f"Hi Colorblot! I saw this idea on your website and have a question about it:\n• {c['title']}\n• {c['label']}, {c.get('stone','')}, {c.get('finish','')}"
           + (f"\n• Word: {c['word']} = {c['morse']}" if c.get("word") else "") + f"\n• Price shown: {price}\n\nIt's for {for_txt}.\nSee the design: {absu('design-your-piece/')}{c['link']}")
    why = "".join(f"<li>{esc(w)}</li>" for w in c.get("why", []))
    order = cart_btn(pg, {"k": "design", "link": c["link"], "title": c["title"]}, "Order this", go=True) if c["price"] is not None else ""
    return f'''<article class="gf-idea{' top' if i == 0 else ''}">{f'<span class="gf-badge">{badge}</span>' if i == 0 else ''}<div class="gf-pic">{c['svg']}</div>
<div class="gf-body"><h3>{esc(c['title'])}</h3><div class="gf-price">{price}{f' <small>{ship}</small>' if ship else ''}</div>{f'<ul class="gf-why">{why}</ul>' if why else ''}
<div class="cta">{order}<a class="btn btn-ghost" href="{esc(link)}">Change something</a></div>
<p class="mo-help">{wa_link(msg, "Ask a question", kind, cls="mo-ask")}</p></div></article>'''

def build_gift_pages():
    hub = Page("gifts/")
    for g in GIFT_PAGES:
        res = IDEAS.get("finder", {}).get(g["slug"])
        if not res: warnings.append(f"no ideas for {g['slug']}"); continue
        path = f"gifts/{g['slug']}/"; pg = Page(path)
        crumbs = [("Home",""),("Gift guide","gifts/"),(f"For {g['short'].lower()}", path)]
        by_code = {p["code"]: p for p in CATALOG}
        ready = [by_code[r["code"]] for r in res["ready"] if r["code"] in by_code]
        others = [x for x in GIFT_PAGES if x is not g]
        body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Gift ideas · {esc(g['short'])}</span><h1>{esc(g['h1'])}</h1><p class="lede">{esc(g['lede'])}</p>
<p style="margin-top:1rem"><a class="btn btn-primary" href="{pg.href('gift-finder/')}?who={g['who']}">Get ideas picked for {esc(g['noun'])}</a></p></div>
<section class="wrap"><div class="gf-head"><span class="eyebrow">Three ideas</span><h2>What we'd make for {esc(g['noun'])}</h2>
<p class="muted">Each one drawn from our designer, with today's price. Order it as it is, or change the stone, colour or word.</p></div>
<div class="gf-ideas">{"".join(idea_card(pg, c, i, g['noun']) for i, c in enumerate(res['picks']))}</div></section>
<section class="wrap"><h2 style="font-size:1.8rem">Ways to make it personal</h2><ul class="tips">{"".join(f"<li>{esc(t)}</li>" for t in g['tips'])}</ul></section>
{f'<section class="wrap"><div class="sec-head"><div><span class="eyebrow">Ready to ship</span><h2>Already made, ships in 2 days</h2></div></div>{grid(pg, ready)}</section>' if ready else ""}
<section class="wrap"><h2 style="font-size:1.8rem;margin-bottom:.8rem">Questions</h2>{faq_html(g['faqs'], pg)}</section>
<section class="wrap"><p class="muted">More gift ideas: {" · ".join(f'<a href="{pg.href("gifts/" + o["slug"] + "/")}">For {esc(o["short"].lower())}</a>' for o in others)} · <a href="{pg.href('birthstones/')}">Birthstone jewellery</a> · <a href="{pg.href('gift-finder/')}">Gift finder</a></p></section>'''
        ld = [crumbs_ld(crumbs), faq_ld(fill_links(g["faqs"])),
              {"@context":"https://schema.org","@type":"ItemList","name":g["h1"],"itemListElement":[{"@type":"ListItem","position":i+1,"name":c["title"],"url":absu("design-your-piece/") + c["link"]} for i, c in enumerate(res["picks"])]}]
        head = g['h1'].split(':')[0]
        title = f"{head} — handmade jewellery ideas | Colorblot" if len(head) < 34 else f"{head} | Colorblot"
        write(pg, layout(pg, title, g["lede"][:160].rsplit(" ", 1)[0] + "…", body, "dusk", ld))

def build_birthstones():
    hubpg = Page("birthstones/")
    rows = []
    b_price = lambda m, k: (IDEAS.get("designs", {}).get(f"b{m}-{k}") or {}).get("price")
    for m, (nm, about, key, note) in BIRTH_INFO.items():
        st = next((s for s in STONES if s["k"] == key), None)
        rows.append(f'<tr><th><a href="{hubpg.href("birthstones/" + MONTHS[m-1].lower() + "/")}">{MONTHS[m-1]}</a></th><td>{nm}{f'<br><small class="muted">we use {esc(st["n"].lower())}</small>' if note else ""}</td><td>{rupee(b_price(m, "bracelet")) if st and b_price(m, "bracelet") else "Ask us"}</td><td>{rupee(b_price(m, "pendant")) if st and b_price(m, "pendant") else "Ask us"}</td></tr>')
    crumbs = [("Home",""),("Birthstones","birthstones/")]
    body = crumbs_html(hubpg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Birthstones</span><h1>Birthstone jewellery by month</h1>
<p class="lede">Every month has a birthstone: garnet for January, amethyst for February, aquamarine for March, diamond for April, emerald for May, pearl for June, ruby for July, peridot for August, sapphire for September, opal for October, citrine for November and turquoise for December. We make birthstone bracelets, pendants and earrings by hand in {SITE['city']}.</p></div>
<section class="wrap"><table class="spec bs-table"><thead><tr><th>Month</th><th>Birthstone</th><th>Bracelet</th><th>Necklace</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<p class="muted" style="margin-top:1rem">For April, May and September we use clear quartz, green aventurine and lapis lazuli so the pieces stay affordable for everyday wear. For March, July, August and October, message us and Drishty will find the closest match she can source.</p>
<p style="margin-top:1rem"><a class="btn btn-primary" href="{hubpg.href('design-your-piece/')}">Design a birthstone piece</a> <a class="btn btn-ghost" href="{hubpg.href('stones/')}">Stones and their meanings</a></p></section>'''
    write(hubpg, layout(hubpg, "Birthstone jewellery gifts by month: bracelets & necklaces | Colorblot",
        "Birthstone for every month, from January garnet to December turquoise, and handmade birthstone bracelets, pendants and earrings from Bengaluru.", body, "dusk",
        [crumbs_ld(crumbs), faq_ld([("What are the birthstones for each month?", "January garnet, February amethyst, March aquamarine, April diamond, May emerald, June pearl, July ruby, August peridot, September sapphire, October opal, November citrine, December turquoise.")])]))
    for m, (nm, about, key, note) in BIRTH_INFO.items():
        mon = MONTHS[m-1]; path = f"birthstones/{mon.lower()}/"; pg = Page(path)
        st = next((s for s in STONES if s["k"] == key), None)
        crumbs = [("Home",""),("Birthstones","birthstones/"),(mon, path)]
        if st:
            made = [IDEAS.get("designs", {}).get(f"b{m}-{k}") for k in ("bracelet", "pendant", "morse")]
            titles = [f"{st['n']} bracelet", f"{st['n']} pendant necklace", f"{st['n']} and a secret word in Morse code"]
            whys = [[f"{st['n']} beads strung by hand, in her size."], ["A single stone on a fine chain, light enough to wear every day."], ["Shown spelling LOVE. Change it to her name, initials or a date: the birthstone sits between the letters."]]
            cards = "".join(idea_card(pg, dict(c, title=titles[i], why=whys[i], stone=st["n"], finish="Gold-tone"), i, f"a {mon} birthday", "birthstone") for i, c in enumerate(made) if c)
            shop = [p for p in CATALOG if any(s["k"] == key for s in p.get("stones", []))][:8]
            lede = f"{mon}'s birthstone is {nm.lower() if nm != 'Pearl' else 'pearl'}. {note or about} We make {st['n'].lower()} bracelets, pendants and earrings by hand in {SITE['city']}, from {rupee(min(c['price'] for c in made if c and c['price']))}."
            faqs = [(f"What is the birthstone for {mon}?", f"{nm}. {about}"),
                    (f"What does {st['n'].lower()} mean?", f"Traditionally, {st['mean'].lower()}. We share stone meanings as tradition, not as health claims."),
                    (f"How do I care for {st['n'].lower()} jewellery?", st.get("care", "Wipe with a soft dry cloth and keep it away from perfume and water.")),
                    (f"Can you add a name to a {mon} birthstone bracelet?", "Yes, in Morse code or letter beads. Try it in <a href=\"{design}\">Design your piece</a>.")]
            faqs.insert(1, (f"What is a good {mon} birthstone gift for a sister or mum?", f"A {st['n'].lower()} bracelet ({rupee(b_price(m, 'bracelet'))}) if you know roughly how big her wrist is, or a pendant necklace ({rupee(b_price(m, 'pendant'))}) if you don't. We can add a gift box with a handwritten note for {rupee(next(e['price'] for e in CUSTOM['extras'] if e['k'] == 'box'))}."))
            extra = f'<p style="margin-top:1rem"><a class="btn btn-primary" href="{pg.href("design-your-piece/")}?stone={key}">Design with {esc(st["n"].lower())}</a></p><p class="muted" style="margin-top:.5rem">More about <a href="{pg.href("stones/" + key + "/")}">{esc(st["n"])}</a>.</p>'
            ideas = f'<section class="wrap"><div class="gf-head"><span class="eyebrow">{mon} birthstone ideas</span><h2>What we make with {esc(st["n"].lower())}</h2><p class="muted">Drawn from our designer, with today’s price. Change the size, finish or word before you order.</p></div><div class="gf-ideas">{cards}</div></section>'
            shop_html = f'<section class="wrap"><div class="sec-head"><div><span class="eyebrow">Ready to ship</span><h2>{esc(st["n"])} pieces in the shop</h2></div></div>{grid(pg, shop)}</section>' if shop else ""
        else:
            lede = f"{mon}'s birthstone is {nm.lower()}. {about} We don't keep {nm.lower()} in stock yet: message us and Drishty will find the closest match she can source, or design a piece in another stone."
            faqs = [(f"What is the birthstone for {mon}?", f"{nm}. {about}"),
                    (f"Do you make {nm.lower()} jewellery?", f"Not from stock yet. Message us on WhatsApp and Drishty will look for {nm.lower()} or the closest match.")]
            msg = f"Hi Colorblot! I'm looking for a {mon} birthstone ({nm.lower()}) piece. Can you source it?"
            extra = ""; ideas = f'<section class="wrap"><p>{wa_link(msg, f"Ask about {nm.lower()} on WhatsApp", "birthstone")}</p></section>'; shop_html = ""
        nav = " · ".join(f'<a href="{pg.href("birthstones/" + x.lower() + "/")}">{x}</a>' if x != mon else f"<b>{x}</b>" for x in MONTHS)
        body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Birthstone · {mon}</span><h1>{mon} birthstone jewellery: {esc(nm.lower())}</h1><p class="lede">{esc(lede)}</p>{extra}</div>
{ideas}{shop_html}
<section class="wrap"><h2 style="font-size:1.8rem;margin-bottom:.8rem">Questions</h2>{faq_html(faqs, pg)}</section>
<section class="wrap"><p class="muted">Other months: {nav}</p><p class="muted">Looking for a gift? <a href="{pg.href('gift-finder/')}">Try the gift finder</a>.</p></section>'''
        what = f"{st['n'].lower()} bracelets & necklaces" if st else nm.lower()
        write(pg, layout(pg, f"{mon} birthstone gifts: {what} | Colorblot", trim_desc(lede), body, "dusk", [crumbs_ld(crumbs), faq_ld(fill_links(faqs))]))

def build_translator():
    pg = Page("morse-code-translator/")
    crumbs = [("Home",""),("Morse code translator", pg.path)]
    D = IDEAS.get("designs", {})
    first = D.get("t-LOVE", {})
    letters = "".join(f'<tr><th>{c}</th><td class="mc">{MORSE_PY[c]}</td></tr>' for c in MORSE_PY)
    words = "".join(f'<li><a href="{pg.href("design-your-piece/")}{esc(D[f"t-{w}"]["link"])}"><b>{w}</b> <span class="mc">{to_morse(w)}</span></a></li>' for w in TRANSLATOR_WORDS if f"t-{w}" in D)
    faqs = [("How do you write I love you in Morse code?", "I LOVE YOU is <code>.. / .-.. --- ...- . / -.-- --- ..-</code>. Each letter is a group of dots and dashes, and a slash marks the gap between words."),
            ("What is SOS in Morse code?", "SOS is <code>... --- ...</code>: three dots, three dashes, three dots."),
            ("How do you read a Morse code bracelet?", "Round beads are dots and long tube beads are dashes. A stone bead sits between letters, so you read each group of beads between two stones as one letter."),
            ("Can numbers be written in Morse code?", "Yes. Every digit is five symbols, for example 1 is <code>.----</code> and 0 is <code>-----</code>, so dates like 1402 work well on a bracelet."),
            ("How do I send someone a secret message in Morse code?", "Type it above and tap “Send on WhatsApp”. Your friend sees the dots and dashes and gets a link that shows what they say when they tap."),
            ("Can you make my word into a bracelet?", "Yes. Type it above and tap “Make this bracelet”, or go to <a href=\"{morse}\">the Morse code bracelet</a>.")]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Free tool</span><h1>Morse code translator</h1>
<p class="lede">Type any word, name or date to see it in Morse code, as dots and dashes and as beads on a bracelet. In Morse code, each letter is a short pattern of dots (short signals) and dashes (long signals).</p></div>
<section class="wrap"><div class="mt-tool">
  <label class="gf-in"><span>Your word, name or date</span><input type="text" id="mtIn" maxlength="30" value="LOVE" autocomplete="off" aria-label="Text to translate"></label>
  <div class="mt-out" aria-live="polite"><code id="mtCode">{to_morse("LOVE")}</code><button type="button" class="btn btn-ghost" id="mtCopy">Copy</button></div>
  <div class="mt-share" id="mtShare"><p><b>Send someone a secret message.</b> They see the dots and dashes first, then tap to find out what it says.</p>
  <div class="cta"><a class="btn btn-wa" id="mtSend" href="https://wa.me/" target="_blank" rel="noopener">Send on WhatsApp</a><button type="button" class="btn btn-ghost" id="mtCopyMsg">Copy message</button></div></div>
  <p class="muted" id="mtLong" hidden>A bracelet fits up to 12 letters, so this one works best as a message.</p>
  <div id="mtBead"><div class="preview" id="mtPic">{first.get("svg", "")}</div>
  <p style="margin-top:1rem"><a class="btn btn-primary" id="mtMake" href="{pg.href("design-your-piece/")}{esc(first.get("link", "?morse=1"))}">Make this bracelet</a> <span class="muted" id="mtPrice">{("From " + rupee(first["price"])) if first.get("price") else ""}</span></p></div>
</div></section>
<section class="wrap"><h2 style="font-size:1.8rem">Popular words</h2><ul class="mt-words">{words}</ul></section>
<section class="wrap"><h2 style="font-size:1.8rem">The Morse code alphabet</h2><p class="muted">Letters A–Z and numbers 0–9. A dot is a short signal, a dash is a long one.</p>
<table class="spec mt-table"><tbody>{letters}</tbody></table></section>
<section class="wrap"><h2 style="font-size:1.8rem;margin-bottom:.8rem">Questions</h2>{faq_html(faqs, pg)}</section>'''
    ld = [crumbs_ld(crumbs), faq_ld(fill_links(faqs)), {"@context":"https://schema.org","@type":"WebApplication","name":"Morse code translator","url":absu(pg.path),
          "applicationCategory":"UtilitiesApplication","operatingSystem":"Any","offers":{"@type":"Offer","price":0,"priceCurrency":"INR"},"publisher":{"@id":ORG_ID}}]
    scripts = translator_scripts(pg)
    write(pg, layout(pg, "Morse code translator: words as dots, dashes & beads | Colorblot",
        "Free Morse code translator: type a word, name or date and see it as dots and dashes and as a beaded bracelet. With the full A–Z and 0–9 Morse alphabet.", body, "dusk", ld, scripts=scripts))

def translator_scripts(pg):
    return (f'<script>{design_data(pg)}window.CB_HEADLESS=true;window.CB_DESIGNER={json.dumps(pg.href("design-your-piece/"))};window.CB_CART_URL={json.dumps(pg.href("cart/"))};window.CB_SECRET={json.dumps(pg.href("secret-message/"))};</script>'
            f'<script src="{pg.asset("static/design.js")}?v=14" defer></script><script src="{pg.asset("static/translator.js")}?v=2" defer></script>')

def build_secret():
    """/secret-message/#…: what a friend opens from the translator's "Send on WhatsApp". noindex and not in the sitemap."""
    pg = Page("secret-message/")
    tr = pg.href("morse-code-translator/")
    body = f'''
<div class="page-head wrap" style="text-align:center"><span class="eyebrow">For your eyes only</span><h1>You have a secret message</h1></div>
<section class="wrap" style="padding-top:.5rem"><div class="mt-tool sm-tool">
  <div id="smBox" hidden><p class="muted">It's in Morse code. Each group of dots and dashes is one letter. Can you read it?</p>
  <div class="sm-code" id="smCode"></div>
  <button type="button" class="btn btn-primary" id="smShow">Show me what it says</button>
  <p class="vh" id="smSaid" role="status"></p>
  <div id="smAfter" hidden>
    <div class="cta"><a class="btn btn-primary" href="{tr}">Send one back</a></div>
    <div id="smBead"><p class="sm-line">We also make Morse messages you can wear. Here is yours in beads: small bead for a dot, tube for a dash.</p>
    <div class="preview" id="smPic"></div>
    <div class="cta"><a class="btn btn-ghost" id="smMake" href="{pg.href("design-your-piece/")}">Make it a bracelet</a></div></div>
  </div></div>
  <div id="smNone"><p class="lede">We couldn't find a message in this link. Ask your friend to send it again, or write one yourself.</p>
  <div class="cta"><a class="btn btn-primary" href="{tr}">Write a secret message</a></div></div>
</div></section>'''
    html_text = layout(pg, "You have a secret message", "Someone wrote you something in Morse code. Tap to see what it says.", body, "dusk", scripts=translator_scripts(pg), og_img="img/retouched/CB-B07.jpg").replace('content="index,follow,max-image-preview:large"', 'content="noindex"')
    write(pg, html_text)
    written.remove(pg.path)

# Valentine's gifts: everything here can be ordered through Design your piece at the normal prices. "cfg" is the design
# (see design.js), "sec" the section it sits in. Title and reasons are ours; the drawing and price come from the designer.
VALENTINES = [
 dict(k="youme", sec="two", title="You & Me",
      cfg=dict(who="pair", type="Bracelet", style="morse", stone="rose-quartz", stone2="tigers-eye", finish="gold", wrist="16", wrist2="19", vals={"#morseWord":"YOU","#morseWord2":"ME"}),
      why=["Two bracelets, one word each. Hers says YOU, his says ME.", "Or put your name on their wrist, and theirs on yours."]),
 dict(k="date", sec="two", title="Our Date",
      cfg=dict(who="pair", type="Bracelet", style="morse", stone="garnet", finish="gold", wrist="16", wrist2="19", vals={"#morseWord":"1402"}),
      why=["The day you met, spelled out in dots and dashes. This one says 1402, for 14 February.", "Day and month fit best. Prefer just one bracelet? It's {one}."]),
 dict(k="swap", sec="two", title="One Bead of Yours",
      cfg=dict(who="pair", type="Bracelet", style="beads", stone="amethyst", stone2="lapis-lazuli", swap="1", finish="silver", wrist="16", wrist2="19"),
      why=["You each choose a stone. Then we swap one bead, so a little of you goes wherever they go.", "A good one if you're in different cities."]),
 dict(k="births", sec="one", title="Both Your Birthstones",
      cfg=dict(who="her", type="Bracelet", style="beads", stone="garnet", stone2="citrine", finish="gold", wrist="16"),
      why=["Your month and theirs, bead by bead on one bracelet. This one is January and November.", "Your month isn't in the list? Ask us for the closest match."]),
 dict(k="him", sec="one", title="A Secret for Him",
      cfg=dict(who="him", type="Bracelet", style="morse", stone="tigers-eye", finish="black", wrist="19", vals={"#morseWord":"JAAN"}),
      why=["Tiger's eye on black cord, saying something only he can read.", "Quiet enough for someone who doesn't usually wear jewellery."]),
 dict(k="phone", sec="one", title="A Phone Charm That Says US",
      cfg=dict(who="her", type="Phone charm", style="morse", stone="rose-quartz", finish="gold", vals={"#morseWord":"US"}),
      why=["For someone who'd never wear a bracelet but is always on their phone.", "Two letters is all it needs."]),
 dict(k="set", sec="more", title="Rose Quartz, Head to Wrist",
      cfg=dict(who="her", type="Set", style="brace-ear", stone="rose-quartz", finish="gold", wrist="16"),
      why=["A bracelet and earrings in the stone people have long linked with love.", "The easy choice when you don't know their size: we can make the bracelet adjustable."]),
 dict(k="pendant", sec="more", title="A Heart to Wear Every Day",
      cfg=dict(who="her", type="Necklace", style="minimal", stone="garnet", finish="gold", len="45", extras={"charm":True}, charm="heart"),
      why=["A dainty garnet necklace with a little red heart.", "Swap the garnet for her birthstone if you know her month."]),
 dict(k="bff", sec="more", title="Galentine's Trio",
      cfg=dict(who="friends", count=3, type="Bracelet", style="morse", stone="glass", finish="gold", wrist="16", vals={"#morseWord":"BFF"}),
      why=["Three matching bracelets for the people who heard about every date.", "Pick any word. An old nickname works better than BFF."]),
]
VAL_WORDS = ["US", "HOME", "JAAN", "ISHQ", "ALWAYS", "MINE", "SAATH", "1402"]

def telegram(to, frm, lines, word):
    """the telegram that goes in the box: message in capitals, STOP for full stops, and the key to the bracelet"""
    code = "".join(f'<span class="tg-l"><span class="tg-c">{"".join("<i></i>" if x == "." else "<b></b>" for x in MORSE_PY[c])}</span>{c}</span>' for c in word)
    return f'''<figure class="telegram" aria-label="Sample telegram"><div class="tg-head"><span>Telegram</span><small>Colorblot</small></div>
<dl><dt>To</dt><dd>{esc(to)}</dd><dt>From</dt><dd>{esc(frm)}</dd></dl>
<p>{"<br>".join(esc(l) for l in lines)}</p><div class="tg-key"><small>How to read your bracelet</small><div>{code}</div></div></figure>'''

def build_valentines():
    c = next((x for x in LIVE_COLLS if x["tag"] == "valentines"), None)
    if not c: return
    pg = Page(c["path"]); items = coll_items(c)
    crumbs = [("Home",""),("Gift guide","gifts/"),(c["name"], c["path"])]
    ex = {e["k"]: e["price"] for e in CUSTOM.get("extras", [])}
    des = IDEAS.get("designs", {})
    cards = {"two": [], "one": [], "more": []}; shown = []
    for g in VALENTINES:
        d = des.get("v-" + g["k"])
        if not d: warnings.append("no drawing for Valentine's " + g["k"]); continue
        d = dict(d, title=g["title"], why=[w.format(one=_R(MORSE_STONE)) for w in g["why"]])
        shown.append(d)
        cards[g["sec"]].append(idea_card(pg, d, 0 if g is VALENTINES[0] else 1, "Valentine's Day", "valentines", badge="Our favourite"))
    ideas = lambda k: f'<div class="gf-ideas">{"".join(cards[k])}</div>'
    price = {g["k"]: des["v-" + g["k"]]["price"] for g in VALENTINES if "v-" + g["k"] in des}
    lo, hi = min(price.values()), max(price.values())
    design = pg.href("design-your-piece/")
    words = "".join(f'<li><b>{w}</b><span aria-hidden="true">{to_morse(w)}</span></li>' for w in VAL_WORDS)
    faqs = [("What is a good personalised Valentine's gift?", f"Something only the two of you understand. A Morse code bracelet can hide your date, a nickname or a word like HOME in its beads. One bracelet in natural stone is {_R(MORSE_STONE)}, and a pair with a different word on each is {rupee(price['youme'])}."),
            ("When should I order for Valentine's Day?", f"By 31 January 2027. {SITE['shipping_time']} Ordering early leaves room for a slow courier or a change of mind. For Rose Day, order by 24 January."),
            ("Can the two bracelets say different things?", f"Yes. In <a href=\"{{design}}\">Design your piece</a>, choose “A pair”, then “Morse code word”, and type a word for each bracelet. The price is the same as for two matching ones."),
            ("What is the telegram wrap?", f"A gift box with your message laid out like an old telegram, and the key to reading the bracelet underneath. It costs {rupee(ex.get('telegram', 99))}. Choose it under “Gift wrap” in the cart, or under “Little extras” when you design your piece."),
            ("Can you send it straight to my partner?", "Yes. Put their address in the cart and add their name and number under “Sending it straight to them?”. Tell us in the note if it's a surprise, so we message only you."),
            ("What can I get for under ₹500?", f"The phone charm that says US ({rupee(price['phone'])}) or a bracelet in both your birthstones ({rupee(price['births'])}). {SITE['shipping_cost']}"),
            ("I don't know their wrist size. What do I do?", "Most women are 15 to 17 cm and most men 18 to 20 cm. Choose the sliding knot clasp, which adjusts, or quietly measure a bracelet or watch strap they already wear.")]
    body = crumbs_html(pg, crumbs) + f'''
<div class="wrap val-hero"><div><span class="eyebrow">{esc(c['eyebrow'])}</span><h1>{esc(c['h1'])}</h1>
<p class="lede">Everyone else sees a pretty bracelet. The two of you know it says the day you met. We make each one by hand, in your words, your stones and your sizes.</p>
<div class="cta"><a class="btn btn-primary" href="#ideas">See the ideas</a><a class="btn btn-ghost" href="{design}?for=pair&amp;morse=1">Design a pair</a></div>
<p class="val-by"><b>Order by 31 January</b> to have it in time for 14 February.</p></div>
{telegram("Riya, Pune", "Kabir", ["TWO BRACELETS STOP", "ONE WORD EACH STOP", "NOBODY ELSE KNOWS STOP", "COME HOME SOON"], "YOU")}</div>
<section class="wrap" id="ideas"><div class="sec-head"><div><span class="eyebrow">For the two of you</span><h2>One for you, one for them</h2><p>The pictures are previews from our designer. Tap “Order this” and set your own words and sizes in the cart, or “Change something” for other stones and finishes.</p></div></div>{ideas("two")}</section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">For one of you</span><h2>Small, personal and a little bit secret</h2></div></div>{ideas("one")}</section>
<section class="wrap"><div class="band val-tg"><div><span class="eyebrow">The wrapping</span><h2>It arrives as a telegram</h2>
<p>India sent its last telegram in 2013. We've brought them back for gifts. Give us a few words and we set them out telegram style, box it with your piece, and put the key to the Morse code underneath.</p>
<p>Choose “Telegram wrap” in the cart for {rupee(ex.get('telegram', 99))}. It works with any piece of jewellery we make.</p>
<div class="cta"><a class="btn btn-primary" href="{design}?for=pair&amp;morse=1&amp;extra=telegram">Design a pair with a telegram</a></div></div>
{telegram("My favourite person", "Your favourite person", ["MISSED THE LAST TRAIN STOP", "MISS YOU MORE STOP", "SAVE ME DINNER"], "US")}</div></section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">Stuck on the word?</span><h2>Eight that look good in beads</h2></div><a class="more" href="{pg.href('journal/morse-code-bracelet-words/')}">40 more words →</a></div><ul class="val-words">{words}</ul>
<p class="muted" style="margin-top:1rem">Short words sit best on a wrist. <a href="{pg.href('morse-code-translator/')}">See any word in Morse code</a>.</p></section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">More to give</span><h2>Sets, a heart and one for your girls</h2></div></div>{ideas("more")}</section>
<section class="wrap"><div class="band"><div><span class="eyebrow">Rose Day, 7 February</span><h2>A rose that stays a rose</h2>
<p>Shaped by hand from chenille wire, petal by petal. It won't wilt by the weekend. A single rose is {_R(STEM_HI)}, in the colour you choose. Tuck a bracelet around the stem if you're feeling clever.</p>
<div class="cta"><a class="btn btn-primary" href="{pg.href('flowers/single-stems/')}">See the roses</a>{cart_btn(pg, {"k": "flower", "code": "FL-04", "kind": "Rose", "title": "Handmade rose"}, "Order a rose", go=True, cls="btn btn-ghost")}</div></div>
<img class="bimg" loading="lazy" {img_attrs(pg, flower_img("FL-04"), "(max-width: 800px) 100vw, 45vw")} alt="A hand holding a pink chenille wire rose made by Colorblot"></div></section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">From the shop</span><h2>Or choose a design we've already made</h2><p>Pinks, purples, deep reds and pearls. Each is made again for you when you order.</p></div></div>{grid(pg, items)}</section>
<section class="wrap"><h2 style="font-size:1.8rem">Order by</h2><table class="spec val-dates"><tbody>
<tr><th>Rose Day, 7 February</th><td>24 January</td></tr><tr><th>Promise Day, 11 February</th><td>28 January</td></tr><tr><th>Galentine's Day, 13 February</th><td>28 January</td></tr><tr><th>Valentine's Day, 14 February</th><td>31 January</td></tr></tbody></table>
<p class="muted" style="margin-top:.8rem">Later than that? {wa_link("Hi Colorblot! I need a Valentine's gift in a hurry. My pincode is: ", "Ask us on WhatsApp", "valentines-late", cls="mo-ask")} with your pincode and we'll tell you honestly if it will make it.</p></section>
<section class="wrap"><h2 style="font-size:1.8rem;margin-bottom:.5rem">Questions</h2>{faq_html(faqs, pg)}</section>
<section class="wrap"><p class="muted">Still deciding? <a href="{pg.href('gift-finder/')}">Try the gift finder</a> · <a href="{pg.href('gifts/for-wife/')}">Gifts for her</a> · <a href="{pg.href('gifts/for-husband/')}">Gifts for him</a> · <a href="{pg.href(COUPLE["path"])}">Matching couple bracelets</a> · <a href="{pg.href('matching-bracelets/')}">Matching bracelets</a> · <a href="{pg.href('journal/valentines-week-gifts/')}">Valentine's week, day by day</a></p></section>'''
    ld = [crumbs_ld(crumbs), faq_ld(fill_links(faqs)), {"@context":"https://schema.org","@type":"CollectionPage","name":"Valentine's gifts — Colorblot","url":absu(pg.path),"isPartOf":{"@id":BASE+"/#site"},"about":{"@id":ORG_ID},
          "mainEntity":{"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"name":d["title"],"url":absu("design-your-piece/") + d["link"]} for i, d in enumerate(shown)]
              + [{"@type":"ListItem","position":len(shown)+i+1,"name":p["title"],"url":absu(p["path"])} for i, p in enumerate(items)]}}]
    write(pg, layout(pg, "Personalised Valentine's gifts: Morse code & matching pairs | Colorblot",
        f"Handmade Valentine's gifts from {rupee(lo)}: your date in Morse code, YOU and ME pairs, both your birthstones. Ships across India. Order by 31 January.", body, "plum", ld, og_img=c["band_img"]))

def build_telegram_maker():
    """/studio/telegram/: our own tool for the Telegram wrap. Type the buyer's message and word, print, cut. Not linked, not in the sitemap, noindex."""
    out = os.path.join(DIST, "studio", "telegram"); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html"), "w").write('''<!doctype html>
<html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Telegram card maker | Colorblot</title>
<meta name="description" content="Studio tool: set out a gift message as a telegram and print it."><meta name="robots" content="noindex,nofollow">
<style>
body{margin:0;background:#EBE3E6;color:#2D2230;font:16px/1.5 system-ui,sans-serif}
main{max-width:1040px;margin:auto;padding:24px 18px;display:grid;grid-template-columns:1fr 1.3fr;gap:32px;align-items:start}
h1{font:700 1.8rem Georgia,serif;margin:0 0 6px}label{display:block;margin-top:14px;font-weight:600}label small{font-weight:400}
input,textarea,button{font:inherit;box-sizing:border-box;width:100%;padding:10px 12px;border:1px solid #b9a9b2;border-radius:8px;background:#fff;color:inherit}
textarea{height:120px}button{margin-top:18px;background:#7B4B6A;color:#fff;border:0;font-weight:700;cursor:pointer}
.wrap{overflow:auto}
#card{box-sizing:border-box;width:148mm;min-height:105mm;padding:9mm 10mm;background:#EBCF93;color:#3A2A18;font:500 12.5pt/1.6 "Courier New",Courier,monospace;display:flex;flex-direction:column;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.h{display:flex;justify-content:space-between;align-items:baseline;border-bottom:3px double;padding-bottom:2mm;margin-bottom:3mm}.h b{font:700 20pt/1 Georgia,serif;letter-spacing:.08em}.h span{font-size:10pt}
.m{border-bottom:1px solid;padding-bottom:2.5mm;margin-bottom:3mm;overflow-wrap:anywhere}
#msg{font-weight:700;white-space:pre-wrap;overflow-wrap:anywhere;flex:1}
.k{border-top:1px dashed;margin-top:4mm;padding-top:2.5mm;font-size:9.5pt}.code{display:flex;flex-wrap:wrap;gap:2mm 4.5mm;margin-top:1mm}
.l{text-align:center;font-weight:700;line-height:1.3}.c{display:flex;gap:1mm;align-items:center;justify-content:center;height:3mm}.c i{width:2.4mm;height:2.4mm;border-radius:50%;background:#7B2F45}.c u{width:5.4mm;height:2.4mm;border-radius:1.2mm;background:#7B2F45}
@media(max-width:820px){main{grid-template-columns:1fr}}
@page{size:A4;margin:12mm}
@media print{body{background:none}form{display:none}main{display:block;padding:0}.wrap{overflow:visible}#card{outline:1px dashed #999}#card.plain{background:none}}
</style></head><body><main>
<form onsubmit="return false"><h1>Telegram card</h1><p>Copy the details from the order, then print and cut along the dashed line. The card is postcard size (A6).</p>
<label>To<input id="to" maxlength="40" value="Riya"></label><label>From<input id="from" maxlength="40" value="Kabir"></label>
<label>Message <small>(full stops become STOP)</small><textarea id="text" maxlength="160">Miss you. Come home soon.</textarea></label>
<label>Words on the bracelet <small>(leave empty if it isn't Morse; use a comma between two words)</small><input id="word" maxlength="40" value="YOU, ME"></label>
<label><input type="checkbox" id="plain" style="width:auto"> I'm printing on brown or buff paper <small>(no background colour)</small></label>
<button type="button" onclick="print()">Print</button></form>
<div class="wrap"><div id="card"><div class="h"><b>Telegram</b><span>Colorblot</span></div><div class="m">To&nbsp;&nbsp;&nbsp;<span id="oTo"></span><br>From&nbsp;<span id="oFrom"></span></div><div id="msg"></div><div class="k" id="key"></div></div></div>
</main><script>
var M=''' + json.dumps(MORSE_PY) + ''',$=function(i){return document.getElementById(i)};
function draw(){
  $("oTo").textContent=$("to").value;$("oFrom").textContent=$("from").value;
  $("msg").textContent=$("text").value.trim().replace(/\\.+$/,"").replace(/\\.+[ \\t]*(\\n|$)/g," STOP$1").replace(/\\.+[ \\t]*/g," STOP\\n").toUpperCase();
  var words=$("word").value.toUpperCase().split(",").map(function(w){return w.replace(/[^A-Z0-9]/g,"")}).filter(Boolean),k=$("key");
  k.hidden=!words.length;k.style.display=words.length?"":"none";
  k.innerHTML="How to read your bracelet"+words.map(function(w){return '<div class="code">'+w.split("").map(function(c){return '<span class="l"><span class="c">'+M[c].split("").map(function(x){return x==="."?"<i></i>":"<u></u>"}).join("")+"</span>"+c+"</span>"}).join("")+"</div>"}).join("");
  $("card").className=$("plain").checked?"plain":"";
}
document.querySelector("form").addEventListener("input",draw);draw();
</script></body></html>''')

def build_gifts():
    pg = Page("gifts/")
    crumbs = [("Home",""),("Gift guide",pg.path)]
    under = [p for p in CATALOG if 0 < p["num"] <= 500]
    mid = [p for p in CATALOG if 500 < p["num"] <= 1000]
    premium = [p for p in CATALOG if p["num"] > 1000]
    req = [p for p in CATALOG if not p["num"]]
    festive = [p for p in CATALOG if p["color"] == "Deep Red"]
    occ = [
      ("Anniversary", "A Morse code bracelet that spells your date or initials — only the two of you will know.", "morse-code-bracelet/"),
      ("Birthday", "A birthstone piece: garnet for January, amethyst for February, pearl for June, citrine for November, turquoise for December.", "stones/"),
      ("For your mother", "A bracelet that spells “MAA” in Morse code, or a calm amethyst piece she can wear every day.", "morse-code-bracelet/"),
      ("Festive & Diwali", "Deep reds and gold — garnet fringe necklaces and festive pendants made for family functions.", "jewellery/necklaces/"),
      ("Weddings", "Freshwater pearl pieces for the bride and bridesmaids, or a bridal bouquet of chenille flowers that keeps forever.", "flowers/"),
      ("For kids", "A flower-making workshop — a gift of an experience, with flowers to bring home.", "workshops/"),
    ]
    reasons = {"CB-E02": "For someone who wears small drops: a woman's face in one line of brass.", "CB-B07": "For a best friend: spell your private nickname in beads.", "CB-E13": "For someone who loves statement earrings: lavender amethyst and glass in graduating strands."}
    by_code = {p["code"]: p for p in CATALOG}
    picks = "".join(card(pg, by_code[code]) for code in reasons)
    tiles = "".join(f'<li><a href="{pg.href(t)}">{esc(n)}</a><p>{esc(d)}</p></li>' for n,d,t in occ)
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Gift guide</span><h1>Handmade jewellery gifts</h1>
<p class="lede">We make each piece to order in {SITE['city']} and ship across India. Explore gifts from ₹250, from small brass drop earrings to a bracelet carrying your own message.</p>
<p style="margin-top:1rem"><a class="btn btn-primary" href="{pg.href('gift-finder/')}">Not sure what to get? Try the 1-minute gift finder</a></p>
<nav class="chips" aria-label="Gift ideas by person" style="margin-top:1rem"><a class="chip" href="{pg.href('valentines-gifts/')}">Valentine's</a>{"".join(f'<a class="chip" href="{pg.href("gifts/" + g["slug"] + "/")}">For {esc(g["short"].lower())}</a>' for g in GIFT_PAGES)}<a class="chip" href="{pg.href('birthstones/')}">Birthstones</a></nav></div>
<section class="wrap gift-block"><h2>Three gifts for different tastes</h2><div class="gift-picks">{picks}</div></section>
<section class="wrap gift-block"><h2>Shop by occasion</h2><a href="{pg.href('journal/personalised-valentines-gifts-under-1000/')}">Personalised Valentine’s gifts under ₹1,000</a><ul class="occasion-list"><li><a href="{pg.href('valentines-gifts/')}">Valentine's Day</a><p>Your date in Morse code, a YOU and ME pair, or both your birthstones on one bracelet.</p></li>{tiles}</ul><a href="{pg.href('journal/')}">Read our jewellery buying guides →</a></section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">By budget</span><h2>Gifts for ₹500 or less</h2><p>Earrings, bracelets and the Morse code bracelet.</p></div></div>{grid(pg, under)}</section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">By budget</span><h2>Over ₹500 and up to ₹1,000</h2><p>Statement necklaces, lariats and multi-strand pieces.</p></div></div>{grid(pg, mid)}</section>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">Something special</span><h2>More jewellery gifts</h2><p>Pieces over ₹1,000.</p></div></div>{grid(pg, premium + req)}</section>
<section class="wrap"><div class="band"><div><span class="eyebrow">Personalised</span><h2>Make it theirs</h2><p>Choose their birthstone, add letter beads, a charm, or a word in Morse code, and a gift box with a note.</p>
<p>See our <a href="{pg.href('custom-jewellery-bangalore/')}">custom handmade jewellery gifts</a>, with prices and ideas by budget.</p>
<div class="cta"><a class="btn btn-primary" href="{pg.href('design-your-piece/')}">Design a gift</a>{wa_link("Hi Colorblot! I'm looking for a gift. It's for: ", "Ask us for ideas", "gift", cls="btn btn-ghost")}</div></div>
<img class="bimg" {img_attrs(pg, 'img/CB-E09__1.jpg', "(max-width: 800px) 100vw, 45vw")} alt="Baroque pearl and tiger's eye earrings by Colorblot" loading="lazy"></div></section>'''
    ld = [crumbs_ld(crumbs), {"@context":"https://schema.org","@type":"CollectionPage","name":"Handmade jewellery gift guide — Colorblot","url":absu(pg.path),
          "mainEntity":{"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"url":absu(p["path"]),"name":p["title"]} for i,p in enumerate(under+mid+premium+req)]}}]
    write(pg, layout(pg, "Handmade jewellery gifts up to ₹1,000 — birthdays & anniversaries | Colorblot",
        f"Handmade jewellery gifts by occasion and budget: {len(under)} pieces under ₹500, personalised Morse code bracelets and birthstone jewellery. Ships across India.", body, "plum", ld))

def build_journal():
    from journal import GUIDES
    by_code = {p["code"]: p for p in CATALOG}
    index = Page("journal/")
    links, posts_ld = [], []
    # A guide can carry a 6th item: {"publish": "YYYY-MM-DD", "links": [(text, path)]}.
    # Until its publish date (India time) it is left out of the site, the journal index and the sitemap.
    today_ist = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).date().isoformat()
    live = [g for g in GUIDES if (g[5] if len(g) > 5 else {}).get("publish", "") <= today_ist]
    live.sort(key=lambda g: (g[5] if len(g) > 5 else {}).get("publish", ""), reverse=True)
    for g in live:
        slug, title, intro, sections, codes = g[:5]
        meta = g[5] if len(g) > 5 else {}
        pg = Page("journal/" + slug + "/")
        crumbs = [("Home", ""), ("Journal", index.path), (title, pg.path)]
        photo = by_code[codes[0]]
        paragraphs = "".join(f"<h2>{esc(h)}</h2><p>{esc(p)}</p>" for h,p in sections)
        if slug == "buying-semi-precious-stone-jewellery-online":
            examples = []
            for (heading, paragraph), code in zip(sections, codes):
                item = by_code[code]
                examples.append(f'<section><h2>{esc(heading)}</h2><p>{esc(paragraph)}</p><figure><img src="{pg.asset(item["imgs"][-1])}" loading="lazy" alt="{esc(item["title"])}"><figcaption>{esc(item["title"])} · {esc(item["material"])}</figcaption></figure></section>')
            paragraphs = "".join(examples)
        if slug == "how-to-wear-lariat-necklace":
            paragraphs += f'<p><a href="{pg.href("jewellery/lariat-necklaces/")}">Shop all lariat necklaces</a></p>'
        if slug == "bridesmaid-jewellery-gifts":
            g3, s3 = group_prices(gp("Single bracelet", "Glass")), group_prices(gp("Single bracelet", "Gemstone"))
            sets = [p for p in CATALOG if shop_section(p)["id"] == "sets"]
            paragraphs += (f'<h2>Matching sets for the bridal party</h2><p>Three matching bracelets, each made to its wearer\'s wrist size, are {rupee(g3["friends3"])} in glass beads or {rupee(s3["friends3"])} in natural stone. You can give every bridesmaid the same colour, or her own birthstone. '
                           f'For a sister or the maid of honour, a necklace and earring set is {price_span(sets)}. For a bigger group, send us the number of people and the colours, and we\'ll reply with a price.</p>'
                           f'<p><a href="{pg.href("design-your-piece/")}?for=friends">Design a matching set</a> · <a href="{pg.href("jewellery/necklaces/")}#sets">Necklace and earring sets</a> · <a href="{pg.href("birthstones/")}">Birthstones by month</a></p>')
        if slug == "personalised-valentines-gifts-under-1000":
            paragraphs += f'<p><a href="{pg.href("valentines-gifts/")}">See all our personalised Valentine’s gifts for 2027</a></p>'
        if meta.get("links"):
            paragraphs += "<p>" + " · ".join(f'<a href="{pg.href(path)}">{esc(text)}</a>' for text, path in meta["links"]) + "</p>"
        pub = meta.get("publish", "")
        dateline = f'<p class="muted" style="font-size:.9rem">By Colorblot · <time datetime="{pub}">{datetime.date.fromisoformat(pub).strftime("%-d %B %Y")}</time></p>' if pub else ""
        body = crumbs_html(pg, crumbs) + f'<article class="wrap reading"><h1>{esc(title)}</h1>{dateline}<p class="lede">{esc(intro)}</p><img {img_attrs(pg, photo["thumb"], "(max-width: 760px) 100vw, 700px")} alt="{esc(photo["title"])}">{paragraphs}</article><section class="wrap gift-block"><h2>Pieces in this guide</h2><div class="gift-picks">{"".join(card(pg, by_code[c]) for c in codes)}</div></section>'
        article = {"@context":"https://schema.org","@type":"BlogPosting","@id":absu(pg.path) + "#article","headline":title,
            "description":trim_desc(intro, 300),"url":absu(pg.path),"mainEntityOfPage":absu(pg.path),"inLanguage":"en-IN",
            "image":[img_abs(photo["thumb"])] + [img_abs(i) for i in photo["imgs"][:2]],
            "author":{"@type":"Organization","@id":ORG_ID,"name":SITE["name"],"url":BASE + "/"},
            "publisher":{"@id":ORG_ID},"isPartOf":{"@id":absu(index.path) + "#blog"},
            "about":[{"@type":"Thing","name":by_code[c]["title"],"url":absu(by_code[c]["path"])} for c in codes]}   # not Product: Google wants a price or review on every Product
        if pub: article["datePublished"] = pub
        posts_ld.append({"@type":"BlogPosting","headline":title,"url":absu(pg.path), **({"datePublished":pub} if pub else {})})
        write(pg, layout(pg, title + " | Colorblot", trim_desc(intro), body, ld=[crumbs_ld(crumbs), article], og_img=photo["thumb"], og_type="article"))
        links.append(f'<li><a href="{index.href(pg.path)}">{esc(title)}</a><p>{esc(intro)}</p></li>')
    icrumbs = [("Home", ""), ("Journal", index.path)]
    body = crumbs_html(index, icrumbs) + '<section class="wrap gift-block"><h1>Jewellery journal: gift and buying guides</h1><p class="lede">Practical guides from our Bengaluru studio: what to gift on a budget, how to choose a stone, how to wear a lariat and how to get a personalised piece right.</p><ul class="occasion-list">' + "".join(links) + "</ul></section>"
    blog = {"@context":"https://schema.org","@type":"Blog","@id":absu(index.path) + "#blog","name":"Colorblot jewellery journal","url":absu(index.path),
            "publisher":{"@id":ORG_ID},"inLanguage":"en-IN","blogPost":posts_ld}
    write(index, layout(index, "Jewellery journal: gift and buying guides | Colorblot",
        "Gift and buying guides from Colorblot in Bengaluru: jewellery gifts under ₹500, Secret Santa, choosing stones and pearls, wearing a lariat, personalised bracelets.", body, ld=[crumbs_ld(icrumbs), blog]))

def build_flowers():
    pg = Page("flowers/")
    crumbs = [("Home",""),("Chenille flowers",pg.path)]
    cards = "".join(f'''<article class="card"><a href="{pg.href(f['path'])}" style="color:inherit;text-decoration:none"><div class="ph"><img loading="lazy" {img_attrs(pg, flower_img(f['img']), CARD_SIZES)} alt="{esc(f['nm'])} — handmade chenille wire flowers by Colorblot" width="900" height="900"></div>
<div class="body"><h3>{esc(f['nm'])}</h3><div class="mt">{esc(f['ds'])}</div><div class="pr">{f['pr']}</div></div></a></article>''' for f in FLOWERS)
    faqs = [("What are chenille wire flowers?", "Flowers made from chenille wire — a soft, fuzzy, bendable craft wire. Each petal is twisted and shaped by hand, then assembled into roses, lilies, lotus, orchids, sunflowers and more."),
            ("How long do they last?", "They don't wilt, so they keep their shape for years. Kept indoors and out of strong sun, the colours stay bright for a long time."),
            ("How long does one flower take to make?", "Two to four hours, depending on the flower. A full bouquet can take a couple of days, so please message us early for weddings and occasions."),
            ("How much do they cost?", f"Single stems {_R(STEM_LO)} (a rose is {_R(STEM_HI)}), a flower in a pot or the light-up lotus {_R(POT)}, the sakura bonsai {_R(BONSAI)} and bouquets from {_R(BOUQUET)}. Bridal bouquets are quoted on WhatsApp."),
            ("Can you match my colours?", "Yes — every bouquet is made to order, so tell us your colours, flowers and occasion."),
            ("How do I care for them?", "Keep them dry and away from long, direct sun. Dust them now and then with a soft brush or a hairdryer on a cool setting.")]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Where Colorblot began</span><h1>Chenille Blooms — handmade flowers that never wilt</h1>
<p class="lede">Before the stones, there were flowers. Drishty shapes chenille wire petal by petal into roses, lilies, lotus, orchids and sunflowers. They never wilt and never need water — made to order for gifting, weddings and home.</p></div>
<section class="wrap" style="padding-top:.5rem"><div class="grid">{cards}</div>
<div class="cta">{wa_link("Hi Colorblot! I'd like to order chenille flowers. Occasion: ", "Order flowers on WhatsApp", "flowers")}<a class="btn btn-ghost" href="{pg.href('workshops/')}">Learn to make them</a></div></section>
{ig_section(pg, ig_posts("flowers"), "More flowers from Instagram", "Every bouquet, lamp and bonsai we've posted. All made to order, so ask for any of them in your colours.")}
<section class="wrap"><h2 style="font-size:1.8rem;margin-bottom:.5rem">About chenille flowers</h2>{faq_html(faqs, pg)}</section>'''
    prods = [{"@context":"https://schema.org","@type":"Product","name":f["nm"] + " (handmade chenille wire flowers)","image":img_abs(flower_img(f["img"])),
              "description":f["ds"],"brand":{"@type":"Brand","name":"Colorblot"},"material":"Chenille wire",
              **({"offers":{"@type":"AggregateOffer","priceCurrency":"INR","lowPrice":f["lo"],**({"highPrice":f["hi"]} if f["hi"] else {}),"availability":"https://schema.org/InStock","url":absu(pg.path)}} if f["lo"] else {})} for f in FLOWERS if f["lo"]]
    write(pg, layout(pg, "Chenille wire flowers & bouquets that never wilt | Colorblot",
        "Handmade chenille wire bouquets, bridal bouquets, lotus and single stems — flowers that never wilt. " + f"{_R(STEM_LO)}–{BOUQUET:,}" + ", made to order in Bengaluru.", body, "kiln", [crumbs_ld(crumbs), faq_ld(faqs)] + prods, og_img=flower_img("FL-01"), scripts=IG_EMBED_JS if ig_posts("flowers") else ""))

def ship_line(num, pre=""):
    """'+ ₹150 shipping · ₹X delivered' (or free shipping) under a price, from site.json"""
    if not num: return ""
    fee = 0 if num > SITE["free_shipping_over"] else SITE["shipping_fee"]
    s = f"Free shipping across India · {pre}{rupee(num)} delivered" if not fee else f"+ {rupee(fee)} shipping · {pre}{rupee(num + fee)} delivered anywhere in India"
    return f'<p class="ship-line">{s}. Or pick up in Bellandur, free.</p>'

def flower_ld(f, pg):
    d = {"@context":"https://schema.org","@type":"Product","@id":absu(f["path"]) + "#product","name":f["nm"] + " — handmade chenille wire flowers","sku":f["img"],
         "url":absu(f["path"]),"image":[img_abs(i) for i in flower_imgs(f["img"])],"description":f["ds"] + " " + FLOWER_MORE[f["img"]],
         "category":"Home decor > Handmade flowers","material":"Chenille wire","brand":{"@type":"Brand","name":SITE["name"]},"manufacturer":{"@id":ORG_ID}}
    if f["lo"]:
        d["offers"] = {"@type":"Offer","price":f["lo"],"priceCurrency":"INR","url":absu(f["path"]),"availability":"https://schema.org/InStock",
            "itemCondition":"https://schema.org/NewCondition","seller":{"@id":ORG_ID},"shippingDetails":shipping_ld(f["lo"]),"hasMerchantReturnPolicy":RETURN_POLICY}
    return d

def build_flower_pages():
    for f in FLOWERS:
        pg = Page(f["path"])
        crumbs = [("Home",""),("Chenille flowers","flowers/"),(f["nm"], f["path"])]
        msg = f"Hi Colorblot! I'd like to order: {f['img']} — {f['nm']} ({f['pr']}).\nOccasion: \nColours: "
        item = {"k": "flower", "code": f["img"], "title": f["nm"]}
        fixed = f["img"] in FLOWER_CART   # bouquets start "from" a price, so we agree the size first
        order = cart_btn(pg, item, "Order now", go=True) + cart_btn(pg, item, "Add to cart", cls="btn btn-ghost") if fixed else wa_link(msg, "Plan it with us on WhatsApp", "flower-order")
        ask = f"""<p class="mo-help">Pay by UPI in the cart. Questions first? {wa_link(f"Hi Colorblot! I have a question about {f['img']} — {f['nm']}: ", "Ask us on WhatsApp", "flower-question", cls="mo-ask")}</p>""" if fixed else '<p class="mo-help">The price depends on the size and the flowers, so we settle those with you first.</p>'
        others = "".join(f'''<article class="card"><a href="{pg.href(o['path'])}" style="color:inherit;text-decoration:none"><div class="ph"><img loading="lazy" {img_attrs(pg, flower_img(o['img']), CARD_SIZES)} alt="{esc(o['nm'])} by Colorblot" width="900" height="900"></div>
<div class="body"><h3>{esc(o['nm'])}</h3><div class="pr">{o['pr']}</div></div></a></article>''' for o in FLOWERS if o is not f)
        body = crumbs_html(pg, crumbs) + f'''
<div class="wrap pdp">
  <div class="gallery"><img class="main" {img_attrs(pg, flower_img(f['img']), "(max-width: 800px) 100vw, 50vw")} fetchpriority="high" alt="{esc(f['nm'])} — handmade chenille wire flowers by Colorblot" width="900" height="900"><div class="thumbs">{gallery_thumbs(pg, flower_imgs(f['img']), f['nm'])}</div></div>
  <div class="pinfo"><span class="code">{f['img']} · Chenille flowers</span><h1>{esc(f['nm'])}</h1>
    <div class="price">{f['pr']}{' <small>· quoted on WhatsApp</small>' if not f['lo'] else ''}</div>
    {ship_line(f['lo'], "from " if f['img'] not in FLOWER_CART or f['hi'] else "")}
    <div class="cta">{order}<a class="btn btn-ghost" href="{pg.href('flowers/')}">All flowers</a></div>
    {ask}
    <div class="desc"><p>{esc(f['ds'])}</p><p>{esc(FLOWER_MORE[f['img']])}</p></div>
    <table class="spec"><tbody><tr><th>Code</th><td>{f['img']}</td></tr><tr><th>Made of</th><td>Chenille wire, shaped by hand</td></tr><tr><th>Price</th><td>{f['pr']}</td></tr>
    <tr><th>Made</th><td>To order, by Drishty, in {SITE['city']}</td></tr><tr><th>Lasts</th><td>Years. Never wilts, never needs water</td></tr><tr><th>Delivery</th><td>Ships across India</td></tr></tbody></table>
  </div>
</div>
<section class="wrap"><div class="sec-head"><div><span class="eyebrow">Also made by hand</span><h2>More flowers</h2></div></div><div class="grid">{others}</div></section>'''
        write(pg, layout(pg, f"{f['nm']}, chenille wire flowers, {f['pr']} | Colorblot",
            f"{f['ds']} Handmade in Bengaluru from chenille wire, never wilts. {f['pr']}. {'Order online, pay by UPI' if fixed else 'Order on WhatsApp'}; ships across India."[:165], body, "kiln",
            ([flower_ld(f, pg)] if f["lo"] else []) + [crumbs_ld(crumbs)], og_img=flower_img(f["img"]), og_type="product"))

def upcoming_workshops():
    """Scheduled sessions from site.json, today (India time) or later, soonest first."""
    out = []
    for w in SITE.get("workshop_dates", []):
        if w.get("date", "") >= TODAY_IST: out.append(w)
    return sorted(out, key=lambda w: (w["date"], w.get("start", "")))

def ws_when(w):
    d = datetime.date.fromisoformat(w["date"])
    t = lambda s: datetime.datetime.strptime(s, "%H:%M").strftime("%-I:%M%p").replace(":00", "").lower()
    s = d.strftime("%A %-d %B %Y")
    if w.get("start"): s += ", " + t(w["start"]) + (("–" + t(w["end"])) if w.get("end") else "")
    return s

def build_workshops():
    pg = Page("workshops/")
    sessions = upcoming_workshops()
    next_when = (ws_when(sessions[0]) + (" (more dates below)" if len(sessions) > 1 else "")) if sessions else "Message us for the next date"
    crumbs = [("Home",""),("Workshops",pg.path)]
    faqs = [("Who is the workshop for?", "Children aged 8 to 18. We use a glue gun for some steps, so we keep it to 8 and up, and we supervise closely."),
            ("When and where is it?", f"At our home studio in {SITE['city']} ({SITE['area']}). Message us on WhatsApp and we'll tell you when the next session is. We share the exact address after you book."),
            ("How much does it cost?", f"{_R(WORKSHOP)} per child, per class. All materials are included."),
            ("What will my child make?", "Chenille wire flowers — usually a rose or a lily in the beginner class — and they take everything they make home. Children who've done a class can move to the intermediate level."),
            ("How many children per class?", "Very few — we keep batches small so every child gets help."),
            ("How do I book?", "Message us on WhatsApp with your child's name and age. We'll let you know the next session with space."),
            ("Do you run classes for adults?", "We're planning adult sessions. Message us on WhatsApp to be told when the first one is scheduled.")]
    sessions_html = ""
    if sessions:
        rows = "".join(f'<tr><th>{esc(ws_when(w))}</th><td>{esc(w.get("level") or "Beginner")} · {_R(w.get("price") or WORKSHOP)} per child' + (f' · {int(w["seats"])} spots' if w.get("seats") else "") + '</td></tr>' for w in sessions)
        sessions_html = f'''<section class="wrap"><h2 style="font-size:1.8rem;margin-bottom:.5rem">Next sessions</h2>
<table class="spec"><tbody>{rows}</tbody></table>
<div class="cta">{wa_link("Hi Colorblot! I'd like to book a place at the kids' flower-making workshop on " + ws_when(sessions[0]) + ". Child's name and age: ", "Book a place on WhatsApp", "workshop")}</div></section>'''
    if sessions:
        faqs[1] = ("When and where is it?", f"The next session is on {ws_when(sessions[0])}, at our home studio in {SITE['city']} ({SITE['area']}). We share the exact address after you book.")
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Small batches · {SITE['city']}</span><h1>Kids' flower-making workshop</h1>
<p class="lede">Screen time becomes skill time. Children learn to make chenille wire flowers with Drishty in a small, friendly home studio — and take every flower home.</p></div>
<section class="wrap" style="padding-top:.5rem"><div class="band">
  <img class="bimg" {img_attrs(pg, 'img/flowers/FL-WS.jpg', "(max-width: 800px) 100vw, 45vw")} alt="Drishty teaching children to make chenille wire flowers at a Colorblot workshop" style="aspect-ratio:4/3" loading="lazy">
  <div><table class="spec"><tbody>
    <tr><th>Ages</th><td>8–18</td></tr><tr><th>Length</th><td>About two hours</td></tr><tr><th>When</th><td>{esc(next_when)}</td></tr><tr><th>Where</th><td>Home studio, {SITE['area']}, {SITE['city']} (address after booking)</td></tr>
    <tr><th>Price</th><td>{_R(WORKSHOP)} per child</td></tr><tr><th>Includes</th><td>All materials; children take their flowers home</td></tr><tr><th>Levels</th><td>Beginner and intermediate</td></tr><tr><th>Batch</th><td>Small — very limited spots</td></tr></tbody></table>
  <div class="cta">{wa_link("Hi Colorblot! I'd like to know when your next kids' flower-making workshop is. Child's name and age: ", "Ask about the next workshop", "workshop")}</div></div>
</div></section>
{sessions_html}
<section class="wrap"><h2 style="font-size:1.8rem;margin-bottom:.5rem">Parents ask</h2>{faq_html(faqs, pg)}</section>
{ig_section(pg, ig_posts("workshop"), "From our Sunday workshops", "A look inside the studio on a Sunday.")}'''
    # Event markup only for real, scheduled dates (site.json > workshop_dates).
    def ws_iso(w, key, fallback):
        return w["date"] + "T" + (w.get(key) or fallback) + ":00+05:30"
    events = [{"@context":"https://schema.org","@type":"EducationEvent",
        "name":"Kids' chenille flower-making workshop — " + (w.get("level") or "Beginner"),
        "description":"Children aged 8–18 learn to make chenille wire flowers with Drishty in a small batch, and take them home. All materials included.",
        "startDate":ws_iso(w, "start", "11:00"),"endDate":ws_iso(w, "end", "13:00"),
        "eventStatus":"https://schema.org/EventScheduled","eventAttendanceMode":"https://schema.org/OfflineEventAttendanceMode",
        "location":{"@type":"Place","name":f"Colorblot home studio, {SITE['area']}","address":{k: v for k, v in {"@type":"PostalAddress","addressLocality":SITE["city"],"addressRegion":SITE["region"],"postalCode":SITE.get("postal_code",""),"addressCountry":SITE["country"]}.items() if v}},
        "image":img_abs("img/flowers/FL-WS.jpg"),"organizer":{"@id":ORG_ID},"performer":{"@type":"Person","name":"Drishty Vashishtha"},
        "typicalAgeRange":"8-18","educationalLevel":w.get("level") or "Beginner",
        "offers":{"@type":"Offer","price":w.get("price") or WORKSHOP,"priceCurrency":"INR","url":absu(pg.path),
                  "availability":"https://schema.org/InStock" if w.get("seats", 1) else "https://schema.org/SoldOut","validFrom":TODAY_IST},
        **({"maximumAttendeeCapacity":int(w["seats"])} if w.get("seats") else {})} for w in sessions]
    service = {"@context":"https://schema.org","@type":"Service","name":"Kids' chenille flower-making workshop (Chenille Blooms)",
             "serviceType":"Kids' craft workshop",
             "description":"A two-hour, small-batch craft workshop where children aged 8–18 learn to make chenille wire flowers. All materials included; children take their flowers home. Dates are shared on WhatsApp.",
             "image":img_abs("img/flowers/FL-WS.jpg"),"provider":{"@id":ORG_ID},
             "areaServed":{"@type":"City","name":SITE["city"]},"audience":{"@type":"PeopleAudience","suggestedMinAge":8,"suggestedMaxAge":18},
             "offers":{"@type":"Offer","price":WORKSHOP,"priceCurrency":"INR","url":absu(pg.path)}}
    write(pg, layout(pg, f"Kids' flower-making workshop in Bengaluru, {_R(WORKSHOP)} | Colorblot",
        f"Screen-free craft class in Bellandur, Bengaluru: kids 8–18 make chenille wire flowers, {_R(WORKSHOP)} with all materials. Ask on WhatsApp for the next date.", body, "kiln", [service, crumbs_ld(crumbs), faq_ld(faqs)] + events, og_img="img/flowers/FL-WS.jpg", scripts=IG_EMBED_JS if ig_posts("workshop") else ""))

def build_about():
    pg = Page("about/")
    crumbs = [("Home",""),("About",pg.path)]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Our story</span><h1>Two people, one little studio</h1></div>
<div class="wrap prose">
<p class="lede">{ONE_PARAGRAPH}</p>
<h2>Colorblot at a glance</h2>
<table class="spec"><tbody>
<tr><th>What we make</th><td>Handmade stone, bead and freshwater pearl jewellery, personalised Morse code bracelets, and chenille wire flowers</td></tr>
<tr><th>Maker</th><td>Drishty Vashishtha makes every piece by hand. Aklank runs everything else.</td></tr>
<tr><th>Where</th><td>Home studio in {SITE['area']}, {SITE['city']} (Bangalore), {SITE['region']}, India</td></tr>
<tr><th>Prices</th><td>{rupee(PRICE_MIN)} to {rupee(PRICE_MAX)}; earrings {cat_range('Earrings')}, bracelets {cat_range('Bracelet')}, necklaces {cat_range('Necklace')}</td></tr>
<tr><th>How to order</th><td>On this website: add a piece to the cart, or <a href="{pg.href('design-your-piece/')}">design your own</a>, and pay by UPI. Questions on WhatsApp at {esc(SITE['whatsapp_display'])}.</td></tr>
<tr><th>Delivery</th><td>{esc(SITE['shipping_time'])} {esc(SITE['shipping_cost'])}</td></tr>
<tr><th>Returns</th><td>No returns on custom pieces; damaged pieces are replaced free. <a href="{pg.href('shipping-returns/')}">Details</a></td></tr>
<tr><th>New pieces</th><td>{esc(SITE['drop_schedule'])}</td></tr>
{('<tr><th>Hours</th><td>' + esc(SITE['hours_display']) + '</td></tr>') if SITE.get('hours_display') else ''}
<tr><th>Reviews</th><td>{(esc(rating_text()) + '. ') if rating_text() else ''}{('<a href="' + SITE['google_profile'] + '">Read our Google reviews</a> or <a href="' + SITE['google_review'] + '">leave one</a>') if SITE.get('google_review') else 'Ask us on WhatsApp for recent buyers'}</td></tr>
<tr><th>Find us</th><td><a href="https://instagram.com/{IG}" rel="me">Instagram @{IG}</a>{(' · <a href="' + SITE['google_profile'] + '">Google</a>') if SITE.get('google_profile') else ''}</td></tr>
</tbody></table>
<h2>What buyers say</h2>
{"".join(f'<blockquote class="tq-inline">“{esc(t["text"])}” <span class="muted">— {esc(t["name"])}, Google review</span></blockquote>' for t in (SITE.get("testimonials") or [])[:3])}
<h2>How it started</h2>
<p>Colorblot began with flowers. Drishty started shaping chenille wire into roses and lilies as a hobby — two to four hours a flower — and friends kept saying “sell these”. So we did, and started teaching kids to make them.</p>
<p>Then came the jewellery. Drishty made a few stone and bead pieces to wear herself. Aklank nudged her to put them out at our society, the response was lovely, and women started coming home to have pieces made. Today jewellery is most of what we make.</p>
{('<p>' + esc(SITE['earlier_company']) + '</p>') if SITE.get('earlier_company') else ''}
<h2>Who does what</h2>
<p><b>Drishty</b> is the maker. She designs and strings every piece by hand, chooses the stones, and teaches the workshops.</p>
<p><b>Aklank</b> does everything else — photographs the pieces, writes, answers WhatsApp and packs the orders.</p>
<h2>What we care about</h2>
<ul><li><b>Made by hand.</b> No factory, no mass production — {SITE['making_time'].lower()}</li>
<li><b>Real photos.</b> Every photo on this site is of the actual piece.</li>
<li><b>Honest meanings.</b> We share the traditional meanings of stones, never health claims.</li>
<li><b>Easy to reach.</b> Order and pay on the website, and ask the people who make it anything on WhatsApp.</li></ul>
<div class="cta">{wa_link("Hi Colorblot!", "Say hello on WhatsApp", "about")}<a class="btn btn-ghost" href="https://instagram.com/{IG}" target="_blank" rel="noopener">Instagram @{IG}</a></div>
</div>'''
    write(pg, layout(pg, "About Colorblot: handmade jewellery from Bengaluru (Bangalore)",
        "Colorblot is a two-person handmade jewellery and chenille flower studio in Bellandur, Bengaluru. Drishty makes every piece by hand; Aklank handles everything else.", body, "dusk",
        [org_ld(), crumbs_ld(crumbs), {"@context":"https://schema.org","@type":"AboutPage","url":absu(pg.path),"about":{"@id":ORG_ID}}]))

def build_faq():
    pg = Page("faq/")
    crumbs = [("Home",""),("FAQ",pg.path)]
    items = faq_core()
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Questions</span><h1>Frequently asked questions</h1>
<p class="lede">Anything not here? Ask us on WhatsApp — Drishty or Aklank will reply.</p></div>
<section class="wrap" style="padding-top:.5rem">{faq_html(items, pg)}<div class="cta">{wa_link("Hi Colorblot! I have a question: ", "Ask on WhatsApp", "faq")}</div></section>'''
    write(pg, layout(pg, "FAQ — ordering, custom pieces, stones, shipping | Colorblot",
        "How to order Colorblot handmade jewellery, custom and Morse code pieces, prices, stone meanings and care, chenille flowers and kids' workshops in Bengaluru.", body, "dusk",
        [crumbs_ld(crumbs), faq_ld(fill_links(items))]))

def build_policies():
    pg = Page("shipping-returns/")
    crumbs = [("Home",""),("Shipping & returns",pg.path)]
    body = crumbs_html(pg, crumbs) + f'''
<div class="page-head wrap"><span class="eyebrow">Ordering</span><h1>Shipping &amp; returns</h1>
<p class="lede">Simple, so you know exactly what to expect.</p></div>
<section class="wrap desc" style="padding-top:.5rem;max-width:62ch">
<h2>Shipping</h2><p>{esc(SITE['shipping_time'])}</p><p>{esc(RUSH)}</p><p>{esc(SITE['shipping_cost'])}</p>
<h2>Approval before we ship</h2><p>For custom pieces, we send you a photo of your finished piece on WhatsApp and only ship once you say it's right.</p>
<h2>Returns &amp; damage</h2><p>{esc(SITE['returns_policy'])}</p>
{('<h2>Bought from us?</h2><p>A short Google review helps a small handmade business get found. <a href="' + SITE['google_review'] + '" target="_blank" rel="noopener">Leave a review on Google</a>.</p>') if SITE.get('google_review') else ''}
<h2>How to order</h2><p>Tap “Order now” on a piece, or make your own on <a href="{pg.href('design-your-piece/')}">Design your piece</a>. In the cart, add your address and pay by UPI. We check the payment and message you with a dispatch date. Bouquets and pieces without a price are quoted on WhatsApp at {esc(SITE['whatsapp_display'])}.</p>
<div class="cta">{wa_link("Hi Colorblot! I have a question about shipping: ", "Ask on WhatsApp", "policy")}</div></section>'''
    write(pg, layout(pg, "Shipping & returns | Colorblot",
        "Colorblot ships handmade jewellery across India in 3–7 working days. ₹150 shipping, free above ₹1,500. Damaged pieces replaced free.", body, "dusk", [crumbs_ld(crumbs)]))

def build_404():
    pg = Page("404.html")
    body = f'''<div class="page-head wrap"><span class="eyebrow">Page not found</span><h1>That page has wandered off.</h1>
<p class="lede">It may have sold, or moved. Try the <a href="{pg.href('jewellery/')}">whole collection</a> or <a href="{pg.href('')}">go home</a>.</p></div>'''
    html_text = layout(pg, "Page not found | Colorblot", "This page could not be found.", body, "dusk").replace('content="index,follow,max-image-preview:large"', 'content="noindex"')
    os.makedirs(DIST, exist_ok=True); open(os.path.join(DIST, "404.html"), "w").write(html_text)

# ---------------------------------------------------------------- machine-readable files

def build_machine_files():
    pages = [p for p in written]
    prio = lambda p: "1.0" if p == "" else "0.9" if p in ("jewellery/","morse-code-bracelet/","valentines-gifts/") else "0.8" if p.startswith("jewellery/") else "0.7"
    sm = ['<?xml version="1.0" encoding="UTF-8"?>','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    img_for = {p["path"]: (p["imgs"] or [p["thumb"]]) for p in CATALOG}
    # lastmod only where we know when the page changed (dated journal posts); a lastmod that is always today gets ignored by Google
    known = {"journal/" + g[0] + "/": g[5]["publish"] for g in live_guides() if len(g) > 5 and g[5].get("publish")}
    for path in pages:
        lm = f"<lastmod>{known[path]}</lastmod>" if path in known else ""
        sm.append(f"  <url><loc>{absu(path)}</loc>{lm}<priority>{prio(path)}</priority>" +
                  "".join(f"<image:image><image:loc>{img_abs(i)}</image:loc></image:image>" for i in img_for.get(path, [])) + "</url>")
    sm.append("</urlset>")
    open(os.path.join(DIST, "sitemap.xml"), "w").write("\n".join(sm))

    bots = ["GPTBot","OAI-SearchBot","ChatGPT-User","ClaudeBot","Claude-User","Claude-SearchBot","anthropic-ai","PerplexityBot","Perplexity-User",
            "Google-Extended","GoogleOther","Applebot-Extended","Bingbot","Amazonbot","Meta-ExternalAgent","CCBot","DuckAssistBot","MistralAI-User"]
    robots = ["# Colorblot welcomes search engines and AI assistants.", "# Content signals (contentsignals.org): yes to search, to AI answers, and to AI training.", "User-agent: *", "Content-Signal: search=yes, ai-input=yes, ai-train=yes", "Allow: /", ""]
    for b in bots: robots += [f"User-agent: {b}", "Allow: /", ""]
    robots.append(f"Sitemap: {absu('sitemap.xml')}")
    open(os.path.join(DIST, "robots.txt"), "w").write("\n".join(robots) + "\n")
    if SITE.get("indexnow_key"):
        open(os.path.join(DIST, SITE["indexnow_key"] + ".txt"), "w").write(SITE["indexnow_key"])

    cat_lines = lambda key: "\n".join(f"- [{p['title']}]({absu(p['path'])}): {p['material']}, {p['display_color'].lower()}. {p['price_text']}. Code {p['code']}." for p in CATALOG if p["cat"] == key)
    llms = f"""# Colorblot

> {ONE_PARAGRAPH}

Key facts:
- Location: {SITE['area']}, {SITE['city']}, {SITE['region']} {SITE.get('postal_code','')}, India (home studio). Ships across India.
- Hours: {SITE.get('hours_display','')}
- Maker: Drishty Vashishtha designs and strings every piece by hand. Co-founder: Aklank.\n- Elsewhere: Instagram https://instagram.com/{IG} · Facebook {SITE.get('facebook','')} · LinkedIn {SITE.get('linkedin_company','')}
- Price range: {rupee(PRICE_MIN)}–{rupee(PRICE_MAX)}; one price per type of piece and material (glass, natural stone, freshwater pearl).
- Availability: every piece is designed and made to order, one of a kind, with close attention to detail. Customers share their idea, colours or a photo on WhatsApp and we get back with a design and price.
- How to order: on the website. Tap "Order now" on a piece, or design one at {absu('design-your-piece/')}, then add the delivery address in the cart and pay by UPI. We message the buyer with a dispatch date. Questions, bouquets and pieces priced on request: WhatsApp {SITE['whatsapp_display']} (https://wa.me/{WA}). For other custom requests we send a photo of the finished piece for your approval before it ships.{(chr(10) + '- Payment: ' + SITE['payment_methods']) if SITE.get('payment_methods') else ''}
- Reviews: Google {SITE.get('google_profile','')}
- Instagram: https://instagram.com/{IG}
- Signature piece: personalised Morse code bracelet that spells a word: {_R(MORSE_FROM)} in glass beads, {_R(MORSE_STONE)} in natural stone, {_R(MORSE_PEARL)} in freshwater pearl, {_R(MORSE_STERLING)}+ on sterling silver; a matching pair from {_R(morse_pair(MORSE_FROM))} for both.
- Stones used: {", ".join(STONE_NAMES)}. Also made to order in: {", ".join(x["n"] for x in STONES if x["n"] not in STONE_NAMES)}. Stone meanings are shared as tradition, never as health claims.
- Also: chenille wire flower bouquets that never wilt ({_R(STEM_LO)}–{BOUQUET:,}) and a kids' flower-making workshop in Bengaluru (ages 8–18, {_R(WORKSHOP)}){('. Next sessions: ' + '; '.join(ws_when(w) for w in upcoming_workshops()[:4])) if upcoming_workshops() else ', dates on WhatsApp'}.
- History: {SITE.get('earlier_company','')}
- Last updated: {TODAY_IST}
- {SITE['drop_schedule']}

## Shop
- [All jewellery]({absu('jewellery/')}): {len(CATALOG)} handmade pieces
- [Necklaces]({absu('jewellery/necklaces/')})
- [Earrings]({absu('jewellery/earrings/')})
- [Bracelets]({absu('jewellery/bracelets/')})
- [Morse code bracelet]({absu('morse-code-bracelet/')}): personalised, from {_R(MORSE_FROM)}
- [Design your piece]({absu('design-your-piece/')}): choose type, stone, style, clasp and extras
- [Custom handmade jewellery gifts]({absu('custom-jewellery-bangalore/')}): names, initials, birthstones, Morse words and couple pairs, made to order from {rupee(gp('Single bracelet','Glass'))}, with ideas by budget. Free pickup in Bengaluru (Bangalore)
- [Semi-precious stone jewellery]({absu('semi-precious-stone-jewellery/')}): every natural stone and pearl piece, with prices
- [Matching couple bracelets]({absu(COUPLE['path'])}): a pair with a word each in Morse code, rose quartz and tiger's eye, {_R(morse_pair(MORSE_STONE))} for both
- [Matching bracelets]({absu('matching-bracelets/')}): couples, mother & daughter, best friends and sisters
""" + "".join(f"- [{c['name']}]({absu(coll_path(c))}): {c.get('llms') or str(len(coll_items(c))) + ' pieces'}\n" for c in LIVE_COLLS) + f"""

## Guides
- [Stones and their meanings]({absu('stones/')}): traditional meanings, birthstones and care
- [Compare stones]({absu('stones/compare/')}): colour, hardness, birthstone, meaning and price for every stone
- [Stones by meaning]({absu('stones/by-meaning/')}): love, calm, protection, confidence, luck
- [Buying guide: real vs fake]({absu('stones/buying-guide/')}): how to spot imitations and which stones suit everyday wear
- [Gemstone glossary]({absu('stones/glossary/')})
- [Gift guide]({absu('gifts/')}): by occasion and budget
- [Gift finder]({absu('gift-finder/')}): a few questions, then three handmade ideas with prices
{chr(10).join(f'- [Gifts for {g["noun"].replace("your ", "")}]({absu("gifts/" + g["slug"] + "/")})' for g in GIFT_PAGES)}
- [Birthstones by month]({absu('birthstones/')}): the birthstone for each month and what we make with it
- [Morse code translator]({absu('morse-code-translator/')}): any word as dots, dashes and beads
- [Chenille flowers]({absu('flowers/')})
- [Kids' workshop]({absu('workshops/')})
- [About]({absu('about/')})
- [FAQ]({absu('faq/')})
- [Shipping & returns]({absu('shipping-returns/')}): {SITE['shipping_time']} {SITE['shipping_cost']} {SITE['returns_policy']}

## Optional
- [Full catalogue in plain text]({absu('llms-full.txt')})
"""
    open(os.path.join(DIST, "llms.txt"), "w").write(llms)
    stone_block = "\n".join(f"### {s['n']}\nTraditional meaning: {s['mean']}." + (f" Birthstone: {s['birth']}." if s['birth'] else "") + f" {s['about']} Care: {s['care']}\nPieces: " + (", ".join(p['title'] for p in CATALOG if s in p['stones']) or "made to order") + f"\nPage: {absu('stones/'+s['k']+'/')}\n" for s in STONES)
    faq_block = "\n".join(f"**{q}**\n{plain(a)}\n" for q,a in fill_links(faq_core()))
    full = llms.replace("## Optional", "## Catalogue (full)") .split("## Catalogue (full)")[0] + f"""## Catalogue (full)

### Necklaces
{cat_lines('Necklace')}

### Earrings
{cat_lines('Earrings')}

### Bracelets
{cat_lines('Bracelet')}

## Chenille flowers (made to order)
""" + "\n".join(f"- {f['nm']}: {f['ds']} {f['pr']}." for f in FLOWERS) + f"""

## Stones
{stone_block}
## FAQ
{faq_block}"""
    open(os.path.join(DIST, "llms-full.txt"), "w").write(full)

def build_icons():
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        for f in ("favicon-32.png", "apple-touch-icon.png"):
            if os.path.exists(os.path.join(SRC, "static", "icons", f)): shutil.copy(os.path.join(SRC, "static", "icons", f), os.path.join(DIST, f))
        return
    def mark(size):
        S = size * 4
        im = Image.new("RGBA", (S, S), (0,0,0,0))
        for ang, col in ((0,(217,84,43)),(120,(232,163,61)),(240,(194,24,91))):
            layer = Image.new("RGBA", (S, S), (0,0,0,0)); d = ImageDraw.Draw(layer)
            cx, cy = S/2, S/2 - S*165/800; rx, ry = S*110/800, S*215/800
            d.ellipse([cx-rx, cy-ry, cx+rx, cy+ry], fill=col + (235,))
            im = Image.alpha_composite(im, layer.rotate(-ang, center=(S/2, S/2)))
        d = ImageDraw.Draw(im); r = S*78/800
        d.ellipse([S/2-r, S/2-r, S/2+r, S/2+r], fill=(27,24,27,255))
        return im.resize((size, size), Image.LANCZOS)
    mark(32).save(os.path.join(DIST, "favicon-32.png"))
    bg = Image.new("RGBA", (180,180), (234,219,200,255)); m = mark(150); bg.alpha_composite(m, (15,15))
    bg.convert("RGB").save(os.path.join(DIST, "apple-touch-icon.png"))

def copy_assets():
    os.makedirs(os.path.join(DIST, "static"), exist_ok=True)
    for f in ("site.css", "site.js", "design.js", "finder.js", "translator.js", "morse-order.js", "cart.js", "qr.js"):
        shutil.copy(os.path.join(SRC, "static", f), os.path.join(DIST, "static", f))
    shutil.copy(os.path.join(SRC, "static", "logo-mark.svg"), os.path.join(DIST, "logo-mark.svg"))
    if os.path.isdir(os.path.join(SRC, "img")):
        shutil.copytree(os.path.join(SRC, "img"), os.path.join(DIST, "img"), dirs_exist_ok=True)
    open(os.path.join(DIST, "catalog.js"), "w").write("window.CB_DATA=" + json.dumps([dict(x, price=next((p["num"] for p in CATALOG if p["code"] == x["code"]), x["price"])) for x in CATALOG_LIVE_JSON], ensure_ascii=False) + ";")  # keeps old links working; scheduled pieces left out
    moved = [f"/{o} /{p['path']} 301" for p in CATALOG for o in p.get("old_paths", [])]
    if moved: open(os.path.join(DIST, "_redirects"), "w").write("\n".join(moved) + "\n")   # served by Cloudflare
    # src/media/: photos and videos that Buffer imports for scheduled Instagram posts. Unlinked, not in the sitemap, noindex.
    if os.path.isdir(os.path.join(SRC, "media")):
        shutil.copytree(os.path.join(SRC, "media"), os.path.join(DIST, "media"), dirs_exist_ok=True)
        open(os.path.join(DIST, "_headers"), "w").write("/media/*\n  X-Robots-Tag: noindex, nofollow\n")
    needed = {i for p in CATALOG for i in [p["thumb"]] + p["imgs"]} | {flower_img(f["img"]) for f in FLOWERS} | {"img/flowers/FL-WS.jpg"}
    missing = sorted(i for i in needed if not os.path.exists(os.path.join(SRC, i)))
    if missing: warnings.append(f"{len(missing)} photos not in src/img yet (pages still link to them): " + ", ".join(missing[:6]) + (" …" if len(missing) > 6 else ""))

GOOGLE_CAT = {"Flowers":"Home & Garden > Decor > Artificial Flora","Necklace":"Apparel & Accessories > Jewelry > Necklaces","Earrings":"Apparel & Accessories > Jewelry > Earrings","Bracelet":"Apparel & Accessories > Jewelry > Bracelets"}
# Google shows and filters by colour, so its feed names the colours you see in the photo, not our mood names (Moonlight, Deep Sea, Earth).
GOOGLE_COLOR = {"CB-B07":"Multicolour","CB-B01":"Pink","CB-B02":"Sea green/Gold","CB-B03":"Multicolour","CB-B04":"White/Blue","CB-B06":"Brown/Sea green",
    "CB-B09":"Red/Gold","CB-B11":"Red/Green","CB-N05":"Red/Green/White","CB-N06":"Clear/Yellow","CB-N07":"Cream/White","CB-N08":"Cream/Gold","CB-N10":"White/Gold",
    "CB-N11":"Red/Gold","CB-N12":"Red/Gold","CB-N13":"Turquoise/Silver","CB-N14":"Navy blue/Silver","CB-N15":"Brown/Gold","CB-N16":"Green/White","CB-N17":"Purple/Silver",
    "CB-N18":"Pink","CB-N19":"Clear/Blue/Silver","CB-N20":"Green/Cream","CB-N21":"Red/White","CB-N22":"Red/Green","CB-E03":"Gold/Multicolour","CB-E07":"Multicolour/Gold"}
# Google's main photo should fill the frame with the piece. These lead with the sharp close-up instead of the full bust, where earrings look tiny.
# Left out: close-ups that cut off part of the piece (N03, N04, N09, N20), and pieces whose main photo is already close and sharp.
GOOGLE_CLOSE_FIRST = {"CB-B01","CB-B02","CB-N01","CB-N02","CB-N05","CB-N06","CB-N07","CB-N08","CB-N10"} | {f"CB-E{n:02d}" for n in range(1, 15)}

def google_row(r):
    """Google's rules for descriptions: only the product. No brand, shop address, phone number, shipping or prices (they have their own columns)"""
    color = GOOGLE_COLOR.get(r["item_id"], r["color"])
    desc = re.sub(r"\s*\(₹[\d,]+\)", "", r["about"]).replace("Handmade by Drishty in Bengaluru.", "").replace(" Because every piece is made by hand, yours may vary very slightly from the photos.", "").strip()
    if r["cat"] == "Flowers": desc += " Handmade from chenille wire, so it never wilts."
    else:
        names = [c.strip().lower() for c in color.split("/")]
        said = " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)
        what = {"Necklace":"This necklace is","Earrings":"These earrings are","Bracelet":"This bracelet is"}[r["cat"]]
        if "Earrings" in r["ptype"] or "Earrings" in r["title"].split("–")[-1] and "Necklace" not in r["title"]: what = "These earrings are"
        desc += f" {what} {said}. Material: {r['material']}. Handmade in India."
    imgs = [r["image_url"]] + r["extra_imgs"]
    if r["item_id"] in GOOGLE_CLOSE_FIRST: imgs.sort(key=lambda i: "/img/close/" not in i)
    return dict(r, description=desc, color=color, image_url=imgs[0], extra_imgs=imgs[1:])

def build_feeds():
    """Product feeds for ChatGPT shopping (OpenAI JSONL) and Google Merchant Center (TSV). Priced pieces only."""
    os.makedirs(os.path.join(DIST, "feeds"), exist_ok=True)
    rows = []
    for p in CATALOG:
        if not p.get("num"): continue
        kind = {"Necklace":"necklace","Earrings":"earrings","Bracelet":"bracelet"}[p["cat"]]
        desc = plain(product_desc(p).replace("</p>", "</p> ")) + f" Material: {p['material']}. Colour: {p['display_color']}. Handmade {kind} from {SITE['name']}, {SITE['city']}, India. Ships across India. Order at {SITE['base_url'].split('//')[1]}, questions on WhatsApp {SITE['whatsapp_display']}."
        mat = p["material"].lower()
        made_in = "Beaded" if p.get("stone_unconfirmed") or (p.get("tier") == "Glass" and not re.search("glass|seed|opal", mat)) else {"Glass":"Glass Bead","Gemstone":"Natural Stone","Pearl":"Freshwater Pearl"}.get(p.get("tier"), "Beaded")
        noun, name = kind.title(), p["title"]
        style = shop_section(p)["id"]
        if style == "chandelier" and "chandelier" not in name.lower(): noun = "Chandelier Earrings"
        if style == "drop" and "drop" not in name.lower(): noun = "Drop Earrings"
        if style == "sets": noun = "Necklace with Earrings"
        if "lariat" in p.get("tags", []):   # people search for both names
            if name.endswith("Lariat"): name += " Necklace"
            if style != "sets": noun = "Y Necklace" if "lariat" in name.lower() else "Lariat Necklace"
        title = f'{name} – Handmade {"Personalised Beaded" if p["code"] == "CB-B07" else made_in} {noun}'   # the words buyers search for
        stones = [] if p.get("stone_unconfirmed") else p["stones"]
        born = [f"{MONTHS[m-1]} birthstone" for m, (_, _, k, stand_in) in BIRTH_INFO.items() if not stand_in and any(s["k"] == k for s in stones)]
        imgs = [img_abs(i) for i in (p["imgs"] or [p["thumb"]])]
        rows.append(dict(item_id=p["code"], about=plain(product_desc(p)), title=title[:150], description=desc[:5000], url=absu(p["path"]), brand=SITE["name"],
            seller_name=SITE["name"], image_url=imgs[0], extra_imgs=imgs[1:], availability="in_stock", price=f"{int(p['num'])}.00 INR",
            target_countries=["IN"], store_country="IN", is_eligible_search=True, cat=p["cat"], material=p["material"], color=p["display_color"],
            ptype="Jewellery > " + {"Necklace":"Necklaces","Earrings":"Earrings","Bracelet":"Bracelets"}[p["cat"]] + " > " + shop_section(p)["name"] + (" > " + ", ".join([st["n"] for st in stones] + born) if stones else ""), short_title=(p["title"] + (" (from " + rupee(p["num"]) + ")" if p["code"] == "CB-B07" else ""))[:65]))
    d = couple_design()
    if d and COUPLE_PHOTO:
        rows.append(dict(item_id=COUPLE["code"], about=COUPLE_DESC, title="Matching Couple Bracelets – Handmade Natural Stone Morse Code Pair", description=COUPLE_DESC, url=absu(COUPLE["path"]), brand=SITE["name"],
            seller_name=SITE["name"], image_url=img_abs(COUPLE_PHOTO), extra_imgs=[], availability="in_stock", price=f"{d['price']}.00 INR", target_countries=["IN"], store_country="IN", is_eligible_search=True,
            cat="Bracelet", material=COUPLE["material"], color="Pink/Brown", ptype="Jewellery > Bracelets > Rose Quartz, Tiger's Eye", short_title="Matching Couple Bracelets (pair)"))
    for fl in FLOWERS:
        if not fl["lo"]: continue
        desc = fl["ds"] + " " + FLOWER_MORE[fl["img"]] + f" Handmade chenille wire flowers from {SITE['name']}, {SITE['city']}, India. Never wilts. Ships across India. Order at {SITE['base_url'].split('//')[1]}, questions on WhatsApp {SITE['whatsapp_display']}."
        rows.append(dict(item_id=fl["img"], about=fl["ds"] + " " + FLOWER_MORE[fl["img"]], title=(fl["nm"] + " — handmade chenille wire flowers")[:150], description=desc, url=absu(fl["path"]), brand=SITE["name"],
            seller_name=SITE["name"], image_url=img_abs(flower_img(fl["img"])), extra_imgs=[img_abs(i) for i in flower_imgs(fl["img"])[1:]], availability="in_stock", price=f"{int(fl['lo'])}.00 INR",
            target_countries=["IN"], store_country="IN", is_eligible_search=True, ptype="Flowers > Chenille wire flowers", cat="Flowers", material="Chenille wire", color="Multicolour", short_title=fl["nm"][:65]))
    with open(os.path.join(DIST, "feeds", "chatgpt-products.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps({k: r[k] for k in ("item_id","title","description","url","brand","seller_name","image_url","availability","price","target_countries","store_country","is_eligible_search")}, ensure_ascii=False) + "\n")
    # Google ignores the delivery times set in Merchant Center for any piece whose feed row gives a shipping price, so the row carries the times too
    feed_shipping = "shipping(country:price:min_handling_time:max_handling_time:min_transit_time:max_transit_time)"
    cols = ["id","title","description","link","image_link","additional_image_link","availability","price","brand","condition","google_product_category","material","color","identifier_exists",feed_shipping,"product_type"]
    clean = lambda v: str(v).replace("\t", " ").replace("\n", " ")
    with open(os.path.join(DIST, "feeds", "google-products.tsv"), "w") as f:
        f.write("\t".join(cols) + "\n")
        for r in map(google_row, rows):
            vals = [r["item_id"], r["title"], r["description"], r["url"], r["image_url"], ",".join(r["extra_imgs"]), "in stock", r["price"], r["brand"], "new", GOOGLE_CAT[r["cat"]], r["material"], r["color"], "no", ":".join(["IN", f"{ship_fee(r['price'].split()[0])}.00 INR", *map(str, MAKE_DAYS + TRANSIT_DAYS)]), r["ptype"]]
            f.write("\t".join(clean(v) for v in vals) + "\n")
    # Meta catalogue (Commerce Manager > Data sources > Data feed > scheduled URL https://colorblot.store/feeds/meta-products.csv).
    # Connected to the WhatsApp Business app, it keeps the WhatsApp catalogue in step with the website: short titles, as WhatsApp shows them.
    import csv
    with open(os.path.join(DIST, "feeds", "meta-products.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id","title","description","availability","condition","price","link","image_link","additional_image_link","brand","google_product_category","material","color"])
        for r in rows:
            w.writerow([r["item_id"], r.get("short_title") or r["title"], r["description"], "in stock", "new", r["price"], r["url"], r["image_url"], ",".join(r["extra_imgs"][:10]),
                        r["brand"], GOOGLE_CAT[r["cat"]], r["material"], r["color"]])
    print(f"feeds: {len(rows)} priced pieces (flowers included)")

if __name__ == "__main__":
    if os.path.isdir(DIST):
        try: shutil.rmtree(DIST)
        except OSError: warnings.append("couldn't clear dist/ first, so files were overwritten in place (delete dist/ by hand if you removed a piece)")
    os.makedirs(DIST, exist_ok=True)
    copy_assets(); render_ideas()   # the drawings come first: the shop shows the couple pair
    build_home(); build_shop(); build_collections(); build_products(); build_morse(); build_design(); build_cart(); build_finder(); build_couple(); build_gift_pages(); build_valentines(); build_telegram_maker(); build_birthstones(); build_translator(); build_secret(); build_stones(); build_landing_pages(); build_stone_guides()
    build_gifts(); build_instagram(); build_journal(); build_flowers(); build_flower_pages(); build_workshops(); build_about(); build_faq(); build_policies(); build_404()
    build_machine_files(); build_feeds(); build_icons()
    print(f"Built {len(written)} pages into {DIST}{' (preview links)' if PREVIEW else ''}")
    for w in warnings: print("  ! " + w)
