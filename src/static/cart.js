/* Colorblot — /cart/: everything the buyer picked, their details, and payment by UPI. No WhatsApp needed to order.
   Data written by build.py:
     window.CB_CART  {items: {code: {t, p, img, path, size?, kinds?, ask?}}, wraps: [[key, label, price, question]], url of the designer,
                      rush: the price of making and sending the whole order faster, charged once per order}
     window.CB_PAY   UPI ID and name, QR script, Web3Forms key
     window.CB_SHIP  shipping fee, free-above amount, pickup
   The items themselves are in localStorage (site.js, window.CBCart). Designs are drawn and priced by design.js (headless).
   Payment is a plain upi:// link to the UPI ID in site.json, no gateway: phones get a button that opens their UPI app,
   computers get a QR code. The order ref goes in the payment note. We are emailed when someone starts paying and again
   when they tap "I've paid"; the thank-you only shows once that second email has been accepted.
   Name, address and order ref stay in sessionStorage, because phones may reload this page on the way back from the UPI app. */
(function(){
  "use strict";
  var $ = function(s, r){ return (r || document).querySelector(s); };
  var $$ = function(s, r){ return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var C = window.CB_CART, PAY = window.CB_PAY || {}, SHIP = window.CB_SHIP, D = window.CBDesign, Cart = window.CBCart;
  if (!C || !Cart || !$("#cartItems")) return;
  var rupee = function(n){ return "₹" + Math.round(n).toLocaleString("en-IN"); };
  var esc = function(s){ return String(s == null ? "" : s).replace(/[&<>"']/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]; }); };
  var ses = {
    get: function(k){ try { return JSON.parse(sessionStorage.getItem(k)); } catch (e) { return null; } },
    set: function(k, v){ try { if (v === null) sessionStorage.removeItem(k); else sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  };
  var LENGTHS = [["40","Choker, 40 cm"],["45","Princess, 45 cm"],["55","Matinee, 55 cm"],["70","Long, 70 cm"]];
  var MAX = 10;

  /* ---------- items ---------- */
  var items = Cart.items().filter(function(x){ return x.k === "design" ? !!(D && D.open(String(x.link || ""), {}, 0)) : !!C.items[x.code]; });
  if (items.length !== Cart.items().length) Cart.save(items);
  function save(){ Cart.save(items); }
  /* Rush is one choice for the whole order. A design saved with Rush switches it on here and loses its own charge, so nobody
     pays twice. Kept in localStorage beside the items, so it is still there when the buyer comes back another day. */
  var rush = false;
  try { rush = localStorage.getItem("cb_rush") === "1"; } catch (e) {}
  function setRush(on){ rush = !!on; try { if (rush) localStorage.setItem("cb_rush", "1"); else localStorage.removeItem("cb_rush"); } catch (e) {} }
  items.forEach(function(x){
    if (x.k !== "design") return;
    var m = D.open(x.link, {}, 0);
    if (m.rush) { x.link = m.link; setRush(true); save(); }
  });
  function wrapOf(x){ return C.wraps.filter(function(w){ return w[0] === x.wrap; })[0] || null; }

  /* price, name, drawing and details of one item, always worked out fresh */
  function view(x, i){
    var wrap, v, qty = Math.min(MAX, Math.max(1, Math.floor(+x.qty) || 1));
    if (x.k === "design") {
      var m = D.open(x.link, {words: x.words, wrist: x.wrist, wrist2: x.wrist2, ankle: x.ankle, len: x.len, wrap: x.wrap}, i);
      wrap = C.wraps.filter(function(w){ return w[0] === m.edit.wrap; })[0] || null;
      v = {title: x.title || m.label, sub: m.label, pic: m.svg, each: m.price, edit: m.edit, wrap: wrap, link: m.link,
           rows: m.rows.filter(function(r){ return r[0] !== "Piece"; })};
      if (m.edit.words.some(function(w, j){ return !w && j === 0; })) v.need = ["Add the word for your " + v.title + ".", "words"];
    } else {
      var p = C.items[x.code], kind = p.kinds && (p.kinds.filter(function(k){ return k[0] === x.kind; })[0] || null);
      wrap = wrapOf(x);
      v = {title: p.t, sub: x.code, img: p.img, path: p.path, each: (kind ? kind[1] : p.p) + (wrap ? wrap[2] : 0), wrap: wrap, rows: [["Code", x.code]]};
      if (p.size) { v.rows.push(["Wrist size", x.wrist === "ask" ? "Not sure yet, ask the buyer" : x.wrist ? x.wrist + " cm" : "—"]); if (!x.wrist) v.need = ["Choose the wrist size for " + p.t + ".", "wrist"]; }
      if (p.kinds) { v.rows.push(["Flower", kind ? kind[0] : "—"]); if (!kind) v.need = ["Choose which flower you'd like.", "kind"]; }
      if (wrap) v.rows.push(["Extras", wrap[1]]);
    }
    v.qty = qty; v.total = v.each * qty;
    if (v.wrap && x.gift) v.rows.push([v.wrap[0] === "telegram" ? "Telegram" : "Gift note", x.gift]);
    if (x.note) v.rows.push(["Note", x.note]);
    return v;
  }

  function options(list, cur){ return list.map(function(o){ return '<option value="' + esc(o[0]) + '"' + (String(o[0]) === String(cur || "") ? " selected" : "") + '>' + esc(o[1]) + '</option>'; }).join(""); }
  var range = function(a, b){ var r = []; for (var n = a; n <= b; n++) r.push([n, n + " cm"]); return r; };
  function select(f, label, list, cur){ return '<label class="sz"><span>' + esc(label) + '</span><select data-f="' + f + '">' + options(list, cur) + '</select></label>'; }
  function text(f, label, cur, max, ph){ return '<label class="sz"><span>' + esc(label) + '</span><input type="text" data-f="' + f + '" maxlength="' + max + '" value="' + esc(cur) + '" placeholder="' + esc(ph || "") + '" autocomplete="off"></label>'; }

  function itemHTML(x, i){
    var v = view(x, i), f = "", p = C.items[x.code], e = v.edit;
    if (e) {
      e.words.forEach(function(w, j){ f += text("word" + j, e.names[j] ? e.names[j] + (/strand/.test(e.names[j]) ? "" : " word") : "Word, name or date", w, 12, j ? "Leave empty for the same word" : "e.g. LOVE"); });
      if (e.wrist.length === 2) f += select("wrist", e.names[0] ? e.names[0] + " wrist" : "First wrist", range(11, 21), e.wrist[0]) + select("wrist2", e.names[1] ? e.names[1] + " wrist" : "Second wrist", range(11, 21), e.wrist[1]);
      else if (e.wrist.length) f += select("wrist", "Wrist size", range(11, 21), e.wrist[0]);
      if (e.ankle) f += select("ankle", "Ankle size", range(19, 28), e.ankle);
    } else {
      if (p.size) f += select("wrist", "Wrist size", [["", "Choose…"]].concat(range(11, 21), [["ask", "Not sure, ask me"]]), x.wrist);
      if (p.kinds) f += select("kind", "Which flower?", [["", "Choose…"]].concat(p.kinds.map(function(k){ return [k[0], k[0] + ", " + rupee(k[1])]; })), x.kind);
    }
    f += select("wrap", "Gift wrap", [["", "No, thanks"]].concat(C.wraps.map(function(w){ return [w[0], w[1] + ", +" + rupee(w[2])]; })), v.wrap ? v.wrap[0] : "");
    f += '<div class="ci-wide" data-gift' + (v.wrap ? "" : " hidden") + '>' + text("gift", v.wrap ? v.wrap[3] : "Your message", x.gift, 120) + '</div>';
    f += '<div class="ci-wide">' + text("note", p && p.ask ? p.ask : "Note for this piece (optional)", x.note, 240, p && p.ask ? "" : "Colours, a date, anything we should know") + '</div>';
    return '<article class="ci" data-id="' + esc(x.id) + '"><div class="ci-pic">' + (v.pic ? v.pic : '<img src="' + esc(v.img) + '" alt="" width="300" height="300">') + '</div>' +
      '<div class="ci-body"><div class="ci-head"><div><h2>' + (v.path ? '<a href="' + esc(v.path) + '">' + esc(v.title) + '</a>' : esc(v.title)) + '</h2><p class="muted" data-sub></p></div><b class="ci-price" data-price></b></div>' +
      '<div class="ci-fields">' + f + '</div>' +
      ((e ? e.wrist.length : p.size) ? '<p class="hint-line">Not sure of the size? Most women are 15–17 cm, most men 18–20 cm, kids 11–14 cm.' + (e ? "" : " Or pick “Not sure” and we’ll message you before we make it.") + '</p>' : "") +
      '<div class="ci-foot"><span class="qty"><button type="button" data-q="-1" aria-label="One fewer">−</button><output aria-label="Quantity"></output><button type="button" data-q="1" aria-label="One more">+</button></span>' +
      (e ? '<a class="ci-link" data-change href="#">Change the design</a>' : "") + '<button type="button" class="ci-link" data-remove>Remove</button></div></div></article>';
  }
  /* after a change: redraw the picture, price and details, but leave the boxes alone so typing isn't interrupted */
  function refresh(el, x, i){
    var v = view(x, i);
    if (v.pic) $(".ci-pic", el).innerHTML = v.pic;
    $("[data-price]", el).textContent = rupee(v.total);
    $("[data-sub]", el).textContent = v.edit ? v.rows.filter(function(r){ return /^(Stones?|Finish|Clasp|Style)$/.test(r[0]); }).map(function(r){ return r[1]; }).join(" · ") : v.sub;
    $("output", el).textContent = v.qty;
    $('[data-q="-1"]', el).disabled = v.qty <= 1; $('[data-q="1"]', el).disabled = v.qty >= MAX;
    var g = $("[data-gift]", el); g.hidden = !v.wrap; if (v.wrap) $("span", g).textContent = v.wrap[3];
    var ch = $("[data-change]", el); if (ch) ch.href = C.designer + v.link + "&edit=" + encodeURIComponent(x.id);
  }
  function draw(){
    $("#cartItems").innerHTML = items.map(itemHTML).join("");
    $$(".ci").forEach(function(el, i){ refresh(el, items[i], i); });
    totals();
  }
  function itemAt(node){ var el = node.closest(".ci"), i = $$(".ci").indexOf(el); return {el: el, i: i, x: items[i]}; }
  function onField(e){
    var f = e.target.getAttribute("data-f"); if (!f) return;
    var at = itemAt(e.target), x = at.x, val = e.target.value;
    if (/^word/.test(f)) {
      if (!x.words) x.words = view(x, at.i).edit.words.slice();
      x.words[+f.slice(4)] = val;
    } else x[f] = val;
    save(); refresh(at.el, x, at.i); totals();
  }
  $("#cartItems").addEventListener("input", onField);
  $("#cartItems").addEventListener("change", onField);
  $("#cartItems").addEventListener("click", function(e){
    var q = e.target.closest("[data-q]"), rm = e.target.closest("[data-remove]"); if (!q && !rm) return;
    var at = itemAt(e.target);
    if (rm) { items.splice(at.i, 1); save(); draw(); return; }
    at.x.qty = Math.min(MAX, Math.max(1, (+at.x.qty || 1) + (+q.getAttribute("data-q"))));
    save(); refresh(at.el, at.x, at.i); totals();
  });

  /* ---------- the buyer ---------- */
  var FIELDS = ["cName", "cPhone", "cAddr", "cCity", "cPin", "cRecip", "cBy", "cOcc", "cNote"];
  var state = ses.get("cb_checkout") || {};
  state.f = state.f || {};
  FIELDS.forEach(function(id){ if (state.f[id]) $("#" + id).value = state.f[id]; });
  $("#cMore").open = !!(state.f.cOcc || state.f.cBy || state.f.cNote);
  if (!state.deliv) state.deliv = "ship";
  if (!state.ref) state.ref = newRef();
  function newRef(){
    var n = new Date(), p = function(x){ return (x < 10 ? "0" : "") + x; }, A = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789", r = "";
    for (var i = 0; i < 4; i++) r += A.charAt(Math.floor(Math.random() * A.length));
    return "CB" + p(n.getDate()) + p(n.getMonth() + 1) + r;
  }
  function keep(){ FIELDS.forEach(function(id){ state.f[id] = $("#" + id).value; }); ses.set("cb_checkout", state); }
  var val = function(id){ return $("#" + id).value.trim(); };
  var phone = function(){ return val("cPhone").replace(/\D/g, "").replace(/^(91|0)(?=\d{10}$)/, ""); };
  var min = new Date(); min.setDate(min.getDate() + 3); $("#cBy").min = min.toISOString().slice(0, 10);

  function sum(){
    var goods = items.reduce(function(a, x, i){ return a + view(x, i).total; }, 0);
    var ship = state.deliv === "pickup" || goods > SHIP.free_above ? 0 : SHIP.fee;
    var fast = rush ? C.rush : 0;   /* doesn't count towards free shipping: faster shipping costs us more, not less */
    return {goods: goods, rush: fast, ship: ship, total: goods + fast + ship};
  }
  /* the first thing still missing: [message, element to go to] */
  function missing(){
    for (var i = 0; i < items.length; i++) {
      var n = view(items[i], i).need;
      if (n) return [n[0], $('[data-f="' + (n[1] === "words" ? "word0" : n[1]) + '"]', $$(".ci")[i])];
    }
    if (!val("cName")) return ["Add your name.", $("#cName")];
    if (!/^[6-9]\d{9}$/.test(phone())) return ["Add your 10-digit mobile number so we can reach you about your order.", $("#cPhone")];
    if (state.deliv === "ship") {
      if (val("cAddr").length < 10) return ["Add the delivery address: house or flat, street and area.", $("#cAddr")];
      if (val("cCity").length < 2) return ["Add the city.", $("#cCity")];
      if (!/^[1-9]\d{5}$/.test(val("cPin"))) return ["Add the 6-digit pincode.", $("#cPin")];
    }
    return null;
  }

  /* ---------- the order in words, for the email and for WhatsApp questions ---------- */
  function lines(){
    return items.map(function(x, i){
      var v = view(x, i);
      return (i + 1) + ". " + v.title + (v.qty > 1 ? " × " + v.qty : "") + ", " + rupee(v.total) + "\n" + v.rows.map(function(r){ return "   " + r[0] + ": " + r[1]; }).join("\n") +
        (v.link ? "\n   See it: " + location.origin + "/design-your-piece/" + v.link : "\n   See it: " + location.origin + "/" + C.items[x.code].path.replace(/^\//, ""));
    }).join("\n\n");
  }
  function mailFields(s){
    var by = val("cBy");
    return [["Order ref", state.ref], ["Total", rupee(s.total) + " (" + rupee(s.goods) + (s.rush ? " + " + rupee(s.rush) + " rush" : "") + " + " + (s.ship ? rupee(s.ship) + " shipping" : state.deliv === "pickup" ? "pickup" : "free shipping") + ")"],
      ["Speed", rush ? "RUSH: make within 48 hours" + (state.deliv === "pickup" ? "" : ", send it the faster way") : "No rush"],
      ["Name", val("cName")], ["WhatsApp", "+91" + phone() + "  https://wa.me/91" + phone()],
      ["Deliver to", state.deliv === "pickup" ? "Pickup in Bellandur" : [val("cAddr").replace(/\s*\n\s*/g, ", "), val("cCity"), val("cPin")].join(", ")],
      ["Recipient", state.deliv === "ship" && val("cRecip") || "—"], ["Occasion", val("cOcc") || "—"],
      ["Needed by", by ? new Date(by + "T12:00:00").toLocaleDateString("en-IN", {day: "numeric", month: "short", year: "numeric"}) : "—"],
      ["Note", val("cNote") || "—"], ["Order", lines()]];
  }

  /* ---------- totals and payment ---------- */
  var PHONE = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && /Macintosh/.test(navigator.userAgent));
  var showQr = !PHONE, qrFor = "", qrLoading = false, sending = false;
  function upiLink(total){
    return "upi://pay?pa=" + encodeURIComponent(PAY.upi).replace("%40", "@") + "&pn=" + encodeURIComponent(PAY.name || "Colorblot") + "&am=" + total.toFixed(2) + "&cu=INR&tn=" + encodeURIComponent("Colorblot " + state.ref);
  }
  function drawQr(link){
    if (qrFor === link) return;
    if (!window.qrcode) {
      if (!qrLoading) { qrLoading = true; var sc = document.createElement("script"); sc.src = PAY.qr; sc.onload = function(){ qrLoading = false; totals(); }; sc.onerror = function(){ qrLoading = false; }; document.head.appendChild(sc); }
      return;
    }
    var q = window.qrcode(0, "M"); q.addData(link); q.make();
    $("#upiQr").innerHTML = q.createSvgTag({cellSize: 4, margin: 2, scalable: true}); qrFor = link;
  }
  function totals(){
    var has = items.length > 0, s = sum();
    $("#cartFull").hidden = !has; $("#cartEmpty").hidden = has || !!done;
    if (!has) { state.open = false; setRush(false); keep(); return; }
    $("#sumItems").textContent = rupee(s.goods);
    $("#sumShip").textContent = state.deliv === "pickup" ? "Free (pickup)" : s.ship ? rupee(s.ship) : "Free";
    $("#sumTotal").textContent = rupee(s.total);
    $("#sumRushRow").hidden = !s.rush; $("#sumRush").textContent = rupee(s.rush);
    $$("[data-rush]").forEach(function(b){ b.setAttribute("aria-pressed", String((b.getAttribute("data-rush") === "1") === rush)); });
    $("#sumNote").textContent = s.ship ? "Free shipping on orders above " + rupee(SHIP.free_above) + (s.rush ? ", not counting Rush." : ".") : "";
    $$("[data-deliv]").forEach(function(b){ b.setAttribute("aria-pressed", String(b.getAttribute("data-deliv") === state.deliv)); });
    $("#addrWrap").hidden = state.deliv !== "ship";
    /* the payment step closes if a detail goes missing or the total changes, so nobody pays an old amount */
    var need = missing();
    if (state.open && (need || state.openFor !== s.total)) state.open = false;
    if (!need) $("#payNeed").hidden = true;
    $("#payBtn").textContent = "Pay " + rupee(s.total) + " by UPI";
    $("#payBtn").hidden = !!state.open; $("#payBox").hidden = !state.open;
    if (state.open) {
      var link = upiLink(s.total);
      $("#payAmt").textContent = $("#payAmt2").textContent = rupee(s.total); $("#payRef").textContent = $("#payRef2").textContent = state.ref;
      $("#upiApp").href = link; $("#upiApp").textContent = "Pay " + rupee(s.total) + " in my UPI app"; $("#upiApp").hidden = !PHONE;
      $("#qrToggle").hidden = !PHONE || showQr; $("#upiQrWrap").hidden = !showQr;
      if (showQr) drawQr(link);
    }
    $("#cartAsk").setAttribute("data-wa", "Hi Colorblot! I have a question about my cart.\n\nMy question: \n\n" + lines());
    $("#paidWa").setAttribute("data-wa", "Hi Colorblot! I've paid " + rupee(s.total) + " by UPI.\n\n" + mailFields(s).map(function(f){ return f[0] + ": " + (f[0] === "Order" ? "\n" : "") + f[1]; }).join("\n"));
    keep();
  }
  $("#checkout").addEventListener("input", totals);
  $("#checkout").addEventListener("change", totals);
  $("#checkout").addEventListener("submit", function(e){ e.preventDefault(); });
  $$("[data-deliv]").forEach(function(b){ b.addEventListener("click", function(){ state.deliv = b.getAttribute("data-deliv"); totals(); }); });
  $$("[data-rush]").forEach(function(b){ b.addEventListener("click", function(){ setRush(b.getAttribute("data-rush") === "1"); totals(); }); });
  $("#payBtn").addEventListener("click", function(){
    var need = missing(), s = sum();
    if (need) {
      $("#payNeed").textContent = need[0]; $("#payNeed").hidden = false;
      if (need[1]) { need[1].focus({preventScroll: true}); need[1].scrollIntoView({block: "center", behavior: "smooth"}); }
      return;
    }
    state.open = true; state.openFor = s.total; totals();
    $("#payBox").scrollIntoView({block: "nearest", behavior: "smooth"});
    if (state.told !== state.ref + s.total) {
      state.told = state.ref + s.total; keep();
      window.cbMail(PAY.alert_key, (rush ? "RUSH · " : "") + "Started paying · " + rupee(s.total) + " · " + val("cName"), mailFields(s)).catch(function(){});
    }
  });
  $("#qrToggle").addEventListener("click", function(){ showQr = true; totals(); });
  /* the UPI app takes over the screen when it opens. If this page is still in front after a moment, say what to do instead. */
  $("#upiApp").addEventListener("click", function(){ setTimeout(function(){ if (!document.hidden) $("#upiStuck").hidden = false; }, 2500); });
  document.addEventListener("visibilitychange", function(){ if (document.hidden) $("#upiStuck").hidden = true; });
  function copyOld(t){   /* for in-app browsers without the clipboard API */
    var a = document.createElement("textarea"), ok = false; a.value = t; a.style.cssText = "position:fixed;top:0;opacity:0"; a.readOnly = true;
    document.body.appendChild(a); a.select(); a.setSelectionRange(0, t.length);
    try { ok = document.execCommand("copy"); } catch (e) {}
    a.remove(); return ok;
  }
  $$("[data-copy]").forEach(function(b){
    b.addEventListener("click", function(){
      var t = b.getAttribute("data-copy") === "upi" ? PAY.upi : String(sum().total), old = b.textContent;
      var show = function(m){ b.textContent = m; setTimeout(function(){ b.textContent = old; }, 1500); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(function(){ show("Copied"); }, function(){ show(copyOld(t) ? "Copied" : "Couldn't copy"); });
      else show(copyOld(t) ? "Copied" : "Couldn't copy");
    });
  });

  /* ---------- "I've paid": the order reaches us by email, then the thank-you ---------- */
  var done = ses.get("cb_done");
  $("#paidBtn").addEventListener("click", function(){
    if (sending) return;
    var s = sum(), utr = val("cUtr").slice(0, 40);
    sending = true; $("#paidBtn").disabled = true; $("#paidBtn").textContent = "Sending your order…"; $("#paidFail").hidden = true;
    var fields = mailFields(s); fields.splice(1, 0, ["UPI reference", utr || "—"]);
    window.cbMail(PAY.alert_key, (rush ? "RUSH · " : "") + "PAID ORDER (check UPI for " + state.ref + ") · " + rupee(s.total) + " · " + val("cName"), fields).then(function(){
      done = {ref: state.ref, total: s.total, name: val("cName"), phone: phone(), pickup: state.deliv === "pickup", rush: rush,
              items: items.map(function(x, i){ var v = view(x, i); return v.title + (v.qty > 1 ? " × " + v.qty : ""); })};
      ses.set("cb_done", done);
      items = []; save();
      state = {f: state.f, deliv: state.deliv, ref: newRef()}; $("#cUtr").value = "";
      draw(); thanks(); window.scrollTo(0, 0);
    }, function(){ $("#paidFail").hidden = false; }).then(function(){ sending = false; $("#paidBtn").disabled = false; $("#paidBtn").textContent = "I've paid, place my order"; });
  });
  function thanks(){
    if (!done) return;
    $("#cartHead").hidden = true; $("#cartDone").hidden = false; $("#cartEmpty").hidden = true;
    $("#doneName").textContent = "Thank you, " + done.name.split(" ")[0] + ". We have your order.";
    $("#doneRef").textContent = done.ref; $("#doneTotal").textContent = rupee(done.total); $("#doneItems").textContent = done.items.join(", ") + (done.rush ? " (Rush)" : "");
    $("#doneNext").textContent = "We'll check the payment and message you on +91 " + done.phone + " with your " + (done.pickup ? "pickup" : "dispatch") + " date. You don't need to send anything else.";
    $("#doneAsk").setAttribute("data-wa", "Hi Colorblot! I have a question about my order " + done.ref + ": ");
  }
  if (done && items.length) { done = null; ses.set("cb_done", null); }   /* they have started another order */
  draw(); thanks();
})();
