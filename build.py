#!/usr/bin/env python3
"""Turn recipes/*.md and mixes/*.md into a static site in docs/ (GitHub Pages).

Run:  python3 build.py

Recipe file (recipes/<name>.md):

    # Title
    Optional one-line description.

    Category: Mains              (required; one of CATEGORIES below)
    Tags: vegetarian, make-ahead (optional; become filter chips)
    Serves: 4
    Prep: 10 min
    Cook: 1 hr 30 min
    Freeze: 24 hr                (optional; Chill: also works; counted in total time)
    Image: my-photo.jpg          (optional; a file in recipes/images/)
    Credit: Photo by X, CC BY-SA 2.0, https://source      (optional)
    Source: Site name, https://original-recipe             (optional)
    Mix: chili-seasoning         (optional; a file in mixes/, see below)
    Favorite: yes                (optional; gold star, listed first on the home screen)

    ## Ingredients
    - item

    ## Steps
    1. step

    ## Notes
    anything

Shared mix (mixes/<name>.md): same format, no Category needed. It gets its
own page under "Basics" and appears as a tap-to-open checklist inside every
recipe that lists it with `Mix:`, under the ingredient whose text contains
the mix title. A one-off mix can also be written inline in a recipe:

    ## Mix: Taco seasoning
    - 2 tbsp chili powder
    Any other line is a note shown under the list.

A recipe that lives on someone else's website is just a title and a link:

    # Title
    Link: https://example.com/recipe

CSS and JavaScript live in site/ and are copied into docs/.
"""
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import nutrition

ROOT = Path(__file__).parent
SRC = ROOT / "recipes"
MIXES = ROOT / "mixes"
SITE = ROOT / "site"
OUT = ROOT / "docs"
SITE_URL = "https://bmcspadd.github.io/recipes/"
BASE_PATH = "/recipes/"

CATEGORIES = ["Breakfast", "Appetizers & Snacks", "Mains", "Soups & Chili", "Salads & Sides",
              "Baking & Desserts", "Basics"]
QUICK_MINUTES = 30
HERO_PX = 1200
THUMB_PX = 480

e = html.escape


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def iso_duration(text):
    """'1 hr 30 min' -> 'PT1H30M'. Returns None if nothing parses."""
    hours = re.search(r"(\d+)\s*(?:h|hr|hrs|hour|hours)\b", text, re.I)
    mins = re.search(r"(\d+)\s*(?:m|min|mins|minute|minutes)\b", text, re.I)
    if not hours and not mins:
        return None
    out = "PT"
    if hours:
        out += hours.group(1) + "H"
    if mins:
        out += mins.group(1) + "M"
    return out


def minutes(text):
    hours = re.search(r"(\d+)\s*(?:h|hr|hrs|hour|hours)\b", text, re.I)
    mins = re.search(r"(\d+)\s*(?:m|min|mins|minute|minutes)\b", text, re.I)
    return (int(hours.group(1)) * 60 if hours else 0) + (int(mins.group(1)) if mins else 0)


def total_minutes(r):
    return sum(minutes(r["meta"][k]) for k in ("prep", "cook", "freeze", "chill") if k in r["meta"])


def human_minutes(total):
    if not total:
        return ""
    h, m = divmod(total, 60)
    return (f"{h} hr " if h else "") + (f"{m} min" if m else "")


