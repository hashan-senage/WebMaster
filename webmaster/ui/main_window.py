"""WebMaster main application window (PySide6)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QStatusBar,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import __app_name__, __version__, config
from ..export import export_excel, export_issues_csv
from ..models import AuditReport, Severity
from ..storage import Storage
from ..util import ensure_scheme
from .assets import app_icon
from .worker import AuditWorker

_SEVERITY_COLOR = {
    "critical": QColor("#C0392B"),
    "error": QColor("#E74C3C"),
    "warning": QColor("#F39C12"),
    "info": QColor("#3498DB"),
}


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{__app_name__} v{__version__} — Website Auditor")
        self.setWindowIcon(app_icon())
        self.resize(1100, 760)

        self.storage = Storage()
        self.report: AuditReport | None = None
        self.thread: QThread | None = None
        self.worker: AuditWorker | None = None

        self._build_ui()

    # -- UI construction ----------------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 8)
        root.setSpacing(10)

        root.addWidget(self._build_input_panel())
        root.addWidget(self._build_progress_panel())
        root.addWidget(self._build_results_tabs(), stretch=1)
        root.addWidget(self._build_action_bar())

        self.status = QStatusBar()
        self.status.showMessage("Ready. Enter a URL and click Run Audit.")
        root.addWidget(self.status)

    def _build_input_panel(self) -> QWidget:
        box = QGroupBox("Target")
        layout = QGridLayout(box)

        layout.addWidget(QLabel("Website URL:"), 0, 0)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText(
            "https://example.com  or  http://localhost:3000")
        self.url_input.returnPressed.connect(self._start_audit)
        layout.addWidget(self.url_input, 0, 1, 1, 5)

        layout.addWidget(QLabel("Max pages:"), 1, 0)
        self.max_pages = QSpinBox()
        self.max_pages.setRange(1, 5000)
        self.max_pages.setValue(config.DEFAULT_MAX_PAGES)
        layout.addWidget(self.max_pages, 1, 1)

        layout.addWidget(QLabel("Max depth:"), 1, 2)
        self.max_depth = QSpinBox()
        self.max_depth.setRange(0, 20)
        self.max_depth.setValue(config.DEFAULT_MAX_DEPTH)
        layout.addWidget(self.max_depth, 1, 3)

        layout.addWidget(QLabel("Concurrency:"), 1, 4)
        self.concurrency = QSpinBox()
        self.concurrency.setRange(1, 50)
        self.concurrency.setValue(config.DEFAULT_CONCURRENCY)
        layout.addWidget(self.concurrency, 1, 5)

        self.check_external = QCheckBox("Check external links for 404s")
        self.check_external.setChecked(True)
        layout.addWidget(self.check_external, 2, 1, 1, 3)

        return box

    def _build_progress_panel(self) -> QWidget:
        wrap = QWidget()
        layout = QHBoxLayout(wrap)
        layout.setContentsMargins(0, 0, 0, 0)

        self.run_btn = QPushButton("Run Audit")
        self.run_btn.setObjectName("primaryButton")
        self.run_btn.setMinimumHeight(36)
        self.run_btn.setCursor(Qt.PointingHandCursor)
        self.run_btn.clicked.connect(self._start_audit)
        layout.addWidget(self.run_btn)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setMinimumHeight(36)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setCursor(Qt.PointingHandCursor)
        self.stop_btn.clicked.connect(self._stop_audit)
        layout.addWidget(self.stop_btn)

        self.progress = QProgressBar()
        self.progress.setTextVisible(True)
        layout.addWidget(self.progress, stretch=1)

        return wrap

    def _build_results_tabs(self) -> QWidget:
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_overview_tab(), "Overview")
        self.tabs.addTab(self._build_issues_tab(), "Issues")
        self.tabs.addTab(self._build_pages_tab(), "Pages")
        self.tabs.addTab(self._build_broken_tab(), "Broken Links")
        self.tabs.addTab(self._build_history_tab(), "History")
        return self.tabs

    def _build_overview_tab(self) -> QWidget:
        w = QWidget()
        self.overview_layout = QVBoxLayout(w)
        self.overview_layout.setAlignment(Qt.AlignTop)
        self.overview_placeholder = QLabel(
            "Run an audit to see results here.")
        self.overview_placeholder.setStyleSheet("color: #888; padding: 20px;")
        self.overview_layout.addWidget(self.overview_placeholder)
        return w

    def _build_issues_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        filter_bar = QHBoxLayout()
        filter_bar.addWidget(QLabel("Filter severity:"))
        self.sev_filter = QComboBox()
        self.sev_filter.addItems(
            ["All", "critical", "error", "warning", "info"])
        self.sev_filter.currentTextChanged.connect(self._render_issues)
        filter_bar.addWidget(self.sev_filter)
        filter_bar.addStretch(1)
        layout.addLayout(filter_bar)

        self.issues_table = self._make_table(
            ["Severity", "Category", "Code", "Message", "URL", "Detail"])
        layout.addWidget(self.issues_table)
        return w

    def _build_pages_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        self.pages_table = self._make_table(
            ["URL", "Status", "Time (s)", "Size (KB)", "Title",
             "H1", "Imgs", "No-Alt", "Int", "Ext", "Issues"])
        layout.addWidget(self.pages_table)
        return w

    def _build_broken_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        self.broken_table = self._make_table(
            ["URL", "Status", "Error", "Anchor Text", "Internal"])
        layout.addWidget(self.broken_table)
        return w

    def _build_history_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        bar = QHBoxLayout()
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self._load_history)
        bar.addWidget(refresh)
        bar.addStretch(1)
        layout.addLayout(bar)

        self.history_table = self._make_table(
            ["ID", "Domain", "Started", "Pages", "Critical", "Errors",
             "Warnings", "Broken", "HTTPS"])
        layout.addWidget(self.history_table)
        self._load_history()
        return w

    @staticmethod
    def _make_table(headers: list[str]) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Interactive)
        table.horizontalHeader().setStretchLastSection(True)
        table.setSortingEnabled(True)
        return table

    # -- audit lifecycle ----------------------------------------------------

    def _start_audit(self) -> None:
        url = ensure_scheme(self.url_input.text())
        if not url:
            QMessageBox.warning(self, "No URL", "Please enter a website URL.")
            return

        options = config.CrawlOptions(
            start_url=url,
            max_pages=self.max_pages.value(),
            max_depth=self.max_depth.value(),
            concurrency=self.concurrency.value(),
            check_external_links=self.check_external.isChecked(),
        )

        self.run_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.progress.setRange(0, 0)  # indeterminate until first count
        self.status.showMessage(f"Auditing {url} …")

        self.thread = QThread()
        self.worker = AuditWorker(options)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_finished)
        self.worker.failed.connect(self._on_failed)
        self.thread.start()

    def _stop_audit(self) -> None:
        if self.worker:
            self.worker.stop()
            self.status.showMessage("Stopping after current batch …")
            self.stop_btn.setEnabled(False)

    def _on_progress(self, message: str, current: int, total: int) -> None:
        if total > 0:
            self.progress.setRange(0, total)
            self.progress.setValue(current)
        self.status.showMessage(message)

    def _on_finished(self, report: AuditReport) -> None:
        self.report = report
        self._teardown_thread()
        self.progress.setRange(0, 1)
        self.progress.setValue(1)
        self.run_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)

        try:
            self.storage.save_report(report)
        except Exception as exc:  # noqa: BLE001
            self.status.showMessage(f"(Saved to history failed: {exc})")

        self._render_all()
        counts = report.issue_counts()
        self.status.showMessage(
            f"Done — {report.pages_crawled} pages, "
            f"{counts['critical']} critical, {counts['error']} errors, "
            f"{counts['warning']} warnings, "
            f"{len(report.broken_links)} broken links "
            f"({report.duration:.1f}s)")
        self._load_history()

    def _on_failed(self, message: str) -> None:
        self._teardown_thread()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.run_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.status.showMessage("Audit failed.")
        QMessageBox.critical(self, "Audit failed", message)

    def _teardown_thread(self) -> None:
        if self.thread:
            self.thread.quit()
            self.thread.wait()
            self.thread = None
            self.worker = None

    # -- rendering ----------------------------------------------------------

    def _render_all(self) -> None:
        self._render_overview()
        self._render_issues()
        self._render_pages()
        self._render_broken()

    def _render_overview(self) -> None:
        # Clear existing widgets.
        while self.overview_layout.count():
            item = self.overview_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self.report:
            return
        r = self.report
        counts = r.issue_counts()

        header = QLabel(
            f"<div style='font-size:18pt; font-weight:700; color:#1F2937'>"
            f"{r.base_domain}</div>"
            f"<div style='color:#9097A1'>{r.start_url}</div>")
        header.setContentsMargins(2, 4, 2, 6)
        self.overview_layout.addWidget(header)

        cards = QGridLayout()
        cards.setSpacing(10)
        cards.setContentsMargins(0, 4, 0, 4)
        metrics = [
            ("Pages", str(r.pages_crawled), "#2C3E50"),
            ("Critical", str(counts["critical"]), "#C0392B"),
            ("Errors", str(counts["error"]), "#E74C3C"),
            ("Warnings", str(counts["warning"]), "#F39C12"),
            ("Broken Links", str(len(r.broken_links)), "#8E44AD"),
            ("Duration", f"{r.duration:.1f}s", "#16A085"),
        ]
        for col, (label, value, color) in enumerate(metrics):
            cards.addWidget(self._metric_card(label, value, color), 0, col)
            cards.setColumnStretch(col, 1)
        cards_wrap = QWidget()
        cards_wrap.setLayout(cards)
        self.overview_layout.addWidget(cards_wrap)

        self.overview_layout.addWidget(self._checks_box(r))

    def _metric_card(self, label: str, value: str, color: str) -> QWidget:
        card = QFrame()
        card.setObjectName("metricCard")
        card.setStyleSheet(
            "QFrame#metricCard { background: #FFFFFF;"
            " border: 1px solid #E5E7EB; border-radius: 10px; }")
        v = QVBoxLayout(card)
        v.setContentsMargins(14, 16, 14, 16)
        v.setSpacing(2)
        val = QLabel(value)
        f = QFont("Segoe UI")
        f.setPointSize(22)
        f.setBold(True)
        val.setFont(f)
        val.setStyleSheet(f"color: {color}; background: transparent;")
        val.setAlignment(Qt.AlignCenter)
        name = QLabel(label.upper())
        name.setAlignment(Qt.AlignCenter)
        name.setStyleSheet(
            "color: #9097A1; background: transparent;"
            " font-size: 8pt; font-weight: 600; letter-spacing: 1px;")
        v.addWidget(val)
        v.addWidget(name)
        return card

    def _checks_box(self, r: AuditReport) -> QWidget:
        box = QGroupBox("Site Checks")
        layout = QGridLayout(box)

        def yn(ok: bool) -> str:
            # &#10003; = check mark, &#10007; = ballot X (HTML entities keep
            # the source ASCII-only and avoid any encoding surprises).
            return ("<span style='color:#27AE60; font-size:14pt'>&#10003;</span>"
                    if ok else
                    "<span style='color:#E74C3C; font-size:14pt'>&#10007;</span>")

        ssl = r.ssl
        if not ssl.uses_https:
            ssl_text = "Not using HTTPS"
            ssl_ok = False
        elif ssl.valid:
            ssl_text = (f"Valid — expires {ssl.not_after} "
                        f"({ssl.days_until_expiry} days)")
            ssl_ok = True
        else:
            ssl_text = f"Invalid — {ssl.error}"
            ssl_ok = False

        rows = [
            ("SSL Certificate", ssl_ok, ssl_text),
            ("robots.txt", bool(r.robots and r.robots.found),
             "; ".join(r.robots.notes) if r.robots else "not checked"),
            ("sitemap.xml", bool(r.sitemap and r.sitemap.found),
             "; ".join(r.sitemap.notes) if r.sitemap else "not checked"),
        ]
        for row, (name, ok, detail) in enumerate(rows):
            layout.addWidget(QLabel(yn(ok)), row, 0)
            layout.addWidget(QLabel(f"<b>{name}</b>"), row, 1)
            d = QLabel(detail)
            d.setStyleSheet("color: #666;")
            d.setWordWrap(True)
            layout.addWidget(d, row, 2)
        layout.setColumnStretch(2, 1)
        return box

    def _render_issues(self) -> None:
        if not self.report:
            return
        chosen = self.sev_filter.currentText()
        issues = sorted(self.report.all_issues,
                        key=lambda i: i.severity.rank, reverse=True)
        if chosen != "All":
            issues = [i for i in issues if i.severity.value == chosen]

        self._fill_table(
            self.issues_table,
            [[i.severity.value, i.category, i.code, i.message, i.url, i.detail]
             for i in issues],
            color_col=0,
            color_by=lambda row: _SEVERITY_COLOR.get(row[0]))

    def _render_pages(self) -> None:
        if not self.report:
            return
        rows = []
        for p in self.report.pages:
            rows.append([
                p.url, p.status if p.status is not None else "ERR",
                f"{p.response_time:.2f}", f"{p.size_bytes / 1024:.0f}",
                p.title, len(p.headings.get("h1", [])), len(p.images),
                len(p.images_missing_alt), len(p.internal_links),
                len(p.external_links), len(p.issues),
            ])
        self._fill_table(
            self.pages_table, rows,
            color_col=1,
            color_by=lambda row: (None if row[1] == 200
                                  else QColor("#E74C3C")))

    def _render_broken(self) -> None:
        if not self.report:
            return
        rows = [[l.url, l.status if l.status is not None else "ERR",
                 l.error, l.text, "yes" if l.is_internal else "no"]
                for l in self.report.broken_links]
        self._fill_table(self.broken_table, rows)

    @staticmethod
    def _fill_table(table: QTableWidget, rows: list[list],
                    color_col: int | None = None, color_by=None) -> None:
        table.setSortingEnabled(False)
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                if color_col is not None and c == color_col and color_by:
                    color = color_by(row)
                    if color:
                        item.setForeground(QColor("white"))
                        item.setBackground(color)
                table.setItem(r, c, item)
        table.setSortingEnabled(True)
        table.resizeColumnsToContents()

    # -- history ------------------------------------------------------------

    def _load_history(self) -> None:
        try:
            runs = self.storage.list_runs()
        except Exception:  # noqa: BLE001
            runs = []
        rows = [[
            run["id"], run["base_domain"], run["started_at"],
            run["pages_crawled"], run["critical"], run["error"],
            run["warning"], run["broken_links"],
            "yes" if run["uses_https"] else "no",
        ] for run in runs]
        self._fill_table(self.history_table, rows)

    # -- export -------------------------------------------------------------

    def _build_action_bar(self) -> QWidget:
        wrap = QWidget()
        layout = QHBoxLayout(wrap)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addStretch(1)

        self.export_xlsx_btn = QPushButton("Export Excel…")
        self.export_xlsx_btn.clicked.connect(self._export_excel)
        layout.addWidget(self.export_xlsx_btn)

        self.export_csv_btn = QPushButton("Export Issues CSV…")
        self.export_csv_btn.clicked.connect(self._export_csv)
        layout.addWidget(self.export_csv_btn)
        return wrap

    def _export_excel(self) -> None:
        if not self._has_report():
            return
        default = f"{self.report.base_domain or 'audit'}.xlsx"
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Excel report", default, "Excel files (*.xlsx)")
        if not path:
            return
        try:
            export_excel(self.report, path)
            self.status.showMessage(f"Exported: {path}")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Export failed", str(exc))

    def _export_csv(self) -> None:
        if not self._has_report():
            return
        default = f"{self.report.base_domain or 'audit'}-issues.csv"
        path, _ = QFileDialog.getSaveFileName(
            self, "Export issues CSV", default, "CSV files (*.csv)")
        if not path:
            return
        try:
            export_issues_csv(self.report, path)
            self.status.showMessage(f"Exported: {path}")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Export failed", str(exc))

    def _has_report(self) -> bool:
        if not self.report:
            QMessageBox.information(
                self, "No report", "Run an audit before exporting.")
            return False
        return True

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        if self.worker:
            self.worker.stop()
        self._teardown_thread()
        super().closeEvent(event)
