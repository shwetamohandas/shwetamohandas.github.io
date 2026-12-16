# shwetamohandas.com

Shweta Mohandas's personal site, built with Jekyll and served by GitHub Pages from `master`.

## Where things live

- `index.md`: the homepage bio. The tagline under her name is in its front matter.
- `_config.yml`: site title, SEO description, header links and contact details.
- `_data/writing.json`: everything on the Writing page. Set `"featured": true` to show an entry under Selected Writing on the homepage.
- `_data/speaking.json` and `_data/media.json`: the Speaking and Media pages.
- `assets/writing/cis/`: archived copies of her work first published by the Centre for Internet and Society, described in `_data/cis_archive.json`.
- `assets/css/style.css`: all styles, plain CSS with colour and type tokens at the top.

Fonts are Newsreader (headings) and Inter (text), loaded from Google Fonts.

## Preview locally

```bash
bundle exec jekyll serve
```
