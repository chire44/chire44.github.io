#!/usr/bin/env python3
"""
Consultant website generator (template).

Editable content (maintained through Pages CMS, or by hand):
  content/site.yml            identity, contact, languages, accent colour
  content/labels.yml          optional: override interface labels per language (menu names, footer text...)
  content/home.yml            home page text, one block per language
  content/analyses/*.yml      one file per analysis / publication

Output (default ./_site, or the folder given as the first argument):
  index.html                          home, first language
  <lang>/index.html                   home, other languages
  <analysis_dir>/index.html           analysis index (first language), e.g. analysis/
  <lang>/<analysis_dir>/index.html    analysis index, other languages, e.g. ro/analize/
  .../<analysis_dir>/<short-name>/    generated page for each analysis without a custom page
  sitemap.xml
Every other file in the repository (assets, uploads, hand-built pages) is copied unchanged.

Run locally:  pip install pyyaml && python3 build/build.py
GitHub Actions runs the same command on every commit.
"""
from __future__ import annotations

import html
import re
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "_site"

# Repository items that are sources, not part of the published site
EXCLUDE = {".git", ".github", "_site", "build", "content", ".pages.yml", "README.md", "docs"}
E = html.escape

# ---------------------------------------------------------------- default interface labels
# Any key can be overridden per language in content/site.yml -> labels: {<lang>: {...}}
DEFAULT_LABELS = {
    "en": dict(
        language_name="English", nav_label="Main",
        nav=["Advisory", "Analysis", "Track record", "About & contact"],
        email_btn="Email me", cv_btn="Request full CV", cv_subject="CV request", linkedin_label="LinkedIn profile",
        about="About", contact="Contact", analysis_title="Analysis and publications", analysis_dir="analysis",
        open="Open", prep="In preparation", in_progress="Work in progress", downloads="Downloads", contents="Contents",
        table=["Years", "Role", "Organization", "Focus"], all_link="All analyses and publications",
        portrait_alt="Portrait of {name}", photo_alt="{name}",
        footer="Analyses on this site are written in a personal capacity and do not represent the views of any organization the author works or has worked with.",
        license="Text and data are available under {cc} unless stated otherwise.",
    ),
    "ro": dict(
        language_name="Română", nav_label="Principal",
        nav=["Consultanță", "Analize", "Experiență", "Despre și contact"],
        email_btn="Trimite un email", cv_btn="Solicită CV-ul complet", cv_subject="Solicitare CV", linkedin_label="Profil LinkedIn",
        about="Despre", contact="Contact", analysis_title="Analize și publicații", analysis_dir="analize",
        open="Deschide", prep="În pregătire", in_progress="În lucru", downloads="Descărcări", contents="Conținut",
        table=["Perioadă", "Rol", "Organizație", "Domeniu"], all_link="Toate analizele și publicațiile",
        portrait_alt="Portretul lui {name}", photo_alt="{name}",
        footer="Analizele publicate pe acest site sunt redactate în nume personal și nu reprezintă punctul de vedere al vreunei organizații cu care autorul colaborează sau a colaborat.",
        license="Textele și datele sunt disponibile sub licența {cc}, cu excepția cazului în care se specifică altfel.",
    ),
    "fr": dict(
        language_name="Français", nav_label="Principal",
        nav=["Conseil", "Analyses", "Parcours", "À propos et contact"],
        email_btn="Écrire", cv_btn="Demander le CV complet", cv_subject="Demande de CV", linkedin_label="Profil LinkedIn",
        about="À propos", contact="Contact", analysis_title="Analyses et publications", analysis_dir="analyses",
        open="Ouvrir", prep="En préparation", in_progress="En cours", downloads="Téléchargements", contents="Contenu",
        table=["Années", "Fonction", "Organisation", "Domaine"], all_link="Toutes les analyses et publications",
        portrait_alt="Portrait de {name}", photo_alt="{name}",
        footer="Les analyses publiées sur ce site sont rédigées à titre personnel et n'engagent aucune organisation avec laquelle l'auteur travaille ou a travaillé.",
        license="Textes et données disponibles sous licence {cc}, sauf mention contraire.",
    ),
    "de": dict(
        language_name="Deutsch", nav_label="Hauptmenü",
        nav=["Beratung", "Analysen", "Werdegang", "Über mich & Kontakt"],
        email_btn="E-Mail schreiben", cv_btn="Vollständigen Lebenslauf anfordern", cv_subject="Lebenslauf", linkedin_label="LinkedIn-Profil",
        about="Über mich", contact="Kontakt", analysis_title="Analysen und Publikationen", analysis_dir="analysen",
        open="Öffnen", prep="In Vorbereitung", in_progress="In Arbeit", downloads="Downloads", contents="Inhalt",
        table=["Jahre", "Funktion", "Organisation", "Schwerpunkt"], all_link="Alle Analysen und Publikationen",
        portrait_alt="Porträt von {name}", photo_alt="{name}",
        footer="Die Analysen auf dieser Website geben die persönliche Meinung des Autors wieder, nicht die einer Organisation, für die er tätig ist oder war.",
        license="Texte und Daten stehen unter {cc}, sofern nicht anders angegeben.",
    ),
}
CC = '<a href="https://creativecommons.org/licenses/by/4.0/" rel="license noopener">CC BY 4.0</a>'


