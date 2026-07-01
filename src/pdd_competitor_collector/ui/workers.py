from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot

from ..core.task_manager import TaskManager


class CollectorWorker(QObject):
    log = Signal(str)
    task_updated = Signal(int, dict)
    batch_created = Signal(str)
    finished = Signal()
    failed = Signal(str)

    def __init__(self, manager: TaskManager, links: list[str] | list[dict], competitor_name: str):
        super().__init__()
        self.manager = manager
        self.links = links
        self.competitor_name = competitor_name

    @Slot()
    def run(self) -> None:
        try:
            self.manager.logger.ui_callback = self.log.emit
            self.manager.run(self.links, self.competitor_name)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            self.finished.emit()
