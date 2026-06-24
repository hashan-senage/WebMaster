"""WebMaster entry point.

    python main.py            # launch the desktop UI
    python main.py <url>      # run a headless audit and export to Excel

Examples:
    python main.py
    python main.py https://example.com --max-pages 50 --out report.xlsx
"""

from __future__ import annotations

import argparse
import sys


def run_gui() -> int:
    from PySide6.QtWidgets import QApplication
    from webmaster.ui.assets import app_icon
    from webmaster.ui.main_window import MainWindow
    from webmaster.ui.theme import apply_theme

    app = QApplication(sys.argv)
    app.setApplicationName("WebMaster")
    app.setWindowIcon(app_icon())
    apply_theme(app)
    window = MainWindow()
    window.show()
    return app.exec()


def run_cli(args: argparse.Namespace) -> int:
    from webmaster import config
    from webmaster.audit import run_audit
    from webmaster.export import export_excel
    from webmaster.storage import Storage

    options = config.CrawlOptions(
        start_url=args.url,
        max_pages=args.max_pages,
        max_depth=args.max_depth,
        concurrency=args.concurrency,
        check_external_links=not args.no_external,
    )

    def progress(message: str, current: int, total: int) -> None:
        if total:
            print(f"[{current}/{total}] {message}")
        else:
            print(f"  {message}")

    report = run_audit(options, progress=progress)

    counts = report.issue_counts()
    print("\n=== Audit summary ===")
    print(f"Domain        : {report.base_domain}")
    print(f"Pages crawled : {report.pages_crawled}")
    print(f"HTTPS / valid : {report.ssl.uses_https} / {report.ssl.valid}")
    print(f"robots.txt    : {bool(report.robots and report.robots.found)}")
    print(f"sitemap.xml   : {bool(report.sitemap and report.sitemap.found)}")
    print(f"Broken links  : {len(report.broken_links)}")
    print(f"Issues        : {counts['critical']} critical, "
          f"{counts['error']} errors, {counts['warning']} warnings, "
          f"{counts['info']} info")

    try:
        Storage().save_report(report)
    except Exception as exc:  # noqa: BLE001
        print(f"(could not save to history: {exc})")

    if args.out:
        path = export_excel(report, args.out)
        print(f"\nReport written to: {path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="WebMaster — website SEO & technical auditor")
    parser.add_argument("url", nargs="?", help="URL to audit (omit for GUI)")
    parser.add_argument("--max-pages", type=int, default=100)
    parser.add_argument("--max-depth", type=int, default=3)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--no-external", action="store_true",
                        help="skip external broken-link checks")
    parser.add_argument("--out", help="Excel output path (CLI mode)")
    args = parser.parse_args()

    if args.url:
        return run_cli(args)
    return run_gui()


if __name__ == "__main__":
    raise SystemExit(main())