# ---------------------------------------------------------------- helpers
def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def prefix(page_dir: str) -> str:
    """Relative path from a page folder back to the site root."""
    return "../" * len([p for p in page_dir.split("/") if p])


def url(path: str | None, root: str) -> str:
    """Stored path -> link that works online and when files are opened locally."""
    if not path:
        return ""
    if path.startswith(("http://", "https://", "mailto:", "#")):
        return path
    return root + path.lstrip("/")


def inline(text) -> str:
    """Escape, and render *words between asterisks* in italics (titles of publications)."""
    return re.sub(r"\*([^*]+)\*", r"<i>\1</i>", E(str(text or "")))


def paragraphs(text) -> str:
    return "\n".join(f"<p>{inline(p.strip())}</p>" for p in str(text or "").split("\n\n") if p.strip())


def count_html(text) -> str:
    """'891 to 275' -> number, small connector word, number."""
    parts = str(text or "").split()
    if len(parts) == 3 and not parts[1][0].isdigit():
        return f"{E(parts[0])} <small>{E(parts[1])}</small> {E(parts[2])}"
    return E(str(text or ""))


def pick(entry: dict, field: str, lang: str, first: str) -> str:
    """Language-specific field with fallback to the first language."""
    return entry.get(f"{field}_{lang}") or entry.get(f"{field}_{first}") or entry.get(field) or ""


