"""robots.txt and sitemap.xml discovery and basic validation."""

from __future__ import annotations

import re
from urllib.parse import urljoin

import requests

from .. import config
from ..models import ResourceCheck

_SITEMAP_IN_ROBOTS = re.compile(r"(?im)^\s*sitemap:\s*(\S+)\s*$")


def _fetch(url: str, timeout: int) -> tuple[int | None, str, str]:
    """Return (status, text, error) for a GET request."""
    try:
        resp = requests.get(
            url, timeout=timeout,
            headers={"User-Agent": config.USER_AGENT},
            allow_redirects=True,
        )
        return resp.status_code, resp.text, ""
    except requests.RequestException as exc:
        return None, "", str(exc)


def check_robots(base_url: str, timeout: int = config.DEFAULT_TIMEOUT) -> ResourceCheck:
    """Fetch and lightly validate robots.txt at the site root."""
    url = urljoin(base_url, "/robots.txt")
    status, text, error = _fetch(url, timeout)
    check = ResourceCheck(url=url, status=status)

    if error:
        check.notes.append(f"Request error: {error}")
        return check
    if status != 200:
        check.notes.append(f"robots.txt not found (HTTP {status}).")
        return check

    # A robots.txt that returns HTML is usually a soft-404.
    if "<html" in text[:500].lower():
        check.notes.append("Response looks like HTML, not a robots.txt file.")
        return check

    check.found = True
    check.content = text
    sitemaps = _SITEMAP_IN_ROBOTS.findall(text)
    if sitemaps:
        check.notes.append(f"Declares {len(sitemaps)} sitemap(s).")
    else:
        check.notes.append("No Sitemap: directive found in robots.txt.")
    if re.search(r"(?im)^\s*disallow:\s*/\s*$", text):
        check.notes.append("Warning: 'Disallow: /' blocks the entire site.")
    return check


def discover_sitemap_urls(base_url: str, robots: ResourceCheck | None) -> list[str]:
    """Return candidate sitemap URLs from robots.txt plus common defaults."""
    urls: list[str] = []
    if robots and robots.content:
        urls.extend(_SITEMAP_IN_ROBOTS.findall(robots.content))
    default = urljoin(base_url, "/sitemap.xml")
    if default not in urls:
        urls.append(default)
    return urls


def check_sitemap(base_url: str, robots: ResourceCheck | None = None,
                  timeout: int = config.DEFAULT_TIMEOUT) -> ResourceCheck:
    """Fetch the first reachable sitemap and count its URLs."""
    candidates = discover_sitemap_urls(base_url, robots)
    last = ResourceCheck(url=candidates[0])

    for url in candidates:
        status, text, error = _fetch(url, timeout)
        check = ResourceCheck(url=url, status=status)
        if error:
            check.notes.append(f"Request error: {error}")
            last = check
            continue
        if status != 200:
            check.notes.append(f"Not found (HTTP {status}).")
            last = check
            continue

        check.found = True
        check.content = text[:5000]  # keep a preview, not the whole file
        loc_count = len(re.findall(r"<loc>", text, re.IGNORECASE))
        if "<sitemapindex" in text.lower():
            check.notes.append(
                f"Sitemap index referencing {loc_count} sitemap(s).")
        elif "<urlset" in text.lower():
            check.notes.append(f"Lists {loc_count} URL(s).")
        else:
            check.notes.append("Found but does not look like valid XML sitemap.")
        return check

    return last
