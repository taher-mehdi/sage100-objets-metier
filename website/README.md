# PySage100 documentation website

The documentation portal for **PySage100**, the `sage100` Python package for
Sage 100 (France) Objets Métiers. It is built with Next.js (Pages Router,
static export), TypeScript, React 18, Carbon by Sage and MDX.

PySage100 is an independent community project. It is not developed, endorsed
or supported by Sage. This site uses Carbon (Apache-2.0) but not Sage's logos
or proprietary fonts.

## What is where

```
website/
  content/                  all prose, as MDX (no React knowledge needed)
    docs/versions.json      documentation versions (latest served at /docs)
    docs/<version>/         doc pages + _nav.json (sidebar order)
    tutorials/              tutorials (ordered by the `order` frontmatter)
    pages/                  compatibility.mdx, faq.mdx (FAQ items in frontmatter)
    home/                   homepage quick-start and capability list
  scripts/
    extract_api.py          library source -> src/generated/{api,meta,examples}.json
    verify_examples.py      runs every ```python block against the library
    build-search-index.mjs  search index, sitemap.xml, robots.txt, icon fonts (prebuild)
    check-links.mjs         checks internal links and anchors in out/
    generate-images.mjs     social preview images and apple-touch icon
  src/
    pages/                  routes (Pages Router)
    components/             layout, mdx, reference, search, seo, icons
    config/site.ts          URLs and flags, all from NEXT_PUBLIC_* variables
    config/reference-groups.json  how modules are grouped in the API reference
    generated/              output of extract_api.py (committed)
    styles/globals.css      site styles on top of Carbon
  public/                   favicon, social images; generated files are git-ignored
