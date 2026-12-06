#!/usr/bin/env python3
"""Turn recipes/*.md into a static site in docs/ (served by GitHub Pages).

Run:  python3 build.py

Recipe file format:

    # Title
    Optional one-line description.

    Serves: 4
    Prep: 10 min
    Cook: 1 hr 30 min
    Image: my-photo.jpg          (optional; a file in recipes/images/)
    Credit: Photo by X, CC BY-SA 2.0, https://source   (optional)
    Source: Site name, https://original-recipe          (optional; shown as "Adapted from")

    ## Ingredients
    - item

    ## Steps
    1. step

    ## Notes
    anything

A recipe can carry a small mix you sometimes make from scratch (a spice
blend, a dressing). It shows as a tap-to-open checklist under the ingredient
whose text contains the mix name:

    ## Mix: Chili seasoning
    - 2 tbsp chili powder
    Any other line is a note shown under the list.

A recipe that lives on someone else's website is just a title and a link;
it appears in the index and opens the original page:

    # Title
    Link: https://example.com/recipe
"""
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "recipes"
OUT = ROOT / "docs"
SITE_URL = "https://bmcspadd.github.io/recipes/"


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


def parse(path):
    recipe = {"title": path.stem, "description": "", "meta": {}, "image": "", "credit": "", "link": "", "source": "", "mixes": [],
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
                recipe["mixes"].append({"name": name, "items": [], "notes": []})
            continue
        if section == "head":
            m = re.match(r"(serves|prep|cook|yield|makes)\s*:\s*(.+)", line, re.I)
            extra = re.match(r"(image|credit|link|source)\s*:\s*(.+)", line, re.I)
            if extra:
                recipe[extra.group(1).lower()] = extra.group(2).strip()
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
    if total:
        h, m = divmod(total, 60)
        data["totalTime"] = "PT" + (f"{h}H" if h else "") + (f"{m}M" if m else "")
    # "</" must not appear inside a <script> block.
    return json.dumps(data, indent=2, ensure_ascii=False).replace("</", "<\\/")


def page(title, body, head_extra=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="style.css">
{head_extra}
</head>
<body>
{body}
</body>
</html>
"""


def recipe_page(r):
    e = html.escape
    meta = " · ".join(f"{k.capitalize()} {e(v)}" for k, v in r["meta"].items())
    def mix_html(mix):
        items = "".join(
            f'<li><label><input type="checkbox"><span>{e(i)}</span></label></li>'
            for i in mix["items"])
        notes = "".join(f'<p>{e(n)}</p>' for n in mix["notes"])
        return (f'<li class="mix"><details><summary>Make the {e(mix["name"].lower())}</summary>'
                f'<ul>{items}</ul>{notes}</details></li>')

    rows, pending = [], list(r["mixes"])
    for i in r["ingredients"]:
        rows.append('<li><label><input type="checkbox">'
                    f'<span itemprop="recipeIngredient">{e(i)}</span></label></li>')
        for mix in [m for m in pending if m["name"].lower() in i.lower()]:
            rows.append(mix_html(mix))
            pending.remove(mix)
    rows += [mix_html(m) for m in pending]
    ingredients = "\n".join(rows)
    steps = "\n".join(
        f'<li itemprop="recipeInstructions">{e(s)}</li>' for s in r["steps"])
    notes = ""
    if r["notes"]:
        notes = "<section><h2>Notes</h2>" + "".join(f"<p>{e(n)}</p>" for n in r["notes"]) + "</section>"
    desc = f'<p class="desc" itemprop="description">{e(r["description"])}</p>' if r["description"] else ""
    hero_open = hero_close = credit = ""
    if r["image"]:
        src = "images/" + e(r["image"])
        hero_open = (f'<header class="hero"><img itemprop="image" src="{src}" alt="">'
                     '<div class="hero-text">')
        hero_close = "</div></header>"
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
    body = f"""<nav><a href="./">← All recipes</a></nav>
<article itemscope itemtype="https://schema.org/Recipe">
{hero_open}
<h1 itemprop="name">{e(r["title"])}</h1>
{desc}
<p class="meta">{meta}</p>
{hero_close}
<div class="cols">
<section class="ingredients"><h2>Ingredients</h2>
<ul>
{ingredients}
</ul></section>
<section class="steps"><h2>Steps</h2>
<ol>
{steps}
</ol></section>
</div>
{notes}
{credit}
</article>
<script src="recipe.js"></script>"""
    head = f'<script type="application/ld+json">\n{json_ld(r)}\n</script>'
    if r["image"]:
        head = (f'<meta property="og:image" content="{e(SITE_URL)}images/{e(r["image"])}">\n'
                f'<meta property="og:title" content="{e(r["title"])}">\n' + head)
    return page(r["title"], body, head)


def index_page(recipes):
    e = html.escape
    def item(r):
        if r["link"]:
            host = re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", r["link"])
            return (f'<li><a href="{e(r["link"])}">{e(r["title"])}'
                    f'<small>{e(host)} ↗</small></a></li>')
        small = f'<small>{e(" · ".join(r["meta"].values()))}</small>' if r["meta"] else ""
        return f'<li><a href="{r["slug"]}.html">{e(r["title"])}{small}</a></li>'
    items = "\n".join(item(r) for r in recipes)
    return page("Recipes", f'<h1>Recipes</h1>\n<ul class="index">\n{items}\n</ul>')


CSS = """:root{--bg:#fbf8f3;--fg:#1d1b18;--muted:#6b655c;--line:#e3dcd0;--accent:#b4451f;--card:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#161412;--fg:#f1ece4;--muted:#a59d91;--line:#33302b;--accent:#f08a5d;--card:#1f1c19}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:1100px;padding:20px 24px 60px;background:var(--bg);color:var(--fg);
font:22px/1.5 -apple-system,system-ui,sans-serif;-webkit-text-size-adjust:100%}
a{color:var(--accent);text-decoration:none}
nav{margin-bottom:8px;font-size:.85em}
h1{font-size:1.9em;line-height:1.15;margin:.2em 0 .3em}
h2{font-size:1.1em;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:1.4em 0 .5em}
.desc{margin:0 0 .3em;color:var(--muted)}
.meta{margin:0;color:var(--muted);font-size:.85em}
.cols{display:grid;gap:0 40px}
@media (min-width:800px){.cols{grid-template-columns:minmax(260px,2fr) 3fr}}
ul,ol{margin:0;padding:0}
.ingredients ul{list-style:none}
.ingredients li{border-bottom:1px solid var(--line)}
.ingredients label{display:flex;gap:14px;align-items:center;padding:12px 4px;cursor:pointer}
.ingredients input{width:28px;height:28px;flex:none;accent-color:var(--accent)}
.ingredients input:checked+span{color:var(--muted);text-decoration:line-through}
.ingredients li.mix{border-bottom:1px solid var(--line);background:var(--card);border-radius:0 0 12px 12px}
.mix summary{padding:12px 14px;color:var(--accent);font-weight:600;cursor:pointer;font-size:.9em}
.mix ul{padding:0 10px 0 22px}
.mix ul li{font-size:.92em}
.mix ul li:last-child{border-bottom:0}
.mix p{margin:0;padding:6px 16px 14px;color:var(--muted);font-size:.8em}
.steps ol{list-style:none;counter-reset:s}
.steps li{counter-increment:s;position:relative;padding:14px 4px 14px 56px;border-bottom:1px solid var(--line);cursor:pointer}
.steps li::before{content:counter(s);position:absolute;left:4px;top:14px;width:38px;height:38px;border-radius:50%;
background:var(--accent);color:#fff;font-weight:600;display:grid;place-items:center;font-size:.85em}
.steps li.done{color:var(--muted)}
.steps li.done::before{background:var(--line);color:var(--muted)}
.hero{position:relative;border-radius:18px;overflow:hidden;min-height:300px;display:flex;align-items:flex-end;background:#222}
.hero img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.hero-text{position:relative;width:100%;padding:90px 24px 18px;color:#fff;
background:linear-gradient(to top,rgba(0,0,0,.82),rgba(0,0,0,.45) 55%,rgba(0,0,0,0))}
.hero-text .desc,.hero-text .meta{color:rgba(255,255,255,.88)}
.credit{margin:2.5em 0 0;font-size:.6em;color:var(--muted)}
.credit+.credit{margin-top:.4em}
.index{list-style:none}
.index a{display:block;padding:18px 20px;margin-bottom:12px;background:var(--card);border:1px solid var(--line);
border-radius:14px;color:var(--fg);font-weight:600}
.index small{display:block;font-weight:400;color:var(--muted);font-size:.75em;margin-top:2px}
"""

JS = """// Tap a step to mark it done.
document.querySelectorAll('.steps li').forEach(function (li) {
  li.addEventListener('click', function () { li.classList.toggle('done'); });
});
// Keep the screen on while a recipe is open, where the browser allows it.
(function () {
  if (!('wakeLock' in navigator)) return;
  function lock() { navigator.wakeLock.request('screen').catch(function () {}); }
  lock();
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'visible') lock();
  });
})();
"""


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    recipes = sorted((parse(p) for p in SRC.glob("*.md")), key=lambda r: r["title"].lower())
    for r in recipes:
        if r["link"]:
            continue
        (OUT / f"{r['slug']}.html").write_text(recipe_page(r), encoding="utf-8")
    (OUT / "index.html").write_text(index_page(recipes), encoding="utf-8")
    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    (OUT / "recipe.js").write_text(JS, encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    for extra in (ROOT / "site").glob("*.html"):
        shutil.copy(extra, OUT / extra.name)
    if (SRC / "images").exists():
        shutil.copytree(SRC / "images", OUT / "images")
    print(f"Built {len(recipes)} recipe(s) into {OUT}")


if __name__ == "__main__":
    main()