def parse(path):
    recipe = {"title": path.stem, "description": "", "meta": {}, "image": "", "credit": "",
              "link": "", "source": "", "category": "", "favorite": False, "tags": [], "mixrefs": [],
              "mixes": [],
              "ingredients": [], "steps": [], "notes": []}
    section = "head"
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            recipe["title"] = line[2:].strip()
            continue
        if line.startswith("## "):
            section = line[3:].strip().lower()
            if section.startswith("mix"):
                name = line[3:].split(":", 1)[-1].strip() or "Mix"
                recipe["mixes"].append({"name": name, "items": [], "notes": [], "slug": ""})
            continue
        if section == "head":
            m = re.match(r"(serves|prep|cook|freeze|chill|yield|makes)\s*:\s*(.+)", line, re.I)
            extra = re.match(r"(image|credit|link|source|category)\s*:\s*(.+)", line, re.I)
            tags = re.match(r"tags\s*:\s*(.+)", line, re.I)
            mixref = re.match(r"mix\s*:\s*(.+)", line, re.I)
            fav = re.match(r"favou?rite\s*:\s*(.+)", line, re.I)
            if fav:
                recipe["favorite"] = fav.group(1).strip().lower() in ("yes", "y", "true", "1")
            elif extra:
                recipe[extra.group(1).lower()] = extra.group(2).strip()
            elif tags:
                recipe["tags"] += [t.strip().lower() for t in tags.group(1).split(",") if t.strip()]
            elif mixref:
                recipe["mixrefs"] += [slugify(t) for t in mixref.group(1).split(",") if t.strip()]
            elif m:
                recipe["meta"][m.group(1).lower()] = m.group(2).strip()
            else:
                recipe["description"] = (recipe["description"] + " " + line).strip()
        elif section.startswith("mix"):
            mix = recipe["mixes"][-1]
            if re.match(r"[-*•]\s", line):
                mix["items"].append(re.sub(r"^[-*•]\s*", "", line))
            else:
                mix["notes"].append(line)
        elif section.startswith("ingredient"):
            recipe["ingredients"].append(re.sub(r"^[-*•]\s*", "", line))
        elif section.startswith(("step", "instruction", "method", "direction")):
            recipe["steps"].append(re.sub(r"^\d+[.)]\s*", "", line))
        else:
            recipe["notes"].append(line)
    recipe["slug"] = slugify(path.stem)
    return recipe


# --- quantities (for the serving scaler) -------------------------------------

_UNI = {"½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75,
        "⅛": 0.125, "⅜": 0.375, "⅝": 0.625, "⅞": 0.875}
_U = "".join(_UNI)
_NUM = rf"(?:\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?\s*[{_U}]?|[{_U}])"
_QTY = re.compile(rf"^({_NUM})(?:\s*(?:-|–|to)\s*({_NUM}))?(?=\s|$)")


def _number(text):
    text = text.strip()
    total = 0.0
    for ch, val in _UNI.items():
        if ch in text:
            total += val
            text = text.replace(ch, " ")
    for part in text.split():
        if "/" in part:
            a, b = part.split("/")
            total += int(a) / int(b)
        else:
            total += float(part)
    return total


def qty_html(text):
    """Wrap a leading quantity so recipe.js can rescale it; text is unchanged."""
    m = _QTY.match(text)
    if not m:
        return e(text)
    try:
        attrs = f' data-q="{_number(m.group(1)):.4g}"'
        if m.group(2):
            attrs += f' data-q2="{_number(m.group(2)):.4g}"'
    except (ValueError, ZeroDivisionError):
        return e(text)
    return f'<span class="q"{attrs}>{e(m.group(0))}</span>{e(text[m.end():])}'


# --- structured data ---------------------------------------------------------

def json_ld(r):
    data = {
        "@context": "https://schema.org",
        "@type": "Recipe",
        "name": r["title"],
        "recipeIngredient": r["ingredients"],
        "recipeInstructions": [
            {"@type": "HowToStep", "position": i, "text": s}
            for i, s in enumerate(r["steps"], 1)
        ],
    }
    if r["description"]:
        data["description"] = r["description"]
    if r["image"]:
        data["image"] = [SITE_URL + "images/" + r["image"]]
    servings = r["meta"].get("serves") or r["meta"].get("yield") or r["meta"].get("makes")
    if servings:
        data["recipeYield"] = servings
    total = 0
    for key, prop in (("prep", "prepTime"), ("cook", "cookTime")):
        if key in r["meta"]:
            iso = iso_duration(r["meta"][key])
            if iso:
                data[prop] = iso
                total += minutes(r["meta"][key])
    total += sum(minutes(r["meta"][k]) for k in ("freeze", "chill") if k in r["meta"])
    if total:
        h, m = divmod(total, 60)
        data["totalTime"] = "PT" + (f"{h}H" if h else "") + (f"{m}M" if m else "")
    if r["category"]:
        data["recipeCategory"] = r["category"]
    if r["tags"]:
        data["keywords"] = ", ".join(r["tags"])
    # "</" must not appear inside a <script> block.
    return json.dumps(data, indent=2, ensure_ascii=False).replace("</", "<\\/")


# --- pages -------------------------------------------------------------------

ASSET_VERSION = {}


def asset(name):
    return f"{name}?v={ASSET_VERSION.get(name, '0')}"


def page(title, body, head_extra="", body_class=""):
    cls = f' class="{body_class}"' if body_class else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{e(title)}</title>
