<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Institut-du-Numerique-Responsable/.github/main/profile/assets/inr-logo-horizontal-blanc.svg">
    <img src="https://raw.githubusercontent.com/Institut-du-Numerique-Responsable/.github/main/profile/assets/inr-logo-horizontal-couleur.svg" alt="Institut du Numérique Responsable" width="300">
  </picture>
</p>

🇫🇷 [Lire en français](README.md)

# Sustainable IT toolbox

[![Licence: MIT + CC BY 4.0](https://img.shields.io/badge/Licence-MIT%20%2B%20CC%20BY%204.0-yellow.svg)](https://creativecommons.org/licenses/by/4.0/)
[![Version](https://img.shields.io/github/v/release/Institut-du-Numerique-Responsable/boite_a_outils?label=Version)](https://github.com/Institut-du-Numerique-Responsable/boite_a_outils/releases)
[![CI](https://github.com/Institut-du-Numerique-Responsable/boite_a_outils/actions/workflows/validate-data.yml/badge.svg)](https://github.com/Institut-du-Numerique-Responsable/boite_a_outils/actions/workflows/validate-data.yml)
[![HTML/CSS/JS](https://img.shields.io/badge/Tech-HTML%2FCSS%2FJS-blue.svg)]()
[![Tools](https://img.shields.io/badge/Tools-355_FR_%7C_341_EN_%7C_341_NL-orange.svg)]()

Static site of the sustainable IT toolbox of the [Institut du Numérique Responsable](https://institutnr.org).
Published at <https://sustainableit-tools.isit-europe.org/>.

**373 resources in French, 359 in English and 359 in Dutch**: sustainable IT tools, guides,
reference frameworks, training courses and legislation, classified by theme, target
audience, type and access mode.

## What it is

HTML, CSS and JavaScript. No database, no PHP, no framework, no
third-party library, no downloaded font. Search and filters run in
the browser from a JSON file. The site sets no cookies.

The site replaces a PHP + MySQL application from 2022, whose archive is kept outside the repository
(`../inr-sustainableit-tools-ARCHIVE-php-2026-08-15.tar.gz`).

## Organisation

```
www/                 the site to publish: copy its content to the web root
  data/*.json        source of truth for the catalogue, edited directly
  assets/            style.css, app.js, matomo.js, logo
  outils/ themes/    generated pages, one per resource and per theme
  en/                English version (ISIT logo)
  nl/                Dutch version (359 translated entries, under review)
  data/tools-{es,de}.json  catalogues reserved for future translations
tools/               maintenance scripts and reports: not published
```

## Editing the catalogue

Edit `www/data/tools-fr.json`, then:

```bash
python3 tools/verifier_donnees.py    # structure, identifiers, URLs
python3 tools/generer_pages.py       # entries, themes, sitemap, llms.txt, asset versions
python3 tools/verifier_seo.py        # data ↔ pages ↔ sitemap consistency
python3 tools/precompresser.py       # .br and .gz archives
```

Details of the fields and the other scripts: [`tools/README.md`](tools/README.md).

## Testing

```bash
cd www && python3 -m http.server 8765     # terminal 1
npm install --no-save jsdom && node tools/test-site.mjs   # terminal 2
```

51 assertions: search, facets, sorting, pagination, legal entries, accessibility.

## Languages and translations

French, English and Dutch are published. The Dutch catalogue has
359 translated entries and remains open to editorial review. Spanish and German are
prepared but do not appear in the menu yet. A language becomes public after validation
of its entries, themes and SEO metadata.

## Contributing

Contributions go through a Pull Request to `main`. Contributors can
propose corrections, new resources or translation improvements.
Details of the data format, checks and procedure are available in
[`CONTRIBUTING.md`](CONTRIBUTING.md). Data changes must come with
the generated pages and pass the validators before review.

The code owners are defined in [`.github/CODEOWNERS`](.github/CODEOWNERS):
`@gridboy`, `@Guillaume-INR`, `@vcourbou` and `@vincentcourboulay`.

## Documentation

- [Contribution guide](CONTRIBUTING.md)
- [Maintenance tools documentation](tools/README.md)
- [Multilingual and SEO specification](docs/superpowers/specs/2026-08-28-multilingual-seo-design.md)
- [Review points for the NL translations](TRANSLATION_REVIEW.md)

The CI automatically checks the catalogue structure, the links, the SEO, the multilingual
pages and the Python tests on each Pull Request and each update of `main`.

The French pages use the INR logo. The pages in the other languages use
the neutral ISIT logo (Institute for Sustainable IT).

## Licence and credits

Editorial content © Institut du Numérique Responsable. The listed resources belong
to their respective authors; the site gives their name, a description and a link.

The repository is distributed under a dual licence:

- [MIT](LICENSE) for the HTML, CSS and JavaScript code and the scripts;
- [CC BY 4.0](LICENSE-CC-BY-4.0) for the editorial texts, translations, selections and data.

The CC BY 4.0 licence allows copying, modification and redistribution, including
commercial, with attribution and an indication of changes. The rights of the authors of
external resources remain unchanged.
