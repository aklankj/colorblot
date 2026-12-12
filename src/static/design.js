/* Colorblot — "Design your piece".
   Data written by build.py: window.CB_STONES (stones + meanings), window.CB_PRICES ({type:{Glass|Gemstone|Pearl:price}}).
   The person picks who it's for, the piece, style, stone, finish and size; a preview card redraws as they go,
   and "Send my design" opens WhatsApp with every choice plus their name, occasion and date. */
(function(){
  "use strict";
  var $ = function(s){return document.querySelector(s)};
  var STONES = window.CB_STONES || [];
  var PRICES = window.CB_PRICES || {};
  var RULES = window.CB_RULES || {round_to:50, max_strands:{Bracelet:3, Necklace:3}, strand_add_pct:[60,50], pair_add_pct:90, finish_add:{}, extras:[]};
  var SHIP = window.CB_SHIP || {fee:150, free_above:1500, pickup:"Pick up in Bellandur, Bengaluru"};
  var rupee = function(n){return "₹" + Math.round(n).toLocaleString("en-IN")};
  var esc = function(s){return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})};

  /* ---------- choices ---------- */
  var WHO = [["her","For her"],["him","For him"],["pair","A pair","his & hers"]];
  var TYPES = {her:[["Bracelet","Bracelet"],["Necklace","Necklace"],["Earrings","Earrings"]],
               him:[["Bracelet","Bracelet"],["Necklace","Necklace"]],
               pair:[["Bracelet","Matching bracelets"]]};
  var STYLES = {
    Bracelet:[["morse","Morse code word","spells it in beads"],["beads","Stone beads"],["statement","Bold & chunky"]],
    Necklace:[["minimal","Dainty pendant"],["layered","Layered","2 or 3 strands"],["statement","Statement"],["lariat","Lariat / Y-drop"]],
    Earrings:[["drop","Simple drops"],["chandelier","Chandeliers"]]
  };
  var HIM_STYLES = {Necklace:["minimal","layered"]};
  var FINISH = [["gold","Gold-tone"],["silver","Silver-tone"],["black","Matte black","black cord"]];
  var CLASPS = [["lobster","Lobster clasp","secure, one-handed"],["toggle","Toggle","bar & ring"],["slide","Sliding knot","adjustable"]];
  var LENGTHS = [["40","Choker","40 cm"],["45","Princess","45 cm"],["55","Matinee","55 cm"],["70","Long","70 cm"]];
  var OCC = ["Birthday","Anniversary","Valentine's","Rakhi","Wedding","For myself","Just because"];
  var EXTRAS = (RULES.extras || []).map(function(e){ return [e.k, e.label, e.price, e.ask || ""]; });
  var NTH = ["", "One strand", "Two strands", "Three strands"], LAYER = ["", "Single", "Double-layer", "Triple-layer"];
  var MORSE = {A:".-",B:"-...",C:"-.-.",D:"-..",E:".",F:"..-.",G:"--.",H:"....",I:"..",J:".---",K:"-.-",L:".-..",M:"--",N:"-.",O:"---",P:".--.",Q:"--.-",R:".-.",S:"...",T:"-",U:"..-",V:"...-",W:".--",X:"-..-",Y:"-.--",Z:"--..","0":"-----","1":".----","2":"..---","3":"...--","4":"....-","5":".....","6":"-....","7":"--...","8":"---..","9":"----."};
  var TIERNAME = {beaded:"Glass",semi:"Gemstone",pearl:"Pearl"};

  var qs = new URLSearchParams(location.search);
  var sel = {who:"her", type:"Bracelet", style:"beads", stone:"amethyst", finish:"gold", strands:1, wrist:"16", wrist2:"19", len:"45",
             clasp:"lobster", extras:{}, occ:"", deliv:"ship"};
  if (qs.get("morse")) sel.style = "morse";
  if (qs.get("for") === "him") { sel.who = "him"; sel.stone = "tigers-eye"; sel.finish = "black"; sel.wrist = "19"; }
  if (qs.get("stone") && STONES.some(function(s){return s.k===qs.get("stone")})) sel.stone = qs.get("stone");
  if (!STONES.some(function(s){return s.k===sel.stone})) sel.stone = STONES[0].k;
  /* a design travels as ?d=… (choices + words only, never personal details), so the link in the WhatsApp message reopens the exact card */
  var METAL_KEYS = {gold:1, silver:1, black:1};
  var KEYS = ["who","type","style","stone","finish","strands","wrist","wrist2","len","clasp"];
  function encodeDesign(w1, w2, w3){
    var parts = KEYS.map(function(k){ return String(sel[k]); });
    parts.push(Object.keys(sel.extras).join(",") || "-", (w1 || "-").replace(/ /g,"_"), (w2 || "-").replace(/ /g,"_"));
    if (w3) parts.push(w3.replace(/ /g,"_"));
    return parts.join(".");
  }
  var shared = null;
  try {
    var d = (qs.get("d") || "").split(".");
    if (d.length === KEYS.length + 3 || d.length === KEYS.length + 4) {
      KEYS.forEach(function(k, i){ sel[k] = d[i]; });
      sel.strands = Math.min(3, Math.max(1, +sel.strands || 1)); sel.extras = {};
      if (d[KEYS.length] !== "-") d[KEYS.length].split(",").forEach(function(k){ sel.extras[k] = true; });
      var un = function(w){ return w === "-" ? "" : w.replace(/_/g," ").toUpperCase().replace(/[^A-Z0-9 ]/g,""); };
      shared = {w1: un(d[KEYS.length+1]), w2: un(d[KEYS.length+2]), w3: un(d[KEYS.length+3] || "-")};
      if (!TYPES[sel.who] || !STYLES[sel.type] || !METAL_KEYS[sel.finish]) throw 0;
    }
  } catch (e) { shared = null; sel.who = "her"; sel.type = "Bracelet"; sel.finish = "gold"; }
  if (!STONES.some(function(s){return s.k===sel.stone})) sel.stone = STONES[0].k;
  var stoneOf = function(k){return STONES.filter(function(s){return s.k===k})[0]};

  /* ---------- small helpers ---------- */
  function pills(id, arr, isOn, pick, dot){
    var el = $(id); if (!el) return;
    el.innerHTML = arr.map(function(a){
      var d = dot ? '<span class="sw" style="background:'+dot(a[0])+'"></span>' : "";
      return '<button type="button" class="opt" data-k="'+esc(a[0])+'" aria-pressed="'+isOn(a[0])+'">'+d+'<span>'+esc(a[1])+(a[2]?'<small>'+esc(a[2])+'</small>':'')+'</span></button>';
    }).join("");
    Array.prototype.forEach.call(el.querySelectorAll(".opt"), function(b){ b.onclick = function(){ pick(b.getAttribute("data-k")); render(); }; });
  }
  var val = function(id){ var e = $(id); return e ? e.value.trim() : ""; };
  var clean = function(w){ return w.toUpperCase().replace(/[^A-Z0-9 ]/g,"").replace(/\s+/g," ").trim(); };
  var toMorse = function(w){ return w.split("").map(function(c){return c===" "?"/":MORSE[c]}).join(" "); };

  /* ---------- the drawing ---------- */
  var METAL = {
    gold:  {hi:"#FBE7A6", mid:"#E2B54E", lo:"#A87622", line:"#8A5E1A", chain:"#C99A3A", name:"Gold-tone"},
    silver:{hi:"#FFFFFF", mid:"#C9CED6", lo:"#8C939D", line:"#6E747D", chain:"#A7ADB6", name:"Silver-tone"},
    black: {hi:"#6A6A6A", mid:"#2F2F2F", lo:"#111111", line:"#000000", chain:"#2A2A2A", name:"Matte black"}
  };
  function stoneColors(st){
    if (st.k === "glass") return ["#B79CD0","#3FA9B5","#E3B6C4","#C9A24B","#9E3B44"];
    if (st.k === "surprise") return ["#B79CD0","#C9A24B","#3FA9B5","#E3B6C4"];
    return [st.hex];
  }
  function shade(hex, amt){ // amt -1..1
    var n = parseInt(hex.slice(1),16), r=n>>16, g=n>>8&255, b=n&255;
    var t = amt<0?0:255, p = Math.abs(amt);
    r = Math.round((t-r)*p+r); g = Math.round((t-g)*p+g); b = Math.round((t-b)*p+b);
    return "#"+((1<<24)+(r<<16)+(g<<8)+b).toString(16).slice(1);
  }
  var gid = 0, defs = [];
  function grad(c1, c2, c3){ var id = "g"+(gid++); defs.push('<radialGradient id="'+id+'" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="'+c1+'"/><stop offset=".55" stop-color="'+c2+'"/><stop offset="1" stop-color="'+c3+'"/></radialGradient>'); return "url(#"+id+")"; }
  function lgrad(c1, c2, c3){ var id = "g"+(gid++); defs.push('<linearGradient id="'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+c1+'"/><stop offset=".45" stop-color="'+c2+'"/><stop offset="1" stop-color="'+c3+'"/></linearGradient>'); return "url(#"+id+")"; }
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
  function roundStone(x, y, r, col){ return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+grad(shade(col,.45),col,shade(col,-.35))+'" stroke="'+shade(col,-.45)+'" stroke-width="1.2"/>'; }

  /* a strand drawn as a run of tiny links (or a cord for matte black) */
  function chainPath(d, m){
    if (m === METAL.black) return '<path d="'+d+'" fill="none" stroke="#262626" stroke-width="4" stroke-linecap="round"/>';
    return '<path d="'+d+'" fill="none" stroke="'+m.chain+'" stroke-width="1.6"/><path d="'+d+'" fill="none" stroke="'+m.line+'" stroke-width="5" stroke-dasharray="0 7" stroke-linecap="round" opacity=".55"/>';
  }

  /* the sequence of beads for one word: stone, then each letter's dots and dashes, a stone between letters, stone at the end */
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
  var W = {dot:26, dash:54, stone:36, stoneSmall:24, spacer:14, big:44, gap:4};
  function seqWidth(seq){ return seq.reduce(function(t, b){ return t + (b.k==="dot"?W.dot:b.k==="dash"?W.dash:b.k==="spacer"?W.spacer:b.big?W.big:b.small?W.stoneSmall:W.stone) + W.gap; }, -W.gap); }

  /* draw beads along the front of a bracelet strand: y(x) of a quadratic from (L,yS) via (C, 2*yF-yS) to (R,yS) */
  function beadsOnStrand(seq, L, R, yS, yF, m, cols, maxW){
    var w = seqWidth(seq), k = Math.min(1, maxW / w), x = (L+R)/2 - w*k/2, out = "", ci = 0;
    var tAt = function(px){ return (px - L) / (R - L); };
    var yAt = function(px){ var t = tAt(px); return (1-t)*(1-t)*yS + 2*(1-t)*t*(2*yF-yS) + t*t*yS; };
    var ang = function(px){ var t = tAt(px), dy = 2*(1-t)*((2*yF-yS)-yS) + 2*t*(yS-(2*yF-yS)), dx = (R-L); return Math.atan2(dy, dx)*180/Math.PI; };
    seq.forEach(function(b){
      var bw = (b.k==="dot"?W.dot:b.k==="dash"?W.dash:b.k==="spacer"?W.spacer:b.big?W.big:b.small?W.stoneSmall:W.stone)*k, cx = x + bw/2, cy = yAt(cx);
      if (b.k==="dot") out += metalBead(cx, cy, 11*k, m);
      else if (b.k==="dash") out += tube(cx, cy, 50*k, 22*k, m, ang(cx));
      else if (b.k==="spacer") out += metalBead(cx, cy, 6*k, m);
      else { var c = cols[ci++ % cols.length], r = (b.big?21:b.small?11:16)*k; out += (sel.stoneShape==="round" ? roundStone(cx, cy, r, c) : gem(cx, cy, r, c)); }
      x += bw + W.gap*k;
    });
    return out;
  }

  function braceletSVG(y0, words, m, cols, label){
    var L = 90, R = 790, yS = y0 + 130, top = y0, out = "", n = words.length;
    var fronts = n === 3 ? [y0+190, y0+262, y0+334] : n === 2 ? [y0+210, y0+298] : [y0+250];
    // back of the chain and the clasp
    out += chainPath("M"+(L)+" "+yS+" C"+(L+20)+" "+(top+40)+", 300 "+(top+2)+", 405 "+(top+2), m);
    out += chainPath("M"+(R)+" "+yS+" C"+(R-20)+" "+(top+40)+", 580 "+(top+2)+", 475 "+(top+2), m);
    if (m === METAL.black) out += '<rect x="418" y="'+(top-10)+'" width="44" height="22" rx="11" fill="#1c1c1c"/><text x="440" y="'+(top+6)+'" text-anchor="middle" font-family="Georgia,serif" font-size="11" fill="#bbb">knot</text>';
    else out += '<circle cx="405" cy="'+(top+2)+'" r="8" fill="none" stroke="'+m.line+'" stroke-width="3"/><circle cx="475" cy="'+(top+2)+'" r="8" fill="none" stroke="'+m.line+'" stroke-width="3"/>'+
      '<rect x="414" y="'+(top-13)+'" width="52" height="28" rx="14" fill="'+lgrad(m.hi,m.mid,m.lo)+'" stroke="'+m.line+'" stroke-width="2"/><circle cx="448" cy="'+(top+1)+'" r="7" fill="#fff" stroke="'+m.line+'" stroke-width="2"/><rect x="424" y="'+(top-24)+'" width="6" height="16" rx="2" fill="'+m.mid+'" stroke="'+m.line+'" transform="rotate(-25 427 '+(top-16)+')"/>';
    fronts.forEach(function(yF, i){
      out += chainPath("M"+L+" "+yS+" Q440 "+(2*yF-yS)+" "+R+" "+yS, m);
      out += beadsOnStrand(words[i].seq, L, R, yS, yF, m, cols, 520);
    });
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
    if (style === "minimal") out += '<line x1="440" y1="'+(arcs[0]+12)+'" x2="440" y2="'+(arcs[0]+30)+'" stroke="'+m.chain+'" stroke-width="2"/>' + gem(440, arcs[0]+52, 22, next());
    if (style === "lariat") out += chainPath("M440 "+(arcs[0]+14)+" L440 "+(arcs[0]+170), m) + metalBead(440, arcs[0]+14, 9, m) + metalBead(440, arcs[0]+120, 6, m) + gem(440, arcs[0]+190, 20, next());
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

  function cardSVG(st){
    gid = 0; defs = [];
    var m = METAL[sel.finish], cols = stoneColors(st), body = "", panel = "", H;
    var word1 = clean(val("#morseWord")), word2 = clean(val("#morseWord2")), word3 = clean(val("#morseWord3"));
    var isMorse = sel.type === "Bracelet" && sel.style === "morse";
    var w1 = isMorse ? (word1 || "LOVE") : "", w2 = isMorse && sel.strands >= 2 ? (word2 || w1) : "", w3 = isMorse && sel.strands === 3 ? (word3 || w2 || w1) : "";
    var words = [w1, w2, w3].slice(0, isMorse && sel.who !== "pair" ? sel.strands : 1);
    var uniq = words.filter(function(w, i){ return words.indexOf(w) === i; });
    var title, sub = [];
    if (isMorse) title = uniq.length > 1 ? uniq.slice(0, -1).join(", ") + " & " + uniq[uniq.length-1] : w1;
    else title = "Your " + st.n.toLowerCase() + " " + (sel.type === "Earrings" ? "earrings" : sel.type.toLowerCase());
    title = title.charAt(0) + (isMorse ? title.slice(1).toLowerCase() : title.slice(1));
    if (isMorse) title = title.replace(/\b\w/g, function(c){return c.toUpperCase()});
    var styleName = (STYLES[sel.type].filter(function(s){return s[0]===sel.style})[0]||["",""])[1];
    if (sel.type === "Bracelet") sub.push(sel.who === "pair" ? "Matching bracelets" : (sel.strands > 1 ? LAYER[sel.strands] + " bracelet" : "Bracelet"));
    else if (sel.type === "Necklace" && sel.style === "layered") sub.push(LAYER[sel.strands] + " necklace");
    else sub.push(styleName + (sel.type === "Necklace" ? " necklace" : ""));
    sub.push(st.n); sub.push(m.name + (sel.finish === "black" ? "" : " finish"));

    if (sel.type === "Bracelet") {
      var mk = function(w){ return {seq: isMorse ? morseSeq(w) : plainSeq(sel.style)}; };
      if (sel.who === "pair") {
        body = braceletSVG(300, [mk(w1)], m, cols, "Hers · " + sel.wrist + " cm") + braceletSVG(640, [mk(w1)], m, cols, "His · " + sel.wrist2 + " cm");
        H = 1000;
      } else {
        body = braceletSVG(310, [w1, w2, w3].slice(0, sel.strands).map(mk), m, cols, (sel.finish === "black" ? "Sliding knot" : (CLASPS.filter(function(c){return c[0]===sel.clasp})[0][1])) + " · " + sel.wrist + " cm wrist");
        H = [0, 650, 690, 740][sel.strands];
      }
    } else if (sel.type === "Necklace") { body = necklaceSVG(290, m, cols, sel.style, sel.strands); H = sel.style === "lariat" ? 900 : sel.style === "layered" ? (sel.strands === 3 ? 790 : 740) : 720; }
    else { body = earringsSVG(310, m, cols, sel.style); H = sel.style === "chandelier" ? 640 : 610; }

    // the panel under the drawing
    var py = H + 10, ph;
    if (isMorse) {
      var rows = words.length === 3 ? [["Top strand", w1], ["Middle strand", w2], ["Bottom strand", w3]] : words.length === 2 ? [["Upper strand", w1], ["Lower strand", w2]] : [["Your word", w1]];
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
        gem(560, py+220, 13, cols[0]) + '<text x="582" y="'+(py+226)+'" font-family="Helvetica,Arial,sans-serif" font-size="17" fill="#2A2238">'+esc(st.n)+' = between letters</text>';
    } else {
      ph = 150;
      panel += '<rect x="48" y="'+py+'" width="784" height="'+ph+'" rx="22" fill="#F1E9F0"/>' + gem(120, py+75, 26, cols[0]) +
        '<text x="170" y="'+(py+66)+'" font-family="Georgia,serif" font-size="28" fill="#2A2238">'+esc(st.n)+'</text>' +
        '<text x="170" y="'+(py+102)+'" font-family="Helvetica,Arial,sans-serif" font-size="18" fill="#5B4A63">Traditionally: '+esc(st.mean.toLowerCase())+'</text>';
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

  /* ---------- price ---------- */
  /* base = one-strand price from prices.json; then custom-pricing.json rules: each extra strand adds a % of the base,
     a pair adds pair_add_pct, finish and extras add flat amounts; rounded to round_to */
  function estimate(st){
    var tier = TIERNAME[st.tier] || "Gemstone", p = function(t){ return (PRICES[t]||{})[tier]; }, base, parts = [];
    if (sel.type === "Bracelet") base = p(sel.style === "morse" ? "Morse bracelet" : sel.style === "statement" ? "Bracelet stack or pair" : "Single bracelet");
    else if (sel.type === "Necklace") base = p({minimal:"Dainty necklace", layered:"Dainty necklace", statement:"Statement / fringe necklace", lariat:"Lariat"}[sel.style]);
    else base = p(sel.style === "chandelier" ? "Chandelier earrings" : "Drop earrings");
    if (base == null) return null;
    var total = base;
    for (var i = 2; i <= sel.strands; i++) total += base * (RULES.strand_add_pct[i-2] || 0) / 100;
    if (sel.who === "pair") total += total * (RULES.pair_add_pct || 0) / 100;
    total += (RULES.finish_add || {})[sel.finish] || 0;
    EXTRAS.forEach(function(e){ if (sel.extras[e[0]]) total += e[2]; });
    var r = RULES.round_to || 1;
    return Math.round(total / r) * r;
  }
  function shipping(est){
    if (sel.deliv === "pickup") return 0;
    if (est != null && est > SHIP.free_above) return 0;
    return SHIP.fee;
  }

  /* ---------- render ---------- */
  var lastSVG = "";
  function render(){
    if (sel.who === "pair") sel.type = "Bracelet";
    if (!TYPES[sel.who].some(function(t){return t[0]===sel.type})) sel.type = TYPES[sel.who][0][0];
    var styles = STYLES[sel.type].filter(function(s){ return sel.who !== "him" || !HIM_STYLES[sel.type] || HIM_STYLES[sel.type].indexOf(s[0]) > -1; });
    if (sel.who === "pair") styles = styles.filter(function(s){ return s[0] !== "statement"; });
    if (!styles.some(function(s){return s[0]===sel.style})) sel.style = styles[0][0];
    var canLayer = sel.who !== "pair" && ((sel.type === "Bracelet" && sel.style !== "statement") || (sel.type === "Necklace" && sel.style === "layered"));
    var maxS = (RULES.max_strands || {})[sel.type] || 1, minS = sel.type === "Necklace" ? 2 : 1;
    if (!canLayer) sel.strands = 1; else sel.strands = Math.min(maxS, Math.max(minS, sel.strands));
    var st = stoneOf(sel.stone);

    pills("#o-who", WHO, function(k){return sel.who===k}, function(k){
      if (k === sel.who) return;
      sel.who = k;
      if (k === "him") { sel.finish = "black"; sel.wrist = "19"; if (sel.stone === "amethyst" || sel.stone === "rose-quartz") sel.stone = "tigers-eye"; }
      if (k === "her") { sel.wrist = "16"; if (sel.finish === "black") sel.finish = "gold"; }
      if (k === "pair") { sel.wrist = "16"; sel.wrist2 = "19"; }
    });
    pills("#o-type", TYPES[sel.who], function(k){return sel.type===k}, function(k){ sel.type = k; });
    pills("#o-style", styles, function(k){return sel.style===k}, function(k){ sel.style = k; });
    $("#strandField").hidden = !canLayer;
    var sOpts = []; for (var n = minS; n <= maxS; n++) sOpts.push([String(n), NTH[n], n > 1 ? "+" + (RULES.strand_add_pct.slice(0, n-1).reduce(function(a, b){ return a + b; }, 0)) + "%" : ""]);
    pills("#o-strands", sOpts, function(k){return String(sel.strands)===k}, function(k){ sel.strands = +k; });
    var isMorse = sel.type === "Bracelet" && sel.style === "morse";
    $("#morseField").hidden = !isMorse;
    $("#morseWord2Wrap").hidden = !(isMorse && sel.strands >= 2);
    $("#morseWord3Wrap").hidden = !(isMorse && sel.strands === 3);
    pills("#o-stone", STONES.map(function(s){return [s.k, s.n]}), function(k){return sel.stone===k}, function(k){ sel.stone = k; }, function(k){ return stoneOf(k).hex; });
    $("#stoneNote").innerHTML = "Traditionally: <b>" + esc(st.mean) + "</b>";
    pills("#o-finish", FINISH, function(k){return sel.finish===k}, function(k){ sel.finish = k; });

    // size
    var sizeHTML = "", wrists = []; for (var c=14;c<=21;c++) wrists.push(String(c));
    var opt = function(v, cur, lab){ return '<option value="'+v+'"'+(v===cur?" selected":"")+'>'+lab+'</option>'; };
    if (sel.type === "Bracelet") {
      var one = function(id, cur, lab){ return '<label class="sz">'+lab+'<select id="'+id+'">'+wrists.map(function(w){return opt(w, cur, w+" cm")}).join("")+'</select></label>'; };
      sizeHTML = sel.who === "pair" ? one("wristA", sel.wrist, "Her wrist") + one("wristB", sel.wrist2, "His wrist") : one("wristA", sel.wrist, "Wrist size");
      sizeHTML += '<p class="hint-line">Not sure? Wrap a strip of paper round the wrist, mark it and measure. Most women are 15–17 cm, most men 18–20 cm. We add a little for comfort.</p>';
    } else if (sel.type === "Necklace") {
      sizeHTML = '<div class="opts" id="o-len"></div>';
    }
    $("#sizeField").hidden = sel.type === "Earrings";
    if ($("#sizeBox").getAttribute("data-k") !== sel.type + sel.who) { $("#sizeBox").innerHTML = sizeHTML; $("#sizeBox").setAttribute("data-k", sel.type + sel.who); }
    if (sel.type === "Necklace") pills("#o-len", LENGTHS, function(k){return sel.len===k}, function(k){ sel.len = k; });
    var wa = $("#wristA"), wb = $("#wristB");
    if (wa) wa.onchange = function(){ sel.wrist = wa.value; render(); };
    if (wb) wb.onchange = function(){ sel.wrist2 = wb.value; render(); };

    $("#claspField").hidden = sel.type === "Earrings" || sel.finish === "black";
    pills("#o-clasp", CLASPS, function(k){return sel.clasp===k}, function(k){ sel.clasp = k; });
    pills("#o-extra", EXTRAS.map(function(e){return [e[0], e[1], "+" + rupee(e[2])]}), function(k){return !!sel.extras[k]}, function(k){ if (sel.extras[k]) delete sel.extras[k]; else sel.extras[k] = true; });
    // extras that need a detail (which letters, which charm) get a small box
    var askBox = $("#extraAsk");
    EXTRAS.forEach(function(e){
      if (!e[3]) return;
      var id = "ask-" + e[0], el = $("#" + id);
      if (sel.extras[e[0]] && !el) { var l = document.createElement("label"); l.className = "sz"; l.innerHTML = '<span>' + esc(e[3]) + '</span><input type="text" id="' + id + '" maxlength="40" autocomplete="off">'; askBox.appendChild(l); l.querySelector("input").addEventListener("input", render); }
      if (!sel.extras[e[0]] && el) el.parentNode.remove();
    });
    pills("#o-deliv", [["ship", "Ship to me"], ["pickup", SHIP.pickup, "free"]], function(k){return sel.deliv===k}, function(k){ sel.deliv = k; });
    $("#pinWrap").hidden = sel.deliv !== "ship";
    pills("#o-occ", OCC.map(function(o){return [o, o]}), function(k){return sel.occ===k}, function(k){ sel.occ = sel.occ === k ? "" : k; });

    // morse readout under the input
    var w1 = clean(val("#morseWord")), w2 = clean(val("#morseWord2")), w3 = clean(val("#morseWord3"));
    $("#morseOut").textContent = isMorse && w1 ? toMorse(w1) : "";
    $("#morseOut2").textContent = isMorse && sel.strands >= 2 && w2 ? toMorse(w2) : "";
    $("#morseOut3").textContent = isMorse && sel.strands === 3 && w3 ? toMorse(w3) : "";

    // preview
    lastSVG = cardSVG(st);
    $("#preview").innerHTML = lastSVG;

    // summary + message
    var est = estimate(st);
    var whoLabel = {her:"Her", him:"Him", pair:"A pair (his & hers)"}[sel.who];
    var styleLabel = (styles.filter(function(s){return s[0]===sel.style})[0]||["",""])[1];
    var size = sel.type === "Bracelet" ? (sel.who === "pair" ? "Her wrist " + sel.wrist + " cm, his " + sel.wrist2 + " cm" : sel.wrist + " cm wrist")
             : sel.type === "Necklace" ? LENGTHS.filter(function(l){return l[0]===sel.len})[0].slice(1).join(", ") : "";
    var claspLabel = sel.finish === "black" ? "Sliding knot" : CLASPS.filter(function(c){return c[0]===sel.clasp})[0][1];
    var exNames = EXTRAS.filter(function(e){return sel.extras[e[0]]}).map(function(e){ var a = val("#ask-" + e[0]); return e[1] + (a ? " (" + a + ")" : ""); });
    var strandTxt = sel.strands > 1 ? ", " + NTH[sel.strands].toLowerCase() : "";
    var ws = [w1, w2 || w1, w3 || w2 || w1].slice(0, isMorse ? sel.strands : 0);
    var rows = [["For", whoLabel], ["Piece", sel.type + strandTxt], ["Style", styleLabel]];
    if (isMorse) rows.push(["Word" + (ws.length > 1 ? "s" : ""), ws.map(function(w){ return w || "—"; }).join(" / ")]);
    rows.push(["Stone", st.n], ["Finish", METAL[sel.finish].name]);
    if (size) rows.push(["Size", size]);
    if (sel.type !== "Earrings") rows.push(["Clasp", claspLabel]);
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
    var msg = "Hi Colorblot! I've designed a piece on your website:\n• For: " + whoLabel + "\n• Piece: " + sel.type + (sel.strands > 1 ? " (" + NTH[sel.strands].toLowerCase() + ")" : "") + "\n• Style: " + styleLabel;
    if (isMorse) ws.forEach(function(w, i){
      msg += "\n• " + (ws.length > 1 ? ["First", "Second", "Third"][i] + " strand" : "Word") + ": " + (w || "(to tell you)") + (w ? " = " + toMorse(w) : "");
    });
    msg += "\n• Stone: " + st.n + " (" + st.mean.toLowerCase() + ")\n• Finish: " + METAL[sel.finish].name;
    if (size) msg += "\n• Size: " + size;
    if (sel.type !== "Earrings") msg += "\n• Clasp: " + claspLabel;
    if (exNames.length) msg += "\n• Extras: " + exNames.join(", ");
    if (note) msg += "\n• Note: " + note;
    msg += "\n• Estimate: " + (est === null ? "please quote" : rupee(est));
    msg += "\n• Delivery: " + (sel.deliv === "pickup" ? SHIP.pickup + " (free)" : "ship to " + (pin || "(pincode to tell you)") + ", " + (ship ? rupee(ship) : "free"));
    if (est !== null) msg += "\n• Total: " + rupee(est + ship);
    msg += "\n\nAbout me:\n• Name: " + (name || "—");
    if (giftFor) msg += "\n• It's a gift for: " + giftFor;
    if (sel.occ) msg += "\n• Occasion: " + sel.occ;
    if (by) msg += "\n• Needed by: " + new Date(by + "T12:00:00").toLocaleDateString("en-IN", {day:"numeric", month:"short", year:"numeric"});
    var link = location.origin + location.pathname + "?d=" + encodeDesign(w1, sel.strands >= 2 ? w2 : "", sel.strands === 3 ? w3 : "");
    msg += "\n\nSee my design: " + link;
    $("#designWa").setAttribute("data-wa", msg);
    if (shared && $("#sharedCard")) $("#sharedCard").innerHTML = lastSVG;
    $("#nameHint").hidden = !!name;
  }

  ["#morseWord","#morseWord2","#morseWord3","#ideaText","#cName","#cFor","#cBy","#cPin"].forEach(function(id){ var e = $(id); if (e) e.addEventListener("input", render); });
  var today = new Date(); today.setDate(today.getDate() + 3);
  if ($("#cBy")) $("#cBy").min = today.toISOString().slice(0,10);

  /* save the preview as a picture they can attach in WhatsApp */
  $("#savePic").addEventListener("click", function(){
    var svg = lastSVG, vb = svg.match(/viewBox="0 0 (\d+) (\d+)"/), w = +vb[1], h = +vb[2];
    var img = new Image(), url = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    img.onload = function(){
      var c = document.createElement("canvas"); c.width = w*1.5; c.height = h*1.5;
      var x = c.getContext("2d"); x.scale(1.5, 1.5); x.drawImage(img, 0, 0, w, h);
      var name = "Colorblot-design-" + (clean(val("#morseWord")).replace(/ /g,"-") || sel.type.toLowerCase()) + ".png";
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
  render();
})();