<link rel="stylesheet" href="{asset('style.css')}">
{head_extra}
</head>
<body{cls}>
{body}
</body>
</html>
"""


def tag_label(tag):
    return tag[:1].upper() + tag[1:]


def mix_html(name, items, notes, slug=""):
    rows = "".join(
        f'<li><label><input type="checkbox"><span>{qty_html(i)}</span></label></li>'
        for i in items)
    extra = "".join(f"<p>{e(n)}</p>" for n in notes)
    if slug:
        extra += f'<p><a href="{slug}.html">Open as its own recipe →</a></p>'
    return (f'<li class="mix"><details><summary>Make the {e(name.lower())}</summary>'
            f"<ul>{rows}</ul>{extra}</details></li>")


def recipe_page(r, shared, used_in):
    meta = " · ".join(f"{k.capitalize()} {e(v)}" for k, v in r["meta"].items())

    pending = [(m["name"], m["items"], m["notes"], "") for m in r["mixes"]]
    for ref in r["mixrefs"]:
        mix = shared[ref]
        pending.append((mix["title"], mix["ingredients"], mix["notes"], mix["slug"]))
    rows = []
    for i in r["ingredients"]:
        rows.append('<li><label><input type="checkbox">'
                    f'<span itemprop="recipeIngredient">{qty_html(i)}</span></label></li>')
        for mix in [m for m in pending if m[0].lower() in i.lower()]:
            rows.append(mix_html(*mix))
            pending.remove(mix)
    rows += [mix_html(*m) for m in pending]
    ingredients = "\n".join(rows)

    steps = "\n".join(f'<li itemprop="recipeInstructions">{e(s)}</li>' for s in r["steps"])
    notes = ""
    if r["notes"]:
        notes = ('<section id="notes" class="notes"><h2>Notes</h2>'
                 + "".join(f"<p>{e(n)}</p>" for n in r["notes"]) + "</section>")
    if used_in:
        links = ", ".join(f'<a href="{u["slug"]}.html">{e(u["title"])}</a>' for u in used_in)
        notes += f'<section class="notes"><h2>Used in</h2><p>{links}</p></section>'

    desc = f'<p class="desc" itemprop="description">{e(r["description"])}</p>' if r["description"] else ""
    hero_open, hero_close, hero_class = '<header class="hero plain"><div class="hero-text">', "</div></header>", ""
    if r["image"]:
        src = "images/" + e(r["image"])
        hero_open = (f'<header class="hero"><img itemprop="image" src="{src}" alt="">'
                     '<div class="hero-text">')
    credit = ""
    if r["credit"]:
        text = re.sub(r"(https?://\S+)", r'<a href="\1">source</a>', e(r["credit"]))
        credit = f'<p class="credit">{text}</p>'
    if r["source"]:
        m = re.match(r"(.*?),?\s*(https?://\S+)\s*$", r["source"])
        if m:
            credit = (f'<p class="credit">Adapted from <a href="{e(m.group(2))}">'
                      f'{e(m.group(1) or m.group(2))}</a></p>' + credit)
        else:
            credit = f'<p class="credit">Adapted from {e(r["source"])}</p>' + credit

    scaler = ('<div class="scale" role="group" aria-label="Scale amounts">'
              '<button type="button" data-x="0.5">½×</button>'
              '<button type="button" data-x="1" class="on">1×</button>'
              '<button type="button" data-x="2">2×</button>'
              '<button type="button" data-x="3">3×</button></div>')
    jump_notes = '<a href="#notes">Notes</a>' if r["notes"] else ""
    facts = nutrition.rounded(r["slug"])
    nutri = jump_nutri = ""
    if facts:
        info = nutrition.RECIPES[r["slug"]]
        rows = "".join(f'<tr class="{"sub" if k in ("Saturated fat", "Fiber", "Sugars") else ""}">'
                       f"<th>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in facts)
        why = f'<p class="nnote">{e(info["note"])}</p>' if info["note"] else ""
        nutri = (f'<section id="nutrition" class="nutrition"><h2>Nutrition</h2>'
                 f'<p class="nper">Estimated, per serving: {e(info["per"])}</p>'
                 f"<table>{rows}</table>{why}"
                 '<p class="nnote">Worked out from the ingredient list with typical values, '
                 "so treat it as a guide. It does not change with the scale buttons.</p></section>")
        jump_nutri = '<a href="#nutrition">Nutrition</a>'
    body = f"""<nav class="bar"><a class="back" href="./">‹ Recipes</a>
{'<span class="star" role="img" aria-label="Favorite">★</span>' if r["favorite"] else ''}</nav>
<article itemscope itemtype="https://schema.org/Recipe" data-slug="{r['slug']}">
{hero_open}
<h1 itemprop="name">{e(r["title"])}</h1>
{desc}
<p class="meta">{meta}</p>
{hero_close}
<nav class="jump"><a href="#ingredients">Ingredients</a><a href="#steps">Steps</a>{jump_notes}{jump_nutri}</nav>
<div class="cols">
<section id="ingredients" class="ingredients"><div class="h2row"><h2>Ingredients</h2>{scaler}</div>
<p class="scalenote" hidden>Scaled <b></b>. Amounts written in the steps, and in Start Cooking, stay at 1×.</p>
<ul>
{ingredients}
</ul></section>
<section id="steps" class="steps"><h2>Steps</h2>
<ol>
{steps}
</ol></section>
</div>
{notes}
{nutri}
{credit}
</article>
<script src="{asset('recipe.js')}"></script>"""
    head = f'<script type="application/ld+json">\n{json_ld(r)}\n</script>'
    if r["image"]:
        head = (f'<meta property="og:image" content="{e(SITE_URL)}images/{e(r["image"])}">\n'
                f'<meta property="og:title" content="{e(r["title"])}">\n' + head)
    return page(r["title"], body, head, "recipe")


def index_entry(r):
    """What the home screen and search need to know about one recipe."""
    total = total_minutes(r)
    if r["link"]:
        host = re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", r["link"])
        return {"s": r["slug"], "t": r["title"], "u": r["link"], "c": r["category"],
                "g": r["tags"], "m": 0, "i": "", "h": host, "p": "", "f": int(r["favorite"])}
    words = " ".join(r["ingredients"] + [i for m in r["mixes"] for i in m["items"]])
    words = sorted(set(re.findall(r"[a-z]{3,}", words.lower())))
    return {"s": r["slug"], "t": r["title"], "u": r["slug"] + ".html", "c": r["category"],
            "g": r["tags"], "m": total, "i": " ".join(words), "h": "",
            "p": ("images/thumbs/" + r["image"]) if r["image"] else "", "f": int(r["favorite"])}


def tile_html(x):
    sub = " · ".join(v for v in (human_minutes(x["m"]), x["c"], (x["h"] + " ↗") if x["h"] else "") if v)
    if x["p"]:
        pic = f'<img src="{e(x["p"])}" alt="" loading="lazy" width="480" height="360">'
    else:
        pic = f'<span class="ph">{e(x["t"][:1])}</span>'
    return (f'<div class="tile" data-slug="{x["s"]}">'
            f'<a href="{e(x["u"])}">{pic}<span class="tt">{e(x["t"])}</span>'
            f'<span class="tm">{e(sub)}</span></a>'
            + ('<span class="star" role="img" aria-label="Favorite">★</span>' if x["f"] else "") +
            "</div>")


MIC_SVG = ('<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><path fill="currentColor" '
           'd="M12 15a3.5 3.5 0 0 0 3.5-3.5v-5a3.5 3.5 0 0 0-7 0v5A3.5 3.5 0 0 0 12 15Zm6-3.5a1 1 0 1 0-2 0 '
           '4 4 0 0 1-8 0 1 1 0 1 0-2 0 6 6 0 0 0 5 5.9V20H9a1 1 0 1 0 0 2h6a1 1 0 1 0 0-2h-2v-2.6a6 6 0 0 0 5-5.9Z"/></svg>')


def index_page(entries):
    cats = [c for c in CATEGORIES if any(x["c"] == c for x in entries)]
    tags = sorted({t for x in entries for t in x["g"]})
    cat_chips = '<button class="chip on" type="button" data-cat="">All</button>' + "".join(
        f'<button class="chip" type="button" data-cat="{e(c)}">{e(c)}</button>' for c in cats)
    filter_chips = ""
    if any(0 < x["m"] <= QUICK_MINUTES for x in entries):
        filter_chips += f'<button class="chip" type="button" data-f="quick">Under {QUICK_MINUTES} min</button>'
    filter_chips += "".join(
        f'<button class="chip" type="button" data-f="tag:{e(t)}">{e(tag_label(t))}</button>' for t in tags)
    tiles = "\n".join(tile_html(x) for x in entries)
    data = json.dumps(entries, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    body = f"""<header class="top">
