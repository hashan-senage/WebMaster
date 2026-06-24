"""Async site crawler built on aiohttp.

Performs a breadth-first crawl of a single site, fetching each HTML page,
running the per-page SEO analysis, and (optionally) checking every
discovered link for broken responses.
"""

from __future__ import annotations

import asyncio
import time
from collections import deque
from typing import Awaitable, Callable

import aiohttp

from . import config
from .analyzers.seo import analyze_page_seo
from .models import Issue, LinkInfo, PageResult, Severity
from .util import (
    is_crawlable_link,
    normalize_url,
    same_registrable_domain,
)

# Progress callback: (message, current, total) -> None
ProgressCb = Callable[[str, int, int], None]


class Crawler:
    """Drives an async crawl for a single :class:`CrawlOptions`."""

    def __init__(self, options: config.CrawlOptions,
                 progress: ProgressCb | None = None,
                 should_stop: Callable[[], bool] | None = None):
        self.options = options
        self.progress = progress or (lambda *a: None)
        self.should_stop = should_stop or (lambda: False)

        self.start_url = normalize_url(options.start_url)
        self.pages: list[PageResult] = []
        self._visited: set[str] = set()
        # Cache of link-check results so each unique URL is fetched once.
        self._link_status: dict[str, LinkInfo] = {}

    # -- public API ---------------------------------------------------------

    async def run(self) -> list[PageResult]:
        connector = aiohttp.TCPConnector(limit=self.options.concurrency,
                                         ssl=False)
        timeout = aiohttp.ClientTimeout(total=self.options.timeout)
        headers = {"User-Agent": config.USER_AGENT}
        async with aiohttp.ClientSession(
            connector=connector, timeout=timeout, headers=headers
        ) as session:
            await self._crawl(session)
            if self.options.check_external_links and not self.should_stop():
                await self._check_links(session)
        return self.pages

    # -- crawl loop ---------------------------------------------------------

    async def _crawl(self, session: aiohttp.ClientSession) -> None:
        queue: deque[tuple[str, int]] = deque()
        seeds = [self.start_url] + [
            normalize_url(p) for p in self.options.extra_paths
        ]
        for seed in seeds:
            if seed not in self._visited:
                self._visited.add(seed)
                queue.append((seed, 0))

        sem = asyncio.Semaphore(self.options.concurrency)

        while queue and len(self.pages) < self.options.max_pages:
            if self.should_stop():
                break
            # Take a batch to fetch concurrently.
            batch: list[tuple[str, int]] = []
            while queue and len(batch) < self.options.concurrency \
                    and len(self.pages) + len(batch) < self.options.max_pages:
                batch.append(queue.popleft())

            tasks = [self._fetch_page(session, url, depth, sem)
                     for url, depth in batch]
            results = await asyncio.gather(*tasks)

            for page in results:
                if page is None:
                    continue
                self.pages.append(page)
                self.progress(f"Crawled {page.url}",
                              len(self.pages), self.options.max_pages)
                # Enqueue new internal links if within depth.
                if page.depth < self.options.max_depth:
                    for link in page.internal_links:
                        norm = normalize_url(link.url)
                        if norm in self._visited:
                            continue
                        if not same_registrable_domain(norm, self.start_url):
                            continue
                        self._visited.add(norm)
                        queue.append((norm, page.depth + 1))

    async def _fetch_page(self, session: aiohttp.ClientSession, url: str,
                          depth: int, sem: asyncio.Semaphore) -> PageResult | None:
        page = PageResult(url=url, depth=depth)
        start = time.perf_counter()
        try:
            async with sem:
                async with session.get(url, allow_redirects=True) as resp:
                    page.status = resp.status
                    page.content_type = resp.headers.get("Content-Type", "")
                    page.url = str(resp.url)
                    is_html = "text/html" in page.content_type.lower()
                    if is_html:
                        body = await resp.read()
                    else:
                        # Don't download big binaries; just note size.
                        body = b""
                    page.size_bytes = int(
                        resp.headers.get("Content-Length") or len(body))
            page.response_time = time.perf_counter() - start
            page.ok = page.status is not None and page.status < 400

            if not page.ok:
                page.issues.append(Issue(
                    category="Links", code=f"http_{page.status}",
                    message=f"Page returned HTTP {page.status}",
                    severity=Severity.ERROR, url=url))
                return page

            if "text/html" in page.content_type.lower() and body:
                html = body.decode(self._charset(page.content_type), "replace")
                analyze_page_seo(page, html)
        except asyncio.TimeoutError:
            page.response_time = time.perf_counter() - start
            page.error = "Request timed out"
            page.issues.append(Issue(
                category="Performance", code="timeout",
                message="Request timed out", severity=Severity.ERROR, url=url))
        except aiohttp.ClientError as exc:
            page.response_time = time.perf_counter() - start
            page.error = str(exc)
            page.issues.append(Issue(
                category="Links", code="fetch_error",
                message=f"Failed to fetch: {exc}",
                severity=Severity.ERROR, url=url))
        return page

    @staticmethod
    def _charset(content_type: str) -> str:
        if "charset=" in content_type.lower():
            return content_type.lower().split("charset=")[-1].split(";")[0].strip()
        return "utf-8"

    # -- link checking ------------------------------------------------------

    async def _check_links(self, session: aiohttp.ClientSession) -> None:
        """HEAD-check every unique link discovered during the crawl."""
        unique: dict[str, LinkInfo] = {}
        for page in self.pages:
            for link in page.links:
                if not is_crawlable_link(link.url):
                    continue
                unique.setdefault(link.url, link)

        # Skip internal pages we already fetched successfully.
        already_ok = {p.url for p in self.pages if p.ok}
        todo = [url for url in unique if url not in already_ok]

        total = len(todo)
        sem = asyncio.Semaphore(self.options.concurrency)
        done = 0

        async def check(url: str) -> None:
            nonlocal done
            self._link_status[url] = await self._check_one(session, url, sem)
            done += 1
            if done % 5 == 0 or done == total:
                self.progress(f"Checked {done}/{total} links", done, total)

        # Mark pre-known good internal pages.
        for url in already_ok:
            self._link_status[url] = LinkInfo(url=url, status=200, ok=True)

        if todo:
            await asyncio.gather(*(check(u) for u in todo))

        # Propagate statuses back onto each page's LinkInfo objects.
        for page in self.pages:
            for link in page.links:
                status = self._link_status.get(link.url)
                if status is not None:
                    link.status = status.status
                    link.ok = status.ok
                    link.error = status.error

    async def _check_one(self, session: aiohttp.ClientSession, url: str,
                         sem: asyncio.Semaphore) -> LinkInfo:
        info = LinkInfo(url=url)
        try:
            async with sem:
                # Try HEAD first; fall back to GET if disallowed.
                async with session.head(url, allow_redirects=True) as resp:
                    info.status = resp.status
                    if resp.status in (403, 405, 501):
                        async with session.get(
                            url, allow_redirects=True
                        ) as resp2:
                            info.status = resp2.status
            info.ok = info.status is not None and info.status < 400
        except asyncio.TimeoutError:
            info.ok = False
            info.error = "timeout"
        except aiohttp.ClientError as exc:
            info.ok = False
            info.error = str(exc)
        return info


def run_crawl(options: config.CrawlOptions,
              progress: ProgressCb | None = None,
              should_stop: Callable[[], bool] | None = None) -> list[PageResult]:
    """Synchronous wrapper that runs the async crawler to completion."""
    crawler = Crawler(options, progress, should_stop)
    return asyncio.run(crawler.run())
