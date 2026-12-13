#!/usr/bin/env python3
"""
Smaller copies of the product photos, so shop grids and phones don't download full-size images.

    python3 tools/img_variants.py        # run after adding photos to src/img/ (build.py also runs it when Pillow is installed)

For every .jpg under src/img/ (except src/img/s/) it writes src/img/s/<width>/<same path> at each width in WIDTHS
that is smaller than the original, and records the original size in src/img/s/manifest.json.
build.py reads the manifest to write src/srcset attributes; a photo missing from it simply uses the original.
"""
import os, json, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "src", "img")
OUT = os.path.join(IMG, "s")
MANIFEST = os.path.join(OUT, "manifest.json")
WIDTHS = (440, 800)
QUALITY = 80

def load():
    try: return json.load(open(MANIFEST))
    except Exception: return {}

def run(quiet=False):
    try:
        from PIL import Image, ImageOps
    except ImportError:
        if not quiet: print("Pillow not installed; skipping image variants")
        return load()
    man, made = load(), 0
    for r, dirs, fs in os.walk(IMG):
        if os.path.abspath(r).startswith(os.path.abspath(OUT)): continue
        for f in sorted(fs):
            if not f.lower().endswith((".jpg", ".jpeg")): continue
            src = os.path.join(r, f)
            rel = os.path.relpath(src, IMG).replace(os.sep, "/")
            mt = os.path.getsize(src)   # file size, not mtime: a fresh git checkout resets mtimes
            entry = man.get(rel)
            want = None
            if entry and entry.get("bytes") == mt and all(os.path.exists(os.path.join(OUT, str(w), rel)) for w in entry["widths"]):
                continue
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            w0, h0 = im.size
            widths = [w for w in WIDTHS if w < w0 * 0.9]
            for w in widths:
                dst = os.path.join(OUT, str(w), rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                im.resize((w, round(h0 * w / w0)), Image.LANCZOS).save(dst, "JPEG", quality=QUALITY, optimize=True, progressive=True)
                made += 1
            man[rel] = {"w": w0, "h": h0, "widths": widths, "bytes": mt}
    # forget photos that were removed
    for rel in [k for k in man if not os.path.exists(os.path.join(IMG, k))]: man.pop(rel)
    os.makedirs(OUT, exist_ok=True)
    json.dump(man, open(MANIFEST, "w"), indent=0, sort_keys=True)
    if not quiet or made: print(f"image variants: {made} written, {len(man)} photos in manifest")
    return man

if __name__ == "__main__":
    run()
