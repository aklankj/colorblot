/* Colorblot — the order form on /morse-code-bracelet/.
   As the customer types, design.js (loaded headless) draws the bracelet bead by bead, in the beads, stone, finish and
   number they pick. "Order now" puts that exact design in the cart (with their date, colour and note), where they set the
   wrist size, add their address and pay by UPI. "Ask a question" opens WhatsApp with every choice in the message.
   A sterling silver chain is priced "from", so it goes to WhatsApp only.
   Prices come from window.CB_MO (built from prices.json, custom-pricing.json and site.json). site.js adds the "(via …)" tag. */
(function(){
  "use strict";
  var $ = function(s){ return document.querySelector(s); };
  var box = $("#moForm"), btn = $('a[data-wa-kind="morse"]'); if (!box || !btn) return;
  var word = $("#moWord"), date = $("#moDate"), colour = $("#moColour"), note = $("#moNote"), out = $("#moOut"), err = $("#moErr"), demo = $("#moDemo"), priceEl = $("#moPrice");
  var payBtn = $("#moPay"), payNote = $("#moPayNote"), pic = $("#moPic"), cap = $("#moPicCap"), stoneWrap = $("#moStoneWrap");
  var D = window.CBDesign;
  var MORSE = window.CB_MORSE, CFG = window.CB_MO || {}, tried = false;
  var pick = {beads: "Glass", stone: "amethyst", chain: "Stainless steel", finish: "Silver", count: "1"};
  var clean = function(w){ return w.toUpperCase().replace(/[^A-Z0-9 ]/g,"").replace(/\s+/g," ").trim(); };
  var code = function(w){ return w.split("").map(function(c){ return c === " " ? "/" : MORSE[c]; }).join(" "); };
  var rupee = function(n){ return "₹" + Math.round(n).toLocaleString("en-IN"); };
  var roundTo = function(n){ var r = CFG.round || 1; return Math.round(n / r) * r; };
  var waLabel = btn.lastChild;   /* the text after the WhatsApp icon */
  function price(){
    var one = pick.chain === "Sterling silver" ? Math.max(CFG.sterling || 0, (CFG.beads || {})[pick.beads] || 0) : (CFG.beads || {})[pick.beads];
    if (!one) return null;
    var pair = pick.count === "2", total = pair ? roundTo(one * (100 + (CFG.pair_pct || 0)) / 100) : one;
    var ship = total > (CFG.free_over || Infinity) ? 0 : (CFG.ship || 0);
    return {from: pick.chain === "Sterling silver", pair: pair, total: total, ship: ship};
  }
  function priceText(p){
    if (!p) return "";
    return (p.from ? "from " : "") + rupee(p.total) + (p.pair ? " for the pair" : "") + (p.ship ? " + " + rupee(p.ship) + " shipping" : ", free shipping");
  }
  /* the same piece in the designer's terms */
  function design(w){
    var stone = pick.beads === "Glass" ? "glass" : pick.beads === "Freshwater pearl" ? "freshwater-pearl" : pick.beads === "Natural stone" ? pick.stone : "glass";
    var finish = pick.finish === "Gold" ? "gold" : pick.finish === "One of each" ? "gold" : "silver";
    var cfg = {who: pick.count === "2" ? "pair" : "her", type: "Bracelet", style: "morse", stone: stone, finish: finish, vals: {"#morseWord": w}};
    if (pick.count === "2") { cfg.wrist = "16"; cfg.wrist2 = "19"; }
    return D.make(cfg, 1);
  }
  function extras(){
    var d = date.value.trim(), c = colour.value.trim(), n = note.value.trim(), bits = [];
    if (pick.finish === "One of each") bits.push("Finish: one gold, one silver");
    if (d) bits.push("Date: " + d);
    if (c) bits.push("Colour: " + c);
    if (n) bits.push(n);
    return bits.join(". ");
  }
  var timer = null;
  function drawPreview(w){
    if (!D || !pic) return;
    clearTimeout(timer);
    timer = setTimeout(function(){
      var m = design(w || "LOVE");
      pic.innerHTML = m.svg;
      cap.textContent = w ? "Your bracelet, drawn as you type. Drishty makes it by hand to match." : "Example: type your word above and watch it take shape.";
    }, 120);
  }
  function update(){
    var w = clean(word.value), d = date.value.trim(), c = colour.value.trim(), n = note.value.trim(), p = price();
    out.textContent = w ? code(w) : "";
    var bad = !w && tried;
    err.hidden = !bad;
    err.textContent = word.value.trim() ? "Please use English letters or numbers, so we can turn it into Morse code." : "Type your word, name or date first, so Drishty knows what to spell.";
    word.setAttribute("aria-invalid", bad ? "true" : "false");
    priceEl.textContent = p ? "Your price: " + priceText(p) : "Pick your beads to see the price.";
    if (stoneWrap) stoneWrap.hidden = pick.beads !== "Natural stone";
    drawPreview(w);
    btn.setAttribute("data-wa", "Hi Colorblot! I'd like " + (pick.count === "2" ? "a matching pair of Morse code bracelets." : "a Morse code bracelet.") +
      "\n• Word: " + w + " = " + code(w) +
      "\n• Beads: " + (pick.beads ? pick.beads + (pick.beads === "Natural stone" && D ? " (" + stoneName(pick.stone) + ")" : "") : "not decided yet") +
      "\n• Chain: " + pick.chain + ", " + (pick.finish === "One of each" ? "one gold, one silver" : pick.finish.toLowerCase()) +
      (d ? "\n• Date: " + d : "") + (c ? "\n• Colour: " + c : "") + (n ? "\n• Note: " + n : "") +
      (p ? "\n• Price shown: " + priceText(p) : ""));
    /* pay here when the price is fixed (stainless steel chain); sterling silver is "from", so we confirm it on WhatsApp first */
    var canPay = !!(D && payBtn && p && !p.from);
    if (payBtn) {
      payBtn.hidden = !canPay;
      if (canPay) payBtn.textContent = "Order now, " + rupee(p.total);
    }
    if (window.cbBuyBar) window.cbBuyBar(canPay ? rupee(p.total) + (p.pair ? " for the pair" : "") : "");
    btn.className = canPay ? "btn btn-ghost btn-wa-alt" : "btn btn-wa";
    if (waLabel && waLabel.nodeType === 3) waLabel.nodeValue = canPay ? "Ask a question" : "Order on WhatsApp";
    if (payNote) {
      payNote.hidden = !(D && payBtn && (canPay || (p && p.from)));
      payNote.textContent = canPay ? "Next you choose the wrist size, add your address and pay by UPI. Shipping is added in the cart." :
        "A sterling silver chain depends on your word's length, so we confirm the price on WhatsApp before you pay.";
    }
  }
  function stoneName(k){ var s = (D.stones || []).filter(function(x){ return x.k === k; })[0]; return s ? s.n : k; }
  [word, date, colour, note].forEach(function(e){ e.addEventListener("input", update); });
  Object.keys(pick).forEach(function(g){
    var all = box.querySelectorAll("[data-" + g + "]");
    Array.prototype.forEach.call(all, function(b){
      b.addEventListener("click", function(){
        var v = b.getAttribute("data-" + g);
        pick[g] = v;
        if (g === "finish" && v === "One of each") pick.count = "2";
        if (g === "count" && v === "1" && pick.finish === "One of each") pick.finish = "Silver";
        sync();
      });
    });
  });
  function sync(){
    Object.keys(pick).forEach(function(g){
      Array.prototype.forEach.call(box.querySelectorAll("[data-" + g + "]"), function(x){ x.setAttribute("aria-pressed", String(x.getAttribute("data-" + g) === pick[g])); });
    });
    update();
  }
  function needWord(e){
    tried = true; update();
    if (clean(word.value)) return false;
    e.preventDefault(); e.stopImmediatePropagation(); word.focus({preventScroll:true}); word.scrollIntoView({block:"center"});
    return true;
  }
  /* the list of ideas further down: tap a word to see it on the bracelet */
  Array.prototype.forEach.call(document.querySelectorAll("[data-say]"), function(b){
    b.addEventListener("click", function(){ word.value = b.getAttribute("data-say"); update(); $("#moForm").scrollIntoView({block: "start", behavior: "smooth"}); });
  });
  word.addEventListener("keydown", function(e){ if (e.key === "Enter"){ e.preventDefault(); (payBtn && !payBtn.hidden ? payBtn : btn).click(); } });
  /* on window so it runs before site.js, which would open WhatsApp and count the tap */
  window.addEventListener("click", function(e){
    var a = e.target.closest && e.target.closest("a");
    if (a === btn) { needWord(e); return; }
    if (payBtn && a === payBtn) {
      if (needWord(e)) return;
      var p = price();
      if (!pick.beads || !p) {
        e.preventDefault(); priceEl.textContent = "Pick your beads first, so we know what to make.";
        box.querySelector("[data-beads]").focus({preventScroll:true}); box.querySelector("[data-beads]").scrollIntoView({block:"center"}); return;
      }
      e.preventDefault();
      window.CBCart.add({k: "design", link: design(clean(word.value)).link, title: pick.count === "2" ? "Matching Morse code bracelets" : "Morse code bracelet", note: extras()}, true);
      location.href = window.CB_CART_URL;
    }
  }, true);
  box.hidden = false;
  if (demo && D) demo.hidden = true;   /* the live preview takes its place */
  sync();
})();
