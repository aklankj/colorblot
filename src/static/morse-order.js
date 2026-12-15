/* Colorblot — the order form on /morse-code-bracelet/. Puts the customer's word, beads, colour and note
   into the WhatsApp message, and asks for the word before WhatsApp opens. site.js adds the "(via …)" tag. */
(function(){
  "use strict";
  var $ = function(s){ return document.querySelector(s); };
  var box = $("#moForm"), btn = $('a[data-wa-kind="morse"]'); if (!box || !btn) return;
  var word = $("#moWord"), colour = $("#moColour"), note = $("#moNote"), out = $("#moOut"), err = $("#moErr"), demo = $("#moDemo");
  var MORSE = window.CB_MORSE, beads = "", tried = false;
  var clean = function(w){ return w.toUpperCase().replace(/[^A-Z0-9 ]/g,"").replace(/\s+/g," ").trim(); };
  var code = function(w){ return w.split("").map(function(c){ return c === " " ? "/" : MORSE[c]; }).join(" "); };
  function update(){
    var w = clean(word.value), c = colour.value.trim(), n = note.value.trim();
    out.textContent = w ? code(w) : "";
    demo.hidden = !!w;
    var bad = !w && tried;
    err.hidden = !bad;
    err.textContent = word.value.trim() ? "Please use English letters or numbers, so we can turn it into Morse code." : "Type your word, name or date first, so Drishty knows what to spell.";
    word.setAttribute("aria-invalid", bad ? "true" : "false");
    btn.setAttribute("data-wa", "Hi Colorblot! I'd like a Morse code bracelet." +
      "\n• Word: " + w + " = " + code(w) +
      "\n• Beads: " + (beads || "not decided yet") +
      (c ? "\n• Colour: " + c : "") + (n ? "\n• Note: " + n : ""));
  }
  [word, colour, note].forEach(function(e){ e.addEventListener("input", update); });
  Array.prototype.forEach.call(box.querySelectorAll("[data-beads]"), function(b, i, all){
    b.addEventListener("click", function(){
      beads = beads === b.getAttribute("data-beads") ? "" : b.getAttribute("data-beads");
      Array.prototype.forEach.call(all, function(x){ x.setAttribute("aria-pressed", String(!!beads && x === b)); });
      update();
    });
  });
  word.addEventListener("keydown", function(e){ if (e.key === "Enter"){ e.preventDefault(); btn.click(); } });
  /* on window so it runs before site.js, which would open WhatsApp and count the tap */
  window.addEventListener("click", function(e){
    if (!(e.target.closest && e.target.closest("a") === btn)) return;
    tried = true; update();
    if (!clean(word.value)){ e.preventDefault(); e.stopImmediatePropagation(); word.focus({preventScroll:true}); word.scrollIntoView({block:"center"}); }
  }, true);
  box.hidden = false;
  update();
})();