class Site:
    def __init__(self):
        self.cfg = load_yaml(ROOT / "content/site.yml")
        self.home = load_yaml(ROOT / "content/home.yml")
        self.langs = self.cfg.get("languages") or ["en"]
        self.first = self.langs[0]
        self.base = str(self.cfg.get("domain", "")).rstrip("/")
        self.name = self.cfg.get("name", "")
        self.labels = {}
        for lg in self.langs:
            lab = dict(DEFAULT_LABELS.get(lg, DEFAULT_LABELS["en"]))
            overrides = load_yaml(ROOT / "content/labels.yml") if (ROOT / "content/labels.yml").exists() else {}
            lab.update((overrides or {}).get(lg) or {})
            self.labels[lg] = lab
        self.analyses = self.load_analyses()

    # ---- paths
    def home_dir(self, lg):
        return "" if lg == self.first else lg

    def analysis_dir(self, lg):
        d = self.labels[lg]["analysis_dir"]
        return d if lg == self.first else f"{lg}/{d}"

    def home_href(self, lg, root):
        return root + (self.home_dir(lg) + "/" if self.home_dir(lg) else "") + "index.html"

    def load_analyses(self):
        folder = ROOT / "content/analyses"
        items = []
        for p in sorted(list(folder.glob("*.yml")) + list(folder.glob("*.yaml"))):
            a = load_yaml(p)
            a["slug"] = p.stem
            a["status"] = a.get("status") or "published"
            a["order"] = a.get("order") if a.get("order") is not None else 100
            a["parts"] = a.get("parts") or []
            a["files"] = a.get("files") or []
            items.append(a)
        return sorted(items, key=lambda a: (a["order"], a["slug"]))

    def analysis_href(self, a, lg, root):
        if a.get("page_link"):
            return url(a["page_link"], root)
        return root + f"{self.analysis_dir(lg)}/{a['slug']}/index.html"

    # ---- shared chrome
    def head(self, lg, root, title, desc, page_url, alternates):
        accent = self.cfg.get("accent") or "#14463C"
        alt = "\n".join(f'<link rel="alternate" hreflang="{k}" href="{self.base}{v}">' for k, v in alternates.items())
        image = self.cfg.get("portrait") or ""
        og = f'<meta property="og:image" content="{self.base}{image}">\n' if image.startswith("/") else ""
        custom = ROOT / "assets/custom.css"
        custom_link = f'<link rel="stylesheet" href="{root}assets/custom.css">\n' if custom.exists() else ""
        return f"""<!DOCTYPE html>
<html lang="{lg}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{self.base}{page_url}">
{alt}
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{self.base}{page_url}">
{og}<link rel="stylesheet" href="{root}assets/site.css">
{custom_link}<style>:root {{ --accent: {E(accent)}; }}</style>
</head>
<body>"""

    def header(self, lg, root, current, other_hrefs):
        lab = self.labels[lg]
        home = self.home_href(lg, root)
        links = [
            (home + "#advisory", lab["nav"][0], False),
            (root + self.analysis_dir(lg) + "/index.html", lab["nav"][1], current == "analysis"),
            (home + "#track-record", lab["nav"][2], False),
            (home + "#about", lab["nav"][3], False),
        ]
        if not self.analyses:
            links.pop(1)
        nav = "\n".join(f'      <a href="{h}"' + (' aria-current="page"' if cur else "") + f">{E(t)}</a>" for h, t, cur in links)
        langs = "\n".join(
            f'      <a class="lang" href="{href}" hreflang="{o}" lang="{o}">{E(self.labels[o]["language_name"])}</a>'
            for o, href in other_hrefs.items()
        )
        return f"""<header class="top">
  <div class="wrap">
    <a class="name" href="{home}">{E(self.name)}</a>
    <nav aria-label="{E(lab['nav_label'])}">
{nav}
{langs}
    </nav>
  </div>
</header>"""

    def footer(self, lg):
        lab = self.labels[lg]
        lic = lab["license"].replace("{cc}", CC) if self.cfg.get("license_cc_by", True) else ""
        year = self.cfg.get("copyright_year", "")
        return f"""<footer>
  <div class="wrap">
    <p>{E(lab['footer'])} {lic} © {E(str(year))} {E(self.name)}.</p>
  </div>
</footer>
</body>
</html>
"""

    # ---- pages
    def home_page(self, lg):
        lab, c, cfg = self.labels[lg], self.home.get(lg) or {}, self.cfg
        page_dir = self.home_dir(lg)
        r = prefix(page_dir)
        others = {o: self.home_href(o, r) for o in self.langs if o != lg}
        email, li = cfg.get("email", ""), cfg.get("linkedin", "")
        name = self.name

        areas = "\n".join(f'        <li><b>{E(a.get("title", ""))}</b><span>{E(a.get("text", ""))}</span></li>' for a in c.get("areas") or [])
        rows = "\n".join(
            "            <tr>" + "".join(f"<td>{E(str(t.get(k, '') or ''))}</td>" for k in ("years", "role", "organization", "focus")) + "</tr>"
            for t in c.get("track_record") or []
        )
        th = "".join(f"<th>{E(h)}</th>" for h in lab["table"])
        side = "\n".join(
            f"        <dt>{E(s.get('title', ''))}</dt>\n" + "\n".join(f"        <dd>{inline(i)}</dd>" for i in s.get("items") or [])
            for s in c.get("side") or []
        )
        about = "\n".join(f"        <p>{inline(p)}</p>" for p in c.get("about") or [])

        # featured analysis (optional)
        f = c.get("featured") or {}
        feat_entry = next((a for a in self.analyses if a["slug"] == f.get("analysis")), None)
        featured_html = ""
        if feat_entry or f.get("title"):
            href = self.analysis_href(feat_entry, lg, r) if feat_entry else r + self.analysis_dir(lg) + "/index.html"
            img = url(f.get("image") or (feat_entry or {}).get("thumbnail") or "/assets/img/featured-placeholder.svg", r)
            counts = ""
            for n in (1, 2):
                if f.get(f"count{n}"):
                    cls = "count" if n == 1 else "count second"
                    counts += f'        <p class="{cls}">{count_html(f.get(f"count{n}"))}</p>\n        <p class="count-label">{E(f.get(f"count{n}_label", ""))}</p>\n'
            title = f.get("title") or pick(feat_entry, "title", lg, self.first)
            desc = f.get("description") or pick(feat_entry, "summary", lg, self.first)
            items = "\n".join(f"          <li>{E(x)}</li>" for x in f.get("items") or [])
            items_html = f"\n        <ul>\n{items}\n        </ul>" if items else ""
            note = f'\n        <p class="fnote">{E(f["note"])}</p>' if f.get("note") else ""
            all_link = f'\n        <p class="fnote"><a href="{r}{self.analysis_dir(lg)}/index.html">{E(lab["all_link"])}</a></p>' if self.analyses else ""
            featured_html = f"""
    <figure class="featured" id="analysis">
      <a class="maplink" href="{href}"><img src="{img}" alt="{E(title)}"></a>
      <figcaption>
{counts}        <h2>{E(title)}</h2>
        <p>{E(desc)}</p>{items_html}
        <a class="button" href="{href}">{E(f.get('button') or lab['open'])}</a>{note}{all_link}
      </figcaption>
    </figure>"""

        portrait = url(cfg.get("portrait") or "/assets/img/portrait.svg", r)
        photo = cfg.get("about_photo")
        photo_html = (f'\n        <img class="bio-photo" src="{url(photo, r)}" width="320" height="320" alt="{E(lab["photo_alt"].format(name=name))}">'
                      if photo else "")
        li_btn = f'\n        <a class="button line" href="{li}" rel="noopener">LinkedIn</a>' if li else ""
        li_line = f'<br><a href="{li}" rel="noopener">{E(lab["linkedin_label"])}</a>' if li else ""
        cv_btn = (f'\n        <a class="button line" href="mailto:{email}?subject={E(lab["cv_subject"]).replace(" ", "%20")}">{E(lab["cv_btn"])}</a>'
                  if cfg.get("cv_on_request", True) else "")
        if cfg.get("cv_file"):
            cv_btn = f'\n        <a class="button line" href="{url(cfg["cv_file"], r)}">{E(lab["cv_btn"])}</a>'

        lead_cls = "wrap lead" if featured_html else "wrap lead single"
        track = ""
        if rows or side:
            track = f"""
  <section class="block" id="track-record">
    <div class="wrap split">
      <div>
        <h2>{E(c.get('track_record_title') or lab['nav'][2])}</h2>
        <p class="note">{E(c.get('track_record_intro', ''))}</p>
        <table class="record">
          <thead><tr>{th}</tr></thead>
          <tbody>
{rows}
          </tbody>
        </table>
      </div>
      <dl class="facts">
{side}
      </dl>
    </div>
  </section>"""

        title = f"{name}: {c.get('role', '')}"
        alternates = {o: "/" + (self.home_dir(o) + "/" if self.home_dir(o) else "") for o in self.langs}
        out = self.head(lg, r, title, c.get("summary", "")[:300], alternates[lg], alternates)
        out += "\n" + self.header(lg, r, "home", others) + f"""

<main>
  <div class="{lead_cls}">
    <div>
      <div class="who">
        <img class="portrait" src="{portrait}" width="120" height="120" alt="{E(lab['portrait_alt'].format(name=name))}">
        <div>
          <h1>{E(name)}</h1>
          <p class="role">{E(c.get('role', ''))}</p>
        </div>
      </div>
      <p class="summary">{inline(c.get('summary', ''))}</p>
      <div class="reach top-reach">
        <a class="button" href="mailto:{email}">{E(lab['email_btn'])}</a>{li_btn}{cv_btn}
      </div>

      <ul class="areas" id="advisory">
{areas}
      </ul>
      <p class="formats">{E(c.get('formats', ''))}</p>
    </div>{featured_html}
  </div>
{track}
  <section class="block" id="about">
    <div class="wrap split">
      <div class="bio">
        <h2>{E(lab['about'])}</h2>{photo_html}
{about}
      </div>
      <div>
        <h2>{E(lab['contact'])}</h2>
        <p class="note">{E(c.get('contact_intro', ''))}</p>
        <p><a href="mailto:{email}">{E(email)}</a>{li_line}</p>
        <p class="note">{E(c.get('location', ''))}</p>
      </div>
    </div>
  </section>
</main>

"""
        return out + self.footer(lg)

    def meta_line(self, a, lg):
        country = pick(a, "country", lg, self.first)
        year = str(a.get("year") or "").strip()
        text = E(", ".join(x for x in (country, year) if x))
        if a["status"] == "in-progress":
            text += f' <span class="badge">{E(self.labels[lg]["in_progress"])}</span>'
        return text

    def part_items(self, a, lg, root):
        out = []
        for p in a["parts"]:
            label = pick(p, "label", lg, self.first)
            target = p.get("file") or p.get("link")
            out.append(f'            <li><a href="{url(target, root)}">{E(label)}</a></li>' if target
                       else f'            <li class="off">{E(label)}</li>')
        return "\n".join(out)

    def analysis_index(self, lg):
        lab = self.labels[lg]
        page_dir = self.analysis_dir(lg)
        r = prefix(page_dir)
        others = {o: r + self.analysis_dir(o) + "/index.html" for o in self.langs if o != lg}
        cards, prep = [], []
        for a in self.analyses:
            title = pick(a, "title", lg, self.first)
            if a["status"] == "in-preparation":
                prep.append(f"        <li><b>{E(pick(a, 'country', lg, self.first))}</b><span>{E(title)}</span></li>")
                continue
            href = self.analysis_href(a, lg, r)
            thumb = url(a.get("thumbnail"), r)
            img = f'<a class="work-map" href="{href}"><img src="{thumb}" alt="{E(title)}"></a>' if thumb else '<span class="work-map"></span>'
            parts = self.part_items(a, lg, r)
            parts_html = f'\n          <ul class="work-parts">\n{parts}\n          </ul>' if parts else ""
            cards.append(f"""      <article class="work">
        {img}
        <div>
          <p class="work-meta">{self.meta_line(a, lg)}</p>
          <h3><a href="{href}">{E(title)}</a></h3>
          <p>{E(pick(a, 'summary', lg, self.first))}</p>{parts_html}
          <a class="button" href="{href}">{E(lab['open'])}</a>
        </div>
      </article>""")
        prep_html = ""
        if prep:
            prep_html = f"""
  <section class="block">
    <div class="wrap">
      <h2 class="group">{E(lab['prep'])}</h2>
      <ul class="areas prep">
{chr(10).join(prep)}
      </ul>
    </div>
  </section>"""
        alternates = {o: f"/{self.analysis_dir(o)}/" for o in self.langs}
        out = self.head(lg, r, f"{lab['analysis_title']} | {self.name}", lab["analysis_title"], alternates[lg], alternates)
        out += "\n" + self.header(lg, r, "analysis", others) + f"""
<main>
  <div class="wrap page-head">
    <h1>{E(lab['analysis_title'])}</h1>
  </div>
  <section class="block">
    <div class="wrap">
{chr(10).join(cards)}
    </div>
  </section>{prep_html}
</main>
"""
        return out + self.footer(lg)

    def analysis_page(self, a, lg):
        lab = self.labels[lg]
        page_dir = f"{self.analysis_dir(lg)}/{a['slug']}"
        r = prefix(page_dir)
        others = {o: r + f"{self.analysis_dir(o)}/{a['slug']}/index.html" for o in self.langs if o != lg}
        title, summary = pick(a, "title", lg, self.first), pick(a, "summary", lg, self.first)
        files = [f'          <li><a href="{url(x["file"], r)}">{E(pick(x, "label", lg, self.first) or Path(x["file"]).name)}</a></li>'
                 for x in a["files"] if x.get("file")]
        files_html = (f'\n        <h2>{E(lab["downloads"])}</h2>\n        <ul class="plain">\n' + "\n".join(files) + "\n        </ul>") if files else ""
        parts = self.part_items(a, lg, r)
        parts_html = f'\n        <h2>{E(lab["contents"])}</h2>\n        <ul class="plain">\n{parts}\n        </ul>' if parts else ""
        thumb = url(a.get("thumbnail"), r)
        img_html = f'<img class="detail-img" src="{thumb}" alt="{E(title)}">' if thumb else ""
        alternates = {o: f"/{self.analysis_dir(o)}/{a['slug']}/" for o in self.langs}
        out = self.head(lg, r, f"{title} | {self.name}", summary, alternates[lg], alternates)
        out += "\n" + self.header(lg, r, "analysis", others) + f"""
<main>
  <div class="wrap page-head">
    <p class="work-meta">{self.meta_line(a, lg)}</p>
    <h1>{E(title)}</h1>
    <p class="summary">{E(summary)}</p>
  </div>
  <section class="block">
    <div class="wrap split">
      <div class="bio">
{paragraphs(pick(a, 'body', lg, self.first))}
      </div>
      <div>
        {img_html}{files_html}{parts_html}
      </div>
    </div>
  </section>
</main>
"""
        return out + self.footer(lg)


