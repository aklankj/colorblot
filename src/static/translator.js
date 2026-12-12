/* Colorblot — Morse code translator: text → dots and dashes → a bracelet drawn by design.js (headless). */
(function(){
  "use strict";
  var D = window.CBDesign, $ = function(s){ return document.querySelector(s); };
  var inp = $("#mtIn"); if (!D || !inp) return;
  var DESIGNER = window.CB_DESIGNER || "../design-your-piece/";
  var MORSE = {A:".-",B:"-...",C:"-.-.",D:"-..",E:".",F:"..-.",G:"--.",H:"....",I:"..",J:".---",K:"-.-",L:".-..",M:"--",N:"-.",O:"---",P:".--.",Q:"--.-",R:".-.",S:"...",T:"-",U:"..-",V:"...-",W:".--",X:"-..-",Y:"-.--",Z:"--..","0":"-----","1":".----","2":"..---","3":"...--","4":"....-","5":".....","6":"-....","7":"--...","8":"---..","9":"----."};
  var clean = function(w){ return w.toUpperCase().replace(/[^A-Z0-9 ]/g,"").replace(/\s+/g," ").trim(); };
  var timer = null;
  function update(){
    var w = clean(inp.value);
    $("#mtCode").textContent = w ? w.split("").map(function(c){ return c === " " ? "/" : MORSE[c]; }).join(" ") : "";
    clearTimeout(timer);
    timer = setTimeout(function(){
      if (!w) return;
      var m = D.make({who:"her", type:"Bracelet", style:"morse", stone:"amethyst", finish:"gold", vals:{"#morseWord": w.slice(0, 12)}}, 1);
      $("#mtPic").innerHTML = m.svg;
      $("#mtMake").href = DESIGNER + m.link;
      $("#mtPrice").textContent = m.price ? "From ₹" + m.price.toLocaleString("en-IN") : "";
    }, 150);
  }
  inp.addEventListener("input", update);
  $("#mtCopy").addEventListener("click", function(){
    var t = $("#mtCode").textContent;
    if (navigator.clipboard) navigator.clipboard.writeText(t).then(function(){ $("#mtCopy").textContent = "Copied"; setTimeout(function(){ $("#mtCopy").textContent = "Copy"; }, 1500); }).catch(function(){});
  });
  update();
})();
