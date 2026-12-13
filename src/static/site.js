/* Colorblot — small progressive enhancements. The site works without this file;
   it adds: (1) AI-referral attribution, (2) shortlist, (3) product gallery thumbs. */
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
     AI assistants either add ?utm_source=... to links (ChatGPT adds utm_source=chatgpt.com)
     or pass a referrer. We remember the first AI source for 30 days and tag every WhatsApp
     message with it, so an order that started in ChatGPT shows up in WhatsApp as
     "(via colorblot.store · ChatGPT)". */
  var AI = [
    [/chatgpt\.com|chat\.openai\.com|openai/i, "ChatGPT"],
    [/perplexity/i, "Perplexity"],
    [/claude\.ai|anthropic/i, "Claude"],
    [/gemini\.google|bard\.google/i, "Gemini"],
    [/copilot\.microsoft|bing\.com\/chat|copilot/i, "Copilot"],
    [/meta\.ai/i, "Meta AI"],
    [/grok|x\.ai/i, "Grok"],
    [/deepseek/i, "DeepSeek"]
  ];
  function detect(){
    var p = new URLSearchParams(location.search);
    var hay = [p.get("utm_source")||"", p.get("ref")||"", document.referrer||""].join(" ");
    for (var i=0;i<AI.length;i++){ if (AI[i][0].test(hay)) return AI[i][1]; }
    return null;
  }
  var src = store.get("cb_src", null);
  if (src && Date.now() - src.t > 30*864e5) src = null;
  var now = detect();
  if (now && !src){ src = {s:now, t:Date.now(), page:location.pathname}; store.set("cb_src", src); }
  if (now) count("ai-visit/" + now.toLowerCase().replace(/\s+/g,"-"), "AI referral: " + now);

  function tag(){ return "\n\n(via colorblot.store" + (src ? " · " + src.s : "") + ")"; }
  function waHref(msg){ return "https://wa.me/" + WA + "?text=" + encodeURIComponent(msg + tag()); }

  document.addEventListener("click", function(e){
    var a = e.target.closest && e.target.closest("a[data-wa]");
    if (!a) return;
    a.href = waHref(a.getAttribute("data-wa"));
    count("whatsapp/" + (a.getAttribute("data-wa-kind") || "general") + (src ? "/" + src.s.toLowerCase() : ""), "WhatsApp click");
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

  /* ---------- 2. Shortlist ---------- */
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
    }).join("") : '<div class="empty">Tap the ♡ on any piece to add it here, then send them all to us at once.</div>';
    $$("[data-rm]", box).forEach(function(b){ b.onclick = function(){ FAV = FAV.filter(function(f){return f.code!==b.getAttribute("data-rm")}); store.set("cb_shortlist_v2", FAV); syncButtons(); }; });
    var send = $("#slSend");
    if (send) send.setAttribute("data-wa", FAV.length ? "Hi Colorblot! I've shortlisted these pieces:\n" + FAV.map(function(p){return "• "+p.code+" — "+p.title+" ("+p.price+")"}).join("\n") + "\n\nAre they available?" : "Hi Colorblot!");
  }
  var open = function(){ $("#drawer").classList.add("open"); $("#overlay").classList.add("open"); };
  var close = function(){ $("#drawer").classList.remove("open"); $("#overlay").classList.remove("open"); };
  if ($("#slPill")){ $("#slPill").onclick = open; $("#slClose").onclick = close; $("#overlay").onclick = close; }
  syncButtons();

  /* ---------- 3. Gallery ---------- */
  $$(".thumbs button").forEach(function(b){
    b.addEventListener("click", function(){
      var main = $(".gallery .main");
      main.removeAttribute("srcset");
      if (b.getAttribute("data-srcset")) main.srcset = b.getAttribute("data-srcset");
      main.src = b.getAttribute("data-src");
      $$(".thumbs button").forEach(function(x){ x.setAttribute("aria-current", x===b); });
    });
  });
})();
