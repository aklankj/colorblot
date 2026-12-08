/* Colorblot — "Design your piece" builder. Stone data comes from window.CB_STONES (written by build.py). */
(function(){
  "use strict";
  var $ = function(s){return document.querySelector(s)};
  var STONES = window.CB_STONES || [];
  var rupee = function(n){return "₹" + n.toLocaleString("en-IN")};
  var TYPES = [["Bracelet","Bracelet"],["Necklace","Necklace"],["Earrings","Earrings"]];
  /* base prices per type and tier come from src/prices.json via build.py */
  var TIERBASE = window.CB_TIERBASE || {Bracelet:{beaded:250,semi:450,pearl:750},Necklace:{beaded:550,semi:900,pearl:1200},Earrings:{beaded:250,semi:350,pearl:700}};
  var IDEAS_BASE = [["minimal","Dainty & minimal"],["layered","Double-layered"],["statement","Bold & statement"]];
  var IDEAS_NECK = IDEAS_BASE.concat([["lariat","Lariat / Y-drop"]]);
  var CLASPS = [["lobster","Lobster clasp","Secure, easy one-handed"],["toggle","Toggle (bar & ring)","Fastens at the front"],["memory","Memory wire","No clasp — fits any wrist"],["shook","S-hook","Elegant vintage hook"]];
  var EXTRAS = [["letter","Letter beads",49],["charm","A charm",79],["box","Gift box + note",99],["morse","Morse-code word",0]];
  var MORSE = {A:".-",B:"-...",C:"-.-.",D:"-..",E:".",F:"..-.",G:"--.",H:"....",I:"..",J:".---",K:"-.-",L:".-..",M:"--",N:"-.",O:"---",P:".--.",Q:"--.-",R:".-.",S:"...",T:"-",U:"..-",V:"...-",W:".--",X:"-..-",Y:"-.--",Z:"--..","0":"-----","1":".----","2":"..---","3":"...--","4":"....-","5":".....","6":"-....","7":"--...","8":"---..","9":"----."};
  var toMorse = function(w){return w.toUpperCase().split("").map(function(c){return c===" "?"/":(MORSE[c]||"")}).join(" ").trim()};
  var qs = new URLSearchParams(location.search);
  var sel = {type:"Bracelet", stone:(qs.get("stone")||"amethyst"), idea:"minimal", clasp:"lobster", extras:{}};
  if (qs.get("morse")) { sel.extras.morse = true; }
  if (!STONES.some(function(s){return s.k===sel.stone})) sel.stone = STONES[0].k;

  function pills(id, arr, active, pick, dot){
    var el = $(id);
    el.innerHTML = arr.map(function(a){
      var d = dot ? '<span class="sw" style="background:'+dot(a[0])+'"></span>' : "";
      return '<button type="button" class="opt" data-k="'+a[0]+'" aria-pressed="'+active(a[0])+'">'+d+'<span>'+a[1]+(a[2]?'<small>'+a[2]+'</small>':'')+'</span></button>';
    }).join("");
    Array.prototype.forEach.call(el.querySelectorAll(".opt"), function(b){ b.onclick = function(){ pick(b.getAttribute("data-k")); render(); }; });
  }
  function render(){
    var stone = STONES.filter(function(s){return s.k===sel.stone})[0];
    pills("#o-type", TYPES, function(k){return sel.type===k}, function(k){ sel.type=k; if(sel.idea==="lariat"&&k!=="Necklace") sel.idea="minimal"; });
    pills("#o-stone", STONES.map(function(s){return [s.k,s.n]}), function(k){return sel.stone===k}, function(k){ sel.stone=k; }, function(k){ return STONES.filter(function(s){return s.k===k})[0].hex; });
    $("#stoneNote").innerHTML = 'Traditionally: <b>' + stone.mean + '</b>';
    var ideas = sel.type==="Necklace" ? IDEAS_NECK : IDEAS_BASE;
    pills("#o-idea", ideas, function(k){return sel.idea===k}, function(k){ sel.idea=k; });
    var showClasp = sel.type !== "Earrings";
    $("#claspField").hidden = !showClasp;
    pills("#o-clasp", CLASPS, function(k){return sel.clasp===k}, function(k){ sel.clasp=k; });
    pills("#o-extra", EXTRAS.map(function(e){return [e[0],e[1]]}), function(k){return !!sel.extras[k]}, function(k){ if(sel.extras[k]) delete sel.extras[k]; else sel.extras[k]=true; });
    var morseOn = !!sel.extras.morse && sel.type==="Bracelet";
    $("#morseField").hidden = !morseOn;
    var word = $("#morseWord").value.trim();
    $("#morseOut").textContent = morseOn && word ? toMorse(word) : "";
    var base = TIERBASE[sel.type][stone.tier]; if (base === undefined) base = null; var extrasTotal = 0, exNames = [];
    EXTRAS.forEach(function(e){ if(sel.extras[e[0]]){ exNames.push(e[1]); extrasTotal += e[2]; } });
    var ideaLabel = ideas.filter(function(i){return i[0]===sel.idea})[0][1];
    var claspLabel = CLASPS.filter(function(c){return c[0]===sel.clasp})[0][1];
    var note = $("#ideaText").value.trim();
    var rows = [["Piece",sel.type],["Stone",stone.n],["Meaning",stone.mean],["Design",ideaLabel]];
    if (showClasp) rows.push(["Clasp",claspLabel]);
    if (exNames.length) rows.push(["Extras",exNames.join(", ")]);
    if (morseOn && word) rows.push(["Word",word.toUpperCase()]);
    if (note) rows.push(["Note",note]);
    $("#sumRows").innerHTML = rows.map(function(r){return '<div class="srow"><span class="k">'+r[0]+'</span><span class="v">'+r[1]+'</span></div>'}).join("");
    var est = base===null ? null : base + extrasTotal;
    $("#estAmt").textContent = est===null ? "Quoted on WhatsApp" : rupee(est);
    var msg = "Hi Colorblot! I'd like to design a piece:\n• Type: "+sel.type+"\n• Stone: "+stone.n+"\n• Design: "+ideaLabel;
    if (showClasp) msg += "\n• Clasp: "+claspLabel;
    if (exNames.length) msg += "\n• Extras: "+exNames.join(", ");
    if (morseOn && word) msg += "\n• Morse word: "+word.toUpperCase();
    if (note) msg += "\n• Note: "+note;
    msg += est!==null ? "\n• Estimate: "+rupee(est) : "\n• (pearl — please quote)";
    $("#designWa").setAttribute("data-wa", msg);
  }
  $("#morseWord").addEventListener("input", render);
  $("#ideaText").addEventListener("input", render);
  render();
})();
