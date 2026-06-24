# WebMaster

A desktop website auditor. Enter a hosted or local development site URL and
get an SEO + technical health report: broken links, meta tags, heading
structure, image ALT coverage, sitemap/robots checks, basic page speed,
internal/external link maps, and SSL certificate status.

Built with **PySide6** (desktop UI), an **aiohttp** async crawler,
**BeautifulSoup + lxml** parsing, **SQLite** history, and **openpyxl** for
Excel/CSV report export.

## What it checks

| Check | Details |
|-------|---------|
| **SEO issues** | Missing/short/long `<title>`, missing/short/long meta description, missing/multiple `<h1>`, skipped heading levels, `noindex` |
| **Broken links** | Crawls internal pages; HEAD-checks every internal & external link for 4xx/5xx/transport errors |
| **Meta tags** | Title, description, robots, canonical + all `name`/`property` meta collected |
| **Heading structure** | Full H1–H6 outline per page with order validation |
| **Image ALT tags** | Counts images missing meaningful `alt` text |
| **sitemap.xml** | Discovered via robots.txt + default path; validates `<urlset>`/`<sitemapindex>` and counts URLs |
| **robots.txt** | Presence, `Sitemap:` directives, `Disallow: /` warning |
| **Page speed (basic)** | Per-page response time + transfer size, flags slow/heavy pages |
| **Internal/External links** | Classified per page and aggregated |
| **SSL certificate** | HTTPS usage, validity, issuer, expiry countdown |

## Requirements

- Python 3.12+
- See [requirements.txt](requirements.txt)

```bash
pip install -r requirements.txt
```

> **Note on pandas:** the export layer uses `openpyxl` directly rather than
> pandas. pandas requires numpy, whose compiled DLL is blocked by some Windows
> Application Control / Smart App Control policies — using openpyxl keeps
> exports working on locked-down machines with no native dependencies.

## Usage

### Desktop UI

```bash
python main.py
```

Enter a URL (e.g. `https://example.com` or `http://localhost:3000`), adjust
max pages / depth / concurrency, and click **Run Audit**. Browse results in the
**Overview**, **Issues**, **Pages**, **Broken Links**, and **History** tabs,
then **Export Excel** or **Export Issues CSV**.

### Command line (headless)

```bash
python main.py https://example.com --max-pages 50 --out report.xlsx
```

Options: `--max-pages`, `--max-depth`, `--concurrency`, `--no-external`
(skip external link checks), `--out` (Excel output path).

## Building a Windows executable

Two ways to package the app for end users:

### 1. Standalone portable .exe

```bash
build_exe.bat
```

Produces **`dist\WebMaster.exe`** — a single ~55 MB file that runs on any
Windows 10/11 machine with no Python install. Just double-click it.
(Equivalent to `python -m PyInstaller WebMaster.spec --noconfirm --clean`.)

> numpy/pandas are excluded from the build on purpose — the app doesn't use
> them, and bundling numpy would pull in the DLL that's blocked here.

### 2. One-click installer (Setup.exe)

Requires [Inno Setup](https://jrsoftware.org/isdl.php) (install once:
`winget install JRSoftware.InnoSetup`).

```bash
build_exe.bat                                   REM 1) build dist\WebMaster.exe
iscc installer\WebMaster.iss                    REM 2) compile the installer
```

Produces **`installer\Output\WebMaster-Setup.exe`** — a wizard installer that
adds Start Menu + desktop shortcuts and registers an uninstaller in
Add/Remove Programs. Installs per-user (no admin rights needed).

## Project layout

```
main.py                     entry point (GUI + CLI)
webmaster/
  config.py                 tunable constants & CrawlOptions
  models.py                 result dataclasses (AuditReport, PageResult, …)
  util.py                   URL normalization helpers
  crawler.py                async aiohttp crawler + link checker
  audit.py                  orchestrator (crawl + SSL + robots + sitemap)
  storage.py                SQLite history (~/.webmaster/webmaster.db)
  export.py                 multi-sheet Excel + CSV export (openpyxl)
  analyzers/
    seo.py                  per-page SEO rules
    links.py                link & image extraction
    robots.py               robots.txt & sitemap.xml checks
    ssl_check.py            TLS certificate inspection
  ui/
    main_window.py          PySide6 main window
    worker.py               QThread audit worker
    theme.py                modern light QSS theme + palette
    assets/                 app icon (icon.ico/.png/.svg + embedded PNG)
tools/
  make_icon.py              regenerate the app icon from SVG
```

## Appearance & icon

The UI uses a light/white modern theme defined in
[webmaster/ui/theme.py](webmaster/ui/theme.py) (Fusion base + QSS: white cards,
indigo accent, rounded corners, flat tabs). The app icon is a magnifying glass
over an analytics bar chart. To tweak the icon, edit the SVG in
[tools/make_icon.py](tools/make_icon.py) and run:

```bash
python tools/make_icon.py     # regenerates icon.ico/.png + embedded data
```

then rebuild the exe so the new icon is embedded.

Audit history is stored in SQLite at `~/.webmaster/webmaster.db`.
