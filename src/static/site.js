/* Colorblot — small progressive enhancements. The site works without this file;
   it adds: (1) where-they-came-from attribution, (2) cart, (3) shortlist, (4) product gallery thumbs, (5) the order bar on phones. */
(function(){
  "use strict";
  var WA = document.documentElement.getAttribute("data-wa") || "";
  var $ = function(s,r){return (r||document).querySelector(s)};
  var $$ = function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
  var store = {
    get:function(k,d){try{var v=localStorage.getItem(k);return v===null?d:JSON.parse(v)}catch(e){return d}},
    set:function(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}
  };

  /* ---------- 1. Where did this visitor come from? ----------
     We remember where a visitor first came from (first touch, kept 60 days) and tag every
     WhatsApp message and order alert with it, e.g. "(via colorblot.store · ChatGPT)" or
     "(via colorblot.store · Pinterest)". Sources come from ?utm_source= / ?ref= first, then
     the referrer. A later visit from an AI assistant replaces a plain "Direct" first touch, and a click on an
     ad we paid for (e.g. "Google ad") replaces any of them. */
  var SOURCES = [
    [/chatgpt\.com|chat\.openai\.com|openai/i, "ChatGPT", 1],
    [/perplexity/i, "Perplexity", 1],
    [/claude\.ai|anthropic/i, "Claude", 1],
    [/gemini\.google|bard\.google/i, "Gemini", 1],
    [/copilot\.microsoft|bing\.com\/chat|copilot/i, "Copilot", 1],
    [/meta\.ai/i, "Meta AI", 1],
    [/grok|x\.ai/i, "Grok", 1],
    [/deepseek/i, "DeepSeek", 1],
    [/instagram|^ig$|l\.instagram/i, "Instagram"],
    [/facebook|fb\.com|^fb$/i, "Facebook"],
    [/pinterest|pin\.it/i, "Pinterest"],
    [/whatsapp|wa\.me/i, "WhatsApp"],
    [/justdial/i, "Justdial"],
    [/reddit/i, "Reddit"],
    [/quora/i, "Quora"],
    [/youtube|youtu\.be/i, "YouTube"],
    [/linkedin|lnkd\.in/i, "LinkedIn"],
    [/google|g\.page|goo\.gl/i, "Google"],
    [/bing\.com/i, "Bing"],
    [/duckduckgo/i, "DuckDuckGo"],
    [/lbb\.in/i, "LBB"],
    [/curlytales/i, "Curly Tales"],
    [/thebetterindia/i, "The Better India"],
    [/homegrown/i, "Homegrown"]
  ];
  /* A paid click says so in its address: Google adds gclid / gbraid / wbraid, and our ads carry utm_medium=cpc.
     Free Google listings add srsltid instead, so they stay plain "Google". */
  function paidClick(){
    var p = new URLSearchParams(location.search);
    var g = p.get("gclid") || p.get("gbraid") || p.get("wbraid");
    if (!g && !/^(cpc|ppc|paid.*)$/i.test(p.get("utm_medium")||"")) return null;
    var hay = p.get("utm_source") || "", name = g ? "Google" : hay.trim().slice(0,30) || "Unknown";
    if (!g) for (var i=0;i<SOURCES.length;i++){ if (SOURCES[i][0].test(hay)) { name = SOURCES[i][1]; break; } }
    return {s: name + " ad", k: (p.get("utm_term")||"").replace(/[^\w\s-]/g,"").trim().slice(0,60)};
  }
  function detect(){
    var paid = paidClick();
    if (paid) return {s:paid.s, k:paid.k, ai:false, paid:true};
    var p = new URLSearchParams(location.search);
    var tagged = (p.get("utm_source")||"") + " " + (p.get("ref")||"");
    var ref = document.referrer || "";
    if (ref && ref.indexOf(location.host) > -1) ref = "";   /* moving between our own pages */
    var hay = tagged + " " + ref;
    for (var i=0;i<SOURCES.length;i++){ if (SOURCES[i][0].test(hay)) return {s:SOURCES[i][1], ai:!!SOURCES[i][2]}; }
    if (tagged.trim()) return {s:tagged.trim().slice(0,30), ai:false};
    if (ref){ try { return {s:new URL(ref).hostname.replace(/^www\./,""), ai:false}; } catch(e){} }
    /* the Instagram and Facebook apps often send no referrer, but their built-in browsers name themselves */
    var ua = navigator.userAgent || "";
    if (/Instagram/.test(ua)) return {s:"Instagram", ai:false};
    if (/FBAN|FBAV/.test(ua)) return {s:"Facebook", ai:false};
    return {s:"Direct", ai:false};
  }
  var src = store.get("cb_src", null);
  if (src && Date.now() - src.t > 60*864e5) src = null;
  var now = detect();
  if (now.paid){   /* an ad we paid for always wins, and keeps a note of how they first found us */
    var first = src ? (src.paid ? src.first : src.s) : "";
    src = {s:now.s, k:now.k, ai:false, paid:true, first:first || "", t:Date.now(), page:location.pathname}; store.set("cb_src", src);
  } else if (!src || (src.s === "Direct" && now.s !== "Direct") || (now.ai && !src.ai && !src.paid)){
    src = {s:now.s, ai:now.ai, t:Date.now(), page:location.pathname}; store.set("cb_src", src);
  }
  if (now.s !== "Direct") count((now.ai ? "ai-visit/" : "visit-from/") + now.s.toLowerCase().replace(/\s+/g,"-"), "Came from " + now.s);
  window.cbSource = function(){ return src ? src.s + " (" + (src.k ? "keyword: " + src.k + ", " : "") + "landed on " + src.page + (src.first ? ", first came from " + src.first : "") + ")" : "Direct"; };

  function tag(){ return "\n\n(via colorblot.store" + (src && src.s !== "Direct" ? " · " + src.s : "") + ")"; }
  function waHref(msg){ return "https://wa.me/" + WA + "?text=" + encodeURIComponent(msg + tag()); }

  document.addEventListener("click", function(e){
    var a = e.target.closest && e.target.closest("a[data-wa]");
    if (!a) return;
    a.href = waHref(a.getAttribute("data-wa"));
    count("whatsapp/" + (a.getAttribute("data-wa-kind") || "general") + (src && src.s !== "Direct" ? "/" + src.s.toLowerCase().replace(/\s+/g,"-") : ""), "WhatsApp click");
  }, true);

  /* analytics: GoatCounter if configured (free, cookie-less). Safe no-op otherwise. */
  function count(path, title){
    var tries = 0;
    (function go(){
      if (window.goatcounter && window.goatcounter.count){
        window.goatcounter.count({path: path, title: title, event: true});
      } else if (++tries < 20) { setTimeout(go, 300); }
    })();
  }

  /* email us (Web3Forms, key in site.json). Resolves only once the email has been accepted, rejects otherwise. */
  window.cbMail = function(key, subject, fields){
    if (!key) return Promise.reject(new Error("no key"));
    var f = new FormData();
    f.append("access_key", key); f.append("subject", "Colorblot · " + subject); f.append("from_name", "colorblot.store");
    fields.concat([["Came from", window.cbSource()]]).forEach(function(x){ f.append(x[0], x[1]); });
    return fetch("https://api.web3forms.com/submit", {method: "POST", body: f, keepalive: true}).then(function(r){ if (!r.ok) throw new Error("mail " + r.status); });
  };

  /* ---------- 2. Cart ----------
     Kept on this device only. An item is {id, k, qty, …}: k "shop" or "flower" has a code, k "design" has a designer link.
     Prices are never stored: cart.js works them out from the price list on the cart page. Any element with
     data-cart='{…}' adds that item; data-cart-go also opens the cart. */
  var CART = "cb_cart_v1";
  function cartItems(){ var c = store.get(CART, []); return Array.isArray(c) ? c : []; }
  function saveCart(c){ store.set(CART, c); syncCart(); }
  function same(a, b){ return a.k === b.k && a.code === b.code && a.link === b.link && (a.note || "") === (b.note || ""); }
  window.CBCart = {
    items: cartItems, save: saveCart,
    add: function(item, quiet){
      var c = cartItems(), old = c.filter(function(x){ return same(x, item); })[0];
      if (!old) {
        old = {id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), qty: 1};
        Object.keys(item).forEach(function(k){ old[k] = item[k]; }); c.push(old);
      }
      saveCart(c); count("cart/add", "Add to cart");
      if (!quiet) toast(item.title ? item.title + " is in your cart." : "It's in your cart.");
    },
    replace: function(id, item){
      saveCart(cartItems().map(function(x){ if (x.id !== id) return x; var o = {id: id, qty: x.qty}; Object.keys(item).forEach(function(k){ o[k] = item[k]; }); return o; }));
    }
  };
  function syncCart(){
    var n = cartItems().reduce(function(a, x){ return a + (+x.qty || 1); }, 0);
    $$(".cart-link .n").forEach(function(e){ e.textContent = n; e.hidden = !n; });
  }
  var toastTimer = null;
  function toast(text){
    var t = $("#cartToast"); if (!t) return;
    $("#cartToastText").textContent = text; t.classList.add("show"); clearTimeout(toastTimer);
    toastTimer = setTimeout(function(){ t.classList.remove("show"); }, 6000);
  }
  document.addEventListener("click", function(e){
    var b = e.target.closest && e.target.closest("[data-cart]"); if (!b) return;
    var go = b.hasAttribute("data-cart-go"), item;
    try { item = JSON.parse(b.getAttribute("data-cart")); } catch (err) { return; }
    e.preventDefault();
    window.CBCart.add(item, go);
    if (go) location.href = $(".cart-link").href;
  });
  window.addEventListener("storage", function(e){ if (e.key === CART) syncCart(); });
  window.addEventListener("pageshow", syncCart);
  syncCart();

  /* ---------- 3. Shortlist ---------- */
  var FAV = store.get("cb_shortlist_v2", []);
  function isFav(code){ return FAV.some(function(f){return f.code===code}); }
  function syncButtons(){
    $$("[data-fav]").forEach(function(b){
      var on = isFav(b.getAttribute("data-fav"));
      b.setAttribute("aria-pressed", on);
      b.textContent = b.classList.contains("btn") ? (on ? "♥ Shortlisted" : "♡ Shortlist") : (on ? "♥" : "♡");
    });
    var pill = $("#slPill");
    if (pill){ $("#slN").textContent = FAV.length; pill.classList.toggle("show", FAV.length>0); }
    renderDrawer();
  }
  function toggle(b){
    var code = b.getAttribute("data-fav");
    if (isFav(code)) FAV = FAV.filter(function(f){return f.code!==code});
    else FAV.push({code:code, title:b.getAttribute("data-title"), price:b.getAttribute("data-price"), thumb:b.getAttribute("data-thumb")});
    store.set("cb_shortlist_v2", FAV); syncButtons();
  }
  $$("[data-fav]").forEach(function(b){ b.hidden = false; b.addEventListener("click", function(e){ e.preventDefault(); e.stopPropagation(); toggle(b); }); });
  function renderDrawer(){
    var box = $("#slItems"); if (!box) return;
    box.innerHTML = FAV.length ? FAV.map(function(p){
      return '<div class="sl-item"><img src="'+p.thumb+'" alt=""><div><div class="nm">'+p.title+'</div><div class="pr">'+p.price+'</div></div><button data-rm="'+p.code+'" aria-label="Remove">×</button></div>';
    }).join("") : '<div class="empty">Tap the ♡ on any piece to add it here, so you can find it again.</div>';
    $$("[data-rm]", box).forEach(function(b){ b.onclick = function(){ FAV = FAV.filter(function(f){return f.code!==b.getAttribute("data-rm")}); store.set("cb_shortlist_v2", FAV); syncButtons(); }; });
    var send = $("#slSend");
    if (send) send.setAttribute("data-wa", FAV.length ? "Hi Colorblot! I've shortlisted these pieces:\n" + FAV.map(function(p){return "• "+p.code+" — "+p.title+" ("+p.price+")"}).join("\n") + "\n\nMy question: " : "Hi Colorblot!");
    /* pieces priced on request can't be paid for online, so they stay in the shortlist */
    if ($("#slCart")) $("#slCart").hidden = !FAV.some(priced);
  }
  function priced(p){ return /^₹[\d,]+$/.test(p.price); }
  if ($("#slCart")) $("#slCart").addEventListener("click", function(){
    FAV.filter(priced).forEach(function(p){ window.CBCart.add({k: "shop", code: p.code, title: p.title}, true); });
    location.href = $(".cart-link").href;
  });
  var open = function(){ $("#drawer").classList.add("open"); $("#overlay").classList.add("open"); };
  var close = function(){ $("#drawer").classList.remove("open"); $("#overlay").classList.remove("open"); };
  if ($("#slPill")){ $("#slPill").onclick = open; $("#slClose").onclick = close; $("#overlay").onclick = close; }
  syncButtons();

  /* ---------- 4. Gallery ---------- */
  $$(".thumbs button").forEach(function(b){
    b.addEventListener("click", function(){
      var main = $(".gallery .main");
      main.removeAttribute("srcset");
      if (b.getAttribute("data-srcset")) main.srcset = b.getAttribute("data-srcset");
      main.src = b.getAttribute("data-src");
      $$(".thumbs button").forEach(function(x){ x.setAttribute("aria-current", x===b); });
    });
  });

  /* ---------- 5. Order bar ----------
     On phones, once the page's own "Order now" has scrolled away, its price and button stay at the bottom of the screen.
     The bar only presses the real button, so every check there still runs. morse-order.js sets the price as it changes. */
  var buy = $(".pinfo .cta [data-cart-go]") || $("#moPay");
  if (buy && "IntersectionObserver" in window){
    var bar = document.createElement("div"), was = $(".pinfo .price");
    bar.className = "buy-bar"; bar.innerHTML = '<b></b><button class="btn btn-primary" type="button">Order now</button>';
    bar.firstChild.textContent = was ? was.textContent.trim() : "";
    bar.lastChild.addEventListener("click", function(){ buy.click(); });
    document.body.appendChild(bar);
    var away = false, ok = !buy.hidden;
    var paint = function(){ var on = away && ok; bar.classList.toggle("show", on); document.body.classList.toggle("has-buy-bar", on); };
    new IntersectionObserver(function(es){ var e = es[es.length - 1]; away = !e.isIntersecting; paint(); }).observe(buy.parentNode);
    window.cbBuyBar = function(text){ ok = !!text; if (text) bar.firstChild.textContent = text; paint(); };
  }
})();
