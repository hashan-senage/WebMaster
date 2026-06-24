"""Small URL / text helpers shared across the codebase."""

from __future__ import annotations

from urllib.parse import urldefrag, urljoin, urlparse, urlunparse


def normalize_url(url: str) -> str:
    """Canonicalize a URL for de-duplication.

    Drops fragments, lowercases the scheme/host, and removes a trailing
    slash from non-root paths so ``/about`` and ``/about/`` collapse.
    """
    url, _ = urldefrag(url.strip())
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    path = parsed.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((scheme, netloc, path, parsed.params, parsed.query, ""))


def resolve_url(base: str, link: str) -> str:
    """Resolve a possibly-relative ``link`` against ``base``."""
    return normalize_url(urljoin(base, link))


def get_domain(url: str) -> str:
    """Return the lowercased host (no port) for a URL."""
    return urlparse(url).hostname or ""


def same_registrable_domain(url_a: str, url_b: str) -> bool:
    """True if both URLs share a host (treats www. as equivalent)."""
    a = get_domain(url_a).removeprefix("www.")
    b = get_domain(url_b).removeprefix("www.")
    return bool(a) and a == b


def is_http_url(url: str) -> bool:
    return urlparse(url).scheme in ("http", "https")


def is_crawlable_link(url: str) -> bool:
    """Filter out mailto:, tel:, javascript:, data:, anchors, etc."""
    if not url:
        return False
    scheme = urlparse(url).scheme
    if scheme and scheme not in ("http", "https"):
        return False
    return True


def ensure_scheme(url: str, default_scheme: str = "https") -> str:
    """Add a scheme if the user typed a bare host like ``example.com``."""
    url = url.strip()
    if not url:
        return url
    if "://" not in url:
        url = f"{default_scheme}://{url}"
    return url


def truncate(text: str, length: int = 80) -> str:
    text = " ".join(text.split())
    return text if len(text) <= length else text[: length - 1] + "…"
