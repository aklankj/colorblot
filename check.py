import os,re,json,sys,html
from html.parser import HTMLParser
D="dist"; errs=[]; n_ld=0
pages={}
for r,_,fs in os.walk(D):
    for f in fs:
        if f.endswith(".html"): pages[os.path.join(r,f)]=open(os.path.join(r,f)).read()
def exists(url):
    u=url.split("#")[0].split("?")[0]
    if not u.startswith("/"): return True
    p=os.path.join(D,u.lstrip("/"))
    return os.path.exists(p) or os.path.exists(os.path.join(p,"index.html"))
titles={}; descs={}
for p,h in pages.items():
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>',h,re.S):
        try: json.loads(m); n_ld+=1
        except Exception as e: errs.append(f"bad json-ld {p}: {e}")
    h1=len(re.findall(r"<h1[ >]",h))
    if h1!=1: errs.append(f"{p}: {h1} h1")
    t=re.search(r"<title>(.*?)</title>",h).group(1); titles.setdefault(t,[]).append(p)
    d=re.search(r'name="description" content="(.*?)"',h).group(1); descs.setdefault(d,[]).append(p)
    if len(html.unescape(d))>170: errs.append(f"long desc ({len(html.unescape(d))}) {p}")
    for href in re.findall(r'(?:href|src)="(/[^"]*)"',h):
        if href.startswith("//"): continue
        if not exists(href) and "/img/" not in href: errs.append(f"broken {href} in {p}")
for t,ps in titles.items():
    if len(ps)>1: errs.append(f"dup title {t} {ps}")
for t,ps in descs.items():
    if len(ps)>1: errs.append(f"dup desc {ps}")
print("pages",len(pages),"jsonld",n_ld); print("\n".join(errs) or "OK")
