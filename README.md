# shwetamohandas.com

Shweta Mohandas's personal site, built with Jekyll and served by GitHub Pages from `master`.

## Where things live

- `index.md`: the homepage bio. The tagline under her name is in its front matter.
- `_config.yml`: site title, SEO description, header links and contact details.
- `_data/writing.json`: everything on the Writing page. Set `"featured": true` to show an entry under Selected Writing on the homepage.
- `_data/speaking.json` and `_data/media.json`: the Speaking and Media pages.
- `_works/`: one page per archived piece of writing, at `/writing/<file name>/`. The body of each file is the abstract shown on the page and can be edited by hand. To make pages for new entries in `_data/writing.json`, run `python3 -I _archive/tools/build_work_pages.py` (it leaves existing pages alone).
- `assets/writing/cis/`: archived copies of her work first published by the Centre for Internet and Society, described in `_data/cis_archive.json`.
- `assets/css/style.css`: all styles, plain CSS with colour and type tokens at the top.

Fonts are Newsreader (headings) and Inter (text), loaded from Google Fonts.

## Search

- `sitemap.xml` lists every page, every piece of writing and every archived PDF; `robots.txt` points to it.
- `_includes/seo-extra.html` adds structured data (Person on the homepage, Report or Article on each piece of writing) and Google Scholar tags on reports and policy submissions.
- Her profile details for search engines are under `person:` in `_config.yml`.
- To verify the site in Google Search Console or Bing Webmaster Tools, put the code under `webmaster_verifications:` in `_config.yml`.

## Preview locally

```bash
bundle exec jekyll serve
```
