/* Colorblot — Morse code translator: text → dots and dashes → a bracelet drawn by design.js (headless).
   The same file runs /secret-message/, the page a friend opens: it shows the code first and the word only when they tap.
   The word travels after the # in the link, lightly scrambled so it can't be read in the chat. */
(function(){
  "use strict";
  var D = window.CBDesign, $ = function(s){ return document.querySelector(s); };
  if (!D) return;
  var DESIGNER = window.CB_DESIGNER || "../design-your-piece/";
  var MORSE = {A:".-",B:"-...",C:"-.-.",D:"-..",E:".",F:"..-.",G:"--.",H:"....",I:"..",J:".---",K:"-.-",L:".-..",M:"--",N:"-.",O:"---",P:".--.",Q:"--.-",R:".-.",S:"...",T:"-",U:"..-",V:"...-",W:".--",X:"-..-",Y:"-.--",Z:"--..","0":"-----","1":".----","2":"..---","3":"...--","4":"....-","5":".....","6":"-....","7":"--...","8":"---..","9":"----."};
  var MAX = 30, FITS = 12;   /* letters in a message, and on a bracelet */
  var clean = function(w){ return w.toUpperCase().replace(/[^A-Z0-9 ]/g,"").replace(/\s+/g," ").trim().slice(0, MAX).trim(); };
  var toMorse = function(w){ return w.split("").map(function(c){ return c === " " ? "/" : MORSE[c]; }).join(" "); };
  var bracelet = function(w){ return D.make({who:"her", type:"Bracelet", style:"morse", stone:"amethyst", finish:"gold", vals:{"#morseWord": w}}, 1); };
  var pack = function(w){ return btoa(w).replace(/=+$/, ""); };
  var unpack = function(s){ try { return clean(atob(s)); } catch (e) { return ""; } };

  /* ---------- the translator ---------- */
  var inp = $("#mtIn"), timer = null;
  function update(){
    var w = clean(inp.value), fits = w.length <= FITS;
    $("#mtCode").textContent = w ? toMorse(w) : "";
    $("#mtShare").hidden = !w;
    var msg = "I've sent you a secret message in Morse code:\n\n" + toMorse(w) + "\n\nTap to see what it says: " + new URL(window.CB_SECRET, location.href).href + "#" + pack(w);
    $("#mtSend").href = "https://wa.me/?text=" + encodeURIComponent(msg);
    $("#mtCopyMsg").setAttribute("data-msg", msg);
    $("#mtLong").hidden = fits;
    $("#mtBead").hidden = !fits;
    clearTimeout(timer);
    timer = setTimeout(function(){
      if (!w || !fits) return;
      var m = bracelet(w);
      $("#mtPic").innerHTML = m.svg;
      $("#mtMake").href = DESIGNER + m.link;
      $("#mtPrice").textContent = m.price ? "From ₹" + m.price.toLocaleString("en-IN") : "";
    }, 150);
  }
  function copy(b, t){
    var old = b.textContent, show = function(m){ b.textContent = m; setTimeout(function(){ b.textContent = old; }, 1500); };
    if (navigator.clipboard) navigator.clipboard.writeText(t).then(function(){ show("Copied"); }, function(){ show("Couldn't copy"); });
    else show("Couldn't copy");
  }
  if (inp) {
    inp.addEventListener("input", update);
    $("#mtCopy").addEventListener("click", function(){ copy(this, $("#mtCode").textContent); });
    $("#mtCopyMsg").addEventListener("click", function(){ copy(this, this.getAttribute("data-msg")); });
    update();
  }

  /* ---------- the friend's page ---------- */
  if (!$("#smCode")) return;
  function open(){
    var w = unpack(location.hash.slice(1));
    $("#smNone").hidden = !!w; $("#smBox").hidden = !w; $("#smAfter").hidden = true; $("#smShow").hidden = false; $("#smSaid").textContent = "";
    if (!w) return;
    var box = $("#smCode"); box.textContent = ""; box.classList.remove("on");
    w.split(" ").forEach(function(word){
      var g = document.createElement("span"); g.className = "sm-word";
      word.split("").forEach(function(c){
        var s = document.createElement("span"), m = document.createElement("i"), l = document.createElement("b");
        m.textContent = MORSE[c]; l.setAttribute("data-l", c); l.textContent = "?"; l.setAttribute("aria-hidden", "true");
        s.appendChild(m); s.appendChild(l); g.appendChild(s);
      });
      box.appendChild(g);
    });
    $("#smShow").onclick = function(){
      var ls = box.querySelectorAll("b"), gap = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : Math.min(260, 2400 / ls.length);
      $("#smShow").hidden = true;
      Array.prototype.forEach.call(ls, function(l, i){ setTimeout(function(){ l.textContent = l.getAttribute("data-l"); l.className = "on"; }, gap * i); });
      setTimeout(function(){
        $("#smSaid").textContent = "It says " + w + ".";
        $("#smAfter").hidden = false;
        $("#smBead").hidden = w.length > FITS;
        if (w.length > FITS) return;
        var m = bracelet(w); $("#smPic").innerHTML = m.svg; $("#smMake").href = DESIGNER + m.link;
      }, gap * ls.length + 200);
    };
  }
  window.addEventListener("hashchange", open);
  open();
})();
