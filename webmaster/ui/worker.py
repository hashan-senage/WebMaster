"""Background worker that runs an audit without blocking the UI thread."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from .. import config
from ..audit import run_audit
from ..models import AuditReport


class AuditWorker(QObject):
    """Runs :func:`run_audit` in a worker thread and emits progress.

    Move an instance to a QThread and connect ``thread.started`` to
    :meth:`run`. Signals are delivered back on the UI thread by Qt.
    """

    progress = Signal(str, int, int)   # message, current, total
    finished = Signal(object)          # AuditReport
    failed = Signal(str)               # error message

    def __init__(self, options: config.CrawlOptions):
        super().__init__()
        self.options = options
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    def _should_stop(self) -> bool:
        return self._stop

    def run(self) -> None:
        try:
            report: AuditReport = run_audit(
                self.options,
                progress=lambda m, c, t: self.progress.emit(m, c, t),
                should_stop=self._should_stop,
            )
            self.finished.emit(report)
        except Exception as exc:  # noqa: BLE001 - surface any failure to UI
            self.failed.emit(f"{type(exc).__name__}: {exc}")
