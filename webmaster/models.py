"""Dataclasses describing audit results.

These are plain data containers shared between the crawler, analyzers,
storage and export layers so each piece can stay decoupled.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    """Severity buckets for issues, ordered low -> high."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

    @property
    def rank(self) -> int:
        return {"info": 0, "warning": 1, "error": 2, "critical": 3}[self.value]


@dataclass
class Issue:
    """A single problem found on a page (or site-wide)."""

    category: str          # e.g. "SEO", "Links", "Performance"
    code: str              # short machine code, e.g. "missing_title"
    message: str           # human readable description
    severity: Severity = Severity.WARNING
    url: str = ""          # page the issue belongs to ("" for site-wide)
    detail: str = ""       # optional extra context


@dataclass
class LinkInfo:
    """A hyperlink discovered on a page."""

    url: str
    text: str = ""
    is_internal: bool = False
    status: int | None = None      # HTTP status when checked (None = unchecked)
    ok: bool | None = None         # True if reachable, False if broken
    error: str = ""                # transport error message, if any


@dataclass
class ImageInfo:
    """An <img> element discovered on a page."""

    src: str
    alt: str | None = None         # None = attribute missing entirely
    has_alt: bool = False


@dataclass
class PageResult:
    """Everything we learned about a single crawled page."""

    url: str
    status: int | None = None
    ok: bool = False
    content_type: str = ""
    response_time: float = 0.0      # seconds
    size_bytes: int = 0
    depth: int = 0
    error: str = ""

    # SEO / content
    title: str = ""
    meta_description: str = ""
    meta_robots: str = ""
    canonical: str = ""
    meta_tags: dict[str, str] = field(default_factory=dict)
    headings: dict[str, list[str]] = field(default_factory=dict)  # "h1" -> [...]
    images: list[ImageInfo] = field(default_factory=list)
    links: list[LinkInfo] = field(default_factory=list)

    issues: list[Issue] = field(default_factory=list)

    @property
    def internal_links(self) -> list[LinkInfo]:
        return [link for link in self.links if link.is_internal]

    @property
    def external_links(self) -> list[LinkInfo]:
        return [link for link in self.links if not link.is_internal]

    @property
    def images_missing_alt(self) -> list[ImageInfo]:
        return [img for img in self.images if not img.has_alt]


@dataclass
class SSLResult:
    """Outcome of the TLS certificate inspection."""

    checked: bool = False
    valid: bool = False
    uses_https: bool = False
    issuer: str = ""
    subject: str = ""
    not_before: str = ""
    not_after: str = ""
    days_until_expiry: int | None = None
    error: str = ""


@dataclass
class ResourceCheck:
    """Presence / content summary for robots.txt or sitemap.xml."""

    url: str
    found: bool = False
    status: int | None = None
    content: str = ""
    notes: list[str] = field(default_factory=list)


@dataclass
class AuditReport:
    """Top-level result of a full site audit."""

    start_url: str
    base_domain: str
    started_at: str = ""
    finished_at: str = ""
    duration: float = 0.0

    pages: list[PageResult] = field(default_factory=list)
    ssl: SSLResult = field(default_factory=SSLResult)
    robots: ResourceCheck | None = None
    sitemap: ResourceCheck | None = None
    site_issues: list[Issue] = field(default_factory=list)

    # Aggregated broken links across the whole crawl (deduplicated by url).
    broken_links: list[LinkInfo] = field(default_factory=list)

    @property
    def all_issues(self) -> list[Issue]:
        issues: list[Issue] = list(self.site_issues)
        for page in self.pages:
            issues.extend(page.issues)
        return issues

    @property
    def pages_crawled(self) -> int:
        return len(self.pages)

    def issue_counts(self) -> dict[str, int]:
        counts = {sev.value: 0 for sev in Severity}
        for issue in self.all_issues:
            counts[issue.severity.value] += 1
        return counts
