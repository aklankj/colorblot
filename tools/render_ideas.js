/* Build step: run the designer (design.js, headless) and the gift finder (finder.js) in Node, so the gift and birthstone pages
   ship the same drawings, prices and reasons as a static page Google and AI assistants can read.
   Usage: node tools/render_ideas.js input.json output.json
   input.json  = {data: "<the window.CB_* script design.js needs>", shop: [...], finder: [{key, answers}], designs: [{key, cfg}]}
   output.json = {finder: {key: {picks, ready}}, designs: {key: {svg, price, label, link, word, morse}}} */
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm");
const [, , inPath, outPath] = process.argv;
const input = JSON.parse(fs.readFileSync(inPath, "utf8"));
const loc = new URL("https://colorblot.store/gift-finder/");
const ctx = {
  window: {}, console, URL, URLSearchParams,
  location: {search: "", origin: loc.origin, href: loc.href, pathname: loc.pathname},
  document: {querySelector: () => null, querySelectorAll: () => [], documentElement: {getAttribute: () => ""}},
};
ctx.window = ctx; vm.createContext(ctx);
const run = (code, file) => vm.runInContext(code, ctx, {filename: file});
run(input.data + "window.CB_HEADLESS=true;window.CB_FINDER_EXPORT=true;window.CB_SHOP=" + JSON.stringify(input.shop) + ";window.CB_DESIGNER='/design-your-piece/';", "data.js");
const dir = path.join(__dirname, "..", "src", "static");
run(fs.readFileSync(path.join(dir, "design.js"), "utf8"), "design.js");
run(fs.readFileSync(path.join(dir, "finder.js"), "utf8"), "finder.js");
const out = {finder: {}, designs: {}};
for (const f of input.finder || []) out.finder[f.key] = ctx.CBFinder.pick(f.answers);
(input.designs || []).forEach((d, i) => {
  const m = ctx.CBDesign.make(d.cfg, 100 + i);
  out.designs[d.key] = {svg: m.svg, price: m.price, label: m.label, link: m.link, word: m.word, morse: m.morse, stone: m.stones, finish: m.finish};
});
fs.writeFileSync(outPath, JSON.stringify(out));
console.log(`ideas: ${Object.keys(out.finder).length} gift pages, ${Object.keys(out.designs).length} designs`);
