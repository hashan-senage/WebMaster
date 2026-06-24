"""Central configuration and tunable constants for WebMaster."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# --- Network / crawl defaults ----------------------------------------------

USER_AGENT = "WebMaster/1.0 (+https://github.com/webmaster) website-auditor"

DEFAULT_TIMEOUT = 20  # seconds per request
DEFAULT_MAX_PAGES = 100
DEFAULT_MAX_DEPTH = 3
DEFAULT_CONCURRENCY = 10

# --- SEO thresholds ---------------------------------------------------------

TITLE_MIN_LEN = 10
TITLE_MAX_LEN = 60
META_DESC_MIN_LEN = 50
META_DESC_MAX_LEN = 160

# Response time (seconds) above which a page is flagged as "slow".
SLOW_PAGE_THRESHOLD = 2.0
# Page weight (bytes) above which a page is flagged as "heavy".
HEAVY_PAGE_THRESHOLD = 2_000_000  # 2 MB

# --- Storage ----------------------------------------------------------------

APP_DIR = Path.home() / ".webmaster"
DB_PATH = APP_DIR / "webmaster.db"


def ensure_app_dir() -> Path:
    """Create the application data directory if missing and return it."""
    APP_DIR.mkdir(parents=True, exist_ok=True)
    return APP_DIR


@dataclass
class CrawlOptions:
    """User-tunable options for a single audit run."""

    start_url: str
    max_pages: int = DEFAULT_MAX_PAGES
    max_depth: int = DEFAULT_MAX_DEPTH
    concurrency: int = DEFAULT_CONCURRENCY
    timeout: int = DEFAULT_TIMEOUT
    check_external_links: bool = True
    respect_robots: bool = False
    extra_paths: list[str] = field(default_factory=list)
