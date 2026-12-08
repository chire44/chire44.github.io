# Consultant website template

A static, bilingual-ready professional website for independent consultants: profile, advisory areas, track record, analyses and publications. Free to run (GitHub Pages + Cloudflare); the only cost is the domain. Content is edited through **Pages CMS** (app.pagescms.org).

## What is in the repository
| Path | What it is | Who edits it |
|---|---|---|
| `content/site.yml` | Name, web address, email, LinkedIn, photos, accent colour, languages | Pages CMS → Site settings |
| `content/home.yml` | Home page text, one block per language | Pages CMS → Home page |
| `content/analyses/*.yml` | One file per analysis or publication | Pages CMS → Analyses |
| `content/labels.yml` | Optional overrides of menu names and footer text | By hand (rarely) |
| `uploads/` | Images, PDFs, data files uploaded through the CMS | Pages CMS → Uploads |
| `assets/` | Stylesheet, self-hosted fonts (IBM Plex, SIL OFL), placeholder images | Builder only |
| `assets/custom.css` | Optional per-client design adjustments, loaded after `site.css` | Builder only |
| `build/build.py` | Generates the pages into `_site/` | Builder only |
| `build/make_cms_config.py` | Writes `.pages.yml` to match the languages in `site.yml` | Builder only (run after setting languages) |
| `.github/workflows/deploy.yml` | Builds and publishes on every commit | Nobody |

## Generated pages
- First language at `/`, other languages at `/<code>/` (e.g. `/ro/`)
- Analysis index at `/<analysis_dir>/` (`analysis`, `analize`, `analyses`, `analysen`), and a page per analysis at `/<analysis_dir>/<short-name>/` unless the entry points to a hand-built page (`page_link`)
- `sitemap.xml`, `robots.txt`, `CNAME` (from `domain` in `site.yml`)
- Supported interface languages out of the box: en, ro, fr, de (add others in `build/build.py` → `DEFAULT_LABELS`)

## Local preview
```
pip install pyyaml
python3 build/build.py      # writes _site/ ; open _site/index.html in a browser
```

## Rules of thumb
- One accent colour per client; set it in Site settings. Larger design changes go in `assets/custom.css`.
- Put `*asterisks*` around publication titles to show them in italics.
- An analysis with status *In preparation* appears as a title only; *Work in progress* gets a badge.
- Never change an analysis's short name after publishing: it is its web address.