```

The site never imports or runs the Python library. The API reference is
produced by reading the library source with Python's `ast` module.

## Requirements

- Node.js 20.9 or newer (tested with Node 24)
- Python 3.11+ for the two Python scripts (no Sage, no pywin32, any OS)
- The library checkout. The scripts look for it in this order:
  `$SAGE100_LIBRARY_PATH`, the parent folder when this folder is
  `<repo>/website`, then a sibling `../sage100-objets-metier`. A path can also
  be passed as the first argument.

## Local development

```bash
cd website
npm ci
cp .env.example .env.local     # optional, defaults work locally
npm run search-index           # once, so search works in dev
npm run dev                    # http://localhost:3000
```

## Scripts

| Command | What it does |
|---|---|
| `npm run dev` | Development server |
| `npm run build` | Prebuild (search index, sitemap, robots, fonts) and static export to `out/` |
| `npm run lint` | ESLint (Next.js core-web-vitals + TypeScript rules) |
| `npm run typecheck` | `tsc --noEmit` |
| `npm run check-links` | Internal links and anchors in `out/` (after a build); `-- --external` lists external URLs |
| `npm run api:extract` | Regenerate the API reference data from the library source |
| `npm run docs:verify` | Execute every documentation example against the library |
| `npm run images` | Regenerate `public/og/*.png` and `apple-touch-icon.png` |

## How the examples are verified

`scripts/verify_examples.py` collects every ```python block in `content/`
plus the library's `examples/` folder and runs it against the real library
code, with Sage's COM server replaced by the test suite's fake backend
(`tests/fakes.py`). Fake records are built from each wrapper's declared Sage
fields, so a misspelt attribute, a method that does not exist or a wrong
argument count fails the run. Fence options:

| Meta | Meaning |
|---|---|
| `context="cpta"` / `context="cial"` | Snippet uses an already-open accounting / commercial connection |
| `raises="SageConfigurationError"` | Snippet must raise this exception |
| `norun` | Only imports and attribute names are checked (e.g. code that needs real threads or Sage) |
| `title="file.py"` | File name shown above the block |

This proves the examples match the API. It does **not** prove behaviour on a
real Sage installation, which nobody has verified yet; the site says so.

## Updating content

- **A doc page:** edit or add `content/docs/<version>/<slug>.mdx` (frontmatter
  `title` and `description` are required) and list it in `_nav.json`.
- **A new docs version:** copy the version folder, add an entry to
  `versions.json`, and set `latest` on exactly one version. Older versions are
  served under `/docs/<version>/…`.
- **The API reference:** change docstrings in the library, then run
  `npm run api:extract` and commit `src/generated/`.
- Components available in MDX: `Callout`, `Status`, `Card`, `CardGrid`,
  `ArchitectureDiagram`, `FaqList`, `CompatibilityReportButton`.

Run `npm run docs:verify`, `npm run build` and `npm run check-links` before
opening a pull request. CI runs them too (`.github/workflows/website.yml` in
the library repository).

## Configuration

All settings are public build-time variables (see `.env.example`). Never put
secrets in them: they are inlined into the static pages.

| Variable | Default | Purpose |
|---|---|---|
| `NEXT_PUBLIC_SITE_URL` | `http://localhost:3000` | Canonical URLs, Open Graph, sitemap, robots.txt |
| `NEXT_PUBLIC_GITHUB_REPO` | `taher-mehdi/sage100-objets-metier` | Every GitHub link (issues, templates, edit links) |
| `NEXT_PUBLIC_GITHUB_DISCUSSIONS` | `false` | `true` routes questions to GitHub Discussions |
| `NEXT_PUBLIC_FORUM_URL` | empty | Discourse forum URL; when set it becomes the place for questions |
| `NEXT_PUBLIC_PYPI_URL` | empty | Shows a PyPI link once the package is published |

### Community forum

No custom forum backend is included. The recommended path is a hosted
[Discourse](https://www.discourse.org/) instance (Discourse offers free hosting
to qualifying open-source projects) with the categories listed on the
community page. Set `NEXT_PUBLIC_FORUM_URL` and rebuild. Until then, questions
go to GitHub Discussions (if enabled) or GitHub Issues.

## Deployment

The site is a fully static export (`out/`), so any static host works.

**Vercel**

1. Import the repository and set **Root Directory** to `website`.
2. Framework preset: Next.js. Build command `npm run build`, output directory
   `out` (Vercel detects static exports automatically).
3. Add the environment variables above, at least `NEXT_PUBLIC_SITE_URL` with
   the production URL.
4. The library source must be present at build time only if you regenerate
   the API reference; the committed `src/generated/` files are used otherwise.

**Other hosts (GitHub Pages, Netlify, S3, …):** run `npm run build` and serve
`out/`. Configure the host to serve `/page` from `page.html` (clean URLs) and
`404.html` for missing pages.

## Design decisions and known caveats

- **Carbon tokens.** Carbon v164 needs both `CarbonProvider` (legacy theme
  tokens) and `TokensWrapper` (global design tokens, including in portals such
  as dialogs). Both are set up in `src/pages/_app.tsx`.
- **styled-components on the server.** `next.config.mjs` lists `carbon-react`
  and `styled-components` in `transpilePackages`, so `_document.tsx` collects
  Carbon's styles into the static HTML. Without it, pages render unstyled
  until JavaScript loads. The inlined CSS is large (about 160 KB per page
  before compression), mostly design tokens.
- **React 18.** Carbon supports React 17/18, so the site uses React 18 with
  Next.js 16 (Next.js 14 had unpatched critical advisories). Next.js 16 prints
  a deprecation warning for React 18; upgrade both when Carbon supports React 19.
- **Fonts.** Inter and JetBrains Mono (both open source, self-hosted through
  `@fontsource`) replace Sage's proprietary UI font via Carbon's
  `--global-font-families-*` tokens. Carbon's icon font is copied from
  `node_modules` at build time.
- **Dark mode** is not offered. Carbon's dark mode is an opt-in that does not
  cover all of the legacy tokens the components still use, so a clean result
  was not possible. `TokensWrapper`'s `modeSupportOptIn` is the place to start
  if this changes.
- **Code highlighting** uses Shiki's `github-light-high-contrast` theme, which
  passes WCAG AA contrast on the code background.
- **`npm audit`** reports 3 high-severity findings, all from one `happy-dom` advisory (SSRF when parsing untrusted HTML), pulled in by Carbon's
  rich-text editor dependency (`@lexical/headless`). This site does not use
  that editor, and nothing runs server-side in production.
