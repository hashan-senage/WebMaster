"""High-level audit orchestrator.

Combines the async page crawl with the site-level checks (SSL, robots.txt,
sitemap.xml) and aggregates broken links into a single AuditReport.
"""

from __future__ import annotations

import time
from datetime import datetime
from typing import Callable

from . import config
from .analyzers.robots import check_robots, check_sitemap
from .analyzers.ssl_check import check_ssl
from .crawler import run_crawl
from .models import AuditReport, Issue, LinkInfo, Severity
from .util import ensure_scheme, get_domain, normalize_url

ProgressCb = Callable[[str, int, int], None]


def run_audit(options: config.CrawlOptions,
              progress: ProgressCb | None = None,
              should_stop: Callable[[], bool] | None = None) -> AuditReport:
    """Run a complete audit and return a populated :class:`AuditReport`."""
    progress = progress or (lambda *a: None)
    should_stop = should_stop or (lambda: False)

    options.start_url = ensure_scheme(options.start_url)
    start_url = normalize_url(options.start_url)
    report = AuditReport(
        start_url=start_url,
        base_domain=get_domain(start_url),
        started_at=datetime.now().isoformat(timespec="seconds"),
    )
    t0 = time.perf_counter()

    # --- Site-level checks (fast, run first) --------------------------------
    progress("Checking SSL certificate…", 0, 0)
    report.ssl = check_ssl(start_url, timeout=options.timeout)
    _ssl_issues(report)

    progress("Checking robots.txt…", 0, 0)
    report.robots = check_robots(start_url, timeout=options.timeout)
    if not report.robots.found:
        report.site_issues.append(Issue(
            category="Robots", code="missing_robots",
            message="robots.txt not found", severity=Severity.WARNING,
            url=report.robots.url))

    progress("Checking sitemap.xml…", 0, 0)
    report.sitemap = check_sitemap(start_url, report.robots,
                                   timeout=options.timeout)
    if not report.sitemap.found:
        report.site_issues.append(Issue(
            category="Sitemap", code="missing_sitemap",
            message="sitemap.xml not found", severity=Severity.WARNING,
            url=report.sitemap.url))

    # --- Crawl --------------------------------------------------------------
    progress("Starting crawl…", 0, options.max_pages)
    report.pages = run_crawl(options, progress, should_stop)

    # --- Aggregate broken links --------------------------------------------
    report.broken_links = _collect_broken_links(report)
    _broken_link_issues(report)

    report.duration = time.perf_counter() - t0
    report.finished_at = datetime.now().isoformat(timespec="seconds")
    progress("Audit complete.", report.pages_crawled, report.pages_crawled)
    return report


def _ssl_issues(report: AuditReport) -> None:
    ssl = report.ssl
    if not ssl.uses_https:
        report.site_issues.append(Issue(
            category="SSL", code="no_https",
            message="Site is not served over HTTPS",
            severity=Severity.ERROR, url=report.start_url))
    elif not ssl.valid:
        report.site_issues.append(Issue(
            category="SSL", code="invalid_cert",
            message=f"SSL certificate problem: {ssl.error}",
            severity=Severity.CRITICAL, url=report.start_url))
    elif ssl.days_until_expiry is not None and ssl.days_until_expiry < 30:
        report.site_issues.append(Issue(
            category="SSL", code="cert_expiring",
            message=f"SSL certificate expires in {ssl.days_until_expiry} days",
            severity=Severity.WARNING, url=report.start_url))


def _collect_broken_links(report: AuditReport) -> list[LinkInfo]:
    """Deduplicate broken links across all pages by URL."""
    broken: dict[str, LinkInfo] = {}
    for page in report.pages:
        for link in page.links:
            if link.ok is False and link.url not in broken:
                broken[link.url] = link
    return list(broken.values())


def _broken_link_issues(report: AuditReport) -> None:
    for link in report.broken_links:
        status = link.status if link.status is not None else "ERR"
        report.site_issues.append(Issue(
            category="Links", code="broken_link",
            message=f"Broken link ({status}): {link.url}",
            severity=Severity.ERROR,
            url="",
            detail=link.error or link.text))
