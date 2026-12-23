/* Colorblot — "Design your piece".
   Data written by build.py:
     window.CB_STONES  stones + meanings
     window.CB_PRICES  {type:{Glass|Gemstone|Pearl:price}} from src/prices.json
     window.CB_RULES   src/custom-pricing.json (strands, pairs, sets, derived types, extras, charms, birthstones)
     window.CB_SHIP    shipping fee, free-above amount, pickup, delivery time (site.json)
   The person picks who it's for, the piece, style, stone, finish and size; a preview card redraws as they go,
   and "Send my design" opens WhatsApp with every choice, their details, shipping, total and a link back to the card. */
(function(){
  "use strict";
  var $ = function(s){return document.querySelector(s)};
  var STONES = window.CB_STONES || [];
  var PRICES = window.CB_PRICES || {};
  var RULES = window.CB_RULES || {};
  var SHIP = window.CB_SHIP || {fee:150, free_above:1500, pickup:"Pick up in Bellandur, Bengaluru"};
  var rupee = function(n){return "₹" + Math.round(n).toLocaleString("en-IN")};
  var esc = function(s){return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})};

  /* ---------- choices ---------- */
  var WHO = [["her","For her"],["him","For him"],["pair","A pair","his & hers"],["family","Mother & daughter"],["friends","Sisters / friends","2–4 matching"]];
  var GROUP = {pair:1, family:1, friends:1};
  var MATCHING = [["Bracelet","Matching bracelets"]];
  var TYPES = {her:[["Bracelet","Bracelet"],["Necklace","Necklace"],["Earrings","Earrings"],["Anklet","Anklet"],["Set","A set"],["Bag charm","Bag charm"],["Phone charm","Phone charm"]],
               him:[["Bracelet","Bracelet"],["Necklace","Necklace"],["Bag charm","Bag charm"],["Phone charm","Phone charm"]],
               pair:MATCHING, family:MATCHING, friends:MATCHING};
  var MORSE_STYLE = ["morse","Morse code word","spells it in beads"];
  var STYLES = {
    Bracelet:[MORSE_STYLE,["beads","Stone beads"],["statement","Bold & chunky"]],
    Necklace:[["minimal","Dainty pendant"],["layered","Layered","2 or 3 strands"],["statement","Statement"],["lariat","Lariat / Y-drop"]],
    Earrings:[["drop","Simple drops"],["chandelier","Chandeliers"]],
    Anklet:[["beads","Stone beads","with little drops"],MORSE_STYLE],
    "Bag charm":[["beads","Beaded"],MORSE_STYLE],
    "Phone charm":[["beads","Beaded"],MORSE_STYLE],
    Set:[["brace-ear","Bracelet + earrings"],["neck-ear","Necklace + earrings"]]
  };
  var HIM_STYLES = {Necklace:["minimal","layered"]};
  var MORSE_TYPES = {Bracelet:1, Anklet:1, "Bag charm":1, "Phone charm":1};
  var FINISH = [["gold","Gold-tone"],["silver","Silver-tone"],["black","Matte black","black cord"]];
  var CLASPS = [["lobster","Lobster clasp","secure, one-handed"],["toggle","Toggle","bar & ring"],["slide","Sliding knot","adjustable"]];
  var LENGTHS = [["40","Choker","40 cm"],["45","Princess","45 cm"],["55","Matinee","55 cm"],["70","Long","70 cm"]];
  var OCC = ["Birthday","Anniversary","Valentine's","Rakhi","Wedding","For myself","Just because"];
  var EXTRAS = (RULES.extras || []).map(function(e){ return [e.k, e.label, e.price, e.ask || ""]; });
  var CHARMS = (RULES.charms || []).map(function(c){ return [c.k, c.label]; });
  var ZODIAC = ["Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces"];
  var ZGLYPH = ["♈","♉","♊","♋","♌","♍","♎","♏","♐","♑","♒","♓"];
  var MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];
  var BIRTH = RULES.birthstones || {};
  var NTH = ["", "One strand", "Two strands", "Three strands"], LAYER = ["", "Single", "Double-layer", "Triple-layer"];
  var MORSE = {A:".-",B:"-...",C:"-.-.",D:"-..",E:".",F:"..-.",G:"--.",H:"....",I:"..",J:".---",K:"-.-",L:".-..",M:"--",N:"-.",O:"---",P:".--.",Q:"--.-",R:".-.",S:"...",T:"-",U:"..-",V:"...-",W:".--",X:"-..-",Y:"-.--",Z:"--..","0":"-----","1":".----","2":"..---","3":"...--","4":"....-","5":".....","6":"-....","7":"--...","8":"---..","9":"----."};
  var TIERNAME = {beaded:"Glass",semi:"Gemstone",pearl:"Pearl"};

  var qs = new URLSearchParams(location.search);
  var sel = {who:"her", type:"Bracelet", style:"beads", stone:"amethyst", finish:"gold", strands:1, wrist:"16", wrist2:"19", len:"45",
             clasp:"lobster", extras:{}, occ:"", deliv:"ship", count:2, charm:"heart", zodiac:"0", month:"", ankle:"23", stone2:"", swap:""};
  if (qs.get("morse")) sel.style = "morse";
  if (qs.get("for") === "him") { sel.who = "him"; sel.stone = "tigers-eye"; sel.finish = "black"; sel.wrist = "19"; }
  if (GROUP[qs.get("for")]) sel.who = qs.get("for");
  if (qs.get("extra") && EXTRAS.some(function(x){ return x[0] === qs.get("extra"); })) sel.extras[qs.get("extra")] = true;
  if (qs.get("stone") && STONES.some(function(s){return s.k===qs.get("stone")})) sel.stone = qs.get("stone");

  /* a design travels as ?d=…&e=… (choices + words only, never personal details), so the link in the WhatsApp message reopens the exact card.
     d = the original fields (older links still open); e = what was added later: EKEYS, then the letter beads, then the
     second stone and whether a pair swaps one bead (only when there is a second stone, so other links stay as they were). */
  var METAL_KEYS = {gold:1, silver:1, black:1};
  var KEYS = ["who","type","style","stone","finish","strands","wrist","wrist2","len","clasp"];
  var EKEYS = ["count","charm","zodiac","month","ankle"];
  var safe = function(v){ return String(v).replace(/[^A-Za-z0-9 _-]/g,"").replace(/ /g,"_"); };
  function encodeDesign(w1, w2, w3){
    var parts = KEYS.map(function(k){ return safe(sel[k]); });
    parts.push(Object.keys(sel.extras).join(",") || "-", (w1 || "-").replace(/ /g,"_"), (w2 || "-").replace(/ /g,"_"));
    if (w3) parts.push(w3.replace(/ /g,"_"));
    var letters = val("#ask-letter");
    var two = stone2() ? "." + safe(sel.stone2) + "." + (swapped() ? "1" : "0") : "";
    return parts.join(".") + "&e=" + EKEYS.map(function(k){ return safe(sel[k]) || "-"; }).join(".") + (letters ? "." + safe(letters) : two ? ".-" : "") + two;
  }
  var shared = null;
  try {
    var d = (qs.get("d") || "").split(".");
    if (d.length === KEYS.length + 3 || d.length === KEYS.length + 4) {
      KEYS.forEach(function(k, i){ sel[k] = d[i].replace(/_/g," "); });
      sel.strands = Math.min(3, Math.max(1, +sel.strands || 1)); sel.extras = {};
      if (d[KEYS.length] !== "-") d[KEYS.length].split(",").forEach(function(k){ sel.extras[k] = true; });
      var un = function(w){ return w === "-" ? "" : w.replace(/_/g," ").toUpperCase().replace(/[^A-Z0-9 ]/g,""); };
      shared = {w1: un(d[KEYS.length+1]), w2: un(d[KEYS.length+2]), w3: un(d[KEYS.length+3] || "-"), letters: ""};
      var e = (qs.get("e") || "").split(".");
      EKEYS.forEach(function(k, i){ if (e[i] && e[i] !== "-") sel[k] = e[i].replace(/_/g," "); });
      sel.count = Math.min(4, Math.max(2, +sel.count || 2));
      if (e[EKEYS.length] && e[EKEYS.length] !== "-") shared.letters = e[EKEYS.length].replace(/_/g," ");
      if (e[EKEYS.length+1]) { sel.stone2 = e[EKEYS.length+1]; sel.swap = e[EKEYS.length+2] === "1" ? "1" : ""; }
      if (!TYPES[sel.who] || !STYLES[sel.type] || !METAL_KEYS[sel.finish]) throw 0;
    }
  } catch (err) { shared = null; sel.who = "her"; sel.type = "Bracelet"; sel.finish = "gold"; sel.strands = 1; }
  if (!STONES.some(function(s){return s.k===sel.stone})) sel.stone = STONES[0].k;
  var stoneOf = function(k){return STONES.filter(function(s){return s.k===k})[0]};
  /* a second stone: on one piece the two stones alternate (both your birthstones); in a couple or mother-daughter pair
     the first stone is hers / mum's and the second is his / the daughter's. "Swap one bead" then puts one bead of each
     person's stone in the other's bracelet. Mixes and "let Drishty choose" have no second stone. */
  var REAL = function(s){ return s && s.k !== "glass" && s.k !== "outfit" && s.k !== "surprise"; };
  var isDuo = function(){ return sel.who === "pair" || sel.who === "family"; };
  function stone2(){ var a = stoneOf(sel.stone), b = stoneOf(sel.stone2); return sel.who !== "friends" && REAL(a) && REAL(b) && a.k !== b.k ? b : null; }
  function swapped(){ return !!(sel.swap && isDuo() && stone2()); }
  var NAMES = function(){ return sel.who === "pair" ? ["Hers", "His"] : ["Mum's", "Daughter's"]; };
  function stoneText(st){
    var b = stone2(); if (!b) return st.n;
    return isDuo() ? NAMES()[0] + ": " + st.n + ", " + NAMES()[1].toLowerCase() + ": " + b.n : st.n + " and " + b.n;
  }
  /* how many different words the piece can carry: one per strand, or one each for a couple or mother and daughter */
  function wordSlots(isMorse){ return !isMorse || sel.type !== "Bracelet" ? 1 : isDuo() ? 2 : isGroup() ? 1 : sel.strands; }

  /* ---------- small helpers ---------- */
  function pills(id, arr, isOn, pick, dot){
    var el = $(id); if (!el) return;
    el.innerHTML = arr.map(function(a){
      var d = dot ? dot(a[0]) : "";
      return '<button type="button" class="opt" data-k="'+esc(a[0])+'" aria-pressed="'+isOn(a[0])+'">'+d+'<span>'+esc(a[1])+(a[2]?'<small>'+esc(a[2])+'</small>':'')+'</span></button>';
    }).join("");
    Array.prototype.forEach.call(el.querySelectorAll(".opt"), function(b){ b.onclick = function(){ pick(b.getAttribute("data-k")); render(); }; });
  }
  var swatch = function(hex){ return '<span class="sw" style="background:'+hex+'"></span>'; };
  var VALS = null;   // headless use: field values come from here instead of the form
  function val(id){ if (VALS) return String(VALS[id] || "").trim(); var e = $(id); return e ? e.value.trim() : ""; }
  var clean = function(w){ return w.toUpperCase().replace(/[^A-Z0-9 ]/g,"").replace(/\s+/g," ").trim(); };
  var toMorse = function(w){ return w.split("").map(function(c){return c===" "?"/":MORSE[c]}).join(" "); };
  var isGroup = function(){ return !!GROUP[sel.who]; };
  var people = function(){
    if (sel.who === "pair") return [["Hers", sel.wrist], ["His", sel.wrist2]];
    if (sel.who === "family") return [["Mum", sel.wrist], ["Daughter", sel.wrist2]];
    var out = []; for (var i = 1; i <= sel.count; i++) out.push(["Bracelet " + i, sel.wrist]); return out;
  };

  /* ---------- the drawing ---------- */
  var METAL = {
    gold:  {hi:"#FBE7A6", mid:"#E2B54E", lo:"#A87622", line:"#8A5E1A", chain:"#C99A3A", name:"Gold-tone"},
    silver:{hi:"#FFFFFF", mid:"#C9CED6", lo:"#8C939D", line:"#6E747D", chain:"#A7ADB6", name:"Silver-tone"},
    black: {hi:"#6A6A6A", mid:"#2F2F2F", lo:"#111111", line:"#000000", chain:"#2A2A2A", name:"Matte black"}
  };
  function stoneColors(st){
    if (st.k === "glass") return ["#B79CD0","#3FA9B5","#E3B6C4","#C9A24B","#9E3B44"];
    if (st.k === "surprise") return ["#B79CD0","#C9A24B","#3FA9B5","#E3B6C4"];
    if (st.k === "outfit") return ["#E8A0B4","#F3D28B","#8FC1D4","#B5D6A7"];
    return [st.hex];
  }
  function shade(hex, amt){ // amt -1..1
    var n = parseInt(hex.slice(1),16), r=n>>16, g=n>>8&255, b=n&255;
    var t = amt<0?0:255, p = Math.abs(amt);
    r = Math.round((t-r)*p+r); g = Math.round((t-g)*p+g); b = Math.round((t-b)*p+b);
    return "#"+((1<<24)+(r<<16)+(g<<8)+b).toString(16).slice(1);
  }
  var gid = 0, defs = [], gpre = "g";   // gradient ids; the charm-picker icons use their own prefix so they never clash with the card
  function grad(c1, c2, c3){ var id = gpre+(gid++); defs.push('<radialGradient id="'+id+'" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="'+c1+'"/><stop offset=".55" stop-color="'+c2+'"/><stop offset="1" stop-color="'+c3+'"/></radialGradient>'); return "url(#"+id+")"; }
  function lgrad(c1, c2, c3){ var id = gpre+(gid++); defs.push('<linearGradient id="'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+c1+'"/><stop offset=".45" stop-color="'+c2+'"/><stop offset="1" stop-color="'+c3+'"/></linearGradient>'); return "url(#"+id+")"; }
  function metalBead(x, y, r, m){ return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+grad(m.hi,m.mid,m.lo)+'" stroke="'+m.line+'" stroke-width="1.5"/>'; }
  function tube(x, y, w, h, m, rot){
    return '<g transform="translate('+x+' '+y+') rotate('+(rot||0)+')"><rect x="'+(-w/2)+'" y="'+(-h/2)+'" width="'+w+'" height="'+h+'" rx="3" fill="'+lgrad(m.hi,m.mid,m.lo)+'" stroke="'+m.line+'" stroke-width="1.5"/>'+
      '<line x1="'+(-w/2+3)+'" y1="'+(-h/2+5)+'" x2="'+(w/2-3)+'" y2="'+(-h/2+5)+'" stroke="#fff" stroke-opacity=".45" stroke-width="2"/></g>';
  }
  function gem(x, y, r, col){ // faceted stone, like the card
    var pts = [], i, a;
    for (i=0;i<8;i++){ a = Math.PI/8 + i*Math.PI/4; pts.push((x+r*Math.cos(a)).toFixed(1)+","+(y+r*Math.sin(a)).toFixed(1)); }
    var s = '<polygon points="'+pts.join(" ")+'" fill="'+col+'" stroke="'+shade(col,-.45)+'" stroke-width="1.5"/>';
    for (i=0;i<8;i+=2){ a = Math.PI/8 + i*Math.PI/4;
      var b = a + Math.PI/4, p1 = (x+r*Math.cos(a))+","+(y+r*Math.sin(a)), p2 = (x+r*Math.cos(b))+","+(y+r*Math.sin(b));
      s += '<polygon points="'+x+','+y+' '+p1+' '+p2+'" fill="'+shade(col, i%4?-.2:.35)+'" opacity=".8"/>'; }
    return s + '<circle cx="'+(x-r*.35)+'" cy="'+(y-r*.35)+'" r="'+(r*.18)+'" fill="#fff" opacity=".55"/>';
  }
  function letterBead(x, y, ch, k, rot, textRot){
    var s = 13*k;
    return '<g transform="translate('+x+' '+y+') rotate('+(rot||0)+')"><rect x="'+(-s)+'" y="'+(-s)+'" width="'+(2*s)+'" height="'+(2*s)+'" rx="'+(4*k)+'" fill="#FFFDF8" stroke="#B9AC9C" stroke-width="1.5"/>' +
      '<text y="'+(6*k)+'" text-anchor="middle" font-family="Georgia,serif" font-size="'+(17*k)+'" font-weight="700" fill="#2A2238" transform="rotate('+(textRot||0)+')">'+esc(ch)+'</text></g>';
  }
  /* a charm: drawn small at (x, y), about 40 px across */
  function charmIcon(x, y, kind, m){
    var o = '<g transform="translate('+x+' '+y+')">';
    if (kind === "heart") o += '<path d="M0 16 C-24 0 -18 -20 -6 -18 C-2 -17 0 -13 0 -11 C0 -13 2 -17 6 -18 C18 -20 24 0 0 16Z" fill="'+grad("#F7A1B5","#D6336C","#8E1B44")+'" stroke="#7A1239" stroke-width="1.5"/>';
    else if (kind === "evil-eye") o += '<circle r="18" fill="#1D4E9E" stroke="'+m.line+'" stroke-width="2.5"/><circle r="12" fill="#FFFFFF"/><circle r="8" fill="#6FB7E8"/><circle r="4" fill="#0C1B3A"/>';
    else if (kind === "moon") o += '<path d="M6 -18 A18 18 0 1 0 6 18 A13 13 0 1 1 6 -18Z" fill="'+grad(m.hi,m.mid,m.lo)+'" stroke="'+m.line+'" stroke-width="1.5"/>';
    else if (kind === "star") { var p = []; for (var i=0;i<10;i++){ var a = -Math.PI/2 + i*Math.PI/5, r = i%2 ? 8 : 19; p.push((r*Math.cos(a)).toFixed(1)+","+(r*Math.sin(a)).toFixed(1)); } o += '<polygon points="'+p.join(" ")+'" fill="'+grad(m.hi,m.mid,m.lo)+'" stroke="'+m.line+'" stroke-width="1.5"/>'; }
    else if (kind === "flower") { for (var j=0;j<5;j++){ var b = j*Math.PI*2/5 - Math.PI/2; o += '<circle cx="'+(10*Math.cos(b)).toFixed(1)+'" cy="'+(10*Math.sin(b)).toFixed(1)+'" r="8" fill="#F6B8CB" stroke="#C9567E" stroke-width="1.2"/>'; } o += '<circle r="6" fill="#F3C34A" stroke="#B9861A"/>'; }
    else if (kind === "zodiac") o += '<circle r="19" fill="'+grad(m.hi,m.mid,m.lo)+'" stroke="'+m.line+'" stroke-width="2"/><text y="8" text-anchor="middle" font-family="Segoe UI Symbol,Noto Sans Symbols,DejaVu Sans,sans-serif" font-size="22" fill="#2A2238">'+ZGLYPH[+sel.zodiac||0]+'</text>';
    return o + '</g>';
  }
  function dangle(x, y, m){ // jump ring + charm hanging below a point
    if (!sel.extras.charm) return "";
    return '<line x1="'+x+'" y1="'+y+'" x2="'+x+'" y2="'+(y+24)+'" stroke="'+m.line+'" stroke-width="2"/><circle cx="'+x+'" cy="'+(y+26)+'" r="4" fill="none" stroke="'+m.line+'" stroke-width="2"/>' + charmIcon(x, y + 50, sel.charm, m);
  }

  /* a strand drawn as a run of tiny links (or a cord for matte black) */
  function chainPath(d, m){
    if (m === METAL.black) return '<path d="'+d+'" fill="none" stroke="#262626" stroke-width="4" stroke-linecap="round"/>';
    return '<path d="'+d+'" fill="none" stroke="'+m.chain+'" stroke-width="1.6"/><path d="'+d+'" fill="none" stroke="'+m.line+'" stroke-width="5" stroke-dasharray="0 7" stroke-linecap="round" opacity=".55"/>';
  }

  /* the beads for one strand. Morse: stone, then each letter's dots and dashes, a stone between letters, stone at the end.
     Letter beads (if chosen) sit in the middle of plain strands and in front of a Morse word. */
  function morseSeq(word){
    var seq = [{k:"stone"}];
    word.split("").forEach(function(c, i){
      if (c === " ") { seq.push({k:"stone"}); return; }
      if (i > 0 && word[i-1] !== " ") seq.push({k:"stone", small:true});
      (MORSE[c]||"").split("").forEach(function(s){ seq.push({k: s==="." ? "dot" : "dash", ch:c}); });
    });
    seq.push({k:"stone"});
    return seq;
  }
  function plainSeq(style){
    var n = style === "statement" ? 9 : 5, seq = [], i;
    for (i=0;i<n;i++){ if (i) seq.push({k:"spacer"}); seq.push({k:"stone", big: style==="statement"}); }
    return seq;
  }
  function withLetters(seq, letters, morse){
    if (!letters) return seq;
    var ls = letters.split("").map(function(c){ return {k:"letter", ch:c}; });
    if (morse) return ls.concat([{k:"spacer"}], seq);
    var mid = Math.floor(seq.length / 2);
    return seq.slice(0, mid).concat([{k:"spacer"}], ls, [{k:"spacer"}], seq.slice(mid + 1));
  }
  var W = {dot:26, dash:54, stone:36, stoneSmall:24, spacer:14, big:44, letter:30, gap:4};
  function bw(b){ return b.k==="dot"?W.dot:b.k==="dash"?W.dash:b.k==="spacer"?W.spacer:b.k==="letter"?W.letter:b.big?W.big:b.small?W.stoneSmall:W.stone; }
  function seqWidth(seq){ return seq.reduce(function(t, b){ return t + bw(b) + W.gap; }, -W.gap); }

  /* draw beads along a strand: y(x) of a quadratic from (L,yS) via (C, 2*yF-yS) to (R,yS); textRot keeps letters upright in a rotated group */
  function beadsOnStrand(seq, L, R, yS, yF, m, cols, maxW, textRot){
    var w = seqWidth(seq), k = Math.min(1, maxW / w), x = (L+R)/2 - w*k/2, out = "", ci = 0;
    var tAt = function(px){ return (px - L) / (R - L); };
    var yAt = function(px){ var t = tAt(px); return (1-t)*(1-t)*yS + 2*(1-t)*t*(2*yF-yS) + t*t*yS; };
    var ang = function(px){ var t = tAt(px), dy = 2*(1-t)*((2*yF-yS)-yS) + 2*t*(yS-(2*yF-yS)), dx = (R-L); return Math.atan2(dy, dx)*180/Math.PI; };
    seq.forEach(function(b){
      var bwk = bw(b)*k, cx = x + bwk/2, cy = yAt(cx);
      if (b.k==="dot") out += metalBead(cx, cy, 11*k, m);
      else if (b.k==="dash") out += tube(cx, cy, 50*k, 22*k, m, ang(cx));
      else if (b.k==="spacer") out += metalBead(cx, cy, 6*k, m);
      else if (b.k==="letter") out += letterBead(cx, cy, b.ch, k, ang(cx), textRot);
      else { var c = b.col || cols[ci++ % cols.length], r = (b.big?21:b.small?11:16)*k; out += gem(cx, cy, r, c); }
      x += bwk + W.gap*k;
    });
    return out;
  }
  var quadY = function(x, L, R, yS, yF){ var t = (x - L) / (R - L); return (1-t)*(1-t)*yS + 2*(1-t)*t*(2*yF-yS) + t*t*yS; };

  function braceletSVG(y0, seqs, m, cols, label, opts){
    opts = opts || {};
    var L = 90, R = 790, yS = y0 + 130, top = y0, out = "", n = seqs.length;
    var fronts = n === 3 ? [y0+190, y0+262, y0+334] : n === 2 ? [y0+210, y0+298] : [y0+250];
    out += chainPath("M"+(L)+" "+yS+" C"+(L+20)+" "+(top+40)+", 300 "+(top+2)+", 405 "+(top+2), m);
    out += chainPath("M"+(R)+" "+yS+" C"+(R-20)+" "+(top+40)+", 580 "+(top+2)+", 475 "+(top+2), m);
    if (m === METAL.black) out += '<rect x="418" y="'+(top-10)+'" width="44" height="22" rx="11" fill="#1c1c1c"/><text x="440" y="'+(top+6)+'" text-anchor="middle" font-family="Georgia,serif" font-size="11" fill="#bbb">knot</text>';
    else out += '<circle cx="405" cy="'+(top+2)+'" r="8" fill="none" stroke="'+m.line+'" stroke-width="3"/><circle cx="475" cy="'+(top+2)+'" r="8" fill="none" stroke="'+m.line+'" stroke-width="3"/>'+
      '<rect x="414" y="'+(top-13)+'" width="52" height="28" rx="14" fill="'+lgrad(m.hi,m.mid,m.lo)+'" stroke="'+m.line+'" stroke-width="2"/><circle cx="448" cy="'+(top+1)+'" r="7" fill="#fff" stroke="'+m.line+'" stroke-width="2"/><rect x="424" y="'+(top-24)+'" width="6" height="16" rx="2" fill="'+m.mid+'" stroke="'+m.line+'" transform="rotate(-25 427 '+(top-16)+')"/>';
    fronts.forEach(function(yF, i){
      out += chainPath("M"+L+" "+yS+" Q440 "+(2*yF-yS)+" "+R+" "+yS, m);
      if (opts.drops && i === n - 1) [210, 300, 580, 670].forEach(function(x){ var y = quadY(x, L, R, yS, yF); out += '<line x1="'+x+'" y1="'+y+'" x2="'+x+'" y2="'+(y+18)+'" stroke="'+m.chain+'" stroke-width="1.5"/>' + metalBead(x, y+22, 5, m); });
      out += beadsOnStrand(seqs[i], L, R, yS, yF, m, cols, 520);
    });
    if (opts.charm) out += dangle(440, fronts[n-1] + 16, m);
    out += '<circle cx="'+L+'" cy="'+yS+'" r="7" fill="#fff" stroke="'+m.line+'" stroke-width="2.5"/><circle cx="'+R+'" cy="'+yS+'" r="7" fill="#fff" stroke="'+m.line+'" stroke-width="2.5"/>';
    if (label) out += '<text x="440" y="'+(top-34)+'" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="17" fill="#8A6A3A">'+esc(label)+'</text>';
    return out;
  }

  function necklaceSVG(y0, m, cols, style, layers){
    var out = "", ci = 0, next = function(){ return cols[ci++ % cols.length]; };
    var arcs = style === "layered" ? (layers === 3 ? [y0+280, y0+350, y0+420] : [y0+300, y0+380]) : [y0+330];
    arcs.forEach(function(yB, j){
      var d = "M180 "+(y0+20)+" C200 "+(yB-40)+", 330 "+yB+", 440 "+yB+" C550 "+yB+", 680 "+(yB-40)+", 700 "+(y0+20);
      out += chainPath(d, m);
      var n = style==="statement" ? 15 : style==="layered" ? (j ? 7 : 5) : 3, i;
      for (i=0;i<n;i++){
        var t = (i - (n-1)/2) * (style==="statement" ? 22 : 30), x = 440 + t, yy = yB - Math.pow(Math.abs(t)/200,2)*60;
        if (style==="statement" && i%2===0) { var len = 70 - Math.abs(i-(n-1)/2)*7; out += '<line x1="'+x+'" y1="'+yy+'" x2="'+x+'" y2="'+(yy+len)+'" stroke="'+m.chain+'" stroke-width="1.5"/>' + gem(x, yy+len, 10, next()) + metalBead(x, yy+len*.45, 5, m); }
        out += (i%2 && style!=="minimal") ? metalBead(x, yy, 7, m) : gem(x, yy, style==="minimal" && i!==1 ? 8 : 13, next());
      }
    });
    if (style === "minimal") out += sel.extras.charm ? dangle(440, arcs[0] + 12, m) : '<line x1="440" y1="'+(arcs[0]+12)+'" x2="440" y2="'+(arcs[0]+30)+'" stroke="'+m.chain+'" stroke-width="2"/>' + gem(440, arcs[0]+52, 22, next());
    if (style === "lariat") out += chainPath("M440 "+(arcs[0]+14)+" L440 "+(arcs[0]+170), m) + metalBead(440, arcs[0]+14, 9, m) + metalBead(440, arcs[0]+120, 6, m) + gem(440, arcs[0]+190, 20, next());
    if (style === "layered" && sel.extras.charm) out += dangle(440, arcs[arcs.length-1] + 12, m);
    out += '<text x="440" y="'+(y0+8)+'" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="15" fill="#8A6A3A">clasp at the back</text>';
    return out;
  }

  function earringsSVG(y0, m, cols, style){
    var out = "";
    [300, 580].forEach(function(cx){
      var ci = 0, next = function(){ return cols[ci++ % cols.length]; };
      out += '<path d="M'+(cx-18)+' '+(y0+40)+' C'+(cx-18)+' '+(y0)+', '+(cx+22)+' '+(y0)+', '+(cx+16)+' '+(y0+40)+' L'+cx+' '+(y0+70)+'" fill="none" stroke="'+m.line+'" stroke-width="3"/>';
      out += metalBead(cx, y0+74, 7, m);
      if (style === "chandelier") {
        out += '<path d="M'+(cx-60)+' '+(y0+120)+' Q'+cx+' '+(y0+70)+' '+(cx+60)+' '+(y0+120)+'" fill="none" stroke="'+m.mid+'" stroke-width="5"/>';
        [-60,-30,0,30,60].forEach(function(dx, i){
          var len = 90 + (2-Math.abs(i-2))*35, x = cx+dx, ys = y0 + 120 - (60-Math.abs(dx))*.55;
          out += '<line x1="'+x+'" y1="'+ys+'" x2="'+x+'" y2="'+(ys+len)+'" stroke="'+m.chain+'" stroke-width="1.6"/>';
          for (var k=1;k<=3;k++) out += (k%2 ? gem(x, ys+len*k/3, 9, next()) : metalBead(x, ys+len*k/3, 5, m));
        });
      } else {
        out += '<line x1="'+cx+'" y1="'+(y0+80)+'" x2="'+cx+'" y2="'+(y0+190)+'" stroke="'+m.chain+'" stroke-width="2"/>' + metalBead(cx, y0+110, 8, m) + gem(cx, y0+150, 16, next()) + gem(cx, y0+205, 22, next());
      }
    });
    return out;
  }

  /* bag charm (clasp at the top) or phone charm (cord loop): a vertical strand, then the charm or a tassel at the bottom */
  function charmSVG(y0, seq, m, cols, kind){
    var out = "", top = y0, yc = top + 330, L = 440 - 210, R = 440 + 210;
    if (kind === "Bag charm") {
      out += '<rect x="414" y="'+(top-16)+'" width="52" height="30" rx="15" fill="'+lgrad(m.hi,m.mid,m.lo)+'" stroke="'+m.line+'" stroke-width="2"/><circle cx="448" cy="'+(top-1)+'" r="7" fill="#fff" stroke="'+m.line+'" stroke-width="2"/>' +
        '<circle cx="440" cy="'+(top+26)+'" r="9" fill="none" stroke="'+m.line+'" stroke-width="3"/>' + chainPath("M440 "+(top+35)+" L440 "+(top+118), m);
    } else {
      out += '<ellipse cx="440" cy="'+(top+40)+'" rx="34" ry="62" fill="none" stroke="'+(m === METAL.black ? "#262626" : shade(cols[0], -.2))+'" stroke-width="5"/>' + metalBead(440, top+108, 9, m);
    }
    out += '<g transform="rotate(90 440 '+yc+')">' + chainPath("M"+L+" "+yc+" L"+R+" "+yc, m) + beadsOnStrand(seq, L, R, yc, yc, m, cols, 400, -90) + '</g>';
    var yb = yc + 214;
    if (sel.extras.charm) out += dangle(440, yb, m);
    else { for (var i = -4; i <= 4; i++) out += '<line x1="440" y1="'+yb+'" x2="'+(440 + i*6)+'" y2="'+(yb+70)+'" stroke="'+shade(cols[0], -.1)+'" stroke-width="3" stroke-linecap="round"/>'; out += metalBead(440, yb+4, 10, m); }
    out += '<text x="440" y="'+(top-40)+'" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="17" fill="#8A6A3A">'+(kind === "Bag charm" ? "Clips on with a lobster clasp" : "Loops onto your phone case")+'</text>';
    return out;
  }

  function codeRow(word, x, y, m, maxW){
    var out = "", parts = [], px = 0;
    word.split("").forEach(function(c){
      if (c === " ") { px += 18; return; }
      var start = px;
      (MORSE[c]||"").split("").forEach(function(s){ parts.push([px, s]); px += (s==="." ? 20 : 40) + 4; });
      parts.push([start, "L:"+c, px - 4]); px += 14;
    });
    var w = px - 14, k = Math.min(1, maxW / w), x0 = x - w*k/2;
    parts.forEach(function(p){
      if (p[1].indexOf("L:") === 0) { out += '<text x="'+(x0 + (p[0]+p[2])/2*k)+'" y="'+(y+40)+'" text-anchor="middle" font-family="Georgia,serif" font-size="17" fill="#5B4A63">'+esc(p[1].slice(2))+'</text>'; return; }
      out += p[1]==="." ? metalBead(x0 + (p[0]+9)*k, y, 9*k, m) : tube(x0 + (p[0]+18)*k, y, 38*k, 18*k, m, 0);
    });
    return out;
  }

  var TYPE_WORD = {Bracelet:"bracelet", Necklace:"necklace", Earrings:"earrings", Anklet:"anklet", Set:"set", "Bag charm":"bag charm", "Phone charm":"phone charm"};
  function pieceLabel(){
    if (sel.who === "pair") return "Matching bracelets";
    if (sel.who === "family") return "Mother & daughter bracelets";
    if (sel.who === "friends") return "Set of " + sel.count + " matching bracelets";
    if (sel.type === "Set") return sel.style === "neck-ear" ? "Necklace + earrings set" : "Bracelet + earrings set";
    if ((sel.type === "Bracelet" || (sel.type === "Necklace" && sel.style === "layered")) && sel.strands > 1) return LAYER[sel.strands] + " " + TYPE_WORD[sel.type];
    if (sel.type === "Necklace" || sel.type === "Earrings") return (STYLES[sel.type].filter(function(s){return s[0]===sel.style})[0]||["",""])[1] + (sel.type === "Necklace" ? " necklace" : "");
    return sel.type;
  }

  function cardSVG(st){
    gid = 0; defs = [];
    var st2 = stone2(), m = METAL[sel.finish], cols = st2 && !isDuo() ? [st.hex, st2.hex] : stoneColors(st), body = "", panel = "", H;
    var word1 = clean(val("#morseWord")), word2 = clean(val("#morseWord2")), word3 = clean(val("#morseWord3"));
    var isMorse = MORSE_TYPES[sel.type] && sel.style === "morse";
    var multi = wordSlots(isMorse);
    var w1 = isMorse ? (word1 || "LOVE") : "", w2 = multi >= 2 ? (word2 || w1) : "", w3 = multi === 3 ? (word3 || w2 || w1) : "";
    var words = [w1, w2, w3].slice(0, multi);
    if (isDuo() && w2 === w1) words = words.slice(0, 1);
    var uniq = words.filter(function(w, i){ return words.indexOf(w) === i; });
    var letters = sel.extras.letter ? val("#ask-letter").toUpperCase().replace(/[^A-Z0-9&♥ ]/g,"").replace(/\s+/g,"").slice(0, 8) : "";
    var title;
    if (isMorse) title = (uniq.length > 1 ? uniq.slice(0, -1).join(", ") + " & " + uniq[uniq.length-1] : w1).toLowerCase().replace(/\b\w/g, function(c){return c.toUpperCase()});
    else if (st2) title = st.n + " & " + st2.n;
    else title = "Your " + st.n.toLowerCase() + " " + (isGroup() ? "bracelets" : TYPE_WORD[sel.type]);
    if (st.k === "outfit" && !isMorse) title = "Matched to your outfit";
    var sub = [pieceLabel(), st2 ? st.n + " & " + st2.n : st.n, m.name + (sel.finish === "black" ? "" : " finish")];
    var claspName = sel.finish === "black" ? "Sliding knot" : (CLASPS.filter(function(c){return c[0]===sel.clasp})[0] || CLASPS[0])[1];
    var mk = function(w, first){ var seq = isMorse ? morseSeq(w) : plainSeq(sel.style); return first ? withLetters(seq, letters, isMorse) : seq; };

    if (sel.type === "Bracelet") {
      if (isGroup()) {
        var ppl = people();
        var gap = sel.extras.charm ? 400 : 340;
        body = ppl.map(function(p, i){
          var own = st2 && i === 1 ? [st2.hex] : cols, seq = mk(i === 1 && w2 ? w2 : w1, true);
          if (swapped()) {   // the middle stone bead comes from the other bracelet
            var at = []; seq.forEach(function(b, j){ if (b.k === "stone") at.push(j); });
            var mid = at[Math.floor(at.length / 2)];
            seq = seq.slice(); seq[mid] = {k:"stone", big: seq[mid].big, small: seq[mid].small, col: i === 1 ? st.hex : st2.hex};
          }
          return braceletSVG(300 + i*gap, [seq], m, own, p[0] + " · " + p[1] + " cm", {charm: true});
        }).join("");
        H = 300 + gap * ppl.length;
      } else {
        var seqs = [];
        for (var s = 0; s < sel.strands; s++) seqs.push(mk(isMorse ? words[s] : "", s === 0));
        body = braceletSVG(310, seqs, m, cols, claspName + " · " + sel.wrist + " cm wrist", {charm: true});
        H = [0, 650, 690, 740][sel.strands] + (sel.extras.charm ? 60 : 0);
      }
    } else if (sel.type === "Anklet") {
      body = braceletSVG(310, [mk(w1, true)], m, cols, claspName + " · " + sel.ankle + " cm ankle", {drops: !isMorse, charm: true});
      H = 650 + (sel.extras.charm ? 60 : 0);
    } else if (sel.type === "Bag charm" || sel.type === "Phone charm") {
      body = charmSVG(320, mk(w1, true), m, cols, sel.type); H = 990;
    } else if (sel.type === "Set") {
      if (sel.style === "neck-ear") { body = necklaceSVG(290, m, cols, "minimal", 1) + '<g transform="translate(176 760) scale(.6)">' + earringsSVG(0, m, cols, "drop") + '</g>'; H = 930; }
      else { body = braceletSVG(310, [mk(w1, true)], m, cols, claspName + " · " + sel.wrist + " cm wrist", {charm: true}) + '<g transform="translate(132 '+(sel.extras.charm ? 700 : 640)+') scale(.7)">' + earringsSVG(0, m, cols, "drop") + '</g>'; H = sel.extras.charm ? 900 : 840; }
    } else if (sel.type === "Necklace") { body = necklaceSVG(290, m, cols, sel.style, sel.strands); H = sel.style === "lariat" ? 900 : sel.style === "layered" ? (sel.strands === 3 ? 790 : 740) + (sel.extras.charm ? 50 : 0) : 720 + (sel.extras.charm && sel.style === "minimal" ? 30 : 0); }
    else { body = earringsSVG(310, m, cols, sel.style); H = sel.style === "chandelier" ? 640 : 610; }

    // the panel under the drawing
    var py = H + 10, ph;
    if (isMorse) {
      var rows = words.length === 3 ? [["Top strand", w1], ["Middle strand", w2], ["Bottom strand", w3]] : words.length === 2 ? (isDuo() ? [[NAMES()[0], w1], [NAMES()[1], w2]] : [["Upper strand", w1], ["Lower strand", w2]]) : [[isGroup() ? "On every bracelet" : "Your word", w1]];
      var colX = {1:[440], 2:[246, 634], 3:[180, 440, 700]}[rows.length], colW = {1:640, 2:330, 3:220}[rows.length];
      ph = 250;
      panel += '<rect x="48" y="'+py+'" width="784" height="'+ph+'" rx="22" fill="#F1E9F0"/><text x="440" y="'+(py+48)+'" text-anchor="middle" font-family="Georgia,serif" font-size="30" fill="#2A2238">Your personal code</text>';
      rows.forEach(function(r, i){
        var cx = colX[i];
        panel += '<text x="'+cx+'" y="'+(py+92)+'" text-anchor="middle" font-family="Georgia,serif" font-size="20" fill="#2A2238">'+esc(r[0])+'</text>' + codeRow(r[1], cx, py+124, m, colW);
      });
      colX.slice(1).forEach(function(x, i){ var mid = (x + colX[i]) / 2; panel += '<line x1="'+mid+'" y1="'+(py+72)+'" x2="'+mid+'" y2="'+(py+170)+'" stroke="#CFC3CF"/>'; });
      panel += '<line x1="88" y1="'+(py+190)+'" x2="792" y2="'+(py+190)+'" stroke="#CFC3CF"/>' +
        metalBead(118, py+220, 10, m) + '<text x="140" y="'+(py+226)+'" font-family="Helvetica,Arial,sans-serif" font-size="17" fill="#2A2238">Bead = dot</text>' +
        tube(330, py+220, 44, 20, m, 0) + '<text x="360" y="'+(py+226)+'" font-family="Helvetica,Arial,sans-serif" font-size="17" fill="#2A2238">Tube = dash</text>' +
        gem(560, py+220, 13, cols[0]) + '<text x="582" y="'+(py+226)+'" font-family="Helvetica,Arial,sans-serif" font-size="17" fill="#2A2238">'+(st2 ? "Stones" : st.k === "glass" ? "Beads" : esc(st.n))+' = between letters</text>';
    } else {
      ph = 150;
      var mean = st2 ? (swapped() ? "Two pieces, each with one bead from the other" : "Traditionally: " + st.mean.toLowerCase() + "; " + st2.mean.toLowerCase()) : st.k === "outfit" ? "send us a photo and we match the colours" : "Traditionally: " + st.mean.toLowerCase();
      var bs = !st2 && sel.month && BIRTH[sel.month] ? MONTHS[+sel.month - 1] + " birthstone · " : "";
      panel += '<rect x="48" y="'+py+'" width="784" height="'+ph+'" rx="22" fill="#F1E9F0"/>' + (st2 ? gem(98, py+75, 20, st.hex) + gem(136, py+75, 20, st2.hex) : gem(120, py+75, 26, cols[0])) +
        '<text x="170" y="'+(py+66)+'" font-family="Georgia,serif" font-size="28" fill="#2A2238">'+esc(st2 ? stoneText(st) : st.n)+'</text>' +
        '<text x="170" y="'+(py+102)+'" font-family="Helvetica,Arial,sans-serif" font-size="18" fill="#5B4A63">'+esc(bs + mean)+'</text>';
    }
    var total = py + ph + 70;
    var head = '<rect width="880" height="'+total+'" fill="#FAF5EE"/>' +
      '<circle cx="424" cy="46" r="6" fill="#C9744F"/><circle cx="440" cy="46" r="6" fill="#E8A33D"/><circle cx="456" cy="46" r="6" fill="#C2185B"/>' +
      '<text x="440" y="88" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="19" font-weight="700" letter-spacing="6" fill="#1F1A2B">COLORBLOT</text>' +
      '<text x="440" y="176" text-anchor="middle" font-family="Georgia,serif" font-size="'+(title.length > 22 ? 40 : 58)+'" fill="#2A2238">'+esc(title)+'</text>' +
      '<text x="440" y="222" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="21" fill="#2A2238">'+esc(sub.join("  ·  "))+'</text>';
    var foot = '<text x="440" y="'+(total-30)+'" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="17" fill="#7B4B6A">Design preview  ·  colorblot.store</text>';
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 '+total+'" width="880" height="'+total+'" role="img" aria-label="Preview: '+esc(title + ", " + sub.join(", "))+'"><defs>'+defs.join("")+'</defs>'+head+body+panel+foot+'</svg>';
  }

  /* ---------- price ----------
     base = one-strand price from prices.json (or a derived type in custom-pricing.json); then the rules in custom-pricing.json:
     extra strands add a % of the base, a pair / mother-daughter adds a %, friends pay per bracelet less a discount,
     sets are their parts less a discount; finish and extras add flat amounts; rounded to round_to. */
  function estimate(st){   // with two stones, the piece costs what it would in the dearer of the two
    var b = stone2(), one = estimateIn(st), two = b ? estimateIn(b) : one;
    return one == null || two == null ? null : Math.max(one, two);
  }
  function estimateIn(st){
    var tier = TIERNAME[st.tier] || "Gemstone", p = function(t){ return (PRICES[t]||{})[tier]; };
    var morse = sel.style === "morse", base, total;
    if (sel.type === "Bracelet") base = p(morse ? "Morse bracelet" : sel.style === "statement" ? "Bracelet stack or pair" : "Single bracelet");
    else if (sel.type === "Necklace") base = p({minimal:"Dainty necklace", layered:"Dainty necklace", statement:"Statement / fringe necklace", lariat:"Lariat"}[sel.style]);
    else if (sel.type === "Earrings") base = p(sel.style === "chandelier" ? "Chandelier earrings" : "Drop earrings");
    else if (sel.type === "Set") {
      if (sel.style === "neck-ear") base = p("Necklace + earring set");
      else { var b1 = p("Single bracelet"), e1 = p("Drop earrings"); base = (b1 == null || e1 == null) ? null : (b1 + e1) * (100 - (RULES.set_discount_pct || 0)) / 100; }
    } else {
      var dt = (RULES.derived_types || {})[sel.type];
      var from = dt ? p(morse ? dt.morse_from : dt.from) : null;
      base = from == null ? null : from * dt.pct / 100;
    }
    if (base == null) return null;
    if (st.pct) base = base * st.pct / 100;  /* stone band from custom-pricing.json stone_bands */
    total = base;
    for (var i = 2; i <= sel.strands; i++) total += base * ((RULES.strand_add_pct || [])[i-2] || 0) / 100;
    if (sel.who === "pair") total += total * (RULES.pair_add_pct || 0) / 100;
    if (sel.who === "family") total += total * (RULES.family_add_pct || 0) / 100;
    if (sel.who === "friends") total = total * sel.count * (100 - (RULES.friends_discount_pct || 0)) / 100;
    total += (RULES.finish_add || {})[sel.finish] || 0;
    EXTRAS.forEach(function(e){ if (sel.extras[e[0]]) total += e[2] * (perPiece(e[0]) ? people().length : 1); });
    var r = RULES.round_to || 1;
    return Math.round(total / r) * r;
  }
  function perPiece(k){ return isGroup() && k !== "rush" && k !== "box" && k !== "telegram"; }
  function shipping(est){
    if (sel.deliv === "pickup") return 0;
    if (est != null && est > SHIP.free_above) return 0;
    return SHIP.fee;
  }

  /* ---------- render ---------- */
  var lastSVG = "";
  function render(){
    if (isGroup()) sel.type = "Bracelet";
    if (!TYPES[sel.who].some(function(t){return t[0]===sel.type})) sel.type = TYPES[sel.who][0][0];
    var styles = STYLES[sel.type].filter(function(s){ return sel.who !== "him" || !HIM_STYLES[sel.type] || HIM_STYLES[sel.type].indexOf(s[0]) > -1; });
    if (isGroup()) styles = styles.filter(function(s){ return s[0] !== "statement"; });
    if (!styles.some(function(s){return s[0]===sel.style})) sel.style = styles[0][0];
    var canLayer = !isGroup() && ((sel.type === "Bracelet" && sel.style !== "statement") || (sel.type === "Necklace" && sel.style === "layered"));
    var maxS = (RULES.max_strands || {})[sel.type] || 1, minS = sel.type === "Necklace" ? 2 : 1;
    if (!canLayer) sel.strands = 1; else sel.strands = Math.min(maxS, Math.max(minS, sel.strands));
    var st = stoneOf(sel.stone);

    pills("#o-who", WHO, function(k){return sel.who===k}, function(k){
      if (k === sel.who) return;
      sel.who = k;
      if (k === "him") { sel.finish = "black"; sel.wrist = "19"; if (sel.stone === "amethyst" || sel.stone === "rose-quartz") sel.stone = "tigers-eye"; }
      if (k === "her") { sel.wrist = "16"; if (sel.finish === "black") sel.finish = "gold"; }
      if (k === "pair") { sel.wrist = "16"; sel.wrist2 = "19"; }
      if (k === "family") { sel.wrist = "16"; sel.wrist2 = "13"; }
      if (k === "friends") { sel.wrist = "16"; }
    });
    $("#countField").hidden = sel.who !== "friends";
    pills("#o-count", [["2","Two"],["3","Three"],["4","Four"]], function(k){return String(sel.count)===k}, function(k){ sel.count = +k; });
    pills("#o-type", TYPES[sel.who], function(k){return sel.type===k}, function(k){ sel.type = k; });
    pills("#o-style", styles, function(k){return sel.style===k}, function(k){ sel.style = k; });
    $("#strandField").hidden = !canLayer;
    var sOpts = []; for (var n = minS; n <= maxS; n++) sOpts.push([String(n), NTH[n], n > 1 ? "+" + ((RULES.strand_add_pct || []).slice(0, n-1).reduce(function(a, b){ return a + b; }, 0)) + "%" : ""]);
    pills("#o-strands", sOpts, function(k){return String(sel.strands)===k}, function(k){ sel.strands = +k; });
    var isMorse = MORSE_TYPES[sel.type] && sel.style === "morse";
    var multi = wordSlots(isMorse);
    $("#morseField").hidden = !isMorse;
    $("#morseWord2Wrap").hidden = multi < 2;
    $("#morseWord3Wrap").hidden = multi < 3;
    $("#morseWord").placeholder = sel.who === "pair" ? "Her bracelet, e.g. YOU" : sel.who === "family" ? "Mum's bracelet, e.g. MAA" : "e.g. LOVE";
    $("#morseWord2").placeholder = sel.who === "pair" ? "His bracelet, e.g. ME (leave empty for the same word)" : sel.who === "family" ? "Daughter's bracelet (leave empty for the same word)" : "Second strand, e.g. MAA (optional)";
    $("#morseWord2").setAttribute("aria-label", isDuo() ? "Word for the second bracelet" : "Word for the second strand");

    pills("#o-stone", STONES.map(function(s){return [s.k, s.n]}), function(k){return sel.stone===k}, function(k){ sel.stone = k; if (BIRTH[sel.month] && BIRTH[sel.month][1] !== k) sel.month = ""; }, function(k){ return swatch(stoneOf(k).hex); });
    $("#stoneNote").innerHTML = st.k === "outfit" ? "Send us a photo of the outfit on WhatsApp and Drishty picks beads to match." : "Traditionally: <b>" + esc(st.mean) + "</b>";
    var mSel = $("#cMonth");
    if (mSel && !mSel.options.length) {
      mSel.innerHTML = '<option value="">Pick by birth month…</option>' + MONTHS.map(function(mo, i){ var b = BIRTH[String(i+1)]; return '<option value="'+(i+1)+'">'+mo+(b ? " — " + esc(b[0]) : "")+'</option>'; }).join("");
      mSel.onchange = function(){ sel.month = mSel.value; var b = BIRTH[sel.month]; if (b && b[1] && stoneOf(b[1])) sel.stone = b[1]; render(); };
    }
    if (mSel) mSel.value = sel.month;
    var bInfo = BIRTH[sel.month];
    $("#monthNote").textContent = !bInfo ? "" : bInfo[1] ? MONTHS[+sel.month-1] + "'s birthstone: " + bInfo[0] + "." : MONTHS[+sel.month-1] + "'s birthstone is " + bInfo[0] + ". We don't keep it in stock yet, so Drishty will suggest the closest match on WhatsApp.";
    // second stone, and one bead swapped between a pair
    var s2 = $("#cStone2"), canTwo = sel.who !== "friends" && REAL(st);
    $("#stone2Field").hidden = !canTwo;
    $("#stone2Lab").textContent = sel.who === "pair" ? "His stone, if you'd like a different one" : sel.who === "family" ? "Daughter's stone, if you'd like a different one" : "Mix in a second stone (both your birthstones, say)";
    if (s2 && s2.getAttribute("data-not") !== st.k) {
      s2.innerHTML = '<option value="">' + "Just the one stone" + '</option>' + STONES.filter(function(x){ return REAL(x) && x.k !== st.k; }).map(function(x){
        var ms = Object.keys(BIRTH).filter(function(k){ return BIRTH[k][1] === x.k; }).map(function(k){ return MONTHS[+k-1]; });
        return '<option value="'+esc(x.k)+'">'+esc(x.n + (ms.length ? " (" + ms.join(", ") + ")" : ""))+'</option>'; }).join("");
      s2.setAttribute("data-not", st.k);
      s2.onchange = function(){ sel.stone2 = s2.value; render(); };
    }
    if (s2) s2.value = stone2() ? sel.stone2 : "";
    $("#swapField").hidden = !(isDuo() && stone2());
    pills("#o-swap", [["1", "Swap one bead", "one of yours in theirs"]], function(){ return swapped(); }, function(){ sel.swap = sel.swap ? "" : "1"; });

    pills("#o-finish", FINISH, function(k){return sel.finish===k}, function(k){ sel.finish = k; });

    // size
    var sizeHTML = "", key = sel.type + sel.who + sel.style;
    var opt = function(v, cur, lab){ return '<option value="'+v+'"'+(v===cur?" selected":"")+'>'+lab+'</option>'; };
    var range = function(a, b){ var r = []; for (var c = a; c <= b; c++) r.push(String(c)); return r; };
    var one = function(id, cur, lab, list){ return '<label class="sz">'+lab+'<select id="'+id+'">'+list.map(function(w){return opt(w, cur, w+" cm")}).join("")+'</select></label>'; };
    var wristHint = '<p class="hint-line">Not sure? Wrap a strip of paper round the wrist, mark it and measure. Kids are usually 11–14 cm, most women 15–17 cm, most men 18–20 cm. We add a little for comfort.</p>';
    var showSize = true;
    if (sel.type === "Bracelet" || (sel.type === "Set" && sel.style === "brace-ear")) {
      if (sel.who === "pair") sizeHTML = one("wristA", sel.wrist, "Her wrist", range(11, 21)) + one("wristB", sel.wrist2, "His wrist", range(11, 21));
      else if (sel.who === "family") sizeHTML = one("wristA", sel.wrist, "Mum's wrist", range(11, 21)) + one("wristB", sel.wrist2, "Daughter's wrist", range(11, 21));
      else if (sel.who === "friends") sizeHTML = one("wristA", sel.wrist, "Wrist size", range(11, 21)) + '<p class="hint-line">Different sizes for each of you? Write them in the note at the end.</p>';
      else sizeHTML = one("wristA", sel.wrist, "Wrist size", range(11, 21));
      sizeHTML += wristHint;
    } else if (sel.type === "Anklet") {
      sizeHTML = one("ankleA", sel.ankle, "Ankle size", range(19, 28)) + '<p class="hint-line">Measure just above the ankle bone. Most adults are 22–25 cm.</p>';
    } else if (sel.type === "Necklace" || sel.type === "Set") {
      sizeHTML = '<div class="opts" id="o-len"></div>';
    } else showSize = false;
    $("#sizeField").hidden = !showSize;
    if ($("#sizeBox").getAttribute("data-k") !== key) { $("#sizeBox").innerHTML = sizeHTML; $("#sizeBox").setAttribute("data-k", key); }
    if ($("#o-len")) pills("#o-len", LENGTHS, function(k){return sel.len===k}, function(k){ sel.len = k; });
    var wa = $("#wristA"), wb = $("#wristB"), an = $("#ankleA");
    if (wa) wa.onchange = function(){ sel.wrist = wa.value; render(); };
    if (wb) wb.onchange = function(){ sel.wrist2 = wb.value; render(); };
    if (an) an.onchange = function(){ sel.ankle = an.value; render(); };

    var noClasp = sel.type === "Earrings" || sel.type === "Bag charm" || sel.type === "Phone charm";
    $("#claspField").hidden = noClasp || sel.finish === "black";
    pills("#o-clasp", CLASPS, function(k){return sel.clasp===k}, function(k){ sel.clasp = k; });
    if (sel.type === "Earrings") delete sel.extras.charm;
    var extras = EXTRAS.filter(function(e){ return !(e[0] === "charm" && sel.type === "Earrings"); });
    pills("#o-extra", extras.map(function(e){return [e[0], e[1], "+" + rupee(e[2]) + (perPiece(e[0]) ? " each" : "")]}), function(k){return !!sel.extras[k]}, function(k){ if (sel.extras[k]) delete sel.extras[k]; else { sel.extras[k] = true; if (k === "box") delete sel.extras.telegram; if (k === "telegram") delete sel.extras.box; } });
    // extras that need a detail (which letters) get a small box
    var askBox = $("#extraAsk");
    EXTRAS.forEach(function(e){
      if (!e[3]) return;
      var id = "ask-" + e[0], el = $("#" + id);
      if (sel.extras[e[0]] && !el) { var l = document.createElement("label"); l.className = "sz"; l.innerHTML = '<span>' + esc(e[3]) + '</span><input type="text" id="' + id + '" maxlength="' + (e[0] === "letter" ? 12 : 120) + '" autocomplete="off">'; askBox.appendChild(l); el = l.querySelector("input"); el.addEventListener("input", render); if (shared && shared.letters && e[0] === "letter") el.value = shared.letters; }
      if (!sel.extras[e[0]] && el) el.parentNode.remove();
    });
    // charm picker, drawn on the piece
    $("#charmField").hidden = !sel.extras.charm;
    var mm = METAL[sel.finish];
    pills("#o-charm", CHARMS, function(k){return sel.charm===k}, function(k){ sel.charm = k; }, function(k){ gpre = "ci" + k.replace(/\W/g,"") + "_"; gid = 0; defs = []; var ic = charmIcon(22, 22, k, mm); gpre = "g"; return '<svg class="ci" viewBox="0 0 44 44" aria-hidden="true"><defs>'+defs.join("")+'</defs>'+ic+'</svg>'; });
    var zs = $("#cZodiac");
    if (zs && !zs.options.length) { zs.innerHTML = ZODIAC.map(function(z, i){ return '<option value="'+i+'">'+ZGLYPH[i]+" "+z+'</option>'; }).join(""); zs.onchange = function(){ sel.zodiac = zs.value; render(); }; }
    if (zs) zs.value = sel.zodiac;
    $("#zodiacWrap").hidden = sel.charm !== "zodiac";

    pills("#o-deliv", [["ship", "Ship to me"], ["pickup", SHIP.pickup, "free"]], function(k){return sel.deliv===k}, function(k){ sel.deliv = k; });
    $("#addrWrap").hidden = sel.deliv !== "ship";
    pills("#o-occ", OCC.map(function(o){return [o, o]}), function(k){return sel.occ===k}, function(k){ sel.occ = sel.occ === k ? "" : k; });

    // morse readout under the inputs
    var w1 = clean(val("#morseWord")), w2 = clean(val("#morseWord2")), w3 = clean(val("#morseWord3"));
    $("#morseOut").textContent = isMorse && w1 ? toMorse(w1) : "";
    $("#morseOut2").textContent = multi >= 2 && w2 ? toMorse(w2) : "";
    $("#morseOut3").textContent = multi === 3 && w3 ? toMorse(w3) : "";

    // preview
    lastSVG = cardSVG(st);
    $("#preview").innerHTML = lastSVG;

    // summary + message
    var est = estimate(st);
    var whoLabel = {her:"Her", him:"Him", pair:"A pair (his & hers)", family:"Mother & daughter", friends:"Sisters / friends (" + sel.count + " bracelets)"}[sel.who];
    var styleLabel = (styles.filter(function(s){return s[0]===sel.style})[0]||["",""])[1];
    var lenTxt = LENGTHS.filter(function(l){return l[0]===sel.len})[0].slice(1).join(", ");
    var size = "";
    if (sel.type === "Bracelet" || (sel.type === "Set" && sel.style === "brace-ear")) size = sel.who === "pair" ? "Her wrist " + sel.wrist + " cm, his " + sel.wrist2 + " cm" : sel.who === "family" ? "Mum's wrist " + sel.wrist + " cm, daughter's " + sel.wrist2 + " cm" : sel.wrist + " cm wrist";
    else if (sel.type === "Anklet") size = sel.ankle + " cm ankle";
    else if (sel.type === "Necklace" || sel.type === "Set") size = lenTxt;
    var claspLabel = sel.finish === "black" ? "Sliding knot" : CLASPS.filter(function(c){return c[0]===sel.clasp})[0][1];
    var charmTxt = sel.extras.charm ? (sel.charm === "zodiac" ? "zodiac, " + ZODIAC[+sel.zodiac] : (CHARMS.filter(function(c){return c[0]===sel.charm})[0] || ["", ""])[1].toLowerCase()) : "";
    var exNames = EXTRAS.filter(function(e){return sel.extras[e[0]]}).map(function(e){ var a = e[0] === "charm" ? charmTxt : val("#ask-" + e[0]); return e[1] + (a ? " (" + a + ")" : ""); });
    var ws = [w1, w2 || w1, w3 || w2 || w1].slice(0, isMorse ? multi : 0);
    var birthTxt = bInfo ? MONTHS[+sel.month-1] + " (" + bInfo[0] + (bInfo[1] ? "" : ", please suggest the closest match") + ")" : "";
    var rows = [["For", whoLabel], ["Piece", pieceLabel()], ["Style", styleLabel]];
    if (isMorse) rows.push(["Word" + (ws.length > 1 ? "s" : ""), ws.map(function(w){ return w || "—"; }).join(" / ")]);
    rows.push([stone2() ? "Stones" : "Stone", stoneText(st) + (swapped() ? ", one bead swapped" : "")]);
    if (stone2()) birthTxt = "";
    if (birthTxt) rows.push(["Birthstone", birthTxt]);
    rows.push(["Finish", METAL[sel.finish].name]);
    if (size) rows.push(["Size", size]);
    if (!noClasp) rows.push(["Clasp", claspLabel]);
    if (exNames.length) rows.push(["Extras", exNames.join(", ")]);
    if (sel.occ) rows.push(["Occasion", sel.occ]);
    $("#sumRows").innerHTML = rows.map(function(r){return '<div class="srow"><span class="k">'+esc(r[0])+'</span><span class="v">'+esc(r[1])+'</span></div>'}).join("");
    var pin = val("#cPin").replace(/\D/g, ""), ship = shipping(est), pinOk = /^[1-9]\d{5}$/.test(pin);
    $("#estAmt").textContent = est === null ? "Quoted on WhatsApp" : rupee(est);
    $("#shipAmt").textContent = sel.deliv === "pickup" ? "Free (pickup)" : ship === 0 ? "Free" : rupee(ship);
    $("#totAmt").textContent = est === null ? "—" : rupee(est + ship);
    $("#shipNote").textContent = sel.deliv === "pickup" ? "We'll share the pickup address in Bellandur on WhatsApp." :
      (ship ? "Free shipping on orders above " + rupee(SHIP.free_above) + ". " : "") + (pin && !pinOk ? "Please check the pincode (6 digits)." : SHIP.time || "");

    var name = val("#cName"), giftFor = val("#cFor"), by = val("#cBy"), note = val("#ideaText");
    var msg = "Hi Colorblot! I've designed a piece on your website:\n• For: " + whoLabel + "\n• Piece: " + pieceLabel() + "\n• Style: " + styleLabel;
    if (isMorse) ws.forEach(function(w, i){
      msg += "\n• " + (ws.length > 1 ? (isDuo() ? (sel.who === "pair" ? ["Her", "His"] : NAMES())[i] + " word" : ["First", "Second", "Third"][i] + " strand") : "Word") + ": " + (w || "(to tell you)") + (w ? " = " + toMorse(w) : "");
    });
    if (stone2()) msg += "\n• Stones: " + stoneText(st) + (swapped() ? "\n• Swap one bead: one bead from each bracelet goes into the other" : "");
    else msg += "\n• Stone: " + st.n + (st.k === "outfit" ? " (I'll send a photo of my outfit)" : " (" + st.mean.toLowerCase() + ")");
    if (birthTxt) msg += "\n• Birth month: " + birthTxt;
    msg += "\n• Finish: " + METAL[sel.finish].name;
    if (size) msg += "\n• Size: " + size;
    if (!noClasp) msg += "\n• Clasp: " + claspLabel;
    if (exNames.length) msg += "\n• Extras: " + exNames.join(", ");
    if (note) msg += "\n• Note: " + note;
    msg += "\n• Estimate: " + (est === null ? "please quote" : rupee(est));
    var addr = val("#cAddr").replace(/\s*\n\s*/g, ", "), city = val("#cCity"), recip = val("#cRecip");
    msg += "\n• Delivery: " + (sel.deliv === "pickup" ? SHIP.pickup + " (free)" : "ship to " + (pin || "(pincode to tell you)") + ", " + (ship ? rupee(ship) : "free"));
    if (sel.deliv !== "pickup" && (addr || city)) msg += "\n• Address: " + [addr, city, pin].filter(Boolean).join(", ");
    if (sel.deliv !== "pickup" && recip) msg += "\n• Deliver to: " + recip;
    if (est !== null) msg += "\n• Total: " + rupee(est + ship);
    msg += "\n\nAbout me:\n• Name: " + (name || "—");
    if (giftFor) msg += "\n• It's a gift for: " + giftFor;
    if (sel.occ) msg += "\n• Occasion: " + sel.occ;
    if (by) msg += "\n• Needed by: " + new Date(by + "T12:00:00").toLocaleDateString("en-IN", {day:"numeric", month:"short", year:"numeric"});
    var link = location.origin + location.pathname + "?d=" + encodeDesign(w1, multi >= 2 ? w2 : "", multi === 3 ? w3 : "");
    msg += "\n\nSee my design: " + link;
    var phone = val("#cPhone").replace(/\D/g, "").replace(/^(91|0)(?=\d{10}$)/, "");
    lastOrder = {msg: msg, name: name, phone: phone, waNum: waNumber(val("#cPhone")), addr: sel.deliv === "pickup" ? "Pickup" : [addr, city, pin].filter(Boolean).join(", ") + (recip ? " (deliver to " + recip + ")" : ""), gift: sel.extras.box ? "Yes" + (val("#ask-box") ? ": " + val("#ask-box") : "") : sel.extras.telegram ? "Telegram" + (val("#ask-telegram") ? ": " + val("#ask-telegram") : "") : "No", total: est === null ? null : est + ship};
    payState(est === null ? null : est + ship, msg, {name: name, phoneOk: /^[6-9]\d{9}$/.test(phone), pinOk: sel.deliv === "pickup" || pinOk, addrOk: sel.deliv === "pickup" || (addr.length >= 10 && city.length >= 2), word: !isMorse || ws.every(function(w){ return !!w; })});
    if (shared && $("#sharedCard")) $("#sharedCard").innerHTML = lastSVG;
    askState();
  }

  /* headless use (the gift finder): draw a card, price it and build its designer link without the form */
  if (window.CB_HEADLESS) {
    var BASE = JSON.parse(JSON.stringify(sel));
    window.CBDesign = {
      make: function(cfg, n){
        var keep = sel;
        sel = JSON.parse(JSON.stringify(BASE));
        Object.keys(cfg).forEach(function(k){ if (k !== "vals") sel[k] = cfg[k]; });
        sel.extras = cfg.extras || {};
        VALS = cfg.vals || {};
        gpre = "f" + (n || 0) + "_";
        var st = stoneOf(sel.stone) || STONES[0];
        var isMorse = MORSE_TYPES[sel.type] && sel.style === "morse";
        var multi = wordSlots(isMorse);
        var w1 = clean(val("#morseWord")), w2 = clean(val("#morseWord2")), w3 = clean(val("#morseWord3"));
        var out = {svg: cardSVG(st), price: estimate(st), label: pieceLabel(), stone: st, stones: stoneText(st) + (swapped() ? ", one bead swapped" : ""), finish: METAL[sel.finish].name,
                   word: isMorse ? (w1 || "LOVE") + (multi === 2 && w2 && w2 !== w1 ? " / " + w2 : "") : "",
                   morse: isMorse ? toMorse(w1 || "LOVE") + (multi === 2 && w2 && w2 !== w1 ? "   and   " + toMorse(w2) : "") : "",
                   link: "?d=" + encodeDesign(w1, multi >= 2 ? w2 : "", multi === 3 ? w3 : "")};
        gpre = "g"; VALS = null; sel = keep;
        return out;
      },
      stones: STONES, birth: BIRTH, months: MONTHS, ship: SHIP
    };
    return;
  }

  /* ---------- pay by UPI, then send the order on WhatsApp ----------
     A plain UPI link (upi://pay?pa=…&am=…&tn=…) to the UPI ID in site.json, no gateway. Phones get a button that opens
     their UPI app; computers get a QR code of the same link. The order ref goes in the payment note and the WhatsApp
     message so the two can be matched. Some apps refuse a pre-filled amount to a personal UPI ID, so the UPI ID and
     amount can also be copied and paid by hand. */
  var PAY = window.CB_PAY || {};
  var REF = (function(){
    var n = new Date(), p = function(x){ return (x < 10 ? "0" : "") + x; }, A = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789", r = "";
    for (var i = 0; i < 3; i++) r += A.charAt(Math.floor(Math.random() * A.length));
    return "CB" + p(n.getDate()) + p(n.getMonth() + 1) + r;
  })();
  var PHONE = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && /Macintosh/.test(navigator.userAgent));
  var pay = {total: null, open: false, qrFor: "", showQr: !PHONE};
  function upiLink(total){
    return "upi://pay?pa=" + encodeURIComponent(PAY.upi).replace("%40", "@") + "&pn=" + encodeURIComponent(PAY.name || "Colorblot") +
      "&am=" + total.toFixed(2) + "&cu=INR&tn=" + encodeURIComponent("Colorblot " + REF);
  }
  function needs(c){
    if (!c.word) return ["Add the word for your piece first.", "#morseWord"];
    if (!c.name) return ["Add your name under “About you” first.", "#cName"];
    if (!c.phoneOk) return ["Add your 10-digit WhatsApp number so we can reach you about your order.", "#cPhone"];
    if (!c.addrOk) return [val("#cAddr").length < 10 ? "Add the delivery address (house / flat, street, area) so we can ship it." : "Add the city for delivery.", val("#cAddr").length < 10 ? "#cAddr" : "#cCity"];
    if (!c.pinOk) return ["Add your 6-digit pincode so we can ship it.", "#cPin"];
    return null;
  }
  var lastCheck = null;
  function payState(total, msg, check){
    if (!$("#payWrap")) return;
    lastCheck = check;
    var can = !!PAY.upi && total !== null;
    $("#payWrap").hidden = !can;
    $("#saveNote").textContent = can ? "Attach the picture in the chat if you like. The total includes shipping; you only pay once you're happy with the design." :
      "Attach the picture in the chat if you like. Estimates only; we confirm the final price on WhatsApp.";
    $("#totLab").textContent = can ? "Total to pay" : "Estimated total";
    if (!can) { pay.open = false; return; }
    pay.total = total;
    $("#payBtn").textContent = "Confirm & pay " + rupee(total) + " by UPI";
    var need = needs(check);
    if (!need) $("#payNeed").hidden = true;
    if (pay.open && need) pay.open = false;
    $("#payBox").hidden = !pay.open;
    $("#payBtn").hidden = pay.open;
    $("#payAmt").textContent = rupee(total); $("#payRef").textContent = REF;
    Array.prototype.forEach.call(document.querySelectorAll(".payAmt2"), function(e){ e.textContent = rupee(total); });
    Array.prototype.forEach.call(document.querySelectorAll(".payRef2"), function(e){ e.textContent = REF; });
    var link = upiLink(total);
    $("#upiApp").href = link;
    $("#upiApp").textContent = "Pay " + rupee(total) + " in my UPI app";
    $("#upiApp").hidden = !PHONE;
    $("#qrToggle").hidden = !PHONE || pay.showQr;
    $("#upiQrWrap").hidden = !pay.showQr;
    if (pay.open && pay.showQr) drawQr(link);
    $("#paidWa").setAttribute("data-wa", msg.replace("Hi Colorblot! I've designed a piece on your website:",
      "Hi Colorblot! I've designed a piece on your website and paid " + rupee(total) + " by UPI.\n• Order ref: " + REF +
      "\n• Paid to: " + PAY.upi + "\n(I'm attaching the payment screenshot.)\n\nMy design:"));
  }
  function drawQr(link){
    if (pay.qrFor === link) return;
    if (!window.qrcode) {
      if (!pay.loading) { pay.loading = true; var sc = document.createElement("script"); sc.src = PAY.qr; sc.onload = function(){ pay.loading = false; drawQr(upiLink(pay.total)); }; document.head.appendChild(sc); }
      return;
    }
    var q = window.qrcode(0, "M"); q.addData(link); q.make();
    $("#upiQr").innerHTML = q.createSvgTag({cellSize: 4, margin: 2, scalable: true});
    pay.qrFor = link;
  }
  /* ask a question (or, when we can't price the piece, ask for a quote): nothing is sent until there is a number we can
     reply to and, for a question, the question itself. The link only gets its data-wa once both are there. */
  var ask = {open: false, tried: false};
  /* digits with country code, or "" if it can't be a WhatsApp number: 10-digit Indian mobiles, or +country code for others */
  function waNumber(raw){
    var d = raw.replace(/\D/g, "");
    if (/^\s*(\+|00)/.test(raw)) {
      d = d.replace(/^00/, "");
      return /^91/.test(d) ? (/^91[6-9]\d{9}$/.test(d) ? d : "") : (/^[1-9]\d{7,14}$/.test(d) ? d : "");
    }
    d = d.replace(/^(91|0)(?=\d{10}$)/, "");
    return /^[6-9]\d{9}$/.test(d) ? "91" + d : "";
  }
  function askNeeds(){
    var quote = lastOrder.total === null;
    if (!quote && val("#askText").replace(/[\s.,?!…–—-]/g, "").length < 3) return ["Type your question first, so we can answer it.", "#askText"];
    if (!lastOrder.waNum) return ["Add your 10-digit WhatsApp number so we can reply. Outside India? Start with + and the country code.", "#askPhone"];
    return null;
  }
  function askState(){
    if (!$("#askBox") || !lastOrder) return;
    var quote = lastOrder.total === null, q = val("#askText"), need = askNeeds(), wa = $("#designWa");
    /* the same name and number as "About you": typed once, shown in both places */
    [["#askName", "#cName"], ["#askPhone", "#cPhone"]].forEach(function(p){ var e = $(p[0]); if (e !== document.activeElement) e.value = $(p[1]).value; });
    $("#askBox").hidden = !ask.open;
    $("#askBtn").hidden = ask.open;
    $("#askBtn").setAttribute("aria-expanded", String(ask.open));
    $("#askBtn").className = quote ? "btn btn-primary" : "btn btn-ghost";
    $("#askBtn").textContent = quote ? "Get a price for my design" : "Not sure? Ask us a question";
    $("#askLab").textContent = quote ? "Anything we should know? (optional)" : "Your question";
    wa.lastChild.textContent = quote ? "Send my design on WhatsApp" : "Send my question on WhatsApp";
    lastOrder.question = q;
    if (need) wa.removeAttribute("data-wa");
    else wa.setAttribute("data-wa", !q ? lastOrder.msg : lastOrder.msg.replace("Hi Colorblot! I've designed a piece on your website:", function(){
      return "Hi Colorblot! I have a question about a design I made on your website.\n\nMy question: " + q + "\n\nMy design:"; }));
    $("#askNeed").hidden = !(ask.tried && need);
    if (need) $("#askNeed").textContent = need[0];
  }
  /* tell us about every order or question, by email (Web3Forms, key in site.json), even if the WhatsApp message never gets sent */
  var lastOrder = null, alerted = {};
  function alertUs(kind, sent){
    var o = lastOrder; if (!PAY.alert_key || !o) return;
    var asked = kind === "question" ? o.question : "";
    var key = [kind, REF, o.total, asked].join("|"); if (alerted[key]) return; alerted[key] = 1;
    var head = {paid: "PAID ORDER (check UPI for " + REF + ")", started: "Started paying", question: o.total === null ? "Wants a price" : "Question about a design"}[kind];
    var f = new FormData();
    f.append("access_key", PAY.alert_key);
    f.append("subject", "Colorblot · " + head + " · " + (o.total !== null ? rupee(o.total) + " · " : "") + (o.name || (o.waNum ? "+" + o.waNum : "no name")));
    f.append("from_name", "colorblot.store");
    if (asked) f.append("Question", asked);
    f.append("Order ref", REF);
    f.append("Name", o.name || "—");
    f.append("WhatsApp", o.waNum ? "+" + o.waNum + "  https://wa.me/" + o.waNum : "—");
    f.append("Ship to", o.addr || "—");
    f.append("Gift wrap", o.gift);
    f.append("Total", o.total !== null ? rupee(o.total) : "to quote");
    f.append("Design", o.msg);
    f.append("Came from", window.cbSource ? window.cbSource() : "unknown");
    try { fetch("https://api.web3forms.com/submit", {method: "POST", body: f, keepalive: true}).then(function(r){ if (!r.ok) throw 0; if (sent) sent(); }).catch(function(){ delete alerted[key]; }); } catch (e) {}
  }
  if ($("#askBox")) {
    $("#askBtn").addEventListener("click", function(){ ask.open = true; render(); $("#askText").focus(); });
    $("#askText").addEventListener("input", render);
    [["#askName", "#cName"], ["#askPhone", "#cPhone"]].forEach(function(p){ $(p[0]).addEventListener("input", function(){ $(p[1]).value = $(p[0]).value; render(); }); });
    $("#designWa").addEventListener("click", function(e){
      ask.tried = true; render();
      var need = askNeeds();
      if (need) { e.preventDefault(); $(need[1]).focus(); return; }
      var num = lastOrder.waNum;
      $("#askNote").textContent = "Tap send in WhatsApp to finish.";
      alertUs("question", function(){ $("#askNote").textContent = "We've got your question and will reply on +" + num + ". You can also tap send in WhatsApp to start the chat."; });
    });
  }
  if ($("#paidWa")) $("#paidWa").addEventListener("click", function(){ alertUs("paid"); });
  if ($("#payBtn")) {
    $("#payBtn").addEventListener("click", function(){
      var need = needs(lastCheck || {});
      if (need) { $("#payNeed").textContent = need[0]; $("#payNeed").hidden = false; var f = $(need[1]); if (f) { f.focus(); f.scrollIntoView({block: "center", behavior: "smooth"}); } return; }
      pay.open = true; render(); alertUs("started");
    });
    $("#qrToggle").addEventListener("click", function(){ pay.showQr = true; render(); });
    Array.prototype.forEach.call(document.querySelectorAll("[data-copy]"), function(b){
      b.addEventListener("click", function(){
        var t = b.getAttribute("data-copy") === "upi" ? PAY.upi : String(pay.total);
        var done = function(){ var o = b.textContent; b.textContent = "Copied"; setTimeout(function(){ b.textContent = o; }, 1500); };
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(done, function(){ window.prompt("Copy this:", t); });
        else window.prompt("Copy this:", t);
      });
    });
  }

  ["#morseWord","#morseWord2","#morseWord3","#ideaText","#cName","#cFor","#cBy","#cPin","#cPhone","#cAddr","#cCity","#cRecip"].forEach(function(id){ var e = $(id); if (e) e.addEventListener("input", render); });
  var today = new Date(); today.setDate(today.getDate() + 3);
  if ($("#cBy")) $("#cBy").min = today.toISOString().slice(0,10);

  /* save the preview as a picture they can attach in WhatsApp */
  $("#savePic").addEventListener("click", function(){
    var svg = lastSVG, vb = svg.match(/viewBox="0 0 (\d+) (\d+)"/), w = +vb[1], h = +vb[2];
    var img = new Image(), url = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    img.onload = function(){
      var c = document.createElement("canvas"); c.width = w*1.5; c.height = h*1.5;
      var x = c.getContext("2d"); x.scale(1.5, 1.5); x.drawImage(img, 0, 0, w, h);
      var name = "Colorblot-design-" + (clean(val("#morseWord")).replace(/ /g,"-") || sel.type.toLowerCase().replace(/ /g,"-")) + ".png";
      c.toBlob(function(b){
        var file = window.File ? new File([b], name, {type:"image/png"}) : null;
        if (file && navigator.canShare && navigator.canShare({files:[file]})) { navigator.share({files:[file], title:"My Colorblot design"}).catch(function(){}); return; }
        var a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = name; document.body.appendChild(a); a.click(); a.remove();
      }, "image/png");
    };
    img.src = url;
  });
  /* on phones the preview sits up in the steps, right under the word, instead of after everything */
  var mq = window.matchMedia("(max-width:800px)");
  function place(){ var pv = $("#preview"); if (mq.matches) $("#previewSlot").appendChild(pv); else $(".studio .side").insertBefore(pv, $(".studio .side").firstChild); }
  if (mq.addEventListener) mq.addEventListener("change", place); else if (mq.addListener) mq.addListener(place);
  place();
  if (shared) {
    if (shared.w1) $("#morseWord").value = shared.w1;
    if (shared.w2) $("#morseWord2").value = shared.w2;
    if (shared.w3) $("#morseWord3").value = shared.w3;
    var head = document.createElement("section");
    head.className = "wrap shared-design";
    head.innerHTML = '<div class="shared-box"><div><span class="eyebrow">A design sent from colorblot.store</span><h2>Here\'s the design</h2>' +
      '<p class="muted">This is the piece exactly as it was put together. Save the picture, or change anything below and send your own.</p>' +
      '<button type="button" class="btn btn-primary" id="savePic2">Save this picture</button></div><div class="preview" id="sharedCard"></div></div>';
    var studio = document.querySelector(".studio").closest("section");
    studio.parentNode.insertBefore(head, studio);
    $("#savePic2").addEventListener("click", function(){ $("#savePic").click(); });
  }
  /* arriving from the Morse bracelet page's "Confirm & pay": the design is already in ?d=…, the buyer's date, colour and
     note wait in sessionStorage (never in the link), and the page opens at "About you" so they can go straight to paying */
  if (qs.get("go") === "pay") {
    var carried = ""; try { carried = sessionStorage.getItem("cb_mo_note") || ""; sessionStorage.removeItem("cb_mo_note"); } catch (err) {}
    if (carried && $("#ideaText") && !$("#ideaText").value) $("#ideaText").value = carried.slice(0, 240);
    var hs = document.querySelector(".shared-design"); if (hs) hs.hidden = true;
    render();
    var ay = document.querySelector(".about-you");
    if (ay) setTimeout(function(){ ay.scrollIntoView({block: "start"}); if ($("#cName")) $("#cName").focus({preventScroll: true}); }, 60);
    return;
  }
  render();
})();
