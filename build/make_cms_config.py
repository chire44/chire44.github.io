#!/usr/bin/env python3
"""
Writes .pages.yml (the Pages CMS forms) to match the languages listed in content/site.yml.
Run it once after setting the client's languages, and again if the languages change:

    python3 build/make_cms_config.py
"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
LANG_NAMES = {"en": "English", "ro": "Romanian", "fr": "French", "de": "German", "ru": "Russian", "uk": "Ukrainian", "es": "Spanish", "it": "Italian"}


def per_lang(name, label, ftype, langs, **extra):
    """One field per language, e.g. title_en, title_ro."""
    return [dict(name=f"{name}_{lg}", label=f"{label} ({LANG_NAMES.get(lg, lg)})", type=ftype, **extra) for lg in langs]


def home_fields():
    return [
        dict(name="role", label="Role line", type="string"),
        dict(name="summary", label="Summary paragraph", type="text"),
        dict(name="areas", label="Advisory areas", type="object", list={"collapsible": True},
             fields=[dict(name="title", label="Title", type="string"), dict(name="text", label="One-line description", type="text")]),
        dict(name="formats", label="Engagement formats line", type="string"),
        dict(name="featured", label="Featured analysis (optional, shown next to the profile)", type="object", fields=[
            dict(name="analysis", label="Short name of the analysis to feature", type="string"),
            dict(name="image", label="Image (optional; otherwise the analysis thumbnail)", type="image"),
            dict(name="count1", label="Headline figure, e.g. 412 to 160 (optional)", type="string"),
            dict(name="count1_label", label="Headline figure caption", type="string"),
            dict(name="count2", label="Second figure (optional)", type="string"),
            dict(name="count2_label", label="Second figure caption", type="string"),
            dict(name="title", label="Title (optional; otherwise the analysis title)", type="string"),
            dict(name="description", label="Description (optional)", type="text"),
            dict(name="items", label="Bullet list", type="string", list=True),
            dict(name="button", label="Button text", type="string"),
            dict(name="note", label="Note under the button", type="string"),
        ]),
        dict(name="track_record_title", label="Track record heading", type="string"),
        dict(name="track_record_intro", label="Track record intro line", type="string"),
        dict(name="track_record", label="Track record rows", type="object", list={"collapsible": True}, fields=[
            dict(name="years", label="Years", type="string"), dict(name="role", label="Role", type="string"),
            dict(name="organization", label="Organization", type="string"), dict(name="focus", label="Focus", type="text")]),
        dict(name="side", label="Side column (education, languages, boards, publications)", type="object", list={"collapsible": True}, fields=[
            dict(name="title", label="Heading", type="string"),
            dict(name="items", label="Lines (put *asterisks* around titles for italics)", type="string", list=True)]),
        dict(name="about", label="About paragraphs", type="text", list=True),
        dict(name="contact_intro", label="Contact intro", type="string"),
        dict(name="location", label="Location line", type="string"),
    ]


def main():
    site = yaml.safe_load((ROOT / "content/site.yml").read_text(encoding="utf-8")) or {}
    langs = site.get("languages") or ["en"]
    first = langs[0]

    analyses_fields = [
        dict(name="short_name", label="Short name (web address)", type="string", required=True,
             description="Lowercase words joined by hyphens, e.g. health-expenditure-review. Do not change after publishing."),
        dict(name="status", label="Status", type="select", default="published", options={"values": [
            {"value": "published", "label": "Published"},
            {"value": "in-progress", "label": "Work in progress (shown with a badge)"},
            {"value": "in-preparation", "label": "In preparation (title only, no page)"}]}),
        dict(name="order", label="Position on the Analysis page", type="number", default=50, description="Lower numbers appear first."),
        *per_lang("title", "Title", "string", langs),
        *per_lang("country", "Country", "string", langs),
        dict(name="year", label="Year", type="string"),
        *per_lang("summary", "Short description", "text", langs),
        dict(name="thumbnail", label="Thumbnail image", type="image", description="A map, chart or cover page. Landscape works best."),
        *per_lang("body", "Page text", "text", langs),
        dict(name="files", label="Downloads", type="object", list={"collapsible": True}, fields=[
            *per_lang("label", "Label", "string", langs), dict(name="file", label="File", type="file")]),
        dict(name="parts", label="Contents list", type="object", list={"collapsible": True},
             description="Give a link or a file; leave both empty to show the item as inactive.", fields=[
                 *per_lang("label", "Label", "string", langs),
                 dict(name="link", label="Link (page on this site or full web address)", type="string"),
                 dict(name="file", label="Or an uploaded file", type="file")]),
        dict(name="page_link", label="Custom page (advanced)", type="string",
             description="Only for hand-built pages. Leave empty to use the standard generated page."),
    ]

    config = {
        "media": [{"name": "uploads", "label": "Uploads", "input": "uploads", "output": "/uploads", "rename": "safe"}],
        "content": [
            {"name": "analyses", "label": "Analyses", "type": "collection", "path": "content/analyses", "format": "yaml",
             "filename": "{fields.short_name}.yml", "view": {"primary": f"title_{first}", "fields": [f"title_{first}", "status", "order"]},
             "fields": analyses_fields},
            {"name": "home", "label": "Home page", "type": "file", "path": "content/home.yml", "format": "yaml",
             "fields": [dict(name=lg, label=LANG_NAMES.get(lg, lg), type="object", fields=home_fields()) for lg in langs]},
            {"name": "settings", "label": "Site settings", "type": "file", "path": "content/site.yml", "format": "yaml", "fields": [
                dict(name="name", label="Name", type="string"),
                dict(name="email", label="Contact email", type="string"),
                dict(name="linkedin", label="LinkedIn address (optional)", type="string"),
                dict(name="portrait", label="Portrait (square)", type="image"),
                dict(name="about_photo", label="Second photo for About (optional)", type="image"),
                dict(name="cv_file", label="CV file (optional; otherwise 'Request full CV' opens an email)", type="file"),
                dict(name="accent", label="Accent colour (hex, e.g. #14463C)", type="string"),
                dict(name="domain", label="Web address (https://...)", type="string", hidden=True),
                dict(name="languages", label="Languages", type="string", list=True, hidden=True),
                dict(name="cv_on_request", label="Show 'Request full CV'", type="boolean"),
                dict(name="license_cc_by", label="Publish texts under CC BY 4.0", type="boolean"),
                dict(name="copyright_year", label="Copyright year", type="string"),
            ]},
        ],
    }

    class Dumper(yaml.SafeDumper):
        def ignore_aliases(self, data):
            return True

    header = "# Pages CMS configuration. Generated by build/make_cms_config.py from the languages in content/site.yml.\n"
    (ROOT / ".pages.yml").write_text(header + yaml.dump(config, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")
    print(f"Wrote .pages.yml for languages: {', '.join(langs)}")


if __name__ == "__main__":
    main()
