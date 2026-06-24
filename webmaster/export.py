"""Export an AuditReport to Excel (multi-sheet) or CSV.

Uses openpyxl directly (pure Python) rather than pandas: this machine's
OS Application Control policy blocks numpy's compiled extension, which
pandas depends on. openpyxl needs no native code, so exports work anywhere.
"""

from __future__ import annotations

import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .models import AuditReport

# --- styling ---------------------------------------------------------------

_HEADER_FILL = PatternFill("solid", fgColor="1F3A5F")
_HEADER_FONT = Font(bold=True, color="FFFFFF")
_SEVERITY_FILL = {
    "critical": PatternFill("solid", fgColor="C0392B"),
    "error": PatternFill("solid", fgColor="E74C3C"),
    "warning": PatternFill("solid", fgColor="F39C12"),
    "info": PatternFill("solid", fgColor="3498DB"),
}
_SEVERITY_ORDER = {"critical": 0, "error": 1, "warning": 2, "info": 3}


def _write_sheet(ws: Worksheet, headers: list[str],
                 rows: list[list]) -> None:
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = Alignment(vertical="center")
    for row in rows:
        ws.append(row)
    ws.freeze_panes = "A2"
    _autosize(ws, len(headers))


def _autosize(ws: Worksheet, ncols: int) -> None:
    for col in range(1, ncols + 1):
        letter = get_column_letter(col)
        longest = max(
            (len(str(ws.cell(row=r, column=col).value or ""))
             for r in range(1, ws.max_row + 1)),
            default=10,
        )
        ws.column_dimensions[letter].width = min(max(longest + 2, 12), 70)


# --- sheet builders --------------------------------------------------------

def _summary_rows(report: AuditReport) -> list[list]:
    counts = report.issue_counts()
    ssl = report.ssl
    data = [
        ("Start URL", report.start_url),
        ("Domain", report.base_domain),
        ("Started", report.started_at),
        ("Finished", report.finished_at),
        ("Duration (s)", round(report.duration, 1)),
        ("Pages Crawled", report.pages_crawled),
        ("Critical Issues", counts["critical"]),
        ("Errors", counts["error"]),
        ("Warnings", counts["warning"]),
        ("Info", counts["info"]),
        ("Broken Links", len(report.broken_links)),
        ("Uses HTTPS", ssl.uses_https),
        ("SSL Valid", ssl.valid),
        ("SSL Issuer", ssl.issuer),
        ("SSL Expires", ssl.not_after),
        ("SSL Days Left", ssl.days_until_expiry),
        ("robots.txt Found", bool(report.robots and report.robots.found)),
        ("sitemap.xml Found", bool(report.sitemap and report.sitemap.found)),
    ]
    return [[k, v] for k, v in data]


def _issue_rows(report: AuditReport) -> list[list]:
    issues = sorted(
        report.all_issues,
        key=lambda i: _SEVERITY_ORDER.get(i.severity.value, 9),
    )
    return [
        [i.severity.value, i.category, i.code, i.message, i.url, i.detail]
        for i in issues
    ]


def _page_rows(report: AuditReport) -> list[list]:
    rows = []
    for p in report.pages:
        rows.append([
            p.url, p.status, p.ok, round(p.response_time, 3),
            round(p.size_bytes / 1024, 1), p.depth, p.title, len(p.title),
            p.meta_description, len(p.meta_description),
            len(p.headings.get("h1", [])), len(p.headings.get("h2", [])),
            len(p.images), len(p.images_missing_alt),
            len(p.internal_links), len(p.external_links),
            len(p.issues), p.error,
        ])
    return rows


def _broken_rows(report: AuditReport) -> list[list]:
    return [
        [l.url, l.status, l.error, l.text, l.is_internal]
        for l in report.broken_links
    ]


# --- public API ------------------------------------------------------------

def export_excel(report: AuditReport, path: str | Path) -> Path:
    """Write a styled multi-sheet .xlsx workbook and return the path."""
    path = Path(path)
    wb = Workbook()

    ws = wb.active
    ws.title = "Summary"
    _write_sheet(ws, ["Metric", "Value"], _summary_rows(report))

    ws_issues = wb.create_sheet("Issues")
    _write_sheet(
        ws_issues,
        ["Severity", "Category", "Code", "Message", "URL", "Detail"],
        _issue_rows(report),
    )
    # Color-code the severity column.
    for row in range(2, ws_issues.max_row + 1):
        sev = ws_issues.cell(row=row, column=1).value
        fill = _SEVERITY_FILL.get(sev)
        if fill:
            cell = ws_issues.cell(row=row, column=1)
            cell.fill = fill
            cell.font = Font(bold=True, color="FFFFFF")

    _write_sheet(
        wb.create_sheet("Pages"),
        ["URL", "Status", "OK", "Response (s)", "Size (KB)", "Depth",
         "Title", "Title Len", "Meta Description", "Meta Desc Len",
         "H1 Count", "H2 Count", "Images", "Images No Alt",
         "Internal Links", "External Links", "Issues", "Error"],
        _page_rows(report),
    )

    _write_sheet(
        wb.create_sheet("Broken Links"),
        ["URL", "Status", "Error", "Anchor Text", "Internal"],
        _broken_rows(report),
    )

    wb.save(path)
    return path


def export_issues_csv(report: AuditReport, path: str | Path) -> Path:
    """Write the issues list to a CSV file."""
    path = Path(path)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["Severity", "Category", "Code", "Message", "URL", "Detail"])
        writer.writerows(_issue_rows(report))
    return path
