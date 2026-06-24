"""Extract links and images from parsed HTML."""

from __future__ import annotations

from bs4 import BeautifulSoup

from ..models import ImageInfo, LinkInfo
from ..util import (
    is_crawlable_link,
    resolve_url,
    same_registrable_domain,
    truncate,
)


def extract_links(soup: BeautifulSoup, page_url: str) -> list[LinkInfo]:
    """Collect all <a href> links, resolved to absolute URLs."""
    seen: set[str] = set()
    links: list[LinkInfo] = []
    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href", "").strip()
        if not href or not is_crawlable_link(href):
            continue
        absolute = resolve_url(page_url, href)
        if absolute in seen:
            continue
        seen.add(absolute)
        links.append(
            LinkInfo(
                url=absolute,
                text=truncate(anchor.get_text(strip=True), 120),
                is_internal=same_registrable_domain(absolute, page_url),
            )
        )
    return links


def extract_images(soup: BeautifulSoup, page_url: str) -> list[ImageInfo]:
    """Collect all <img> elements and whether they carry alt text."""
    images: list[ImageInfo] = []
    for img in soup.find_all("img"):
        src = (img.get("src") or img.get("data-src") or "").strip()
        if not src:
            continue
        absolute = resolve_url(page_url, src)
        has_alt_attr = img.has_attr("alt")
        alt = img.get("alt") if has_alt_attr else None
        # An empty alt="" is valid for decorative images but we still record it;
        # has_alt is True only when there is meaningful text.
        meaningful = bool(alt and alt.strip())
        images.append(
            ImageInfo(src=absolute, alt=alt, has_alt=meaningful)
        )
    return images
