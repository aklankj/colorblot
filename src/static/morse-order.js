/* Colorblot — the order form on /morse-code-bracelet/. Puts the customer's word, beads, chain, finish, pair, date,
   colour and note into the WhatsApp message with the price, and asks for the word before WhatsApp opens.
   Prices come from window.CB_MO (built from prices.json, custom-pricing.json and site.json). site.js adds the "(via …)" tag. */
(function(){
  "use strict";
  var $ = function(s){ return document.querySelector(s); };
  var box = $("#moForm"), btn = $('a[data-wa-kind="morse"]'); if (!box || !btn) return;
  var word = $("#moWord"), date = $("#moDate"), colour = $("#moColour"), note = $("#moNote"), out = $("#moOut"), err = $("#moErr"), demo = $("#moDemo"), priceEl = $("#moPrice");
  var MORSE = window.CB_MORSE, CFG = window.CB_MO || {}, tried = false;
  var pick = {beads: "", chain: "Stainless steel", finish: "Silver", count: "1"};
  var clean = function(w){ return w.toUpperCase().replace(/[^A-Z0-9 ]/g,"").replace(/\s+/g," ").trim(); };
  var code = function(w){ return w.split("").map(function(c){ return c === " " ? "/" : MORSE[c]; }).join(" "); };
  var rupee = function(n){ return "₹" + Math.round(n).toLocaleString("en-IN"); };
  var roundTo = function(n){ var r = CFG.round || 1; return Math.round(n / r) * r; };
  function price(){
    var one = pick.chain === "Sterling silver" ? Math.max(CFG.sterling || 0, (CFG.beads || {})[pick.beads] || 0) : (CFG.beads || {})[pick.beads];
    if (!one) return null;
    var pair = pick.count === "2", total = pair ? roundTo(one * (100 + (CFG.pair_pct || 0)) / 100) : one;
    var ship = total >= (CFG.free_over || Infinity) ? 0 : (CFG.ship || 0);
    return {from: pick.chain === "Sterling silver", pair: pair, total: total, ship: ship};
  }
  function priceText(p){
    if (!p) return "";
    return (p.from ? "from " : "") + rupee(p.total) + (p.pair ? " for the pair" : "") + (p.ship ? " + " + rupee(p.ship) + " shipping" : ", free shipping");
  }
  function update(){
    var w = clean(word.value), d = date.value.trim(), c = colour.value.trim(), n = note.value.trim(), p = price();
    out.textContent = w ? code(w) : "";
    demo.hidden = !!w;
    var bad = !w && tried;
    err.hidden = !bad;
    err.textContent = word.value.trim() ? "Please use English letters or numbers, so we can turn it into Morse code." : "Type your word, name or date first, so Drishty knows what to spell.";
    word.setAttribute("aria-invalid", bad ? "true" : "false");
    priceEl.textContent = p ? "Your price: " + priceText(p) : "Pick your beads to see the price.";
    btn.setAttribute("data-wa", "Hi Colorblot! I'd like " + (pick.count === "2" ? "a matching pair of Morse code bracelets." : "a Morse code bracelet.") +
      "\n• Word: " + w + " = " + code(w) +
      "\n• Beads: " + (pick.beads || "not decided yet") +
      "\n• Chain: " + pick.chain + ", " + (pick.finish === "One of each" ? "one gold, one silver" : pick.finish.toLowerCase()) +
      (d ? "\n• Date: " + d : "") + (c ? "\n• Colour: " + c : "") + (n ? "\n• Note: " + n : "") +
      (p ? "\n• Price shown: " + priceText(p) : ""));
  }
  [word, date, colour, note].forEach(function(e){ e.addEventListener("input", update); });
  Object.keys(pick).forEach(function(g){
    var all = box.querySelectorAll("[data-" + g + "]");
    Array.prototype.forEach.call(all, function(b){
      b.addEventListener("click", function(){
        var v = b.getAttribute("data-" + g);
        pick[g] = (g === "beads" && pick[g] === v) ? "" : v;   /* beads can be un-picked; the others always keep one choice */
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
  word.addEventListener("keydown", function(e){ if (e.key === "Enter"){ e.preventDefault(); btn.click(); } });
  /* on window so it runs before site.js, which would open WhatsApp and count the tap */
  window.addEventListener("click", function(e){
    if (!(e.target.closest && e.target.closest("a") === btn)) return;
    tried = true; update();
    if (!clean(word.value)){ e.preventDefault(); e.stopImmediatePropagation(); word.focus({preventScroll:true}); word.scrollIntoView({block:"center"}); }
  }, true);
  box.hidden = false;
  sync();
})();