# ---------------------------------------------------------------- build
def main():
    site = Site()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    generated_roots = {"index.html", "sitemap.xml"} | {lg for lg in site.langs[1:]} | {site.labels[site.first]["analysis_dir"]}
    for item in ROOT.iterdir():
        if item.name in EXCLUDE or item.name in generated_roots:
            continue
        (shutil.copytree if item.is_dir() else shutil.copy2)(item, OUT / item.name)

    def write(rel, text):
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    urls = []
    for lg in site.langs:
        hd = site.home_dir(lg)
        write((hd + "/" if hd else "") + "index.html", site.home_page(lg))
        urls.append("/" + (hd + "/" if hd else ""))
        if site.analyses:
            write(f"{site.analysis_dir(lg)}/index.html", site.analysis_index(lg))
            urls.append(f"/{site.analysis_dir(lg)}/")
        for a in site.analyses:
            if a["status"] == "in-preparation":
                continue
            if a.get("page_link"):
                urls.append("/" + a["page_link"].lstrip("/").replace("index.html", ""))
            else:
                write(f"{site.analysis_dir(lg)}/{a['slug']}/index.html", site.analysis_page(a, lg))
                urls.append(f"/{site.analysis_dir(lg)}/{a['slug']}/")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "\n".join(f"  <url><loc>{site.base}{u}</loc></url>" for u in dict.fromkeys(urls)) + "\n</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site.base}/sitemap.xml\n")
    domain = site.base.replace("https://", "").replace("http://", "")
    if domain:
        write("CNAME", domain + "\n")
    print(f"Built {len(site.langs)} language(s), {len(site.analyses)} analyses into {OUT}")


if __name__ == "__main__":
    main()
