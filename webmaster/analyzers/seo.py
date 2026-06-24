"""Per-page SEO / content analysis.

Parses the HTML of one fetched page, fills in the content fields on the
PageResult, and appends Issue objects for every problem found.
"""

from __future__ import annotations

from bs4 import BeautifulSoup

from .. import config
from ..models import Issue, PageResult, Severity
from ..util import resolve_url, truncate
from .links import extract_images, extract_links


def _meta_content(soup: BeautifulSoup, *, name: str = "", prop: str = "") -> str:
    if name:
        tag = soup.find("meta", attrs={"name": name})
    else:
        tag = soup.find("meta", attrs={"property": prop})
    if tag and tag.get("content"):
        return tag["content"].strip()
    return ""


def analyze_page_seo(page: PageResult, html: str) -> None:
    """Populate ``page`` with parsed content and SEO issues (in place)."""
    soup = BeautifulSoup(html, "lxml")

    # --- Title --------------------------------------------------------------
    title_tag = soup.find("title")
    page.title = title_tag.get_text(strip=True) if title_tag else ""

    # --- Meta description / robots / canonical ------------------------------
    page.meta_description = _meta_content(soup, name="description")
    page.meta_robots = _meta_content(soup, name="robots")
    canonical_tag = soup.find("link", attrs={"rel": "canonical"})
    if canonical_tag and canonical_tag.get("href"):
        page.canonical = resolve_url(page.url, canonical_tag["href"])

    # Collect a handful of useful meta tags for the report.
    for tag in soup.find_all("meta"):
        key = tag.get("name") or tag.get("property")
        if key and tag.get("content"):
            page.meta_tags[key.lower()] = tag["content"].strip()

    # --- Headings -----------------------------------------------------------
    for level in range(1, 7):
        tag = f"h{level}"
        page.headings[tag] = [
            h.get_text(strip=True) for h in soup.find_all(tag)
        ]

    # --- Images & links -----------------------------------------------------
    page.images = extract_images(soup, page.url)
    page.links = extract_links(soup, page.url)

    _evaluate(page)


def _add(page: PageResult, code: str, message: str, severity: Severity,
         detail: str = "") -> None:
    page.issues.append(
        Issue(
            category="SEO",
            code=code,
            message=message,
            severity=severity,
            url=page.url,
            detail=detail,
        )
    )


def _evaluate(page: PageResult) -> None:
    """Run the SEO rule checks against the populated page."""
    # Title checks
    if not page.title:
        _add(page, "missing_title", "Page has no <title>", Severity.ERROR)
    else:
        n = len(page.title)
        if n < config.TITLE_MIN_LEN:
            _add(page, "short_title",
                 f"Title is very short ({n} chars)", Severity.WARNING,
                 truncate(page.title))
        elif n > config.TITLE_MAX_LEN:
            _add(page, "long_title",
                 f"Title is long ({n} chars), may be truncated in SERPs",
                 Severity.WARNING, truncate(page.title))

    # Meta description checks
    if not page.meta_description:
        _add(page, "missing_meta_description",
             "Missing meta description", Severity.WARNING)
    else:
        n = len(page.meta_description)
        if n < config.META_DESC_MIN_LEN:
            _add(page, "short_meta_description",
                 f"Meta description short ({n} chars)", Severity.INFO)
        elif n > config.META_DESC_MAX_LEN:
            _add(page, "long_meta_description",
                 f"Meta description long ({n} chars)", Severity.INFO)

    # H1 checks
    h1s = page.headings.get("h1", [])
    if len(h1s) == 0:
        _add(page, "missing_h1", "Page has no <h1>", Severity.WARNING)
    elif len(h1s) > 1:
        _add(page, "multiple_h1",
             f"Page has {len(h1s)} <h1> tags (expected 1)", Severity.WARNING)

    # Heading order: warn if an h-level is skipped (e.g. h1 -> h3).
    present = [lvl for lvl in range(1, 7) if page.headings.get(f"h{lvl}")]
    for earlier, later in zip(present, present[1:]):
        if later - earlier > 1:
            _add(page, "heading_skip",
                 f"Heading levels skip from h{earlier} to h{later}",
                 Severity.INFO)
            break

    # Image alt checks
    missing = page.images_missing_alt
    if missing:
        _add(page, "images_missing_alt",
             f"{len(missing)} of {len(page.images)} images missing alt text",
             Severity.WARNING,
             ", ".join(truncate(i.src, 60) for i in missing[:5]))

    # noindex detection
    if "noindex" in page.meta_robots.lower():
        _add(page, "noindex",
             "Page is marked noindex (won't be indexed)", Severity.INFO)

    # Performance (computed from the fetch, not the HTML)
    if page.response_time > config.SLOW_PAGE_THRESHOLD:
        page.issues.append(Issue(
            category="Performance", code="slow_page",
            message=f"Slow response ({page.response_time:.2f}s)",
            severity=Severity.WARNING, url=page.url))
    if page.size_bytes > config.HEAVY_PAGE_THRESHOLD:
        page.issues.append(Issue(
            category="Performance", code="heavy_page",
            message=f"Large page ({page.size_bytes / 1_000_000:.1f} MB)",
            severity=Severity.INFO, url=page.url))