<h1>Recipes</h1>
<div class="search">
<input id="q" type="search" placeholder="Search recipes or ingredients" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" aria-label="Search recipes">
<button id="mic" type="button" aria-label="Search by voice" hidden>{MIC_SVG}</button>
</div>
</header>
<div class="chipbar"><div class="chips" id="cats">{cat_chips}</div><div class="chips" id="filters">{filter_chips}</div></div>
<section class="shelf" id="favs" hidden><h2>Favorites</h2><div class="row"></div></section>
<section class="shelf" id="recent" hidden><h2>Recent</h2><div class="row"></div></section>
<h2 class="count" id="count">All recipes</h2>
<div class="grid" id="grid">
{tiles}
</div>
<p class="empty" id="empty" hidden>No recipes match. <button type="button" id="clear">Show everything</button></p>
<script id="idx" type="application/json">{data}</script>
<script>window.QUICK_MINUTES={QUICK_MINUTES};</script>
<script src="{asset('index.js')}"></script>"""
    return page("Recipes", body, body_class="home")


# --- build -------------------------------------------------------------------

def fail(problems):
    print("Build failed:", file=sys.stderr)
    for p in problems:
        print("  - " + p, file=sys.stderr)
    sys.exit(1)


def resize(src, dst, px):
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["sips", "-Z", str(px), "-s", "format", "jpeg", "-s", "formatOptions", "78",
                    str(src), "--out", str(dst)], check=True, capture_output=True)


def main():
    recipes = sorted((parse(p) for p in SRC.glob("*.md")), key=lambda r: r["title"].lower())
    shared = {}
    for p in sorted(MIXES.glob("*.md")) if MIXES.exists() else []:
        mix = parse(p)
        mix["category"] = mix["category"] or "Basics"
        shared[mix["slug"]] = mix

    problems = []
    seen = {}
    for r in recipes + list(shared.values()):
        if r["slug"] in seen:
            problems.append(f'two files produce the page "{r["slug"]}.html"')
        seen[r["slug"]] = r
        if r["link"]:
            continue
        if not r["category"]:
            problems.append(f'{r["slug"]}: no Category (use one of: {", ".join(CATEGORIES)})')
        elif r["category"] not in CATEGORIES:
            problems.append(f'{r["slug"]}: unknown Category "{r["category"]}"')
        if r["image"] and not (SRC / "images" / r["image"]).exists():
            problems.append(f'{r["slug"]}: image recipes/images/{r["image"]} not found')
        if not r["ingredients"] or not r["steps"]:
            problems.append(f'{r["slug"]}: needs both Ingredients and Steps')
        if not r["link"] and r["slug"] not in nutrition.RECIPES:
            print(f'note: {r["slug"]} has no nutrition entry in nutrition.py')
        for ref in r["mixrefs"]:
            if ref not in shared:
                problems.append(f'{r["slug"]}: Mix "{ref}" has no file mixes/{ref}.md')
    if problems:
        fail(problems)

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()

    for name in ("style.css", "index.js", "recipe.js"):
        data = (SITE / name).read_bytes()
        ASSET_VERSION[name] = hashlib.sha1(data).hexdigest()[:8]
        (OUT / name).write_bytes(data)
    for extra in SITE.glob("*.html"):
        text = extra.read_text(encoding="utf-8").replace("__BASE__", BASE_PATH)
        (OUT / extra.name).write_text(text, encoding="utf-8")

    everything = sorted(recipes + list(shared.values()), key=lambda r: r["title"].lower())
    for r in everything:
        if r["link"]:
            continue
        used_in = [x for x in recipes if r["slug"] in x["mixrefs"]]
        (OUT / f"{r['slug']}.html").write_text(recipe_page(r, shared, used_in), encoding="utf-8")
        if r["image"]:
            resize(SRC / "images" / r["image"], OUT / "images" / r["image"], HERO_PX)
            resize(SRC / "images" / r["image"], OUT / "images" / "thumbs" / r["image"], THUMB_PX)

    (OUT / "index.html").write_text(index_page([index_entry(r) for r in everything]), encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built {len(recipes)} recipe(s) and {len(shared)} mix(es) into {OUT}")


if __name__ == "__main__":
    main()
