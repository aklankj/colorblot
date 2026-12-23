/* Colorblot — Gift finder.
   A few quick questions, then three ideas picked for that person: each drawn with the designer's preview (design.js in
   headless mode, so the picture and price match the designer exactly), with why it fits, a WhatsApp order button and a
   link to change it in the designer. Below them, ready-to-ship pieces from the shop that match (window.CB_SHOP).
   The ideas and how they score live in IDEAS below; prices come from prices.json + custom-pricing.json via design.js. */
(function(){
  "use strict";
  var $ = function(s){ return document.querySelector(s); };
  var D = window.CBDesign; if (!D) return;
  var SHOP = window.CB_SHOP || [];
  var DESIGNER = window.CB_DESIGNER || "../design-your-piece/";
  var WAICON = ($("#waIcon") || {}).innerHTML || "";
  var rupee = function(n){ return "₹" + Math.round(n).toLocaleString("en-IN"); };
  var esc = function(s){ return String(s).replace(/[&<>"']/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]; }); };
  var cap = function(s){ return s.charAt(0).toUpperCase() + s.slice(1); };

  /* ---------- questions ---------- */
  var WHO = [["sister","Sister"],["mum","Mum"],["partner-f","Wife / girlfriend"],["daughter","Daughter"],["friend","Friend"],
             ["partner-m","Husband / boyfriend"],["man","Dad / brother"],["colleague","Colleague"],["me","Myself"]];
  var WHO_NOUN = {sister:"your sister", mum:"your mum", "partner-f":"her", daughter:"your daughter", friend:"your friend",
                  "partner-m":"him", man:"him", colleague:"your colleague", me:"you"};
  var COLOURS = [["pink","Pink","#E7A6B8"],["purple","Purple","#9B7BC4"],["blue","Blue","#3FA9B5"],["green","Green","#6FAF7B"],
                 ["red","Red","#A3263A"],["white","White & pearls","#EFE8DA"],["gold","Gold & yellow","#E2B54E"],["unsure","Not sure","conic-gradient(#e7a6b8,#9b7bc4,#3fa9b5,#e2b54e,#e7a6b8)"]];
  var STONE_FOR = {pink:"rose-quartz", purple:"amethyst", blue:"turquoise", green:"green-aventurine", red:"garnet", white:"freshwater-pearl", gold:"citrine"};
  var SHOP_COLOURS = {pink:["Pink","Rose"], purple:["Lavender","Plum"], blue:["Deep Blue","Deep Sea"], green:["Green & Pearl","Earth"],
                      red:["Deep Red"], white:["Pearl","Pearl & Gold","Moonlight","Clear"], gold:["Gold","Earth & Gold","Black & Gold"]};
  var A = {who:"", occ:"", budget:"", style:"", colour:"", wears:"", name:"", word:"", month:""};
  var male = function(){ return A.who === "partner-m" || A.who === "man"; };
  var pr = function(){ return A.who === "me" ? "you" : male() ? "he" : A.who === "colleague" ? "they" : "she"; };
  var pos = function(){ return A.who === "me" ? "your" : male() ? "his" : A.who === "colleague" ? "their" : "her"; };
  var obj = function(){ return A.who === "me" ? "you" : male() ? "him" : A.who === "colleague" ? "them" : "her"; };
  var nm = function(){ return A.name ? A.name : A.who === "me" ? "you" : WHO_NOUN[A.who]; };

  var STEPS = [
    {k:"who", q:function(){ return "Who is the gift for?"; }, opts:function(){ return WHO; }},
    {k:"occ", q:function(){ return "What's the occasion?"; }, opts:function(){ return [["birthday","Birthday"],["anniversary","Anniversary"],["rakhi","Rakhi / Bhai Dooj"],["wedding","Wedding / haldi"],["valentine","Valentine's"],["christmas","Christmas / Secret Santa"],["thanks","A thank-you"],["just","Just because"]]; }},
    {k:"budget", q:function(){ return "What would you like to spend?"; }, opts:function(){ return [["500","Under ₹500"],["1000","₹500 – ₹1,000"],["2000","₹1,000 – ₹2,000"],["9999","Happy to spend more"]]; }},
    {k:"style", q:function(){ return "How would you describe " + pos() + " style?"; }, opts:function(){ return male() ? [["simple","Simple, low-key"],["bold","Likes to stand out"],["classic","Classic"],["unsure","Not sure"]] : [["simple","Simple, everyday"],["bold","Bold, loves a statement"],["fun","Colourful & fun"],["classic","Classic & elegant"],["unsure","Not sure"]]; }},
    {k:"colour", q:function(){ return "A colour " + pr() + (pr() === "they" || pr() === "you" ? " love?" : " loves?"); }, opts:function(){ return COLOURS; }, swatch:true},
    {k:"wears", q:function(){ return "What " + (pr() === "they" || pr() === "you" ? "do " + pr() + " wear" : "does " + pr() + " wear") + " most?"; }, opts:function(){ return male() ? [["bracelet","Bracelets"],["necklace","Chains"],["unsure","Not much jewellery"]] : [["bracelet","Bracelets"],["necklace","Necklaces"],["earrings","Earrings"],["unsure","Not sure"]]; }},
    {k:"personal", personal:true}
  ];
  var step = 0;

  function show(){
    var s = STEPS[step], box = $("#gfStep");
    $("#gfProgress").innerHTML = STEPS.map(function(_, i){ return '<span class="' + (i < step ? "done" : i === step ? "now" : "") + '"></span>'; }).join("");
    $("#gfBack").hidden = step === 0;
    if (s.personal) {
      box.innerHTML = '<h2>Make it personal? <span class="muted" style="font-size:1rem;font-weight:400">(all optional)</span></h2>' +
        '<label class="gf-in"><span>' + cap(pos()) + ' name</span><input type="text" id="gfName" maxlength="20" autocomplete="off" value="' + esc(A.name) + '"></label>' +
        '<label class="gf-in"><span>A word, name or date to hide in Morse code <small>e.g. ' + (A.who === "sister" ? "SIS, her name, 1402" : A.who === "mum" ? "MAA" : "LOVE, a nickname, your date") + '</small></span><input type="text" id="gfWord" maxlength="12" autocomplete="off" value="' + esc(A.word) + '"></label>' +
        '<label class="gf-in"><span>' + cap(pos()) + ' birth month <small>for a birthstone</small></span><select id="gfMonth"><option value="">Don\'t know</option>' +
        D.months.map(function(m, i){ return '<option value="' + (i+1) + '"' + (String(i+1) === A.month ? " selected" : "") + '>' + m + '</option>'; }).join("") + '</select></label>' +
        '<button type="button" class="btn btn-primary gf-go" id="gfGo">Show me ideas</button>';
      $("#gfGo").onclick = function(){ A.name = $("#gfName").value.trim(); A.word = $("#gfWord").value.trim(); A.month = $("#gfMonth").value; results(); };
      return;
    }
    box.innerHTML = '<h2>' + esc(s.q()) + '</h2><div class="gf-opts">' + s.opts().map(function(o){
      return '<button type="button" class="gf-opt" data-k="' + o[0] + '" aria-pressed="' + (A[s.k] === o[0]) + '">' + (s.swatch ? '<span class="sw" style="background:' + o[2] + '"></span>' : "") + esc(o[1]) + '</button>';
    }).join("") + '</div>';
    Array.prototype.forEach.call(box.querySelectorAll(".gf-opt"), function(b){
      b.onclick = function(){ A[s.k] = b.getAttribute("data-k"); step++; show(); var q = $("#gfQuiz"), r = q.getBoundingClientRect(); if (r.top < 0 || r.top > window.innerHeight * .4) window.scrollTo({top: window.scrollY + r.top - 80, behavior: "smooth"}); };
    });
  }
  if ($("#gfBack")) $("#gfBack").onclick = function(){ if (step > 0) { step--; show(); } };

  /* ---------- the ideas ---------- */
  function stone(){
    if (A.month && D.birth[A.month] && D.birth[A.month][1] && (A.colour === "unsure" || !A.colour)) return D.birth[A.month][1];
    if (male()) return A.colour === "blue" ? "lapis-lazuli" : A.colour === "red" ? "garnet" : A.colour === "green" ? "green-aventurine" : "tigers-eye";
    return STONE_FOR[A.colour] || (A.month && D.birth[A.month] && D.birth[A.month][1]) || "surprise";
  }
  function finish(){ return male() && A.colour !== "gold" ? "black" : A.colour === "white" || A.colour === "blue" ? "silver" : "gold"; }
  function defaultWord(){
    var w = A.word || ({sister:"SIS", mum:"MAA", friend:"BFF", "partner-f":"LOVE", "partner-m":"LOVE"}[A.who]) || A.name || "LOVE";
    return w.toUpperCase().replace(/[^A-Z0-9 ]/g, "").slice(0, 12) || "LOVE";
  }
  var initials = function(){ return (A.name || "").toUpperCase().replace(/[^A-Z]/g, "").slice(0, 8); };
  var who = function(){ return male() ? "him" : "her"; };
  var CHARM_FOR = {sister:["evil-eye","an evil-eye charm to keep her safe"], mum:["evil-eye","an evil-eye charm to keep her safe"], "partner-f":["heart","a little heart"],
                   "partner-m":["heart","a little heart only you two notice"], friend:["star","a star, because she is one"], daughter:["flower","a little flower"],
                   colleague:["star","a little star"], man:["evil-eye","an evil-eye charm for luck"], me:["moon","a little moon"]};
  function stoneLine(st){
    if (A.page) return st.k === "surprise" ? "Drishty picks the stone and colours for " + obj() + "." : "Shown in " + st.n.toLowerCase() + " (traditionally " + st.mean.toLowerCase() + "). Any of our stones works.";
    if (A.month && D.birth[A.month] && D.birth[A.month][1] === st.k) return cap(pos()) + " birthstone (" + D.months[+A.month-1] + "), " + st.n.toLowerCase() + ".";
    if (st.k === "surprise") return "Drishty picks the stone and colours for " + obj() + ".";
    var b = A.month && D.birth[A.month];
    if (b) return st.n + " in the colour " + pr() + (pr() === "they" || pr() === "you" ? " love" : " loves") + ". Or swap in " + pos() + " birthstone, " + b[0].split(",")[0].toLowerCase() + (b[1] ? "" : " (we'll find the closest match)") + ".";
    return st.n + " in " + (A.colour && A.colour !== "unsure" ? "the colour " + pr() + (pr() === "they" || pr() === "you" ? " love" : " loves") : "a colour that goes with everything") + "; traditionally " + st.mean.toLowerCase() + ".";
  }

  /* each idea: who it suits (score), when it's out, the design, and why */
  var IDEAS = [
    {id:"morse", kind:"bracelet", need:function(){ return A.who !== "colleague" || !!A.word; }, score:function(){ return 2 + (A.word ? 4 : 0) + ({anniversary:2, valentine:2, rakhi:2, birthday:1}[A.occ] || 0) + (A.wears === "bracelet" ? 2 : 0) + (A.style === "simple" ? 1 : 0); },
     cfg:function(){ return {who:who(), type:"Bracelet", style:"morse", stone:stone(), finish:finish(), wrist: male() ? "19" : "16", vals:{"#morseWord": defaultWord()}}; },
     title:function(){ return "A bracelet that secretly says “" + defaultWord() + "”"; },
     why:function(){ return [A.word ? "“" + defaultWord() + "” spelled in Morse code: dots and dashes only you two can read." : "It spells “" + defaultWord() + "” in Morse code. Change it to a name, a date or a word only you two share.", "Our signature piece, and the one people ask about most."]; }},
    {id:"sisters", kind:"set", only:["sister","friend"], score:function(){ return 4 + ({rakhi:3, birthday:1, just:1}[A.occ] || 0) + (A.wears === "bracelet" ? 1 : 0); },
     cfg:function(){ return {who:"friends", count:2, type:"Bracelet", style: A.word ? "morse" : "beads", stone:stone(), finish:finish(), vals:{"#morseWord": defaultWord()}}; },
     title:function(){ return "Matching bracelets: one for " + obj() + ", one for you"; },
     why:function(){ return ["You'll both be wearing a little of each other." + (A.word ? " Both spell “" + defaultWord() + "”." : ""), A.who === "sister" ? "The gift sisters actually keep wearing." : "Friendship bracelets, grown up."]; }},
    {id:"mumdaughter", kind:"set", only:["mum","daughter"], score:function(){ return 4 + ({birthday:1, just:1}[A.occ] || 0); },
     cfg:function(){ return {who:"family", type:"Bracelet", style: A.word ? "morse" : "beads", stone:stone(), finish:finish(), wrist:"16", wrist2:"13", vals:{"#morseWord": defaultWord()}}; },
     title:function(){ return "Mother & daughter bracelets"; },
     why:function(){ return ["A matching pair: one for " + (A.who === "mum" ? "her, one for you" : "you, one for her") + ".", "The daughter's size can be made small enough for a child."]; }},
    {id:"couple", kind:"set", only:["partner-f","partner-m"], score:function(){ return 2 + ({anniversary:4, valentine:4, wedding:2}[A.occ] || 0) + (A.word ? 2 : 0); },
     cfg:function(){ return {who:"pair", type:"Bracelet", style:"morse", stone:stone(), finish:finish(), wrist:"16", wrist2:"19", vals:{"#morseWord": defaultWord()}}; },
     title:function(){ return "His & hers bracelets that say “" + defaultWord() + "”"; },
     why:function(){ return ["Two bracelets with the same secret word, one for each of you.", "Made for anniversaries and Valentine's."]; }},
    {id:"pendant", kind:"necklace", score:function(){ return 1 + (A.wears === "necklace" ? 3 : 0) + (A.month ? 3 : 0) + ({simple:2, classic:2}[A.style] || 0) + ({birthday:1, thanks:1}[A.occ] || 0); },
     cfg:function(){ return {who:who(), type:"Necklace", style:"minimal", stone:stone(), finish:finish(), len:"45"}; },
     title:function(){ return male() ? "A single-stone chain" : "A dainty pendant " + pr() + "'ll wear every day"; },
     why:function(){ return [male() ? "One stone on a simple chain: easy to wear every day." : "Light enough to wear every day, with " + (A.style === "classic" ? "office clothes or a saree." : "a tee or a kurta."), "Comes in a gift box with a note if you add it."]; }},
    {id:"layered", kind:"necklace", no:["partner-m","man","colleague"], score:function(){ return (A.wears === "necklace" ? 3 : 0) + ({bold:3, fun:2}[A.style] || 0) + ({birthday:1, wedding:1}[A.occ] || 0); },
     cfg:function(){ return {who:"her", type:"Necklace", style:"layered", strands:2, stone:stone(), finish:finish(), len:"45"}; },
     title:function(){ return "A layered necklace, already stacked"; },
     why:function(){ return ["Two strands that sit just right together, so " + pr() + " doesn't have to layer them."]; }},
    {id:"statement", kind:"necklace", no:["partner-m","man","colleague","daughter"], score:function(){ return ({bold:4}[A.style] || 0) + ({wedding:3, anniversary:1}[A.occ] || 0) + (A.wears === "necklace" ? 2 : 0); },
     cfg:function(){ return {who:"her", type:"Necklace", style:"statement", stone:stone(), finish:finish(), len:"45"}; },
     title:function(){ return "A statement fringe necklace"; },
     why:function(){ return ["Made for weddings, sangeets and anyone who likes to be noticed."]; }},
    {id:"chandelier", kind:"earrings", no:["partner-m","man"], score:function(){ return (A.wears === "earrings" ? 4 : 0) + ({bold:2, fun:2}[A.style] || 0) + ({wedding:2, christmas:1}[A.occ] || 0); },
     cfg:function(){ return {who:"her", type:"Earrings", style:"chandelier", stone:stone(), finish:finish()}; },
     title:function(){ return "Chandelier earrings that swing"; },
     why:function(){ return ["Strung bead by bead, and they move every time " + pr() + " turns " + pos() + " head."]; }},
    {id:"drops", kind:"earrings", no:["partner-m","man"], score:function(){ return (A.wears === "earrings" ? 4 : 0) + ({simple:2, classic:2}[A.style] || 0) + ({colleague:1, thanks:1}[A.who] || 0); },
     cfg:function(){ return {who:"her", type:"Earrings", style:"drop", stone:stone(), finish:finish()}; },
     title:function(){ return "Simple drop earrings"; },
     why:function(){ return ["Easy enough for office, pretty enough for a night out."]; }},
    {id:"charm", kind:"bracelet", score:function(){ return 2 + ({simple:2, fun:2}[A.style] || 0) + (A.wears === "bracelet" ? 2 : 0) + ({sister:1, mum:1, friend:1}[A.who] || 0) + ({birthday:1, just:1}[A.occ] || 0); },
     cfg:function(){ var c = CHARM_FOR[A.who] || CHARM_FOR.me; return {who:who(), type:"Bracelet", style:"beads", stone:stone(), finish:finish(), wrist: male() ? "19" : A.who === "daughter" ? "14" : "16", extras:{charm:true}, charm:c[0]}; },
     title:function(){ return (stoneOf_n() + " bracelet with a charm"); },
     why:function(){ var c = CHARM_FOR[A.who] || CHARM_FOR.me; return ["Stone beads with " + c[1] + "."]; }},
    {id:"initials", kind:"bracelet", no:["partner-m","man"], need:function(){ return !!initials(); }, score:function(){ return 2 + ({daughter:3, friend:1, sister:1}[A.who] || 0) + ({fun:2}[A.style] || 0); },
     cfg:function(){ return {who:"her", type:"Bracelet", style:"beads", stone:stone(), finish:finish(), wrist: A.who === "daughter" ? "13" : "16", extras:{letter:true}, vals:{"#ask-letter": initials()}}; },
     title:function(){ return "A bracelet with " + (A.name || "her") + "'s name"; },
     why:function(){ return ["“" + initials() + "” in letter beads, between " + stoneOf_n().toLowerCase() + " beads.", A.who === "daughter" ? "Made to her wrist size, so it fits a child too." : "Personal without being too much."]; }},
    {id:"anklet", kind:"anklet", no:["partner-m","man","colleague","mum"], score:function(){ return ({fun:3}[A.style] || 0) + ({just:1, birthday:1}[A.occ] || 0) + ({sister:1, friend:1, daughter:1}[A.who] || 0); },
     cfg:function(){ return {who:"her", type:"Anklet", style:"beads", stone:stone(), finish:finish()}; },
     title:function(){ return "A beaded anklet with little drops"; },
     why:function(){ return ["Something different from the usual bracelet, and fun with sandals."]; }},
    {id:"set", kind:"set", no:["partner-m","man","colleague","daughter"], score:function(){ return ({wedding:3, anniversary:2, birthday:1}[A.occ] || 0) + ({classic:2}[A.style] || 0) + (A.budget === "2000" || A.budget === "9999" ? 1 : 0); },
     cfg:function(){ return {who:"her", type:"Set", style:"brace-ear", stone:stone(), finish:finish()}; },
     title:function(){ return "A matching bracelet + earrings set"; },
     why:function(){ return ["Two pieces that go together, for a gift that feels complete."]; }},
    {id:"phone", kind:"charm", score:function(){ return ({colleague:4, friend:1}[A.who] || 0) + ({christmas:3, thanks:2}[A.occ] || 0) + (A.budget === "500" ? 2 : 0) + (A.wears === "unsure" ? 2 : 0); },
     cfg:function(){ return {who:who(), type:"Phone charm", style: A.word ? "morse" : "beads", stone:stone(), finish:finish(), vals:{"#morseWord": defaultWord()}}; },
     title:function(){ return "A beaded phone charm"; },
     why:function(){ return ["Useful, cheerful and right for anyone, even if " + pr() + (pr() === "they" ? " don't" : " doesn't") + " wear jewellery."]; }},
    {id:"bag", kind:"charm", score:function(){ return ({colleague:2, mum:1}[A.who] || 0) + ({thanks:2, christmas:1}[A.occ] || 0) + ({classic:1}[A.style] || 0) + (A.wears === "unsure" ? 2 : 0); },
     cfg:function(){ return {who:who(), type:"Bag charm", style:"beads", stone:stone(), finish:finish()}; },
     title:function(){ return "A bag charm"; },
     why:function(){ return ["Clips onto a handbag or keys: a gift that gets seen every day."]; }},
    {id:"him", kind:"bracelet", only:["partner-m","man"], score:function(){ return 3 + (A.wears === "bracelet" ? 2 : 0) + ({simple:2}[A.style] || 0); },
     cfg:function(){ return {who:"him", type:"Bracelet", style:"beads", stone:stone(), finish:finish(), wrist:"19"}; },
     title:function(){ return stoneOf_n() + " beads on a " + (finish() === "black" ? "black cord" : "gold-tone chain"); },
     why:function(){ return ["Understated enough to wear every day, with a watch or on its own."]; }}
  ];
  var stoneOf_n = function(){ var k = stone(); var s = D.stones.filter(function(x){ return x.k === k; })[0]; return s && s.k !== "surprise" ? s.n : "Stone"; };

  /* the three ideas + ready-to-ship pieces for the answers in A (used by the page and, at build time, by the gift pages) */
  function pickIdeas(){
    var max = +A.budget || 9999, min = {"500":0, "1000":500, "2000":1000, "9999":1500}[A.budget] || 0;
    var cands = IDEAS.filter(function(I){
      if (I.only && I.only.indexOf(A.who) < 0) return false;
      if (I.no && I.no.indexOf(A.who) > -1) return false;
      if (I.need && !I.need()) return false;
      return true;
    }).map(function(I, i){
      var made = D.make(I.cfg(), i), s = I.score();
      if (made.price != null && made.price > max) s -= 100;            // over budget: only if nothing else fits
      else if (made.price != null && made.price >= min) s += 1;         // uses the budget they had in mind
      if (made.price == null) s -= 1;
      return {I:I, made:made, s:s};
    }).sort(function(a, b){ return b.s - a.s; });
    // three ideas, not three of the same kind
    var picks = [], kinds = {};
    cands.forEach(function(c){ if (picks.length < 3 && !kinds[c.I.kind]) { picks.push(c); kinds[c.I.kind] = 1; } });
    cands.forEach(function(c){ if (picks.length < 3 && picks.indexOf(c) < 0) picks.push(c); });

    var wantCat = {bracelet:"Bracelet", necklace:"Necklace", earrings:"Earrings"}[A.wears];
    var MEN = ["Custom", "Earth", "Earth & Gold", "Black & Gold", "Deep Blue"];
    var pool = SHOP.filter(function(p){ return p.price > 0 && p.price <= max && p.code !== "CB-B07" && (!male() || (p.cat === "Bracelet" && MEN.indexOf(p.color) > -1)); });
    var colourOk = function(p){ return (SHOP_COLOURS[A.colour] || []).indexOf(p.color) > -1; };
    var rank = function(p){ return (colourOk(p) ? 2 : 0) + (wantCat && p.cat === wantCat ? 2 : 0) + (p.featured ? .5 : 0); };
    var ready = pool.sort(function(a, b){ return rank(b) - rank(a); }).slice(0, 4);
    return {max: max, ready: ready, picks: picks.map(function(c){
      var m = c.made;
      return {id: c.I.id, title: c.I.title(), why: c.I.why().concat([stoneLine(m.stone)]), price: m.price, over: m.price != null && m.price > max,
              svg: m.svg, link: m.link, label: m.label, stone: m.stone.n, finish: m.finish, word: m.word, morse: m.morse};
    })};
  }

  function results(){
    var r = pickIdeas(), max = r.max;
    var forWhom = A.name || (A.who === "me" ? "you" : WHO_NOUN[A.who]);
    var occTxt = {birthday:"birthday", anniversary:"anniversary", rakhi:"Rakhi", wedding:"wedding", valentine:"Valentine's", christmas:"Christmas", thanks:"thank-you", just:""}[A.occ] || "";
    var html = '<div class="gf-head"><span class="eyebrow">Picked for ' + esc(forWhom) + '</span><h2>Here\'s what we\'d make' + esc(occPhrase()) + '</h2>' +
      '<p class="muted">Each one is made by hand by Drishty. Tap “Order this” and set the word and size in the cart, or change anything you like first.</p></div><div class="gf-ideas">';
    r.picks.forEach(function(c, i){
      var I = {title: function(){ return c.title; }, why: function(){ return c.why; }}, m = {price: c.price, svg: c.svg, link: c.link, label: c.label, stone: {n: c.stone}, finish: c.finish, word: c.word, morse: c.morse}, over = c.over;
      var ship = m.price == null ? "" : m.price > D.ship.free_above ? "Free shipping" : "+ " + rupee(D.ship.fee) + " shipping, or free pickup";
      var msg = "Hi Colorblot! I used the gift finder on your website and have a question about this:\n• " + I.title() + "\n• " + m.label + ", " + m.stone.n + ", " + m.finish +
        (m.word ? "\n• Word: " + m.word + " = " + m.morse : "") + "\n• Price shown: " + (m.price == null ? "please quote" : rupee(m.price)) +
        "\n\nIt's for " + forWhom + (occTxt ? " (" + occTxt + ")" : "") + ".\nSee the design: " + location.origin + DESIGNER_ABS + m.link;
      html += '<article class="gf-idea' + (i === 0 ? " top" : "") + '">' + (i === 0 ? '<span class="gf-badge">Our top pick</span>' : "") +
        '<div class="gf-pic">' + m.svg + '</div><div class="gf-body"><h3>' + esc(I.title()) + '</h3>' +
        '<div class="gf-price">' + (m.price == null ? "Quoted on WhatsApp" : rupee(m.price)) + (ship ? ' <small>' + ship + '</small>' : "") + (over ? ' <small class="over">a little over your budget</small>' : "") + '</div>' +
        '<ul class="gf-why"><li>' + I.why().map(esc).join("</li><li>") + '</li></ul>' +
        '<div class="cta">' + (m.price == null ? "" : '<a class="btn btn-primary" data-cart="' + esc(JSON.stringify({k: "design", link: m.link, title: I.title()})) + '" data-cart-go href="' + esc(window.CB_CART_URL || "/cart/") + '">Order this</a>') +
        '<a class="btn btn-ghost" href="' + esc(DESIGNER + m.link) + '">Change something</a></div>' +
        '<p class="mo-help"><a class="mo-ask" data-wa="' + esc(msg) + '" data-wa-kind="gift-finder" href="#" target="_blank" rel="noopener">' + WAICON + 'Ask a question</a></p></div></article>';
    });
    html += '</div>';

    // ready to ship from the shop
    var ready = r.ready;
    if (ready.length) html += '<div class="gf-head" style="margin-top:2.5rem"><span class="eyebrow">Need it sooner?</span><h2>Ready to ship from the shop</h2>' +
      '<p class="muted">Already made, so these go out within 2 days.</p></div><div class="grid gf-ready">' + ready.map(function(p){
        return '<article class="card"><a href="' + esc(p.path) + '" style="color:inherit;text-decoration:none"><div class="ph"><img loading="lazy" src="' + esc(p.thumb) + '" alt="' + esc(p.title) + ' by Colorblot" width="600" height="600"></div>' +
          '<div class="body"><h3>' + esc(p.title) + '</h3><div class="pr">' + rupee(p.price) + '</div></div></a></article>';
      }).join("") + '</div>';

    var help = "Hi Colorblot! I'm looking for a gift and could use your help.\n• For: " + (WHO.filter(function(w){ return w[0] === A.who; })[0] || ["", "someone"])[1] + (A.name ? " (" + A.name + ")" : "") +
      (occTxt ? "\n• Occasion: " + occTxt : "") + "\n• Budget: " + ({"500":"under ₹500", "1000":"₹500–1,000", "2000":"₹1,000–2,000", "9999":"flexible"}[A.budget] || "—") +
      "\n• Style: " + (A.style || "—") + "\n• Colour: " + (A.colour || "—") + "\n• Wears: " + (A.wears || "—") + (A.word ? "\n• A word to include: " + A.word : "") + (A.month ? "\n• Birth month: " + D.months[+A.month-1] : "") +
      "\n\nWhat would you suggest?";
    html += '<div class="gf-help"><div><h2>Still not sure?</h2><p class="muted">Send your answers to Drishty and she\'ll suggest something herself, usually within a few hours.</p></div>' +
      '<div class="cta"><a class="btn btn-wa" data-wa="' + esc(help) + '" data-wa-kind="gift-finder-help" href="#" target="_blank" rel="noopener">' + WAICON + 'Ask Drishty</a>' +
      '<button type="button" class="btn btn-ghost" id="gfAgain">Start again</button></div></div>';
    var inline = $("#gfQuiz").hasAttribute("data-inline");   // home page: the quiz card stays in the hero
    $("#gfProgress").innerHTML = ""; $("#gfBack").hidden = true;
    if (inline) $("#gfStep").innerHTML = '<h2>Your ideas are ready</h2><p class="muted">Three pieces picked for ' + esc(forWhom) + ', just below.</p><div class="cta" style="margin-top:1rem"><a class="btn btn-primary" href="#gfResults">See my ideas ↓</a><button type="button" class="btn btn-ghost" id="gfAgainTop">Start again</button></div>';
    else { $("#gfStep").innerHTML = ""; $("#gfQuiz").hidden = true; }
    $("#gfResults").innerHTML = html; $("#gfResults").hidden = false;
    var again = function(){ step = 0; $("#gfResults").hidden = true; $("#gfQuiz").hidden = false; show(); window.scrollTo({top: $("#gfTop").offsetTop - 20, behavior: "smooth"}); };
    $("#gfAgain").onclick = again; if ($("#gfAgainTop")) $("#gfAgainTop").onclick = again;
    var tgt = inline ? $("#gfResults") : $("#gfTop"); window.scrollTo({top: window.scrollY + tgt.getBoundingClientRect().top - 80, behavior: "smooth"});
  }
  function occPhrase(){
    var p = A.who === "me" ? "your " : pos() + " ";
    return {birthday:" for " + p + "birthday", anniversary:" for your anniversary", rakhi:" for Rakhi", wedding:" for the wedding", valentine:" for Valentine's",
            christmas:" for Christmas", thanks:" to say thank you", just:""}[A.occ] || "";
  }
  var DESIGNER_ABS = new URL(DESIGNER, location.href).pathname;
  if (window.CB_FINDER_EXPORT) {   // build time: the gift pages use the same picks
    window.CBFinder = {pick: function(ans){ A = {who:"", occ:"", budget:"", style:"", colour:"", wears:"", name:"", word:"", month:""}; Object.keys(ans).forEach(function(k){ A[k] = ans[k]; }); return pickIdeas(); }};
    return;
  }
  var qw = new URLSearchParams(location.search).get("who");   // a gift page can open the finder with the first answer filled in
  if (qw && WHO.some(function(w){ return w[0] === qw; })) { A.who = qw; step = 1; }
  show();
})();
